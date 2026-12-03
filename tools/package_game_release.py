#!/usr/bin/env python3
"""PLAN-028 Windows portable binary release package builder.

Distinct artifact class from games/*/tools/package_game{2d,3d}.py: those ship
a SOURCE-rebuild closure (engine sources, needs Rust); this tool ships the
actually playable Windows x64 release candidate per the UI072 frozen build
contract — the age-game-player runtime copied under the product name, its
versioned player.json launch description, the complete sha-addressed content
closure (scene + scripts + assets), the non-system runtime DLLs per the real
PE import table (VCRUNTIME140.dll), licenses/notices, a Chinese README and a
release-manifest.json carrying full build/content identity. The staged tree
is zipped checkout-stable (fixed timestamps, sorted order).

Usage:
  python tools/package_game_release.py --game platformer-2d --player <age-game-player.exe> \
      --out <plan-artifacts scope> [--vcruntime-dir C:/Windows/System32]
Outputs (under <out>/packages/):
  platformer-{2d|3d}-windows-x64-<build-id>.zip   (extracts to Platformer{2D|3D}/)
  package-receipt-<game>.json                     (zip path/sha/size + build id)
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import shutil
import struct
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCHEMA = "ag-examples.game-release/1"
BUILD_DATE = "20261108"

# every import outside this set is a Windows system component / UCRT and is a
# documented platform prerequisite, never copied from the system directory
NON_SYSTEM_DLLS = {"VCRUNTIME140.dll"}

GAMES = {
    "platformer-2d": {
        "product": "Platformer2D",
        "profile": "components2d",
        "title": "Platformer 2D（平台跳跃）",
        "width": 1600,
        "height": 760,
        "objective": "收集全部 3 枚碎片开启大门，抵达终点即获胜",
        "controls": [
            "移动：← → 方向键或 A / D 键",
            "跳跃：空格键",
            "失败或获胜后的结算画面：按 Enter 开始新一局",
            "退出：Esc 键或点击窗口关闭按钮",
        ],
    },
    "platformer-3d": {
        "product": "Platformer3D",
        "profile": "components3d",
        "title": "Platformer 3D（立体平台）",
        "width": 1600,
        "height": 800,
        "objective": "收集全部 3 枚金币并抵达终点旗帜即获胜",
        "controls": [
            "移动：W / A / S / D 或方向键",
            "跳跃：空格键",
            "视角：按住鼠标左键拖动环绕视角，滚轮缩放",
            "失败或获胜后的结算画面：按 Enter 开始新一局",
            "退出：Esc 键或点击窗口关闭按钮",
        ],
    },
    "farming": {
        "product": "Farming",
        "profile": "topdown2d",
        "title": "国风种田首切片",
        "width": 960,
        "height": 720,
        "objective": "在两块农田间移动，使用种子播种、等待成熟并收获作物（支持 F5 存档 / F9 读档）",
        "controls": [
            "移动：W / A / S / D 或方向键",
            "交互（播种 / 收获）：空格键或 E 键",
            "存档 / 读档：F5 原子保存进度，F9 校验后恢复",
            "暂停 / 退出：P 键暂停，Esc 键或点击窗口关闭按钮退出",
        ],
    },
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def pe_imports(p: Path) -> list[str]:
    """Imported DLL names from the PE import directory (no third-party deps)."""
    d = p.read_bytes()
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    assert d[pe:pe + 4] == b"PE\0\0", "not a PE file"
    coff = pe + 4
    nsec = struct.unpack_from("<H", d, coff + 2)[0]
    opt_size = struct.unpack_from("<H", d, coff + 16)[0]
    opt = coff + 20
    magic = struct.unpack_from("<H", d, opt)[0]
    ddir = opt + (112 if magic == 0x20B else 96)
    imp_rva, _ = struct.unpack_from("<II", d, ddir + 8)
    sec0 = opt + opt_size
    secs = []
    for i in range(nsec):
        off = sec0 + 40 * i
        vsz, va, rsz, ra = struct.unpack_from("<IIII", d, off + 8)
        secs.append((va, vsz, ra, rsz))

    def r2o(rva: int) -> int:
        for va, vsz, ra, rsz in secs:
            if va <= rva < va + max(vsz, rsz):
                return ra + (rva - va)
        raise KeyError(hex(rva))

    dlls, o = [], r2o(imp_rva)
    while True:
        ent = struct.unpack_from("<IIIII", d, o)
        if ent[3] == 0:
            break
        no = r2o(ent[3])
        dlls.append(d[no:d.index(b"\0", no)].decode())
        o += 20
    return sorted(dlls)


def file_version(p: Path) -> str:
    size = ctypes.windll.version.GetFileVersionInfoSizeW(str(p), None)
    if not size:
        return "unknown"
    data = ctypes.create_string_buffer(size)
    if not ctypes.windll.version.GetFileVersionInfoW(str(p), 0, size, data):
        return "unknown"
    val = ctypes.c_void_p()
    n = ctypes.c_uint()
    if not ctypes.windll.version.VerQueryValueW(
        data, "\\VarFileInfo\\Translation", ctypes.byref(val), ctypes.byref(n)
    ):
        return "unknown"
    lang = ctypes.cast(val, ctypes.POINTER(ctypes.c_uint16 * 2)).contents
    key = f"\\StringFileInfo\\{lang[0]:04x}{lang[1]:04x}\\FileVersion"
    if not ctypes.windll.version.VerQueryValueW(
        data, key, ctypes.byref(val), ctypes.byref(n)
    ):
        return "unknown"
    return ctypes.wstring_at(val.value)


def write_text(p: Path, text: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))


def build_readme(game: str, spec: dict, tested_platform: str, ac_mode: bool = False, a2r_mode: bool = False) -> str:
    if a2r_mode:
        runtime_note = (
            "- 本包使用 A2R 编译生成的原生 x64 模块（data/a2r/world.a2rmod.dll）直接运行玩法，"
            "无 AutoVM / 解释器回退。"
        )
    elif ac_mode:
        runtime_note = (
            "- 本包使用原生 x64 AC 机器码模块（data/ac/world.acmod.dll）直接运行玩法，"
            "无 AutoVM / 解释器回退。"
        )
    else:
        runtime_note = "- 本包以独立玩家运行时（age-game-player）直接运行内容寻址玩法。"
    lines = [
        f"{spec['title']} — Windows x64 便携版",
        "=" * 46,
        "",
        "运行方法",
        "- 解压本 ZIP 到任意文件夹（路径可含中文或空格）。",
        f"- 双击 {spec['product']}.exe 即开始游戏：无需安装、无需联网，",
        "  也无需 Rust / Python 或任何开发工具。",
        runtime_note,
        "",
        f"玩法目标：{spec['objective']}",
        "",
        "操作说明",
        *[f"- {c}" for c in spec["controls"]],
        "",
        "系统需求（实测环境）",
        f"- {tested_platform}",
        "- 显卡需支持 Direct3D 12 / Vulkan / OpenGL（wgpu 运行时按可用后端加载）",
        "- 音频：需要默认音频输出设备；无可用设备时游戏会给出明确错误提示",
        "- 所需的 VC++ 运行库（VCRUNTIME140.dll）已随包附带，无须单独安装",
        "",
        "已知限制",
        "- 本候选仅在上述实测环境验证过，未实测的平台/显卡不做承诺。",
        "- 本包未做数字签名：首次运行时 Windows SmartScreen 可能提示，",
        "  选择“更多信息 → 仍要运行”即可。",
        "- 游戏日志写入用户目录 %APPDATA%\\" + game + r"（player-log.txt）；",
        "  安装目录保持只读也可运行。",
        "",
        "资源与许可",
        "- 第三方资源出处与许可见 THIRD-PARTY-NOTICES.txt 与 licenses/ 目录。",
        "- 本包为 AGE 两游戏发行候选（ag-examples PLAN-028）。",
        "",
    ]
    return "\n".join(lines)


def build_notices(game: str, assets_manifest: dict, bundled: list[dict], ac_mode: bool = False, a2r_mode: bool = False) -> str:
    lines = [
        "THIRD-PARTY NOTICES / 第三方组件与资源说明",
        "=" * 60,
        "",
        "本包包含的第三方内容及其许可如下；详细出处逐项见 licenses/ 目录",
        "（assets-manifest.json 为完整出处记录，<sha256>.LICENSE 为对应许可文本）。",
        "",
        "## 游戏资源（内容寻址 data/assets/<sha256>.<ext>）",
        "",
    ]
    for a in assets_manifest["assets"]:
        lines.append(f"- {a['name']} (sha256 {a['sha256'][:16]}…)")
        lines.append(f"  来源: {a['origin']}")
        lines.append(f"  许可: {a['license']}")
    lines += [
        "",
        "## 运行时组件",
        "",
    ]
    for d in bundled:
        if d["name"] == "VCRUNTIME140.dll":
            lines += [
                f"- {d['name']} 版本 {d['version']}（Microsoft Visual C++ Redistributable）",
                "  按 Microsoft Visual C++ 可再分发程序许可条款随应用再分发，",
                "  许可条款: https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files",
                "  版权所有 © Microsoft Corporation。",
            ]
    lines += [
        "",
        "## 游戏引擎",
        "",
        "- 本包可执行文件为 AGE standalone player（age-game-player），由",
        "  auto-ui experimental/autographics-auto-driver 按其交付构建合同编译；",
        "  随 ag-examples 仓库条款分发。游戏玩法为原 Auto 源"
        + ("编译的 A2R x64 模块（a2r.world/1），无 AutoVM 回退，无 Rust 玩法复写。"
           if a2r_mode else (
               "编译的原生 x64 AC 模块（ac.generated-world/1），无 AutoVM 回退，无 Rust 玩法复写。"
               if ac_mode else "（内容寻址脚本），无 Rust 玩法复写。"
           )),
        "",
        "## 完整性",
        "",
        f"- 本说明文件由 ag-examples PLAN-028 打包工具为 {game} 生成，",
        "  逐文件校验值见 release-manifest.json。",
        "",
    ]
    return "\n".join(lines)


def package_farming(args, spec: dict) -> int:
    assert args.a2r_modules is not None or args.ac_modules is not None, (
        "--game farming requires --a2r-modules or --ac-modules (zero AV fallback)"
    )
    game_dir = REPO / "games" / "farming"
    is_a2r = args.a2r_modules is not None
    backend = "a2r" if is_a2r else "ac"
    mod_src_root = args.a2r_modules if is_a2r else args.ac_modules
    bdate = args.build_date or "20261203"
    exe_bytes = args.player.read_bytes()
    exe_sha = sha256_bytes(exe_bytes)
    build_id = f"{bdate}-{backend}-{exe_sha[:8]}"

    stage = args.out / "packages" / "stage" / spec["product"]
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)

    # 1. Stage project source & MIT pixel atlas
    proj_dst = stage / "data" / "project"
    shutil.copytree(game_dir / "src", proj_dst / "src")
    shutil.copytree(game_dir / "assets", proj_dst / "assets")
    shutil.copy2(game_dir / "game.json", proj_dst / "game.json")

    # 2. Stage prebuilt A2R or AC modules (excluding any .rs/.pdb/target/)
    digest_dirs = [d for d in mod_src_root.iterdir() if d.is_dir() and (d / backend).is_dir()]
    assert len(digest_dirs) == 1, f"expected 1 {backend} digest dir under {mod_src_root}, got {digest_dirs}"
    digest_dir = digest_dirs[0]
    mod_dst = stage / "data" / backend / digest_dir.name / backend
    shutil.copytree(
        digest_dir / backend,
        mod_dst,
        ignore=shutil.ignore_patterns("target", "*.pdb", "*.rs", "*.d", "*.rlib"),
    )
    dll_metas = []
    allowed_dll_imports = {
        "kernel32.dll", "bcrypt.dll", "bcryptprimitives.dll",
        "ntdll.dll", "vcruntime140.dll", "vcruntime140_1.dll",
    }
    for dll in sorted(mod_dst.rglob("*.dll")):
        imp = pe_imports(dll)
        bad = [d for d in imp if not d.lower().startswith("api-ms-win-") and d.lower() not in allowed_dll_imports]
        assert not bad, f"unexpected imports in {dll.name}: {bad}"
        dll_metas.append({
            "path": dll.relative_to(stage).as_posix(),
            "sha256": sha256_file(dll),
            "bytes": dll.stat().st_size,
            "pe_imports": imp,
        })
    assert dll_metas, f"no {backend} DLLs staged under {mod_dst}"

    # 3. Runtime exe & PE import check
    imports = pe_imports(args.player)
    non_system = [d for d in imports if d in NON_SYSTEM_DLLS]
    other_non_system = [
        d for d in imports
        if d.lower() not in {x.lower() for x in NON_SYSTEM_DLLS}
        and not d.lower().startswith("api-ms-win-")
        and d.lower() not in {
            "advapi32.dll", "kernel32.dll", "shell32.dll", "user32.dll",
            "bcrypt.dll", "bcryptprimitives.dll", "combase.dll", "crypt32.dll",
            "dwmapi.dll", "gdi32.dll", "imm32.dll", "iphlpapi.dll", "ntdll.dll",
            "netapi32.dll", "ole32.dll", "oleaut32.dll", "opengl32.dll",
            "pdh.dll", "powrprof.dll", "psapi.dll", "secur32.dll",
            "uxtheme.dll", "ws2_32.dll",
        }
    ]
    assert not other_non_system, f"unexpected non-system imports: {other_non_system}"
    (stage / f"{spec['product']}.exe").write_bytes(exe_bytes)

    bundled = []
    for dll in non_system:
        src = args.vcruntime_dir / dll
        assert src.exists(), f"runtime dll {dll} not found in {args.vcruntime_dir}"
        shutil.copyfile(src, stage / dll)
        bundled.append({
            "name": dll,
            "sha256": sha256_file(stage / dll),
            "bytes": (stage / dll).stat().st_size,
            "version": file_version(stage / dll),
        })

    # 4. player.json (age-farming-player/1)
    player_json = {
        "schema": "age-farming-player/1",
        "game_id": "farming",
        "project": "data/project",
        "profile": spec["profile"],
        "display": {"title": spec["title"], "width": spec["width"], "height": spec["height"]},
        ("a2r_modules" if is_a2r else "ac_modules"): f"data/{backend}",
    }
    write_text(stage / "player.json", json.dumps(player_json, indent=2, ensure_ascii=False) + "\n")

    # 5. Licenses, README, notices
    licenses = stage / "licenses"
    licenses.mkdir(parents=True, exist_ok=True)
    write_text(licenses / "MIT-atlas.txt", "Self-authored deterministic pixel atlas (PLAN-029) under MIT license.\n")
    write_text(
        licenses / "VCRUNTIME140-redistribution.txt",
        "VCRUNTIME140.dll redistributed under Microsoft Visual C++ Redistributable terms.\n",
    )
    write_text(stage / "README-zh-CN.txt", build_readme("farming", spec, args.tested_platform, ac_mode=not is_a2r, a2r_mode=is_a2r))
    write_text(
        stage / "THIRD-PARTY-NOTICES.txt",
        f"THIRD-PARTY NOTICES ({spec['title']})\n"
        f"- assets/atlas.png: self-authored MIT pixel art (tools/make_atlas.py)\n"
        f"- VCRUNTIME140.dll: Microsoft Visual C++ Redistributable\n",
    )

    # 6. release-manifest.json
    files = [
        {"path": p.relative_to(stage).as_posix(), "bytes": p.stat().st_size, "sha256": sha256_file(p)}
        for p in sorted(stage.rglob("*"))
        if p.is_file() and p.name != "release-manifest.json"
    ]
    manifest = {
        "schema": SCHEMA,
        "package_kind": "windows-binary-portable",
        "game": "farming",
        "product_dir": spec["product"],
        "build_id": build_id,
        "zip_name": f"farming-windows-x64-{build_id}.zip",
        "execution_backend": backend,
        "modules": dll_metas,
        "player_runtime": {
            "binary": "age-farming-runner (release, x86_64-pc-windows-msvc)",
            "exe_sha256": exe_sha,
            "exe_bytes": len(exe_bytes),
            "source": args.player_source or "PLAN-029 age-farming-runner",
        },
        "pe_imports": imports,
        "bundled_runtime_dlls": bundled,
        "files": files,
    }
    write_text(stage / "release-manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")

    zdir = args.out / "packages"
    zpath = zdir / manifest["zip_name"]
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                arc = p.relative_to(stage.parent)
                zi = zipfile.ZipInfo(arc.as_posix(), (1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, p.read_bytes())
    receipt = {
        "game": "farming",
        "build_id": build_id,
        "zip": str(zpath),
        "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha256_file(zpath),
        "stage": str(stage),
        "manifest": str(stage / "release-manifest.json"),
        "files": len(files),
    }
    (zdir / "package-receipt-farming.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True, choices=sorted(GAMES))
    ap.add_argument("--player", required=True, type=Path, help="built age-game-player.exe")
    ap.add_argument("--out", required=True, type=Path, help="plan-artifacts scope root")
    ap.add_argument("--vcruntime-dir", type=Path, default=Path("C:/Windows/System32"))
    ap.add_argument("--tested-platform", default="Windows 11 专业版 26200 x64 + "
                    "NVIDIA GeForce RTX 4060 Ti（驱动 32.0.16.1714）")
    ap.add_argument("--ac-modules", type=Path, default=None,
                    help="prebuilt native AC world directory (world.acmod.dll + world.acmod.json)")
    ap.add_argument("--a2r-modules", type=Path, default=None,
                    help="prebuilt A2R world directory (world.a2rmod.dll + world.a2rmod.json)")
    ap.add_argument("--build-date", default=None,
                    help="override build date stamp in build_id (default: 20261203 for AC/A2R, 20261108 legacy)")
    ap.add_argument("--player-source", default=None,
                    help="record exact player source revision in release-manifest.json")
    args = ap.parse_args()
    assert not (args.ac_modules is not None and args.a2r_modules is not None), (
        "--ac-modules and --a2r-modules are mutually exclusive"
    )

    spec = GAMES[args.game]
    if args.game == "farming":
        return package_farming(args, spec)
    game_dir = REPO / "games" / args.game
    gen = game_dir / "generated" / "platformer"
    ident = json.loads((gen / "identity.json").read_text(encoding="utf-8"))
    assets_manifest = json.loads(
        (game_dir / "src/assets/manifest.json").read_text(encoding="utf-8"))
    manifest_shas = {a["sha256"] for a in assets_manifest["assets"]}

    bdate = args.build_date or ("20261203" if (args.ac_modules or args.a2r_modules) else BUILD_DATE)
    mode_suffix = "-a2r" if args.a2r_modules else ("-ac" if args.ac_modules else "")
    build_id = f"{bdate}{mode_suffix}-{sha256_bytes(args.player.read_bytes())[:8]}"
    stage = args.out / "packages" / "stage" / spec["product"]
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)

    # --- content closure integrity before anything ships -------------------
    # the loader-canonical scripts/<sha>.at and assets/<sha>.<ext> are
    # launch-time materializations (gitignored; PLAN-006/014 convention):
    # build them straight from the committed bytes, per the games' own
    # verify_game{2d,3d}.py --materialize (scene asset table keyed by sha,
    # sources under src/assets + closure/assets; GLB closure.images are the
    # external texture blobs)
    def materialize(gen: Path, dest_assets: Path, dest_scripts: Path) -> None:
        scene = json.loads((gen / "scene.agscene").read_text(encoding="utf-8"))
        dest_assets.mkdir(parents=True)
        dest_scripts.mkdir(parents=True)
        pool = [p for p in (game_dir / "src" / "assets").rglob("*") if p.is_file()]
        closure_assets = gen / "closure" / "assets"
        if closure_assets.is_dir():
            pool += [p for p in closure_assets.rglob("*") if p.is_file()]

        def source_for(sha_value: str) -> Path:
            for cand in pool:
                if sha256_file(cand) == sha_value:
                    return cand
            raise AssertionError(f"no committed source bytes for asset {sha_value[:16]}")

        expected = set()
        for asset in scene["assets"]:
            if "sha256" not in asset or "format" not in asset:
                continue
            sha_value, fmt = asset["sha256"], asset["format"]
            expected.add(sha_value)
            out = dest_assets / f"{sha_value}.{fmt}"
            shutil.copyfile(source_for(sha_value), out)
            assert sha256_file(out) == sha_value, f"asset drift: {asset.get('name')}"
            for img in (asset.get("closure") or {}).get("images", []):
                isha = img.get("sha256", "")
                if not isha:
                    continue
                expected.add(isha)
                ext = img.get("source", "").rsplit(".", 1)[-1] or "png"
                iout = dest_assets / f"{isha}.{ext}"
                if not iout.is_file():
                    shutil.copyfile(source_for(isha), iout)
                assert sha256_file(iout) == isha, f"materialized image drift: {isha}"
        world = (gen / "world.at").read_bytes()
        world_sha = hashlib.sha256(world).hexdigest()
        (dest_scripts / f"{world_sha}.at").write_bytes(world)
        assert scene["behavior"]["source"]["sha256"] == world_sha, "scene does not bind the world"
        # assets only recorded in identity closure (e.g. the shipped license
        # text) materialize too
        identity = json.loads((gen / "identity.json").read_text(encoding="utf-8"))
        for c in identity["closure"]:
            name = c["name"]
            if not name.startswith("asset:"):
                continue
            ext = Path(name.split(":", 1)[1]).suffix.lstrip(".") or "txt"
            out = dest_assets / f"{c['sha256']}.{ext}"
            if not out.exists():
                shutil.copyfile(source_for(c["sha256"]), out)
            assert sha256_file(out) == c["sha256"]
            expected.add(c["sha256"])
        return expected

    data = stage / "data"
    expected_shas = materialize(gen, data / "assets", data / "scripts")
    shutil.copyfile(gen / "scene.agscene", data / "scene.agscene")
    shutil.copyfile(gen / "identity.json", data / "identity.json")
    assets = sorted((data / "assets").iterdir())
    scripts = sorted((data / "scripts").iterdir())
    for f in assets + scripts:
        want = f.stem
        got = sha256_file(f)
        assert got == want, f"closure integrity: {f.name} sha {got} != {want}"
    asset_shas = {f.stem for f in assets}
    assert asset_shas == expected_shas, f"closure mismatch: {asset_shas ^ expected_shas}"
    assert asset_shas <= manifest_shas, f"assets missing provenance: {asset_shas - manifest_shas}"
    scene_bytes = (gen / "scene.agscene").read_bytes()
    scene_refs = set()
    for tok in scene_bytes.decode("utf-8").split('"'):
        if tok.startswith("sha256:"):
            scene_refs.add(tok[len("sha256:"):])
    missing_refs = scene_refs - asset_shas
    assert not missing_refs, f"scene references missing assets: {missing_refs}"

    # --- runtime identity ---------------------------------------------------
    exe_bytes = args.player.read_bytes()
    exe_sha = sha256_bytes(exe_bytes)
    imports = pe_imports(args.player)
    non_system = [d for d in imports if d in NON_SYSTEM_DLLS]
    other_non_system = [d for d in imports
                        if d.lower() not in {x.lower() for x in NON_SYSTEM_DLLS}
                        and not d.lower().startswith("api-ms-win-")
                        and d.lower() not in {
                            "advapi32.dll", "kernel32.dll", "shell32.dll", "user32.dll",
                            "bcrypt.dll", "bcryptprimitives.dll", "combase.dll", "crypt32.dll",
                            "dwmapi.dll", "gdi32.dll", "imm32.dll", "iphlpapi.dll", "ntdll.dll",
                            "netapi32.dll", "ole32.dll", "oleaut32.dll", "opengl32.dll",
                            "pdh.dll", "powrprof.dll", "psapi.dll", "secur32.dll",
                            "uxtheme.dll", "ws2_32.dll"}]
    assert not other_non_system, f"unexpected non-system imports: {other_non_system}"

    stage_exe = stage / f"{spec['product']}.exe"
    # exe (same runtime bytes for both games, recorded as shared identity)
    stage_exe.write_bytes(exe_bytes)

    # bundled non-system runtime DLLs, per the actual import table
    bundled = []
    for dll in non_system:
        src = args.vcruntime_dir / dll
        assert src.exists(), f"runtime dll {dll} not found in {args.vcruntime_dir}"
        shutil.copyfile(src, stage / dll)
        bundled.append({"name": dll, "sha256": sha256_file(stage / dll),
                        "bytes": (stage / dll).stat().st_size,
                        "version": file_version(stage / dll),
                        "source_note": "copied from the build machine's installed "
                                       "VC++ redistributable; redistributed per Microsoft terms"})

    # optional prebuilt native AC world closure (data/ac/world.acmod.{dll,json})
    ac_meta = None
    if args.ac_modules is not None:
        src_dll = args.ac_modules / "world.acmod.dll"
        src_rec = args.ac_modules / "world.acmod.json"
        assert src_dll.is_file(), f"missing AC module dll: {src_dll}"
        assert src_rec.is_file(), f"missing AC module receipt: {src_rec}"
        ac_receipt = json.loads(src_rec.read_text(encoding="utf-8"))
        assert ac_receipt.get("world_abi") == "ac.generated-world/1", (
            f"unexpected AC world_abi: {ac_receipt.get('world_abi')!r}"
        )
        dll_bytes = src_dll.read_bytes()
        dll_sha = sha256_bytes(dll_bytes)
        assert dll_sha == ac_receipt["module"]["sha256"], (
            f"AC dll sha mismatch: {dll_sha} != {ac_receipt['module']['sha256']}"
        )
        dll_imports = pe_imports(src_dll)
        bad_dll_imports = [
            d for d in dll_imports
            if not d.lower().startswith("api-ms-win-")
            and d.lower() not in {
                "kernel32.dll",
                "bcrypt.dll",
                "bcryptprimitives.dll",
                "ntdll.dll",
                "vcruntime140.dll",
                "vcruntime140_1.dll",
            }
        ]
        assert not bad_dll_imports, f"unexpected AC dll imports: {bad_dll_imports}"
        ac_dest = data / "ac"
        ac_dest.mkdir(parents=True, exist_ok=True)
        (ac_dest / "world.acmod.dll").write_bytes(dll_bytes)
        shutil.copyfile(src_rec, ac_dest / "world.acmod.json")
        ac_meta = {
            "world_abi": ac_receipt["world_abi"],
            "module_abi": ac_receipt.get("abi"),
            "module_path": "data/ac/world.acmod.dll",
            "module_sha256": dll_sha,
            "module_bytes": len(dll_bytes),
            "receipt_path": "data/ac/world.acmod.json",
            "receipt_sha256": sha256_file(ac_dest / "world.acmod.json"),
            "state_size": ac_receipt["state"]["size"],
            "entry_count": len(ac_receipt["entries"]),
            "pe_imports": dll_imports,
        }

    # optional prebuilt A2R world closure (data/a2r/world.a2rmod.{dll,json})
    a2r_meta = None
    if args.a2r_modules is not None:
        src_dll = args.a2r_modules / "world.a2rmod.dll"
        src_rec = args.a2r_modules / "world.a2rmod.json"
        assert src_dll.is_file(), f"missing A2R module dll: {src_dll}"
        assert src_rec.is_file(), f"missing A2R module receipt: {src_rec}"
        a2r_receipt = json.loads(src_rec.read_text(encoding="utf-8"))
        assert a2r_receipt.get("abi") == "a2r.world/1", (
            f"unexpected A2R abi: {a2r_receipt.get('abi')!r}"
        )
        dll_bytes = src_dll.read_bytes()
        dll_sha = sha256_bytes(dll_bytes)
        assert dll_sha == a2r_receipt["module_sha256"], (
            f"A2R dll sha mismatch: {dll_sha} != {a2r_receipt['module_sha256']}"
        )
        dll_imports = pe_imports(src_dll)
        bad_dll_imports = [
            d for d in dll_imports
            if not d.lower().startswith("api-ms-win-")
            and d.lower() not in {
                "kernel32.dll",
                "bcrypt.dll",
                "bcryptprimitives.dll",
                "ntdll.dll",
                "vcruntime140.dll",
                "vcruntime140_1.dll",
            }
        ]
        assert not bad_dll_imports, f"unexpected A2R dll imports: {bad_dll_imports}"
        a2r_dest = data / "a2r"
        a2r_dest.mkdir(parents=True, exist_ok=True)
        (a2r_dest / "world.a2rmod.dll").write_bytes(dll_bytes)
        shutil.copyfile(src_rec, a2r_dest / "world.a2rmod.json")
        a2r_meta = {
            "world_abi": a2r_receipt["abi"],
            "module_abi": a2r_receipt.get("abi"),
            "module_path": "data/a2r/world.a2rmod.dll",
            "module_sha256": dll_sha,
            "module_bytes": len(dll_bytes),
            "receipt_path": "data/a2r/world.a2rmod.json",
            "receipt_sha256": sha256_file(a2r_dest / "world.a2rmod.json"),
            "entry_count": len(a2r_receipt["entries"]),
            "pe_imports": dll_imports,
        }

    # launch description (schema age-game-player/1, validated by the player)
    player_json = {
        "schema": "age-game-player/1",
        "game_id": args.game,
        "scene": "data/scene.agscene",
        "profile": spec["profile"],
        "display": {"title": spec["title"], "width": spec["width"], "height": spec["height"]},
    }
    if ac_meta is not None:
        player_json["ac_modules"] = "data/ac"
    if a2r_meta is not None:
        player_json["a2r_modules"] = "data/a2r"
    write_text(stage / "player.json", json.dumps(player_json, indent=1, ensure_ascii=False) + "\n")

    # licenses: per-sha license files + the per-game provenance manifest +
    # the license-text assets referenced by it
    licenses = stage / "licenses"
    licenses.mkdir()
    shutil.copyfile(game_dir / "src/assets/manifest.json", licenses / "assets-manifest.json")
    copied_lic = []
    for a in assets_manifest["assets"]:
        name = a["name"]
        if name.startswith("LICENSE"):
            src = game_dir / "src/assets" / name
            if src.exists():
                shutil.copyfile(src, licenses / name)
                copied_lic.append(name)
        repo_lic = REPO / "licenses" / f"{a['sha256']}.LICENSE"
        if repo_lic.exists():
            dst = licenses / f"{a['sha256']}.LICENSE"
            shutil.copyfile(repo_lic, dst)
            copied_lic.append(dst.name)
    write_text(licenses / "VCRUNTIME140-redistribution.txt",
               "VCRUNTIME140.dll (version " + (bundled[0]["version"] if bundled else "unknown")
               + ") is redistributed with this application under the Microsoft Visual\n"
               "C++ Redistributable license terms:\n"
               "https://learn.microsoft.com/cpp/windows/redistributing-visual-cpp-files\n"
               "Copyright (c) Microsoft Corporation.\n")

    readme = build_readme(
        args.game,
        spec,
        args.tested_platform,
        ac_mode=ac_meta is not None,
        a2r_mode=a2r_meta is not None,
    )
    write_text(stage / "README-zh-CN.txt", readme)
    notices = build_notices(
        args.game,
        assets_manifest,
        bundled,
        ac_mode=ac_meta is not None,
        a2r_mode=a2r_meta is not None,
    )
    write_text(stage / "THIRD-PARTY-NOTICES.txt", notices)

    # release manifest: identity + per-file integrity (covers everything in
    # the package except the manifest itself)
    files = []
    for p in sorted(stage.rglob("*")):
        if p.is_file() and p.name != "release-manifest.json":
            files.append({"path": p.relative_to(stage).as_posix(),
                          "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    manifest = {
        "schema": SCHEMA,
        "package_kind": "windows-binary-portable",
        "kind_note": "可执行二进制便携包；与 games/*/tools/package_game*.py 的"
                     "源码重建闭包（platformer-*-offline.zip，需 Rust 工具链）是不同制品",
        "game": args.game,
        "product_dir": spec["product"],
        "build_id": build_id,
        "zip_name": f"{args.game}-windows-x64-{build_id}.zip",
        "execution_backend": "a2r" if a2r_meta is not None else ("ac" if ac_meta is not None else "sdk"),
        **({"ac_runtime": ac_meta} if ac_meta is not None else {}),
        **({"a2r_runtime": a2r_meta} if a2r_meta is not None else {}),
        "player_runtime": {
            "binary": "age-game-player (release, x86_64-pc-windows-msvc)",
            "shared_runtime_note": "两游戏包携带同一 player 运行时的相同字节，仅文件名不同；"
                                   "此处如实记录共享身份，不伪称两套引擎",
            "exe_sha256": exe_sha,
            "exe_bytes": len(exe_bytes),
            "build_recipe": "cargo build --release --locked --offline "
                            "--manifest-path experimental/autographics-auto-driver/Cargo.toml "
                            "--bin age-game-player --target x86_64-pc-windows-msvc",
            "source": args.player_source or "auto-ui master 5988b19e (PLAN-072 delivery, r1 final pass)",
            "toolchain": "rustc/cargo 1.98.0 msvc",
            "embedded_paths_note": "exe 内嵌 Rust panic/assert 位置字符串（构建机绝对路径，"
                                   "冻结 recipe 不做 --remap-path-prefix）；为惰性构建元数据，"
                                   "无运行时依赖——隔离运行证据见 verify 记录",
        },
        "pe_imports": imports,
        "bundled_runtime_dlls": bundled,
        "engine_identity": {
            "engine_lock": "engine-locks/auto-ui-032.json (AG014/016/025 内容身份)",
            "note": "内容闭包为已交产品；player 为 UI072 新增运行时，二者身份分开记录",
        },
        "content": {
            "scene_sha256": sha256_bytes(scene_bytes),
            "scene_bytes": len(scene_bytes),
            "scripts": [{"path": f"data/scripts/{f.name}", "bytes": f.stat().st_size,
                         "sha256": sha256_file(f)} for f in scripts],
            "assets": [{"path": f"data/assets/{f.name}", "bytes": f.stat().st_size,
                        "sha256": sha256_file(f)} for f in assets],
        },
        "licenses": {"shipped": sorted(set(copied_lic)),
                     "provenance_manifest": "licenses/assets-manifest.json"},
        "platform": {
            "target": "Windows x64 便携（解压即玩）",
            "tested": args.tested_platform,
            "prerequisites": "系统组件/显卡驱动/默认音频设备为平台前置；"
                             "非系统运行库已随包（见 bundled_runtime_dlls）",
        },
        "migration": {
            "owner": "auto-lang/PLAN-981",
            "consumers": {
                "SOURCE": "age-game-player 二进制（旧 driver/SDK681 消费者）",
                "SESSION": "player.json schema age-game-player/1 启动会话",
                "CONTENT": "本包 data/ 内容闭包的 player 消费",
                "AUDIT": "本 manifest 与 verify_game_release.py 测试入口",
            },
            "install_binary_cleanup": "auto-lang/PLAN-986/987 接收旧 binary 清理分母",
        },
        "qa_entries": {
            "built_in": "--qa platformer-2d|platformer-3d --report <path> --user-data-dir <dir>",
            "external": "ag-examples tools/verify_game_release.py --package <zip> --controls",
        },
        "files": files,
    }
    write_text(stage / "release-manifest.json",
               json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")

    # zip (checkout-stable: fixed timestamps, sorted)
    zdir = args.out / "packages"
    zpath = zdir / manifest["zip_name"]
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                arc = p.relative_to(stage.parent)  # keeps PlatformerX/ as zip root
                zi = zipfile.ZipInfo(arc.as_posix(), (1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, p.read_bytes())
    receipt = {
        "game": args.game,
        "build_id": build_id,
        "zip": str(zpath),
        "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha256_file(zpath),
        "stage": str(stage),
        "manifest": str(stage / "release-manifest.json"),
        "files": len(files),
    }
    (zdir / f"package-receipt-{args.game}.json").write_text(
        json.dumps(receipt, indent=1), encoding="utf-8")
    print(json.dumps(receipt, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
