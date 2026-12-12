//! World state driven by live ACE AutoVM (`src/*.at`) with axis-separated
//! sliding collision, Y-sort entity ordering, and 4-beat walk animation.

use std::collections::{BTreeMap, BTreeSet, HashMap};
use std::fs;
use std::path::Path;

use agp::assets::decode_png_bytes;
use agp::gameplay2d::{
    check_warp, load_verified, save_atomic, AStarGrid2d, Container, CraftRecipe, CraftingBook,
    ItemDef, ItemQuality, ItemRegistry, MachineInstance, NpcAgent, NpcScheduleEntry,
    RecipeIngredient, SaveV2Payload, Season, WarpPortal, Weather, WorldClock,
};
use agp::physics2d::{BodyId2d, BodyKind2d, BodySpec2d, ColliderShape2d, ElevationState, PhysicsWorld2d};
use agp::render2d::anim2d::{AnimClipDef, AnimNotifyDef, AnimNotifyEvent, SpriteAnimGraph};
use agp::render2d::autobump::{autobump_rect, merge_solid_cells, AutoBumpConfig};
#[cfg(test)]
use agp::render2d::autotile::cardinal_mask;
use agp::render2d::camera2d::Camera2d;
#[cfg(test)]
use agp::render2d::lighting2d::evaluate_light_at;
use agp::render2d::lighting2d::{CanvasModulate, PointLight2d};
use agp::render2d::particles2d::{ParticleEmitter2d, ParticleEmitterConfig, ParticlePreset};
use agp::render2d::tileset::{PropValue, TileSetV2};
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

#[derive(Debug, Clone, Deserialize)]
pub struct FarmPlot {
    pub tx: usize,
    pub ty: usize,
    pub stage: u8, // 0=empty, 1=sprout, 2=leaf, 3=ripe
    pub watered: bool,
    pub age: f32,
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
    pub ground: Vec<Vec<String>>,
    pub plots: Vec<FarmPlot>,
    pub entities: Vec<MapEntity>,
    pub water_colliders: Vec<[f32; 4]>,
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
    pub dialogue_flags: BTreeSet<String>,
    #[cfg(test)]
    pub autobump_calibrated_count: usize,
    last_walk_beat: i32,
    physics: PhysicsWorld2d,
    player_body: BodyId2d,
}

impl World {
    pub fn load(project_root: &Path) -> Result<Self, String> {
        let vm = AutoVm::compile_project(project_root)?;

        let assets = project_root.join("assets");
        let manifest_raw = fs::read_to_string(assets.join("atlas.manifest.json"))
            .map_err(|e| format!("read atlas.manifest.json: {e}"))?;
        let manifest: AtlasManifest = serde_json::from_str(&manifest_raw)
            .map_err(|e| format!("parse atlas.manifest.json: {e}"))?;
        if manifest.schema != "windrest-haven.atlas-manifest/1" || manifest.tile_px != 32 {
            return Err(format!("unsupported atlas manifest schema/tile_px: {}", manifest.schema));
        }
        for (name, info) in &manifest.atlases {
            if info.bytes == 0 || info.size[0] == 0 || info.size[1] == 0 {
                return Err(format!("invalid atlas dimensions for {name}"));
            }
        }

        let map_raw = fs::read_to_string(assets.join("village_map.json"))
            .map_err(|e| format!("read village_map.json: {e}"))?;
        let map: VillageMap = serde_json::from_str(&map_raw)
            .map_err(|e| format!("parse village_map.json: {e}"))?;
        if map.schema != "windrest-haven.village-map/1" {
            return Err(format!("unsupported map schema: {}", map.schema));
        }
        let terrain_tileset = TileSetV2::load(project_root, "assets/terrain.tileset.json")?;

        let mut physics = PhysicsWorld2d::new([0.0, 0.0]);
        let player_body = physics.add_body(BodySpec2d {
            kind: BodyKind2d::Kinematic,
            pos: [map.spawn.x, map.spawn.y - 0.225],
            shape: ColliderShape2d::Box {
                half_extents: [0.32, 0.225],
            },
            is_sensor: false,
            base_elevation: 0.0,
            height: 1.0,
            tag: "player".into(),
        })?;

        // Map boundary walls matching [0.5..width-0.5, 0.8..height-0.5].
        let mw = map.width as f32;
        let mh = map.height as f32;
        for (tag, pos, he) in [
            ("wall_w", [0.25, mh * 0.5], [0.25, mh * 0.5]),
            ("wall_e", [mw - 0.25, mh * 0.5], [0.25, mh * 0.5]),
            ("wall_n", [mw * 0.5, 0.40], [mw * 0.5, 0.40]),
            ("wall_s", [mw * 0.5, mh - 0.25], [mw * 0.5, 0.25]),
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

        // Merge creek water cells via AutoBump Greedy Rect Merging.
        let mut water_cells = Vec::new();
        for c in &map.water_colliders {
            let x0 = c[0].floor() as i32;
            let y0 = c[1].floor() as i32;
            let x1 = c[2].ceil() as i32;
            let y1 = c[3].ceil() as i32;
            for wy in y0..y1 {
                for wx in x0..x1 {
                    water_cells.push([wx, wy]);
                }
            }
        }
        let merged_water = merge_solid_cells(&water_cells);
        let mut nav_grid = AStarGrid2d::new(
            [0, 0],
            [(map.width as i32 - 1).max(0), (map.height as i32 - 1).max(0)],
            false,
        );
        for &wc in &water_cells {
            nav_grid.set_blocked(wc, true);
        }
        for (y, row) in map.ground.iter().enumerate() {
            for (x, tile_name) in row.iter().enumerate() {
                if tile_name.starts_with("stone_") {
                    nav_grid.set_cost([x as i32, y as i32], 0.5);
                }
            }
        }
        physics.add_merged_tile_colliders(&merged_water, 1.0, 1.0, 0.0, 0.0, "creek_water")?;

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
                    tag: ent.sprite.clone(),
                })?;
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
            bounds: Some([0.0, 0.0, mw, mh]),
            pixels_per_unit: Some(32.0),
            max_shake_offset: 0.25,
            ..Default::default()
        };

        let elder_cell = [elder_pos[0].floor() as i32, elder_pos[1].floor() as i32];
        let mut nav_grids = BTreeMap::new();
        nav_grids.insert("farm".into(), nav_grid.clone());
        nav_grids.insert("qingxi_town".into(), nav_grid.clone());
        nav_grids.insert("spirit_cave".into(), nav_grid);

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
                "characters.png",
                [0, 32, 32, 32],
                "qingxi_town",
                [14.0, 9.5],
                2.0,
                vec![
                    NpcScheduleEntry {
                        start_minute: 360,
                        map_id: "qingxi_town".into(),
                        target_cell: [15, 9],
                    },
                    NpcScheduleEntry {
                        start_minute: 1080,
                        map_id: "qingxi_town".into(),
                        target_cell: [12, 11],
                    },
                ],
            ),
            NpcAgent::new(
                "blacksmith_shi",
                "Shi Tiejun",
                "characters.png",
                [0, 64, 32, 32],
                "qingxi_town",
                [21.0, 8.5],
                2.1,
                vec![
                    NpcScheduleEntry {
                        start_minute: 420,
                        map_id: "qingxi_town".into(),
                        target_cell: [22, 9],
                    },
                    NpcScheduleEntry {
                        start_minute: 1140,
                        map_id: "qingxi_town".into(),
                        target_cell: [18, 12],
                    },
                ],
            ),
            NpcAgent::new(
                "herbalist_liu",
                "Liu Qingdai",
                "characters.png",
                [0, 96, 32, 32],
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
        for (id, name, price, edible) in [
            ("rice_seed", "Rice Seed", 15, false),
            ("tea_seed", "Tea Seed", 35, false),
            ("fresh_rice", "Fresh Rice", 45, false),
            ("milled_rice", "Milled Rice", 75, false),
            ("rice_cake", "Rice Cake", 180, true),
            ("spirit_ore", "Spirit Ore", 95, false),
            ("slime_gel", "Slime Gel", 30, false),
            ("spirit_ingot", "Spirit Ingot", 260, false),
            ("spirit_pickaxe", "Spirit Pickaxe", 150, false),
        ] {
            item_registry.register(ItemDef {
                id: id.into(),
                name: name.into(),
                max_stack: 99,
                sell_price: price,
                edible,
                tool_kind: (id == "spirit_pickaxe").then(|| "pickaxe".into()),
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
        backpack.add_item("rice_seed", 8, ItemQuality::Normal, &item_registry);

        let warps = vec![
            WarpPortal {
                id: "enter_cottage".into(),
                from_map: "farm".into(),
                min: [8.0, 8.8],
                max: [9.8, 10.2],
                to_map: "cottage".into(),
                target_pos: [4.5, 6.0],
            },
            WarpPortal {
                id: "exit_cottage".into(),
                from_map: "cottage".into(),
                min: [4.0, 5.5],
                max: [5.0, 6.5],
                to_map: "farm".into(),
                target_pos: [8.9, 10.6],
            },
            WarpPortal {
                id: "to_town".into(),
                from_map: "farm".into(),
                min: [34.0, 8.0],
                max: [35.9, 11.5],
                to_map: "qingxi_town".into(),
                target_pos: [3.0, 9.5],
            },
            WarpPortal {
                id: "to_farm".into(),
                from_map: "qingxi_town".into(),
                min: [0.5, 8.0],
                max: [2.0, 11.5],
                to_map: "farm".into(),
                target_pos: [32.5, 9.8],
            },
            WarpPortal {
                id: "to_cave".into(),
                from_map: "qingxi_town".into(),
                min: [26.0, 2.0],
                max: [29.0, 4.5],
                to_map: "spirit_cave".into(),
                target_pos: [6.0, 7.5],
            },
            WarpPortal {
                id: "exit_cave".into(),
                from_map: "spirit_cave".into(),
                min: [4.0, 8.5],
                max: [6.8, 10.2],
                to_map: "qingxi_town".into(),
                target_pos: [27.0, 5.5],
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
                item_id: "spirit_pickaxe".into(),
                buy_price: 150,
            },
        ];
        let duckling_sheet_loaded = fs::read_to_string(assets.join("village_duckling.sprite.json"))
            .ok()
            .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
            .is_some_and(|v| v["schema"] == "age.sprite/1");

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
            dialogue_flags: BTreeSet::new(),
            #[cfg(test)]
            autobump_calibrated_count,
            last_walk_beat: 0,
            physics,
            player_body,
            map,
            manifest,
            terrain_tileset,
        };
        world.snap_camera(20.0, 11.25);
        Ok(world)
    }

    pub fn snap_camera(&mut self, view_w: f32, view_h: f32) {
        self.camera2d.view_size = [view_w, view_h];
        self.camera2d.snap_to([self.player_x, self.player_foot_y - 0.6]);
        let rect = self.camera2d.visible_rect();
        self.cam_x = rect[0];
        self.cam_y = rect[1];
    }

    pub fn collect_lights(&self) -> (CanvasModulate, Vec<PointLight2d>) {
        if self.current_map == "spirit_cave" {
            let mut modulate = CanvasModulate::from_time_of_day(0.85);
            modulate.ambient = [0.24, 0.28, 0.42];
            modulate.enabled = true;
            let lights = vec![
                PointLight2d::radial([6.5, 7.2], 4.5, [0.45, 0.88, 1.0], 1.25),
                PointLight2d::radial([14.2, 7.0], 5.2, [0.95, 0.72, 0.35], 1.35),
                PointLight2d::radial([16.0, 8.2], 4.0, [0.48, 0.92, 0.96], 1.15),
            ];
            return (modulate, lights);
        }
        let t = if self.is_dusk { 0.78 } else { 0.50 };
        let mut modulate = CanvasModulate::from_time_of_day(t);
        if !self.is_dusk {
            let tint = match self.clock.season {
                Season::Spring => [1.0, 0.99, 0.97],
                Season::Summer => [1.02, 1.0, 0.94],
                Season::Autumn => [1.02, 0.94, 0.84],
                Season::Winter => [0.88, 0.94, 1.04],
            };
            modulate.ambient = tint;
            modulate.enabled = self.clock.weather != Weather::Sunny || self.clock.season != Season::Spring;
        } else {
            modulate.enabled = true;
        }
        let mut lights = Vec::new();
        for ent in &self.map.entities {
            if let Some([lx, ly]) = ent.lantern {
                lights.push(PointLight2d::radial([lx, ly], 4.2, [1.0, 0.82, 0.45], 1.25));
            }
        }
        for [gx, gy] in [[8.45, 7.1], [9.9, 7.1], [29.8, 7.6], [32.9, 7.2]] {
            lights.push(PointLight2d::radial([gx, gy], 3.8, [1.0, 0.80, 0.48], 1.15));
        }
        (modulate, lights)
    }

    #[cfg(test)]
    pub fn lighting_at_point(&self, point: [f32; 2]) -> [f32; 3] {
        let (modulate, lights) = self.collect_lights();
        evaluate_light_at(modulate.ambient, &lights, point)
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
            "cottage" => [4.5, 6.0],
            "qingxi_town" => [3.5, 9.5],
            "spirit_cave" => [6.0, 7.5],
            _ => return Err(format!("windrest.warp: unknown zone {zone:?}")),
        };
        self.current_map = zone.into();
        self.player_x = target_pos[0];
        self.player_foot_y = target_pos[1];
        let _ = self
            .physics
            .set_body_pos(self.player_body, [self.player_x, self.player_foot_y - 0.225]);
        self.snap_camera(20.0, 11.25);
        self.audio_events.push(AudioEvent::ZoneWarp);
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
            let _ = self.physics.set_body_pos(self.player_body, [self.player_x, self.player_foot_y - 0.225]);
            self.snap_camera(20.0, 11.25);
            self.audio_events.push(AudioEvent::ZoneWarp);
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

    pub fn dialogue_reveal(&self) -> f32 {
        (self.action_timer / 0.55).clamp(0.05, 1.0)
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
        if self.duckling_sheet_loaded {
            self.duckling_pos[0] = 16.5 + (self.elapsed * 0.9).sin() * 0.85;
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
        if allow_move && has_move_input {
            let dx = self.vm.step_dx(ix, iy, dt);
            let dy = self.vm.step_dy(ix, iy, dt);

            let _ = self
                .physics
                .set_body_pos(self.player_body, [self.player_x, self.player_foot_y - 0.225]);
            if let Ok(mv) =
                self.physics
                    .move_character_2d(self.player_body, [dx, dy], self.player_elev.z, dt)
            {
                if self.can_cross_cave_chasm(mv.pos[0]) {
                    self.player_x = mv.pos[0];
                    self.player_foot_y = mv.pos[1] + 0.225;
                }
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

        // Smooth Pixel-Perfect Camera2d follow + deadzone + bounds + trauma shake
        self.camera2d.follow([self.player_x, self.player_foot_y - 0.6], dt);
        let cam_rect = self.camera2d.visible_rect();
        self.cam_x = cam_rect[0];
        self.cam_y = cam_rect[1];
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
                self.audio_events.push(AudioEvent::TalkLine(self.talk_line));
            } else {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
                self.talk_line = 0;
                self.audio_events.push(AudioEvent::TalkClose);
            }
            return true;
        }

        if self.near_elder() {
            let dx = self.elder_pos[0] - self.player_x;
            let dy = self.elder_pos[1] - self.player_foot_y;
            self.facing = Facing::from_i32(self.vm.next_facing(dx, dy, self.facing.as_i32()));
            self.active_action = ACTION_TALK;
            self.talk_line = 0;
            self.action_timer = 0.0;
            self.is_moving = false;
            self.walk_timer = 0.0;
            self.audio_events.push(AudioEvent::TalkLine(0));
            return true;
        }

        let Some(idx) = self.target_plot_index() else {
            return false;
        };
        let plot = &mut self.map.plots[idx];
        let old_stage = plot.stage;
        let old_watered = plot.watered;

        let action_kind = self.vm.interact_action(old_stage, old_watered, self.seeds);
        let new_stage = self.vm.interact_stage(old_stage, old_watered, self.seeds);
        let new_watered = self.vm.interact_watered(old_stage, old_watered, self.seeds);
        let seed_delta = self.vm.interact_seed_delta(old_stage, old_watered, self.seeds);
        let harvest_delta = self.vm.interact_harvest_delta(old_stage);

        if new_stage == old_stage && new_watered == old_watered && harvest_delta == 0 {
            return false;
        }

        plot.stage = new_stage;
        plot.watered = new_watered;
        if new_stage != old_stage {
            plot.age = 0.0;
        }
        let tx = plot.tx;
        let ty = plot.ty;
        self.map.ground[ty][tx] = if new_watered {
            format!("soil_wet_{}", (tx + ty) % 2)
        } else {
            format!("soil_dry_{}", (tx + ty) % 2)
        };

        self.seeds = ((self.seeds as i32) + seed_delta).clamp(0, 99) as u32;
        self.harvested = ((self.harvested as i32) + harvest_delta).clamp(0, 99) as u32;
        if harvest_delta > 0 {
            self.backpack.add_item(
                "fresh_rice",
                harvest_delta as u32,
                ItemQuality::Normal,
                &self.item_registry,
            );
        }

        if action_kind != ACTION_NONE {
            self.active_action = action_kind;
            self.action_timer = 0.0;
            self.is_moving = false;
            self.walk_timer = 0.0;
            self.action_anim.set_state("tool_use", Some("idle".into()));
            if action_kind == ACTION_HARVEST {
                self.camera2d.add_trauma(0.25);
            }
            self.spawn_action_fx(action_kind, tx as f32 + 0.5, ty as f32 + 0.5);
            match action_kind {
                ACTION_PLANT => self.audio_events.push(AudioEvent::Plant),
                ACTION_WATER => self.audio_events.push(AudioEvent::Water),
                ACTION_HARVEST => self.audio_events.push(AudioEvent::Harvest),
                _ => {}
            }
        }
        true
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
    }

    #[test]
    fn mutating_farmer_at_speed_changes_ace_av_movement() {
        let base = project_root();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp = std::env::temp_dir().join(format!("fengqi_mut_{nonce}"));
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
        world.player_x = 4.5;
        world.player_foot_y = 6.0;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "farm");

        world.player_x = 34.8;
        world.player_foot_y = 9.5;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "qingxi_town");

        world.player_x = 27.5;
        world.player_foot_y = 3.2;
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
        let spent = world.buy_from_shop("tea_seed", 2).expect("buy tea seeds");
        assert_eq!(spent, 90);
        assert_eq!(world.gold, 10);
        assert_eq!(world.backpack.count_of("tea_seed"), 2);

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
}
