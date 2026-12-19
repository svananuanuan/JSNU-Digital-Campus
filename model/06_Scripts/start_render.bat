@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if not exist "%PY%" set "PY=python"
"%PY%" -X utf8 -u "06_Scripts\task07_2_render.py" final %*
exit /b %errorlevel%
