@echo off
setlocal
set ROOT=%~dp0
set RUNTIME_EXE=d:\autostack\auto-ui\crates\autographics-auto-driver\target\release\age-2d-window.exe
if exist "%ROOT%age-2d-window.exe" set RUNTIME_EXE=%ROOT%age-2d-window.exe
if exist "%ROOT%WindRestHavenAuto.pck" (
    "%RUNTIME_EXE%" --pck "%ROOT%WindRestHavenAuto.pck" --window
) else (
    "%RUNTIME_EXE%" --project "%ROOT%." --window
)
