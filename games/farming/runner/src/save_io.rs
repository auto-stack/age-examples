//! Generic Save/Load file service (973 host boundary, zero gameplay rules).
//!
//! Save: reads state from the active Auto [`Lane`], serializes JSON v1, writes
//! `<path>.tmp.<pid>` in the same directory, flushes + verifies round-trip
//! readability/hash, and atomically replaces `<path>` via `MoveFileExW`
//! (`MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH`).
//!
//! Load: reads & parses generic JSON v1 fields and hands the candidate to
//! `Lane::load_candidate`, where Auto `validate_save_v1` accepts or refuses by
//! name. Any error before commit leaves live state and existing save intact.

use std::{
    fs::{self, File},
    io::Write,
    path::Path,
};

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use crate::lane::{FarmingState, Lane, LoadCandidate};

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct SaveFileV1 {
    pub version: i32,
    pub seed: i32,
    pub harvested: i32,
    pub fields: [FieldSaveV1; 2],
    pub position: [f32; 2],
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct FieldSaveV1 {
    pub phase: i32,
    pub age: f32,
}

impl SaveFileV1 {
    pub fn from_state(st: &FarmingState) -> Self {
        Self {
            version: 1,
            seed: st.seed,
            harvested: st.harvested,
            fields: [
                FieldSaveV1 {
                    phase: st.phase_a,
                    age: st.age_a,
                },
                FieldSaveV1 {
                    phase: st.phase_b,
                    age: st.age_b,
                },
            ],
            position: st.player_pos,
        }
    }

    pub fn to_candidate(&self) -> LoadCandidate {
        LoadCandidate {
            version: self.version,
            seed: self.seed,
            harvested: self.harvested,
            phase_a: self.fields[0].phase,
            age_a: self.fields[0].age,
            phase_b: self.fields[1].phase,
            age_b: self.fields[1].age,
            player_pos: self.position,
        }
    }
}

#[cfg(windows)]
fn atomic_replace(tmp: &Path, dst: &Path) -> Result<(), String> {
    use std::os::windows::ffi::OsStrExt;
    extern "system" {
        fn MoveFileExW(
            lpExistingFileName: *const u16,
            lpNewFileName: *const u16,
            dwFlags: u32,
        ) -> i32;
    }
    const MOVEFILE_REPLACE_EXISTING: u32 = 0x1;
    const MOVEFILE_WRITE_THROUGH: u32 = 0x8;
    let src_w: Vec<u16> = tmp.as_os_str().encode_wide().chain(Some(0)).collect();
    let dst_w: Vec<u16> = dst.as_os_str().encode_wide().chain(Some(0)).collect();
    let ok = unsafe {
        MoveFileExW(
            src_w.as_ptr(),
            dst_w.as_ptr(),
            MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH,
        )
    };
    if ok == 0 {
        let err = std::io::Error::last_os_error();
        return Err(format!("save.atomic-replace: {err}"));
    }
    Ok(())
}

#[cfg(not(windows))]
fn atomic_replace(tmp: &Path, dst: &Path) -> Result<(), String> {
    fs::rename(tmp, dst).map_err(|e| format!("save.atomic-replace: {e}"))
}

pub fn save_atomic(lane: &dyn Lane, path: &Path) -> Result<String, String> {
    let st = lane.state()?;
    let doc = SaveFileV1::from_state(&st);
    let bytes = serde_json::to_vec_pretty(&doc)
        .map_err(|e| format!("save.serialize: {e}"))?;
    let parent = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    fs::create_dir_all(parent).map_err(|e| format!("save.mkdir: {e}"))?;
    let file_name = path
        .file_name()
        .and_then(|n| n.to_str())
        .ok_or_else(|| "save.bad-path: invalid target filename".to_string())?;
    let tmp = parent.join(format!("{file_name}.tmp.{}", std::process::id()));
    let write_res = (|| -> Result<(), String> {
        let mut f = File::create(&tmp).map_err(|e| format!("save.temp-create: {e}"))?;
        f.write_all(&bytes).map_err(|e| format!("save.temp-write: {e}"))?;
        f.sync_all().map_err(|e| format!("save.temp-sync: {e}"))?;
        drop(f);
        let verify_bytes = fs::read(&tmp).map_err(|e| format!("save.temp-verify-read: {e}"))?;
        if verify_bytes != bytes {
            return Err("save.temp-verify-mismatch: written bytes differ".into());
        }
        let _: SaveFileV1 = serde_json::from_slice(&verify_bytes)
            .map_err(|e| format!("save.temp-verify-parse: {e}"))?;
        Ok(())
    })();
    if let Err(e) = write_res {
        let _ = fs::remove_file(&tmp);
        return Err(e);
    }
    if let Err(e) = atomic_replace(&tmp, path) {
        let _ = fs::remove_file(&tmp);
        return Err(e);
    }
    Ok(format!("{:x}", Sha256::digest(&bytes)))
}

pub fn load_verified(lane: &mut dyn Lane, path: &Path) -> Result<SaveFileV1, String> {
    let raw = fs::read_to_string(path).map_err(|e| format!("load.read: {e}"))?;
    let doc: SaveFileV1 =
        serde_json::from_str(&raw).map_err(|e| format!("load.parse: {e}"))?;
    let cand = doc.to_candidate();
    lane.load_candidate(&cand)?;
    Ok(doc)
}
