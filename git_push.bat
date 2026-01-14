@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Git 提交脚本 - 推送到 Gitee
echo ========================================
echo.

echo [1/4] 检查 Git 状态...
git status --short
echo.

echo [2/4] 添加所有修改的文件...
git add -A
echo.

echo [3/4] 提交更改...
git commit -m "BlogStudio学术论文写作系统升级 - 引用管理功能"
echo.

echo [4/4] 推送到远程仓库...
git push origin master
echo.

echo ========================================
echo   完成!
echo ========================================
pause
