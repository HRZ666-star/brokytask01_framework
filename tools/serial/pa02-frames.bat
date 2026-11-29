@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0send_frames.ps1" -PortName COM7
echo.
pause
