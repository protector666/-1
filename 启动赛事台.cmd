@echo off
setlocal
cd /d "%~dp0"
call npm --prefix web run desk
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m core.desk --open
if errorlevel 1 goto failed
exit /b 0
:failed
echo Could not start the local arena. See the error above.
pause
exit /b 1
