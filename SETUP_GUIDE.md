# 一键初始化指南

## 🚀 快速开始

本项目提供了一键初始化脚本，可以自动完成环境检查、依赖安装、数据库初始化等所有设置步骤。

### Windows系统

```bash
# 双击运行或在命令行中执行
setup.bat
```

### Linux/Mac系统

```bash
# 添加执行权限并运行
chmod +x setup.sh
./setup.sh
```

## 📋 初始化脚本功能

### 1. 环境检查
- ✅ 检查Python版本（需要3.9+）
- ✅ 检查Node.js版本（需要20.19.0+）
- ✅ 检查npm版本
- ✅ 检查MySQL是否安装

### 2. 后端初始化
- ✅ 创建Python虚拟环境（.venv）
- ✅ 激活虚拟环境
- ✅ 升级pip到最新版本
- ✅ 安装所有Python依赖（requirements.txt）
- ✅ 创建.env配置文件（从.env.example复制）

### 3. 前端初始化
- ✅ 安装所有Node.js依赖（package.json）
- ✅ 配置前端开发环境

### 4. 目录创建
- ✅ 创建uploads目录（文件上传）
- ✅ 创建static/audio目录（音频文件）
- ✅ 创建static/comics目录（漫画图片）
- ✅ 创建vector_db目录（向量数据库）

### 5. 数据库初始化（可选）
- ✅ 创建ai_teacher数据库
- ✅ 初始化所有18个表
- ✅ 插入8个漫画风格模板
- ✅ 插入测试数据（可选）

## 🔧 手动初始化

如果你不想使用一键脚本，也可以手动执行以下步骤：

### 步骤1：后端初始化

```bash
cd backed

# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 创建配置文件
cp .env.example .env
# 编辑.env文件，填入你的配置
```

### 步骤2：前端初始化

```bash
cd front

# 安装依赖
npm install
```

### 步骤3：数据库初始化

```bash
# 初始化数据库
mysql -u root -p < database/init_complete.sql

# （可选）插入测试数据
mysql -u root -p ai_teacher < database/sample_data.sql
```

### 步骤4：创建必要目录

```bash
mkdir -p backed/uploads
mkdir -p backed/static/audio
mkdir -p backed/static/comics
mkdir -p backed/vector_db
```

## ⚙️ 配置说明

### 必需配置

编辑 `backed/.env` 文件，填入以下必需配置：

```env
# 数据库配置（必需）
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/ai_teacher

# JWT配置（必需）
SECRET_KEY=your-secret-key-change-this-in-production

# AI模型配置（必需）
OPENAI_API_KEY=your-openai-api-key
OPENAI_BASE_URL=https://api.openai.com/v1
```

### 可选配置

```env
# 向量数据库配置
VECTOR_DB_PATH=./vector_db
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# 功能开关
ENABLE_ENHANCED_RAG=True
ENABLE_AGENT_WORKFLOW=True
MULTIMODAL_ENABLED=True
KNOWLEDGE_GRAPH_ENABLED=True

# 其他AI服务（可选）
DASHSCOPE_API_KEY=your-dashscope-api-key
ZHIPU_API_KEY=your-zhipu-api-key
```

完整配置说明请查看 `backed/.env.example`

## 🚀 启动服务

### 启动后端

```bash
cd backed

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 启动服务
python main.py

# 或使用uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将在 `http://localhost:8000` 启动

### 启动前端

```bash
cd front

# 启动开发服务器
npm run dev
```

前端服务将在 `http://localhost:5173` 启动

## 🌐 访问系统

- **前端界面**: http://localhost:5173
- **后端API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

## 👤 默认账号

如果你插入了测试数据，可以使用以下账号登录：

| 角色 | 邮箱 | 密码 |
|------|------|------|
| 管理员 | admin@example.com | admin123 |
| 教师 | teacher@example.com | teacher123 |
| 学生 | student@example.com | student123 |

## 🔍 验证安装

### 检查后端

```bash
# 访问健康检查接口
curl http://localhost:8000/health

# 应该返回：
# {"status":"healthy","version":"2.0.1"}
```

### 检查前端

在浏览器中访问 `http://localhost:5173`，应该能看到登录页面。

### 检查数据库

```bash
mysql -u root -p

# 在MySQL中执行：
USE ai_teacher;
SHOW TABLES;

# 应该显示18个表
```

## ❗ 常见问题

### 1. Python虚拟环境创建失败

**问题**：`python -m venv .venv` 失败

**解决**：
```bash
# 确保安装了python3-venv
# Ubuntu/Debian:
sudo apt-get install python3-venv

# 或使用virtualenv
pip install virtualenv
virtualenv .venv
```

### 2. pip安装依赖失败

**问题**：某些包安装失败

**解决**：
```bash
# 使用国内镜像源
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3. npm安装依赖慢

**问题**：npm install 很慢

**解决**：
```bash
# 使用淘宝镜像
npm install --registry=https://registry.npmmirror.com
```

### 4. 数据库连接失败

**问题**：后端无法连接数据库

**解决**：
- 检查MySQL服务是否启动
- 检查.env中的DATABASE_URL配置
- 检查数据库用户权限
- 检查防火墙设置

### 5. 端口被占用

**问题**：8000或5173端口被占用

**解决**：
```bash
# 查找占用端口的进程
# Windows:
netstat -ano | findstr :8000
# Linux/Mac:
lsof -i :8000

# 修改端口
# 后端：在main.py中修改port参数
# 前端：在vite.config.js中修改server.port
```

## 📚 更多信息

- [README.md](./README.md) - 项目完整文档
- [部署指南.md](./部署指南.md) - 生产环境部署
- [database/README.md](./database/README.md) - 数据库详细文档
- [CONTRIBUTING.md](./CONTRIBUTING.md) - 贡献指南

## 🆘 获取帮助

如果遇到问题：

1. 查看本文档的"常见问题"部分
2. 查看项目的 [Issues](https://github.com/yourusername/ai-teacher/issues)
3. 发送邮件到 contact@aiteacher.com

---

**祝你使用愉快！** 🎉
