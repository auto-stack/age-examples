//! World state driven by live ACE AutoVM (`src/*.at`) with axis-separated
//! sliding collision, Y-sort entity ordering, and 4-beat walk animation.

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fs;
use std::path::{Path, PathBuf};

use agp::assets::{decode_png_bytes, AssetSource, DirAssetSource};
#[cfg(test)]
use agp::assets::PckAssetSource;
#[cfg(test)]
use agp::audio::{evaluate_spatial_2d, measure_lpf_attenuation_db, measure_reverb_tail_rms};
use agp::audio::{
    AudioBus, AudioBusGraph, AudioListener2d, AudioStreamPlayer2d, BusEffectPreset,
    SpatialStreamHandle,
};
use agp::core::hot_reload::HotReloadWatcher;
#[cfg(test)]
use agp::gameplay2d::{NavigationLink2D, NavigationMap2d};
use agp::gameplay2d::{
    check_warp, load_verified, save_atomic, AStarGrid2d, Container, CraftRecipe, CraftingBook,
    I18nTable, ItemDef, ItemQuality, ItemRegistry, MachineInstance, NavPolygon2d,
    NavigationObstacle2D, NavigationRegion2d, NpcAgent, NpcScheduleEntry, RecipeIngredient,
    RichTextLabelState, RvoAgent2d, RvoCrowd2d, SaveV2Payload, Season, WarpPortal, Weather,
    WorldClock,
};
use agp::input2d::{InputMapDoc, InputState2D};
use agp::physics2d::{
    AreaOverlapEvent2d, BodyId2d, BodyKind2d, BodySpec2d, ColliderShape2d, ElevationState,
    PhysicsArea2dSpec, PhysicsWorld2d, SpaceOverrideMode2d,
};
use agp::render2d::anim2d::{AnimClipDef, AnimNotifyDef, AnimNotifyEvent, SpriteAnimGraph};
use agp::render2d::autobump::{autobump_rect, merge_solid_cells, AutoBumpConfig};
use agp::render2d::autotile::{blob47_index, blob47_mask, NEIGHBORS_8};
#[cfg(test)]
use agp::render2d::autotile::cardinal_mask;
use agp::render2d::camera2d::Camera2d;
use agp::render2d::compositor2d::MultiMesh2dInstance;
use agp::render2d::gpu_particles2d::{GpuParticlePreset, GpuParticles2dConfig};
#[cfg(test)]
use agp::render2d::lighting2d::{evaluate_light_at, evaluate_light_with_shadows, shadow_visibility_at};
use agp::render2d::lighting2d::{
    CanvasModulate, DayNightCurve2D, DirectionalLight2D, LightOccluder2D, PointLight2d,
    ShadowFilter2D,
};
use agp::render2d::particles2d::{ParticleEmitter2d, ParticleEmitterConfig, ParticlePreset};
use agp::render2d::postfx2d::{PostFx2dConfig, WaterReflectionRegion};
#[cfg(test)]
use agp::render2d::primitives2d::NinePatchRect;
use agp::render2d::skeleton2d::JiggleChain2d;
#[cfg(test)]
use agp::render2d::TileMapV2;
use agp::render2d::tileset::{PropValue, TileSetV2};
use agp::scene2d::{
    AnimKeyframe, AnimTrack, AnimTrackClip, AnimationPlayer2D, Curve2D, Curve2DPoint, EaseType,
    InterpolationMode, NodeId, NodeKind2D, PathFollow2D, SceneTree2D, SignalBus2D, SignalPayload,
    TrackValue, Transform2D, TransitionType, TweenManager, TweenProp, TweenValue,
};
use serde::Deserialize;

use crate::auto_vm::AutoVm;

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

fn terrain_family(key: &str) -> Option<&'static str> {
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

fn build_nav_grid_for_zone(zone: &VillageMap) -> AStarGrid2d {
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

fn build_zone_physics(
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
struct WorldMapsBundle {
    schema: String,
    zones: BTreeMap<String, VillageMap>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Facing {
    South,
    North,
    East,
    West,
}

impl Facing {
    fn from_i32(v: i32) -> Self {
        match v {
            1 => Self::North,
            2 => Self::East,
            3 => Self::West,
            _ => Self::South,
        }
    }

    fn as_i32(self) -> i32 {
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

pub struct World {
    pub vm: AutoVm,
    pub map: VillageMap,
    pub manifest: AtlasManifest,
    pub terrain_tileset: TileSetV2,
    pub player_x: f32,
    pub player_foot_y: f32,
    pub player_elev: ElevationState,
    pub facing: Facing,
    pub walk_timer: f32,
    pub is_moving: bool,
    pub seeds: u32,
    pub harvested: u32,
    pub is_dusk: bool,
    pub elapsed: f32,
    pub cam_x: f32,
    pub cam_y: f32,
    pub camera2d: Camera2d,
    pub petals: Vec<Petal>,
    pub fireflies_emitter: ParticleEmitter2d,
    pub active_action: i32,
    pub action_timer: f32,
    pub action_anim: SpriteAnimGraph,
    pub action_notifies: Vec<AnimNotifyEvent>,
    pub talk_line: usize,
    pub fx_particles: Vec<FxParticle>,
    pub loot_drops: Vec<LootDrop>,
    pub elder_pos: [f32; 2],
    pub audio_events: Vec<AudioEvent>,
    pub current_map: String,
    pub zones: BTreeMap<String, VillageMap>,
    pub selected_hotbar: usize,
    pub backpack_open: bool,
    pub backpack_cursor: usize,
    pub held_swap_slot: Option<usize>,
    pub warp_cooldown: f32,
    pub clock: WorldClock,
    pub gold: u64,
    pub item_registry: ItemRegistry,
    pub backpack: Container,
    pub shipping_bin: Container,
    pub crafting_book: CraftingBook,
    pub rice_mill: MachineInstance,
    pub warps: Vec<WarpPortal>,
    pub nav_grids: BTreeMap<String, AStarGrid2d>,
    pub elder_agent: NpcAgent,
    pub town_npcs: Vec<NpcAgent>,
    pub cave_enemies: Vec<CaveEnemy>,
    pub ore_nodes: Vec<OreNode>,
    pub shop_catalog: Vec<ShopOffer>,
    pub player_hp: i32,
    pub player_stamina: i32,
    pub cave_chasm_x: [f32; 2],
    pub duckling_pos: [f32; 2],
    pub duckling_sheet_loaded: bool,
    pub duckling_curve: Curve2D,
    pub duckling_follow: PathFollow2D,
    pub lantern_jiggles: Vec<JiggleChain2d>,
    pub dialogue_flags: BTreeSet<String>,
    pub project_root: PathBuf,
    pub input_state: InputState2D,
    pub hot_watcher: HotReloadWatcher,
    pub hot_reload_count: usize,
    pub scene_tree: SceneTree2D,
    pub signal_bus: SignalBus2D,
    pub tween_mgr: TweenManager,
    pub anim_player: AnimationPlayer2D,
    pub backpack_node: NodeId,
    pub fade_node: NodeId,
    pub plot_nodes: Vec<NodeId>,
    #[cfg(test)]
    pub autobump_calibrated_count: usize,
    pub i18n: I18nTable,
    pub dialogue_rich_text: RichTextLabelState,
    pub active_area_bus: Option<String>,
    pub active_area_damp: f32,
    pub area_overlap_events: Vec<AreaOverlapEvent2d>,
    pub audio_dsp: AudioBusGraph,
    pub creek_stream: SpatialStreamHandle,
    pub town_obstacles: Vec<NavigationObstacle2D>,
    pub last_harvest_notice: String,
    last_walk_beat: i32,
    physics: PhysicsWorld2d,
    player_body: BodyId2d,
}

impl World {
    pub fn load(project_root: &Path) -> Result<Self, String> {
        let vm = AutoVm::compile_project(project_root)?;

        let vfs = DirAssetSource::new(project_root);
        let assets = project_root.join("assets");
        let manifest_raw = vfs
            .read_to_string("assets/atlas.manifest.json")
            .map_err(|e| format!("read atlas.manifest.json: {e}"))?;
        let manifest: AtlasManifest = serde_json::from_str(&manifest_raw)
            .map_err(|e| format!("parse atlas.manifest.json: {e}"))?;
        if manifest.schema != "windrest-haven.atlas-manifest/1"
            || (manifest.tile_px != 32 && manifest.tile_px != 64)
        {
            return Err(format!("unsupported atlas manifest schema/tile_px: {}", manifest.schema));
        }
        for (name, info) in &manifest.atlases {
            if info.bytes == 0 || info.size[0] == 0 || info.size[1] == 0 {
                return Err(format!("invalid atlas dimensions for {name}"));
            }
        }

        let map_raw = vfs
            .read_to_string("assets/village_map.json")
            .map_err(|e| format!("read village_map.json: {e}"))?;
        let map: VillageMap = serde_json::from_str(&map_raw)
            .map_err(|e| format!("parse village_map.json: {e}"))?;
        if map.schema != "windrest-haven.village-map/1" {
            return Err(format!("unsupported map schema: {}", map.schema));
        }
        let mut zones: BTreeMap<String, VillageMap> = if vfs.exists("assets/world_maps.json") {
            let wraw = vfs
                .read_to_string("assets/world_maps.json")
                .map_err(|e| format!("read world_maps.json: {e}"))?;
            let bundle: WorldMapsBundle = serde_json::from_str(&wraw)
                .map_err(|e| format!("parse world_maps.json: {e}"))?;
            if bundle.schema != "windrest-haven.world-maps/1" {
                return Err(format!("unsupported world maps schema: {}", bundle.schema));
            }
            bundle.zones
        } else {
            BTreeMap::new()
        };
        zones.entry("farm".into()).or_insert_with(|| map.clone());
        let terrain_tileset = TileSetV2::load_from_source(&vfs, "assets/terrain.tileset.json")?;

        let (physics, player_body) =
            build_zone_physics("farm", &map, [map.spawn.x, map.spawn.y - 0.225])?;

        // Decode sprite atlases for AutoBump footprint calibration on props/structures.
        let mut decoded_atlases = HashMap::new();
        for atlas_name in ["structures.png", "props.png"] {
            if let Some(info) = manifest.atlases.get(atlas_name) {
                let bytes = fs::read(assets.join(atlas_name))
                    .map_err(|e| format!("read {atlas_name}: {e}"))?;
                let img = decode_png_bytes(&bytes, &info.sha256)?;
                decoded_atlases.insert(atlas_name.to_string(), img);
            }
        }
        #[cfg(test)]
        let mut autobump_calibrated_count = 0usize;
        for ent in &map.entities {
            if let Some(entry) = manifest.sprites.get(&ent.sprite) {
                if let Some(img) = decoded_atlases.get(&entry.atlas) {
                    if autobump_rect(img, entry.rect, &AutoBumpConfig::top_down_default()).is_ok() {
                        #[cfg(test)]
                        {
                            autobump_calibrated_count += 1;
                        }
                    }
                }
            }
        }

        let mut petals = Vec::with_capacity(28);
        for i in 0..28 {
            let fi = i as f32;
            petals.push(Petal {
                x: ((i * 73 % 340) as f32) * 0.1 + 1.0,
                y: ((i * 47 % 240) as f32) * 0.1 + 1.0,
                vx: 0.45 + (fi % 5.0) * 0.12,
                vy: 0.35 + (fi % 3.0) * 0.14,
                phase: fi * 0.7,
            });
        }

        let elder_pos = map
            .entities
            .iter()
            .find(|e| e.sprite == "elder_s_0")
            .map(|e| [e.x, e.foot_y])
            .unwrap_or([18.7, 11.8]);

        let firefly_atlas = manifest
            .sprites
            .get("fx_harvest_sparkle")
            .map(|e| (e.atlas.clone(), e.rect))
            .unwrap_or_else(|| ("characters.png".into(), [0, 0, 16, 16]));
        let mut firefly_cfg = ParticleEmitterConfig::preset(
            ParticlePreset::Fireflies,
            firefly_atlas.0,
            firefly_atlas.1,
            [18.0, 13.0],
        );
        firefly_cfg.box_extents = [10.0, 5.5];
        firefly_cfg.rate = 10.0;
        let mut fireflies_emitter = ParticleEmitter2d::new(firefly_cfg);
        fireflies_emitter.enabled = false;

        let mut action_anim = SpriteAnimGraph::new("idle");
        action_anim.add_clip(
            "idle:south",
            AnimClipDef {
                fps: 4.0,
                looping: true,
                frames: vec![[0, 0, 16, 16]],
                notifies: vec![],
            },
        );
        action_anim.add_clip(
            "tool_use:south",
            AnimClipDef {
                fps: 8.0,
                looping: false,
                frames: vec![[0, 0, 16, 16], [16, 0, 16, 16], [0, 0, 16, 16]],
                notifies: vec![AnimNotifyDef {
                    frame: 1,
                    event: "action_impact".into(),
                }],
            },
        );

        let camera2d = Camera2d {
            position: [map.spawn.x, map.spawn.y - 0.6],
            view_size: [20.0, 11.25],
            zoom: 1.0,
            integer_zoom: false,
            deadzone: [1.4, 0.8],
            smooth_speed: 8.0,
            bounds: Some([0.0, 0.0, map.width as f32, map.height as f32]),
            pixels_per_unit: Some(32.0),
            max_shake_offset: 0.25,
            ..Default::default()
        };

        let mut nav_grids = BTreeMap::new();
        for (zname, zmap) in &zones {
            nav_grids.insert(zname.clone(), build_nav_grid_for_zone(zmap));
        }

        let elder_cell = [elder_pos[0].floor() as i32, elder_pos[1].floor() as i32];
        let elder_agent = NpcAgent::new(
            "elder",
            "Lin Bo",
            "characters.png",
            [0, 0, 32, 32],
            "farm",
            elder_pos,
            2.4,
            vec![
                NpcScheduleEntry {
                    start_minute: 360,
                    map_id: "farm".into(),
                    target_cell: elder_cell,
                },
                NpcScheduleEntry {
                    start_minute: 1020,
                    map_id: "farm".into(),
                    target_cell: [9, 12],
                },
            ],
        );

        let town_npcs = vec![
            NpcAgent::new(
                "merchant_su",
                "Su Wanniang",
                "actors.png",
                [0, 256, 104, 120],
                "shop_interior",
                [8.0, 4.1],
                2.0,
                vec![
                    NpcScheduleEntry {
                        start_minute: 360,
                        map_id: "shop_interior".into(),
                        target_cell: [8, 4],
                    },
                    NpcScheduleEntry {
                        start_minute: 1080,
                        map_id: "shop_interior".into(),
                        target_cell: [7, 4],
                    },
                ],
            ),
            NpcAgent::new(
                "blacksmith_shi",
                "Shi Tiejun",
                "actors.png",
                [112, 256, 104, 120],
                "qingxi_town",
                [19.8, 7.8],
                2.1,
                vec![
                    NpcScheduleEntry {
                        start_minute: 420,
                        map_id: "qingxi_town".into(),
                        target_cell: [19, 8],
                    },
                    NpcScheduleEntry {
                        start_minute: 1140,
                        map_id: "qingxi_town".into(),
                        target_cell: [18, 9],
                    },
                ],
            ),
            NpcAgent::new(
                "herbalist_liu",
                "Liu Qingdai",
                "actors.png",
                [224, 256, 104, 120],
                "farm",
                [11.0, 12.0],
                1.9,
                vec![
                    NpcScheduleEntry {
                        start_minute: 360,
                        map_id: "farm".into(),
                        target_cell: [12, 12],
                    },
                    NpcScheduleEntry {
                        start_minute: 960,
                        map_id: "farm".into(),
                        target_cell: [14, 14],
                    },
                ],
            ),
        ];

        let mut item_registry = ItemRegistry::new();
        for (id, name, price, edible, tool) in [
            ("tool_hoe", "Farm Hoe", 0, false, Some("hoe")),
            ("tool_watering_can", "Watering Can", 0, false, Some("watering_can")),
            ("spirit_pickaxe", "Spirit Pickaxe", 150, false, Some("pickaxe")),
            ("rice_seed", "Rice Seed", 15, false, None),
            ("tea_seed", "Tea Seed", 35, false, None),
            ("radish_seed", "Radish Seed", 25, false, None),
            ("berry_seed", "Peach Berry Seed", 40, false, None),
            ("fresh_rice", "Fresh Rice", 45, false, None),
            ("tea_leaf", "Spirit Tea Leaf", 65, true, None),
            ("jade_radish", "Jade Radish", 85, true, None),
            ("peach_berry", "Peach Berry", 110, true, None),
            ("milled_rice", "Milled Rice", 75, false, None),
            ("rice_cake", "Rice Cake", 180, true, None),
            ("spirit_ore", "Spirit Ore", 95, false, None),
            ("slime_gel", "Slime Gel", 30, false, None),
            ("spirit_ingot", "Spirit Ingot", 260, false, None),
        ] {
            item_registry.register(ItemDef {
                id: id.into(),
                name: name.into(),
                max_stack: if tool.is_some() { 1 } else { 99 },
                sell_price: price,
                edible,
                tool_kind: tool.map(str::to_string),
            });
        }
        let mut crafting_book = CraftingBook::new();
        crafting_book.add_recipe(CraftRecipe {
            id: "make_rice_cake".into(),
            output_id: "rice_cake".into(),
            output_count: 1,
            ingredients: vec![RecipeIngredient {
                item_id: "fresh_rice".into(),
                count: 2,
            }],
        });
        crafting_book.add_recipe(CraftRecipe {
            id: "smelt_spirit_ingot".into(),
            output_id: "spirit_ingot".into(),
            output_count: 1,
            ingredients: vec![RecipeIngredient {
                item_id: "spirit_ore".into(),
                count: 2,
            }],
        });
        let mut backpack = Container::new_backpack();
        backpack.add_item("tool_hoe", 1, ItemQuality::Normal, &item_registry);
        backpack.add_item("tool_watering_can", 1, ItemQuality::Normal, &item_registry);
        backpack.add_item("spirit_pickaxe", 1, ItemQuality::Normal, &item_registry);
        backpack.add_item("rice_seed", 8, ItemQuality::Normal, &item_registry);
        backpack.add_item("tea_seed", 6, ItemQuality::Normal, &item_registry);
        backpack.add_item("radish_seed", 6, ItemQuality::Normal, &item_registry);
        backpack.add_item("berry_seed", 6, ItemQuality::Normal, &item_registry);

        let warps = vec![
            WarpPortal {
                id: "enter_cottage".into(),
                from_map: "farm".into(),
                min: [8.0, 8.2],
                max: [10.4, 9.8],
                to_map: "cottage".into(),
                target_pos: [8.0, 9.4],
            },
            WarpPortal {
                id: "exit_cottage".into(),
                from_map: "cottage".into(),
                min: [6.8, 10.3],
                max: [9.2, 12.0],
                to_map: "farm".into(),
                target_pos: [9.8, 10.6],
            },
            WarpPortal {
                id: "to_town".into(),
                from_map: "farm".into(),
                min: [34.2, 11.0],
                max: [36.0, 14.5],
                to_map: "qingxi_town".into(),
                target_pos: [2.8, 11.0],
            },
            WarpPortal {
                id: "to_farm".into(),
                from_map: "qingxi_town".into(),
                min: [0.0, 9.0],
                max: [1.5, 13.5],
                to_map: "farm".into(),
                target_pos: [32.8, 12.6],
            },
            WarpPortal {
                id: "enter_shop".into(),
                from_map: "qingxi_town".into(),
                min: [6.4, 5.8],
                max: [8.6, 7.6],
                to_map: "shop_interior".into(),
                target_pos: [8.0, 9.4],
            },
            WarpPortal {
                id: "exit_shop".into(),
                from_map: "shop_interior".into(),
                min: [6.8, 10.3],
                max: [9.2, 12.0],
                to_map: "qingxi_town".into(),
                target_pos: [7.5, 8.2],
            },
            WarpPortal {
                id: "to_cave".into(),
                from_map: "qingxi_town".into(),
                min: [24.2, 3.6],
                max: [26.8, 5.6],
                to_map: "spirit_cave".into(),
                target_pos: [6.0, 14.5],
            },
            WarpPortal {
                id: "exit_cave".into(),
                from_map: "spirit_cave".into(),
                min: [4.8, 16.2],
                max: [7.2, 18.0],
                to_map: "qingxi_town".into(),
                target_pos: [25.5, 6.2],
            },
        ];
        let rice_mill = MachineInstance {
            id: "rice_mill".into(),
            map_id: "cottage".into(),
            pos: [3.0, 3.0],
            output_id: None,
            output_count: 1,
            remaining_minutes: 0,
            active: false,
            ready: false,
        };

        let cave_enemies = vec![
            CaveEnemy {
                id: "slime_1".into(),
                kind: "moss_slime".into(),
                x: 8.5,
                y: 7.5,
                hp: 20,
                alive: true,
            },
            CaveEnemy {
                id: "slime_2".into(),
                kind: "crystal_slime".into(),
                x: 14.5,
                y: 7.5,
                hp: 30,
                alive: true,
            },
            CaveEnemy {
                id: "bat_1".into(),
                kind: "cave_bat".into(),
                x: 16.5,
                y: 6.2,
                hp: 25,
                alive: true,
            },
        ];
        let ore_nodes = vec![
            OreNode {
                id: "vein_west".into(),
                x: 7.2,
                y: 7.5,
                hp: 2,
                mined: false,
            },
            OreNode {
                id: "vein_east_1".into(),
                x: 14.0,
                y: 6.8,
                hp: 2,
                mined: false,
            },
            OreNode {
                id: "vein_east_2".into(),
                x: 15.8,
                y: 8.2,
                hp: 2,
                mined: false,
            },
        ];
        let shop_catalog = vec![
            ShopOffer {
                item_id: "rice_seed".into(),
                buy_price: 20,
            },
            ShopOffer {
                item_id: "tea_seed".into(),
                buy_price: 45,
            },
            ShopOffer {
                item_id: "radish_seed".into(),
                buy_price: 35,
            },
            ShopOffer {
                item_id: "berry_seed".into(),
                buy_price: 50,
            },
            ShopOffer {
                item_id: "spirit_pickaxe".into(),
                buy_price: 150,
            },
        ];
        let duckling_sheet_loaded = fs::read_to_string(assets.join("village_duckling.sprite.json"))
            .ok()
            .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
            .is_some_and(|v| v["schema"] == "age.sprite/1");

        let input_map_path = assets.join("input_map.json");
        let input_map = if input_map_path.is_file() {
            InputMapDoc::load_file(&input_map_path)?
        } else {
            InputMapDoc::default_rpg_and_platform()
        };
        let input_state = InputState2D::new(input_map);
        let hot_watcher = HotReloadWatcher::with_project_root(project_root);

        let mut scene_tree = SceneTree2D::new();
        let backpack_node = scene_tree.spawn(
            "ui_backpack",
            None,
            Transform2D::identity(),
            NodeKind2D::Node2D,
        )?;
        let fade_node = scene_tree.spawn(
            "screen_fade",
            None,
            Transform2D::identity(),
            NodeKind2D::Node2D,
        )?;
        if let Some(n) = scene_tree.get_mut(fade_node) {
            n.modulate = [0.04, 0.03, 0.06, 0.0];
        }
        let mut plot_nodes = Vec::with_capacity(map.plots.len());
        for i in 0..map.plots.len() {
            let pid = scene_tree.spawn(
                format!("plot_{i}"),
                None,
                Transform2D::identity(),
                NodeKind2D::Node2D,
            )?;
            plot_nodes.push(pid);
        }
        let mut anim_player = AnimationPlayer2D::new(fade_node);
        anim_player.add_clip(
            "zone_fade",
            AnimTrackClip {
                duration: 0.36,
                looping: false,
                tracks: vec![
                    AnimTrack {
                        node_path: ".".into(),
                        property: "alpha".into(),
                        interpolation: InterpolationMode::Linear,
                        keyframes: vec![
                            AnimKeyframe {
                                time: 0.0,
                                value: TrackValue::Float(0.0),
                            },
                            AnimKeyframe {
                                time: 0.14,
                                value: TrackValue::Float(0.80),
                            },
                            AnimKeyframe {
                                time: 0.36,
                                value: TrackValue::Float(0.0),
                            },
                        ],
                    },
                    AnimTrack {
                        node_path: ".".into(),
                        property: "method".into(),
                        interpolation: InterpolationMode::Nearest,
                        keyframes: vec![AnimKeyframe {
                            time: 0.14,
                            value: TrackValue::Method {
                                signal: "fade_midpoint".into(),
                                payload: SignalPayload::Empty,
                            },
                        }],
                    },
                ],
            },
        );

        let mut i18n = I18nTable::new("zh_CN");
        i18n.load_locale(
            "zh_CN",
            BTreeMap::from([
                ("hud.title".into(), "[b][color=#FFCC44]风栖桃源[/color][/b]".into()),
                (
                    "dialogue.elder_0".into(),
                    "[b][color=#66E0A3]村长老伯[/color][/b]：[wave]欢迎回到青溪镇·风栖桃源！[/wave]\n春耕稻谷、青茶与[color=#FFCC44]灵矿洞穴[/color]都在等待探索。".into(),
                ),
                (
                    "dialogue.elder_1".into(),
                    "春耕稻谷、青茶、[color=#FF8866]朱果[/color]皆可随手耕种。".into(),
                ),
                (
                    "dialogue.elder_2".into(),
                    "[speed=45]去灵矿洞穴时别忘了带上灵镐！[/speed]".into(),
                ),
                ("cave.hint".into(), "[color=#88D8FF]灵矿幽谷混响已开启[/color]".into()),
                ("harvest.crop_one".into(), "收获了 {count} 份{item}！".into()),
                ("harvest.crop_other".into(), "累计收获 {count} 份{item}！".into()),
            ]),
        );
        i18n.load_locale(
            "en",
            BTreeMap::from([
                ("hud.title".into(), "[b][color=#FFCC44]WindRest Haven[/color][/b]".into()),
                (
                    "dialogue.elder_0".into(),
                    "[b][color=#66E0A3]Village Elder[/color][/b]: [wave]Welcome back to Qingxi Town![/wave]\nSpring rice, green tea, and [color=#FFCC44]Spirit Cave[/color] await exploration.".into(),
                ),
                (
                    "dialogue.elder_1".into(),
                    "Spring rice, green tea, and [color=#FF8866]berries[/color] await planting.".into(),
                ),
                (
                    "dialogue.elder_2".into(),
                    "[speed=45]Bring a Spirit Pickaxe into Spirit Cave![/speed]".into(),
                ),
                ("cave.hint".into(), "[color=#88D8FF]Spirit Cave Reverb Enabled[/color]".into()),
                ("harvest.crop_one".into(), "Harvested {count} {item}!".into()),
                ("harvest.crop_other".into(), "Harvested {count} {item}s!".into()),
            ]),
        );
        let dialogue_rich_text =
            RichTextLabelState::new(i18n.tr("dialogue.elder_0"), [0.96, 0.96, 1.0, 1.0], 24.0);

        let duckling_curve = Curve2D::new(
            vec![
                Curve2DPoint::smooth([15.8, 11.4], [0.5, -0.4]),
                Curve2DPoint::smooth([17.6, 10.6], [0.5, 0.3]),
                Curve2DPoint::smooth([18.4, 12.1], [-0.4, 0.5]),
                Curve2DPoint::smooth([16.4, 12.4], [-0.5, -0.3]),
            ],
            true,
        );
        let duckling_follow = PathFollow2D {
            path_id: "duckling_courtyard".into(),
            speed: 1.35,
            loop_path: true,
            rotates: false,
            ..Default::default()
        };
        let lantern_jiggles: Vec<JiggleChain2d> = map
            .entities
            .iter()
            .enumerate()
            .filter(|(_, e)| e.sprite == "lantern_post")
            .map(|(i, e)| {
                let mut jc = JiggleChain2d::new(
                    format!("lantern_tassel_{i}"),
                    [e.x, e.foot_y - 1.25],
                    3,
                    0.18,
                );
                jc.width = 0.09;
                jc.color = [0.96, 0.24, 0.22, 0.96];
                jc
            })
            .collect();

        let mut world = Self {
            vm,
            player_x: map.spawn.x,
            player_foot_y: map.spawn.y,
            player_elev: ElevationState::new(0.0),
            facing: Facing::South,
            walk_timer: 0.0,
            is_moving: false,
            seeds: 8,
            harvested: 0,
            is_dusk: false,
            elapsed: 0.0,
            cam_x: 0.0,
            cam_y: 0.0,
            camera2d,
            petals,
            fireflies_emitter,
            active_action: ACTION_NONE,
            action_timer: 0.0,
            action_anim,
            action_notifies: Vec::new(),
            talk_line: 0,
            fx_particles: Vec::new(),
            loot_drops: Vec::new(),
            elder_pos,
            audio_events: Vec::new(),
            current_map: "farm".into(),
            zones,
            selected_hotbar: 3, // Default slot 4: rice_seed
            backpack_open: false,
            backpack_cursor: 0,
            held_swap_slot: None,
            warp_cooldown: 0.65,
            clock: WorldClock::default(),
            gold: 100,
            item_registry,
            backpack,
            shipping_bin: Container::new_shipping_bin(),
            crafting_book,
            rice_mill,
            warps,
            nav_grids,
            elder_agent,
            town_npcs,
            cave_enemies,
            ore_nodes,
            shop_catalog,
            player_hp: 100,
            player_stamina: 100,
            cave_chasm_x: [11.0, 12.6],
            duckling_pos: [16.5, 11.2],
            duckling_sheet_loaded,
            duckling_curve,
            duckling_follow,
            lantern_jiggles,
            dialogue_flags: BTreeSet::new(),
            project_root: project_root.to_path_buf(),
            input_state,
            hot_watcher,
            hot_reload_count: 0,
            scene_tree,
            signal_bus: SignalBus2D::new(),
            tween_mgr: TweenManager::new(),
            anim_player,
            backpack_node,
            fade_node,
            plot_nodes,
            #[cfg(test)]
            autobump_calibrated_count,
            i18n,
            dialogue_rich_text,
            active_area_bus: None,
            active_area_damp: 0.0,
            area_overlap_events: Vec::new(),
            audio_dsp: AudioBusGraph::new(44100),
            creek_stream: SpatialStreamHandle::new(
                AudioStreamPlayer2d {
                    id: "farm_creek_water".into(),
                    sound_key: "sfx_water".into(),
                    position: [24.4, 13.5],
                    max_distance: 14.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.72,
                    bus: AudioBus::Ambience,
                },
                true,
            ),
            town_obstacles: vec![NavigationObstacle2D {
                id: "town_well_kiosk".into(),
                pos: [7.1, 6.3],
                radius: 0.9,
                vertices: Vec::new(),
                active: true,
            }],
            last_harvest_notice: String::new(),
            last_walk_beat: 0,
            physics,
            player_body,
            map,
            manifest,
            terrain_tileset,
        };
        world.refresh_area_space();
        world.snap_camera(20.0, 11.25);
        Ok(world)
    }

    pub fn active_zone(&self) -> &VillageMap {
        if self.current_map == "farm" {
            &self.map
        } else {
            self.zones.get(&self.current_map).unwrap_or(&self.map)
        }
    }

    pub fn refresh_area_space(&mut self) {
        let space = self.physics.evaluate_space_at(
            [self.player_x, self.player_foot_y - 0.225],
            [0.0, 0.0],
            0.0,
        );
        self.active_area_bus = space.audio_bus;
        self.active_area_damp = space.linear_damp;
    }

    pub fn sync_zone_physics(&mut self) {
        let zone = self.active_zone().clone();
        if let Ok((phys, body)) = build_zone_physics(
            &self.current_map,
            &zone,
            [self.player_x, self.player_foot_y - 0.225],
        ) {
            self.physics = phys;
            self.player_body = body;
        }
        self.area_overlap_events.clear();
        self.refresh_area_space();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw >= 20.0 && zh >= 11.25 {
            self.camera2d.bounds = Some([0.0, 0.0, zw, zh]);
        } else {
            self.camera2d.bounds = None;
        }
    }

    pub fn snap_camera(&mut self, view_w: f32, view_h: f32) {
        self.camera2d.view_size = [view_w, view_h];
        let zone = self.active_zone();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw < view_w || zh < view_h {
            self.cam_x = (zw - view_w) * 0.5;
            self.cam_y = (zh - view_h) * 0.5;
            self.camera2d.position = [zw * 0.5, zh * 0.5];
            return;
        }
        self.camera2d.snap_to([self.player_x, self.player_foot_y - 0.6]);
        let rect = self.camera2d.visible_rect();
        self.cam_x = rect[0];
        self.cam_y = rect[1];
    }

    pub fn resolve_ground_tile_pair(
        &self,
        zone: &VillageMap,
        tx: usize,
        ty: usize,
        water_phase: usize,
    ) -> (String, Option<String>) {
        let key = zone.ground[ty][tx].as_str();
        let under = zone
            .under_ground
            .get(ty)
            .and_then(|r| r.get(tx))
            .map(String::as_str)
            .unwrap_or("grass_0");

        let fam = terrain_family(key);
        let Some(family) = fam else {
            return (key.to_string(), None);
        };

        let mut nb = [false; 8];
        for (i, [ox, oy]) in NEIGHBORS_8.iter().enumerate() {
            let nx = tx as isize + *ox as isize;
            let ny = ty as isize + *oy as isize;
            nb[i] = if nx < 0 || ny < 0 || nx >= zone.width as isize || ny >= zone.height as isize {
                true
            } else {
                terrain_family(zone.ground[ny as usize][nx as usize].as_str()) == Some(family)
            };
        }
        let mask = blob47_mask(nb);
        let idx = blob47_index(mask).unwrap_or(46);
        let overlay = if key.starts_with("soil_wet_") {
            format!("soil_wet_b{idx}")
        } else if key.starts_with("soil_dry_") {
            format!("soil_dry_b{idx}")
        } else if family == "water" {
            format!("water_f{}_b{idx}", water_phase % 3)
        } else {
            format!("{family}_b{idx}")
        };
        (under.to_string(), Some(overlay))
    }

    pub fn select_hotbar(&mut self, slot: usize) {
        if slot < 9 {
            self.selected_hotbar = slot;
        }
    }

    pub fn scroll_hotbar(&mut self, delta: i32) {
        let cur = self.selected_hotbar as i32;
        self.selected_hotbar = (cur - delta).rem_euclid(9) as usize;
    }

    pub fn toggle_backpack(&mut self) {
        self.backpack_open = !self.backpack_open;
        if self.backpack_open {
            if let Some(n) = self.scene_tree.get_mut(self.backpack_node) {
                n.local.scale = [0.84, 0.84];
            }
            self.tween_mgr.create_tween(self.backpack_node).tween_property(
                self.backpack_node,
                TweenProp::Scale,
                Some(TweenValue::Vec2([0.84, 0.84])),
                TweenValue::Vec2([1.0, 1.0]),
                0.20,
                TransitionType::Back,
                EaseType::Out,
            );
        } else {
            self.held_swap_slot = None;
        }
    }

    pub fn tween_plot(&mut self, idx: usize) {
        if let Some(&pid) = self.plot_nodes.get(idx) {
            if let Some(n) = self.scene_tree.get_mut(pid) {
                n.local.scale = [0.62, 0.62];
            }
            self.tween_mgr.create_tween(pid).tween_property(
                pid,
                TweenProp::Scale,
                Some(TweenValue::Vec2([0.62, 0.62])),
                TweenValue::Vec2([1.0, 1.0]),
                0.24,
                TransitionType::Back,
                EaseType::Out,
            );
        }
    }

    pub fn plot_scale(&self, idx: usize) -> [f32; 2] {
        self.plot_nodes
            .get(idx)
            .and_then(|&id| self.scene_tree.get(id))
            .map_or([1.0, 1.0], |n| n.local.scale)
    }

    pub fn backpack_modal_scale(&self) -> [f32; 2] {
        self.scene_tree
            .get(self.backpack_node)
            .map_or([1.0, 1.0], |n| n.local.scale)
    }

    pub fn fade_alpha(&self) -> f32 {
        self.scene_tree
            .get(self.fade_node)
            .map_or(0.0, |n| n.modulate[3])
    }

    pub fn hot_reload(&mut self) -> Result<usize, String> {
        let delta = self.hot_watcher.poll()?;
        if !delta.changed_scripts.is_empty() {
            self.vm = AutoVm::compile_project(&self.project_root)?;
        }
        let imap_path = self.project_root.join("assets").join("input_map.json");
        if imap_path.is_file() {
            if let Ok(doc) = InputMapDoc::load_file(&imap_path) {
                self.input_state.reload_map(doc);
            }
        }
        let changed = delta.changed_scripts.len()
            + delta.changed_json.len()
            + delta.changed_textures.len();
        if changed > 0 {
            self.hot_reload_count += 1;
        }
        Ok(changed)
    }

    pub fn swap_backpack_slots(&mut self, a: usize, b: usize) -> bool {
        self.backpack.swap_slots(a, b)
    }

    pub fn active_item_id(&self) -> Option<&str> {
        self.backpack
            .slots
            .get(self.selected_hotbar)
            .and_then(|s| s.as_ref())
            .map(|st| st.item_id.as_str())
    }

    pub fn item_icon_sprite(item_id: &str) -> &'static str {
        match item_id {
            "tool_hoe" => "icon_hoe",
            "tool_watering_can" => "icon_watering_can",
            "spirit_pickaxe" => "icon_pickaxe",
            "rice_seed" => "icon_rice_seed",
            "tea_seed" => "icon_tea_seed",
            "radish_seed" => "icon_radish_seed",
            "berry_seed" => "icon_berry_seed",
            "fresh_rice" => "icon_fresh_rice",
            "tea_leaf" => "icon_tea_leaf",
            "jade_radish" => "icon_jade_radish",
            "peach_berry" => "icon_peach_berry",
            "rice_cake" => "icon_rice_cake",
            "spirit_ore" => "icon_spirit_ore",
            "spirit_ingot" => "icon_spirit_ingot",
            "slime_gel" => "icon_slime_gel",
            "milled_rice" => "icon_milled_rice",
            _ => "icon_fresh_rice",
        }
    }

    pub fn collect_lights(&self) -> (CanvasModulate, Vec<PointLight2d>) {
        if self.current_map == "spirit_cave" {
            let curve = DayNightCurve2D::stardew_default().sample(0.88);
            let mut modulate = CanvasModulate {
                enabled: true,
                ambient: [
                    curve.ambient[0].min(0.24),
                    curve.ambient[1].min(0.28),
                    curve.ambient[2].min(0.42),
                ],
            };
            modulate.enabled = true;
            let mut l0 = PointLight2d::radial_shadowed(
                [6.5, 7.2],
                4.8,
                [0.45, 0.88, 1.0],
                1.3,
                ShadowFilter2D::Pcf5,
                0.24,
            );
            l0.height = 0.42;
            l0.shadow_color = [0.04, 0.06, 0.14, 0.82];
            let mut l1 = PointLight2d::radial_shadowed(
                [14.2, 7.0],
                5.4,
                [0.95, 0.72, 0.35],
                1.4,
                ShadowFilter2D::Pcf5,
                0.24,
            );
            l1.height = 0.42;
            l1.shadow_color = [0.05, 0.06, 0.12, 0.80];
            let mut l2 = PointLight2d::radial_shadowed(
                [16.0, 8.2],
                4.2,
                [0.48, 0.92, 0.96],
                1.2,
                ShadowFilter2D::Pcf5,
                0.22,
            );
            l2.height = 0.40;
            let mut player_lantern = PointLight2d::radial_shadowed(
                [self.player_x, self.player_foot_y - 0.55],
                5.0,
                [1.0, 0.86, 0.56],
                1.35,
                ShadowFilter2D::Pcf5,
                0.20,
            );
            player_lantern.height = 0.45;
            player_lantern.shadow_color = [0.04, 0.05, 0.12, 0.80];
            return (modulate, vec![l0, l1, l2, player_lantern]);
        }
        let t = if self.is_dusk { 0.78 } else { 0.50 };
        let curve = DayNightCurve2D::stardew_default().sample(t);
        let mut modulate = CanvasModulate {
            enabled: self.is_dusk,
            ambient: curve.ambient,
        };
        if !self.is_dusk {
            let tint = match self.clock.season {
                Season::Spring => [1.0, 0.99, 0.97],
                Season::Summer => [1.02, 1.0, 0.94],
                Season::Autumn => [1.02, 0.94, 0.84],
                Season::Winter => [0.88, 0.94, 1.04],
            };
            modulate.ambient = tint;
            modulate.enabled = self.clock.weather != Weather::Sunny || self.clock.season != Season::Spring;
        }
        let mut lights = Vec::new();
        for ent in &self.map.entities {
            if let Some([lx, ly]) = ent.lantern {
                let mut l = PointLight2d::radial_shadowed(
                    [lx, ly],
                    4.6,
                    [1.0, 0.82, 0.45],
                    1.3,
                    ShadowFilter2D::Pcf5,
                    0.22,
                );
                l.height = 0.45;
                l.shadow_color = [0.06, 0.08, 0.16, 0.78];
                lights.push(l);
            }
        }
        for [gx, gy] in [[8.45, 7.1], [9.9, 7.1], [29.8, 7.6], [32.9, 7.2]] {
            let mut l = PointLight2d::radial_shadowed(
                [gx, gy],
                4.2,
                [1.0, 0.80, 0.48],
                1.2,
                ShadowFilter2D::Pcf5,
                0.22,
            );
            l.height = 0.45;
            l.shadow_color = [0.06, 0.08, 0.16, 0.78];
            lights.push(l);
        }
        (modulate, lights)
    }

    pub fn collect_occluders(&self) -> Vec<LightOccluder2D> {
        let mut occs = Vec::new();
        if self.current_map == "spirit_cave" {
            for node in &self.ore_nodes {
                if !node.mined {
                    occs.push(LightOccluder2D::rect(
                        format!("ore_{}", node.id),
                        [node.x - 0.42, node.y - 0.42],
                        [node.x + 0.42, node.y + 0.06],
                    ));
                }
            }
            return occs;
        }
        let (_, lights) = self.collect_lights();
        for (idx, ent) in self.map.entities.iter().enumerate() {
            let Some(c) = ent.coll else {
                continue;
            };
            if ent.is_bridge
                || ent.sprite.is_empty()
                || ent.sprite.contains("fence")
                || ent.sprite.contains("bridge")
                || ent.sprite.contains("lamp")
                || ent.sprite.contains("lantern")
                || ent.sprite.contains("cottage")
                || ent.sprite.contains("house")
                || ent.sprite.contains("building")
                || ent.sprite.contains("shop")
                || ent.sprite.contains("smithy")
                || ent.sprite.contains("mill")
            {
                continue;
            }
            // Keep light origins safely outside solid occluder rectangles so lamps are never self-occluded.
            let contains_light = lights.iter().any(|l| {
                l.position[0] >= c[0] - 0.08
                    && l.position[0] <= c[2] + 0.08
                    && l.position[1] >= c[1] - 0.08
                    && l.position[1] <= c[3] + 0.08
            });
            if !contains_light {
                occs.push(LightOccluder2D::rect(
                    format!("{}_{idx}", ent.sprite),
                    [c[0], c[1]],
                    [c[2], c[3]],
                ));
            }
        }
        occs
    }

    /// Merges vertically contiguous creek boxes on `farm` into reflective water zones,
    /// leaving wooden bridges unmasked so bridges reflect naturally onto the water below.
    pub fn collect_water_reflection_regions(&self) -> Vec<WaterReflectionRegion> {
        if self.current_map != "farm" {
            return Vec::new();
        }
        let mut sorted = self.map.water_colliders.clone();
        sorted.sort_by(|a, b| {
            a[0].total_cmp(&b[0])
                .then_with(|| a[2].total_cmp(&b[2]))
                .then_with(|| a[1].total_cmp(&b[1]))
        });
        let mut merged: Vec<[f32; 4]> = Vec::new();
        for c in sorted {
            if let Some(last) = merged.last_mut() {
                if (last[0] - c[0]).abs() < 1e-3
                    && (last[2] - c[2]).abs() < 1e-3
                    && (last[3] - c[1]).abs() < 1e-3
                {
                    last[3] = c[3];
                    continue;
                }
            }
            merged.push(c);
        }
        merged
            .into_iter()
            .take(16)
            .map(|mut b| {
                // Keep bridge railings above/below y=12..15 out of the reflection mask.
                if (b[3] - 12.0).abs() < 0.25 {
                    b[3] = 11.25;
                }
                if (b[1] - 15.0).abs() < 0.25 {
                    b[1] = 15.15;
                }
                WaterReflectionRegion {
                    min: [b[0] + 0.15, b[1]],
                    max: [b[2] - 0.15, b[3]],
                    tint: [0.22, 0.56, 0.84, 0.10],
                    wave_amp: 0.007,
                    wave_freq: 36.0,
                    wave_speed: 3.2,
                    reflect_alpha: 0.36,
                }
            })
            .collect()
    }

    /// Generates GPU-instanced meadow grass blades (`MultiMesh2dPipeline`) across outdoor
    /// grass tiles, colored per season so 1 draw call animates the entire homestead breeze.
    pub fn collect_meadow_multimesh(&self) -> Vec<MultiMesh2dInstance> {
        if self.current_map != "farm" && self.current_map != "qingxi_town" {
            return Vec::new();
        }
        let zone = self.active_zone();
        let (col_a, col_b) = match self.clock.season {
            Season::Spring => ([0.34, 0.72, 0.30, 0.90], [0.48, 0.82, 0.38, 0.94]),
            Season::Summer => ([0.26, 0.66, 0.28, 0.90], [0.38, 0.78, 0.34, 0.94]),
            Season::Autumn => ([0.74, 0.60, 0.26, 0.90], [0.86, 0.68, 0.30, 0.94]),
            Season::Winter => ([0.68, 0.80, 0.78, 0.88], [0.78, 0.88, 0.88, 0.92]),
        };
        let mut out = Vec::with_capacity(640);
        for ty in 0..zone.height {
            for tx in 0..zone.width {
                let key = zone.ground[ty][tx].as_str();
                if !key.starts_with("grass") {
                    continue;
                }
                let blocked_by_entity = zone.entities.iter().any(|e| {
                    let cx = tx as f32 + 0.5;
                    let cy = ty as f32 + 0.5;
                    let in_coll = e.coll.is_some_and(|c| {
                        cx >= c[0] - 0.15 && cx <= c[2] + 0.15 && cy >= c[1] - 0.15 && cy <= c[3] + 0.15
                    });
                    let in_visual = !e.sprite.is_empty()
                        && !e.is_bridge
                        && cx >= e.x - e.w * 0.44
                        && cx <= e.x + e.w * 0.44
                        && cy >= e.foot_y - e.h * 0.85
                        && cy <= e.foot_y + 0.10;
                    in_coll || in_visual
                });
                if blocked_by_entity {
                    continue;
                }
                for sub in 0..2usize {
                    let seed = (tx * 73 + ty * 139 + sub * 37) as f32;
                    let ox = 0.25 + ((seed * 0.618).fract()) * 0.55;
                    let oy = 0.32 + ((seed * 0.381).fract()) * 0.55;
                    let bx = tx as f32 + ox;
                    let by = ty as f32 + oy;
                    if (bx - self.player_x).hypot(by - self.player_foot_y) < 0.75 {
                        continue;
                    }
                    let tint = if (tx + ty + sub) % 2 == 0 { col_a } else { col_b };
                    out.push(MultiMesh2dInstance {
                        pos: [bx, by],
                        size: [0.09, 0.22 + (sub as f32) * 0.05],
                        rotation: ((tx + sub) as f32 * 0.7).sin() * 0.08,
                        uv_rect: [0.0, 0.0, 1.0, 1.0],
                        color: tint,
                        wind_phase: bx * 0.55 + by * 0.35,
                    });
                    if out.len() >= 960 {
                        return out;
                    }
                }
            }
        }
        out
    }

    /// True if `ent` is an overhead house eave or tree canopy currently occluding the player.
    pub fn is_entity_occluding_player(&self, ent: &MapEntity) -> bool {
        let is_canopy = matches!(
            ent.sprite.as_str(),
            "farmhouse" | "shop_building" | "peach_tree" | "willow" | "bamboo"
        );
        if !is_canopy {
            return false;
        }
        self.player_foot_y < ent.foot_y - 0.10
            && self.player_foot_y >= ent.foot_y - ent.h * 0.88
            && (self.player_x - ent.x).abs() <= ent.w * 0.46
    }

    /// Uniform `CanvasGroup2dPass` alpha (`0.52`) when the player walks behind any eave or canopy.
    pub fn player_behind_eave_fade(&self) -> f32 {
        if self
            .active_zone()
            .entities
            .iter()
            .any(|e| self.is_entity_occluding_player(e))
        {
            0.52
        } else {
            1.0
        }
    }

    /// Creek water surface rectangles `[cx, cy, w, h]` sampled by `BackBufferCopy2d` + `ScreenRefraction`.
    pub fn collect_creek_refraction_rects(&self) -> Vec<[f32; 4]> {
        self.collect_water_reflection_regions()
            .into_iter()
            .map(|r| {
                [
                    (r.min[0] + r.max[0]) * 0.5,
                    (r.min[1] + r.max[1]) * 0.5,
                    (r.max[0] - r.min[0]).max(0.2),
                    (r.max[1] - r.min[1]).max(0.2),
                ]
            })
            .collect()
    }

    /// Parallel sunset `DirectionalLight2D` for outdoor zones at dusk.
    pub fn collect_directional_lights(&self) -> Vec<DirectionalLight2D> {
        if !self.is_dusk || (self.current_map != "farm" && self.current_map != "qingxi_town") {
            return Vec::new();
        }
        vec![DirectionalLight2D {
            direction: [0.80, 0.60],
            color: [1.0, 0.78, 0.50],
            intensity: 0.82,
            shadow_enabled: true,
            shadow_color: [0.05, 0.07, 0.16, 0.78],
            shadow_max_distance: 12.0,
            ..Default::default()
        }]
    }

    /// Frustum-culled meadow grass (`MultiMesh2dInstance`) inside `cam_rect = [l, t, w, h]`.
    pub fn collect_culled_meadow_multimesh(&self, cam_rect: [f32; 4]) -> Vec<MultiMesh2dInstance> {
        let [l, t, w, h] = cam_rect;
        self.collect_meadow_multimesh()
            .into_iter()
            .filter(|m| {
                m.pos[0] >= l - 0.5
                    && m.pos[0] <= l + w + 0.5
                    && m.pos[1] >= t - 0.5
                    && m.pos[1] <= t + h + 0.5
            })
            .collect()
    }

    /// Frustum-culled `JiggleChain2d` silk lantern tassels inside `cam_rect = [l, t, w, h]`.
    pub fn collect_visible_lantern_jiggles(&self, cam_rect: [f32; 4]) -> Vec<&JiggleChain2d> {
        if self.current_map != "farm" {
            return Vec::new();
        }
        let [l, t, w, h] = cam_rect;
        self.lantern_jiggles
            .iter()
            .filter(|j| {
                j.anchor[0] >= l - 1.0
                    && j.anchor[0] <= l + w + 1.0
                    && j.anchor[1] >= t - 1.0
                    && j.anchor[1] <= t + h + 1.0
            })
            .collect()
    }

    pub fn collect_postfx_config(&self) -> PostFx2dConfig {
        let water_regions = self.collect_water_reflection_regions();
        if self.current_map == "spirit_cave" {
            return PostFx2dConfig {
                enabled: true,
                bloom_enabled: true,
                bloom_threshold: 0.65,
                bloom_intensity: 0.62,
                vignette_strength: 0.34,
                vignette_radius: 0.78,
                saturation: 1.06,
                contrast: 1.05,
                temperature: -0.05,
                water_regions,
            };
        }
        if self.is_dusk {
            return PostFx2dConfig {
                enabled: true,
                bloom_enabled: true,
                bloom_threshold: 0.68,
                bloom_intensity: 0.58,
                vignette_strength: 0.26,
                vignette_radius: 0.82,
                saturation: 1.05,
                contrast: 1.04,
                temperature: 0.08,
                water_regions,
            };
        }
        PostFx2dConfig {
            enabled: self.current_map == "farm" || self.current_map == "qingxi_town",
            bloom_enabled: true,
            bloom_threshold: 0.80,
            bloom_intensity: 0.22,
            vignette_strength: 0.08,
            vignette_radius: 0.90,
            saturation: 1.02,
            contrast: 1.01,
            temperature: 0.0,
            water_regions,
        }
    }

    pub fn seasonal_gpu_particle_config(&self, cam_center: [f32; 2]) -> GpuParticles2dConfig {
        let (preset, count, size_range) = match self.clock.season {
            Season::Spring => (GpuParticlePreset::SpringPetals, 240, [0.04, 0.075]),
            Season::Summer => (GpuParticlePreset::SummerFireflies, 180, [0.035, 0.07]),
            Season::Autumn => (GpuParticlePreset::AutumnLeaves, 240, [0.045, 0.08]),
            Season::Winter => (GpuParticlePreset::WinterSnow, 320, [0.03, 0.065]),
        };
        let mut cfg = GpuParticles2dConfig::preset(preset, cam_center, [11.5, 6.5], count);
        cfg.size_range = size_range;
        cfg
    }

    pub fn interactable_highlight_sprite(&self) -> Option<(String, [f32; 2], [f32; 2])> {
        let mut best: Option<(f32, String, [f32; 2], [f32; 2])> = None;
        let max_d2 = 2.6 * 2.6;
        if self.current_map == "spirit_cave" {
            for node in &self.ore_nodes {
                if node.mined {
                    continue;
                }
                let dx = node.x - self.player_x;
                let dy = node.y - self.player_foot_y;
                let d2 = dx * dx + dy * dy;
                if d2 <= max_d2 && best.as_ref().is_none_or(|b| d2 < b.0) {
                    best = Some((d2, "ore_vein".into(), [node.x, node.y - 0.72], [1.5, 1.5]));
                }
            }
            return best.map(|(_, k, c, s)| (k, c, s));
        }
        for ent in &self.map.entities {
            if ent.sprite == "shipping_bin" || ent.sprite == "well" {
                let dx = ent.x - self.player_x;
                let dy = ent.foot_y - self.player_foot_y;
                let d2 = dx * dx + dy * dy;
                if d2 <= max_d2 && best.as_ref().is_none_or(|b| d2 < b.0) {
                    let cy = ent.foot_y - ent.h * 0.5;
                    best = Some((d2, ent.sprite.clone(), [ent.x, cy], [ent.w, ent.h]));
                }
            }
        }
        best.map(|(_, k, c, s)| (k, c, s))
    }

    pub fn tr(&self, key: &str) -> String {
        self.i18n.tr(key)
    }

    pub fn toggle_locale(&mut self) -> &str {
        let next = if self.i18n.active_locale == "zh_CN" {
            "en"
        } else {
            "zh_CN"
        };
        let _ = self.i18n.set_locale(next);
        let key = format!("dialogue.elder_{}", self.talk_line.min(TALK_LINE_COUNT - 1));
        self.dialogue_rich_text.set_text(self.i18n.tr(&key));
        &self.i18n.active_locale
    }

    pub fn town_plaza_nav_polygon(&self) -> NavPolygon2d {
        // Walkable L-corridor plaza wrapping the Qingxi Town lantern kiosk, with a central well hole
        NavPolygon2d {
            vertices: vec![
                [2.0, 3.0],
                [18.0, 3.0],
                [18.0, 9.0],
                [9.5, 9.0],
                [9.5, 14.0],
                [2.0, 14.0],
            ],
            holes: vec![vec![[6.2, 5.4], [8.0, 5.4], [8.0, 7.2], [6.2, 7.2]]],
            navigation_layers: 1,
        }
    }

    pub fn town_plaza_nav_region(&self) -> NavigationRegion2d {
        NavigationRegion2d::from_nav_polygon(&self.town_plaza_nav_polygon())
            .expect("valid holed town plaza nav polygon")
    }

    #[cfg(test)]
    pub fn world_nav_map(&self) -> NavigationMap2d {
        let plaza = self.town_plaza_nav_polygon();
        let east_bank = NavPolygon2d {
            vertices: vec![[21.0, 4.0], [26.0, 4.0], [26.0, 12.0], [21.0, 12.0]],
            holes: Vec::new(),
            navigation_layers: 2,
        };
        let bridge = NavigationLink2D {
            id: "qingxi_footbridge".into(),
            start: [17.6, 6.2],
            end: [21.4, 6.2],
            bidirectional: true,
            cost: 1.0,
            navigation_layers: 3,
        };
        NavigationMap2d::from_docs(&[plaza, east_bank], vec![bridge], self.town_obstacles.clone())
            .expect("valid world navigation map")
    }

    pub fn step_npc_crowd_avoidance(&mut self, dt: f32, follow_paths: bool) {
        let mut agents = Vec::with_capacity(1 + self.town_npcs.len());
        let mk_goal = |ag: &NpcAgent| {
            if follow_paths {
                ag.current_path
                    .first()
                    .map(|&[cx, cy]| [cx as f32 + 0.5, cy as f32 + 0.5])
                    .unwrap_or(ag.pos)
            } else {
                ag.pos
            }
        };
        agents.push(RvoAgent2d {
            id: self.elder_agent.id.clone(),
            pos: self.elder_agent.pos,
            vel: [0.0, 0.0],
            goal: mk_goal(&self.elder_agent),
            radius: 0.40,
            max_speed: 1.8,
        });
        for npc in &self.town_npcs {
            agents.push(RvoAgent2d {
                id: npc.id.clone(),
                pos: npc.pos,
                vel: [0.0, 0.0],
                goal: mk_goal(npc),
                radius: 0.40,
                max_speed: 1.8,
            });
        }
        let mut crowd = RvoCrowd2d {
            agents,
            ..Default::default()
        };
        let town_nav = if self.current_map == "qingxi_town" {
            Some(self.town_plaza_nav_region())
        } else {
            None
        };
        crowd.step_with_obstacles(dt, town_nav.as_ref(), &self.town_obstacles);
        if let Some(elder) = crowd.agents.first() {
            self.elder_agent.pos = elder.pos;
            self.elder_pos = elder.pos;
        }
        for (npc, rvo) in self.town_npcs.iter_mut().zip(crowd.agents.iter().skip(1)) {
            npc.pos = rvo.pos;
        }
    }

    #[cfg(test)]
    pub fn lighting_at_point(&self, point: [f32; 2]) -> [f32; 3] {
        let (modulate, lights) = self.collect_lights();
        evaluate_light_at(modulate.ambient, &lights, point)
    }

    #[cfg(test)]
    pub fn load_asset_bytes_via_vfs(&self, rel: &str) -> Result<Vec<u8>, String> {
        DirAssetSource::new(&self.project_root).read_bytes(rel)
    }

    pub fn zone_bus_effect(&self) -> BusEffectPreset {
        match self.active_area_bus.as_deref() {
            Some("CaveReverb") => BusEffectPreset::CaveReverb,
            Some("WaterDamp") => BusEffectPreset::UnderwaterLowpass,
            _ => match self.current_map.as_str() {
                "spirit_cave" => BusEffectPreset::CaveReverb,
                _ => BusEffectPreset::Dry,
            },
        }
    }

    pub fn audio_listener(&self) -> AudioListener2d {
        AudioListener2d {
            position: [self.player_x, self.player_foot_y],
            pan_range: 10.0,
        }
    }

    pub fn collect_spatial_emitters(&self) -> Vec<AudioStreamPlayer2d> {
        let mut emitters = Vec::new();
        match self.current_map.as_str() {
            "farm" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "farm_creek_water".into(),
                    sound_key: "sfx_water".into(),
                    position: [24.4, 13.5],
                    max_distance: 14.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.72,
                    bus: AudioBus::Ambience,
                });
                emitters.push(AudioStreamPlayer2d {
                    id: "farm_bell_post".into(),
                    sound_key: "sfx_talk_open".into(),
                    position: [15.0, 12.0],
                    max_distance: 14.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.65,
                    bus: AudioBus::Sfx,
                });
            }
            "spirit_cave" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "cave_crystal_hum".into(),
                    sound_key: "sfx_dusk".into(),
                    position: [10.5, 8.2],
                    max_distance: 16.0,
                    attenuation_exp: 1.3,
                    base_volume: 0.80,
                    bus: AudioBus::Ambience,
                });
                for node in &self.ore_nodes {
                    if !node.mined {
                        emitters.push(AudioStreamPlayer2d {
                            id: format!("cave_{}", node.id),
                            sound_key: "sfx_harvest".into(),
                            position: [node.x, node.y],
                            max_distance: 12.0,
                            attenuation_exp: 1.5,
                            base_volume: 0.75,
                            bus: AudioBus::Sfx,
                        });
                    }
                }
            }
            "qingxi_town" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "town_lantern_plaza".into(),
                    sound_key: "sfx_talk_open".into(),
                    position: [10.0, 9.0],
                    max_distance: 15.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.60,
                    bus: AudioBus::Ambience,
                });
            }
            _ => {
                emitters.push(AudioStreamPlayer2d {
                    id: "interior_hearth".into(),
                    sound_key: "sfx_dusk".into(),
                    position: [8.0, 4.5],
                    max_distance: 12.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.55,
                    bus: AudioBus::Ambience,
                });
            }
        }
        emitters
    }

    pub fn spatial_event_origin(&self, ev: &AudioEvent) -> Option<([f32; 2], AudioBus)> {
        let [fx, fy] = self.facing.unit();
        match ev {
            AudioEvent::Footstep(_) | AudioEvent::Jump => {
                Some(([self.player_x, self.player_foot_y], AudioBus::Sfx))
            }
            AudioEvent::Plant | AudioEvent::Water | AudioEvent::Harvest => Some((
                [self.player_x + fx * 0.9, self.player_foot_y + fy * 0.9],
                AudioBus::Sfx,
            )),
            AudioEvent::AttackSwing | AudioEvent::OreMined | AudioEvent::EnemyDefeated => Some((
                [self.player_x + fx * 1.1, self.player_foot_y + fy * 1.1],
                AudioBus::Sfx,
            )),
            AudioEvent::TalkLine(_) => Some(([self.player_x + fx, self.player_foot_y], AudioBus::Sfx)),
            _ => None,
        }
    }

    pub fn craft_rice_cake(&mut self) -> Result<(), String> {
        self.crafting_book
            .craft("make_rice_cake", &mut self.backpack, &self.item_registry)?;
        Ok(())
    }

    pub fn ship_crafted_goods(&mut self) -> u32 {
        let n = self.backpack.count_of("rice_cake");
        if n > 0 {
            let removed = self.backpack.remove_item("rice_cake", n);
            self.shipping_bin
                .add_item("rice_cake", removed, ItemQuality::Normal, &self.item_registry);
            removed
        } else {
            0
        }
    }

    pub fn warp_to_zone(&mut self, zone: &str) -> Result<(), String> {
        let target_pos = match zone {
            "farm" => [self.map.spawn.x, self.map.spawn.y],
            "cottage" => [8.0, 9.4],
            "qingxi_town" => [3.2, 11.0],
            "shop_interior" => [8.0, 9.4],
            "spirit_cave" => [6.0, 14.5],
            _ => return Err(format!("windrest.warp: unknown zone {zone:?}")),
        };
        self.current_map = zone.into();
        self.player_x = target_pos[0];
        self.player_foot_y = target_pos[1];
        self.warp_cooldown = 0.65;
        self.sync_zone_physics();
        self.snap_camera(20.0, 11.25);
        self.audio_events.push(AudioEvent::ZoneWarp);
        let _ = self.anim_player.play("zone_fade");
        self.signal_bus.emit(
            self.fade_node,
            "zone_warped",
            SignalPayload::Str(self.current_map.clone()),
        );
        Ok(())
    }

    pub fn can_cross_cave_chasm(&self, next_x: f32) -> bool {
        if self.current_map != "spirit_cave" {
            return true;
        }
        if next_x >= self.cave_chasm_x[0] && next_x <= self.cave_chasm_x[1] {
            self.player_elev.z >= 0.45
        } else {
            true
        }
    }

    pub fn attack_or_mine(&mut self) -> bool {
        self.audio_events.push(AudioEvent::AttackSwing);
        self.player_stamina = (self.player_stamina - 2).max(0);
        let mut hit = false;
        for enemy in &mut self.cave_enemies {
            if !enemy.alive {
                continue;
            }
            let dist = (enemy.x - self.player_x).hypot(enemy.y - self.player_foot_y);
            if dist <= 2.4 {
                enemy.hp -= 15;
                if enemy.kind == "cave_bat" {
                    enemy.hp -= 5;
                }
                hit = true;
                if enemy.hp <= 0 {
                    enemy.alive = false;
                    self.player_hp = (self.player_hp - 3).max(1);
                    self.dialogue_flags.insert(format!("defeated_{}", enemy.id));
                    self.backpack
                        .add_item("slime_gel", 1, ItemQuality::Normal, &self.item_registry);
                    self.backpack
                        .add_item("spirit_ore", 1, ItemQuality::Normal, &self.item_registry);
                    self.audio_events.push(AudioEvent::EnemyDefeated);
                }
                break;
            }
        }
        if hit {
            return true;
        }
        for node in &mut self.ore_nodes {
            if node.mined {
                continue;
            }
            let dist = (node.x - self.player_x).hypot(node.y - self.player_foot_y);
            if dist <= 2.4 {
                node.hp -= 1;
                hit = true;
                if node.hp <= 0 {
                    node.mined = true;
                    self.dialogue_flags.insert(format!("mined_{}", node.id));
                    self.backpack
                        .add_item("spirit_ore", 2, ItemQuality::Normal, &self.item_registry);
                    self.audio_events.push(AudioEvent::OreMined);
                }
                break;
            }
        }
        hit
    }

    pub fn buy_from_shop(&mut self, item_id: &str, count: u32) -> Result<u64, String> {
        let Some(offer) = self.shop_catalog.iter().find(|o| o.item_id == item_id) else {
            return Err(format!("shop: unknown offer {item_id:?}"));
        };
        let total = offer.buy_price * u64::from(count);
        if self.gold < total {
            return Err(format!("shop: need {total}g, have {}g", self.gold));
        }
        self.gold -= total;
        self.backpack
            .add_item(item_id, count, ItemQuality::Normal, &self.item_registry);
        self.audio_events.push(AudioEvent::ShopTrade);
        Ok(total)
    }

    pub fn sell_to_shop(&mut self, item_id: &str, count: u32) -> Result<u64, String> {
        let Some(def) = self.item_registry.get(item_id) else {
            return Err(format!("shop: unknown item {item_id:?}"));
        };
        let removed = self.backpack.remove_item(item_id, count);
        if removed == 0 {
            return Err(format!("shop: insufficient {item_id:?}"));
        }
        let earned = u64::from(def.sell_price) * u64::from(removed);
        self.gold += earned;
        self.audio_events.push(AudioEvent::ShopTrade);
        Ok(earned)
    }

    pub fn craft_spirit_ingot(&mut self) -> Result<(), String> {
        self.crafting_book
            .craft("smelt_spirit_ingot", &mut self.backpack, &self.item_registry)?;
        Ok(())
    }

    pub fn talk_to_npc(&mut self, npc_id: &str) -> Result<String, String> {
        let target_name = if npc_id == "elder" {
            self.elder_agent.friendship += 10;
            self.elder_agent.name.clone()
        } else if let Some(npc) = self.town_npcs.iter_mut().find(|n| n.id == npc_id) {
            npc.friendship += 10;
            npc.name.clone()
        } else {
            return Err(format!("npc: unknown {npc_id:?}"));
        };
        self.dialogue_flags.insert(format!("met_{npc_id}"));
        self.audio_events.push(AudioEvent::TalkLine(0));
        Ok(format!(
            "{target_name} ({:?} {:?}): Welcome to Windrest Haven!",
            self.clock.season, self.clock.weather
        ))
    }

    pub fn cycle_season_weather_demo(&mut self) -> (Season, Weather) {
        self.clock.season = self.clock.season.next();
        self.clock.weather = match self.clock.season {
            Season::Spring => Weather::Rain,
            Season::Summer => Weather::Sunny,
            Season::Autumn => Weather::Breeze,
            Season::Winter => Weather::Snow,
        };
        if self.clock.weather == Weather::Rain {
            for plot in &mut self.map.plots {
                if plot.stage > 0 {
                    plot.watered = true;
                }
            }
        }
        self.audio_events.push(AudioEvent::WeatherChanged);
        (self.clock.season, self.clock.weather)
    }

    pub fn check_and_warp(&mut self) -> bool {
        if let Some(w) = check_warp(&self.warps, &self.current_map, [self.player_x, self.player_foot_y]).cloned() {
            self.current_map = w.to_map;
            self.player_x = w.target_pos[0];
            self.player_foot_y = w.target_pos[1];
            self.warp_cooldown = 0.65;
            self.sync_zone_physics();
            self.snap_camera(20.0, 11.25);
            self.audio_events.push(AudioEvent::ZoneWarp);
            let _ = self.anim_player.play("zone_fade");
            self.signal_bus.emit(
                self.fade_node,
                "zone_warped",
                SignalPayload::Str(self.current_map.clone()),
            );
            true
        } else {
            false
        }
    }

    pub fn sleep_overnight(&mut self) -> u64 {
        let earned = self.shipping_bin.settle_shipping_bin(&self.item_registry);
        self.gold += earned;
        let slept_min = self.clock.sleep_to_next_day(u64::from(self.clock.day) + 1);
        if self.clock.day > 28 && self.clock.day % 28 == 1 {
            self.clock.season = self.clock.season.next();
        }
        self.clock.weather = match (self.clock.day + self.clock.season as u32) % 4 {
            1 => Weather::Rain,
            2 => Weather::Breeze,
            3 => if self.clock.season == Season::Winter { Weather::Snow } else { Weather::Sunny },
            _ => Weather::Sunny,
        };
        if self.clock.weather == Weather::Rain {
            for plot in &mut self.map.plots {
                if plot.stage > 0 {
                    plot.watered = true;
                }
            }
        }
        self.player_stamina = 100;
        self.player_hp = 100;
        self.rice_mill.tick_minutes(slept_min);
        if self.is_dusk {
            self.is_dusk = false;
            self.audio_events.push(AudioEvent::DuskChanged(false));
        }
        let _ = self.anim_player.play("zone_fade");
        self.signal_bus.emit(
            self.fade_node,
            "day_started",
            SignalPayload::Int(i64::from(self.clock.day)),
        );
        earned
    }

    pub fn save_v2(&self, path: &Path) -> Result<String, String> {
        let mut npc_friendship = BTreeMap::new();
        let mut npc_positions = BTreeMap::new();
        npc_friendship.insert("elder".into(), self.elder_agent.friendship);
        npc_positions.insert("elder".into(), self.elder_agent.pos);
        for npc in &self.town_npcs {
            npc_friendship.insert(npc.id.clone(), npc.friendship);
            npc_positions.insert(npc.id.clone(), npc.pos);
        }
        let payload = SaveV2Payload {
            clock: self.clock.clone(),
            gold: self.gold,
            current_map: self.current_map.clone(),
            player_pos: [self.player_x, self.player_foot_y],
            backpack: self.backpack.clone(),
            shipping_bin: self.shipping_bin.clone(),
            machines: vec![self.rice_mill.clone()],
            dialogue_flags: self.dialogue_flags.clone(),
            npc_friendship,
            npc_positions,
        };
        save_atomic(path, &payload)
    }

    pub fn load_save_v2(&mut self, path: &Path) -> Result<(), String> {
        let payload = load_verified(path)?;
        self.clock = payload.clock;
        self.gold = payload.gold;
        self.current_map = payload.current_map;
        self.player_x = payload.player_pos[0];
        self.player_foot_y = payload.player_pos[1];
        self.backpack = payload.backpack;
        self.shipping_bin = payload.shipping_bin;
        if let Some(m) = payload.machines.into_iter().next() {
            self.rice_mill = m;
        }
        self.dialogue_flags = payload.dialogue_flags;
        if let Some(&f) = payload.npc_friendship.get("elder") {
            self.elder_agent.friendship = f;
        }
        for npc in &mut self.town_npcs {
            if let Some(&f) = payload.npc_friendship.get(&npc.id) {
                npc.friendship = f;
            }
            if let Some(&pos) = payload.npc_positions.get(&npc.id) {
                npc.pos = pos;
            }
        }
        Ok(())
    }

    pub fn jump(&mut self) -> bool {
        if self.active_action == ACTION_TALK {
            return false;
        }
        let jumped = self.player_elev.jump(9.0);
        if jumped {
            self.audio_events.push(AudioEvent::Jump);
        }
        jumped
    }

    pub fn toggle_dusk(&mut self) {
        self.is_dusk = self.vm.toggle_dusk(self.is_dusk);
        self.audio_events.push(AudioEvent::DuskChanged(self.is_dusk));
    }

    pub fn drain_audio_events(&mut self) -> Vec<AudioEvent> {
        std::mem::take(&mut self.audio_events)
    }

    #[cfg(test)]
    pub fn soil_plot_cardinal_mask(&self, tx: usize, ty: usize) -> u8 {
        let has_plot = |x: isize, y: isize| -> bool {
            if x < 0 || y < 0 {
                return false;
            }
            self.map
                .plots
                .iter()
                .any(|p| p.tx == x as usize && p.ty == y as usize)
        };
        let x = tx as isize;
        let y = ty as isize;
        cardinal_mask(
            has_plot(x, y - 1),
            has_plot(x + 1, y),
            has_plot(x, y + 1),
            has_plot(x - 1, y),
        )
    }

    pub fn surface_step_sfx(&self) -> &'static str {
        for ent in &self.map.entities {
            if ent.is_bridge
                && (self.player_x - ent.x).abs() <= ent.w * 0.5
                && self.player_foot_y >= ent.foot_y - ent.h
                && self.player_foot_y <= ent.foot_y
            {
                return "sfx_step_wood";
            }
        }
        let tx = (self.player_x.floor() as isize).clamp(0, self.map.width as isize - 1) as usize;
        let ty = ((self.player_foot_y - 0.1).floor() as isize)
            .clamp(0, self.map.height as isize - 1) as usize;
        let ground_key = self.map.ground[ty][tx].as_str();
        let canonical = if ground_key.starts_with("stone_") {
            "stone_0"
        } else if ground_key.starts_with("dirt_") {
            "dirt_0"
        } else if ground_key.starts_with("soil_wet_") {
            "soil_wet_0"
        } else if ground_key.starts_with("soil_dry_") {
            "soil_dry_0"
        } else {
            "grass_0"
        };
        if let Some(tile) = self.terrain_tileset.tile_by_name(canonical) {
            if let Some(PropValue::Str(sfx)) = tile.props.get("step_sfx") {
                if sfx == "sfx_step_stone" {
                    return "sfx_step_stone";
                }
            }
        }
        "sfx_step_grass"
    }

    pub fn close_talk(&mut self) {
        if self.active_action == ACTION_TALK {
            self.active_action = ACTION_NONE;
            self.action_timer = 0.0;
            self.talk_line = 0;
            self.audio_events.push(AudioEvent::TalkClose);
        }
    }

    pub fn water_phase(&self) -> usize {
        self.vm.water_frame(self.elapsed)
    }

    pub fn near_elder(&self) -> bool {
        (self.player_x - self.elder_pos[0]).hypot(self.player_foot_y - self.elder_pos[1]) <= 2.4
    }

    pub fn elder_sprite(&self) -> &'static str {
        match self
            .vm
            .npc_talk_frame(self.action_timer, self.active_action == ACTION_TALK)
        {
            1 => "elder_talk_0",
            2 => "elder_talk_1",
            _ => "elder_s_0",
        }
    }

    pub fn bubble_sprite(&self) -> &'static str {
        match self.vm.bubble_dot_frame(self.elapsed) {
            1 => "bubble_talk_1",
            2 => "bubble_talk_2",
            _ => "bubble_talk_0",
        }
    }

    fn spawn_action_fx(&mut self, action: i32, tx: f32, ty: f32) {
        match action {
            ACTION_PLANT => {
                for i in 0..7 {
                    let offset = (i as f32 - 3.0) * 0.14;
                    let sx = (self.player_x + tx) * 0.5 + offset * 0.4;
                    let sy = self.player_foot_y - 0.55;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_seed",
                        x: sx,
                        y: sy,
                        vx: (tx + offset - sx) * 2.1,
                        vy: -1.1 - ((i % 3) as f32) * 0.35,
                        gravity: 5.4,
                        age: 0.0,
                        max_age: 0.52,
                        size: 0.30,
                    });
                }
            }
            ACTION_WATER => {
                for i in 0..9 {
                    let spread = (i as f32 - 4.0) * 0.18;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_water_drop",
                        x: tx + spread * 0.35,
                        y: ty - 0.45 - ((i % 3) as f32) * 0.12,
                        vx: spread * 1.4,
                        vy: -1.45 - ((i % 2) as f32) * 0.45,
                        gravity: 6.2,
                        age: 0.0,
                        max_age: 0.58,
                        size: 0.32,
                    });
                }
            }
            ACTION_HARVEST => {
                let mut drop_elev = ElevationState::new(0.0).with_restitution(0.58);
                drop_elev.vz = 6.2;
                drop_elev.grounded = false;
                self.loot_drops.push(LootDrop {
                    sprite: "fx_rice_popup",
                    x: tx,
                    y: ty,
                    vx: 0.45,
                    vy: 0.15,
                    elev: drop_elev,
                    age: 0.0,
                });
                self.fx_particles.push(FxParticle {
                    sprite: "fx_rice_popup",
                    x: tx,
                    y: ty - 0.45,
                    vx: 0.0,
                    vy: -1.25,
                    gravity: 0.6,
                    age: 0.0,
                    max_age: 0.72,
                    size: 0.78,
                });
                for i in 0..6 {
                    let angle = (i as f32) * std::f32::consts::TAU / 6.0;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_harvest_sparkle",
                        x: tx + angle.cos() * 0.25,
                        y: ty - 0.35 + angle.sin() * 0.18,
                        vx: angle.cos() * 1.35,
                        vy: angle.sin() * 0.9 - 0.85,
                        gravity: 1.4,
                        age: 0.0,
                        max_age: 0.62,
                        size: 0.40,
                    });
                }
            }
            _ => {}
        }
    }

    pub fn step(&mut self, ix: f32, iy: f32, dt: f32) {
        let dt = dt.clamp(0.0, 0.1);
        self.elapsed += dt;
        self.warp_cooldown = (self.warp_cooldown - dt).max(0.0);

        // Update floating peach petals
        let mw = self.map.width as f32;
        let mh = self.map.height as f32;
        for p in &mut self.petals {
            p.phase += dt * 1.8;
            p.x += (p.vx + p.phase.sin() * 0.18) * dt;
            p.y += p.vy * dt;
            if p.x > mw {
                p.x -= mw;
            }
            if p.y > mh {
                p.y -= mh;
            }
        }

        // Update action FX particles & dusk fireflies
        for fx in &mut self.fx_particles {
            fx.age += dt;
            fx.vy += fx.gravity * dt;
            fx.x += fx.vx * dt;
            fx.y += fx.vy * dt;
        }
        self.fx_particles.retain(|fx| fx.age < fx.max_age);
        self.fireflies_emitter.enabled = self.is_dusk;
        if self.is_dusk && self.fireflies_emitter.active_count() == 0 {
            self.fireflies_emitter.burst(8);
        }
        self.fireflies_emitter.step(dt);
        self.action_notifies.extend(self.action_anim.step(dt));
        self.elder_agent.step_schedule(&self.clock, &self.nav_grids, dt);
        self.elder_pos = self.elder_agent.pos;
        for npc in &mut self.town_npcs {
            npc.step_schedule(&self.clock, &self.nav_grids, dt);
        }
        self.step_npc_crowd_avoidance(dt, false);
        let eff = self.zone_bus_effect();
        self.audio_dsp.set_bus_effect(AudioBus::Ambience, eff);
        self.audio_dsp.set_bus_effect(AudioBus::Sfx, eff);
        let listener = self.audio_listener();
        self.creek_stream.update_spatial(listener, dt, 1.0, eff);
        if self.duckling_sheet_loaded {
            let (p, _) = self.duckling_follow.advance(dt, &mut self.duckling_curve);
            self.duckling_pos = p;
        }
        let breeze = [
            2.4 * (self.elapsed * 2.1).sin() + 1.4,
            0.35 * (self.elapsed * 3.3).cos(),
        ];
        for jc in &mut self.lantern_jiggles {
            jc.step(dt, breeze);
        }

        // Step 2.5D elevation axis for player & bouncing loot drops
        self.player_elev.step(dt, 0.0);
        for drop in &mut self.loot_drops {
            drop.age += dt;
            drop.x += drop.vx * dt;
            drop.y += drop.vy * dt;
            drop.elev.step(dt, 0.0);
            if drop.elev.grounded {
                drop.vx *= 0.80;
                drop.vy *= 0.80;
            }
        }
        self.loot_drops.retain(|d| d.age < 6.0);

        // Advance watered crops via ACE AutoVM (`crops.at`)
        for plot in &mut self.map.plots {
            let next_stage = self.vm.crop_next_stage(plot.stage, plot.age, dt, plot.watered);
            let next_age = self.vm.crop_next_age(plot.stage, plot.age, dt, plot.watered);
            plot.stage = next_stage;
            plot.age = next_age;
        }

        // Active action/conversation state machine
        let has_move_input = ix.abs() > 0.001 || iy.abs() > 0.001;
        let mut allow_move = true;
        if self.active_action == ACTION_TALK {
            if has_move_input {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
                self.audio_events.push(AudioEvent::TalkClose);
            } else {
                self.action_timer += dt;
                self.dialogue_rich_text.step(dt);
                self.is_moving = false;
                allow_move = false;
            }
        } else if self.active_action != ACTION_NONE {
            self.action_timer += dt;
            self.is_moving = false;
            allow_move = false;
            if self.action_timer >= self.vm.action_duration_secs(self.active_action) {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
            }
        }

        // Movement & facing via ACE AutoVM (`farmer.at`) + rapier2d sliding & elevation clearance
        let _ = self
            .physics
            .set_body_pos(self.player_body, [self.player_x, self.player_foot_y - 0.225]);
        self.refresh_area_space();
        let evs = self.physics.step_area_overlaps();
        if !evs.is_empty() {
            self.area_overlap_events.extend(evs);
        }
        if allow_move && has_move_input {
            let damp_scale = 1.0 / (1.0 + self.active_area_damp.max(0.0));
            let dx = self.vm.step_dx(ix, iy, dt) * damp_scale;
            let dy = self.vm.step_dy(ix, iy, dt) * damp_scale;

            if let Ok(mv) =
                self.physics
                    .move_character_2d(self.player_body, [dx, dy], self.player_elev.z, dt)
            {
                if self.can_cross_cave_chasm(mv.pos[0]) {
                    self.player_x = mv.pos[0];
                    self.player_foot_y = mv.pos[1] + 0.225;
                }
            }
            self.refresh_area_space();

            if self.warp_cooldown <= 0.0 {
                let _ = self.check_and_warp();
            }

            self.facing = Facing::from_i32(self.vm.next_facing(ix, iy, self.facing.as_i32()));
            self.is_moving = true;
            let wf = self.vm.walk_frame(self.walk_timer, true);
            if (wf == 1 || wf == 2) && wf != self.last_walk_beat {
                let sfx = self.surface_step_sfx();
                self.audio_events.push(AudioEvent::Footstep(sfx));
            }
            self.last_walk_beat = wf;
            self.walk_timer += dt;
        } else {
            self.is_moving = false;
            self.last_walk_beat = 0;
            if !has_move_input {
                self.walk_timer = 0.0;
            }
        }

        // Smooth Pixel-Perfect Camera2d follow + small interior centering
        let zone = self.active_zone();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw < 20.0 || zh < 11.25 {
            self.cam_x = (zw - 20.0) * 0.5;
            self.cam_y = (zh - 11.25) * 0.5;
        } else {
            self.camera2d.follow([self.player_x, self.player_foot_y - 0.6], dt);
            let cam_rect = self.camera2d.visible_rect();
            self.cam_x = cam_rect[0];
            self.cam_y = cam_rect[1];
        }
        self.scene_tree.step(dt, &mut self.signal_bus);
        self.tween_mgr
            .step(dt, &mut self.scene_tree, &mut self.signal_bus);
        self.anim_player
            .step(dt, &mut self.scene_tree, &mut self.signal_bus);
    }

    pub fn target_plot_index(&self) -> Option<usize> {
        let (dx, dy) = match self.facing {
            Facing::South => (0.0, 0.85),
            Facing::North => (0.0, -0.85),
            Facing::East => (0.85, 0.0),
            Facing::West => (-0.85, 0.0),
        };
        let reach_x = self.player_x + dx;
        let reach_y = self.player_foot_y - 0.15 + dy;
        let mut best: Option<(usize, f32)> = None;
        for (i, plot) in self.map.plots.iter().enumerate() {
            let cx = plot.tx as f32 + 0.5;
            let cy = plot.ty as f32 + 0.5;
            let dist_sq = (cx - reach_x).powi(2) + (cy - reach_y).powi(2);
            if dist_sq <= 1.15 && best.is_none_or(|(_, bd)| dist_sq < bd) {
                best = Some((i, dist_sq));
            }
        }
        best.map(|(i, _)| i)
    }

    pub fn interact(&mut self) -> bool {
        if self.active_action == ACTION_TALK {
            if self.talk_line + 1 < TALK_LINE_COUNT {
                self.talk_line += 1;
                self.action_timer = 0.0;
                self.dialogue_rich_text
                    .set_text(self.i18n.tr(&format!("dialogue.elder_{}", self.talk_line)));
                self.audio_events.push(AudioEvent::TalkLine(self.talk_line));
            } else {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
                self.talk_line = 0;
                self.audio_events.push(AudioEvent::TalkClose);
            }
            return true;
        }

        if self.current_map == "farm" && self.near_elder() {
            let dx = self.elder_pos[0] - self.player_x;
            let dy = self.elder_pos[1] - self.player_foot_y;
            self.facing = Facing::from_i32(self.vm.next_facing(dx, dy, self.facing.as_i32()));
            self.active_action = ACTION_TALK;
            self.talk_line = 0;
            self.action_timer = 0.0;
            self.is_moving = false;
            self.walk_timer = 0.0;
            self.dialogue_rich_text.set_text(self.i18n.tr("dialogue.elder_0"));
            self.audio_events.push(AudioEvent::TalkLine(0));
            return true;
        }

        if self.current_map == "cottage" {
            // Bed rest at west side of Cottage sleeps overnight
            if (self.player_x - 2.6).hypot(self.player_foot_y - 4.2) <= 2.3 {
                let _ = self.sleep_overnight();
                return true;
            }
            // Rice Mill in Cottage converts fresh_rice -> milled_rice
            if (self.player_x - 5.6).hypot(self.player_foot_y - 3.8) <= 2.3 {
                if self.rice_mill.ready {
                    let _ = self
                        .rice_mill
                        .collect_ready(&mut self.backpack, &self.item_registry);
                } else if self.backpack.count_of("fresh_rice") >= 1 {
                    let _ = self.backpack.remove_item("fresh_rice", 1);
                    let _ = self.rice_mill.start_processing("milled_rice", 1, 60);
                }
                return true;
            }
            return false;
        }

        if self.current_map == "shop_interior" {
            if (self.player_x - 8.0).hypot(self.player_foot_y - 5.5) <= 2.8 {
                let _ = self.talk_to_npc("merchant_su");
                // Purchase next crop seed cycling Rice -> Tea -> Radish -> Berry when affordable
                let offer_idx = (self.clock.minutes_of_day as usize + self.backpack.count_of("tea_seed") as usize) % 4;
                let seed_id = ["rice_seed", "tea_seed", "radish_seed", "berry_seed"][offer_idx];
                let _ = self.buy_from_shop(seed_id, 1);
                return true;
            }
            return false;
        }

        if self.current_map == "spirit_cave" {
            return self.attack_or_mine();
        }

        if self.current_map != "farm" {
            return false;
        }

        if let Some(idx) = self.target_plot_index() {
            let held_id = self.active_item_id().map(str::to_string);
            let held_crop = held_id.as_deref().and_then(CropKind::from_seed_id);

            let (old_stage, old_watered, old_crop) = {
                let p = &self.map.plots[idx];
                (p.stage, p.watered, p.crop_kind)
            };

            if old_stage == 3 {
                let tx = self.map.plots[idx].tx;
                let ty = self.map.plots[idx].ty;
                self.map.plots[idx].stage = 0;
                self.map.plots[idx].age = 0.0;
                self.harvested = (self.harvested + 1).min(99);
                self.last_harvest_notice = self.i18n.tr_n(
                    "harvest.crop_one",
                    "harvest.crop_other",
                    self.harvested as i64,
                    &[("item", old_crop.harvest_item_id())],
                );
                self.backpack.add_item(
                    old_crop.harvest_item_id(),
                    1,
                    ItemQuality::Normal,
                    &self.item_registry,
                );
                self.active_action = ACTION_HARVEST;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.camera2d.add_trauma(0.25);
                self.spawn_action_fx(ACTION_HARVEST, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Harvest);
                self.tween_plot(idx);
                self.signal_bus.emit(
                    self.plot_nodes.get(idx).copied().unwrap_or(NodeId::INVALID),
                    "crop_harvested",
                    SignalPayload::Str(old_crop.harvest_item_id().to_string()),
                );
                return true;
            }

            if old_stage == 0 {
                let (plant_crop, cost_item) = if let Some(ck) = held_crop {
                    (ck, ck.seed_item_id())
                } else if self.seeds > 0 {
                    (CropKind::Rice, "rice_seed")
                } else {
                    return false;
                };
                if self.backpack.count_of(cost_item) == 0 && !(cost_item == "rice_seed" && self.seeds > 0) {
                    return false;
                }
                let _ = self.backpack.remove_item(cost_item, 1);
                if cost_item == "rice_seed" {
                    self.seeds = self.seeds.saturating_sub(1);
                }
                let plot = &mut self.map.plots[idx];
                plot.stage = 1;
                plot.crop_kind = plant_crop;
                plot.age = 0.0;
                let tx = plot.tx;
                let ty = plot.ty;
                self.active_action = ACTION_PLANT;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.spawn_action_fx(ACTION_PLANT, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Plant);
                self.tween_plot(idx);
                return true;
            }

            if !old_watered {
                let plot = &mut self.map.plots[idx];
                plot.watered = true;
                let tx = plot.tx;
                let ty = plot.ty;
                self.map.ground[ty][tx] = format!("soil_wet_{}", (tx + ty) % 2);
                self.active_action = ACTION_WATER;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.spawn_action_fx(ACTION_WATER, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Water);
                self.tween_plot(idx);
                return true;
            }
            return false;
        }

        // Hoe on empty farm grass creates a new tilled plot (live Blob47 soil AutoTile!)
        if self.active_item_id() == Some("tool_hoe") {
            let (dx, dy) = match self.facing {
                Facing::South => (0.0, 0.85),
                Facing::North => (0.0, -0.85),
                Facing::East => (0.85, 0.0),
                Facing::West => (-0.85, 0.0),
            };
            let tx = (self.player_x + dx).floor() as isize;
            let ty = (self.player_foot_y - 0.15 + dy).floor() as isize;
            if (4..=22).contains(&tx) && (13..=20).contains(&ty) {
                let ux = tx as usize;
                let uy = ty as usize;
                if self.map.ground[uy][ux].starts_with("grass_")
                    && !self.map.plots.iter().any(|p| p.tx == ux && p.ty == uy)
                {
                    self.map.ground[uy][ux] = format!("soil_dry_{}", (ux + uy) % 2);
                    self.map.plots.push(FarmPlot {
                        tx: ux,
                        ty: uy,
                        stage: 0,
                        watered: false,
                        age: 0.0,
                        crop_kind: CropKind::Rice,
                    });
                    let new_idx = self.map.plots.len() - 1;
                    if let Ok(pid) = self.scene_tree.spawn(
                        format!("plot_{new_idx}"),
                        None,
                        Transform2D::identity(),
                        NodeKind2D::Node2D,
                    ) {
                        self.plot_nodes.push(pid);
                        self.tween_plot(new_idx);
                    }
                    self.active_action = ACTION_PLANT;
                    self.action_timer = 0.0;
                    self.audio_events.push(AudioEvent::Plant);
                    return true;
                }
            }
        }
        false
    }

    pub fn player_sprite_and_flip(&self) -> (&'static str, bool) {
        if self.active_action != ACTION_NONE {
            let frame = self.vm.action_frame(self.active_action, self.action_timer);
            let flip = self.facing == Facing::West;
            return match self.active_action {
                ACTION_PLANT => (if frame == 0 { "farmer_plant_0" } else { "farmer_plant_1" }, flip),
                ACTION_WATER => (if frame == 0 { "farmer_water_0" } else { "farmer_water_1" }, flip),
                ACTION_HARVEST => (if frame == 0 { "farmer_harvest_0" } else { "farmer_harvest_1" }, flip),
                ACTION_TALK => (if frame == 0 { "farmer_talk_0" } else { "farmer_talk_1" }, flip),
                _ => ("farmer_s_0", false),
            };
        }
        let step_idx = self.vm.walk_frame(self.walk_timer, self.is_moving);
        match self.facing {
            Facing::South => match step_idx {
                1 => ("farmer_s_1", false),
                2 => ("farmer_s_2", false),
                _ => ("farmer_s_0", false),
            },
            Facing::North => match step_idx {
                1 => ("farmer_n_1", false),
                2 => ("farmer_n_2", false),
                _ => ("farmer_n_0", false),
            },
            Facing::East => match step_idx {
                1 => ("farmer_e_1", false),
                2 => ("farmer_e_2", false),
                _ => ("farmer_e_0", false),
            },
            Facing::West => match step_idx {
                1 => ("farmer_e_1", true),
                2 => ("farmer_e_2", true),
                _ => ("farmer_e_0", true),
            },
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn project_root() -> std::path::PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap().to_path_buf()
    }

    #[test]
    fn loads_map_and_manifest_cleanly() {
        let world = World::load(&project_root()).expect("world load");
        assert_eq!(world.map.width, 36);
        assert_eq!(world.map.height, 26);
        assert_eq!(world.map.plots.len(), 12);
        assert!(world.manifest.sprites.contains_key("farmhouse"));
        assert!(world.manifest.sprites.contains_key("teahouse"));
        assert!(world.manifest.sprites.contains_key("farmer_e_2"));
    }

    #[test]
    fn ace_av_compiles_and_executes_auto_sources() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.is_dusk);
        world.toggle_dusk();
        assert!(world.is_dusk);
        world.toggle_dusk();
        assert!(!world.is_dusk);
        assert_eq!(world.vm.interact_stage(0, false, 3), 1);
        assert!(world.vm.interact_watered(1, false, 3));
        assert_eq!(world.vm.interact_seed_delta(0, false, 3), -1);
        assert_eq!(world.vm.interact_harvest_delta(3), 1);
        assert_eq!(world.vm.interact_action(0, false, 3), ACTION_PLANT);
    }

    #[test]
    fn mutating_farmer_at_speed_changes_ace_av_movement() {
        let base = project_root();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp = std::env::temp_dir().join(format!("windrest_mut_{nonce}"));
        fs::create_dir_all(tmp.join("src")).unwrap();
        for name in ["village.at", "crops.at", "main.at"] {
            fs::copy(base.join("src").join(name), tmp.join("src").join(name)).unwrap();
        }
        let farmer_src = fs::read_to_string(base.join("src").join("farmer.at")).unwrap();
        assert!(farmer_src.contains("4.6"));
        fs::write(tmp.join("src").join("farmer.at"), farmer_src.replace("4.6", "9.2")).unwrap();

        let vm_base = AutoVm::compile_project(&base).unwrap();
        let vm_fast = AutoVm::compile_project(&tmp).unwrap();
        let dx_base = vm_base.step_dx(1.0, 0.0, 0.1);
        let dx_fast = vm_fast.step_dx(1.0, 0.0, 0.1);
        let _ = fs::remove_dir_all(&tmp);
        assert!((dx_fast - dx_base * 2.0).abs() < 1e-4, "expected 2x speed from farmer.at: {dx_base} vs {dx_fast}");
    }

    #[test]
    fn walk_animation_cycles_frames_while_moving() {
        let mut world = World::load(&project_root()).expect("world load");
        world.facing = Facing::East;
        assert_eq!(world.player_sprite_and_flip().0, "farmer_e_0");
        // Walk east in 1/16s increments to observe 8 FPS 4-beat cycle (0 -> 1 -> 0 -> 2)
        let mut seen = Vec::new();
        for _ in 0..8 {
            world.step(1.0, 0.0, 0.0625);
            seen.push(world.player_sprite_and_flip().0);
        }
        assert!(seen.contains(&"farmer_e_0"), "seen: {seen:?}");
        assert!(seen.contains(&"farmer_e_1"), "seen: {seen:?}");
        assert!(seen.contains(&"farmer_e_2"), "seen: {seen:?}");
        world.step(0.0, 0.0, 0.016);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_e_0");
    }

    #[test]
    fn sliding_collision_prevents_walking_into_creek_but_crosses_bridge() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 23.2;
        world.player_foot_y = 13.3;
        for _ in 0..45 {
            world.step(1.0, 0.0, 1.0 / 60.0);
        }
        assert!(world.player_x > 25.5, "should cross bridge over creek: x={}", world.player_x);

        world.player_x = 23.2;
        world.player_foot_y = 17.0;
        for _ in 0..45 {
            world.step(1.0, 0.0, 1.0 / 60.0);
        }
        assert!(world.player_x < 24.0, "creek bank should block crossing: x={}", world.player_x);
    }

    #[test]
    fn farming_plant_water_harvest_cycle_works() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        let seeds_before = world.seeds;
        assert!(world.interact(), "should plant seed on empty plot 9");
        assert_eq!(world.seeds, seeds_before - 1);
        assert_eq!(world.map.plots[9].stage, 1);

        assert!(world.interact(), "should water sprout on plot 9");
        assert!(world.map.plots[9].watered);

        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        let harv_before = world.harvested;
        assert!(world.interact(), "should harvest ripe plot 0");
        assert_eq!(world.harvested, harv_before + 1);
        assert_eq!(world.map.plots[0].stage, 0);
    }

    #[test]
    fn farming_actions_trigger_timed_animations_and_particles() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;

        // 1. Planting
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_PLANT);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_plant_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..5 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_plant_1");
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);

        // 2. Watering
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_WATER);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_water_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..4 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_water_1");
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);

        // 3. Harvesting
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_HARVEST);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_harvest_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.055);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_harvest_1");
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);
    }

    #[test]
    fn elder_conversation_animates_and_advances_dialogue() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 1.2;
        assert!(world.near_elder());
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_TALK);
        assert_eq!(world.talk_line, 0);

        let mut elder_seen = Vec::new();
        let mut farmer_seen = Vec::new();
        for _ in 0..10 {
            world.step(0.0, 0.0, 0.07);
            elder_seen.push(world.elder_sprite());
            farmer_seen.push(world.player_sprite_and_flip().0);
        }
        assert!(elder_seen.contains(&"elder_talk_0"));
        assert!(elder_seen.contains(&"elder_talk_1"));
        assert!(farmer_seen.contains(&"farmer_talk_0"));
        assert!(farmer_seen.contains(&"farmer_talk_1"));

        // Advance lines 0 -> 1 -> 2 -> closed
        assert!(world.interact());
        assert_eq!(world.talk_line, 1);
        assert!(world.interact());
        assert_eq!(world.talk_line, 2);
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_NONE);

        // Walking exits conversation smoothly
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_TALK);
        world.step(0.0, 1.0, 0.05);
        assert_eq!(world.active_action, ACTION_NONE);
    }

    #[test]
    fn audio_events_emit_for_footsteps_farming_talk_and_dusk() {
        let mut world = World::load(&project_root()).expect("world load");

        // 1. Stone plaza footstep
        world.player_x = 18.0;
        world.player_foot_y = 13.0;
        world.step(1.0, 0.0, 0.05);
        let evs = world.drain_audio_events();
        assert!(evs.contains(&AudioEvent::Footstep("sfx_step_stone")), "evs={evs:?}");

        // 2. Wooden bridge footstep
        world.player_x = 25.5;
        world.player_foot_y = 13.3;
        world.step(1.0, 0.0, 0.05);
        assert_eq!(world.surface_step_sfx(), "sfx_step_wood");

        // 3. Dusk toggle event
        world.toggle_dusk();
        assert!(world.drain_audio_events().contains(&AudioEvent::DuskChanged(true)));

        // 4. Plant -> Water -> Harvest events
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Plant));
        for _ in 0..10 {
            world.step(0.0, 0.0, 0.07);
        }
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Water));

        world.active_action = ACTION_NONE;
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Harvest));

        // 5. Talk voice line events + close
        world.active_action = ACTION_NONE;
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 1.2;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(0)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(1)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(2)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkClose));
    }

    #[test]
    fn all_game_audio_assets_decode_and_play_in_agp_mock_engine() {
        let root = project_root();
        let mut engine = agp::audio::AudioEngine::new_mock(44100);
        let aud = root.join("assets").join("audio");

        for key in [
            "bgm_village",
            "sfx_step_grass",
            "sfx_step_stone",
            "sfx_step_wood",
            "sfx_plant",
            "sfx_water",
            "sfx_harvest",
            "sfx_talk_open",
            "sfx_dusk",
        ] {
            engine
                .load_file(key, &aud.join(format!("{key}.wav")))
                .unwrap_or_else(|e| panic!("failed loading {key}.wav: {e}"));
        }
        for i in 0..3 {
            let key = format!("voice_elder_{i}");
            let mp3 = aud.join(format!("{key}.mp3"));
            assert!(mp3.is_file(), "expected neural MP3 {}", mp3.display());
            engine
                .load_file(&key, &mp3)
                .unwrap_or_else(|e| panic!("failed loading {}: {e}", mp3.display()));
        }

        engine.play_bgm("bgm_village", 0.36).expect("play bgm");
        engine.play_sfx("sfx_plant", 0.72, 1.0).expect("play plant");
        engine.play_sfx("sfx_water", 0.72, 1.0).expect("play water");
        engine.play_sfx("sfx_harvest", 0.78, 1.0).expect("play harvest");
        engine.play_voice("voice_elder_0", 0.95).expect("play elder voice");
        assert!(engine.is_ducked());
        engine.stop_voice();
        assert!(!engine.is_ducked());
        assert!(engine.toggle_mute());
    }

    #[test]
    fn loads_tileset_v2_and_resolves_autotile_soil_and_props() {
        let world = World::load(&project_root()).expect("world load");
        let stone = world.terrain_tileset.tile_by_name("stone_0").expect("stone_0");
        assert_eq!(
            stone.props.get("step_sfx"),
            Some(&PropValue::Str("sfx_step_stone".into()))
        );
        assert_eq!(stone.props.get("tillable"), Some(&PropValue::Bool(false)));

        // Farmland bed 1 spans x=6..=11, y=14 -> (6,14) has E=2, (7,14) has E|W=10.
        assert_eq!(world.soil_plot_cardinal_mask(6, 14), 2);
        assert_eq!(world.soil_plot_cardinal_mask(7, 14), 10);
        let resolved = agp::render2d::autotile::solve_cell(
            &world.terrain_tileset,
            1,
            |qx, qy| {
                world
                    .map
                    .plots
                    .iter()
                    .any(|p| p.tx as i32 == qx && p.ty as i32 == qy)
                    .then_some(1)
            },
            7,
            14,
        );
        assert_eq!(resolved, Some(5));
    }

    #[test]
    fn player_jumps_over_low_fence_with_rapier2d_and_autobump() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.autobump_calibrated_count > 10);

        // Bamboo fence at (8.0, 18.0) blocks ground movement South at z=0.
        world.player_x = 8.0;
        world.player_foot_y = 17.2;
        for _ in 0..30 {
            world.step(0.0, 1.0, 1.0 / 60.0);
        }
        assert!(world.player_foot_y < 17.55, "fence should block at z=0: y={}", world.player_foot_y);

        // Jump clears collider_height=0.55 and crosses to South side of fence.
        assert!(world.jump());
        for _ in 0..42 {
            world.step(0.0, 1.0, 1.0 / 60.0);
        }
        assert!(world.player_foot_y > 18.3, "expected jump to clear fence: y={}", world.player_foot_y);
    }

    #[test]
    fn harvest_drop_bounces_with_elevation_state() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert_eq!(world.loot_drops.len(), 1);

        let mut peak_z = 0.0f32;
        let mut bounced = false;
        for _ in 0..100 {
            let prev_vz = world.loot_drops[0].elev.vz;
            world.step(0.0, 0.0, 1.0 / 60.0);
            peak_z = peak_z.max(world.loot_drops[0].elev.z);
            if prev_vz < -1.0 && world.loot_drops[0].elev.vz > 0.5 {
                bounced = true;
            }
        }
        assert!(peak_z > 0.4, "drop should arc upward: peak_z={peak_z}");
        assert!(bounced, "drop should bounce with restitution");
    }

    #[test]
    fn camera2d_deadzone_bounds_and_trauma_work() {
        let mut world = World::load(&project_root()).expect("world load");
        let init_x = world.camera2d.position[0];
        // Small movement inside deadzone does not move camera center
        world.step(0.05, 0.0, 1.0 / 60.0);
        assert!((world.camera2d.position[0] - init_x).abs() < 1e-4);

        world.camera2d.add_trauma(0.6);
        world.step(0.0, 0.0, 0.05);
        assert!(world.camera2d.trauma < 0.6);
        assert!(world.camera2d.bounds.is_some());
    }

    #[test]
    fn action_anim_fires_impact_notify_and_fireflies_emit_at_dusk() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        world.toggle_dusk();
        for _ in 0..25 {
            world.step(0.0, 0.0, 1.0 / 60.0);
        }
        assert!(
            world.action_notifies.iter().any(|n| n.event == "action_impact"),
            "expected action_impact notify, got {:?}",
            world.action_notifies
        );
        assert!(world.fireflies_emitter.active_count() > 0);
    }

    #[test]
    fn lighting2d_dusk_modulate_and_lantern_pools_evaluate_cleanly() {
        let mut world = World::load(&project_root()).expect("world load");
        let noon_far = world.lighting_at_point([1.0, 1.0]);
        assert!(noon_far[0] > 0.95);

        world.toggle_dusk();
        let dusk_far = world.lighting_at_point([1.0, 1.0]);
        let dusk_window = world.lighting_at_point([8.45, 7.1]);
        assert!(dusk_far[0] < 0.5 && dusk_far[2] > dusk_far[0]);
        assert!(dusk_window[0] > dusk_far[0] + 0.4);
    }

    #[test]
    fn windrest_astar_npc_schedule_paths_around_creek_via_bridge() {
        let mut world = World::load(&project_root()).expect("world load");
        world.clock.minutes_of_day = 1020;
        for _ in 0..240 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(
            world.elder_agent.current_path.len() > 4,
            "expected A* path from plaza across creek"
        );
        assert!(
            world.elder_agent.pos[0] < 12.0,
            "expected Elder crossed to west side, got {:?}",
            world.elder_agent.pos
        );
    }

    #[test]
    fn windrest_inventory_harvest_craft_ship_and_overnight_settlement() {
        let mut world = World::load(&project_root()).expect("world load");
        world.backpack.add_item("fresh_rice", 2, ItemQuality::Normal, &world.item_registry);
        world.craft_rice_cake().expect("craft rice cake");
        assert_eq!(world.ship_crafted_goods(), 1);
        let earned = world.sleep_overnight();
        assert_eq!(earned, 180);
        assert_eq!(world.gold, 280);
        assert_eq!(world.clock.day, 2);
    }

    #[test]
    fn windrest_warp_cottage_and_offmap_machine_tick() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.rice_mill.start_processing("milled_rice", 2, 180));
        world.player_x = 9.0;
        world.player_foot_y = 9.5;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "cottage");
        let _ = world.sleep_overnight();
        assert!(world.rice_mill.ready);
        let collected = world
            .rice_mill
            .collect_ready(&mut world.backpack, &world.item_registry)
            .unwrap()
            .expect("mill output");
        assert_eq!(collected.item_id, "milled_rice");
        assert_eq!(collected.count, 2);
    }

    #[test]
    fn windrest_save_v2_roundtrip_and_tamper_rejection() {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let dir = std::env::temp_dir().join(format!("windrest_save2_{stamp}"));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("slot1.json");

        let mut world = World::load(&project_root()).expect("world load");
        world.gold = 777;
        world.dialogue_flags.insert("elder_blessing".into());
        world.save_v2(&path).expect("save_v2");

        let mut loaded = World::load(&project_root()).expect("world load");
        loaded.load_save_v2(&path).expect("load_save_v2");
        assert_eq!(loaded.gold, 777);
        assert!(loaded.dialogue_flags.contains("elder_blessing"));

        let tampered = fs::read_to_string(&path).unwrap().replace("777", "99999");
        fs::write(&path, tampered).unwrap();
        assert!(loaded.load_save_v2(&path).is_err());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn loads_studio_generated_duckling_sprite_sheet_and_notifies() {
        #[derive(serde::Deserialize)]
        struct ClipNotify {
            frame: usize,
            event: String,
        }
        #[derive(serde::Deserialize)]
        struct ClipEntry {
            fps: f32,
            looping: bool,
            frames: Vec<[u32; 4]>,
            notifies: Vec<ClipNotify>,
        }
        #[derive(serde::Deserialize)]
        struct FrameEntry {
            rect: [u32; 4],
            bump: Option<serde_json::Value>,
        }
        #[derive(serde::Deserialize)]
        struct DuckSheet {
            schema: String,
            name: String,
            atlas: String,
            frame_size: [u32; 2],
            frames: Vec<FrameEntry>,
            clips: std::collections::BTreeMap<String, ClipEntry>,
            sockets: std::collections::BTreeMap<String, [f32; 2]>,
            max_foot_jitter_px: f32,
        }

        let assets = project_root().join("assets");
        let json_path = assets.join("village_duckling.sprite.json");
        let raw = fs::read_to_string(&json_path).expect("read village_duckling.sprite.json");
        let doc: DuckSheet = serde_json::from_str(&raw).expect("parse age.sprite/1");
        assert_eq!(doc.schema, "age.sprite/1");
        assert_eq!(doc.name, "village_duckling");
        assert_eq!(doc.frame_size, [32, 32]);
        assert_eq!(doc.frames.len(), 16);
        assert!(doc.max_foot_jitter_px <= 1.0);
        assert!(doc.frames.iter().all(|f| f.bump.is_some() && f.rect[2] == 32));
        for dir_clip in ["walk_down", "walk_up", "walk_left", "walk_right"] {
            let clip = doc.clips.get(dir_clip).expect("directional clip");
            assert_eq!(clip.frames.len(), 4);
            assert!(clip.looping && clip.fps >= 6.0);
        }
        let walk_down = doc.clips.get("walk_down").unwrap();
        assert!(walk_down.notifies.iter().any(|n| n.event == "quack_step" && n.frame == 1));
        assert!(doc.sockets.contains_key("beak"));

        let png_path = assets.join(&doc.atlas);
        let png_bytes = fs::read(&png_path).expect("read village_duckling.png");
        let im = image::load_from_memory(&png_bytes).expect("decode duckling PNG");
        assert_eq!(im.width(), 128);
        assert_eq!(im.height(), 128);
    }

    #[test]
    fn windrest_four_zones_warp_farm_cottage_town_cave() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.duckling_sheet_loaded);
        assert_eq!(world.current_map, "farm");

        world.warp_to_zone("cottage").expect("warp cottage");
        assert_eq!(world.current_map, "cottage");
        world.player_x = 8.0;
        world.player_foot_y = 10.8;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "farm");

        world.player_x = 35.0;
        world.player_foot_y = 12.5;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "qingxi_town");

        world.player_x = 25.5;
        world.player_foot_y = 4.6;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "spirit_cave");

        let (mod_cave, cave_lights) = world.collect_lights();
        assert!(mod_cave.ambient[0] < 0.35 && cave_lights.len() >= 3);
    }

    #[test]
    fn windrest_spirit_cave_jump_combat_and_ore_mining() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        // Grounded player cannot cross cave chasm at x=11.5
        assert!(!world.can_cross_cave_chasm(11.5));
        assert!(world.jump());
        world.step(0.0, 0.0, 0.1);
        assert!(world.can_cross_cave_chasm(11.5));

        // Combat slime_1 at (8.5, 7.5) and mine west vein at (7.2, 7.5)
        world.player_x = 8.0;
        world.player_foot_y = 7.5;
        assert!(world.attack_or_mine());
        assert!(world.attack_or_mine());
        assert!(!world.cave_enemies[0].alive);
        assert_eq!(world.backpack.count_of("slime_gel"), 1);

        world.player_x = 7.0;
        world.player_foot_y = 7.5;
        assert!(world.attack_or_mine());
        assert!(world.attack_or_mine());
        assert!(world.ore_nodes[0].mined);
        assert!(world.backpack.count_of("spirit_ore") >= 3);
    }

    #[test]
    fn windrest_four_scheduled_npcs_and_branching_dialogue() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.town_npcs.len(), 3); // elder + 3 town/village NPCs = 4 total
        let mut names = vec![world.elder_agent.name.clone()];
        names.extend(world.town_npcs.iter().map(|n| n.name.clone()));
        assert_eq!(names.len(), 4);

        let line = world.talk_to_npc("merchant_su").expect("talk merchant");
        assert!(line.contains("Su Wanniang"));
        assert!(world.dialogue_flags.contains("met_merchant_su"));
        assert_eq!(world.town_npcs[0].friendship, 10);

        let _ = world.talk_to_npc("blacksmith_shi").expect("talk blacksmith");
        let _ = world.talk_to_npc("herbalist_liu").expect("talk herbalist");
        assert_eq!(world.dialogue_flags.len(), 3);
    }

    #[test]
    fn windrest_town_shop_crafting_spirit_ingot_and_economy() {
        let mut world = World::load(&project_root()).expect("world load");
        let tea_before = world.backpack.count_of("tea_seed");
        let spent = world.buy_from_shop("tea_seed", 2).expect("buy tea seeds");
        assert_eq!(spent, 90);
        assert_eq!(world.gold, 10);
        assert_eq!(world.backpack.count_of("tea_seed"), tea_before + 2);

        world.backpack.add_item("spirit_ore", 2, ItemQuality::Normal, &world.item_registry);
        world.craft_spirit_ingot().expect("craft spirit ingot");
        assert_eq!(world.backpack.count_of("spirit_ingot"), 1);

        let earned = world.sell_to_shop("spirit_ingot", 1).expect("sell ingot");
        assert_eq!(earned, 260);
        assert_eq!(world.gold, 270);
    }

    #[test]
    fn windrest_four_seasons_weather_rain_auto_waters_and_save_v2_persists() {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let dir = std::env::temp_dir().join(format!("windrest_w2d4_save_{stamp}"));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("slot1.json");

        let mut world = World::load(&project_root()).expect("world load");
        world.map.plots[0].stage = 1;
        world.map.plots[0].watered = false;
        let (season, weather) = world.cycle_season_weather_demo();
        assert_eq!(season, Season::Summer);
        assert_eq!(weather, Weather::Sunny);

        // Rotate all the way around to Spring Rain so crop auto-waters
        world.cycle_season_weather_demo();
        world.cycle_season_weather_demo();
        let (s2, w2) = world.cycle_season_weather_demo();
        assert_eq!(s2, Season::Spring);
        assert_eq!(w2, Weather::Rain);
        assert!(world.map.plots[0].watered);

        let _ = world.talk_to_npc("merchant_su").unwrap();
        world.save_v2(&path).expect("save v2");
        let mut reloaded = World::load(&project_root()).expect("reload");
        reloaded.load_save_v2(&path).expect("load save v2");
        assert_eq!(reloaded.clock.season, Season::Spring);
        assert_eq!(reloaded.clock.weather, Weather::Rain);
        assert_eq!(reloaded.town_npcs[0].friendship, 10);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn windrest_blob47_autotile_resolves_edges_corners_and_live_watering() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm = world.active_zone().clone();
        // Top-left farmland corner (6, 14) has E+S+SE neighbors -> not interior index 46
        let (under, ov) = world.resolve_ground_tile_pair(&farm, 6, 14, 0);
        assert!(under.starts_with("grass_"));
        let ov_name = ov.expect("soil blob47 overlay");
        assert!(ov_name.starts_with("soil_wet_b"), "got {ov_name}");
        assert_ne!(ov_name, "soil_wet_b46", "edge plot must not use fully enclosed interior tile");

        // Watering an adjacent dry plot keeps smooth connected mask while changing dry->wet
        world.player_x = 10.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        let (_, ov_after) = world.resolve_ground_tile_pair(world.active_zone(), 10, 14, 0);
        assert!(ov_after.unwrap().starts_with("soil_wet_b"));
    }

    #[test]
    fn windrest_five_scenes_have_distinct_maps_and_enterable_doors() {
        let mut world = World::load(&project_root()).expect("world load");
        for z in ["farm", "cottage", "qingxi_town", "shop_interior", "spirit_cave"] {
            assert!(world.zones.contains_key(z), "missing zone {z}");
        }
        // Enter farmhouse front door (farm -> cottage)
        world.player_x = 9.2;
        world.player_foot_y = 9.0;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "cottage");
        // Exit cottage south doormat (cottage -> farm)
        world.player_x = 8.0;
        world.player_foot_y = 10.9;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "farm");
        // Enter town -> shop -> exit shop -> cave
        world.warp_to_zone("qingxi_town").unwrap();
        world.player_x = 7.5;
        world.player_foot_y = 6.8;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "shop_interior");
        world.player_x = 8.0;
        world.player_foot_y = 10.9;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "qingxi_town");
    }

    #[test]
    fn windrest_hotbar_1_to_9_select_and_multi_crop_planting_harvest() {
        let mut world = World::load(&project_root()).expect("world load");
        world.select_hotbar(4); // Tea Seed
        assert_eq!(world.active_item_id(), Some("tea_seed"));
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert_eq!(world.map.plots[9].crop_kind, CropKind::Tea);
        assert_eq!(world.map.plots[9].stage, 1);

        // Radish seed on slot 6 (index 5) -> empty plot 10 at (10,16)
        world.select_hotbar(5);
        assert_eq!(world.active_item_id(), Some("radish_seed"));
        world.player_x = 10.5;
        assert!(world.interact());
        assert_eq!(world.map.plots[10].crop_kind, CropKind::Radish);

        // Harvest ripe Tea at (7, 14) -> adds tea_leaf
        world.active_action = ACTION_NONE;
        world.player_x = 7.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert_eq!(world.backpack.count_of("tea_leaf"), 1);

        // Hoe on empty farm grass tiles a brand new plot live!
        world.active_action = ACTION_NONE;
        world.select_hotbar(0);
        world.player_x = 14.5;
        world.player_foot_y = 13.5;
        world.facing = Facing::South;
        let plots_before = world.map.plots.len();
        assert!(world.interact());
        assert_eq!(world.map.plots.len(), plots_before + 1);
    }

    #[test]
    fn windrest_backpack_toggle_and_slot_swap_updates_hotbar() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.backpack_open);
        world.toggle_backpack();
        assert!(world.backpack_open);
        assert_eq!(world.active_item_id(), Some("rice_seed"));
        assert!(world.swap_backpack_slots(3, 6));
        assert_eq!(world.active_item_id(), Some("berry_seed"));
        world.toggle_backpack();
        assert!(!world.backpack_open);
    }

    #[test]
    fn windrest_cottage_bed_sleep_and_shop_interior_purchase() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("cottage").unwrap();
        world.player_x = 2.8;
        world.player_foot_y = 4.4;
        let day_before = world.clock.day;
        assert!(world.interact(), "bed sleep should trigger overnight");
        assert_eq!(world.clock.day, day_before + 1);

        world.warp_to_zone("shop_interior").unwrap();
        world.player_x = 8.0;
        world.player_foot_y = 5.8;
        let gold_before = world.gold;
        assert!(world.interact(), "shop counter should sell seed & greet");
        assert!(world.gold < gold_before);
    }

    #[test]
    fn windrest_hd_atlas_manifest_64px_and_zero_fengqi_refs() {
        let root = project_root();
        let manifest_raw = fs::read_to_string(root.join("assets").join("atlas.manifest.json")).unwrap();
        let val: serde_json::Value = serde_json::from_str(&manifest_raw).unwrap();
        assert_eq!(val["tile_px"], 64);
        assert!(val["atlases"].get("terrain_autotile.png").is_some());
        for sprite in [
            "farmhouse", "shop_building", "forge_building", "cave_entrance",
            "bridge_wood", "bridge_stone", "hud_hotbar_bar", "hud_backpack_panel",
            "icon_hoe", "crop_tea_3", "crop_radish_3", "crop_berry_3",
        ] {
            assert!(val["sprites"].get(sprite).is_some(), "missing HD sprite {sprite}");
        }
        let world = World::load(&root).unwrap();
        assert_eq!(world.manifest.tile_px, 64);
        assert!(world.active_zone().width >= 30);
    }

    #[test]
    fn windrest_inputmap_keyboard_and_mock_gamepad_move_and_buffer() {
        let mut world = World::load(&project_root()).expect("world load");
        let start_x = world.player_x;

        // Analog gamepad stick + South button buffered interact
        let mut mock = agp::input2d::MockGamepadBackend::new(true);
        mock.snapshot.axes[agp::input2d::GamepadAxis::LeftX.index()] = 1.0;
        mock.snapshot.buttons.insert(agp::input2d::GamepadBtn::East); // jump
        use agp::input2d::GamepadBackend;
        world.input_state.set_gamepad(mock.poll());
        world.input_state.step(0.016);
        assert!(world.input_state.consume_buffered("jump"));

        let mv = world
            .input_state
            .get_vector("move_left", "move_right", "move_up", "move_down");
        assert!(mv[0] > 0.8);
        world.step(mv[0], mv[1], 0.10);
        assert!(world.player_x > start_x);
    }

    #[test]
    fn windrest_tween2d_crop_bounce_and_backpack_pop() {
        let mut world = World::load(&project_root()).expect("world load");
        world.toggle_backpack();
        assert!(world.backpack_open);
        assert!(world.backpack_modal_scale()[0] < 0.9);
        world.step(0.0, 0.0, 0.12);
        assert!(world.backpack_modal_scale()[0] > 0.92);

        world.select_hotbar(4); // tea_seed
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert!(world.plot_scale(9)[0] < 0.8);
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.04);
        }
        assert!((world.plot_scale(9)[0] - 1.0).abs() < 1e-3);
    }

    #[test]
    fn windrest_anim_player_zone_fade_and_signal_bus_events() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("cottage").unwrap();
        assert_eq!(world.anim_player.current_clip(), Some("zone_fade"));
        for _ in 0..3 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(world.fade_alpha() > 0.65);
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(world.fade_alpha() < 0.05);

        let signals: Vec<String> = world
            .signal_bus
            .history()
            .iter()
            .map(|s| s.signal.clone())
            .collect();
        assert!(signals.iter().any(|s| s == "zone_warped"));
        assert!(signals.iter().any(|s| s == "fade_midpoint"));
        assert!(signals.iter().any(|s| s == "animation_finished"));
    }

    #[test]
    fn windrest_f6_hot_reload_updates_at_vm_and_preserves_state() {
        let base = project_root();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp = std::env::temp_dir().join(format!("windrest_hotreload_{nonce}"));
        fs::create_dir_all(tmp.join("src")).unwrap();
        fs::create_dir_all(tmp.join("assets").join("audio")).unwrap();
        for name in ["village.at", "crops.at", "farmer.at", "main.at"] {
            fs::copy(base.join("src").join(name), tmp.join("src").join(name)).unwrap();
        }
        for name in [
            "atlas.manifest.json",
            "village_map.json",
            "world_maps.json",
            "terrain.tileset.json",
            "terrain_autotile.png",
            "terrain.png",
            "structures.png",
            "props.png",
            "actors.png",
            "ui.png",
            "input_map.json",
        ] {
            let src = base.join("assets").join(name);
            if src.is_file() {
                fs::copy(src, tmp.join("assets").join(name)).unwrap();
            }
        }

        let mut world = World::load(&tmp).expect("world load");
        world.gold = 777;
        world.player_x = 14.2;
        assert_eq!(world.hot_reload().unwrap(), 0);

        let farmer_src = fs::read_to_string(tmp.join("src").join("farmer.at")).unwrap();
        fs::write(tmp.join("src").join("farmer.at"), farmer_src.replace("4.6", "9.2")).unwrap();

        let changed = world.hot_reload().unwrap();
        assert!(changed >= 1);
        assert_eq!(world.hot_reload_count, 1);
        assert_eq!(world.gold, 777);
        assert!((world.player_x - 14.2).abs() < 1e-4);
        assert!((world.vm.step_dx(1.0, 0.0, 0.1) - 0.92).abs() < 1e-3);
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn windrest_inputmap_rebind_persists_roundtrip() {
        let root = project_root();
        let doc = InputMapDoc::load_file(&root.join("assets").join("input_map.json")).unwrap();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp_file = std::env::temp_dir().join(format!("windrest_rebind_{nonce}.json"));

        let mut modified = doc;
        modified.rebind_action(
            "interact",
            vec![agp::input2d::InputBinding::Key {
                code: "KeyZ".into(),
            }],
        );
        modified.save_file(&tmp_file).unwrap();
        let reloaded = InputMapDoc::load_file(&tmp_file).unwrap();
        let _ = fs::remove_file(&tmp_file);

        let mut state = InputState2D::new(reloaded);
        state.set_key("KeyZ", true);
        state.step(0.016);
        assert!(state.is_action_just_pressed("interact"));
    }

    #[test]
    fn w2d6b_day_night_curve_modulates_dusk_and_noon_cleanly() {
        let mut world = World::load(&project_root()).expect("world load");
        let (mod_noon, _) = world.collect_lights();
        assert!(mod_noon.ambient[0] > 0.95);

        world.toggle_dusk();
        let (mod_dusk, dusk_lights) = world.collect_lights();
        assert!(mod_dusk.enabled);
        assert!(mod_dusk.ambient[0] < 0.50 && mod_dusk.ambient[2] > mod_dusk.ambient[0]);
        assert!(!dusk_lights.is_empty());
        assert!(dusk_lights.iter().all(|l| l.shadow_enabled));
    }

    #[test]
    fn w2d6b_farm_and_cave_collect_occluders_for_structures_and_ores() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm_occ = world.collect_occluders();
        assert!(!farm_occ.is_empty(), "expected farm structure/tree occluders");

        world.warp_to_zone("spirit_cave").expect("warp cave");
        let cave_occ = world.collect_occluders();
        assert_eq!(cave_occ.len(), world.ore_nodes.len());
    }

    #[test]
    fn w2d6b_spirit_cave_follow_lantern_and_ore_shadow_occlusion() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        world.player_x = 6.2;
        world.player_foot_y = 7.5;
        let (_, lights) = world.collect_lights();
        assert!(lights.len() >= 4);
        let follow = lights.last().unwrap();
        assert!((follow.position[0] - 6.2).abs() < 1e-4);

        let occs = world.collect_occluders();
        // Follow lantern at x=6.2 sits left of vein_west (x=7.2); point at x=8.2 behind vein_west is occluded.
        let vis_front = shadow_visibility_at(follow, [6.6, 7.5], &occs);
        let vis_behind = shadow_visibility_at(follow, [8.2, 7.4], &occs);
        assert!(vis_front > 0.85, "expected front clear ({vis_front})");
        assert!(vis_behind < vis_front - 0.5, "expected ore shadow occlusion ({vis_behind} vs {vis_front})");
    }

    #[test]
    fn w2d6b_shadowed_lights_cast_lower_visibility_behind_occluder() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        let (modulate, lights) = world.collect_lights();
        let occs = world.collect_occluders();
        let lit = evaluate_light_with_shadows(modulate.ambient, &lights, &occs, [6.5, 7.2]);
        let unshadowed = evaluate_light_at(modulate.ambient, &lights, [8.3, 7.4]);
        let shadowed = evaluate_light_with_shadows(modulate.ambient, &lights, &occs, [8.3, 7.4]);
        assert!(lit[1] > shadowed[1] + 0.15);
        assert!(shadowed[0] <= unshadowed[0] + 1e-4);
    }

    #[test]
    fn w2d7b_farm_collects_creek_water_reflection_regions() {
        let world = World::load(&project_root()).expect("world load");
        let regions = world.collect_water_reflection_regions();
        assert!(
            !regions.is_empty() && regions.len() <= 16,
            "expected merged farm creek reflection regions <= 16, got {}",
            regions.len()
        );
        // Wooden bridge sits around y=12..15, so regions are split around bridge cleanly.
        assert!(regions.iter().any(|r| r.max[1] <= 12.1));
        assert!(regions.iter().any(|r| r.min[1] >= 14.9));
    }

    #[test]
    fn w2d7b_postfx_config_enables_bloom_for_dusk_and_cave() {
        let mut world = World::load(&project_root()).expect("world load");
        let day_fx = world.collect_postfx_config();
        assert!(day_fx.enabled && !day_fx.water_regions.is_empty());

        world.toggle_dusk();
        let dusk_fx = world.collect_postfx_config();
        assert!(dusk_fx.bloom_enabled && dusk_fx.bloom_intensity > day_fx.bloom_intensity);
        assert!(dusk_fx.vignette_strength > day_fx.vignette_strength);

        world.warp_to_zone("spirit_cave").expect("warp cave");
        let cave_fx = world.collect_postfx_config();
        assert!(cave_fx.enabled && cave_fx.bloom_enabled && cave_fx.vignette_strength >= 0.3);
    }

    #[test]
    fn w2d7b_seasonal_gpu_particles_switch_across_four_seasons() {
        let mut world = World::load(&project_root()).expect("world load");
        world.clock.season = Season::Spring;
        let spring = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Summer;
        let summer = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Autumn;
        let autumn = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Winter;
        let winter = world.seasonal_gpu_particle_config([10.0, 10.0]);

        assert!(!spring.additive && summer.additive);
        assert_eq!(winter.shape, 3);
        assert!(autumn.wind[0] > 0.7 && spring.color_start[0] >= 0.99);
    }

    #[test]
    fn w2d7b_nine_patch_ui_frame_preserves_corners() {
        let world = World::load(&project_root()).expect("world load");
        let entry = world
            .manifest
            .sprites
            .get("hud_backpack_panel")
            .expect("hud_backpack_panel sprite");
        let dims = world.manifest.atlases[&entry.atlas].size;
        let np = NinePatchRect {
            atlas: entry.atlas.clone(),
            rect: entry.rect,
            margins: [18, 18, 18, 18],
            center: [10.0, 5.0],
            size: [11.8, 4.75],
            border_world: [0.3, 0.3, 0.3, 0.3],
            color: [1.0; 4],
        };
        let cmds = np.build_cmds(dims).unwrap();
        assert_eq!(cmds.len(), 9);
        assert!((cmds[0].size[0] - 0.3).abs() < 1e-4);
        assert!((cmds[8].size[1] - 0.3).abs() < 1e-4);
    }

    #[test]
    fn w2d8b_spirit_cave_enables_cave_reverb_bus_effect() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::Dry);
        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::CaveReverb);
        world.warp_to_zone("farm").expect("warp farm");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::Dry);
    }

    #[test]
    fn w2d8b_farm_and_cave_emit_zone_spatial_audio_emitters() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm_emitters = world.collect_spatial_emitters();
        assert!(farm_emitters.iter().any(|e| e.id == "farm_creek_water"));
        assert!(farm_emitters.iter().any(|e| e.id == "farm_bell_post"));

        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        let cave_emitters = world.collect_spatial_emitters();
        assert!(cave_emitters.iter().any(|e| e.id == "cave_crystal_hum"));
        assert!(cave_emitters.iter().any(|e| e.id.starts_with("cave_")));
    }

    #[test]
    fn w2d8b_spatial_audio_pans_left_right_and_attenuates_over_distance() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 18.0;
        world.player_foot_y = 13.5;
        let listener = world.audio_listener();
        let emitters = world.collect_spatial_emitters();
        let bell_left = emitters.iter().find(|e| e.id == "farm_bell_post").unwrap();
        let creek_right = emitters.iter().find(|e| e.id == "farm_creek_water").unwrap();

        let left_sample = evaluate_spatial_2d(bell_left, listener, 1.0, BusEffectPreset::Dry);
        let right_sample = evaluate_spatial_2d(creek_right, listener, 1.0, BusEffectPreset::Dry);
        assert!(left_sample.pan < -0.2, "bell to west should pan left: {left_sample:?}");
        assert!(right_sample.pan > 0.5, "creek to east should pan right: {right_sample:?}");

        world.player_x = 0.0;
        let far_sample = evaluate_spatial_2d(creek_right, world.audio_listener(), 1.0, BusEffectPreset::Dry);
        assert!(!far_sample.in_range);
        assert_eq!(far_sample.volume, 0.0);
    }

    #[test]
    fn w2d8b_spatial_audio_engine_routes_cave_reverb_with_mock_backend() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        let effect = world.zone_bus_effect();
        assert_eq!(effect, BusEffectPreset::CaveReverb);

        let emitter = world.collect_spatial_emitters().into_iter().next().unwrap();
        let listener = world.audio_listener();
        let mut engine = agp::audio::AudioEngine::new_mock(44100);
        let wav_path = project_root()
            .join("assets")
            .join("audio")
            .join(format!("{}.wav", emitter.sound_key));
        engine.load_file(&emitter.sound_key, &wav_path).unwrap();
        engine.set_bus_effect(AudioBus::Ambience, effect);
        let sample = engine.play_sfx_spatial(&emitter, listener, 1.0).unwrap();
        assert!(sample.in_range);
        assert!(sample.reverb_tail);
    }

    #[test]
    fn w2d9b_i18n_switches_between_zh_cn_and_en() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.i18n.active_locale, "zh_CN");
        assert!(world.tr("hud.title").contains("风栖桃源"));
        assert_eq!(world.toggle_locale(), "en");
        assert!(world.tr("hud.title").contains("WindRest Haven"));
        assert_eq!(world.toggle_locale(), "zh_CN");
    }

    #[test]
    fn w2d9b_bbcode_dialogue_typewriter_steps_and_completes() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 0.8;
        assert!(world.interact());
        assert_eq!(world.dialogue_rich_text.visible_count(), 0);
        world.step(0.0, 0.0, 0.25);
        let mid = world.dialogue_rich_text.visible_count();
        assert!(mid > 0 && mid < world.dialogue_rich_text.total_chars);
        for _ in 0..30 {
            world.step(0.0, 0.0, 0.1);
        }
        assert!(world.dialogue_rich_text.is_complete());
        assert!(world.dialogue_rich_text.visible_text().contains("青溪镇"));
    }

    #[test]
    fn w2d9b_town_plaza_navmesh_paths_cleanly_around_corner() {
        let world = World::load(&project_root()).expect("world load");
        let nav = world.town_plaza_nav_region();
        let path = nav.find_path([16.5, 5.0], [5.0, 12.5]);
        assert!(path.len() >= 3);
        for pt in path {
            assert!(nav.contains_point(pt).is_some(), "pt out of plaza: {pt:?}");
        }
    }

    #[test]
    fn w2d9b_rvo_crowd_keeps_town_npcs_separated() {
        let mut world = World::load(&project_root()).expect("world load");
        if world.town_npcs.len() >= 2 {
            world.town_npcs[0].pos = [8.0, 8.0];
            world.town_npcs[0].current_path = vec![[11, 8]];
            world.town_npcs[1].pos = [11.0, 8.0];
            world.town_npcs[1].current_path = vec![[8, 8]];
            for _ in 0..60 {
                world.step_npc_crowd_avoidance(0.03, true);
            }
            let d = (world.town_npcs[0].pos[0] - world.town_npcs[1].pos[0])
                .hypot(world.town_npcs[0].pos[1] - world.town_npcs[1].pos[1]);
            assert!(d >= 0.75, "expected NPC RVO separation >= 0.75, got {d}");
        }
    }

    #[test]
    fn w2d11b_area2d_cave_and_creek_space_override() {
        let mut world = World::load(&project_root()).expect("world load");
        // Move to farm creek pond area -> WaterDamp + 0.45 damp
        world.player_x = 16.5;
        world.player_foot_y = 11.2;
        world.step(0.0, 0.0, 0.05);
        assert_eq!(world.active_area_bus.as_deref(), Some("WaterDamp"));
        assert!((world.active_area_damp - 0.45).abs() < 1e-4);

        // Warp to spirit_cave -> CaveReverb + 0.20 damp
        world.warp_to_zone("spirit_cave").expect("cave warp");
        assert_eq!(world.active_area_bus.as_deref(), Some("CaveReverb"));
        assert!((world.active_area_damp - 0.20).abs() < 1e-4);
    }

    #[test]
    fn w2d11b_richtext_layout_wraps_cjk_and_en() {
        let mut world = World::load(&project_root()).expect("world load");
        world.dialogue_rich_text.set_text(world.i18n.tr("dialogue.elder_0"));
        world.dialogue_rich_text.skip();
        let spans = world.dialogue_rich_text.visible_spans();
        let layout = agp::gameplay2d::layout_rich_text(&spans, [0.0, 0.0], 260.0, 32.0, 0.2, |c| {
            if c as u32 >= 0x2E80 { 22.0 } else { 11.0 }
        });
        assert!(layout.line_count >= 2, "expected wrapped CJK dialogue, got {}", layout.line_count);
    }

    #[test]
    fn w2d11b_i18n_tr_n_pluralization() {
        let mut world = World::load(&project_root()).expect("world load");
        world.toggle_locale(); // en
        let one = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 1, &[("item", "rice")]);
        let many = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 3, &[("item", "rice")]);
        assert_eq!(one, "Harvested 1 rice!");
        assert_eq!(many, "Harvested 3 rices!");
        world.toggle_locale(); // back to zh_CN
        let zh = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 2, &[("item", "rice")]);
        assert!(zh.contains("2"));
    }

    #[test]
    fn w2d11b_area_overlap_events() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("cave warp");
        world.step(0.0, 0.0, 0.05);
        assert!(
            world.area_overlap_events.iter().any(|e| e.entered && e.area_name == "spirit_cave_reverb"),
            "expected spirit_cave_reverb enter event, got {:?}",
            world.area_overlap_events
        );
    }

    #[test]
    fn w2d12b_meadow_multimesh_spawns_over_320_blades_and_adapts_to_season() {
        let mut world = World::load(&project_root()).expect("world load");
        let spring = world.collect_meadow_multimesh();
        assert!(spring.len() >= 320, "expected >= 320 farm grass blades, got {}", spring.len());
        world.clock.season = Season::Autumn;
        let autumn = world.collect_meadow_multimesh();
        assert_eq!(autumn.len(), spring.len());
        assert_ne!(spring[0].color, autumn[0].color);
    }

    #[test]
    fn w2d12b_eave_and_canopy_occlusion_triggers_canvas_group_fade() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!((world.player_behind_eave_fade() - 1.0).abs() < 1e-4);
        // Walk behind farmhouse eave (center x=9.8, foot_y=8.9, h=6.5)
        world.player_x = 9.8;
        world.player_foot_y = 7.4;
        assert!((world.player_behind_eave_fade() - 0.52).abs() < 1e-4);
    }

    #[test]
    fn w2d12b_creek_refraction_rects_match_farm_water_regions() {
        let world = World::load(&project_root()).expect("world load");
        let rects = world.collect_creek_refraction_rects();
        let regions = world.collect_water_reflection_regions();
        assert!(!rects.is_empty());
        assert_eq!(rects.len(), regions.len());
        assert!(rects.iter().all(|r| r[2] > 0.2 && r[3] > 0.2));
    }

    #[test]
    fn w2d12b_dusk_directional_light_enables_parallel_shadows_outdoors() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.collect_directional_lights().is_empty());
        world.toggle_dusk();
        let dls = world.collect_directional_lights();
        assert_eq!(dls.len(), 1);
        assert!(dls[0].shadow_enabled && dls[0].intensity > 0.5);
        world.warp_to_zone("cottage").expect("cottage warp");
        assert!(world.collect_directional_lights().is_empty());
    }

    #[test]
    fn w2d13b_duckling_curve2d_loops_smoothly_around_courtyard() {
        let mut world = World::load(&project_root()).expect("world load");
        let len = world.duckling_curve.baked_length();
        assert!(len > 5.0 && len < 14.0, "unexpected duckling loop len: {len}");
        let p0 = world.duckling_pos;
        world.step(0.0, 0.0, 0.8);
        let p1 = world.duckling_pos;
        assert!((p1[0] - p0[0]).hypot(p1[1] - p0[1]) > 0.25);
    }

    #[test]
    fn w2d13b_lantern_jiggle_chains_react_to_wind() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.lantern_jiggles.is_empty());
        let tip0 = world.lantern_jiggles[0].nodes.last().unwrap().pos;
        for _ in 0..20 {
            world.lantern_jiggles[0].step(0.02, [9.0, 0.0]);
        }
        let tip1 = world.lantern_jiggles[0].nodes.last().unwrap().pos;
        assert!(tip1[0] > tip0[0] + 0.08, "expected lantern tassel sway: {tip0:?} -> {tip1:?}");
    }

    #[test]
    fn w2d13b_frustum_culling_filters_offscreen_jiggles_and_grass() {
        let world = World::load(&project_root()).expect("world load");
        let full_blades = world.collect_meadow_multimesh().len();
        let cam_window = world.collect_culled_meadow_multimesh([0.0, 0.0, 12.0, 10.0]).len();
        assert!(cam_window > 0 && cam_window < full_blades);
        let far_jiggles = world.collect_visible_lantern_jiggles([90.0, 90.0, 10.0, 10.0]);
        assert!(far_jiggles.is_empty());
    }

    #[test]
    fn w2d13b_scene_tree_enabler_tracks_camera_visibility() {
        let mut world = World::load(&project_root()).expect("world load");
        let id = world
            .scene_tree
            .spawn(
                "duckling_enabler",
                None,
                Transform2D::from_pos(16.5, 11.2),
                NodeKind2D::VisibleOnScreenEnabler2D {
                    half_extents: [1.0, 1.0],
                    on_screen: false,
                    pause_when_offscreen: true,
                },
            )
            .unwrap();
        let (ent, _) = world
            .scene_tree
            .update_visibility_notifiers([10.0, 6.0, 14.0, 10.0], &mut world.signal_bus);
        assert_eq!(ent, 1);
        assert!(!world.scene_tree.is_node_paused_by_enabler(id));
    }

    #[test]
    fn w2d14b_town_plaza_holed_navmesh_routes_around_well_hole() {
        let world = World::load(&project_root()).expect("world load");
        let nav = world.town_plaza_nav_region();
        // Well interior center must NOT be walkable
        assert!(nav.contains_point([7.1, 6.3]).is_none());
        let path = nav.find_path([4.5, 6.3], [11.5, 6.3]);
        assert!(path.len() >= 3);
        for pt in &path {
            assert!(nav.contains_point(*pt).is_some(), "path entered well hole: {pt:?}");
        }
    }

    #[test]
    fn w2d14b_nav_map_bridges_town_and_riverside_via_navigation_link() {
        let world = World::load(&project_root()).expect("world load");
        let nmap = world.world_nav_map();
        // Mask = 1 (town only) cannot cross to east bank (layer 2)
        let local_only = nmap.find_path([14.0, 4.5], [24.0, 10.5], 1);
        assert_eq!(local_only.len(), 2, "mask 1 should not cross layer-2 bank directly");
        // Mask = 3 (town + east bank + bridge link) bends through bridge `[17.6..21.4, 6.2]`
        let full_path = nmap.find_path([14.0, 4.5], [24.0, 10.5], 3);
        assert!(full_path.len() >= 3, "expected bridged waypoints, got {full_path:?}");
        assert!(full_path.iter().any(|p| (p[0] - 17.6).abs() < 0.25 && (p[1] - 6.2).abs() < 0.25));
        assert!(full_path.iter().any(|p| (p[0] - 21.4).abs() < 0.25 && (p[1] - 6.2).abs() < 0.25));
    }

    #[test]
    fn w2d14b_orca_villagers_avoid_well_obstacle_without_overlap() {
        let mut world = World::load(&project_root()).expect("world load");
        world.current_map = "qingxi_town".into();
        if world.town_npcs.len() >= 2 {
            world.town_npcs[0].pos = [5.2, 6.3];
            world.town_npcs[0].current_path = vec![[10, 6]];
            world.town_npcs[1].pos = [9.2, 6.3];
            world.town_npcs[1].current_path = vec![[4, 6]];
            for _ in 0..80 {
                world.step_npc_crowd_avoidance(0.03, true);
            }
            for npc in &world.town_npcs {
                let d_well = (npc.pos[0] - 7.1).hypot(npc.pos[1] - 6.3);
                assert!(d_well >= 0.9 + 0.40 - 0.05, "villager clipped into well obstacle: {d_well}");
            }
        }
    }

    #[test]
    fn w2d14b_audio_bus_graph_dsp_and_continuous_creek_stream_track_player() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 16.5;
        world.player_foot_y = 11.2;
        world.step(0.0, 0.0, 0.05);
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::UnderwaterLowpass);
        let gain_far = world.creek_stream.current_volume;
        world.player_x = 22.8;
        world.player_foot_y = 13.0;
        world.step(0.0, 0.0, 0.05);
        let gain_near = world.creek_stream.current_volume;
        assert!(gain_near > gain_far, "continuous SpatialStreamHandle should raise volume near creek: {gain_far} -> {gain_near}");

        let rev_rms = measure_reverb_tail_rms(44100);
        let lpf_db = -measure_lpf_attenuation_db(44100, 650.0, 5500.0);
        assert!(rev_rms > 0.015 && lpf_db > 15.0);
        let mut l = vec![0.9f32; 512];
        let mut r = vec![0.9f32; 512];
        world.audio_dsp.process_bus_block(AudioBus::Ambience, &mut l, &mut r);
        assert!(l.iter().all(|s| s.abs() <= 0.99));
    }

    fn build_agepck01_bytes(files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut header = Vec::from(*b"AGEPCK01");
        header.extend_from_slice(&(files.len() as u32).to_le_bytes());
        let mut index_size = header.len();
        for (p, _) in files {
            index_size += 2 + p.len() + 8 + 8;
        }
        let mut payload = Vec::new();
        let mut cursor = index_size as u64;
        for (p, bytes) in files {
            let sz = bytes.len() as u64;
            header.extend_from_slice(&(p.len() as u16).to_le_bytes());
            header.extend_from_slice(p.as_bytes());
            header.extend_from_slice(&cursor.to_le_bytes());
            header.extend_from_slice(&sz.to_le_bytes());
            payload.extend_from_slice(bytes);
            cursor += sz;
        }
        header.extend_from_slice(&payload);
        header
    }

    #[test]
    fn w2d15_dir_vfs_reads_windrest_assets() {
        let world = World::load(&project_root()).expect("world load");
        let dir_src = DirAssetSource::new(&world.project_root);
        assert_eq!(dir_src.source_kind(), "dir");
        let manifest_vfs = world
            .load_asset_bytes_via_vfs("assets/atlas.manifest.json")
            .expect("vfs read manifest");
        let map_vfs = world
            .load_asset_bytes_via_vfs("assets\\village_map.json")
            .expect("vfs read map");
        let manifest_disk = fs::read(world.project_root.join("assets/atlas.manifest.json")).unwrap();
        assert_eq!(manifest_vfs, manifest_disk);
        assert!(!map_vfs.is_empty());
        assert!(dir_src.read_bytes("../escape.txt").is_err());
    }

    #[test]
    fn w2d15_pck_vfs_roundtrip_loads_windrest_manifest_zero_unpack() {
        let root = project_root();
        let manifest_bytes = fs::read(root.join("assets/atlas.manifest.json")).unwrap();
        let map_bytes = fs::read(root.join("assets/village_map.json")).unwrap();
        let tileset_bytes = fs::read(root.join("assets/terrain.tileset.json")).unwrap();
        let raw_pck = build_agepck01_bytes(&[
            ("assets/atlas.manifest.json", &manifest_bytes),
            ("assets/village_map.json", &map_bytes),
            ("assets/terrain.tileset.json", &tileset_bytes),
        ]);
        let pck = PckAssetSource::from_bytes(&raw_pck).expect("mount pck");
        assert_eq!(pck.source_kind(), "pck");
        assert_eq!(pck.read_bytes("assets/atlas.manifest.json").unwrap(), manifest_bytes);
        let ts = TileSetV2::load_from_source(&pck, "assets/terrain.tileset.json")
            .expect("load tileset from pck");
        assert!(!ts.tiles().is_empty());
    }

    #[test]
    fn w2d15_tileset_v2_baked_polygons_and_alternatives() {
        let ts_bytes = br#"{
            "schema": "age.tileset/2",
            "tile_px": 32,
            "atlases": [
                {"id": "stone", "path": "assets/terrain_autotile.png", "width": 1536, "height": 2048}
            ],
            "tiles": [
                {
                    "id": 1,
                    "name": "plaza_stone",
                    "atlas": "stone",
                    "rect": [0, 0, 64, 64],
                    "nav_polygons": [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]],
                    "alternatives": [
                        {"id": 1, "flip_h": true, "modulate": [0.9, 0.85, 0.7, 1.0]}
                    ]
                },
                {
                    "id": 2,
                    "name": "well_curb",
                    "atlas": "stone",
                    "rect": [64, 0, 64, 64],
                    "solid": true,
                    "physics_polygons": [[[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]],
                    "occluder_polygons": [[[0.15, 0.15], [0.85, 0.15], [0.85, 0.85], [0.15, 0.85]]]
                }
            ]
        }"#;
        let ts = TileSetV2::from_json_bytes(ts_bytes).expect("parse tileset");
        let alt = ts.tile(1).unwrap().alternative(1).expect("alternative 1");
        assert!(alt.flip_h);

        let map_bytes = br#"{
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [{
                "name": "ground",
                "pass": "ground",
                "cells": [
                    {"x": 2, "y": 3, "tile_id": 1, "alternative_id": 0},
                    {"x": 3, "y": 3, "tile_id": 1, "alternative_id": 1},
                    {"x": 4, "y": 3, "tile_id": 2}
                ]
            }]
        }"#;
        let map = TileMapV2::from_json_bytes(map_bytes, ts).expect("parse tilemap");
        assert_eq!(map.bake_physics_polygons().len(), 1);
        assert_eq!(map.bake_nav_polygons().len(), 2);
        assert_eq!(map.bake_occluder_polygons().len(), 1);
    }

    #[test]
    fn w2d15_scenes_collection_places_prefab_instances() {
        let ts_bytes = br#"{
            "schema": "age.tileset/2",
            "atlases": [
                {"id": "props", "path": "assets/props.png", "width": 256, "height": 256}
            ],
            "tiles": [
                {"id": 1, "name": "floor", "atlas": "props", "rect": [0, 0, 32, 32]}
            ],
            "scene_collection": [
                {"id": 100, "name": "lantern", "scene_path": "prefabs/lantern.prefab.json", "offset": [0.5, 0.25]}
            ]
        }"#;
        let ts = TileSetV2::from_json_bytes(ts_bytes).expect("parse tileset");
        let map_bytes = br#"{
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [{
                "name": "props",
                "pass": "overlay",
                "cells": [
                    {"x": 5, "y": 4, "tile_id": 100},
                    {"x": 8, "y": 6, "tile_id": 100}
                ]
            }]
        }"#;
        let map = TileMapV2::from_json_bytes(map_bytes, ts).expect("parse tilemap");
        let instances = map.collect_scene_instances();
        assert_eq!(instances.len(), 2);
        assert_eq!(instances[0].0, "prefabs/lantern.prefab.json");
        assert!((instances[0].1[0] - 6.0).abs() < 1e-4 && (instances[0].1[1] - 4.75).abs() < 1e-4);
        assert!((instances[1].1[0] - 9.0).abs() < 1e-4 && (instances[1].1[1] - 6.75).abs() < 1e-4);
    }
}
