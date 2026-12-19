@echo off
setlocal
set "INSTALL="
cd /d "%~dp0"
where node.exe >nul 2>nul
if errorlevel 1 (
 echo Install Node.js 22 or newer first.
 pause
 exit /b 1
)
if not exist "node_modules\hls.js\package.json" set "INSTALL=1"
if not exist "node_modules\vite\bin\vite.js" set "INSTALL=1"
if defined INSTALL (
 call npm ci --no-audit --no-fund
 if errorlevel 1 goto failed
)
powershell.exe -NoProfile -Command "try { if ((Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:5173/data/campus_manifest.json -TimeoutSec 2).Content -match 'WEB01') { exit 0 } } catch {} exit 1"
if not errorlevel 1 (
 start "" "http://127.0.0.1:5173/"
 exit /b 0
)
call npm run dev -- --open
if not errorlevel 1 exit /b 0
:failed
echo Could not start Cloud JSNU. Check the message above and port 5173.
pause
exit /b 1
