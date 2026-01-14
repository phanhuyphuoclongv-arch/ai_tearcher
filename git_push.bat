@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo   Git 提交脚本 - 推送到 Gitee
echo ========================================
echo.

echo [1/5] 检查 Git 状态...
git status --short
echo.

echo [2/5] 添加所有修改的文件...
git add .
echo 已添加所有文件
echo.

echo [3/5] 检查暂存区...
git status --short
echo.

echo [4/5] 提交更改...
git commit -m "全面功能升级 - BlogStudio引用管理 AdminConsole MindmapStudio等

修改的文件:
- backed/init_database.py
- backed/main.py
- backed/routers/blog.py, chat.py
- backed/services/ai_service.py, discover_service.py, knowledge_graph_service.py
- backed/services/podcast_service_v2.py, roleplay_service.py, smart_chat_service.py, tts_service.py
- front/package.json, package-lock.json
- front/src/api/index.js, router/index.js
- front/src/views/BlogStudio.vue, ChatStudio.vue, ConceptMap.vue, KnowledgeGraph.vue, Layout.vue

新增的文件:
- backed/routers/admin_agent.py, paper_search.py
- backed/services/admin_agent_service.py, citation_agent_service.py, paper_search_service.py
- front/src/views/AdminConsole.vue, MindmapStudio.vue

功能更新:
- BlogStudio学术论文写作系统: 外部论文检索、CSL引用格式化、Citation Agent、Evidence Rail、References区
- AdminConsole管理员控制台
- MindmapStudio思维导图工作室
- 多项Bug修复和优化

Generated with Claude Code"
echo.

echo [5/5] 推送到远程仓库...
git push origin master
echo.

echo ========================================
echo   完成!
echo ========================================
echo.
echo 如果推送失败，请检查网络连接或Git凭据
pause
