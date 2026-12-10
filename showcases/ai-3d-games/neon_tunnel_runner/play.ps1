param(
    [ValidateSet("av", "ac", "a2r")]
    [string]$Backend = "ac",
    [string]$Size = "1280x720"
)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $here "src"
$player = "D:\autostack\auto-ui\crates\autographics-auto-driver\target\release\age-3d-window.exe"

if (-not (Test-Path $player)) {
    throw "age-3d-window.exe not found at $player. Build it in auto-ui: cargo build --release --bin age-3d-window"
}

& $player $src --postfx --backend $Backend --size $Size
exit $LASTEXITCODE
