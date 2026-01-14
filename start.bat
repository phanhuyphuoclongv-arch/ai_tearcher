@echo off
chcp 65001 >nul
echo Starting AI Teacher System...
echo.

echo [1/2] Starting Backend Server...
start "Backend Server" cmd /k "cd /d %~dp0backed && python main.py"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend Server...
start "Frontend Server" cmd /k "cd /d %~dp0front && npm run dev"

echo.
echo ========================================
echo   Services are starting...
echo   Backend: http://localhost:8000
echo   Frontend: http://localhost:5173
echo   BlogStudio: http://localhost:5173/blog-studio
echo ========================================
echo.
echo Press any key to exit this window...
pause >nul
