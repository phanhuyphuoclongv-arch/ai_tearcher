@echo off
echo ============================================================
echo 完全重启后端服务器
echo ============================================================
echo.

echo [1/3] 停止所有 Python 进程...
taskkill /F /IM python.exe >nul 2>&1
timeout /t 3 /nobreak >nul

echo [2/3] 等待端口释放...
timeout /t 2 /nobreak >nul

echo [3/3] 启动新的后端服务器...
start "AI助教后端服务器" cmd /k "cd /d %~dp0 && python main.py"

echo.
echo ============================================================
echo 重启完成！
echo 新的后端服务器窗口已打开
echo 请等待 10 秒让服务器完全启动
echo ============================================================
echo.
pause
