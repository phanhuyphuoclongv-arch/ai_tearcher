from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from config import settings
from routers import auth, chat, knowledge, course, question, user_management, study, blog, podcast, roleplay, discover, concept_map, multimodal, agent, socratic, evaluation, learning_progress, wrong_questions, notes, notifications, dashboard, comic, knowledge_graph
from routers import podcast_v2, admin_agent, paper_search, editor_action, document_export, parallel_tutor

app = FastAPI(
    title="AI智能助教系统 (Agentic RAG)",
    description="基于大模型的智能助教平台API - 增强RAG + Agent工作流",
    version="2.0.0"
)

# 配置静态文件服务（用于音频文件）
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
audio_dir = static_dir / "audio"
audio_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加请求日志中间件（调试用）
@app.middleware("http")
async def log_requests(request: Request, call_next):
    print(f"[请求] {request.method} {request.url.path}")
    response = await call_next(request)
    print(f"[响应] {request.url.path} -> {response.status_code}")
    return response

# 注册路由
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(knowledge.router, prefix=settings.API_PREFIX)
app.include_router(course.router, prefix=settings.API_PREFIX)
app.include_router(question.router, prefix=settings.API_PREFIX)
app.include_router(user_management.router, prefix=settings.API_PREFIX)
app.include_router(study.router, prefix=settings.API_PREFIX)  # 新增学习工作流
app.include_router(blog.router, prefix=settings.API_PREFIX)  # 博客生成功能
app.include_router(podcast.router, prefix=settings.API_PREFIX)  # 播客生成功能
app.include_router(podcast_v2.router, prefix=settings.API_PREFIX)  # 播客V2增强版（多音色、双主持人）
app.include_router(roleplay.router, prefix=settings.API_PREFIX)  # 角色扮演学习功能
app.include_router(discover.router, prefix=settings.API_PREFIX)  # 资料发现功能
app.include_router(concept_map.router, prefix=settings.API_PREFIX)  # 概念地图功能
app.include_router(multimodal.router, prefix=settings.API_PREFIX)  # 多模态功能（看图说话）
app.include_router(agent.router, prefix=settings.API_PREFIX)  # Multi-Agent协作系统
app.include_router(socratic.router, prefix=settings.API_PREFIX)  # 苏格拉底式追问教学
app.include_router(evaluation.router, prefix=settings.API_PREFIX)  # RAG评测体系
app.include_router(learning_progress.router, prefix=settings.API_PREFIX)  # 学习进度追踪
app.include_router(wrong_questions.router, prefix=settings.API_PREFIX)  # 错题本
app.include_router(notes.router, prefix=settings.API_PREFIX)  # 学习笔记
app.include_router(notifications.router, prefix=settings.API_PREFIX)  # 实时通知
app.include_router(dashboard.router, prefix=settings.API_PREFIX)  # 数据统计仪表板
app.include_router(comic.router, prefix=settings.API_PREFIX)  # 漫画生成功能
app.include_router(knowledge_graph.router, prefix=settings.API_PREFIX)  # 知识图谱功能
app.include_router(admin_agent.router, prefix=settings.API_PREFIX)  # 管理员智能体
app.include_router(paper_search.router, prefix=settings.API_PREFIX)  # 论文搜索与引用
app.include_router(editor_action.router, prefix=settings.API_PREFIX)  # 编辑器动作系统
app.include_router(document_export.router, prefix=settings.API_PREFIX)  # 文档导出功能
app.include_router(parallel_tutor.router, prefix=settings.API_PREFIX)  # 多Agent并行教学系统


@app.get("/")
async def root():
    return {
        "message": "AI智能助教系统API (Agentic RAG)",
        "version": "2.0.0",
        "features": {
            "enhanced_rag": getattr(settings, 'ENABLE_ENHANCED_RAG', True),
            "agent_workflow": getattr(settings, 'ENABLE_AGENT_WORKFLOW', True),
            "blog_generation": getattr(settings, 'BLOG_ENABLED', True),
            "podcast_generation": getattr(settings, 'PODCAST_ENABLED', True),
            "roleplay_learning": getattr(settings, 'ROLEPLAY_ENABLED', True)
        },
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "2.0.1"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
