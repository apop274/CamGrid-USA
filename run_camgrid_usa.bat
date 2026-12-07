@echo off
REM Double-click to launch CamGrid USA on Windows.
cd /d "%~dp0"
where python >nul 2>nul && (python CamGrid_USA.py & goto :end)
where py >nul 2>nul && (py CamGrid_USA.py & goto :end)
echo Python 3 was not found. Install it from https://www.python.org/downloads/ and check "Add python.exe to PATH".
:end
pause
