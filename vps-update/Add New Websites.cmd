@echo off
cd /d "%~dp0"
net session >nul 2>&1 || (echo Right-click this file and choose "Run as administrator". & pause & exit /b 1)
echo Looking for new websites in IIS...
"runtime\python.exe" -B -X utf8 sync_sites.py
echo.
echo Close and start the controller and the dashboard again to see new websites.
pause
