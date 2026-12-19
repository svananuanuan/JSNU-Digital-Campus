@echo off
setlocal
cd /d "%~dp0"
where node.exe >nul 2>nul
if errorlevel 1 (
 echo Install Node.js 22.17 or newer first.
 pause
 exit /b 1
)
if not exist "dist\index.html" (
 if not exist "node_modules\vite\bin\vite.js" (
  call npm ci --no-audit --no-fund
  if errorlevel 1 goto failed
 )
 call npm run build
 if errorlevel 1 goto failed
)
node scripts\preview.mjs
if not errorlevel 1 exit /b 0
:failed
echo Could not preview Cloud JSNU. Check the message above and port 4173.
pause
exit /b 1
