@echo off
chcp 65001
echo Starting Backend Server...
cd /d "%~dp0backed"
start "Backend" cmd /k "python main.py"

echo Starting Frontend Server...
cd /d "%~dp0front"
start "Frontend" cmd /k "npm run dev"

echo Services started!
pause
