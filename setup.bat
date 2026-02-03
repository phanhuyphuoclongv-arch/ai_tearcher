@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM ========================================
REM AI智能助教系统 - Windows一键初始化脚本
REM AI Teacher System - Windows One-Click Setup
REM ========================================

echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                                                              ║
echo ║          AI智能助教系统 - 一键初始化                          ║
echo ║          AI Teacher System - One-Click Setup                 ║
echo ║                                                              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

REM 检查Python
echo [INFO] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python未安装，请先安装Python 3.9+
    pause
    exit /b 1
)
python --version
echo [SUCCESS] Python已安装
echo.

REM 检查Node.js
echo [INFO] 检查Node.js环境...
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js未安装，请先安装Node.js 20+
    pause
    exit /b 1
)
node --version
echo [SUCCESS] Node.js已安装
echo.

REM 检查npm
echo [INFO] 检查npm...
npm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm未安装
    pause
    exit /b 1
)
npm --version
echo [SUCCESS] npm已安装
echo.

REM 检查MySQL
echo [INFO] 检查MySQL...
mysql --version >nul 2>&1
if errorlevel 1 (
    echo [WARNING] MySQL未安装或未在PATH中，请确保MySQL已安装
) else (
    mysql --version
    echo [SUCCESS] MySQL已安装
)
echo.

REM 初始化后端
echo ========================================
echo 初始化后端
echo ========================================
echo.

cd backed

REM 创建虚拟环境
if not exist ".venv" (
    echo [INFO] 创建Python虚拟环境...
    python -m venv .venv
    echo [SUCCESS] 虚拟环境创建成功
) else (
    echo [INFO] 虚拟环境已存在
)

REM 激活虚拟环境并安装依赖
echo [INFO] 激活虚拟环境并安装依赖...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo [SUCCESS] Python依赖安装完成
echo.

REM 检查.env文件
if not exist ".env" (
    echo [WARNING] .env文件不存在
    if exist ".env.example" (
        echo [INFO] 从.env.example创建.env文件...
        copy .env.example .env
        echo [WARNING] 请编辑 backed\.env 文件，填入你的配置
    ) else (
        echo [ERROR] .env.example文件不存在
    )
) else (
    echo [SUCCESS] .env文件已存在
)
echo.

cd ..

REM 初始化前端
echo ========================================
echo 初始化前端
echo ========================================
echo.

cd front

echo [INFO] 安装Node.js依赖...
call npm install
echo [SUCCESS] Node.js依赖安装完成
echo.

cd ..

REM 创建必要的目录
echo [INFO] 创建必要的目录...
if not exist "backed\uploads" mkdir backed\uploads
if not exist "backed\static\audio" mkdir backed\static\audio
if not exist "backed\static\comics" mkdir backed\static\comics
if not exist "backed\vector_db" mkdir backed\vector_db
echo [SUCCESS] 目录创建完成
echo.

REM 询问是否初始化数据库
echo ========================================
echo 初始化数据库
echo ========================================
echo.

set /p init_db="是否初始化数据库？(y/n): "
if /i "%init_db%"=="y" (
    set /p mysql_password="请输入MySQL root密码: "
    echo.
    echo [INFO] 创建数据库并初始化表结构...
    mysql -u root -p!mysql_password! < database\init_complete.sql
    if errorlevel 1 (
        echo [ERROR] 数据库初始化失败
    ) else (
        echo [SUCCESS] 数据库初始化完成
        
        set /p insert_data="是否插入测试数据？(y/n): "
        if /i "!insert_data!"=="y" (
            echo [INFO] 插入测试数据...
            mysql -u root -p!mysql_password! ai_teacher < database\sample_data.sql
            if errorlevel 1 (
                echo [ERROR] 测试数据插入失败
            ) else (
                echo [SUCCESS] 测试数据插入完成
            )
        )
    )
) else (
    echo [INFO] 跳过数据库初始化
)
echo.

REM 显示完成信息
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                                                              ║
echo ║                  🎉 初始化完成！                              ║
echo ║                                                              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.
echo 📝 下一步操作：
echo.
echo 1. 配置环境变量
echo    编辑 backed\.env 文件，填入你的配置：
echo    - DATABASE_URL（数据库连接）
echo    - OPENAI_API_KEY（OpenAI API密钥）
echo    - 其他配置项
echo.
echo 2. 启动后端服务
echo    cd backed
echo    .venv\Scripts\activate
echo    python main.py
echo    后端将在 http://localhost:8000 启动
echo.
echo 3. 启动前端服务（新终端）
echo    cd front
echo    npm run dev
echo    前端将在 http://localhost:5173 启动
echo.
echo 4. 访问系统
echo    打开浏览器访问: http://localhost:5173
echo    API文档: http://localhost:8000/docs
echo.
echo 📚 更多信息：
echo    - README.md - 项目文档
echo    - 部署指南.md - 部署说明
echo    - database\README.md - 数据库文档
echo.
echo 🎊 祝你使用愉快！
echo.

pause
