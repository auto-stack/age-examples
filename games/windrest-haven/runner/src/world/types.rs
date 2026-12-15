//! Data types, constants, and zone physics/nav builders for WindRest Haven.

use super::*;

pub const ACTION_NONE: i32 = 0;
pub const ACTION_PLANT: i32 = 1;
pub const ACTION_WATER: i32 = 2;
pub const ACTION_HARVEST: i32 = 3;
pub const ACTION_TALK: i32 = 4;
pub const TALK_LINE_COUNT: usize = 3;

#[derive(Debug, Clone)]
pub struct FxParticle {
    pub sprite: &'static str,
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub gravity: f32,
    pub age: f32,
    pub max_age: f32,
    pub size: f32,
}

pub(super) fn terrain_family(key: &str) -> Option<&'static str> {
    if key.starts_with("dirt_") {
        Some("dirt")
    } else if key.starts_with("stone_") {
        Some("stone")
    } else if key.starts_with("water_") {
        Some("water")
    } else if key.starts_with("soil_dry_") || key.starts_with("soil_wet_") {
        Some("soil")
    } else if key.starts_with("wood_floor_") {
        Some("wood_floor")
    } else if key.starts_with("cave_floor_") {
        Some("cave_floor")
    } else {
        None
    }
}

pub(super) fn build_nav_grid_for_zone(zone: &VillageMap) -> AStarGrid2d {
    let mut nav = AStarGrid2d::new(
        [0, 0],
        [(zone.width as i32 - 1).max(0), (zone.height as i32 - 1).max(0)],
        false,
    );
    for c in &zone.water_colliders {
        let x0 = c[0].floor() as i32;
        let y0 = c[1].floor() as i32;
        let x1 = c[2].ceil() as i32;
        let y1 = c[3].ceil() as i32;
        for wy in y0..y1 {
            for wx in x0..x1 {
                nav.set_blocked([wx, wy], true);
            }
        }
    }
    for (y, row) in zone.ground.iter().enumerate() {
        for (x, tile_name) in row.iter().enumerate() {
            if tile_name.starts_with("stone_") || tile_name.starts_with("wood_floor_") {
                nav.set_cost([x as i32, y as i32], 0.5);
            }
        }
    }
    nav
}

pub(super) fn build_zone_physics(
    zone_name: &str,
    zone: &VillageMap,
    player_pos: [f32; 2],
) -> Result<(PhysicsWorld2d, BodyId2d), String> {
    let mut physics = PhysicsWorld2d::new([0.0, 0.0]);
    let player_body = physics.add_body(BodySpec2d {
        kind: BodyKind2d::Kinematic,
        pos: player_pos,
        shape: ColliderShape2d::Box {
            half_extents: [0.32, 0.225],
        },
        is_sensor: false,
        base_elevation: 0.0,
        height: 1.0,
        tag: "player".into(),
    })?;

    let mw = zone.width as f32;
    let mh = zone.height as f32;
    for (tag, pos, he) in [
        ("wall_w", [0.25, mh * 0.5], [0.25, mh * 0.5]),
        ("wall_e", [mw - 0.25, mh * 0.5], [0.25, mh * 0.5]),
        ("wall_n", [mw * 0.5, 0.40], [mw * 0.5, 0.40]),
        ("wall_s", [mw * 0.5, mh - 0.08], [mw * 0.5, 0.08]),
    ] {
        physics.add_body(BodySpec2d {
            kind: BodyKind2d::Static,
            pos,
            shape: ColliderShape2d::Box { half_extents: he },
            is_sensor: false,
            base_elevation: 0.0,
            height: 0.0,
            tag: tag.into(),
        })?;
    }

    let mut solid_cells = Vec::new();
    for c in &zone.water_colliders {
        let x0 = c[0].floor() as i32;
        let y0 = c[1].floor() as i32;
        let x1 = c[2].ceil() as i32;
        let y1 = c[3].ceil() as i32;
        for wy in y0..y1 {
            for wx in x0..x1 {
                solid_cells.push([wx, wy]);
            }
        }
    }
    let merged = merge_solid_cells(&solid_cells);
    physics.add_merged_tile_colliders(&merged, 1.0, 1.0, 0.0, 0.0, "zone_wall_or_water")?;

    for ent in &zone.entities {
        if let Some(c) = ent.coll {
            let hw = ((c[2] - c[0]) * 0.5).max(0.02);
            let hh = ((c[3] - c[1]) * 0.5).max(0.02);
            let cx = (c[0] + c[2]) * 0.5;
            let cy = (c[1] + c[3]) * 0.5;
            let height = if ent.sprite.contains("fence") { 0.55 } else { 0.0 };
            physics.add_body(BodySpec2d {
                kind: BodyKind2d::Static,
                pos: [cx, cy],
                shape: ColliderShape2d::Box { half_extents: [hw, hh] },
                is_sensor: false,
                base_elevation: 0.0,
                height,
                tag: if ent.sprite.is_empty() {
                    "collider".to_string()
                } else {
                    ent.sprite.clone()
                },
            })?;
        }
    }
    if zone_name == "spirit_cave" {
        physics.add_area(PhysicsArea2dSpec {
            name: "spirit_cave_reverb".into(),
            pos: [mw * 0.5, mh * 0.5],
            shape: ColliderShape2d::Box {
                half_extents: [mw * 0.48, mh * 0.48],
            },
            priority: 2,
            space_override: SpaceOverrideMode2d::Replace,
            gravity_override: None,
            gravity_is_point: false,
            gravity_point_center: [0.0, 0.0],
            gravity_point_strength: 0.0,
            linear_damp_override: Some(0.20),
            audio_bus_override: Some("CaveReverb".into()),
        })?;
    } else if zone_name == "farm" {
        physics.add_area(PhysicsArea2dSpec {
            name: "farm_creek_damp".into(),
            pos: [16.5, 11.2],
            shape: ColliderShape2d::Box {
                half_extents: [4.2, 2.8],
            },
            priority: 1,
            space_override: SpaceOverrideMode2d::Replace,
            gravity_override: None,
            gravity_is_point: false,
            gravity_point_center: [0.0, 0.0],
            gravity_point_strength: 0.0,
            linear_damp_override: Some(0.45),
            audio_bus_override: Some("WaterDamp".into()),
        })?;
    }
    Ok((physics, player_body))
}

#[derive(Debug, Clone, Deserialize)]
pub struct AtlasEntry {
    pub atlas: String,
    pub rect: [u32; 4],
    pub world_size: [f32; 2],
}

#[derive(Debug, Clone, Deserialize)]
pub struct AtlasFileInfo {
    pub sha256: String,
    pub bytes: usize,
    pub size: [u32; 2],
}

#[derive(Debug, Clone, Deserialize)]
pub struct ExtraAtlasManifest {
    pub atlas: String,
    pub sha256: String,
    pub bytes: usize,
    pub width: u32,
    pub height: u32,
    pub sprites: HashMap<String, [u32; 4]>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct AtlasManifest {
    pub schema: String,
    pub tile_px: u32,
    pub atlases: HashMap<String, AtlasFileInfo>,
    pub sprites: HashMap<String, AtlasEntry>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct SpawnPoint {
    pub x: f32,
    pub y: f32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum CropKind {
    #[default]
    Rice,
    Tea,
    Radish,
    Berry,
}

impl CropKind {
    pub fn from_seed_id(id: &str) -> Option<Self> {
        match id {
            "rice_seed" => Some(Self::Rice),
            "tea_seed" => Some(Self::Tea),
            "radish_seed" => Some(Self::Radish),
            "berry_seed" => Some(Self::Berry),
            _ => None,
        }
    }

    pub fn seed_item_id(self) -> &'static str {
        match self {
            Self::Rice => "rice_seed",
            Self::Tea => "tea_seed",
            Self::Radish => "radish_seed",
            Self::Berry => "berry_seed",
        }
    }

    pub fn harvest_item_id(self) -> &'static str {
        match self {
            Self::Rice => "fresh_rice",
            Self::Tea => "tea_leaf",
            Self::Radish => "jade_radish",
            Self::Berry => "peach_berry",
        }
    }

    pub fn stage_sprite(self, stage: u8) -> Option<&'static str> {
        match (self, stage) {
            (Self::Rice, 1) => Some("crop_rice_1"),
            (Self::Rice, 2) => Some("crop_rice_2"),
            (Self::Rice, 3) => Some("crop_rice_3"),
            (Self::Tea, 1) => Some("crop_tea_1"),
            (Self::Tea, 2) => Some("crop_tea_2"),
            (Self::Tea, 3) => Some("crop_tea_3"),
            (Self::Radish, 1) => Some("crop_radish_1"),
            (Self::Radish, 2) => Some("crop_radish_2"),
            (Self::Radish, 3) => Some("crop_radish_3"),
            (Self::Berry, 1) => Some("crop_berry_1"),
            (Self::Berry, 2) => Some("crop_berry_2"),
            (Self::Berry, 3) => Some("crop_berry_3"),
            _ => None,
        }
    }
}

#[derive(Debug, Clone, Deserialize)]
pub struct FarmPlot {
    pub tx: usize,
    pub ty: usize,
    pub stage: u8, // 0=empty, 1=sprout, 2=leaf, 3=ripe
    pub watered: bool,
    pub age: f32,
    #[serde(default)]
    pub crop_kind: CropKind,
}

#[derive(Debug, Clone, Deserialize)]
pub struct MapEntity {
    pub sprite: String,
    pub x: f32,
    pub foot_y: f32,
    pub w: f32,
    pub h: f32,
    pub coll: Option<[f32; 4]>,
    #[serde(default)]
    pub is_bridge: bool,
    pub shadow: Option<[f32; 2]>,
    pub lantern: Option<[f32; 2]>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct VillageMap {
    pub schema: String,
    pub width: usize,
    pub height: usize,
    pub spawn: SpawnPoint,
    #[serde(default)]
    pub under_ground: Vec<Vec<String>>,
    pub ground: Vec<Vec<String>>,
    pub plots: Vec<FarmPlot>,
    pub entities: Vec<MapEntity>,
    pub water_colliders: Vec<[f32; 4]>,
}

#[derive(Debug, Clone, Deserialize)]
pub(super) struct WorldMapsBundle {
    pub(super) schema: String,
    pub(super) zones: BTreeMap<String, VillageMap>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Facing {
    South,
    North,
    East,
    West,
}

impl Facing {
    pub(super) fn from_i32(v: i32) -> Self {
        match v {
            1 => Self::North,
            2 => Self::East,
            3 => Self::West,
            _ => Self::South,
        }
    }

    pub(super) fn as_i32(self) -> i32 {
        match self {
            Self::South => 0,
            Self::North => 1,
            Self::East => 2,
            Self::West => 3,
        }
    }

    pub fn unit(self) -> [f32; 2] {
        match self {
            Self::South => [0.0, 1.0],
            Self::North => [0.0, -1.0],
            Self::East => [1.0, 0.0],
            Self::West => [-1.0, 0.0],
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AudioEvent {
    Footstep(&'static str),
    Plant,
    Water,
    Harvest,
    TalkLine(usize),
    TalkClose,
    DuskChanged(bool),
    Jump,
    AttackSwing,
    OreMined,
    EnemyDefeated,
    ShopTrade,
    ZoneWarp,
    WeatherChanged,
    FishCast,
    FishCatch,
    GiftGiven,
    UiMove,
    AnimalPetted,
    ArtisanReady,
    DishCooked,
    FairJudged,
}

#[derive(Debug, Clone)]
pub struct CaveEnemy {
    pub id: String,
    pub kind: String,
    pub x: f32,
    pub y: f32,
    pub hp: i32,
    pub alive: bool,
}

#[derive(Debug, Clone)]
pub struct OreNode {
    pub id: String,
    pub x: f32,
    pub y: f32,
    pub hp: i32,
    pub mined: bool,
}

#[derive(Debug, Clone)]
pub struct ShopOffer {
    pub item_id: String,
    pub buy_price: u64,
}

#[derive(Debug, Clone)]
pub struct Petal {
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub phase: f32,
}

#[derive(Debug, Clone)]
pub struct LootDrop {
    pub sprite: &'static str,
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub elev: ElevationState,
    pub age: f32,
}

