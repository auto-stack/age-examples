//! PLAN-021 综合示例验收（054 v2 / `autographics.node-ui-mixed-regions/2`）：
//! 离屏 GPU 确定性单实例。覆盖：metadata 装配（非默认名、4 个活区域边界）、
//! UI 按钮→Auto→2D/3D 像素、两区域点击回传与互斥、两个同定义组件实例隔离、
//! 显式 step=N Tick、条件卸载/重挂（区域级，另一实例保持）、resize 路由、
//! 坏身份/schema 具名拒绝。全部经交付公共 API，无私有钩子、无 Rust 业务。
//!
//! Run: AG021_APP=<showcases/ui-2d-3d> cargo test --test mixed_regions_contract -- --test-threads=1
use agp::core::composition::Rect;
use agp::renderer::GpuDevice;
use autographics_auto_driver::node_mixed::RegionState;
use autographics_auto_driver::node_mixed_regions::MixedRegionsUiApp;
use autographics_auto_driver::node_mixed_regions_host::MixedRegionsHost;

const LOGICAL: [f32; 2] = [480.0, 560.0];
const ROOT: &str = "Showcase";
const REG2: &str = "Showcase#layer2d";
const REG3: &str = "Showcase#layer3d";
const DIAL_A: &str = "Showcase/pair/a#dial";
const DIAL_B: &str = "Showcase/pair/b#dial";

fn products() -> (String, String) {
    let root = std::env::var("AG021_APP").expect("AG021_APP must point at showcases/ui-2d-3d");
    let ui = std::fs::read_to_string(format!("{root}/generated/mixed-regions/ui.json"))
        .expect("ui.json");
    let world = std::fs::read_to_string(format!("{root}/generated/mixed-regions/world.at"))
        .expect("world.at");
    (ui, world)
}

fn host_with(ui: &str, world: &str) -> MixedRegionsHost {
    let gpu = GpuDevice::new().expect("gpu");
    let app = MixedRegionsUiApp::new(ui, world, "plan021-contract").expect("v2 app");
    MixedRegionsHost::new(gpu, app, LOGICAL, None).expect("v2 host")
}

fn host() -> MixedRegionsHost {
    let (ui, world) = products();
    host_with(&ui, &world)
}

fn center(r: Rect) -> [f32; 2] {
    [r.x + r.w / 2.0, r.y + r.h / 2.0]
}

fn settle(h: &mut MixedRegionsHost, n: usize) {
    for _ in 0..n {
        h.frame(None).expect("frame");
    }
}

fn click_region(h: &mut MixedRegionsHost, key: &str) {
    let r = h.widget_bounds(key).unwrap_or_else(|| panic!("bounds {key}"));
    h.pointer_pressed(center(r)).expect("press");
    h.pointer_released();
    settle(h, 3);
}

fn click_widget(h: &mut MixedRegionsHost, key: &str) {
    let r = h.widget_bounds(key).unwrap_or_else(|| panic!("bounds {key}"));
    h.pointer_pressed(center(r)).expect("press");
    h.pointer_released();
    settle(h, 3);
}

fn root_texts(h: &mut MixedRegionsHost) -> Vec<String> {
    h.app().ui.texts(0).to_vec()
}

fn instance_texts(h: &mut MixedRegionsHost, path: &str) -> Vec<String> {
    let row = h.app().ui.instance_index(path).unwrap_or_else(|| panic!("row {path}"));
    h.app().ui.texts(row).to_vec()
}

fn ui_px(h: &mut MixedRegionsHost, key: &str, local: [f32; 2]) -> [u8; 4] {
    let b = h.widget_bounds(key).unwrap_or_else(|| panic!("bounds {key}"));
    h.rt.probe_pixel(h.ui, [b.x + local[0], b.y + local[1]])
        .unwrap_or_else(|| panic!("pixel {key}"))
}

fn red(q: [u8; 4]) -> bool {
    u16::from(q[0]) > 150 && u16::from(q[0]) > u16::from(q[1]) + 50
}
fn green(q: [u8; 4]) -> bool {
    u16::from(q[1]) > 40 && u16::from(q[1]) > u16::from(q[0]) + 15 && u16::from(q[1]) > u16::from(q[2]) + 15
}
fn blue(q: [u8; 4]) -> bool {
    u16::from(q[2]) > 150 && u16::from(q[2]) > u16::from(q[0]) + 50
}

fn state<'a>(st: &'a [RegionState], path: &str, region: &str) -> &'a RegionState {
    st.iter()
        .find(|s| s.path == path && s.name == region)
        .unwrap_or_else(|| panic!("state {path}#{region}"))
}

fn quad_x(s: &RegionState, elem: &str) -> f32 {
    s.elems
        .iter()
        .find_map(|e| match e {
            autographics_auto_driver::node_mixed::SceneElemState::Quad { name, x, .. } if name == elem => Some(*x),
            _ => None,
        })
        .unwrap_or_else(|| panic!("quad {elem}"))
}

fn circle_x(s: &RegionState) -> f32 {
    s.elems
        .iter()
        .find_map(|e| match e {
            autographics_auto_driver::node_mixed::SceneElemState::Circle { name, x, .. } if name == "orbit" => Some(*x),
            _ => None,
        })
        .unwrap_or_else(|| panic!("circle orbit"))
}

fn cyl_tx(s: &RegionState, elem: &str) -> f32 {
    s.elems
        .iter()
        .find_map(|e| match e {
            autographics_auto_driver::node_mixed::SceneElemState::Cylinder { name, tx, .. } if name == elem => Some(*tx),
            _ => None,
        })
        .unwrap_or_else(|| panic!("cylinder {elem}"))
}

#[test]
fn assembly_is_metadata_driven_and_at_the_live_region_cap() {
    let mut h = host();
    settle(&mut h, 4);
    let mut keys = h.active_keys();
    keys.sort();
    assert_eq!(
        keys,
        vec![REG2.to_string(), REG3.to_string(), DIAL_A.to_string(), DIAL_B.to_string()],
        "active region keys come from the artifact (no fixed sample names)"
    );
    assert_eq!(h.active_count(), 4, "app-wide live region cap boundary (<=4)");
    assert!(h.mount_rejected.is_empty(), "no over-cap region in this app");
    for k in [REG2, REG3, DIAL_A, DIAL_B] {
        assert!(h.widget_bounds(k).is_some(), "real layout bounds for {k}");
        assert!(h.region_epoch(k).is_some(), "mount epoch registered for {k}");
    }
    let texts = root_texts(&mut h);
    assert_eq!(texts.first().map(String::as_str), Some("0"));
    assert_eq!(texts.get(1).map(String::as_str), Some("0"));
    // 同定义两实例初始状态各自来自参数。
    assert_eq!(instance_texts(&mut h, "Showcase/pair/a").get(1).map(String::as_str), Some("0"));
    assert_eq!(instance_texts(&mut h, "Showcase/pair/b").get(1).map(String::as_str), Some("10"));
}

#[test]
fn ui_button_drives_text_and_both_root_regions() {
    let mut h = host();
    settle(&mut h, 4);
    click_widget(&mut h, "Showcase#inc");
    assert_eq!(root_texts(&mut h).first().map(String::as_str), Some("1"));
    let st = h.app().scene_state();
    assert_eq!(quad_x(state(&st, ROOT, "layer2d"), "mover"), 8.0);
    assert_eq!(cyl_tx(state(&st, ROOT, "layer3d"), "spin"), 2.0);
    assert!(red(ui_px(&mut h, REG2, [20.0, 32.0])), "2D quad red at x=8");
    assert!(!red(ui_px(&mut h, REG2, [2.0, 32.0])), "old site clear");
    assert!(green(ui_px(&mut h, REG3, [80.0 + 27.0, 45.0])), "3D spin green at tx=2");
    click_widget(&mut h, "Showcase#inc");
    assert_eq!(root_texts(&mut h).first().map(String::as_str), Some("2"));
    let st = h.app().scene_state();
    assert_eq!(quad_x(state(&st, ROOT, "layer2d"), "mover"), 16.0);
    assert_eq!(cyl_tx(state(&st, ROOT, "layer3d"), "spin"), 4.0);
    assert!(red(ui_px(&mut h, REG2, [28.0, 32.0])), "2D quad red at x=16");
    assert!(green(ui_px(&mut h, REG3, [80.0 + 54.0, 45.0])), "3D spin at projected tx=4");
}

#[test]
fn region_inputs_feed_ui_without_reaching_the_button() {
    let mut h = host();
    settle(&mut h, 4);
    click_region(&mut h, REG2);
    assert_eq!(root_texts(&mut h).get(1).map(String::as_str), Some("1"), "reg2 -> clicks");
    assert_eq!(root_texts(&mut h).first().map(String::as_str), Some("0"), "no leak to count");
    let st = h.app().scene_state();
    assert_eq!(quad_x(state(&st, ROOT, "layer2d"), "mover"), 4.0);
    click_region(&mut h, REG3);
    assert_eq!(root_texts(&mut h).get(1).map(String::as_str), Some("2"), "reg3 -> clicks");
    assert_eq!(root_texts(&mut h).first().map(String::as_str), Some("0"));
    assert_eq!(cyl_tx(state(&h.app().scene_state(), ROOT, "layer3d"), "spin"), 1.0);
}

#[test]
fn same_def_component_instances_are_isolated() {
    let mut h = host();
    settle(&mut h, 4);
    click_region(&mut h, DIAL_A);
    click_region(&mut h, DIAL_A);
    click_region(&mut h, DIAL_B);
    let a = instance_texts(&mut h, "Showcase/pair/a");
    let b = instance_texts(&mut h, "Showcase/pair/b");
    assert_eq!(a.get(1).map(String::as_str), Some("2"), "a: start 0 + 2 picks");
    assert_eq!(b.get(1).map(String::as_str), Some("11"), "b: start 10 + 1 pick, no leak");
    let st = h.app().scene_state();
    assert_eq!(quad_x(state(&st, "Showcase/pair/a", "dial"), "needle"), 2.0);
    assert_eq!(quad_x(state(&st, "Showcase/pair/b", "dial"), "needle"), 11.0);
    // 像素分开：a 的红块已到 x=2..18，b 在 11..27（各自区域局部坐标）。
    assert!(red(ui_px(&mut h, DIAL_A, [10.0, 38.0])));
    assert!(red(ui_px(&mut h, DIAL_B, [19.0, 38.0])));
}

#[test]
fn explicit_steps_advance_once_and_redraw_never_ticks() {
    let mut h = host();
    settle(&mut h, 4);
    let before = h.app().ui.callbacks;
    for _ in 0..10 {
        h.step(1.0 / 60.0).expect("step");
    }
    let mid = h.app().ui.callbacks;
    for _ in 0..10 {
        h.step(1.0 / 60.0).expect("step");
    }
    let after = h.app().ui.callbacks;
    assert_eq!(mid - before, after - mid, "constant per-step session cost");
    assert!(after > before, "steps reach the session");
    let st = h.app().scene_state();
    assert_eq!(circle_x(state(&st, ROOT, "layer2d")), 20.0, "20 steps -> 20 ticks (orbit x)");
    // 纯重绘不代 Tick：10 帧零 dispatch、状态不再推进。
    for _ in 0..10 {
        let r = h.frame(None).expect("idle frame");
        assert_eq!(r.dispatched, 0);
    }
    assert_eq!(h.app().ui.callbacks, after, "redraw must not tick");
    assert_eq!(circle_x(state(&h.app().scene_state(), ROOT, "layer2d")), 20.0);
}

#[test]
fn conditional_unmount_releases_one_region_and_keeps_the_other() {
    let mut h = host();
    settle(&mut h, 4);
    // 先给 a 建立独立状态。
    click_region(&mut h, DIAL_A);
    click_region(&mut h, DIAL_A);
    let old_epoch = h.region_epoch(DIAL_A).expect("a epoch");
    let slots_before = h.rt.live_target_slots();
    let bytes_before = h.rt.owned_target_bytes();
    // 条件隐藏：撤呈现（portal+view+surface 释放；实例状态保留）。
    click_widget(&mut h, "Showcase/pair#toggle");
    settle(&mut h, 2);
    let keys = h.active_keys();
    assert!(!keys.iter().any(|k| k == DIAL_A), "a region unmounted");
    assert!(keys.iter().any(|k| k == DIAL_B), "b region continues");
    assert!(keys.iter().any(|k| k == REG2) && keys.iter().any(|k| k == REG3));
    assert!(h.region_epoch(DIAL_A).is_none());
    assert!(h.rt.live_target_slots() < slots_before, "released targets");
    assert!(h.rt.owned_target_bytes() < bytes_before, "released bytes");
    // 旧挂载代次事件在 drain 前具名拒绝，不派发。
    assert!(h.app().enqueue_region_click_at("Showcase/pair/a", "dial", old_epoch));
    let r = h.frame(None).expect("drain while hidden");
    assert_eq!(r.stale_rejected, 1, "old epoch named-rejected");
    assert_eq!(r.dispatched, 0, "stale event must not dispatch");
    // 状态跨挂卸保留。
    assert_eq!(instance_texts(&mut h, "Showcase/pair/a").get(1).map(String::as_str), Some("2"));
    // 重挂 = 新代次；状态保留；新代次点击生效。
    click_widget(&mut h, "Showcase/pair#toggle");
    settle(&mut h, 2);
    let new_epoch = h.region_epoch(DIAL_A).expect("remounted");
    assert_ne!(new_epoch, old_epoch, "remount is a new mount generation");
    assert_eq!(instance_texts(&mut h, "Showcase/pair/a").get(1).map(String::as_str), Some("2"));
    click_region(&mut h, DIAL_A);
    assert_eq!(instance_texts(&mut h, "Showcase/pair/a").get(1).map(String::as_str), Some("3"));
}

#[test]
fn resize_keeps_real_layout_and_routing() {
    let mut h = host();
    settle(&mut h, 4);
    h.resize([640.0, 640.0]).expect("resize");
    settle(&mut h, 4);
    assert_eq!(h.logical(), [640.0, 640.0]);
    let keys = h.active_keys();
    assert_eq!(keys.len(), 4, "all four regions stay active across resize");
    click_region(&mut h, REG2);
    assert_eq!(root_texts(&mut h).get(1).map(String::as_str), Some("1"));
    click_widget(&mut h, "Showcase#inc");
    assert_eq!(root_texts(&mut h).first().map(String::as_str), Some("1"));
}

#[test]
fn damaged_products_are_named_and_repair_restores() {
    let (ui, world) = products();
    let tampered = format!("{world}\n// tamper\n");
    let err = match MixedRegionsUiApp::new(&ui, &tampered, "damaged") {
        Ok(_) => panic!("tampered world must be refused"),
        Err(e) => e,
    };
    assert!(err.contains("identity") || err.contains("sha"), "named refusal: {err}");
    MixedRegionsUiApp::new(&ui, &world, "restored").expect("exact restore must run");
    let drifted = ui.replace(
        "autographics.node-ui-mixed-regions/2",
        "autographics.node-ui-mixed-regions/3",
    );
    let err = match MixedRegionsUiApp::new(&drifted, &world, "drifted") {
        Ok(_) => panic!("schema drift must be refused"),
        Err(e) => e,
    };
    assert!(err.contains("schema"), "named refusal: {err}");
}
