//! Commercial in-game HUD, Title Screen, Save Slots, Fishing tension bar,
//! Shop / Crafting / QuestLog overlays rendered via `Vector2dPipeline` + `DynamicTextRenderer`.

use agp::gameplay2d::{layout_rich_text, parse_bbcode, FishingPhase, MenuScreenKind};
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
) {
    let spans = parse_bbcode(bbcode, [0.96, 0.96, 0.98, 1.0], 180.0);
    let layout = layout_rich_text(&spans, pos, max_w, line_h, elapsed, |ch| dt.measure_char(ch));
    let style = RichTextRenderStyle::default();
    quads.extend(dt.build_rich_quads(gpu, &layout, &style));
}

pub fn render_commercial_overlays(
    gpu: &GpuDevice,
    view: &wgpu::TextureView,
    vector_pipeline: &Vector2dPipeline,
    dt: &mut DynamicTextRenderer,
    world: &World,
) -> Result<(), String> {
    let mut polys: Vec<Polygon2d> = Vec::new();
    let mut lines: Vec<Line2d> = Vec::new();
    let mut quads = Vec::new();
    let wood_bg = [0.13, 0.09, 0.07, 0.94];
    let card_bg = [0.19, 0.14, 0.11, 0.95];
    let gold_border = [0.92, 0.74, 0.34, 0.98];
    let muted_border = [0.48, 0.39, 0.28, 0.85];
    let focus_fill = [0.34, 0.25, 0.14, 0.96];

    // 1. Always-on subtle status strip in gameplay / modal modes (not on Title)
    if !matches!(world.active_screen, MenuScreenKind::Title | MenuScreenKind::SaveSlots) {
        let elder_hearts = world.friendships.hearts_of("elder");
        let done_q = world.quests.completed_count();
        let total_q = world.quests.entries.len();
        polys.push(box_poly(14.0, 62.0, 495.0, 96.0, [0.09, 0.08, 0.07, 0.78], gold_border, 1.5));
        let strip = format!(
            "[color=#FFE8A3]Day {} {:?}[/color] | [color=#FF7799]Elder {}/10[/color] | [color=#88D8FF]Quests {}/{}[/color]",
            world.clock.day, world.clock.season, elder_hearts, done_q, total_q
        );
        push_text(gpu, dt, &mut quads, &strip, [24.0, 68.0], 465.0, 24.0, world.elapsed);
    }

    match world.active_screen {
        MenuScreenKind::InGame | MenuScreenKind::Backpack => {}
        MenuScreenKind::Title => {
            polys.push(box_poly(0.0, 0.0, 1280.0, 720.0, [0.05, 0.07, 0.11, 0.76], [0.0; 4], 0.0));
            polys.push(box_poly(330.0, 110.0, 950.0, 600.0, wood_bg, gold_border, 3.0));
            push_text(
                gpu,
                dt,
                &mut quads,
                "[b][color=#FFD166]风栖桃源 · WindRest Haven[/color][/b]\n[color=#B8D4E8]AGE 2D + AutoLang Single-PCK Edition[/color]",
                [395.0, 145.0],
                500.0,
                34.0,
                world.elapsed,
            );
            let options = [
                "开始游玩 · Start Game",
                "存档管理 · Save Slots (1–3)",
                "切换语言 · Switch Locale",
                "退出桌面 · Exit",
            ];
            for (idx, label) in options.iter().enumerate() {
                let y0 = 265.0 + idx as f32 * 68.0;
                let focused = world.menu_focus.selected == idx;
                polys.push(box_poly(
                    395.0,
                    y0,
                    885.0,
                    y0 + 52.0,
                    if focused { focus_fill } else { card_bg },
                    if focused { gold_border } else { muted_border },
                    if focused { 2.5 } else { 1.5 },
                ));
                let prefix = if focused { "[color=#FFD166]▶[/color] " } else { "   " };
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &format!("{prefix}{label}"),
                    [420.0, y0 + 13.0],
                    440.0,
                    26.0,
                    world.elapsed,
                );
            }
            push_text(
                gpu,
                dt,
                &mut quads,
                "[color=#C4CBD4]Up/Down: Focus  |  Enter: Confirm  |  Esc: Menu[/color]",
                [385.0, 558.0],
                530.0,
                22.0,
                world.elapsed,
            );
        }
        MenuScreenKind::SaveSlots => {
            polys.push(box_poly(0.0, 0.0, 1280.0, 720.0, [0.05, 0.07, 0.11, 0.78], [0.0; 4], 0.0));
            polys.push(box_poly(270.0, 115.0, 1010.0, 590.0, wood_bg, gold_border, 3.0));
            push_text(
                gpu,
                dt,
                &mut quads,
                "[b][color=#FFD166]存档槽位 · Save Slots[/color][/b]",
                [310.0, 145.0],
                480.0,
                30.0,
                world.elapsed,
            );
            for idx in 0..3usize {
                let y0 = 210.0 + idx as f32 * 96.0;
                let focused = world.menu_focus.selected == idx;
                polys.push(box_poly(
                    310.0,
                    y0,
                    970.0,
                    y0 + 76.0,
                    if focused { focus_fill } else { card_bg },
                    if focused { gold_border } else { muted_border },
                    if focused { 2.5 } else { 1.5 },
                ));
                let summary = world
                    .save_slots
                    .get(idx)
                    .map(|s| s.label.as_str())
                    .unwrap_or("Empty Slot");
                let tag = if focused { "[color=#FFD166]▶[/color] " } else { "   " };
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &format!("{tag}{summary}"),
                    [332.0, y0 + 23.0],
                    610.0,
                    26.0,
                    world.elapsed,
                );
            }
            push_text(
                gpu,
                dt,
                &mut quads,
                "[color=#C4CBD4]Enter: Load existing slot or Save to empty slot  ·  Esc: Back[/color]",
                [310.0, 535.0],
                650.0,
                22.0,
                world.elapsed,
            );
        }
        MenuScreenKind::Fishing => {
            // World-to-screen fishing line + ripple ring + crimson-white bobber
            let px_sx = (world.player_x - world.cam_x) / 20.0 * 1280.0;
            let px_sy = (world.player_foot_y - 0.65 - world.cam_y) / 11.25 * 720.0;
            let bx_sx = (world.fishing.bobber_pos[0] - world.cam_x) / 20.0 * 1280.0;
            let by_sy = (world.fishing.bobber_pos[1] - world.cam_y) / 11.25 * 720.0;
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

            let track_x0 = 1126.0;
            let track_x1 = 1172.0;
            let track_y0 = 165.0;
            let track_y1 = 515.0;
            let track_h = track_y1 - track_y0;
            polys.push(box_poly(1106.0, 132.0, 1236.0, 548.0, wood_bg, gold_border, 2.5));
            polys.push(box_poly(
                track_x0,
                track_y0,
                track_x1,
                track_y1,
                [0.09, 0.24, 0.36, 0.96],
                [0.45, 0.72, 0.90, 0.95],
                1.5,
            ));

            // Green catch bar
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

            // Golden fish marker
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

            // Progress gauge bar
            let px0 = 1190.0;
            let px1 = 1214.0;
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
                polys.push(box_poly(380.0, 82.0, 900.0, 126.0, wood_bg, gold_border, 2.0));
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &format!("{msg} ({})", world.fishing.fish_id),
                    [402.0, 92.0],
                    480.0,
                    26.0,
                    world.elapsed,
                );
            }
        }
        MenuScreenKind::Shop | MenuScreenKind::Crafting | MenuScreenKind::QuestLog => {
            polys.push(box_poly(0.0, 0.0, 1280.0, 720.0, [0.05, 0.07, 0.11, 0.65], [0.0; 4], 0.0));
            polys.push(box_poly(250.0, 110.0, 1030.0, 585.0, wood_bg, gold_border, 3.0));
            let title = match world.active_screen {
                MenuScreenKind::Shop => "[b][color=#FFD166]青溪商铺 · Village Shop[/color][/b]",
                MenuScreenKind::Crafting => "[b][color=#FFD166]工坊合成 · Crafting[/color][/b]",
                _ => "[b][color=#FFD166]村落委托 · Quest Log[/color][/b]",
            };
            push_text(gpu, dt, &mut quads, title, [290.0, 138.0], 500.0, 30.0, world.elapsed);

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

            for (idx, line) in rows.iter().take(5).enumerate() {
                let y0 = 195.0 + idx as f32 * 64.0;
                let focused = world.menu_focus.selected == idx;
                polys.push(box_poly(
                    290.0,
                    y0,
                    990.0,
                    y0 + 52.0,
                    if focused { focus_fill } else { card_bg },
                    if focused { gold_border } else { muted_border },
                    if focused { 2.5 } else { 1.5 },
                ));
                let tag = if focused { "[color=#FFD166]▶[/color] " } else { "   " };
                push_text(
                    gpu,
                    dt,
                    &mut quads,
                    &format!("{tag}{line}"),
                    [312.0, y0 + 14.0],
                    650.0,
                    24.0,
                    world.elapsed,
                );
            }
            push_text(
                gpu,
                dt,
                &mut quads,
                &format!("[color=#C4CBD4]{}  |  Enter: Confirm  |  Esc: Close[/color]", world.last_banner),
                [290.0, 540.0],
                715.0,
                22.0,
                world.elapsed,
            );
        }
    }

    if !polys.is_empty() || !lines.is_empty() {
        vector_pipeline.render(gpu, view, [0.0, 0.0, 1280.0, 720.0], &lines, &polys, &[]);
    }
    if !quads.is_empty() {
        dt.set_ortho_camera(gpu, 0.0, 1280.0, 720.0, 0.0);
        dt.render(gpu, view, &quads);
    }
    Ok(())
}
