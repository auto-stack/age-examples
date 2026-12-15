//! Commercial in-game HUD, Title Screen, Save Slots, Fishing tension bar,
//! Shop / Crafting / QuestLog overlays rendered via `agp::gameplay2d::UiTree2d`
//! + `Vector2dPipeline` + `DynamicTextRenderer`.

use agp::gameplay2d::{
    layout_rich_text, parse_bbcode, AnchorPreset, ControlKind2d, ControlNode2d, FishingPhase,
    MenuScreenKind, SizeFlags2d, StyleBox2d, TextAlign2d, UiTheme2d, UiTree2d,
};
use agp::render2d::primitives2d::{Line2d, Polygon2d, Vector2dPipeline};
use agp::render2d::text::{DynamicTextRenderer, RichTextRenderStyle};
use agp::renderer::GpuDevice;

use crate::world::World;

fn box_poly(x0: f32, y0: f32, x1: f32, y1: f32, fill: [f32; 4], outline: [f32; 4], ow: f32) -> Polygon2d {
    Polygon2d {
        points: vec![[x0, y0], [x1, y0], [x1, y1], [x0, y1]],
        fill_color: fill,
        outline_width: ow,
        outline_color: outline,
    }
}

fn push_text(
    gpu: &GpuDevice,
    dt: &mut DynamicTextRenderer,
    quads: &mut Vec<agp::render2d::text::GlyphQuad>,
    bbcode: &str,
    pos: [f32; 2],
    max_w: f32,
    line_h: f32,
    elapsed: f32,
    align: TextAlign2d,
) {
    let spans = parse_bbcode(bbcode, [0.96, 0.96, 0.98, 1.0], 180.0);
    let aligned_x = match align {
        TextAlign2d::Left => pos[0],
        TextAlign2d::Center | TextAlign2d::Right if !bbcode.contains('\n') => {
            let text_w: f32 = spans
                .iter()
                .flat_map(|s| s.text.chars())
                .map(|ch| dt.measure_char(ch))
                .sum();
            let slack = (max_w - text_w).max(0.0);
            if align == TextAlign2d::Center {
                pos[0] + slack * 0.5
            } else {
                pos[0] + slack
            }
        }
        _ => pos[0],
    };
    let layout = layout_rich_text(&spans, [aligned_x, pos[1]], max_w, line_h, elapsed, |ch| {
        dt.measure_char(ch)
    });
    let style = RichTextRenderStyle::default();
    quads.extend(dt.build_rich_quads(gpu, &layout, &style));
}

fn modal_shell(
    modal_id: &str,
    min_w: f32,
    min_h: f32,
    spacing: f32,
    backdrop_alpha: f32,
    children: Vec<ControlNode2d>,
) -> ControlNode2d {
    let margin = ControlNode2d::new(
        format!("{modal_id}_margin"),
        ControlKind2d::MarginContainer {
            left: 20.0,
            top: 16.0,
            right: 20.0,
            bottom: 16.0,
        },
    )
    .with_anchor(AnchorPreset::FullRect)
    .with_children(vec![ControlNode2d::new(
        format!("{modal_id}_vbox"),
        ControlKind2d::VBoxContainer { spacing },
    )
    .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ExpandFill)
    .with_children(children)]);

    let modal = ControlNode2d::new(modal_id, ControlKind2d::Panel { style: None })
        .with_anchor(AnchorPreset::Center)
        .with_min_size(min_w, min_h)
        .with_children(vec![margin]);

    ControlNode2d::new(
        format!("{modal_id}_backdrop"),
        ControlKind2d::Panel {
            style: Some(StyleBox2d {
                bg_color: [0.05, 0.07, 0.11, backdrop_alpha],
                border_color: [0.0; 4],
                border_width: 0.0,
                padding: [0.0; 4],
                nine_patch_sprite: None,
            }),
        },
    )
    .with_anchor(AnchorPreset::FullRect)
    .with_children(vec![modal])
}

/// Constructs the adaptive `UiTree2d` for WindRest Haven's Title Screen.
pub fn build_title_ui_tree(world: &World) -> UiTree2d {
    let options = [
        ("start_game", "开始游玩 · Start Game"),
        ("save_slots", "存档管理 · Save Slots (1–3)"),
        ("switch_locale", "切换语言 · Switch Locale"),
        ("exit_game", "退出桌面 · Exit"),
    ];
    let mut nodes = vec![ControlNode2d::new(
        "title_header",
        ControlKind2d::Label {
            text: "[b][color=#FFD166]风栖桃源 · WindRest Haven[/color][/b]\n[color=#B8D4E8]AGE 2D + AutoLang Single-PCK Edition[/color]".to_string(),
            align: TextAlign2d::Left,
            line_height: Some(30.0),
        },
    )
    .with_min_size(520.0, 62.0)
    .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin)];

    let mut btn_ids = Vec::with_capacity(options.len());
    for (idx, (act, label)) in options.iter().enumerate() {
        let id = format!("title_btn_{idx}");
        btn_ids.push(id.clone());
        nodes.push(
            ControlNode2d::new(
                id,
                ControlKind2d::Button {
                    label: (*label).to_string(),
                    action_id: (*act).to_string(),
                    disabled: false,
                },
            )
            .with_min_size(480.0, 48.0)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin),
        );
    }

    nodes.push(
        ControlNode2d::new("title_spacer", ControlKind2d::Spacer)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ExpandFill),
    );
    nodes.push(
        ControlNode2d::new(
            "title_footer",
            ControlKind2d::Label {
                text: "[color=#C4CBD4]Up/Down: Focus  |  Enter: Confirm  |  Esc: Menu[/color]"
                    .to_string(),
                align: TextAlign2d::Center,
                line_height: Some(22.0),
            },
        )
        .with_min_size(520.0, 26.0)
        .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkEnd),
    );

    let root = modal_shell("title_panel", 600.0, 440.0, 10.0, 0.76, nodes);
    let mut tree = UiTree2d::new(root, UiTheme2d::cozy_wood());
    tree.focused_id = btn_ids
        .get(world.menu_focus.selected)
        .or_else(|| btn_ids.first())
        .cloned();
    tree
}

/// Constructs the adaptive `UiTree2d` for WindRest Haven's Save Slots overlay.
pub fn build_save_slots_ui_tree(world: &World) -> UiTree2d {
    let mut nodes = vec![ControlNode2d::new(
        "slots_header",
        ControlKind2d::Label {
            text: "[b][color=#FFD166]存档槽位 · Save Slots[/color][/b]".to_string(),
            align: TextAlign2d::Left,
            line_height: Some(30.0),
        },
    )
    .with_min_size(560.0, 34.0)
    .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin)];

    let mut btn_ids = Vec::with_capacity(3);
    for idx in 0..3usize {
        let id = format!("slot_btn_{idx}");
        btn_ids.push(id.clone());
        let summary = world
            .save_slots
            .get(idx)
            .map(|s| s.label.as_str())
            .unwrap_or("Empty Slot");
        nodes.push(
            ControlNode2d::new(
                id,
                ControlKind2d::Button {
                    label: summary.to_string(),
                    action_id: format!("slot_{idx}"),
                    disabled: false,
                },
            )
            .with_min_size(560.0, 64.0)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin),
        );
    }

    nodes.push(
        ControlNode2d::new("slots_spacer", ControlKind2d::Spacer)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ExpandFill),
    );
    nodes.push(
        ControlNode2d::new(
            "slots_footer",
            ControlKind2d::Label {
                text: "[color=#C4CBD4]Enter: Load or Save to slot  ·  Esc: Back[/color]"
                    .to_string(),
                align: TextAlign2d::Center,
                line_height: Some(22.0),
            },
        )
        .with_min_size(560.0, 26.0)
        .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkEnd),
    );

    let root = modal_shell("slots_panel", 640.0, 420.0, 12.0, 0.78, nodes);
    let mut tree = UiTree2d::new(root, UiTheme2d::cozy_wood());
    tree.focused_id = btn_ids
        .get(world.menu_focus.selected)
        .or_else(|| btn_ids.first())
        .cloned();
    tree
}

/// Constructs the adaptive `UiTree2d` for Shop, Crafting, or Quest Log modals.
pub fn build_modal_list_ui_tree(world: &World) -> UiTree2d {
        let title = match world.active_screen {
        MenuScreenKind::Shop => "[b][color=#FFD166]青溪商铺 · Village Shop[/color][/b]",
        MenuScreenKind::Crafting => "[b][color=#FFD166]工坊合成 · Crafting[/color][/b]",
        MenuScreenKind::Cooking => "[b][color=#FFD166]农舍灶台 · Kitchen Cooking[/color][/b]",
        MenuScreenKind::FestivalFair => "[b][color=#FFD166]月华灯会 · Moon Fair Grange Judge[/color][/b]",
        MenuScreenKind::WorldMap => "[b][color=#FFD166]风栖全境 · World Map (7 Zones)[/color][/b]",
        MenuScreenKind::PastureBoard => "[b][color=#FFD166]翠竹牧场 · Livestock & Artisan Board[/color][/b]",
        _ => "[b][color=#FFD166]村落委托 · Quest Log[/color][/b]",
    };

    let rows: Vec<String> = match world.active_screen {
        MenuScreenKind::Shop => world
            .shop_catalog
            .iter()
            .map(|o| format!("{}  —  [color=#FFD166]{}g[/color]", o.item_id, o.buy_price))
            .collect(),
        MenuScreenKind::Crafting => world
            .crafting_book
            .recipes()
            .map(|r| {
                let req = r
                    .ingredients
                    .iter()
                    .map(|ing| format!("{}x{}", ing.count, ing.item_id))
                    .collect::<Vec<_>>()
                    .join(", ");
                format!("{} ({}) -> {}x{}", r.id, req, r.output_count, r.output_id)
            })
            .collect(),
        MenuScreenKind::Cooking => world
            .cooking_book
            .recipes()
            .map(|r| {
                format!(
                    "{} · +{} Stam [color=#66E0A3]Buff[/color]",
                    r.name, r.stamina_restore
                )
            })
            .collect(),
        MenuScreenKind::FestivalFair => {
            let summary = if let Some(j) = &world.festivals.last_judgment {
                format!(
                    "Last Score: {} pts | Rank: [color=#FFD166]{:?}[/color] | Stars: {}",
                    j.total_score, j.rank, world.festivals.star_tokens
                )
            } else {
                "Auto-fill 9 Display Slots (Crop/Dairy/Artisan/Fish/Mine/Cook)".to_string()
            };
            vec![
                "Judge 9-Slot Moon Harvest Grange Fair (+Up to 1000g)".to_string(),
                summary,
            ]
        }
        MenuScreenKind::WorldMap => [
            ("farm", "1. Windrest Farm (Homestead)"),
            ("cottage", "2. Cozy Cottage (Bed & Hearth)"),
            ("qingxi_town", "3. Qingxi Town Plaza"),
            ("shop_interior", "4. General Store"),
            ("spirit_cave", "5. Spirit Cave Mine"),
            ("bamboo_pasture", "6. Bamboo Pasture & Artisan"),
            ("moon_festival", "7. Moon Festival Grounds"),
        ]
        .iter()
        .map(|(id, label)| {
            if *id == world.current_map {
                format!("[color=#66E0A3]* {label} [HERE][/color]")
            } else {
                (*label).to_string()
            }
        })
        .collect(),
        MenuScreenKind::PastureBoard => {
            let fed = world.livestock.animals.iter().filter(|a| a.fed_today).count();
            let ready = world
                .livestock
                .animals
                .iter()
                .filter(|a| a.ready_produce.is_some())
                .count();
            let art_ready = world
                .workshop
                .stations
                .iter()
                .filter(|s| s.machine.ready)
                .count();
            vec![
                format!(
                    "Feed & Pet All Animals ({fed}/{} fed today, hearts boosted)",
                    world.livestock.animals.len()
                ),
                format!(
                    "Collect Pasture Produce ({ready} animal / {art_ready} artisan ready)"
                ),
            ]
        }
        _ => world
            .quests
            .entries
            .iter()
            .map(|q| {
                let st = if q.claimed {
                    "[color=#88D8FF]CLAIMED[/color]"
                } else if q.is_complete() {
                    "[color=#66E0A3]READY TO CLAIM[/color]"
                } else {
                    "[color=#FFE8A3]ACTIVE[/color]"
                };
                format!(
                    "{} ({}/{}) · +{}g  {}",
                    q.title, q.progress, q.goal_count, q.reward_gold, st
                )
            })
            .collect(),
    };

    let mut nodes = vec![ControlNode2d::new(
        "modal_header",
        ControlKind2d::Label {
            text: title.to_string(),
            align: TextAlign2d::Left,
            line_height: Some(30.0),
        },
    )
    .with_min_size(600.0, 34.0)
    .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin)];

    let mut btn_ids = Vec::new();
    for (idx, line) in rows.iter().take(7).enumerate() {
        let id = format!("modal_row_{idx}");
        btn_ids.push(id.clone());
        nodes.push(
            ControlNode2d::new(
                id,
                ControlKind2d::Button {
                    label: line.clone(),
                    action_id: format!("row_{idx}"),
                    disabled: false,
                },
            )
            .with_min_size(680.0, 44.0)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkBegin),
        );
    }

    nodes.push(
        ControlNode2d::new("modal_spacer", ControlKind2d::Spacer)
            .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ExpandFill),
    );
    let short_banner: String = world.last_banner.chars().take(34).collect();
    nodes.push(
        ControlNode2d::new(
            "modal_footer",
            ControlKind2d::Label {
                text: format!(
                    "[color=#C4CBD4]{short_banner} | Enter: OK | Esc: Back[/color]"
                ),
                align: TextAlign2d::Left,
                line_height: Some(22.0),
            },
        )
        .with_min_size(680.0, 26.0)
        .with_flags(SizeFlags2d::ExpandFill, SizeFlags2d::ShrinkEnd),
    );

    let root = modal_shell("modal_panel", 760.0, 476.0, 8.0, 0.65, nodes);
    let mut tree = UiTree2d::new(root, UiTheme2d::cozy_wood());
    tree.focused_id = btn_ids
        .get(world.menu_focus.selected)
        .or_else(|| btn_ids.first())
        .cloned();
    tree
}

pub fn render_commercial_overlays(
    gpu: &GpuDevice,
    view: &wgpu::TextureView,
    vector_pipeline: &Vector2dPipeline,
    dt: &mut DynamicTextRenderer,
    world: &World,
    viewport: [f32; 2],
) -> Result<(), String> {
    let mut polys: Vec<Polygon2d> = Vec::new();
    let mut lines: Vec<Line2d> = Vec::new();
    let mut quads = Vec::new();
    let vw = viewport[0].max(1.0);
    let vh = viewport[1].max(1.0);
    let wood_bg = [0.13, 0.09, 0.07, 0.94];
    let gold_border = [0.92, 0.74, 0.34, 0.98];
    let muted_border = [0.48, 0.39, 0.28, 0.85];

    // 1. Always-on subtle status strip in gameplay / modal modes (not on Title)
    if !matches!(world.active_screen, MenuScreenKind::Title | MenuScreenKind::SaveSlots) {
        let elder_hearts = world.friendships.hearts_of("elder");
        let done_q = world.quests.completed_count();
        let total_q = world.quests.entries.len();
        let strip_w = 560.0f32.min((vw - 28.0).max(200.0));
        polys.push(box_poly(
            14.0,
            62.0,
            14.0 + strip_w,
            96.0,
            [0.09, 0.08, 0.07, 0.78],
            gold_border,
            1.5,
        ));
        let buff_str = if world.buffs.active_buffs().is_empty() {
            String::new()
        } else {
            format!(" | [color=#66E0A3]Spd {:.2}x[/color]", world.buffs.speed_multiplier())
        };
        let status_txt = format!(
            "[b][color=#FFD166]{}g[/color][/b] | {:?} D{} | Heart {} | Q {}/{}{}",
            world.gold,
            world.clock.season,
            world.clock.day,
            elder_hearts,
            done_q,
            total_q,
            buff_str
        );
        push_text(
            gpu,
            dt,
            &mut quads,
            &status_txt,
            [24.0, 68.0],
            (strip_w - 16.0).max(160.0),
            24.0,
            world.elapsed,
            TextAlign2d::Left,
        );
    }

    match world.active_screen {
        MenuScreenKind::InGame | MenuScreenKind::Backpack => {}
        MenuScreenKind::Title => {
            let tree = build_title_ui_tree(world);
            let layout = tree.compute_layout([vw, vh]);
            let (ui_polys, ui_texts) = tree.build_draw_list(&layout);
            polys.extend(ui_polys);
            for td in ui_texts {
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &td.bbcode,
                    td.pos,
                    td.max_w,
                    td.line_h,
                    world.elapsed,
                    td.align,
                );
            }
        }
        MenuScreenKind::SaveSlots => {
            let tree = build_save_slots_ui_tree(world);
            let layout = tree.compute_layout([vw, vh]);
            let (ui_polys, ui_texts) = tree.build_draw_list(&layout);
            polys.extend(ui_polys);
            for td in ui_texts {
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &td.bbcode,
                    td.pos,
                    td.max_w,
                    td.line_h,
                    world.elapsed,
                    td.align,
                );
            }
        }
        MenuScreenKind::Fishing => {
            // World-to-screen fishing line + ripple ring + crimson-white bobber
            let px_sx = (world.player_x - world.cam_x) / 20.0 * vw;
            let px_sy = (world.player_foot_y - 0.65 - world.cam_y) / 11.25 * vh;
            let bx_sx = (world.fishing.bobber_pos[0] - world.cam_x) / 20.0 * vw;
            let by_sy = (world.fishing.bobber_pos[1] - world.cam_y) / 11.25 * vh;
            lines.push(Line2d {
                points: vec![[px_sx, px_sy], [bx_sx, by_sy]],
                width: 2.2,
                color_start: [0.92, 0.90, 0.80, 0.92],
                color_end: [0.85, 0.95, 1.0, 0.92],
                closed: false,
            });
            polys.push(box_poly(
                bx_sx - 18.0,
                by_sy - 7.0,
                bx_sx + 18.0,
                by_sy + 11.0,
                [0.45, 0.80, 0.98, 0.25],
                [0.85, 0.96, 1.0, 0.72],
                1.5,
            ));
            polys.push(box_poly(
                bx_sx - 6.0,
                by_sy - 7.0,
                bx_sx + 6.0,
                by_sy + 5.0,
                [0.94, 0.22, 0.22, 0.98],
                [1.0, 1.0, 1.0, 0.98],
                1.5,
            ));

            let panel_x1 = vw - 44.0;
            let panel_x0 = panel_x1 - 130.0;
            let track_x0 = panel_x0 + 20.0;
            let track_x1 = track_x0 + 46.0;
            let track_y0 = 165.0;
            let track_y1 = (vh - 205.0).max(track_y0 + 180.0);
            let track_h = track_y1 - track_y0;
            polys.push(box_poly(panel_x0, 132.0, panel_x1, track_y1 + 33.0, wood_bg, gold_border, 2.5));
            polys.push(box_poly(
                track_x0,
                track_y0,
                track_x1,
                track_y1,
                [0.09, 0.24, 0.36, 0.96],
                [0.45, 0.72, 0.90, 0.95],
                1.5,
            ));

            let bar_bot = track_y1 - world.fishing.bar_pos * track_h;
            let bar_top = (bar_bot - world.fishing.bar_height * track_h).max(track_y0);
            polys.push(box_poly(
                track_x0 + 4.0,
                bar_top,
                track_x1 - 4.0,
                bar_bot,
                [0.34, 0.86, 0.44, 0.88],
                [0.86, 1.0, 0.78, 0.98],
                1.5,
            ));

            let fy = track_y1 - world.fishing.fish_pos * track_h;
            polys.push(Polygon2d {
                points: vec![
                    [track_x0 + 23.0, fy - 11.0],
                    [track_x1 - 6.0, fy],
                    [track_x0 + 23.0, fy + 11.0],
                    [track_x0 + 6.0, fy],
                ],
                fill_color: [1.0, 0.82, 0.24, 0.98],
                outline_width: 1.5,
                outline_color: [0.22, 0.14, 0.05, 0.98],
            });

            let px0 = track_x1 + 18.0;
            let px1 = px0 + 24.0;
            polys.push(box_poly(px0, track_y0, px1, track_y1, [0.10, 0.12, 0.15, 0.95], muted_border, 1.0));
            let fill_top = track_y1 - world.fishing.progress.clamp(0.0, 1.0) * track_h;
            if fill_top < track_y1 - 1.0 {
                polys.push(box_poly(
                    px0 + 2.0,
                    fill_top,
                    px1 - 2.0,
                    track_y1,
                    [0.36, 0.90, 0.48, 0.98],
                    [0.36, 0.90, 0.48, 0.98],
                    0.0,
                ));
            }

            let msg = match world.fishing.phase {
                FishingPhase::Casting => "[b][color=#88D8FF]抛竿中 · Casting...[/color][/b]",
                FishingPhase::WaitingBite => "[b][color=#FFE8A3]静候鱼讯 · Waiting for bite...[/color][/b]",
                FishingPhase::BiteAlert => "[b][color=#FFCC44]! 上钩了 ! Press F / Hold SPACE[/color][/b]",
                FishingPhase::Reeling => "[b][color=#66E0A3]拉竿中 · Keep fish inside bar![/color][/b]",
                FishingPhase::Caught => "[b][color=#FFD166]大丰收 · Fish Caught![/color][/b]",
                FishingPhase::Escaped => "[b][color=#FF8866]脱钩了 · Fish Escaped[/color][/b]",
                FishingPhase::Idle => "",
            };
            if !msg.is_empty() {
                let banner_x0 = (vw - 520.0) * 0.5;
                let banner_x1 = banner_x0 + 520.0;
                polys.push(box_poly(banner_x0, 82.0, banner_x1, 126.0, wood_bg, gold_border, 2.0));
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &format!("{msg} ({})", world.fishing.fish_id),
                    [banner_x0 + 22.0, 92.0],
                    480.0,
                    26.0,
                    world.elapsed,
                    TextAlign2d::Left,
                );
            }
        }
        MenuScreenKind::Shop
        | MenuScreenKind::Crafting
        | MenuScreenKind::QuestLog
        | MenuScreenKind::Cooking
        | MenuScreenKind::FestivalFair
        | MenuScreenKind::WorldMap
        | MenuScreenKind::PastureBoard => {
            let tree = build_modal_list_ui_tree(world);
            let layout = tree.compute_layout([vw, vh]);
            let (ui_polys, ui_texts) = tree.build_draw_list(&layout);
            polys.extend(ui_polys);
            for td in ui_texts {
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &td.bbcode,
                    td.pos,
                    td.max_w,
                    td.line_h,
                    world.elapsed,
                    td.align,
                );
            }
        }
    }

    if !polys.is_empty() || !lines.is_empty() {
        vector_pipeline.render(gpu, view, [0.0, 0.0, vw, vh], &lines, &polys, &[]);
    }
    if !quads.is_empty() {
        dt.set_ortho_camera(gpu, 0.0, vw, vh, 0.0);
        dt.render(gpu, view, &quads);
    }
    Ok(())
}
