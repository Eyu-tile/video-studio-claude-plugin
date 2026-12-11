@echo off
rem Windows: double-click to install Video Studio.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install\install.ps1" %*
pause
