//! World state driven by live ACE AutoVM (`src/*.at`) with axis-separated
//! sliding collision, Y-sort entity ordering, and 4-beat walk animation.

pub(super) use std::collections::{BTreeMap, BTreeSet, HashMap};
pub(super) use std::fs;
pub(super) use std::path::{Path, PathBuf};

    pub(super) use agp::assets::{decode_png_bytes, AssetSource, DirAssetSource, PckAssetSource};
#[cfg(test)]
pub(super) use agp::audio::{evaluate_spatial_2d, measure_lpf_attenuation_db, measure_reverb_tail_rms};
pub(super) use agp::audio::{
    AudioBus, AudioBusGraph, AudioListener2d, AudioStreamPlayer2d, BusEffectPreset,
    LayeredBgmMixer, SpatialStreamHandle,
};
pub(super) use agp::core::hot_reload::HotReloadWatcher;
#[cfg(test)]
pub(super) use agp::gameplay2d::{NavigationLink2D, NavigationMap2d};
pub(super) use agp::gameplay2d::{
    check_warp, list_save_slots, load_verified, save_atomic, save_slot_path, AStarGrid2d,
    AnimalDef, AnimalSpecies, ArtisanStation, ArtisanWorkshop, BuffKind2d, BuffTracker2d,
    Container, CookingBook, CookingRecipe, CraftRecipe, CraftingBook, FairCategory,
    FairDisplaySlot, FairJudgment, FairRank, FestivalBook, FestivalDef, FishingMiniGame,
    FriendshipBook, GiftPreference, GiftResult, I18nTable, ItemDef, ItemQuality, ItemRegistry,
    LivestockBook, MachineInstance, NavPolygon2d, NavigationObstacle2D, NavigationRegion2d,
    NpcAgent, NpcScheduleEntry, QuestEntry, QuestLog, RecipeIngredient, RichTextLabelState,
    RvoAgent2d, RvoCrowd2d, SaveSlotSummary, SaveV2Payload, Season, UiFocusNav, WarpPortal,
    Weather, WorldClock,
};
pub(super) use agp::input2d::{InputMapDoc, InputState2D};
pub(super) use agp::physics2d::{
    AreaOverlapEvent2d, BodyId2d, BodyKind2d, BodySpec2d, ColliderShape2d, ElevationState,
    PhysicsArea2dSpec, PhysicsWorld2d, SpaceOverrideMode2d,
};
pub(super) use agp::render2d::anim2d::{AnimClipDef, AnimNotifyDef, AnimNotifyEvent, SpriteAnimGraph};
pub(super) use agp::render2d::autobump::{autobump_rect, merge_solid_cells, AutoBumpConfig};
pub(super) use agp::render2d::autotile::{blob47_index, blob47_mask, NEIGHBORS_8};
#[cfg(test)]
pub(super) use agp::render2d::autotile::cardinal_mask;
pub(super) use agp::render2d::camera2d::Camera2d;
pub(super) use agp::render2d::chunk_stream::{ChunkStreamConfig, ChunkStreamer2d};
pub(super) use agp::render2d::compositor2d::MultiMesh2dInstance;
pub(super) use agp::render2d::gpu_particles2d::{GpuParticlePreset, GpuParticles2dConfig};
#[cfg(test)]
pub(super) use agp::render2d::lighting2d::{evaluate_light_at, evaluate_light_with_shadows, shadow_visibility_at};
pub(super) use agp::render2d::lighting2d::{
    CanvasModulate, DayNightCurve2D, DirectionalLight2D, LightOccluder2D, PointLight2d,
    ShadowFilter2D,
};
pub(super) use agp::render2d::particles2d::{ParticleEmitter2d, ParticleEmitterConfig, ParticlePreset};
pub(super) use agp::render2d::postfx2d::{PostFx2dConfig, WaterReflectionRegion};
#[cfg(test)]
pub(super) use agp::render2d::primitives2d::NinePatchRect;
pub(super) use agp::render2d::skeleton2d::JiggleChain2d;
#[cfg(test)]
pub(super) use agp::render2d::TileMapV2;
pub(super) use agp::render2d::tileset::{PropValue, TileSetV2};
pub(super) use agp::scene2d::{
    AnimKeyframe, AnimTrack, AnimTrackClip, AnimationPlayer2D, Curve2D, Curve2DPoint, EaseType,
    InterpolationMode, NodeId, NodeKind2D, PathFollow2D, SceneTree2D, SignalBus2D, SignalPayload,
    TrackValue, Transform2D, TransitionType, TweenManager, TweenProp, TweenValue,
};
pub(super) use serde::Deserialize;

pub(super) use crate::auto_vm::AutoVm;


mod gameplay;
mod menus;
mod systems;
#[cfg(test)]
mod tests;
mod types;

pub use agp::gameplay2d::{FishingPhase, MenuScreenKind};
pub use types::*;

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
    pub vfs_source_kind: String,
    pub vfs_entry_count: usize,
    pub active_screen: MenuScreenKind,
    pub menu_focus: UiFocusNav,
    pub save_dir: PathBuf,
    pub active_save_slot: usize,
    pub save_slots: Vec<SaveSlotSummary>,
    pub fishing: FishingMiniGame,
    pub friendships: FriendshipBook,
    pub quests: QuestLog,
    pub last_banner: String,
    pub fish_caught: u32,
    pub livestock: LivestockBook,
    pub workshop: ArtisanWorkshop,
    pub cooking_book: CookingBook,
    pub buffs: BuffTracker2d,
    pub festivals: FestivalBook,
    pub chunk_streamer: ChunkStreamer2d,
    pub active_streamed_chunks: usize,
    pub layered_bgm: LayeredBgmMixer,
    pub(super) bgm_tag: String,
    pub animals_petted: u32,
    pub animal_produce_collected: u32,
    pub artisan_collected: u32,
    pub dishes_cooked: u32,
    pub(super) last_walk_beat: i32,
    pub(super) physics: PhysicsWorld2d,
    pub(super) player_body: BodyId2d,
}


impl World {
    #[allow(dead_code)]
    pub fn load(project_root: &Path) -> Result<Self, String> {
        let vfs = DirAssetSource::new(project_root);
        Self::load_from_source(&vfs, "dir", vfs.entry_count(), project_root)
    }

    /// Loads WindRest Haven completely from a single packed `.pck` archive (zero loose assets).
    #[allow(dead_code)]
    pub fn load_from_pck(pck_path: &Path, save_root: &Path) -> Result<Self, String> {
        let vfs = PckAssetSource::from_file(pck_path)?;
        let entry_count = vfs.entry_count();
        Self::load_from_source(&vfs, "pck", entry_count, save_root)
    }

    pub fn load_from_source(
        vfs: &dyn AssetSource,
        vfs_source_kind: &str,
        vfs_entry_count: usize,
        project_root: &Path,
    ) -> Result<Self, String> {
        let vm = AutoVm::compile_from_source(vfs)?;

        let manifest_raw = vfs
            .read_to_string("assets/atlas.manifest.json")
            .map_err(|e| format!("read atlas.manifest.json: {e}"))?;
        let mut manifest: AtlasManifest = serde_json::from_str(&manifest_raw)
            .map_err(|e| format!("parse atlas.manifest.json: {e}"))?;
        if vfs.exists("assets/pasture_festival.json") {
            let extra_raw = vfs
                .read_to_string("assets/pasture_festival.json")
                .map_err(|e| format!("read pasture_festival.json: {e}"))?;
            let extra: ExtraAtlasManifest = serde_json::from_str(&extra_raw)
                .map_err(|e| format!("parse pasture_festival.json: {e}"))?;
            manifest.atlases.insert(
                extra.atlas.clone(),
                AtlasFileInfo {
                    sha256: extra.sha256,
                    bytes: extra.bytes,
                    size: [extra.width, extra.height],
                },
            );
            for (k, rect) in extra.sprites {
                manifest.sprites.insert(
                    k,
                    AtlasEntry {
                        atlas: extra.atlas.clone(),
                        rect,
                        world_size: [rect[2] as f32 / 64.0, rect[3] as f32 / 64.0],
                    },
                );
            }
        }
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
        let terrain_tileset = TileSetV2::load_from_source(vfs, "assets/terrain.tileset.json")?;

        let (physics, player_body) =
            build_zone_physics("farm", &map, [map.spawn.x, map.spawn.y - 0.225])?;

        // Decode sprite atlases for AutoBump footprint calibration on props/structures.
        let mut decoded_atlases = HashMap::new();
        for atlas_name in ["structures.png", "props.png"] {
            if let Some(info) = manifest.atlases.get(atlas_name) {
                let bytes = vfs
                    .read_bytes(&format!("assets/{atlas_name}"))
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
            ("bamboo_rod", "Bamboo Rod", 0, false, Some("rod")),
            ("river_carp", "River Carp", 45, true, None),
            ("brook_trout", "Brook Trout", 65, true, None),
            ("golden_koi", "Golden Koi", 180, true, None),
            ("fresh_egg", "Fresh Egg", 55, true, None),
            ("duck_egg", "Duck Egg", 95, true, None),
            ("fresh_milk", "Fresh Milk", 125, true, None),
            ("large_milk", "Large Milk", 190, true, None),
            ("artisan_cheese", "Artisan Cheese", 230, true, None),
            ("osmanthus_tea", "Osmanthus Roasted Tea", 210, true, None),
            ("golden_mayo", "Golden Mayonnaise", 195, true, None),
            ("osmanthus_cake", "Osmanthus Rice Cake", 260, true, None),
            ("radish_milk_stew", "Jade Radish Cream Stew", 290, true, None),
            ("cheese_tea", "Osmanthus Cheese Tea", 320, true, None),
            ("hay_feed", "Pasture Hay Feed", 10, false, None),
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
        backpack.add_item("bamboo_rod", 1, ItemQuality::Normal, &item_registry);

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
            WarpPortal {
                id: "to_pasture".into(),
                from_map: "farm".into(),
                min: [15.5, 24.0],
                max: [19.5, 26.0],
                to_map: "bamboo_pasture".into(),
                target_pos: [14.5, 4.0],
            },
            WarpPortal {
                id: "exit_pasture".into(),
                from_map: "bamboo_pasture".into(),
                min: [12.5, 0.0],
                max: [16.5, 2.3],
                to_map: "farm".into(),
                target_pos: [17.5, 22.8],
            },
            WarpPortal {
                id: "to_festival".into(),
                from_map: "qingxi_town".into(),
                min: [8.0, 20.0],
                max: [13.0, 22.0],
                to_map: "moon_festival".into(),
                target_pos: [14.0, 4.2],
            },
            WarpPortal {
                id: "exit_festival".into(),
                from_map: "moon_festival".into(),
                min: [11.5, 0.0],
                max: [16.5, 2.2],
                to_map: "qingxi_town".into(),
                target_pos: [10.5, 19.2],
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
            ShopOffer {
                item_id: "hay_feed".into(),
                buy_price: 15,
            },
        ];
        let duckling_sheet_loaded = vfs
            .read_to_string("assets/village_duckling.sprite.json")
            .ok()
            .and_then(|raw| serde_json::from_str::<serde_json::Value>(&raw).ok())
            .is_some_and(|v| v["schema"] == "age.sprite/1");

        let input_map = if let Ok(bytes) = vfs.read_bytes("assets/input_map.json") {
            InputMapDoc::from_json_bytes(&bytes)?
        } else {
            InputMapDoc::default_rpg_and_platform()
        };
        let input_state = InputState2D::new(input_map);
        let hot_watcher = if vfs_source_kind == "pck" {
            HotReloadWatcher::with_project_root(&std::env::temp_dir().join("windrest_pck_noop"))
        } else {
            HotReloadWatcher::with_project_root(project_root)
        };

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

        let mut friendships = FriendshipBook::default();
        friendships.register_npc(
            "elder",
            "Lin Bo",
            &["golden_koi", "rice_cake"],
            &["river_carp", "jade_radish"],
            &["slime_gel"],
        );
        friendships.register_npc(
            "merchant_su",
            "Su Wanniang",
            &["rice_cake", "brook_trout"],
            &["jade_radish", "peach_berry"],
            &["slime_gel"],
        );
        friendships.register_npc(
            "blacksmith_shi",
            "Shi Tiejun",
            &["spirit_ingot", "spirit_ore"],
            &["river_carp"],
            &["rice_seed"],
        );
        let mut quests = QuestLog::default();
        quests.add(QuestEntry {
            id: "harvest_crops".into(),
            title: "First Harvest".into(),
            description: "Harvest 2 mature crops on your homestead.".into(),
            goal_count: 2,
            progress: 0,
            reward_gold: 120,
            claimed: false,
        });
        quests.add(QuestEntry {
            id: "catch_fish".into(),
            title: "Creek Angler".into(),
            description: "Cast Bamboo Rod by the creek & catch a fish.".into(),
            goal_count: 1,
            progress: 0,
            reward_gold: 150,
            claimed: false,
        });
        quests.add(QuestEntry {
            id: "befriend_elder".into(),
            title: "Gift for Lin Bo".into(),
            description: "Offer a heartfelt gift to Village Elder Lin Bo.".into(),
            goal_count: 1,
            progress: 0,
            reward_gold: 200,
            claimed: false,
        });
        quests.add(QuestEntry {
            id: "pasture_care".into(),
            title: "Bamboo Pasture Steward".into(),
            description: "Tend livestock and collect farm-fresh egg or milk.".into(),
            goal_count: 1,
            progress: 0,
            reward_gold: 220,
            claimed: false,
        });
        quests.add(QuestEntry {
            id: "moon_fair_champ".into(),
            title: "Moon Fair Champion".into(),
            description: "Submit 9 diverse goods to win the Moon Harvest Fair.".into(),
            goal_count: 1,
            progress: 0,
            reward_gold: 500,
            claimed: false,
        });

        let mut livestock = LivestockBook::new();
        livestock.register_def(AnimalDef {
            id: "hen".into(),
            name: "Bamboo Hen".into(),
            species: AnimalSpecies::Hen,
            produce_item: "fresh_egg".into(),
            deluxe_produce_item: None,
            produce_interval_days: 1,
            buy_price: 200,
        });
        livestock.register_def(AnimalDef {
            id: "duck".into(),
            name: "Jade Creek Duck".into(),
            species: AnimalSpecies::Duck,
            produce_item: "duck_egg".into(),
            deluxe_produce_item: None,
            produce_interval_days: 1,
            buy_price: 320,
        });
        livestock.register_def(AnimalDef {
            id: "cow".into(),
            name: "Qingxi Spotted Cow".into(),
            species: AnimalSpecies::Cow,
            produce_item: "fresh_milk".into(),
            deluxe_produce_item: Some("large_milk".into()),
            produce_interval_days: 1,
            buy_price: 550,
        });
        let _ = livestock.add_animal("xiao_hua", "hen", "XiaoHua", "bamboo_pasture", [8.0, 12.2]);
        let _ = livestock.add_animal("cui_ya", "duck", "CuiYa", "bamboo_pasture", [18.5, 11.4]);
        let _ = livestock.add_animal("qing_niu", "cow", "QingNiu", "bamboo_pasture", [11.5, 13.8]);

        let mut workshop = ArtisanWorkshop::new();
        for (id, label, x, input_item, output_item, process_hours) in [
            ("cheese_press", "Cheese Press", 16.5, "fresh_milk", "artisan_cheese", 3.0),
            ("tea_roaster", "Tea Roaster", 18.6, "tea_leaf", "osmanthus_tea", 2.0),
            ("mayo_maker", "Mayo Maker", 20.6, "fresh_egg", "golden_mayo", 2.0),
        ] {
            workshop.add_station(ArtisanStation {
                id: id.into(),
                label: label.into(),
                zone: "bamboo_pasture".into(),
                pos: [x, 8.2],
                input_item: input_item.into(),
                output_item: output_item.into(),
                process_hours,
                machine: MachineInstance {
                    id: id.into(),
                    map_id: "bamboo_pasture".into(),
                    pos: [x, 8.2],
                    output_id: None,
                    output_count: 1,
                    remaining_minutes: 0,
                    active: false,
                    ready: false,
                },
                queued_quality: ItemQuality::Normal,
            });
        }

        let mut cooking_book = CookingBook::new();
        cooking_book.add_recipe(CookingRecipe {
            id: "osmanthus_cake".into(),
            name: "Osmanthus Rice Cake".into(),
            ingredients: vec![
                RecipeIngredient { item_id: "fresh_rice".into(), count: 1 },
                RecipeIngredient { item_id: "fresh_egg".into(), count: 1 },
            ],
            output_item: "osmanthus_cake".into(),
            stamina_restore: 40,
            hp_restore: 20,
            buff: Some((BuffKind2d::SpeedBoost, 0.28, 90.0)),
        });
        cooking_book.add_recipe(CookingRecipe {
            id: "radish_milk_stew".into(),
            name: "Jade Radish Cream Stew".into(),
            ingredients: vec![
                RecipeIngredient { item_id: "jade_radish".into(), count: 1 },
                RecipeIngredient { item_id: "fresh_milk".into(), count: 1 },
            ],
            output_item: "radish_milk_stew".into(),
            stamina_restore: 55,
            hp_restore: 35,
            buff: Some((BuffKind2d::MiningLuck, 2.0, 120.0)),
        });
        cooking_book.add_recipe(CookingRecipe {
            id: "cheese_tea".into(),
            name: "Osmanthus Cheese Tea".into(),
            ingredients: vec![
                RecipeIngredient { item_id: "artisan_cheese".into(), count: 1 },
                RecipeIngredient { item_id: "osmanthus_tea".into(), count: 1 },
            ],
            output_item: "cheese_tea".into(),
            stamina_restore: 65,
            hp_restore: 30,
            buff: Some((BuffKind2d::FishingFocus, 0.25, 120.0)),
        });

        let mut festivals = FestivalBook::new();
        festivals.register_festival(FestivalDef {
            id: "spring_blossom".into(),
            name: "Spring Blossom Gala".into(),
            season: Season::Spring,
            day: 13,
            zone: "moon_festival".into(),
            description: "Celebrate peach blossoms at Qingxi lantern plaza.".into(),
            grand_prize_gold: 600,
        });
        festivals.register_festival(FestivalDef {
            id: "moon_harvest_fair".into(),
            name: "Moon Harvest Fair".into(),
            season: Season::Autumn,
            day: 16,
            zone: "moon_festival".into(),
            description: "9-slot grange fair judging crops, dairy, artisan & fish.".into(),
            grand_prize_gold: 1000,
        });

        let mut chunk_streamer = ChunkStreamer2d::new(ChunkStreamConfig {
            chunk_edge_tiles: 8,
            load_radius_chunks: 1,
            evict_radius_chunks: 2,
            max_loads_per_frame: 8,
        });
        let init_chunks = chunk_streamer.update([map.spawn.x, map.spawn.y]);
        let mut layered_bgm = LayeredBgmMixer::new();
        layered_bgm.add_layer("explore", "bgm_village", 1.0);
        layered_bgm.add_layer("dusk", "sfx_dusk", 0.0);
        layered_bgm.add_layer("combat", "sfx_harvest", 0.0);
        layered_bgm.add_layer("festival", "sfx_talk_open", 0.0);
        let save_dir = project_root.join("saves");
        let save_slots = list_save_slots(&save_dir, 3);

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
            vfs_source_kind: vfs_source_kind.to_string(),
            vfs_entry_count,
            active_screen: MenuScreenKind::InGame,
            menu_focus: UiFocusNav::new(0, 1),
            save_dir,
            active_save_slot: 1,
            save_slots,
            fishing: FishingMiniGame::new(),
            friendships,
            quests,
            last_banner: "Welcome to WindRest Haven".into(),
            fish_caught: 0,
            livestock,
            workshop,
            cooking_book,
            buffs: BuffTracker2d::new(),
            festivals,
            chunk_streamer,
            active_streamed_chunks: init_chunks.active_count,
            layered_bgm,
            bgm_tag: String::new(),
            animals_petted: 0,
            animal_produce_collected: 0,
            artisan_collected: 0,
            dishes_cooked: 0,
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

}
