#!/usr/bin/env python3
"""AGE M1 native-stage helper: run input_driver.py in the interactive session.

The calling process may live in a service session; explorer spawns the .cmd
as a session-1 child (console flashes briefly). Screenshots must use
PrintWindow (occlusion-immune), not screen grabs.

The console window flashes for the duration of the call; input actions are
guarded by the driver's own refocus logic, and screenshots must use
PrintWindow (occlusion-immune), not screen grabs.
"""
import pathlib
import subprocess
import sys
import time
import uuid

D = pathlib.Path(__file__).parent
rid = uuid.uuid4().hex[:8]
out = D / f"broker-{rid}.out"
done = D / f"broker-{rid}.done"
cmd = D / f"broker-{rid}.cmd"
args = " ".join(f'"{a}"' for a in sys.argv[1:])
cmd.write_text(
    f'@echo off\r\ncd /d "{D}"\r\n'
    f'"{sys.executable}" "{D / "native_driver.py"}" {args} > "{out}" 2>&1\r\n'
    f'echo done> "{done}"\r\n',
    encoding="utf-8")
subprocess.run(["explorer.exe", str(cmd)], check=False)
deadline = time.time() + 180
while time.time() < deadline:
    if done.exists():
        text = out.read_text(encoding="utf-8", errors="replace") if out.exists() else ""
        print(text.strip() or "(no output)")
        for p in (out, done, cmd):
            p.unlink(missing_ok=True)
        sys.exit(0)
    time.sleep(0.4)
print("BROKER TIMEOUT")
sys.exit(1)
