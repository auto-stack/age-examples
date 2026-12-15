//! Thin scene adapter consuming AGE's `agp::render2d::oblique2d` 4-pass renderer.

use std::cell::RefCell;
use std::path::Path;

use agp::assets::{decode_png_bytes, AssetSource, DirAssetSource, ImageData};
use agp::gameplay2d::{layout_rich_text, parse_bbcode, Season};
use agp::physics2d::project_shadow_scale;
use agp::render2d::camera2d::{
    compute_stretch_viewport, StretchAspect2d, StretchMode2d, StretchViewportResult,
};
use agp::render2d::canvas_batch::{CanvasBatchStats, CanvasBatcher2d, CanvasItem2d};
use agp::render2d::canvas_material2d::{CanvasMaterial2D, CanvasMaterialCmd, CanvasMaterialPreset};
use agp::render2d::compositor2d::{BackBufferCopy2d, CanvasGroup2dPass, MultiMesh2dPipeline};
use agp::render2d::gpu_particles2d::GpuParticles2dSystem;
use agp::render2d::lighting2d::Lighting2dPass;
use agp::render2d::lit_sprite2d::{
    generate_normal_map_from_rgba, generate_specular_map_from_rgba, LitSprite2dCmd,
    LitSprite2dPipeline,
};
use agp::render2d::oblique2d::{
    Oblique2dRenderer, ObliqueFrame, ObliqueSprite, YSortedSprite, DEFAULT_OBLIQUE_CAPACITY,
};
use agp::render2d::postfx2d::PostFx2dPass;
use agp::render2d::primitives2d::{Line2d, NinePatchRect, Vector2dPipeline};
use agp::render2d::sprite_fx::{SpriteBlendMode, SpriteFxCmd, SpriteFxPipeline};
use agp::render2d::text::{DynamicTextRenderer, RichTextRenderStyle};
use agp::renderer::capture::capture_png;
use agp::renderer::sprite::{frame_uv, SpriteStore};
use agp::renderer::{GpuDevice, OffscreenTarget};

use crate::world::{World, ACTION_TALK};

pub const VIEW_W_TILES: f32 = 20.0;
pub const VIEW_H_TILES: f32 = 11.25;

pub struct SceneRenderer {
    engine: Oblique2dRenderer,
    fx_pipeline: SpriteFxPipeline,
    lighting_pass: Lighting2dPass,
    lit_pipeline: RefCell<LitSprite2dPipeline>,
    postfx_pass: RefCell<PostFx2dPass>,
    gpu_particles: RefCell<GpuParticles2dSystem>,
    gpu_particles_season: RefCell<Season>,
    outline_mat: CanvasMaterial2D,
    refraction_mat: CanvasMaterial2D,
    refract_store: SpriteStore,
    multimesh_pipeline: MultiMesh2dPipeline,
    vector_pipeline: Vector2dPipeline,
    canvas_group_pass: RefCell<CanvasGroup2dPass>,
    back_buffer_copy: RefCell<BackBufferCopy2d>,
    dynamic_text: RefCell<DynamicTextRenderer>,
    last_batch_stats: RefCell<CanvasBatchStats>,
    last_stretch: RefCell<StretchViewportResult>,
}

impl SceneRenderer {
    #[allow(dead_code)]
    pub fn new(
        gpu: &GpuDevice,
        format: wgpu::TextureFormat,
        project_root: &Path,
        world: &World,
    ) -> Result<Self, String> {
        let vfs = DirAssetSource::new(project_root);
        Self::new_from_source(gpu, format, &vfs, world)
    }

    /// Creates all GPU pipelines and registers atlases directly from [`AssetSource`] (folder or `.pck`).
    pub fn new_from_source(
        gpu: &GpuDevice,
        format: wgpu::TextureFormat,
        vfs: &dyn AssetSource,
        world: &World,
    ) -> Result<Self, String> {
        let mut engine = Oblique2dRenderer::new(gpu, format, DEFAULT_OBLIQUE_CAPACITY)?;
        for (name, info) in &world.manifest.atlases {
            let bytes = vfs
                .read_bytes(&format!("assets/{name}"))
                .map_err(|e| format!("read {name}: {e}"))?;
            engine.register_png(gpu, name, &bytes, Some(&info.sha256))?;
        }
        if let Ok(bytes) = vfs.read_bytes("assets/village_duckling.png") {
            let _ = engine.register_png(gpu, "village_duckling.png", &bytes, None);
        }
        let fx_pipeline =
            SpriteFxPipeline::new(gpu, format).map_err(|e| format!("SpriteFxPipeline: {e}"))?;
        let lighting_pass = Lighting2dPass::new(gpu, format, 1280, 720)
            .map_err(|e| format!("Lighting2dPass: {e}"))?;
        let lit_pipeline = LitSprite2dPipeline::new(gpu, format)
            .map_err(|e| format!("LitSprite2dPipeline: {e}"))?;
        let postfx_pass = PostFx2dPass::new(gpu, format, 1280, 720)
            .map_err(|e| format!("PostFx2dPass: {e}"))?;
        let gpu_cfg = world.seasonal_gpu_particle_config([world.cam_x + VIEW_W_TILES * 0.5, world.cam_y + VIEW_H_TILES * 0.5]);
        let mut gpu_particles = GpuParticles2dSystem::new(gpu, format, gpu_cfg)
            .map_err(|e| format!("GpuParticles2dSystem: {e}"))?;
        gpu_particles.step(gpu, 0.05);
        let outline_mat = CanvasMaterial2D::compile(
            gpu,
            format,
            CanvasMaterialPreset::OutlineGlow.wgsl_snippet(),
            SpriteBlendMode::Alpha,
        )
        .map_err(|e| format!("CanvasMaterial2D OutlineGlow: {e}"))?;
        let ore_atlas = world
            .manifest
            .sprites
            .get("ore_vein")
            .map(|s| s.atlas.as_str())
            .unwrap_or("props.png");
        if let Ok(bytes) = vfs.read_bytes(&format!("assets/{ore_atlas}")) {
            if let Ok(img) = decode_png_bytes(&bytes, "") {
                let norm = generate_normal_map_from_rgba(&img, 1.8);
                let spec = generate_specular_map_from_rgba(&img, 0.30);
                let _ = lit_pipeline.register_linear_texture(gpu, "props_normal", &norm);
                let _ = lit_pipeline.register_linear_texture(gpu, "props_specular", &spec);
            }
        }
        let dynamic_text = DynamicTextRenderer::load_default_with_cjk(gpu, format, 21.0)
            .map_err(|e| format!("DynamicTextRenderer: {e}"))?;
        let refraction_mat = CanvasMaterial2D::compile(
            gpu,
            format,
            CanvasMaterialPreset::ScreenRefraction.wgsl_snippet(),
            SpriteBlendMode::Alpha,
        )
        .map_err(|e| format!("CanvasMaterial2D ScreenRefraction: {e}"))?;
        let mut refract_store = SpriteStore::default();
        let white4 = ImageData {
            width: 4,
            height: 4,
            rgba: vec![255u8; 4 * 4 * 4],
            source_sha256: "wr_white4x4".into(),
        };
        refract_store
            .get_or_upload(gpu, "__wr_white", &white4)
            .map_err(|e| format!("refract_store upload: {e}"))?;
        let multimesh_pipeline = MultiMesh2dPipeline::new(gpu, format)
            .map_err(|e| format!("MultiMesh2dPipeline: {e}"))?;
        let vector_pipeline = Vector2dPipeline::new(gpu, format)
            .map_err(|e| format!("Vector2dPipeline: {e}"))?;
        let canvas_group_pass = CanvasGroup2dPass::new(gpu, format, 1280, 720)
            .map_err(|e| format!("CanvasGroup2dPass: {e}"))?;
        let back_buffer_copy = BackBufferCopy2d::new(gpu, format, 1280, 720);
        Ok(Self {
            engine,
            fx_pipeline,
            lighting_pass,
            lit_pipeline: RefCell::new(lit_pipeline),
            postfx_pass: RefCell::new(postfx_pass),
            gpu_particles: RefCell::new(gpu_particles),
            gpu_particles_season: RefCell::new(world.clock.season),
            outline_mat,
            refraction_mat,
            refract_store,
            multimesh_pipeline,
            vector_pipeline,
            canvas_group_pass: RefCell::new(canvas_group_pass),
            back_buffer_copy: RefCell::new(back_buffer_copy),
            dynamic_text: RefCell::new(dynamic_text),
            last_batch_stats: RefCell::new(CanvasBatchStats::default()),
            last_stretch: RefCell::new(compute_stretch_viewport(
                [1280, 720],
                [1280, 720],
                StretchMode2d::CanvasItems,
                StretchAspect2d::Keep,
            )),
        })
    }

    pub fn last_batch_stats(&self) -> CanvasBatchStats {
        *self.last_batch_stats.borrow()
    }

    pub fn last_stretch(&self) -> StretchViewportResult {
        *self.last_stretch.borrow()
    }

    pub fn render_to_view_sized(
        &self,
        gpu: &GpuDevice,
        view: &wgpu::TextureView,
        world: &World,
        out_w: u32,
        out_h: u32,
    ) -> Result<(), String> {
        let stretch = compute_stretch_viewport(
            [1280, 720],
            [out_w.max(1), out_h.max(1)],
            StretchMode2d::CanvasItems,
            StretchAspect2d::Keep,
        );
        *self.last_stretch.borrow_mut() = stretch;
        if out_w == 1280 && out_h == 720 {
            return self.render_to_view(gpu, view, world);
        }
        let base = OffscreenTarget::new(gpu, 1280, 720)
            .map_err(|e| format!("stretch OffscreenTarget: {e}"))?;
        self.render_to_view(gpu, base.view(), world)?;
        let (_png, rgba) = capture_png(gpu, &base).map_err(|e| format!("stretch capture: {e}"))?;
        let img = ImageData {
            width: 1280,
            height: 720,
            rgba: rgba.into_raw(),
            source_sha256: "wr_stretch_frame".into(),
        };
        let mut store = SpriteStore::default();
        store
            .get_or_upload(gpu, "wr_stretch_frame", &img)
            .map_err(|e| format!("stretch upload: {e}"))?;

        let mut enc = gpu
            .device()
            .create_command_encoder(&wgpu::CommandEncoderDescriptor {
                label: Some("wr_stretch_clear"),
            });
        {
            let _pass = enc.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("wr_stretch_clear_pass"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view,
                    resolve_target: None,
                    ops: wgpu::Operations {
                        load: wgpu::LoadOp::Clear(wgpu::Color::BLACK),
                        store: wgpu::StoreOp::Store,
                    },
                    depth_slice: None,
                })],
                depth_stencil_attachment: None,
                timestamp_writes: None,
                occlusion_query_set: None,
            });
        }
        gpu.queue().submit(std::iter::once(enc.finish()));

        let [rx, ry, rw, rh] = stretch.render_rect_px;
        let cmd = SpriteFxCmd::from_atlas_rect(
            "wr_stretch_frame",
            [1280, 720],
            [0, 0, 1280, 720],
            [rx + rw * 0.5, ry + rh * 0.5],
            [rw, rh],
            false,
            [1.0, 1.0, 1.0, 1.0],
        )
        .map_err(|e| format!("stretch SpriteFxCmd: {e}"))?;
        let ww = out_w.max(1) as f32;
        let wh = out_h.max(1) as f32;
        self.fx_pipeline
            .set_ortho_camera_with(gpu.queue(), 0.0, ww, wh, 0.0, world.elapsed);
        self.fx_pipeline
            .render_with(gpu.device(), gpu.queue(), view, &[cmd], &store)
            .map_err(|e| format!("stretch blit: {e}"))?;
        Ok(())
    }

    fn make_sprite(
        world: &World,
        sprite_key: &str,
        center: [f32; 2],
        size: [f32; 2],
        flip: bool,
        color: [f32; 4],
    ) -> Option<ObliqueSprite> {
        let entry = world.manifest.sprites.get(sprite_key)?;
        Some(ObliqueSprite {
            atlas: entry.atlas.clone(),
            rect: entry.rect,
            center,
            size,
            flip,
            color,
        })
    }

    fn make_fx_sprite(
        &self,
        world: &World,
        sprite_key: &str,
        center: [f32; 2],
        size: [f32; 2],
        color: [f32; 4],
    ) -> Option<SpriteFxCmd> {
        let entry = world.manifest.sprites.get(sprite_key)?;
        let &dims = self.engine.atlas_sizes().get(&entry.atlas)?;
        SpriteFxCmd::from_atlas_rect(&entry.atlas, dims, entry.rect, center, size, false, color).ok()
    }

    pub fn render_to_view(
        &self,
        gpu: &GpuDevice,
        view: &wgpu::TextureView,
        world: &World,
    ) -> Result<(), String> {
        let left = world.cam_x;
        let top = world.cam_y;
        let right = left + VIEW_W_TILES;
        let bottom = top + VIEW_H_TILES;
        let zone = world.active_zone();

        let day_tint = [1.0, 0.99, 0.97, 1.0];

        let mut ground = Vec::with_capacity(720);
        let x0 = (left.floor() as isize - 1).max(0) as usize;
        let x1 = (right.ceil() as usize + 1).min(zone.width);
        let y0 = (top.floor() as isize - 1).max(0) as usize;
        let y1 = (bottom.ceil() as usize + 1).min(zone.height);
        let water_phase = world.water_phase();

        for ty in y0..y1 {
            for tx in x0..x1 {
                let (under_key, over_key) =
                    world.resolve_ground_tile_pair(zone, tx, ty, water_phase);
                if let Some(s) = Self::make_sprite(
                    world,
                    &under_key,
                    [tx as f32 + 0.5, ty as f32 + 0.5],
                    [1.01, 1.01],
                    false,
                    day_tint,
                ) {
                    ground.push(s);
                }
                if let Some(ov) = over_key {
                    if let Some(s) = Self::make_sprite(
                        world,
                        &ov,
                        [tx as f32 + 0.5, ty as f32 + 0.5],
                        [1.01, 1.01],
                        false,
                        day_tint,
                    ) {
                        ground.push(s);
                    }
                }
            }
        }
        for ent in &zone.entities {
            if ent.is_bridge && !ent.sprite.is_empty() {
                let cy = ent.foot_y - ent.h * 0.5;
                if let Some(s) =
                    Self::make_sprite(world, &ent.sprite, [ent.x, cy], [ent.w, ent.h], false, day_tint)
                {
                    ground.push(s);
                }
            }
        }

        let mut overlays = Vec::with_capacity(64);
        for ent in &zone.entities {
            if ent.sprite.is_empty() {
                continue;
            }
            if let Some([sw, sh]) = ent.shadow {
                if let Some(s) = Self::make_sprite(
                    world,
                    "shadow_oval",
                    [ent.x, ent.foot_y - sh * 0.2],
                    [sw, sh],
                    false,
                    [1.0, 1.0, 1.0, if world.is_dusk { 0.55 } else { 0.72 }],
                ) {
                    overlays.push(s);
                }
            }
        }
        let (sh_scale, sh_alpha) = project_shadow_scale(world.player_elev.z, 0.0);
        if let Some(s) = Self::make_sprite(
            world,
            "shadow_oval",
            [world.player_x, world.player_foot_y - 0.04],
            [0.95 * sh_scale, 0.42 * sh_scale],
            false,
            [1.0, 1.0, 1.0, 0.75 * sh_alpha],
        ) {
            overlays.push(s);
        }
        for drop in &world.loot_drops {
            let (ds, da) = project_shadow_scale(drop.elev.z, 0.0);
            if let Some(s) = Self::make_sprite(
                world,
                "shadow_oval",
                [drop.x, drop.y],
                [0.48 * ds, 0.22 * ds],
                false,
                [1.0, 1.0, 1.0, 0.65 * da],
            ) {
                overlays.push(s);
            }
        }
        if world.current_map == "farm" {
            if let Some(idx) = world.target_plot_index() {
                let p = &zone.plots[idx];
                if let Some(s) = Self::make_sprite(
                    world,
                    "target_reticle",
                    [p.tx as f32 + 0.5, p.ty as f32 + 0.5],
                    [1.04, 1.04],
                    false,
                    [1.0, 1.0, 1.0, 0.95],
                ) {
                    overlays.push(s);
                }
            }
        }

        let mut y_sorted = Vec::with_capacity(112);
        let mut occluded_canopies = Vec::new();
        for ent in &zone.entities {
            if ent.is_bridge || ent.sprite.is_empty() {
                continue;
            }
            let cy = ent.foot_y - ent.h * 0.5;
            let sprite_key = if ent.sprite == "elder_s_0" {
                world.elder_sprite()
            } else {
                ent.sprite.as_str()
            };
            if world.is_entity_occluding_player(ent) {
                if let Some(cmd) = self.make_fx_sprite(world, sprite_key, [ent.x, cy], [ent.w, ent.h], day_tint) {
                    occluded_canopies.push(cmd);
                }
                continue;
            }
            if let Some(sprite) =
                Self::make_sprite(world, sprite_key, [ent.x, cy], [ent.w, ent.h], false, day_tint)
            {
                y_sorted.push(YSortedSprite {
                    foot_y: ent.foot_y,
                    sprite,
                });
            }
        }
        for npc in &world.town_npcs {
            if npc.map_id == world.current_map {
                let sprite_key = match npc.id.as_str() {
                    "merchant_su" => "npc_merchant_su",
                    "blacksmith_shi" => "npc_blacksmith_shi",
                    _ => "npc_herbalist_liu",
                };
                if let Some(sprite) = Self::make_sprite(
                    world,
                    sprite_key,
                    [npc.pos[0], npc.pos[1] - 0.85],
                    [1.45, 1.72],
                    false,
                    day_tint,
                ) {
                    y_sorted.push(YSortedSprite {
                        foot_y: npc.pos[1],
                        sprite,
                    });
                }
            }
        }
        if world.current_map == "moon_festival" {
            for (npc_key, x, y) in [
                ("elder_s_0", 11.4f32, 11.8f32),
                ("npc_merchant_su", 16.8, 10.6),
                ("npc_herbalist_liu", 9.8, 10.4),
            ] {
                if let Some(sprite) = Self::make_sprite(
                    world,
                    npc_key,
                    [x, y - 0.85],
                    [1.45, 1.72],
                    false,
                    day_tint,
                ) {
                    y_sorted.push(YSortedSprite { foot_y: y, sprite });
                }
            }
        }
        for anim in world.livestock.animals_in_zone(&world.current_map) {
            let phase = ((world.elapsed * 3.5 + anim.phase_offset()) as u32) % 2;
            let sprite_key = match (&anim.species, phase) {
                (agp::gameplay2d::AnimalSpecies::Hen, 0) => "animal_hen_0",
                (agp::gameplay2d::AnimalSpecies::Hen, _) => "animal_hen_1",
                (agp::gameplay2d::AnimalSpecies::Duck, 0) => "animal_duck_0",
                (agp::gameplay2d::AnimalSpecies::Duck, _) => "animal_duck_1",
                (_, 0) => "animal_cow_0",
                _ => "animal_cow_1",
            };
            let flip = (world.elapsed * 0.65 + anim.phase_offset()).cos() < 0.0;
            if let Some(sprite) = Self::make_sprite(
                world,
                sprite_key,
                [anim.pos[0], anim.pos[1] - 0.58],
                [1.25, 1.25],
                flip,
                day_tint,
            ) {
                y_sorted.push(YSortedSprite {
                    foot_y: anim.pos[1],
                    sprite,
                });
            }
        }
        for st in world.workshop.stations_in_zone(&world.current_map) {
            if st.machine.ready {
                if let Some(sprite) = Self::make_sprite(
                    world,
                    "fx_buff_star",
                    [st.pos[0], st.pos[1] - 1.55 + (world.elapsed * 5.0).sin() * 0.08],
                    [0.52, 0.52],
                    false,
                    [1.0, 1.0, 1.0, 0.96],
                ) {
                    y_sorted.push(YSortedSprite {
                        foot_y: st.pos[1] + 0.05,
                        sprite,
                    });
                }
            }
        }
        if world.current_map == "farm" && world.duckling_sheet_loaded {
            let f = ((world.elapsed * 6.0) as u32) % 4;
            y_sorted.push(YSortedSprite {
                foot_y: world.duckling_pos[1],
                sprite: ObliqueSprite {
                    atlas: "village_duckling.png".into(),
                    rect: [f * 32, 0, 32, 32],
                    center: [world.duckling_pos[0], world.duckling_pos[1] - 0.42],
                    size: [0.95, 0.95],
                    flip: false,
                    color: day_tint,
                },
            });
        }
        if world.current_map == "spirit_cave" {
            for enemy in &world.cave_enemies {
                if !enemy.alive {
                    continue;
                }
                let sname = match enemy.kind.as_str() {
                    "crystal_slime" => "enemy_crystal_slime",
                    "cave_bat" => "enemy_cave_bat",
                    _ => "enemy_moss_slime",
                };
                let bob = (world.elapsed * 4.5 + enemy.x).sin() * 0.08;
                if let Some(sprite) = Self::make_sprite(
                    world,
                    sname,
                    [enemy.x, enemy.y - 0.65 + bob],
                    [1.3, 1.3],
                    false,
                    day_tint,
                ) {
                    y_sorted.push(YSortedSprite {
                        foot_y: enemy.y,
                        sprite,
                    });
                }
            }
        }
        for (idx, plot) in zone.plots.iter().enumerate() {
            if let Some(sname) = plot.crop_kind.stage_sprite(plot.stage) {
                if let Some(entry) = world.manifest.sprites.get(sname) {
                    let sc = world.plot_scale(idx);
                    let [w, h] = [entry.world_size[0] * sc[0], entry.world_size[1] * sc[1]];
                    let foot_y = plot.ty as f32 + 0.92;
                    let cy = foot_y - h * 0.5;
                    if let Some(sprite) = Self::make_sprite(
                        world,
                        sname,
                        [plot.tx as f32 + 0.5, cy],
                        [w, h],
                        false,
                        day_tint,
                    ) {
                        y_sorted.push(YSortedSprite { foot_y, sprite });
                    }
                }
            }
        }
        let (p_sprite, p_flip) = world.player_sprite_and_flip();
        let [pw, ph] = world
            .manifest
            .sprites
            .get(p_sprite)
            .map(|e| e.world_size)
            .unwrap_or([1.625, 1.875]);
        if let Some(sprite) = Self::make_sprite(
            world,
            p_sprite,
            [
                world.player_x,
                world.player_foot_y - ph * 0.5 - world.player_elev.z * 0.72,
            ],
            [pw, ph],
            p_flip,
            day_tint,
        ) {
            y_sorted.push(YSortedSprite {
                foot_y: world.player_foot_y,
                sprite,
            });
        }
        for drop in &world.loot_drops {
            if let Some(sprite) = Self::make_sprite(
                world,
                drop.sprite,
                [drop.x, drop.y - 0.25 - drop.elev.z * 0.72],
                [0.64, 0.64],
                false,
                day_tint,
            ) {
                y_sorted.push(YSortedSprite {
                    foot_y: drop.y,
                    sprite,
                });
            }
        }

        let mut atmosphere = Vec::with_capacity(64);
        let glow_alpha = if world.is_dusk || world.current_map == "spirit_cave" { 0.92 } else { 0.25 };
        for ent in &zone.entities {
            if let Some([lx, ly]) = ent.lantern {
                if let Some(s) = Self::make_sprite(
                    world,
                    "lantern_glow",
                    [lx, ly],
                    [2.5, 2.5],
                    false,
                    [1.0, 0.85, 0.55, glow_alpha],
                ) {
                    atmosphere.push(s);
                }
            }
        }
        if world.current_map == "farm" {
            for [gx, gy] in [[8.45, 7.1], [9.9, 7.1], [29.8, 7.6], [32.9, 7.2]] {
                if let Some(s) = Self::make_sprite(
                    world,
                    "lantern_glow",
                    [gx, gy],
                    [2.2, 2.2],
                    false,
                    [1.0, 0.82, 0.52, glow_alpha],
                ) {
                    atmosphere.push(s);
                }
            }
            for p in &world.petals {
                if let Some(s) = Self::make_sprite(
                    world,
                    "petal",
                    [p.x, p.y],
                    [0.24, 0.24],
                    false,
                    [1.0, 1.0, 1.0, 0.88],
                ) {
                    atmosphere.push(s);
                }
            }
        }
        for fx in &world.fx_particles {
            let alpha = (1.0 - (fx.age / fx.max_age).powi(2)).clamp(0.0, 1.0);
            if let Some(s) = Self::make_sprite(
                world,
                fx.sprite,
                [fx.x, fx.y],
                [fx.size, fx.size],
                false,
                [1.0, 1.0, 1.0, alpha],
            ) {
                atmosphere.push(s);
            }
        }
        if world.current_map == "farm" && (world.near_elder() || world.active_action == ACTION_TALK) {
            let bob = (world.elapsed * 5.0).sin() * 0.06;
            if let Some(s) = Self::make_sprite(
                world,
                world.bubble_sprite(),
                [world.elder_pos[0], world.elder_pos[1] - 2.15 + bob],
                [0.95, 0.84],
                false,
                [1.0, 1.0, 1.0, 0.96],
            ) {
                atmosphere.push(s);
            }
        }
        if world.active_action == ACTION_TALK {
            let box_cx = left + VIEW_W_TILES * 0.5;
            let box_cy = bottom - 2.6;
            let box_left = box_cx - 7.5;
            if let Some(s) = Self::make_sprite(
                world,
                "dialogue_box",
                [box_cx, box_cy],
                [15.0, 3.0],
                false,
                [1.0, 1.0, 1.0, 1.0],
            ) {
                atmosphere.push(s);
            }
            if let Some(s) = Self::make_sprite(
                world,
                world.elder_sprite(),
                [box_left + 1.48, box_cy + 0.06],
                [1.55, 1.78],
                false,
                [1.0, 1.0, 1.0, 1.0],
            ) {
                atmosphere.push(s);
            }
        }

        let clear_color = match world.current_map.as_str() {
            "cottage" | "shop_interior" => wgpu::Color { r: 0.08, g: 0.05, b: 0.04, a: 1.0 },
            "spirit_cave" => wgpu::Color { r: 0.04, g: 0.05, b: 0.09, a: 1.0 },
            _ => wgpu::Color { r: 0.14, g: 0.22, b: 0.11, a: 1.0 },
        };

        let postfx_cfg = world.collect_postfx_config();
        let pf_guard = self.postfx_pass.borrow();
        let world_view: &wgpu::TextureView = if postfx_cfg.enabled {
            pf_guard.scene_view()
        } else {
            view
        };

        let (_, _) = world.camera2d.snapped_subpixel_origin();
        let mut batcher = CanvasBatcher2d::with_capacity(
            ground.len() + overlays.len() + y_sorted.len() + atmosphere.len(),
        );
        let push_to_batcher = |batcher: &mut CanvasBatcher2d, layer: i32, list: &[ObliqueSprite]| {
            for s in list {
                batcher.submit(CanvasItem2d {
                    layer,
                    z_index: 0,
                    y_sort_key: s.center[1],
                    atlas_id: s.atlas.clone(),
                    material_id: 0,
                    blend_mode: SpriteBlendMode::Alpha,
                    rect: [
                        s.center[0] - s.size[0] * 0.5,
                        s.center[1] - s.size[1] * 0.5,
                        s.size[0],
                        s.size[1],
                    ],
                    uv: [0.0, 0.0, 1.0, 1.0],
                    tint: s.color,
                    rotation: 0.0,
                });
            }
        };
        push_to_batcher(&mut batcher, 0, &ground);
        push_to_batcher(&mut batcher, 1, &overlays);
        for ys in &y_sorted {
            batcher.submit(CanvasItem2d {
                layer: 2,
                z_index: 0,
                y_sort_key: ys.foot_y,
                atlas_id: ys.sprite.atlas.clone(),
                material_id: 0,
                blend_mode: SpriteBlendMode::Alpha,
                rect: [
                    ys.sprite.center[0] - ys.sprite.size[0] * 0.5,
                    ys.sprite.center[1] - ys.sprite.size[1] * 0.5,
                    ys.sprite.size[0],
                    ys.sprite.size[1],
                ],
                uv: [0.0, 0.0, 1.0, 1.0],
                tint: ys.sprite.color,
                rotation: 0.0,
            });
        }
        push_to_batcher(&mut batcher, 3, &atmosphere);
        let (_, batch_stats) = batcher.flush_sorted(Some([left, top, VIEW_W_TILES, VIEW_H_TILES]));
        *self.last_batch_stats.borrow_mut() = batch_stats;

        let frame = ObliqueFrame {
            clear_color,
            cam_left: left,
            cam_top: top,
            cam_width: VIEW_W_TILES,
            cam_height: VIEW_H_TILES,
            ground,
            overlays,
            y_sorted,
            atmosphere,
        };
        self.engine.render(gpu, world_view, &frame)?;

        // Frustum-culled instanced GPU meadow grass foliage (`MultiMesh2dPipeline`) in 1 draw call
        let cam_rect = [left, top, VIEW_W_TILES, VIEW_H_TILES];
        let meadow_blades = world.collect_culled_meadow_multimesh(cam_rect);
        if !meadow_blades.is_empty() {
            self.multimesh_pipeline
                .render(
                    gpu,
                    world_view,
                    cam_rect,
                    world.elapsed,
                    0.075,
                    2.6,
                    &meadow_blades,
                    None,
                    None,
                )
                .map_err(|e| format!("multimesh2d meadow: {e}"))?;
        }

        // Visible JiggleChain2d red silk lantern tassels reacting to breeze
        let visible_jiggles = world.collect_visible_lantern_jiggles(cam_rect);
        if !visible_jiggles.is_empty() {
            let tassel_lines: Vec<Line2d> = visible_jiggles
                .into_iter()
                .map(|j| Line2d {
                    points: j.points_with_anchor(),
                    width: j.width,
                    color_start: [1.0, 0.84, 0.30, 0.96],
                    color_end: j.color,
                    closed: false,
                })
                .collect();
            self.vector_pipeline
                .render(gpu, world_view, cam_rect, &tassel_lines, &[], &[]);
        }

        // Flattened `CanvasGroup2dPass` eave/tree-canopy occlusion fade (`alpha = 0.52`, zero seam)
        if !occluded_canopies.is_empty() {
            let mut cg = self.canvas_group_pass.borrow_mut();
            let group_view = cg
                .begin_group(gpu, 1280, 720)
                .map_err(|e| format!("canvas_group begin_group: {e}"))?;
            self.fx_pipeline.set_ortho_camera_with(
                gpu.queue(),
                left,
                right,
                bottom,
                top,
                world.elapsed,
            );
            self.fx_pipeline
                .render_with(gpu.device(), gpu.queue(), group_view, &occluded_canopies, self.engine.store())
                .map_err(|e| format!("canvas_group fx: {e}"))?;
            let eave_alpha = world.player_behind_eave_fade();
            cg.composite_to(gpu, world_view, [1.0, 1.0, 1.0, eave_alpha]);
        }

        // Live creek water refraction (`BackBufferCopy2d` + `CanvasMaterialPreset::ScreenRefraction`)
        let refract_rects = world.collect_creek_refraction_rects();
        if !refract_rects.is_empty() && postfx_cfg.enabled {
            let mut bbc = self.back_buffer_copy.borrow_mut();
            bbc.copy_from_texture(gpu, pf_guard.scene_texture(), 1280, 720, None)
                .map_err(|e| format!("BackBufferCopy2d creek: {e}"))?;
            let refract_cmds: Vec<CanvasMaterialCmd> = refract_rects
                .into_iter()
                .map(|r| {
                    let mut cmd =
                        CanvasMaterialCmd::new([r[0], r[1]], [r[2], r[3]], [0.0, 0.0, 1.0, 1.0], "__wr_white");
                    cmd.params[0] = [0.012, 20.0, 3.2, 0.0];
                    cmd.params[1] = [0.46, 0.80, 0.96, 0.14];
                    cmd
                })
                .collect();
            self.refraction_mat
                .render_with(
                    gpu,
                    world_view,
                    [left, top, VIEW_W_TILES, VIEW_H_TILES],
                    world.elapsed,
                    &refract_cmds,
                    &self.refract_store,
                    Some(bbc.view()),
                )
                .map_err(|e| format!("ScreenRefraction creek: {e}"))?;
        }

        // Nearest interactable prop golden OutlineGlow shader highlight (drawn before Lighting2dPass so dusk ambiance blends naturally)
        if let Some((skey, center, size)) = world.interactable_highlight_sprite() {
            if let Some(entry) = world.manifest.sprites.get(&skey) {
                if let Some(&[aw, ah]) = self.engine.atlas_sizes().get(&entry.atlas) {
                    if let Ok(uv) = frame_uv(entry.rect, aw, ah, false) {
                        let mut cmd = CanvasMaterialCmd::new(center, size, uv, &entry.atlas);
                        cmd.params[0] = [2.6, 4.5, 0.20, 0.0];
                        cmd.params[1] = [1.0, 0.90, 0.28, 0.98];
                        self.outline_mat
                            .render_with(
                                gpu,
                                world_view,
                                [left, top, VIEW_W_TILES, VIEW_H_TILES],
                                world.elapsed,
                                &[cmd],
                                self.engine.store(),
                                None,
                            )
                            .map_err(|e| format!("outline_mat: {e}"))?;
                    }
                }
            }
        }

        let fade_alpha = world.fade_alpha();
        let occluders = world.collect_occluders();
        let dir_lights = world.collect_directional_lights();
        let (modulate, lights) =
            if world.is_dusk || world.current_map == "spirit_cave" || world.current_map == "moon_festival" {
                world.collect_lights()
            } else {
                (agp::render2d::lighting2d::CanvasModulate::default(), Vec::new())
            };
        if world.is_dusk
            || world.current_map == "spirit_cave"
            || world.current_map == "moon_festival"
            || !dir_lights.is_empty()
            || fade_alpha > 0.01
        {
            let fade = (fade_alpha > 0.01).then_some(([0.04, 0.03, 0.06], fade_alpha));
            self.lighting_pass
                .apply_full(
                    gpu,
                    world_view,
                    [left, top, VIEW_W_TILES, VIEW_H_TILES],
                    &modulate,
                    &lights,
                    &dir_lights,
                    &occluders,
                    fade,
                )
                .map_err(|e| format!("lighting2d: {e}"))?;
        }
        if world.current_map == "spirit_cave" {
            if let Some(entry) = world.manifest.sprites.get("ore_vein") {
                if let Some(&[aw, ah]) = self.engine.atlas_sizes().get(&entry.atlas) {
                    if let Ok(uv) = frame_uv(entry.rect, aw, ah, false) {
                        let lit_cmds: Vec<LitSprite2dCmd> = world
                            .ore_nodes
                            .iter()
                            .filter(|n| !n.mined)
                            .map(|node| {
                                let mut cmd = LitSprite2dCmd::new(
                                    [node.x, node.y - 0.72],
                                    [1.5, 1.5],
                                    uv,
                                    &entry.atlas,
                                );
                                cmd.normal_texture = Some("props_normal".into());
                                cmd.specular_texture = Some("props_specular".into());
                                cmd.normal_strength = 1.6;
                                cmd.specular_strength = 0.85;
                                cmd.shininess = 28.0;
                                cmd
                            })
                            .collect();
                        if !lit_cmds.is_empty() {
                            let mut lp = self.lit_pipeline.borrow_mut();
                            lp.set_ortho_camera(left, left + VIEW_W_TILES, top + VIEW_H_TILES, top);
                            lp.render_with(
                                gpu,
                                world_view,
                                &lit_cmds,
                                modulate.ambient,
                                &lights,
                                &occluders,
                                self.engine.store(),
                            )
                            .map_err(|e| format!("lit_sprite2d: {e}"))?;
                        }
                    }
                }
            }
        }

        // Seasonal GPU Compute particles on outdoor zones
        if world.current_map == "farm" || world.current_map == "qingxi_town" {
            let mut gsys = self.gpu_particles.borrow_mut();
            let mut prev_s = self.gpu_particles_season.borrow_mut();
            let next_cfg =
                world.seasonal_gpu_particle_config([left + VIEW_W_TILES * 0.5, top + VIEW_H_TILES * 0.5]);
            if *prev_s != world.clock.season {
                gsys.config = next_cfg;
                gsys.reset_buffer(gpu);
                *prev_s = world.clock.season;
            } else {
                gsys.config.origin = next_cfg.origin;
            }
            gsys.step(gpu, 0.032);
            gsys.render(gpu, world_view, [left, top, VIEW_W_TILES, VIEW_H_TILES]);
        }

        if postfx_cfg.enabled {
            pf_guard
                .composite_to(
                    gpu,
                    view,
                    [left, top, VIEW_W_TILES, VIEW_H_TILES],
                    world.elapsed,
                    &postfx_cfg,
                )
                .map_err(|e| format!("postfx2d: {e}"))?;
        }
        drop(pf_guard);

        let mut fx_cmds = Vec::with_capacity(140);
        if world.current_map == "farm" {
            if let Some(&dims) = self.engine.atlas_sizes().get(&world.fireflies_emitter.config.atlas) {
                if let Ok(cmds) = world.fireflies_emitter.emit_cmds(dims) {
                    fx_cmds.extend(cmds);
                }
            }
        }

        // Top-right gold HUD badge
        let badge_cx = right - 2.05;
        let badge_cy = top + 0.72;
        if let Some(s) = self.make_fx_sprite(
            world,
            "hud_top_badge",
            [badge_cx, badge_cy],
            [3.4, 0.88],
            [1.0, 1.0, 1.0, 0.96],
        ) {
            fx_cmds.push(s);
        }
        let gold_str = format!("{}", world.gold.min(99999));
        let start_gx = badge_cx - 0.55;
        for (idx, ch) in gold_str.chars().enumerate() {
            if let Some(s) = self.make_fx_sprite(
                world,
                &format!("digit_{ch}"),
                [start_gx + idx as f32 * 0.28, badge_cy],
                [0.32, 0.32],
                [0.42, 0.24, 0.08, 1.0],
            ) {
                fx_cmds.push(s);
            }
        }

        // Stardew 1-9 Bottom Hotbar (slots 0..9)
        let bar_cx = left + VIEW_W_TILES * 0.5;
        let bar_cy = bottom - 0.84;
        if let Some(s) = self.make_fx_sprite(
            world,
            "hud_hotbar_bar",
            [bar_cx, bar_cy],
            [11.8, 1.31],
            [1.0, 1.0, 1.0, 0.97],
        ) {
            fx_cmds.push(s);
        }
        let slot_step = 11.8 * (81.0 / 756.0);
        for s_idx in 0..9usize {
            let sx = bar_cx + (s_idx as f32 - 4.0) * slot_step;
            if let Some(stack) = world.backpack.slots.get(s_idx).and_then(|o| o.as_ref()) {
                let icon = World::item_icon_sprite(&stack.item_id);
                if let Some(ic) = self.make_fx_sprite(
                    world,
                    icon,
                    [sx, bar_cy],
                    [0.78, 0.78],
                    [1.0, 1.0, 1.0, 1.0],
                ) {
                    fx_cmds.push(ic);
                }
                if stack.count > 1 {
                    let count_str = format!("{}", stack.count.min(99));
                    for (ci, c) in count_str.chars().rev().enumerate() {
                        if let Some(dg) = self.make_fx_sprite(
                            world,
                            &format!("digit_{c}"),
                            [sx + 0.30 - ci as f32 * 0.21, bar_cy + 0.26],
                            [0.26, 0.26],
                            [1.0, 0.97, 0.85, 1.0],
                        ) {
                            fx_cmds.push(dg);
                        }
                    }
                }
            }
            if let Some(num) = self.make_fx_sprite(
                world,
                &format!("digit_{}", s_idx + 1),
                [sx - 0.34, bar_cy - 0.26],
                [0.22, 0.22],
                [0.98, 0.90, 0.72, 0.92],
            ) {
                fx_cmds.push(num);
            }
            if s_idx == world.selected_hotbar {
                if let Some(sel) = self.make_fx_sprite(
                    world,
                    "hud_slot_active",
                    [sx, bar_cy],
                    [1.26, 1.26],
                    [1.0, 1.0, 1.0, 1.0],
                ) {
                    fx_cmds.push(sel);
                }
            }
        }

        // Visual 27-slot 3x9 Backpack Modal when toggled (`Tab` / `I` / Gamepad Y)
        if world.backpack_open {
            let [mx, my] = world.backpack_modal_scale();
            let panel_cx = left + VIEW_W_TILES * 0.5;
            let panel_cy = top + 4.75;
            if let Some(entry) = world.manifest.sprites.get("hud_backpack_panel") {
                if let Some(&dims) = self.engine.atlas_sizes().get(&entry.atlas) {
                    let np = NinePatchRect {
                        atlas: entry.atlas.clone(),
                        rect: entry.rect,
                        margins: [18, 18, 18, 18],
                        center: [panel_cx, panel_cy],
                        size: [11.8 * mx, 4.75 * my],
                        border_world: [0.30 * mx, 0.30 * my, 0.30 * mx, 0.30 * my],
                        color: [1.0, 1.0, 1.0, 0.98],
                    };
                    if let Ok(cmds) = np.build_cmds(dims) {
                        fx_cmds.extend(cmds);
                    }
                }
            }
            let panel_top = panel_cy - 4.75 * 0.5 * my;
            for idx in 0..27usize {
                let row = idx / 9;
                let col = idx % 9;
                let sx = panel_cx + (col as f32 - 4.0) * slot_step * mx;
                let sy = panel_top + ((64.0 + 33.0 + row as f32 * 74.0) / 304.0) * 4.75 * my;
                if let Some(stack) = world.backpack.slots.get(idx).and_then(|o| o.as_ref()) {
                    let icon = World::item_icon_sprite(&stack.item_id);
                    if let Some(ic) = self.make_fx_sprite(
                        world,
                        icon,
                        [sx, sy],
                        [0.76 * mx, 0.76 * my],
                        [1.0, 1.0, 1.0, 1.0],
                    ) {
                        fx_cmds.push(ic);
                    }
                    if stack.count > 1 {
                        let count_str = format!("{}", stack.count.min(99));
                        for (ci, c) in count_str.chars().rev().enumerate() {
                            if let Some(dg) = self.make_fx_sprite(
                                world,
                                &format!("digit_{c}"),
                                [sx + (0.29 - ci as f32 * 0.21) * mx, sy + 0.24 * my],
                                [0.25 * mx, 0.25 * my],
                                [1.0, 0.97, 0.85, 1.0],
                            ) {
                                fx_cmds.push(dg);
                            }
                        }
                    }
                }
                if world.held_swap_slot == Some(idx) || (world.held_swap_slot.is_none() && world.backpack_cursor == idx) {
                    if let Some(cur) = self.make_fx_sprite(
                        world,
                        "hud_slot_cursor",
                        [sx, sy],
                        [1.22 * mx, 1.18 * my],
                        [1.0, 1.0, 1.0, 1.0],
                    ) {
                        fx_cmds.push(cur);
                    }
                }
            }
        }
        let hud_x = left + 0.35;
        let hud_y = top + 0.35;
        if let Some(s) = self.make_fx_sprite(
            world,
            "solid_white",
            [hud_x + 1.55, hud_y + 0.28],
            [3.3, 0.68],
            [0.10, 0.08, 0.07, 0.72],
        ) {
            fx_cmds.push(s);
        }
        if let Some(s) = self.make_fx_sprite(
            world,
            "crop_sprout",
            [hud_x + 0.30, hud_y + 0.28],
            [0.44, 0.44],
            [1.0, 1.0, 1.0, 1.0],
        ) {
            fx_cmds.push(s);
        }
        for (i, d) in [(world.seeds / 10).min(9), world.seeds % 10]
            .into_iter()
            .enumerate()
        {
            if let Some(s) = self.make_fx_sprite(
                world,
                &format!("digit_{d}"),
                [hud_x + 0.74 + i as f32 * 0.28, hud_y + 0.28],
                [0.32, 0.32],
                [1.0, 0.96, 0.82, 1.0],
            ) {
                fx_cmds.push(s);
            }
        }
        if let Some(s) = self.make_fx_sprite(
            world,
            "crop_ripe",
            [hud_x + 1.78, hud_y + 0.28],
            [0.46, 0.46],
            [1.0, 1.0, 1.0, 1.0],
        ) {
            fx_cmds.push(s);
        }
        for (i, d) in [(world.harvested / 10).min(9), world.harvested % 10]
            .into_iter()
            .enumerate()
        {
            if let Some(s) = self.make_fx_sprite(
                world,
                &format!("digit_{d}"),
                [hud_x + 2.22 + i as f32 * 0.28, hud_y + 0.28],
                [0.32, 0.32],
                [1.0, 0.96, 0.82, 1.0],
            ) {
                fx_cmds.push(s);
            }
        }
        if !fx_cmds.is_empty() {
            self.fx_pipeline
                .set_ortho_camera_with(gpu.queue(), left, right, bottom, top, world.elapsed);
            self.fx_pipeline
                .render_with(gpu.device(), gpu.queue(), view, &fx_cmds, self.engine.store())
                .map_err(|e| format!("fx render_with: {e}"))?;
        }

        // Real GPU DynamicTextRenderer overlay (live CJK/EN dialogue + locale & Area2D bus pill)
        {
            let mut dt = self.dynamic_text.borrow_mut();
            let area_tag = world
                .active_area_bus
                .as_deref()
                .unwrap_or(world.current_map.as_str());
            let badge_src = format!(
                "[b][color=#FFE8A3]{}[/color][/b] | [color=#88D8FF]{area_tag}[/color]",
                world.i18n.active_locale
            );
            let mut all_quads = Vec::new();
            let badge_spans = parse_bbcode(&badge_src, [1.0, 1.0, 1.0, 1.0], 120.0);
            let badge_layout =
                layout_rich_text(&badge_spans, [1042.0, 88.0], 230.0, 26.0, world.elapsed, |ch| {
                    dt.measure_char(ch)
                });
            let style = RichTextRenderStyle::default();
            all_quads.extend(dt.build_rich_quads(gpu, &badge_layout, &style));

            if !world.last_harvest_notice.is_empty() {
                let notice_spans =
                    parse_bbcode(&world.last_harvest_notice, [0.95, 0.98, 0.72, 1.0], 120.0);
                let notice_layout = layout_rich_text(
                    &notice_spans,
                    [420.0, 26.0],
                    440.0,
                    28.0,
                    world.elapsed,
                    |ch| dt.measure_char(ch),
                );
                all_quads.extend(dt.build_rich_quads(gpu, &notice_layout, &style));
            }

            if world.active_action == ACTION_TALK {
                let spans = world.dialogue_rich_text.visible_spans();
                let dlg_layout =
                    layout_rich_text(&spans, [332.0, 520.0], 736.0, 30.0, world.elapsed, |ch| {
                        dt.measure_char(ch)
                    });
                all_quads.extend(dt.build_rich_quads(gpu, &dlg_layout, &style));
            }

            if !all_quads.is_empty() {
                dt.set_ortho_camera(gpu, 0.0, 1280.0, 720.0, 0.0);
                dt.render(gpu, view, &all_quads);
            }
            crate::ui_render::render_commercial_overlays(
                gpu,
                view,
                &self.vector_pipeline,
                &mut *dt,
                world,
                [1280.0, 720.0],
            )?;
        }
        Ok(())
    }
}
