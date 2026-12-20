@echo off
rem Starts the Web Bloom pause panel on this VPS (changes allowed). Close the window to stop.
cd /d "%~dp0"
tasklist /FI "IMAGENAME eq WebBloom.exe" | find /I "WebBloom.exe" >nul && (echo The panel is already running. Close its window first. & pause & exit /b)
WebBloom.exe --iis --enable-changes
