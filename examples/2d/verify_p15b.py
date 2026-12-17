#!/usr/bin/env python3
"""Automated P15-B Gate: Real LSP (`--lsp`) + Real AutoVM DAP (`--dap`) + AGE Studio 8.5 Script IDE."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p15b_script3_lsp_dap"
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    for cand in [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} under {auto_ui}")


def _send_frame(proc: subprocess.Popen[bytes], payload: dict) -> None:
    body = json.dumps(payload).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    assert proc.stdin is not None
    proc.stdin.write(header + body)
    proc.stdin.flush()


def _recv_frame(proc: subprocess.Popen[bytes]) -> dict:
    assert proc.stdout is not None
    headers: list[bytes] = []
    while True:
        line = proc.stdout.readline()
        if not line:
            raise EOFError("unexpected EOF reading LSP/DAP header")
        if line in (b"\r\n", b"\n"):
            break
        headers.append(line)
    length = None
    for h in headers:
        s = h.decode("ascii", errors="replace").strip()
        if s.lower().startswith("content-length:"):
            length = int(s.split(":", 1)[1].strip())
    assert length is not None, f"missing Content-Length in headers: {headers!r}"
    body = b""
    while len(body) < length:
        chunk = proc.stdout.read(length - len(body))
        if not chunk:
            raise EOFError("unexpected EOF reading LSP/DAP body")
        body += chunk
    return json.loads(body.decode("utf-8"))


def _check_png(path: Path, expected_size: tuple[int, int]) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks blank ({n_colors} colors)"
        for label, box in [
            ("top_bar", (180, 6, 1100, 74)),
            ("left_dock", (8, 90, 210, 560)),
            ("right_dock", (1040, 90, 1272, 560)),
            ("bottom_dock", (180, 610, 1100, 748)),
            ("center_viewport", (250, 90, 1000, 580)),
        ]:
            crop = rgb.crop(box)
            extrema = crop.getextrema()
            assert max(hi for _, hi in extrema) >= 35, f"pane {label} looks blank in {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify_real_lsp(studio_exe: Path, good_src: str, bad_src: str) -> None:
    print("[1/3] Testing real stdio JSON-RPC 2.0 LSP (`age-2d-studio.exe --lsp`)...")
    proc = subprocess.Popen(
        [str(studio_exe), "--lsp"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    try:
        _send_frame(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        r_init = _recv_frame(proc)
        assert r_init["id"] == 1
        assert r_init["result"]["capabilities"]["hoverProvider"] is True, r_init

        _send_frame(
            proc,
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {"textDocument": {"uri": "patrol_debug.at", "text": good_src}},
            },
        )
        n_open = _recv_frame(proc)
        assert n_open["method"] == "textDocument/publishDiagnostics", n_open
        assert n_open["params"]["diagnostics"] == [], f"unexpected clean diags: {n_open}"

        _send_frame(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "textDocument/completion",
                "params": {
                    "textDocument": {"uri": "patrol_debug.at"},
                    "position": {"line": 1, "character": 20},
                },
            },
        )
        r_comp = _recv_frame(proc)
        labels = [it["label"] for it in r_comp["result"]["items"]]
        assert "node2d.self_id" in labels, labels[:12]

        _send_frame(
            proc,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "textDocument/hover",
                "params": {
                    "textDocument": {"uri": "patrol_debug.at"},
                    "position": {"line": 2, "character": 20},
                },
            },
        )
        r_hover = _recv_frame(proc)
        hover_txt = r_hover["result"]["contents"]["value"]
        assert "state.set_i32" in hover_txt, r_hover

        _send_frame(
            proc,
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didChange",
                "params": {
                    "textDocument": {"uri": "patrol_debug.at"},
                    "contentChanges": [{"text": bad_src}],
                },
            },
        )
        n_bad = _recv_frame(proc)
        assert len(n_bad["params"]["diagnostics"]) >= 1, f"expected compiler diagnostic: {n_bad}"

        _send_frame(proc, {"jsonrpc": "2.0", "id": 4, "method": "shutdown"})
        r_shut = _recv_frame(proc)
        assert r_shut["id"] == 4
        _send_frame(proc, {"jsonrpc": "2.0", "method": "exit"})
        rc = proc.wait(timeout=10)
        assert rc == 0, f"--lsp exited with {rc}: {proc.stderr.read().decode()}"
    finally:
        if proc.poll() is None:
            proc.kill()
    print("  -> LSP stdio OK (init, clean didOpen, completion, hover, error didChange, shutdown/exit)")


def _verify_real_dap(studio_exe: Path, script_path: Path) -> None:
    print("[2/3] Testing real stdio AutoVM DAP (`age-2d-studio.exe --dap`)...")
    proc = subprocess.Popen(
        [str(studio_exe), "--dap"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )
    try:
        _send_frame(proc, {"seq": 1, "type": "request", "command": "initialize", "arguments": {}})
        r_init = _recv_frame(proc)
        e_init = _recv_frame(proc)
        assert r_init["success"] is True and e_init["event"] == "initialized", (r_init, e_init)

        _send_frame(
            proc,
            {
                "seq": 2,
                "type": "request",
                "command": "launch",
                "arguments": {
                    "program": str(script_path),
                    "entry_fn": "debug_patrol",
                    "stopOnEntry": False,
                },
            },
        )
        r_launch = _recv_frame(proc)
        assert r_launch["success"] is True, r_launch

        _send_frame(
            proc,
            {
                "seq": 3,
                "type": "request",
                "command": "setBreakpoints",
                "arguments": {"breakpoints": [{"line": 5}]},
            },
        )
        r_bp = _recv_frame(proc)
        assert r_bp["body"]["breakpoints"][0]["verified"] is True, r_bp

        _send_frame(proc, {"seq": 4, "type": "request", "command": "configurationDone", "arguments": {}})
        r_cfg = _recv_frame(proc)
        e_stop = _recv_frame(proc)
        assert r_cfg["success"] is True, r_cfg
        assert e_stop["event"] == "stopped" and e_stop["body"]["line"] == 5, e_stop

        _send_frame(proc, {"seq": 5, "type": "request", "command": "threads", "arguments": {}})
        r_thr = _recv_frame(proc)
        assert len(r_thr["body"]["threads"]) >= 1, r_thr

        _send_frame(proc, {"seq": 6, "type": "request", "command": "stackTrace", "arguments": {"threadId": 1}})
        r_stk = _recv_frame(proc)
        assert r_stk["body"]["stackFrames"][0]["line"] == 5, r_stk

        _send_frame(proc, {"seq": 7, "type": "request", "command": "scopes", "arguments": {"frameId": 1}})
        r_scp = _recv_frame(proc)
        assert len(r_scp["body"]["scopes"]) == 2, r_scp

        _send_frame(
            proc,
            {"seq": 8, "type": "request", "command": "variables", "arguments": {"variablesReference": 1}},
        )
        r_v1 = _recv_frame(proc)
        assert len(r_v1["body"]["variables"]) >= 1, r_v1

        _send_frame(
            proc,
            {"seq": 9, "type": "request", "command": "variables", "arguments": {"variablesReference": 2}},
        )
        r_v2 = _recv_frame(proc)
        s3_names = [v["name"] for v in r_v2["body"]["variables"]]
        assert any("patrol_step" in n for n in s3_names), f"missing patrol_step in Script3 State: {r_v2}"

        # Clear breakpoints so `next` cleanly advances to line 6 instead of re-matching bp at line 5
        _send_frame(
            proc,
            {"seq": 10, "type": "request", "command": "setBreakpoints", "arguments": {"breakpoints": []}},
        )
        _recv_frame(proc)

        _send_frame(proc, {"seq": 11, "type": "request", "command": "next", "arguments": {"threadId": 1}})
        r_nxt = _recv_frame(proc)
        e_nxt = _recv_frame(proc)
        assert r_nxt["success"] is True, r_nxt
        assert e_nxt["event"] == "stopped" and e_nxt["body"]["line"] >= 6, e_nxt

        _send_frame(proc, {"seq": 12, "type": "request", "command": "continue", "arguments": {"threadId": 1}})
        r_cnt = _recv_frame(proc)
        e_trm = _recv_frame(proc)
        assert r_cnt["success"] is True and e_trm["event"] == "terminated", (r_cnt, e_trm)

        _send_frame(proc, {"seq": 13, "type": "request", "command": "disconnect", "arguments": {}})
        r_dis = _recv_frame(proc)
        assert r_dis["success"] is True
        rc = proc.wait(timeout=10)
        assert rc == 0, f"--dap exited with {rc}: {proc.stderr.read().decode()}"
    finally:
        if proc.poll() is None:
            proc.kill()
    print("  -> DAP stdio OK (initialize, launch, bp@line 5, stackTrace, Locals+Script3 State, next->line >= 6, terminated)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p15b_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        good_path = stage / "scripts" / "patrol_debug.at"
        bad_path = stage / "scripts" / "broken_sample.at"

        _verify_real_lsp(studio_exe, good_path.read_text(encoding="utf-8"), bad_path.read_text(encoding="utf-8"))
        _verify_real_dap(studio_exe, good_path)

        print("[3/3] Running AGE Studio 8.5 Script IDE headless workbench captures...")
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "report.json"
        scr_path = tmp_path / "studio_script.json"
        actions = [
            {"op": "open_project"},
            {"op": "set_dock_sizes", "left_w": 228, "right_w": 268, "bottom_h": 168},
            {"op": "open_script_ide", "script_path": "scripts/patrol_debug.at"},
            {"op": "script_lsp_check", "script_path": "scripts/patrol_debug.at"},
            {"op": "capture_workbench", "label": "p15b_01_ide_clean_lsp", "width": 1280, "height": 760},
            {"op": "open_script_ide", "script_path": "scripts/broken_sample.at"},
            {"op": "script_lsp_check", "script_path": "scripts/broken_sample.at"},
            {"op": "capture_workbench", "label": "p15b_02_ide_lsp_error", "width": 1280, "height": 760},
            {
                "op": "script_dap_start",
                "script_path": "scripts/patrol_debug.at",
                "entry_fn": "debug_patrol",
                "breakpoints": [5],
                "stop_on_entry": True,
            },
            {"op": "script_dap_step"},
            {"op": "capture_workbench", "label": "p15b_03_ide_dap_entry_step", "width": 1280, "height": 760},
            {"op": "script_dap_continue"},
            {"op": "capture_workbench", "label": "p15b_04_ide_dap_breakpoint", "width": 1280, "height": 760},
        ]
        scr_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        p = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(scr_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p.returncode == 0, f"age-2d-studio failed:\n{p.stdout}\n{p.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("script_ide_active") is True, rep
        assert rep.get("dap_stop_line") == 5, rep
        assert rep.get("dap_call_stack_len", 0) >= 1, rep

        shots = [Path(pth) for pth in rep.get("workbench_captures", [])]
        assert len(shots) == 4, shots
        hashes = [_check_png(s, (1280, 760)) for s in shots]
        assert len(set(hashes)) == 4, "All 4 P15-B Studio 8.5 Script IDE screenshots must be distinct!"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: studio_ide={rep['script_ide_active']}, dap_line={rep['dap_stop_line']}, "
            f"stack={rep['dap_call_stack_len']}, PNGs=4 (distinct=4)"
        )
    print("verify_p15b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
