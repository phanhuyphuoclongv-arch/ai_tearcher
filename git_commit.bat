@echo off
chcp 65001 >nul
cd /d %~dp0

echo ========================================
echo   Git 提交脚本
echo ========================================
echo.

echo [1/4] 检查 Git 状态...
git status --short

echo.
echo [2/4] 添加修改的文件...
git add backed/main.py
git add backed/routers/blog.py
git add backed/routers/chat.py
git add backed/routers/paper_search.py
git add backed/services/ai_service.py
git add backed/services/citation_agent_service.py
git add backed/services/paper_search_service.py
git add backed/services/discover_service.py
git add backed/services/knowledge_graph_service.py
git add backed/services/podcast_service_v2.py
git add backed/services/roleplay_service.py
git add backed/services/smart_chat_service.py
git add backed/services/tts_service.py
git add front/src/views/BlogStudio.vue
git add front/src/views/ChatStudio.vue
git add front/src/views/ConceptMap.vue
git add front/src/views/KnowledgeGraph.vue
git add front/src/views/Layout.vue
git add front/src/views/AdminConsole.vue
git add front/src/views/MindmapStudio.vue
git add front/src/router/index.js
git add front/src/api/index.js
git add front/package.json
git add front/package-lock.json
git add backed/routers/admin_agent.py
git add backed/services/admin_agent_service.py
git add start.bat

echo.
echo [3/4] 提交更改...
git commit -m "BlogStudio学术论文写作系统升级 - 引用管理功能

新增功能:
- 外部论文检索: Semantic Scholar/OpenAlex/Crossref/arXiv四大数据源
- CSL-JSON引用格式化: 支持APA/IEEE/GB/T 7714/BibTeX格式
- Citation Agent系统: 5个Agent协作的引用管理工作流
- 左侧面板升级: 外部文献Tab和引用库
- 一键找引用: 为段落自动搜索相关论文
- Evidence Rail: 段落级引用状态指示器
- Citation Card: 悬浮卡片显示引用详情
- References区: 格式切换/复制/导出BibTeX
- 质量面板升级: 引用质量统计和分布可视化
- AdminConsole: 管理员控制台
- MindmapStudio: 思维导图工作室

后端新增:
- backed/routers/paper_search.py: 论文搜索API
- backed/services/paper_search_service.py: 多源论文检索服务
- backed/services/citation_agent_service.py: Citation Agent服务
- backed/routers/admin_agent.py: 管理员Agent路由
- backed/services/admin_agent_service.py: 管理员Agent服务

前端更新:
- front/src/views/BlogStudio.vue: 学术论文写作系统
- front/src/router/index.js: 添加blog-studio路由

Generated with Claude Code"

echo.
echo [4/4] 推送到远程仓库...
git push origin master

echo.
echo ========================================
echo   完成!
echo ========================================
pause
