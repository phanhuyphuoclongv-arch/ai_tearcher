#!/bin/bash

# ========================================
# AI智能助教系统 - 一键初始化脚本
# AI Teacher System - One-Click Setup Script
# ========================================

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 打印标题
print_header() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║                                                              ║"
    echo "║          AI智能助教系统 - 一键初始化                          ║"
    echo "║          AI Teacher System - One-Click Setup                 ║"
    echo "║                                                              ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo ""
}

# 检查命令是否存在
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 未安装，请先安装 $1"
        return 1
    else
        print_success "$1 已安装"
        return 0
    fi
}

# 检查环境
check_environment() {
    print_info "检查系统环境..."
    
    local all_ok=true
    
    # 检查Python
    if check_command python3 || check_command python; then
        PYTHON_CMD=$(command -v python3 || command -v python)
        PYTHON_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
        print_info "Python版本: $PYTHON_VERSION"
    else
        all_ok=false
    fi
    
    # 检查Node.js
    if check_command node; then
        NODE_VERSION=$(node --version)
        print_info "Node.js版本: $NODE_VERSION"
    else
        all_ok=false
    fi
    
    # 检查npm
    if check_command npm; then
        NPM_VERSION=$(npm --version)
        print_info "npm版本: $NPM_VERSION"
    else
        all_ok=false
    fi
    
    # 检查MySQL
    if check_command mysql; then
        MYSQL_VERSION=$(mysql --version | awk '{print $5}' | sed 's/,//')
        print_info "MySQL版本: $MYSQL_VERSION"
    else
        print_warning "MySQL未安装或未在PATH中，请确保MySQL已安装"
    fi
    
    if [ "$all_ok" = false ]; then
        print_error "环境检查失败，请安装缺失的依赖"
        exit 1
    fi
    
    print_success "环境检查通过"
    echo ""
}

# 初始化后端
setup_backend() {
    print_info "开始初始化后端..."
    
    cd backed
    
    # 创建虚拟环境
    if [ ! -d ".venv" ]; then
        print_info "创建Python虚拟环境..."
        $PYTHON_CMD -m venv .venv
        print_success "虚拟环境创建成功"
    else
        print_info "虚拟环境已存在"
    fi
    
    # 激活虚拟环境
    print_info "激活虚拟环境..."
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        source .venv/Scripts/activate
    else
        source .venv/bin/activate
    fi
    
    # 安装依赖
    print_info "安装Python依赖..."
    pip install --upgrade pip
    pip install -r requirements.txt
    print_success "Python依赖安装完成"
    
    # 检查.env文件
    if [ ! -f ".env" ]; then
        print_warning ".env文件不存在"
        if [ -f ".env.example" ]; then
            print_info "从.env.example创建.env文件..."
            cp .env.example .env
            print_warning "请编辑 backed/.env 文件，填入你的配置"
        else
            print_error ".env.example文件不存在"
        fi
    else
        print_success ".env文件已存在"
    fi
    
    cd ..
    print_success "后端初始化完成"
    echo ""
}

# 初始化前端
setup_frontend() {
    print_info "开始初始化前端..."
    
    cd front
    
    # 安装依赖
    print_info "安装Node.js依赖..."
    npm install
    print_success "Node.js依赖安装完成"
    
    cd ..
    print_success "前端初始化完成"
    echo ""
}

# 初始化数据库
setup_database() {
    print_info "开始初始化数据库..."
    
    # 询问是否初始化数据库
    read -p "是否初始化数据库？(y/n): " init_db
    
    if [ "$init_db" = "y" ] || [ "$init_db" = "Y" ]; then
        read -p "请输入MySQL root密码: " -s mysql_password
        echo ""
        
        print_info "创建数据库并初始化表结构..."
        mysql -u root -p"$mysql_password" < database/init_complete.sql
        print_success "数据库初始化完成"
        
        read -p "是否插入测试数据？(y/n): " insert_data
        if [ "$insert_data" = "y" ] || [ "$insert_data" = "Y" ]; then
            print_info "插入测试数据..."
            mysql -u root -p"$mysql_password" ai_teacher < database/sample_data.sql
            print_success "测试数据插入完成"
        fi
    else
        print_info "跳过数据库初始化"
    fi
    
    echo ""
}

# 创建必要的目录
create_directories() {
    print_info "创建必要的目录..."
    
    mkdir -p backed/uploads
    mkdir -p backed/static/audio
    mkdir -p backed/static/comics
    mkdir -p backed/vector_db
    
    print_success "目录创建完成"
    echo ""
}

# 显示完成信息
show_completion() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║                                                              ║"
    echo "║                  🎉 初始化完成！                              ║"
    echo "║                                                              ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo ""
    echo "📝 下一步操作："
    echo ""
    echo "1. 配置环境变量"
    echo "   编辑 backed/.env 文件，填入你的配置："
    echo "   - DATABASE_URL（数据库连接）"
    echo "   - OPENAI_API_KEY（OpenAI API密钥）"
    echo "   - 其他配置项"
    echo ""
    echo "2. 启动后端服务"
    echo "   cd backed"
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        echo "   .venv\Scripts\activate"
    else
        echo "   source .venv/bin/activate"
    fi
    echo "   python main.py"
    echo "   后端将在 http://localhost:8000 启动"
    echo ""
    echo "3. 启动前端服务（新终端）"
    echo "   cd front"
    echo "   npm run dev"
    echo "   前端将在 http://localhost:5173 启动"
    echo ""
    echo "4. 访问系统"
    echo "   打开浏览器访问: http://localhost:5173"
    echo "   API文档: http://localhost:8000/docs"
    echo ""
    echo "📚 更多信息："
    echo "   - README.md - 项目文档"
    echo "   - 部署指南.md - 部署说明"
    echo "   - database/README.md - 数据库文档"
    echo ""
    echo "🎊 祝你使用愉快！"
    echo ""
}

# 主函数
main() {
    print_header
    
    # 检查环境
    check_environment
    
    # 初始化后端
    setup_backend
    
    # 初始化前端
    setup_frontend
    
    # 创建目录
    create_directories
    
    # 初始化数据库
    setup_database
    
    # 显示完成信息
    show_completion
}

# 运行主函数
main
