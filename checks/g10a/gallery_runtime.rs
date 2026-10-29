//! G10a real Storage/Auto/GPU acceptance adapter; no window or OS events.
use autographics_auto_driver::authoring::{
    assets::{self, Registry},
    behavior::{Api, SourceSnapshot},
    document::{Document, Kind, Object},
    host::Host,
    play::State,
    storage::{Fault, Storage},
};
use serde_json::{json, Value};
use std::{
    fs,
    path::{Path, PathBuf},
    time::{Duration, Instant},
};
fn root() -> PathBuf {
    PathBuf::from(std::env::var("G10A_EXAMPLES_ROOT").unwrap())
}
fn item() -> PathBuf {
    root().join("examples/g10-textured-models")
}
fn out() -> PathBuf {
    let p = PathBuf::from(std::env::var("G10A_ARTIFACTS").unwrap());
    fs::create_dir_all(&p).unwrap();
    p
}
fn load(p: &Path) -> Host {
    let (d, a, c, _) = Storage::load_project(p, &Registry::new()).unwrap();
    Host::with_project(d, a, c).unwrap()
}
fn pump(h: &mut Host) {
    let end = Instant::now() + Duration::from_secs(40);
    while h.play.as_ref().is_some_and(|p| p.pending()) {
        assert!(Instant::now() < end);
        h.frame(None).unwrap();
    }
}
fn start(h: &mut Host, p: &Path) {
    h.start_user_snapshot(SourceSnapshot::read_for(p, Api::V1).unwrap())
        .unwrap();
    h.pause_play("");
    pump(h);
    assert!(
        h.play.as_ref().unwrap().error.is_none(),
        "{:?}",
        h.play.as_ref().unwrap().error
    );
    assert_eq!(h.play.as_ref().unwrap().state, State::Paused);
}
fn step(h: &mut Host) {
    h.play.as_mut().unwrap().single_step().unwrap();
    pump(h);
    assert!(
        h.play.as_ref().unwrap().error.is_none(),
        "{:?}",
        h.play.as_ref().unwrap().error
    );
}
fn hash(h: &mut Host, label: &str) -> String {
    h.frame(None).unwrap();
    let (s, p, _, _) = h.rt.capture(h.three, label).unwrap();
    fs::write(out().join(format!("{label}.png")), p).unwrap();
    s
}
fn copy(a: &Path, b: &Path) {
    fs::create_dir_all(b).unwrap();
    for e in fs::read_dir(a).unwrap() {
        let e = e.unwrap();
        if e.path().is_dir() {
            copy(&e.path(), &b.join(e.file_name()));
        } else {
            fs::copy(e.path(), b.join(e.file_name())).unwrap();
        }
    }
}
fn row(rows: &mut Vec<Value>, name: &str, detail: Value) {
    rows.push(
        json!({"subentry":"g10/textures","name":name,"passed":true,"detail":detail.to_string()}),
    );
}
use agp::{
    render3d::{LightDef, MeshInstance, MeshPipeline, MeshStore},
    renderer::{capture::capture_png, target::OffscreenTarget, GpuDevice},
};
use glam::{Mat4, Vec3};
fn lin(v: u8) -> f32 {
    let x = v as f32 / 255.;
    if x <= 0.04045 {
        x / 12.92
    } else {
        ((x + 0.055) / 1.055).powf(2.4)
    }
}
fn srgb(x: f32) -> u8 {
    let x = x.clamp(0., 1.);
    (255.
        * if x <= 0.0031308 {
            x * 12.92
        } else {
            1.055 * x.powf(1. / 2.4) - 0.055
        })
    .round() as u8
}
fn ref_pixel(x: u32, y: u32, i: usize) -> [u8; 3] {
    let (mut u, mut v) = ((x as f32 + 0.5) / 64., (y as f32 + 0.5) / 64.);
    if (1..=3).contains(&i) {
        (u, v) = (1.1 - 0.6 * v, 0.1 + 0.7 * u);
    }
    let index = |k: i32| -> usize {
        if i == 2 || i == 3 {
            k.rem_euclid(8) as usize
        } else {
            k.clamp(0, 7) as usize
        }
    };
    let texel = |x: i32, y: i32| {
        let (x, y) = (index(x), index(y));
        [
            lin((20 + 24 * x + 3 * y) as u8),
            lin((15 + 7 * x + 24 * y) as u8),
            lin((240 - 15 * x - 9 * y) as u8),
        ]
    };
    let c = if i == 3 {
        let (x, y) = (u * 8. - 0.5, v * 8. - 0.5);
        let (ix, iy) = (x.floor() as i32, y.floor() as i32);
        let (fx, fy) = (x - x.floor(), y - y.floor());
        let (a, b, c, d) = (
            texel(ix, iy),
            texel(ix + 1, iy),
            texel(ix, iy + 1),
            texel(ix + 1, iy + 1),
        );
        std::array::from_fn(|k| {
            (a[k] * (1. - fx) + b[k] * fx) * (1. - fy) + (c[k] * (1. - fx) + d[k] * fx) * fy
        })
    } else {
        texel((u * 8.).floor() as i32, (v * 8.).floor() as i32)
    };
    std::array::from_fn(|k| {
        srgb(
            c[k] * if (1..=3).contains(&i) {
                [0.35, 0.65, 0.8][k] * 0.75
            } else {
                0.75
            },
        )
    })
}

fn rgba(bytes: &[u8]) -> (u32, u32, Vec<u8>) {
    let mut r = png::Decoder::new(std::io::Cursor::new(bytes))
        .read_info()
        .unwrap();
    let mut b = vec![0; r.output_buffer_size()];
    let i = r.next_frame(&mut b).unwrap();
    assert_eq!(i.color_type, png::ColorType::Rgba);
    b.truncate(i.buffer_size());
    (i.width, i.height, b)
}
fn public_depth() -> Value {
    let project = item().join("textures");
    let mut h = load(&project.join("scene.agscene"));
    h.frame(None).unwrap();
    let (_, png, w, height) = h.rt.capture(h.three, "public-depth").unwrap();
    fs::write(out().join("public-depth.png"), &png).unwrap();
    let (_, _, pixels) = rgba(&png);
    let vp = match h.rt.content(h.three).unwrap() {
        agp::host::surface_runtime::SurfaceContent::Scene3d(c) => c.view_proj,
        _ => unreachable!(),
    };
    let object = &h.editor.document.objects[3];
    let a = &h.editor.assets[&h.editor.document.assets[3].key()];
    let model = Mat4::from_translation(Vec3::from(object.translation))
        * Mat4::from_scale(Vec3::from(object.scale));
    let projected: Vec<Vec<[f32; 3]>> = a
        .model
        .meshes
        .iter()
        .map(|m| {
            m.positions
                .iter()
                .map(|p| {
                    let c = vp * model * Vec3::from(*p).extend(1.);
                    [
                        (c.x / c.w * 0.5 + 0.5) * w as f32,
                        (0.5 - c.y / c.w * 0.5) * height as f32,
                        c.z / c.w,
                    ]
                })
                .collect()
        })
        .collect();
    let cross = |a: [f32; 2], b: [f32; 2]| a[0] * b[1] - a[1] * b[0];
    let mut rois: Vec<(u32, u32)> = vec![];
    for y in 0..height {
        for x in 0..w {
            let p = [x as f32 + 0.5, y as f32 + 0.5];
            let mut hits = vec![];
            for (i, m) in a.model.meshes.iter().enumerate() {
                for tri in m.indices.chunks_exact(3) {
                    let (a, b, c) = (
                        projected[i][tri[0] as usize],
                        projected[i][tri[1] as usize],
                        projected[i][tri[2] as usize],
                    );
                    let area = cross([b[0] - a[0], b[1] - a[1]], [c[0] - a[0], c[1] - a[1]]);
                    if area.abs() < 1e-5 {
                        continue;
                    }
                    let u = cross([b[0] - p[0], b[1] - p[1]], [c[0] - p[0], c[1] - p[1]]) / area;
                    let v = cross([c[0] - p[0], c[1] - p[1]], [a[0] - p[0], a[1] - p[1]]) / area;
                    let z = 1. - u - v;
                    if u > 0.08 && v > 0.08 && z > 0.08 {
                        hits.push((i, u * a[2] + v * b[2] + z * c[2]));
                        break;
                    }
                }
            }
            hits.sort_by(|a, b| a.1.total_cmp(&b.1));
            if hits.len() >= 2
                && hits[0].0 == 5
                && hits[1].0 == 2
                && rois
                    .iter()
                    .all(|&(u, v)| (u as i32 - x as i32).abs() + (v as i32 - y as i32).abs() > 8)
            {
                rois.push((x, y));
            }
        }
    }
    assert!(rois.len()>=4,"normal public project must have four interior pixels where panel5 is in front of panel2: {rois:?}");
    rois.truncate(4);
    let source = fs::read(project.join(format!("assets/{}.glb", a.identity.sha256))).unwrap();
    let n = u32::from_le_bytes(source[12..16].try_into().unwrap()) as usize;
    let original: Value = serde_json::from_slice(&source[20..20 + n]).unwrap();
    let bin = &source[28 + n..];
    for mode in ["near-removed", "draw-reordered"] {
        let dest = out().join(mode);
        copy(&project, &dest);
        let mut j = original.clone();
        if mode == "near-removed" {
            j["nodes"][5].as_object_mut().unwrap().remove("mesh");
        } else {
            j["scenes"][0]["nodes"] = json!([5, 0, 1, 2, 3, 4]);
        }
        let mut jb = serde_json::to_vec(&j).unwrap();
        while jb.len() % 4 != 0 {
            jb.push(b' ');
        }
        let mut raw = b"glTF".to_vec();
        raw.extend(2u32.to_le_bytes());
        raw.extend(((28 + jb.len() + bin.len()) as u32).to_le_bytes());
        raw.extend((jb.len() as u32).to_le_bytes());
        raw.extend(b"JSON");
        raw.extend(jb);
        raw.extend((bin.len() as u32).to_le_bytes());
        raw.extend([66, 73, 78, 0]);
        raw.extend(bin);
        let sha = agp::renderer::capture::sha256_hex(&raw);
        let mut doc = h.editor.document.clone();
        let mut asset = doc.assets[3].clone();
        asset.sha256 = sha.clone();
        asset.byte_length = raw.len();
        let closure = asset.closure.as_mut().unwrap();
        closure.id = agp::renderer::capture::sha256_hex(
            &serde_json::to_vec(&("autographics.textured/1", &sha, raw.len(), &closure.images))
                .unwrap(),
        );
        doc.objects[3].resource = Some(asset.key());
        doc.assets[3] = asset;
        fs::remove_file(dest.join(format!("assets/{}.glb", a.identity.sha256))).unwrap();
        fs::write(dest.join(format!("assets/{sha}.glb")), raw).unwrap();
        fs::write(
            dest.join("scene.agscene"),
            serde_json::to_vec(&doc).unwrap(),
        )
        .unwrap();
        let mut control = load(&dest.join("scene.agscene"));
        control.frame(None).unwrap();
        let control_vp = match control.rt.content(control.three).unwrap() {
            agp::host::surface_runtime::SurfaceContent::Scene3d(c) => c.view_proj,
            _ => unreachable!(),
        };
        assert_eq!(
            control_vp, vp,
            "depth controls must share the public camera and pixel coordinates"
        );
        let (_, png, cw, ch) = control.rt.capture(control.three, mode).unwrap();
        assert_eq!((w, height), (cw, ch));
        fs::write(out().join(format!("public-depth-{mode}.png")), &png).unwrap();
        let (_, _, other) = rgba(&png);
        for &(x, y) in &rois {
            let at = ((y * w + x) * 4) as usize;
            let error = (0..3)
                .map(|k| pixels[at + k].abs_diff(other[at + k]))
                .max()
                .unwrap();
            if mode == "near-removed" {
                assert!(
                    error > 10,
                    "removing near face must reveal distinct far texel at {x},{y}; error{error}"
                );
            } else {
                assert!(
                    error <= 2,
                    "normal-project depth must survive reversed draw order {x},{y}; error{error}"
                );
            }
        }
    }
    json!({"normal_project_overlap_rois":rois,"cpu_projected_nearest_mesh":5,"far_mesh":2,"near_removed_rejected":true,"reordered_nodes_preserve_pixels":true})
}
fn numerical(rows: &mut Vec<Value>) {
    let h = load(&item().join("textures/scene.agscene"));
    let a = &h.editor.assets[&h.editor.document.assets[3].key()];
    let m = &a.model;
    let gpu = GpuDevice::new().unwrap();
    let mut pipeline = MeshPipeline::new(&gpu, OffscreenTarget::FORMAT).unwrap();
    let target = OffscreenTarget::new(&gpu, 64, 64).unwrap();
    let mut maximum = 0;
    let mut images = vec![];
    for i in 0..6 {
        let mut store = MeshStore::default();
        store.get_or_upload(&gpu, m, i).unwrap();
        let light = LightDef {
            dir_to_light: if i == 4 { -Vec3::Z } else { Vec3::Z },
            color: [1.; 3],
            energy: 0.5,
            shadow_vp: Mat4::IDENTITY,
            shadow_bias: 0.0005,
        };
        let vp = if i == 5 {
            Mat4::from_translation(Vec3::new(-4.0, -1.7, -0.35))
        } else {
            Mat4::from_translation(Vec3::new(
                -((i % 3) as f32) * 2.4,
                -((i / 3) as f32) * 2.4,
                0.,
            ))
        };
        let inst = MeshInstance {
            mesh: (m.source_sha256.clone(), m.meshes[i].name.clone()),
            model: Mat4::IDENTITY,
        };
        let draw = |pipe: &mut MeshPipeline, store: &MeshStore, instances: &[MeshInstance]| {
            pipe.render(
                &gpu,
                target.view(),
                64,
                64,
                [0., 0., 0., 1.],
                &vp,
                &light,
                store,
                instances,
                false,
            );
            capture_png(&gpu, &target).unwrap()
        };
        let (png, pixels) = draw(&mut pipeline, &store, &[inst]);
        fs::write(out().join(format!("uv-{i}.png")), png).unwrap();
        let probes = [(5, 9), (17, 25), (42, 51), (60, 2)];
        for (x, y) in probes {
            let got = pixels.get_pixel(x, y).0;
            let e = ref_pixel(x, y, i);
            let error = (0..3).map(|k| got[k].abs_diff(e[k])).max().unwrap();
            maximum = maximum.max(error);
            assert!(error <= 2, "primitive{i} {x},{y} {got:?} vs {e:?}");
        }
        images.push(pixels.clone());
        if i == 1 {
            let mut rejected = 0;
            for mode in 0..3 {
                let mut wrong = m.clone();
                wrong.source_sha256 = format!("g10-negative-{mode}");
                let v = wrong.meshes[1].visual.as_mut().unwrap();
                if mode == 0 {
                    v.uv = vec![[0., 1.], [1., 1.], [1., 0.], [0., 0.]];
                } else if mode == 1 {
                    v.uv.fill([0.125; 2]);
                } else {
                    v.image = None;
                }
                let mut bad = MeshStore::default();
                bad.get_or_upload(&gpu, &wrong, 1).unwrap();
                let (_, p) = draw(
                    &mut pipeline,
                    &bad,
                    &[MeshInstance {
                        mesh: (wrong.source_sha256.clone(), wrong.meshes[1].name.clone()),
                        model: Mat4::IDENTITY,
                    }],
                );
                assert!(
                    probes
                        .iter()
                        .filter(|&&(x, y)| {
                            let e = ref_pixel(x, y, 1);
                            (0..3).any(|k| p.get_pixel(x, y).0[k].abs_diff(e[k]) > 10)
                        })
                        .count()
                        >= 3
                );
                rejected += 1;
            }
            row(
                rows,
                "uv_texture_negative_controls",
                json!({"remove_khr_frozen_uv_no_texture_rejected":rejected}),
            );
        }
    }
    assert_ne!(images[1], images[2]);
    assert_ne!(images[2], images[3]);
    row(
        rows,
        "uv_sampling_material_cpu_gpu",
        json!({"primitives":6,"probes":24,"max_error":maximum,"tolerance":2,"clamp_repeat_linear_differ":true}),
    );
    // Rear-facing primitive4 is actually visible. Culling it or reversing the light breaks its CPU oracle.
    // Depth comparison uses two actual fixture primitives and reversed submission order.
    let mut store = MeshStore::default();
    for i in [0, 1, 4] {
        store.get_or_upload(&gpu, m, i).unwrap();
    }
    let light = LightDef {
        dir_to_light: Vec3::Z,
        color: [1.; 3],
        energy: 0.5,
        shadow_vp: Mat4::IDENTITY,
        shadow_bias: 0.0005,
    };
    let front = || MeshInstance {
        mesh: (m.source_sha256.clone(), m.meshes[0].name.clone()),
        model: Mat4::from_translation(Vec3::new(0., 0., -0.2)),
    };
    let back = || MeshInstance {
        mesh: (m.source_sha256.clone(), m.meshes[1].name.clone()),
        model: Mat4::from_translation(Vec3::new(-2.4, 0., 0.2)),
    };
    let draw = |pipe: &mut MeshPipeline, instances: &[MeshInstance]| {
        pipe.render(
            &gpu,
            target.view(),
            64,
            64,
            [0., 0., 0., 1.],
            &Mat4::IDENTITY,
            &light,
            &store,
            instances,
            false,
        );
        capture_png(&gpu, &target).unwrap().1
    };
    let a = draw(&mut pipeline, &[back(), front()]);
    let b = draw(&mut pipeline, &[front(), back()]);
    assert_eq!(a, b);
    assert_eq!(a, images[0]);
    assert_ne!(a, draw(&mut pipeline, &[back()]));
    // Single-sided control for the exact rear-face geometry must disappear.
    let mut culled = m.clone();
    culled.source_sha256 = "g10-backface-culled".into();
    culled.meshes[4].visual.as_mut().unwrap().double_sided = false;
    let mut bad = MeshStore::default();
    bad.get_or_upload(&gpu, &culled, 4).unwrap();
    pipeline.render(
        &gpu,
        target.view(),
        64,
        64,
        [0., 0., 0., 1.],
        &Mat4::from_translation(Vec3::new(-2.4, -2.4, 0.)),
        &light,
        &bad,
        &[MeshInstance {
            mesh: (culled.source_sha256.clone(), culled.meshes[4].name.clone()),
            model: Mat4::IDENTITY,
        }],
        false,
    );
    let c = capture_png(&gpu, &target).unwrap().1;
    assert!(c.pixels().all(|p| p.0 == [0, 0, 0, 255]));
    row(
        rows,
        "double_sided_and_depth",
        json!({"public_project_depth":public_depth(),"backface_cpu_roi":4,"culling_control_refused":true,"depth_order_independent":true,"near_removed_differs":true}),
    );
}
fn original_and_closure(rows: &mut Vec<Value>) {
    let scene = item().join("textures/scene.agscene");
    let h = load(&scene);
    let mut results = vec![];
    for (i, name) in ["platform", "coin", "flag"].iter().enumerate() {
        let a = h.editor.assets[&h.editor.document.assets[i].key()].clone();
        let mut d = Document::empty(format!("g10-{name}"));
        d.schema = "autographics.scene/6".into();
        d.assets = vec![a.identity.clone()];
        let mut o = Object::new(1, Kind::Model);
        o.resource = Some(a.identity.key());
        d.objects.push(o);
        let mut r = Registry::new();
        r.insert(a.identity.key(), a.clone());
        let mut orig = Host::with_assets(d.clone(), r).unwrap();
        let before = hash(&mut orig, &format!("original-{name}"));
        let import = out().join(format!("import-{name}"));
        fs::create_dir_all(import.join("Textures")).unwrap();
        fs::write(import.join("model.glb"), a.bytes.as_ref()).unwrap();
        fs::copy(
            item().join("textures/checker-alt.png"),
            import.join("Textures/colormap.png"),
        )
        .unwrap();
        let changed = assets::import(&import.join("model.glb"), &Registry::new()).unwrap();
        assert_eq!(a.identity.sha256, changed.identity.sha256);
        assert_ne!(a.identity.key(), changed.identity.key());
        let mut both = Registry::new();
        both.insert(a.identity.key(), a.clone());
        let other = assets::import(&import.join("model.glb"), &both).unwrap();
        both.insert(other.identity.key(), other.clone());
        assert_eq!(both.len(), 2);
        // One actual GPU store receives both closures of the same original root.
        // A root-only cache key would reuse the first texture and fail this assertion.
        let gpu = GpuDevice::new().unwrap();
        let target = OffscreenTarget::new(&gpu, 64, 64).unwrap();
        let mut pipeline = MeshPipeline::new(&gpu, OffscreenTarget::FORMAT).unwrap();
        let mut store = MeshStore::default();
        store.get_or_upload(&gpu, &a.model, 0).unwrap();
        store.get_or_upload(&gpu, &changed.model, 0).unwrap();
        let mut lo = Vec3::splat(f32::INFINITY);
        let mut hi = Vec3::splat(f32::NEG_INFINITY);
        for p in &a.model.meshes[0].positions {
            lo = lo.min(Vec3::from(*p));
            hi = hi.max(Vec3::from(*p));
        }
        let half = ((hi - lo) * 0.5).max_element().max(0.01);
        let vp = Mat4::from_translation(Vec3::new(0., 0., 0.5))
            * Mat4::from_scale(Vec3::new(0.9 / half, 0.9 / half, 0.2 / half))
            * Mat4::from_translation(-(lo + hi) * 0.5);
        let light = LightDef {
            dir_to_light: Vec3::Z,
            color: [1.; 3],
            energy: 0.5,
            shadow_vp: Mat4::IDENTITY,
            shadow_bias: 0.0005,
        };
        let draw = |pipeline: &mut MeshPipeline, m: &agp::assets::ModelData| {
            pipeline.render(
                &gpu,
                target.view(),
                64,
                64,
                [0., 0., 0., 1.],
                &vp,
                &light,
                &store,
                &[MeshInstance {
                    mesh: (m.source_sha256.clone(), m.meshes[0].name.clone()),
                    model: Mat4::IDENTITY,
                }],
                false,
            );
            capture_png(&gpu, &target).unwrap().1
        };
        let original_pixels = draw(&mut pipeline, &a.model);
        let other_pixels = draw(&mut pipeline, &changed.model);
        assert_ne!(
            original_pixels, other_pixels,
            "{name}: shared GPU store must distinguish same-root closures"
        );
        assert_eq!(original_pixels, draw(&mut pipeline, &a.model));

        d.assets = vec![changed.identity.clone()];
        d.objects[0].resource = Some(changed.identity.key());
        let mut r = Registry::new();
        r.insert(changed.identity.key(), changed.clone());
        let mut other_host = Host::with_assets(d, r).unwrap();
        let after = hash(&mut other_host, &format!("other-image-{name}"));
        assert_ne!(before, after);
        results.push(json!({"original":name,"root":a.identity.sha256,"different_closures":true,"gpu_changed":true}));
    }
    row(rows, "originals_gpu_and_image_sensitive", json!(results));
    row(
        rows,
        "same_root_other_closure",
        json!({"original_roots":3,"cached_both_closures":true,"shared_gpu_store_distinguishes":true,"gpu_sensitive":true}),
    );
}
fn lifecycle(rows: &mut Vec<Value>) {
    let project = item().join("textures");
    let scene = project.join("scene.agscene");
    let main = project.join("main.at");
    let mut h = load(&scene);
    let cpu: usize = h.editor.assets.values().map(|a| a.cpu_bytes).sum();
    let gpu: usize = h.editor.assets.values().map(|a| a.gpu_bytes).sum();
    assert!(cpu <= 64 * 1024 * 1024 && gpu <= 64 * 1024 * 1024);
    let edit = h.editor.isolation_identity();
    let editing = hash(&mut h, "editing");
    start(&mut h, &main);
    let tick0 = hash(&mut h, "main-tick0");
    for _ in 0..4 {
        h.frame(None).unwrap();
    }
    assert_eq!(h.play.as_ref().unwrap().tick(), 0);
    step(&mut h);
    let tick1 = hash(&mut h, "main-tick1");
    let pose = h
        .play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .unwrap()
        .nodes
        .clone();
    assert_ne!(tick0, tick1);
    step(&mut h);
    let tick2 = hash(&mut h, "main-tick2-hidden");
    assert!(!h.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&3].visible);
    assert_eq!(
        h.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&2].translation[0],
        0.
    );
    assert_ne!(
        tick2, tick0,
        "coin returned to its initial x; only missing flag distinguishes tick2"
    );
    step(&mut h);
    assert!(h.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&3].visible);
    assert_eq!(hash(&mut h, "main-tick3-visible"), tick1);
    h.stop_play();
    assert_eq!(h.editor.isolation_identity(), edit);
    assert_eq!(hash(&mut h, "stopped"), editing);
    start(&mut h, &main);
    assert_eq!(hash(&mut h, "fresh-tick0"), tick0);
    h.stop_play();
    let resident = h.resource_snapshot();
    assert!(
        resident["asset_union"]["cpu_geometry_bytes"]
            .as_u64()
            .unwrap()
            <= 64 * 1024 * 1024
            && resident["asset_union"]["gpu_expected_bytes"]
                .as_u64()
                .unwrap()
                <= 64 * 1024 * 1024
    );
    row(
        rows,
        "pause_step_stop_fresh_run",
        json!({"asset_geometry_cpu_bytes":cpu,"asset_geometry_gpu_bytes":gpu,"asset_union":resident["asset_union"],"mesh_bytes":resident["mesh_bytes"],"paused_tick":0,"step_tick":1,"stop_exact_editor":true,"fresh_tick0_pixels":true}),
    );
    let mut alt = load(&scene);
    start(&mut alt, &project.join("main-alt.at"));
    step(&mut alt);
    let alt_pixels = hash(&mut alt, "alt-tick1");
    assert_ne!(alt_pixels, tick1);
    assert_ne!(
        alt.play.as_ref().unwrap().last.as_ref().unwrap().nodes,
        pose
    );
    let frozen = out().join("frozen.at");
    fs::write(&frozen, b"fn app_start() {}\nfn app_update(dt float) {}\n").unwrap();
    let mut freeze = load(&scene);
    start(&mut freeze, &frozen);
    step(&mut freeze);
    assert_ne!(hash(&mut freeze, "frozen-tick1"), tick1);
    alt.stop_play();
    freeze.stop_play();
    let missing = out().join("missing-visibility.at");
    let source = fs::read_to_string(&main).unwrap();
    let control = source
        .lines()
        .filter(|line| !line.contains("ag_set_visible"))
        .collect::<Vec<_>>()
        .join("\n");
    assert_ne!(source, control);
    fs::write(&missing, control).unwrap();
    let mut omitted = load(&scene);
    start(&mut omitted, &missing);
    step(&mut omitted);
    step(&mut omitted);
    assert!(omitted.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&3].visible);
    assert_ne!(
        hash(&mut omitted, "missing-visibility-tick2"),
        tick2,
        "missing visibility write must fail accepted hidden-state oracle"
    );
    omitted.stop_play();
    row(
        rows,
        "auto_main_alt_and_frozen_control",
        json!({"same_tick":1,"main_alt_pose_pixels_differ":true,"frozen_source_distinguished":true,"accepted_hidden_tick":2,"restored_visible_tick":3,"missing_visibility_write_rejected":true}),
    );
    for after in [false, true] {
        start(&mut h, &main);
        step(&mut h);
        let frame = format!("{:?}", h.play.as_ref().unwrap().last);
        let previous = hash(&mut h, "before-failure");
        h.fail_resource = !after;
        h.fail_after_asset_upload = after;
        h.play.as_mut().unwrap().single_step().unwrap();
        pump(&mut h);
        assert!(h.play.as_ref().unwrap().error.is_some());
        assert_eq!(format!("{:?}", h.play.as_ref().unwrap().last), frame);
        assert_eq!(hash(&mut h, "after-failure"), previous);
        h.fail_resource = false;
        h.fail_after_asset_upload = false;
        h.stop_play();
        start(&mut h, &main);
        step(&mut h);
        assert_eq!(hash(&mut h, "recovered"), tick1);
        h.stop_play();
    }
    row(
        rows,
        "failure_last_good_recovery",
        json!({"prepare_failure_stages":2,"full_frame_and_pixels_preserved":true,"exact_recovery":true}),
    );
    let saved = out().join("saved");
    copy(&project, &saved);
    let mut save = load(&saved.join("scene.agscene"));
    start(&mut save, &saved.join("main.at"));
    step(&mut save);
    assert_eq!(hash(&mut save, "pre-save-run"), tick1);
    save.stop_play();
    save.storage
        .save(&mut save.editor, &saved.join("scene.agscene"), Fault::None)
        .unwrap();
    drop(save);
    let relocated = out().join("reopened");
    if relocated.exists() {
        fs::remove_dir_all(&relocated).unwrap();
    }
    fs::rename(&saved, &relocated).unwrap();
    let mut reopened = load(&relocated.join("scene.agscene"));
    start(&mut reopened, &relocated.join("main.at"));
    step(&mut reopened);
    assert_eq!(hash(&mut reopened, "reopened-run"), tick1);
    step(&mut reopened);
    assert_eq!(hash(&mut reopened, "reopened-tick2-hidden"), tick2);
    assert!(!reopened.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&3].visible);
    step(&mut reopened);
    assert_eq!(hash(&mut reopened, "reopened-tick3-visible"), tick1);
    assert!(reopened.play.as_ref().unwrap().last.as_ref().unwrap().nodes[&3].visible);
    reopened.stop_play();
    // Cached Open must still reject a missing/corrupt dependency; exact restoration recovers.
    let img = reopened.editor.document.assets[0]
        .closure
        .as_ref()
        .unwrap()
        .images[0]
        .sha256
        .clone();
    let image = relocated.join(format!("assets/{img}.png"));
    let original = fs::read(&image).unwrap();
    fs::write(&image, b"bad PNG").unwrap();
    assert!(
        Storage::load_project(&relocated.join("scene.agscene"), &reopened.editor.assets).is_err()
    );
    fs::write(&image, &original).unwrap();
    let mut good = load(&relocated.join("scene.agscene"));
    start(&mut good, &relocated.join("main.at"));
    step(&mut good);
    assert_eq!(hash(&mut good, "restored-run"), tick1);
    row(
        rows,
        "save_close_reopen_run",
        json!({"saved_confirmed":true,"closed_moved_reopened":true,"run_pixels_equal":true,"reopened_hidden_visible_ticks":[2,3],"bad_cached_dependency_refused_and_repaired":true}),
    );
}
#[test]
fn g10a_real_auto_gpu_acceptance() {
    let mut rows = vec![];
    numerical(&mut rows);
    original_and_closure(&mut rows);
    lifecycle(&mut rows);
    assert_eq!(rows.len(), 9);
    fs::write(
        std::env::var("G10A_RECEIPT").unwrap(),
        serde_json::to_vec_pretty(&json!({"oracles":rows})).unwrap(),
    )
    .unwrap();
}
