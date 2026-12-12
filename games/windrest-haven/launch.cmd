@echo off
setlocal
set ROOT=%~dp0
if exist "%ROOT%WindRestHaven.exe" (
    "%ROOT%WindRestHaven.exe" --project "%ROOT%."
) else (
    cargo run --release --manifest-path "%ROOT%runner\Cargo.toml" -- --project "%ROOT%." --window
)
