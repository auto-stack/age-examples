@echo off
rem PLAN-026 T-05 dual-scale manual session launcher (self-serve mode).
rem Usage: start_dpi_session.cmd <session-dir>
rem Starts the background PrintWindow capture aid, then the manual window
rem (blocks until you close it). The recorder writes manual-native-gate.json
rem into <session-dir> on close.
setlocal
if "%~1"=="" (
  echo usage: %~nx0 ^<session-dir^>  e.g. D:\autostack\plan-artifacts\plan-026\ag-examples\session-bundle\sessions\scale-run
  exit /b 2
)
set SESSION=%~1
set RUNNER=D:\autostack\.wt\ag-026\auto-ui\experimental\autographics-auto-driver\target\debug\mixed_regions_window.exe
set FIXDIR=D:\autostack\.wt\ag-026\auto-ui\experimental\autographics-node2d-pilot\generated-node-mixed-regions\ui-m1-clip-forensics
set AID=D:\autostack\.wt\ag-026\ag-examples\checks\m1-native\capture_session_shots.py

if not exist "%RUNNER%" ( echo runner missing: %RUNNER% & exit /b 2 )
if not exist "%FIXDIR%\ui.json" ( echo fixture missing: %FIXDIR% & exit /b 2 )

start "m1-dpi-capture" /min python "%AID%" --out "%SESSION%\shots"
"%RUNNER%" --manual --ui "%FIXDIR%\ui.json" --world "%FIXDIR%\world.at" --report "%SESSION%"
echo session report written to %SESSION%\manual-native-gate.json
endlocal
