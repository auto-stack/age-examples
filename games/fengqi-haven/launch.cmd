@echo off
setlocal
set ROOT=%~dp0
if exist "%ROOT%FengqiHaven.exe" (
    "%ROOT%FengqiHaven.exe" --project "%ROOT%."
) else (
    cargo run --release --manifest-path "%ROOT%runner\Cargo.toml" -- --project "%ROOT%." --window
)
