# AI智能助教系统 (Agentic RAG)

> 基于大模型的智能助教平台 - 增强RAG + Multi-Agent工作流

[![Version](https://img.shields.io/badge/version-2.0.0-blue.svg)](https://github.com/yourusername/ai-teacher)
[![Python](https://img.shields.io/badge/python-3.9+-green.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-009688.svg)](https://fastapi.tiangolo.com/)
[![Vue](https://img.shields.io/badge/Vue-3.5.25-4FC08D.svg)](https://vuejs.org/)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)

## 📖 项目简介

AI智能助教系统是一个功能强大的智能教育平台，采用最新的生成式AI技术，为学生提供个性化、智能化的学习体验。系统集成了**增强RAG检索**、**Multi-Agent协作**、**知识图谱**、**多模态学习**等前沿技术，实现了从知识检索到内容生成、从学习分析到智能辅导的全流程智能化。

### 🎯 核心特性

#### 🤖 智能对话与检索
- **增强RAG检索**：混合检索（向量+BM25）+ 重排序 + 引用生成 + 提示注入防护
- **Multi-Agent协作系统**：5个专业Agent（知识检索、出题、学情分析、教师、协调者）+ LangGraph工作流
- **智能对话**：上下文理解、多轮对话、个性化回答

#### 🕸️ 知识管理
- **知识图谱**：NER实体抽取 + 关系抽取 + GraphRAG增强检索
- **知识库管理**：文档上传、解析、向量化存储
- **概念地图**：自动生成知识点关系图谱

#### 👁️ 多模态学习
- **图像分析**：基于GPT-4o Vision的图像理解
- **题目解答**：手写题目识别与解答
- **图文混合**：支持图文混合输入的智能问答

#### 🎨 创意内容生成
- **博客生成**：自动生成技术博客文章
- **播客生成**：TTS语音合成，支持多音色、双主持人
- **漫画生成**：教育漫画自动创作（多种风格）
- **思维导图**：自动生成学习思维导图

#### 🧠 智能教学
- **苏格拉底式教学**：引导式追问、理解评估、深度思考训练
- **角色扮演学习**：模拟面试、答辩、讨论等场景
- **并行教学系统**：多Agent并行提供不同视角的教学

#### 📊 学习管理
- **进度追踪**：学习时长、完成度、知识点掌握情况
- **错题本**：错题收集、分析、智能推荐
- **学习笔记**：AI辅助笔记整理与知识点提取
- **数据仪表板**：可视化学习数据分析

#### 🔍 辅助功能
- **论文搜索**：学术论文检索与引用管理
- **资料发现**：智能推荐相关学习资料
- **文档导出**：支持多种格式导出（PDF、Word、Markdown）
- **编辑器动作**：智能文本编辑辅助

## 🏗️ 技术架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────────┐
│                        前端层 (Vue 3)                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 对话中心 │ │ 多模态   │ │ 知识图谱 │ │ 学习管理 │  ...  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
                            ↕ HTTP/WebSocket
┌─────────────────────────────────────────────────────────────┐
│                      API网关层 (FastAPI)                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ 认证路由 │ │ 对话路由 │ │ Agent路由│ │ 知识路由 │  ...  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                        服务层 (Services)                     │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              Multi-Agent协作系统                        │ │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │ │
│  │  │ 协调者   │→│ 知识Agent│ │ 出题Agent│ │ 教师Agent│  │ │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              增强RAG服务                                │ │
│  │  混合检索 → 重排序 → 引用生成 → 答案生成              │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              知识图谱服务                               │ │
│  │  实体抽取 → 关系抽取 → 图谱构建 → GraphRAG            │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  AI服务 | TTS服务 | 博客服务 | 播客服务 | ...         │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                        数据层                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  MySQL   │ │ ChromaDB │ │  Redis   │ │ 文件存储 │       │
│  │  数据库  │ │ 向量数据库│ │  缓存    │ │  静态文件│       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│                      外部服务                                │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐                    │
│  │ OpenAI   │ │ Edge TTS │ │ 图像生成 │                    │
│  │   API    │ │  语音合成│ │   API    │                    │
│  └──────────┘ └──────────┘ └──────────┘                    │
└─────────────────────────────────────────────────────────────┘
```

### 技术栈

#### 后端技术
- **Web框架**：FastAPI 0.115.0 - 高性能异步Web框架
- **ORM**：SQLAlchemy 2.0.36 - 数据库ORM
- **数据库**：MySQL 8.0 - 关系型数据库
- **向量数据库**：ChromaDB 0.5.0 - 向量存储与检索
- **缓存**：Redis - 会话缓存与任务队列
- **AI框架**：
  - LangChain 0.3.0 - LLM应用开发框架
  - LangGraph 0.2.0 - Agent工作流编排
  - Sentence-Transformers 3.0.0 - 文本向量化
- **检索增强**：
  - rank-bm25 0.2.2 - BM25关键词检索
  - 混合检索（向量+BM25）
  - LLM重排序
- **文档处理**：
  - pypdf 5.1.0 - PDF解析
  - python-docx 1.1.2 - Word文档处理
  - Pillow 11.0.0 - 图像处理

#### 前端技术
- **框架**：Vue 3.5.25 - 渐进式JavaScript框架
- **构建工具**：Vite 7.2.4 - 下一代前端构建工具
- **UI组件库**：Element Plus 2.5.2 - Vue 3组件库
- **状态管理**：Pinia 2.1.7 - Vue状态管理
- **路由**：Vue Router 4.2.5 - 官方路由管理器
- **图表库**：ECharts 6.0.0 - 数据可视化
- **流程图**：Vue Flow 1.48.1 - 流程图与知识图谱可视化
- **HTTP客户端**：Axios 1.6.5 - Promise based HTTP client
- **Markdown渲染**：markdown-it 14.0.0 - Markdown解析器

## 📁 项目结构

```
ai-teacher-main/
├── backed/                      # 后端代码
│   ├── main.py                 # FastAPI应用入口
│   ├── config.py               # 配置文件
│   ├── database.py             # 数据库连接
│   ├── requirements.txt        # Python依赖
│   ├── routers/                # API路由（30个模块）
│   │   ├── auth.py            # 用户认证
│   │   ├── chat.py            # 对话接口
│   │   ├── agent.py           # Multi-Agent系统
│   │   ├── knowledge.py       # 知识库管理
│   │   ├── knowledge_graph.py # 知识图谱
│   │   ├── multimodal.py      # 多模态功能
│   │   ├── blog.py            # 博客生成
│   │   ├── podcast.py         # 播客生成
│   │   ├── podcast_v2.py      # 播客增强版
│   │   ├── comic.py           # 漫画生成
│   │   ├── concept_map.py     # 概念地图
│   │   ├── socratic.py        # 苏格拉底式教学
│   │   ├── roleplay.py        # 角色扮演
│   │   ├── parallel_tutor.py  # 并行教学
│   │   ├── learning_progress.py # 学习进度
│   │   ├── wrong_questions.py # 错题本
│   │   ├── notes.py           # 学习笔记
│   │   ├── dashboard.py       # 数据仪表板
│   │   ├── paper_search.py    # 论文搜索
│   │   ├── document_export.py # 文档导出
│   │   └── ...                # 其他路由
│   ├── services/               # 业务服务（34个模块）
│   │   ├── ai_service.py      # AI服务基础
│   │   ├── enhanced_rag_service.py # 增强RAG
│   │   ├── agent_workflow.py  # Agent工作流
│   │   ├── knowledge_graph_service.py # 知识图谱服务
│   │   ├── multimodal_service.py # 多模态服务
│   │   ├── blog_service.py    # 博客服务
│   │   ├── podcast_service.py # 播客服务
│   │   ├── tts_service.py     # TTS语音合成
│   │   ├── socratic_tutor.py  # 苏格拉底教学
│   │   ├── roleplay_service.py # 角色扮演服务
│   │   ├── vector_store.py    # 向量存储
│   │   └── ...                # 其他服务
│   ├── models/                 # 数据模型
│   ├── schemas/                # Pydantic模式
│   ├── utils/                  # 工具函数
│   ├── evaluation/             # RAG评估系统
│   │   ├── run_eval.py        # 评估运行脚本
│   │   ├── test_cases.json    # 测试用例
│   │   ├── EVAL_GUIDE.md      # 评估指南
│   │   └── results/           # 评估结果
│   └── scripts/                # 脚本工具
├── front/                       # 前端代码
│   ├── src/
│   │   ├── main.js            # Vue应用入口
│   │   ├── App.vue            # 根组件
│   │   ├── router/            # 路由配置
│   │   ├── stores/            # Pinia状态管理
│   │   ├── views/             # 页面组件（30+个）
│   │   │   ├── Chat.vue       # 对话页面
│   │   │   ├── Knowledge.vue  # 知识库管理
│   │   │   ├── KnowledgeGraph.vue # 知识图谱
│   │   │   ├── Multimodal.vue # 多模态学习
│   │   │   ├── Blog.vue       # 博客生成
│   │   │   ├── ComicGeneration.vue # 漫画生成
│   │   │   ├── ConceptMap.vue # 概念地图
│   │   │   ├── Dashboard.vue  # 数据仪表板
│   │   │   └── ...            # 其他页面
│   │   ├── components/        # 可复用组件
│   │   ├── api/               # API接口封装
│   │   ├── utils/             # 工具函数
│   │   └── assets/            # 静态资源
│   ├── package.json           # 前端依赖
│   └── vite.config.js         # Vite配置
├── database/                    # 数据库脚本
│   ├── init.sql               # 初始化脚本
│   ├── update.sql             # 更新脚本
│   └── ...                    # 其他脚本
├── README.md                    # 项目文档
├── 部署指南.md                  # 部署说明
└── .gitignore                   # Git忽略配置
```

## 🚀 快速开始

### 环境要求

- **Python**: 3.9+
- **Node.js**: 20.19.0+ 或 22.12.0+
- **MySQL**: 8.0+
- **Redis**: 6.0+ (可选，用于缓存)

### 后端部署

1. **克隆项目**
```bash
git clone https://github.com/yourusername/ai-teacher.git
cd ai-teacher-main
```

2. **创建虚拟环境**
```bash
cd backed
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置环境变量**

创建 `.env` 文件：
```bash
# 数据库配置
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/ai_teacher

# JWT配置
SECRET_KEY=your-secret-key-change-this-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# AI模型配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_BASE_URL=https://api.openai.com/v1

# 向量数据库配置
VECTOR_DB_PATH=./vector_db
EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

# 功能开关
ENABLE_ENHANCED_RAG=True
ENABLE_AGENT_WORKFLOW=True
MULTIMODAL_ENABLED=True
KNOWLEDGE_GRAPH_ENABLED=True
```

5. **初始化数据库**
```bash
# 创建数据库
mysql -u root -p
CREATE DATABASE ai_teacher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# 运行初始化脚本
mysql -u root -p ai_teacher < ../database/init.sql
```

6. **启动后端服务**
```bash
python main.py
# 或使用 uvicorn
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

后端服务将在 `http://localhost:8000` 启动

### 前端部署

1. **安装依赖**
```bash
cd front
npm install
```

2. **配置API地址**

编辑 `src/api/config.js`：
```javascript
export const API_BASE_URL = 'http://localhost:8000/api/v1'
```

3. **启动开发服务器**
```bash
npm run dev
```

前端服务将在 `http://localhost:5173` 启动

4. **构建生产版本**
```bash
npm run build
```

### 访问系统

- **前端界面**: http://localhost:5173
- **后端API文档**: http://localhost:8000/docs
- **健康检查**: http://localhost:8000/health

### 默认账号

- **管理员**: admin@example.com / admin123
- **测试用户**: test@example.com / test123

## 📚 核心功能详解

### 1. 增强RAG检索系统

**技术特点**：
- 混合检索：向量检索（语义相似度）+ BM25检索（关键词匹配）
- 智能重排序：使用LLM对检索结果进行重排序
- 引用生成：自动生成答案来源引用
- 提示注入防护：防止恶意提示注入攻击

**评估指标**：
- Citation Rate: 87.5%（引用率）
- Hit@k Score: 0.750（检索准确率）
- Faithfulness: 0.750（答案忠实度）
- P95 Latency: <2500ms（95分位延迟）

**使用场景**：
- 知识库问答
- 文档检索
- 学习资料推荐

### 2. Multi-Agent协作系统

**Agent角色**：
1. **协调者Agent**：任务分解、流程控制、结果整合
2. **知识检索Agent**：知识库检索、文档查找
3. **出题Agent**：智能出题、难度控制
4. **学情分析Agent**：学习数据分析、个性化建议
5. **教师Agent**：教学指导、答疑解惑

**工作流程**：
```
用户提问 → 协调者分析 → 分配任务 → 各Agent并行处理 → 结果整合 → 返回答案
```

**技术实现**：
- 基于LangGraph的工作流编排
- Agent间消息传递与状态共享
- 动态任务分配与负载均衡

### 3. 知识图谱系统

**功能特性**：
- **实体抽取**：NER识别知识点、概念、人物等实体
- **关系抽取**：识别实体间的关系（包含、依赖、相关等）
- **图谱构建**：自动构建知识图谱
- **GraphRAG**：基于图谱的增强检索

**可视化**：
- 交互式知识图谱展示
- 节点关系探索
- 路径查询与推理

### 4. 多模态学习

**支持功能**：
- **图像理解**：基于GPT-4o Vision的图像分析
- **手写识别**：手写题目识别与解答
- **图文混合**：支持图文混合输入
- **视觉问答**：针对图像内容的智能问答

**应用场景**：
- 拍照搜题
- 手写作业批改
- 图表分析
- 实验报告解读

### 5. 创意内容生成

#### 博客生成
- 自动生成技术博客文章
- 支持多种风格（技术、科普、教程）
- Markdown格式输出
- 一键发布到CSDN等平台

#### 播客生成
- TTS语音合成
- 支持多音色（男声、女声、儿童）
- 双主持人对话模式
- 背景音乐与音效

#### 漫画生成
- 多种风格（Q版、美漫、水彩、像素）
- 自动剧本生成
- 分镜设计
- 图像生成与合成

### 6. 智能教学系统

#### 苏格拉底式教学
- 引导式追问
- 理解评估
- 深度思考训练
- 个性化反馈

#### 角色扮演学习
- 模拟面试
- 答辩演练
- 小组讨论
- 情景对话

#### 并行教学系统
- 多Agent并行提供不同视角
- 对比学习
- 综合评估

### 7. 学习管理系统

#### 进度追踪
- 学习时长统计
- 完成度追踪
- 知识点掌握情况
- 学习曲线分析

#### 错题本
- 错题自动收集
- 错因分析
- 相似题推荐
- 定期复习提醒

#### 学习笔记
- AI辅助笔记整理
- 知识点自动提取
- 思维导图生成
- 笔记搜索与关联

#### 数据仪表板
- 学习数据可视化
- 多维度分析
- 趋势预测
- 个性化报告

## 🔧 配置说明

### 后端配置 (backed/config.py)

```python
class Settings(BaseSettings):
    # 数据库配置
    DATABASE_URL: str = "mysql+pymysql://root:123456@localhost:3306/ai_teacher"

    # AI模型配置
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    # 向量数据库配置
    VECTOR_DB_TYPE: str = "chroma"
    VECTOR_DB_PATH: str = "./vector_db"
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # 功能开关
    ENABLE_ENHANCED_RAG: bool = True
    ENABLE_AGENT_WORKFLOW: bool = True
    MULTIMODAL_ENABLED: bool = True
    KNOWLEDGE_GRAPH_ENABLED: bool = True
    BLOG_ENABLED: bool = True
    PODCAST_ENABLED: bool = True
```

### 前端配置 (front/vite.config.js)

```javascript
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

## 📊 性能指标

### RAG检索性能

| 配置 | Citation Rate | Hit Score | Faithfulness | P95 Latency |
|------|---------------|-----------|--------------|-------------|
| Pure LLM | 0% | 0.125 | 0.000 | 1500ms |
| Basic RAG | 75% | 0.625 | 0.625 | 2200ms |
| Enhanced RAG | 87.5% | 0.750 | 0.750 | 2500ms |

### 系统性能

- **并发用户数**: 100+
- **平均响应时间**: <2s
- **文档处理速度**: 10MB/s
- **向量检索速度**: <100ms
- **Agent协作延迟**: <500ms

## 🧪 测试与评估

### RAG评估系统

项目包含完整的RAG评估框架，支持：
- 32个测试用例（概念、功能、对抗性）
- 多维度评估指标
- 自动化测试流程
- 详细的评估报告

**运行评估**：
```bash
cd backed
python evaluation/run_eval.py --config all
```

**查看结果**：
- `evaluation/results/results_summary.csv` - 汇总结果
- `evaluation/results/cases_detail_*.csv` - 详细结果
- `evaluation/EVAL_GUIDE.md` - 评估指南

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

### 开发流程

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 代码规范

- Python: PEP 8
- JavaScript: ESLint + Prettier
- 提交信息: Conventional Commits

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 👥 团队

- **项目负责人**: [Your Name]
- **后端开发**: [Backend Team]
- **前端开发**: [Frontend Team]
- **AI算法**: [AI Team]

## 📞 联系方式

- **Email**: contact@aiteacher.com
- **GitHub**: https://github.com/yourusername/ai-teacher
- **文档**: https://docs.aiteacher.com

## 🙏 致谢

感谢以下开源项目：
- [FastAPI](https://fastapi.tiangolo.com/)
- [Vue.js](https://vuejs.org/)
- [LangChain](https://www.langchain.com/)
- [ChromaDB](https://www.trychroma.com/)
- [Element Plus](https://element-plus.org/)

## 📝 更新日志

### v2.0.0 (2024-01-17)
- ✨ 新增Multi-Agent协作系统
- ✨ 新增知识图谱功能
- ✨ 新增多模态学习支持
- ✨ 新增并行教学系统
- 🔧 优化RAG检索性能
- 🐛 修复若干已知问题

### v1.0.0 (2023-12-03)
- 🎉 首次发布
- ✨ 基础RAG检索系统
- ✨ 对话功能
- ✨ 知识库管理
- ✨ 学习进度追踪

---

⭐ 如果这个项目对你有帮助，请给我们一个 Star！
