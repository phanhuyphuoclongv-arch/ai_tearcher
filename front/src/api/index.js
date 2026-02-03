import request from '../utils/request'

// 用户注册
export function register(data) {
  return request({
    url: '/auth/register',
    method: 'post',
    data
  })
}

// 用户登录
export function login(data) {
  return request({
    url: '/auth/login',
    method: 'post',
    data
  })
}

// 获取当前用户信息
export function getUserInfo() {
  return request({
    url: '/auth/me',
    method: 'get'
  })
}

// 更新用户信息
export function updateUserInfo(data) {
  return request({
    url: '/auth/me',
    method: 'put',
    data
  })
}

// AI对话
export function chat(data) {
  return request({
    url: '/chat/',
    method: 'post',
    data
  })
}

// 获取对话历史
export function getChatHistory(params) {
  return request({
    url: '/chat/history',
    method: 'get',
    params
  })
}

// 获取课程列表
export function getCourses(params) {
  return request({
    url: '/courses/',
    method: 'get',
    params
  })
}

// 获取课程详情
export function getCourseDetail(id) {
  return request({
    url: `/courses/${id}`,
    method: 'get'
  })
}

// 获取章节列表
export function getChapters(courseId) {
  return request({
    url: `/courses/${courseId}/chapters`,
    method: 'get'
  })
}

// 获取题目列表
export function getQuestions(params) {
  return request({
    url: '/questions/',
    method: 'get',
    params
  })
}

// 提交答案
export function submitAnswer(data) {
  return request({
    url: '/questions/practice',
    method: 'post',
    data
  })
}

// 上传知识库文档
export function uploadDocument(formData) {
  return request({
    url: '/knowledge/upload',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 获取知识库文档列表
export function getDocuments(params) {
  return request({
    url: '/knowledge/documents',
    method: 'get',
    params
  })
}

// 删除知识库文档
export function deleteDocument(id) {
  return request({
    url: `/knowledge/documents/${id}`,
    method: 'delete'
  })
}

// ==================== 用户管理 ====================

// 获取用户列表
export function getUsers(params) {
  return request({
    url: '/user-management/users',
    method: 'get',
    params
  })
}

// 获取用户详情
export function getUserDetail(id) {
  return request({
    url: `/user-management/users/${id}`,
    method: 'get'
  })
}

// 创建用户
export function createUser(data) {
  return request({
    url: '/user-management/users',
    method: 'post',
    data
  })
}

// 更新用户信息
export function updateUser(id, data) {
  return request({
    url: `/user-management/users/${id}`,
    method: 'put',
    data
  })
}

// 删除用户
export function deleteUser(id) {
  return request({
    url: `/user-management/users/${id}`,
    method: 'delete'
  })
}

// 重置用户密码
export function resetUserPassword(id, newPassword) {
  return request({
    url: `/user-management/users/${id}/reset-password`,
    method: 'post',
    params: { new_password: newPassword }
  })
}

// 启用/禁用用户
export function toggleUserStatus(id) {
  return request({
    url: `/user-management/users/${id}/toggle-status`,
    method: 'post'
  })
}

// 导出用户数据
export function exportUsers(params) {
  return request({
    url: '/user-management/users/export/csv',
    method: 'get',
    params,
    responseType: 'blob'
  })
}

// ==================== 角色扮演学习 ====================

// 开始角色扮演会话
export function startRoleplay(data) {
  return request({
    url: '/roleplay/start',
    method: 'post',
    data
  })
}

// 处理对话轮次
export function turnRoleplay(data) {
  return request({
    url: '/roleplay/turn',
    method: 'post',
    data
  })
}

// 结束角色扮演会话
export function endRoleplay(data) {
  return request({
    url: '/roleplay/end',
    method: 'post',
    data
  })
}

// ==================== 资料发现 ====================

// 推荐资料
export function discoverSources(params) {
  return request({
    url: '/discover',
    method: 'get',
    params
  })
}

// ==================== 概念地图 ====================

// 重建概念地图
export function rebuildConceptMap(data) {
  return request({
    url: '/concept-map/rebuild',
    method: 'post',
    data
  })
}

// 获取概念地图
export function getConceptMap(params) {
  return request({
    url: '/concept-map',
    method: 'get',
    params
  })
}

// 生成示例数据(仅用于演示/测试)
export function seedSampleData() {
  return request({
    url: '/concept-map/seed-sample',
    method: 'post'
  })
}

// 获取节点详情
export function getNodeDetail(nodeId) {
  return request({
    url: `/concept-map/node/${nodeId}`,
    method: 'get'
  })
}

// ==================== 多模态功能 ====================

// 分析图片
export function analyzeImage(formData) {
  return request({
    url: '/multimodal/analyze',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 60000
  })
}

// 解答图片题目
export function solveImageQuestion(formData) {
  return request({
    url: '/multimodal/solve-question',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 60000
  })
}

// 批改手写答案
export function gradeHandwriting(formData) {
  return request({
    url: '/multimodal/grade-handwriting',
    method: 'post',
    data: formData,
    headers: {
      'Content-Type': 'multipart/form-data'
    },
    timeout: 60000
  })
}

// 多模态对话
export function multimodalChat(data) {
  return request({
    url: '/multimodal/chat',
    method: 'post',
    data,
    timeout: 60000
  })
}

// ==================== 苏格拉底式教学 ====================

// 开始苏格拉底对话
export function startSocraticSession(data) {
  return request({
    url: '/socratic/start',
    method: 'post',
    data
  })
}

// 回复苏格拉底对话
export function respondSocratic(data) {
  return request({
    url: '/socratic/respond',
    method: 'post',
    data
  })
}

// 揭示答案
export function revealSocraticAnswer(data) {
  return request({
    url: '/socratic/reveal',
    method: 'post',
    data
  })
}

// 获取苏格拉底会话状态
export function getSocraticSession(sessionId) {
  return request({
    url: `/socratic/session/${sessionId}`,
    method: 'get'
  })
}

// ==================== Multi-Agent系统 ====================

// Agent智能查询
export function agentQuery(data) {
  return request({
    url: '/agent/query',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 获取Agent状态
export function getAgentStatus() {
  return request({
    url: '/agent/status',
    method: 'get'
  })
}

// Agent解释概念
export function agentExplain(data) {
  return request({
    url: '/agent/explain',
    method: 'post',
    data
  })
}

// Agent生成测验
export function agentGenerateQuiz(data) {
  return request({
    url: '/agent/generate-quiz',
    method: 'post',
    data
  })
}

// 获取学习画像
export function getLearningProfile(userId) {
  return request({
    url: `/agent/learning-profile/${userId}`,
    method: 'get'
  })
}

// ==================== 知识图谱 ====================

// 构建知识图谱
export function buildKnowledgeGraph(data) {
  return request({
    url: '/knowledge-graph/build',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 获取知识图谱
export function getKnowledgeGraph(params) {
  return request({
    url: '/knowledge-graph',
    method: 'get',
    params,
    timeout: 180000  // 增加到3分钟，因为LLM生成需要时间
  })
}

// 搜索知识图谱实体
export function searchKGEntities(params) {
  return request({
    url: '/knowledge-graph/search',
    method: 'get',
    params
  })
}

// 获取实体关系
export function getEntityRelations(entityId, params) {
  return request({
    url: `/knowledge-graph/entity/${entityId}/relations`,
    method: 'get',
    params
  })
}

// GraphRAG查询
export function graphRAGQuery(data) {
  return request({
    url: '/knowledge-graph/query',
    method: 'post',
    data,
    timeout: 60000
  })
}

// 从文本抽取知识图谱
export function extractKnowledgeGraph(data) {
  return request({
    url: '/knowledge-graph/extract',
    method: 'post',
    data,
    timeout: 120000
  })
}

// AI生成知识图谱（从文本抽取）
export function generateKnowledgeGraph(data) {
  return request({
    url: '/knowledge-graph/extract',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 生成思维导图
export function generateMindmap(data) {
  return request({
    url: '/knowledge-graph/mindmap',
    method: 'post',
    data,
    timeout: 60000
  })
}

// 展开实体详情
export function expandKGEntity(data) {
  return request({
    url: '/knowledge-graph/expand',
    method: 'post',
    data,
    timeout: 30000
  })
}

// 获取课程知识图谱
export function getCourseKnowledgeGraph(courseId, params) {
  return request({
    url: `/knowledge-graph/course/${courseId}`,
    method: 'get',
    params,
    timeout: 120000
  })
}

// 获取实体和关系类型
export function getKGTypes() {
  return request({
    url: '/knowledge-graph/types',
    method: 'get'
  })
}

// ==================== RAG评测 ====================

// 快速评测
export function quickEvaluate(data) {
  return request({
    url: '/evaluation/quick-evaluate',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 批量评测
export function batchEvaluate(data) {
  return request({
    url: '/evaluation/batch-evaluate',
    method: 'post',
    data,
    timeout: 300000
  })
}

// 获取评测指标列表
export function getEvaluationMetrics() {
  return request({
    url: '/evaluation/metrics',
    method: 'get'
  })
}

// ==================== 学习进度追踪 ====================

// 记录学习进度
export function createProgress(data) {
  return request({
    url: '/learning-progress/detail',
    method: 'post',
    data
  })
}

// 获取课程学习进度
export function getCourseProgress(courseId, chapterId) {
  return request({
    url: '/learning-progress/detail/' + courseId,
    method: 'get',
    params: { chapter_id: chapterId }
  })
}

// 获取学习进度概览
export function getProgressOverview() {
  return request({
    url: '/learning-progress/overview',
    method: 'get'
  })
}

// 更新学习进度
export function updateProgress(progressId, data) {
  return request({
    url: '/learning-progress/detail/' + progressId,
    method: 'put',
    data
  })
}

// 学习打卡
export function checkin(data) {
  return request({
    url: '/learning-progress/checkin',
    method: 'post',
    data
  })
}

// 获取打卡统计
export function getCheckinStats() {
  return request({
    url: '/learning-progress/checkin/stats',
    method: 'get'
  })
}

// 获取打卡历史
export function getCheckinHistory(limit) {
  return request({
    url: '/learning-progress/checkin/history',
    method: 'get',
    params: { limit }
  })
}



// ==================== 错题本 ====================

// 添加错题
export function addWrongQuestion(data) {
  return request({
    url: '/wrong-questions/',
    method: 'post',
    data
  })
}

// 获取错题列表
export function getWrongQuestions(params) {
  return request({
    url: '/wrong-questions/',
    method: 'get',
    params
  })
}

// 获取错题统计
export function getWrongQuestionStats() {
  return request({
    url: '/wrong-questions/stats',
    method: 'get'
  })
}

// 更新错题
export function updateWrongQuestion(wrongId, data) {
  return request({
    url: '/wrong-questions/' + wrongId,
    method: 'put',
    data
  })
}

// 删除错题
export function deleteWrongQuestion(wrongId) {
  return request({
    url: '/wrong-questions/' + wrongId,
    method: 'delete'
  })
}

// 练习错题
export function practiceWrongQuestion(wrongId, userAnswer) {
  return request({
    url: '/wrong-questions/practice/' + wrongId,
    method: 'post',
    data: { user_answer: userAnswer }
  })
}

// ==================== 错题本AI增强功能 ====================

// AI生成相似题目
export function generateSimilarQuestions(wrongId, data) {
  return request({
    url: '/wrong-questions/' + wrongId + '/generate-similar',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI生成复习计划
export function generateReviewPlan(data) {
  return request({
    url: '/wrong-questions/review-plan',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI薄弱知识点分析
export function getWeaknessAnalysis(params) {
  return request({
    url: '/wrong-questions/weakness-analysis',
    method: 'get',
    params,
    timeout: 60000
  })
}

// AI苏格拉底式引导 - 开始
export function startSocraticTutor(wrongId, data) {
  return request({
    url: '/wrong-questions/' + wrongId + '/socratic-tutor',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI苏格拉底式引导 - 继续对话
export function continueSocraticTutor(data) {
  return request({
    url: '/wrong-questions/socratic-continue',
    method: 'post',
    data,
    timeout: 60000
  })
}



// ==================== 学习笔记 ====================

export function createNote(data) {
  return request({
    url: '/notes/',
    method: 'post',
    data
  })
}

export function getNotes(params) {
  return request({
    url: '/notes/',
    method: 'get',
    params
  })
}

export function getNote(noteId) {
  return request({
    url: '/notes/' + noteId,
    method: 'get'
  })
}

export function updateNote(noteId, data) {
  return request({
    url: '/notes/' + noteId,
    method: 'put',
    data
  })
}

export function deleteNote(noteId) {
  return request({
    url: '/notes/' + noteId,
    method: 'delete'
  })
}

// ==================== 笔记AI增强功能 ====================

// AI生成摘要
export function summarizeNote(noteId, data) {
  return request({
    url: '/notes/' + noteId + '/summarize',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI优化润色笔记
export function optimizeNote(noteId, data) {
  return request({
    url: '/notes/' + noteId + '/optimize',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI生成标签
export function generateNoteTags(noteId, data) {
  return request({
    url: '/notes/' + noteId + '/generate-tags',
    method: 'post',
    data,
    timeout: 60000
  })
}

// AI生成思维导图
export function generateNoteMindmap(noteId, data) {
  return request({
    url: '/notes/' + noteId + '/mindmap',
    method: 'post',
    data,
    timeout: 60000
  })
}

// 应用优化后的内容
export function applyOptimizedContent(noteId) {
  return request({
    url: '/notes/' + noteId + '/apply-optimized',
    method: 'post'
  })
}

// ==================== 实时通知 ====================

export function getNotifications(params) {
  return request({
    url: '/notifications/',
    method: 'get',
    params
  })
}

export function markAsRead(notifyId) {
  return request({
    url: '/notifications/' + notifyId + '/read',
    method: 'put'
  })
}

export function markAllRead() {
  return request({
    url: '/notifications/read-all',
    method: 'put'
  })
}

export function getUnreadCount() {
  return request({
    url: '/notifications/unread-count',
    method: 'get'
  })
}

// ==================== 数据统计仪表板 ====================

export function getDashboardOverview(timePeriod = 'week') {
  return request({
    url: '/dashboard/overview',
    method: 'get',
    params: { time_period: timePeriod }
  })
}

export function getDashboardCourseProgress() {
  return request({
    url: '/dashboard/course-progress',
    method: 'get'
  })
}

// 获取薄弱知识点
export function getWeakPoints(limit = 6) {
  return request({
    url: '/dashboard/weak-points',
    method: 'get',
    params: { limit }
  })
}

// 获取AI学习建议
export function getAISuggestions() {
  return request({
    url: '/dashboard/suggestions',
    method: 'get'
  })
}



// 加入学习课程
export function enrollCourse(courseId) {
  return request({
    url: '/courses/' + courseId + '/enroll',
    method: 'post'
  })
}

// 取消学习课程
export function unenrollCourse(courseId) {
  return request({
    url: '/courses/' + courseId + '/enroll',
    method: 'delete'
  })
}

// 检查是否已加入课程
export function checkEnrollment(courseId) {
  return request({
    url: '/courses/' + courseId + '/enroll',
    method: 'get'
  })
}

// ==================== 漫画生成 ====================

// 获取漫画风格列表
export function getComicStyles() {
  return request({
    url: '/comic/styles',
    method: 'get'
  })
}

// 生成知识点漫画
export function generateComic(data) {
  return request({
    url: '/comic/generate',
    method: 'post',
    data,
    timeout: 300000  // 5分钟超时
  })
}

// 获取漫画生成历史
export function getComicHistory(params) {
  return request({
    url: '/comic/history',
    method: 'get',
    params
  })
}

// 获取漫画详情
export function getComicDetail(comicId) {
  return request({
    url: '/comic/' + comicId,
    method: 'get',
    timeout: 60000  // 60秒超时，漫画生成需要较长时间
  })
}

// 删除漫画
export function deleteComic(comicId) {
  return request({
    url: '/comic/' + comicId,
    method: 'delete'
  })
}

// ==================== 智能对话系统 ====================

// 智能对话（结构化输出）
export function smartChat(data) {
  return request({
    url: '/chat/smart',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 获取问题类型和深度选项
export function getChatTypes() {
  return request({
    url: '/chat/smart/types',
    method: 'get'
  })
}

// 获取用户学习画像
export function getUserProfile() {
  return request({
    url: '/chat/profile',
    method: 'get'
  })
}

// 更新用户学习画像
export function updateUserProfile(data) {
  return request({
    url: '/chat/profile',
    method: 'put',
    data
  })
}

// ==================== 论文搜索与引用 ====================

// 搜索论文
export function searchPapers(data) {
  return request({
    url: '/papers/search',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，学术API响应较慢
  })
}

// 为段落/声明查找引用
export function findCitationsForClaim(data) {
  return request({
    url: '/papers/find-citations',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，学术API响应较慢
  })
}

// 格式化引用
export function formatCitations(data) {
  return request({
    url: '/papers/format',
    method: 'post',
    data
  })
}

// 导出BibTeX
export function exportBibtex(papers) {
  return request({
    url: '/papers/export-bibtex',
    method: 'post',
    data: papers
  })
}

// 通过DOI获取论文
export function getPaperByDoi(doi) {
  return request({
    url: '/papers/doi/' + encodeURIComponent(doi),
    method: 'get'
  })
}

// 获取支持的引用格式
export function getCitationStyles() {
  return request({
    url: '/papers/citation-styles',
    method: 'get'
  })
}

// 为段落查找引用（一键找引用）
export function findCitationsForParagraph(data) {
  return request({
    url: '/papers/workflow/find-for-paragraph',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 处理文档引用
export function processDocumentCitations(data) {
  return request({
    url: '/papers/workflow/process-document',
    method: 'post',
    data,
    timeout: 180000
  })
}

// 分析段落引用状态
export function analyzeParagraphs(data) {
  return request({
    url: '/papers/workflow/analyze-paragraphs',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI分析需要较长时间
  })
}

// ==================== 编辑器动作 API ====================

// 生成改写动作
export function generateRewriteAction(data) {
  return request({
    url: '/editor/action/rewrite',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI生成需要较长时间
  })
}

// 生成扩写动作
export function generateExpandAction(data) {
  return request({
    url: '/editor/action/expand',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI生成需要较长时间
  })
}

// 生成精简动作
export function generateCondenseAction(data) {
  return request({
    url: '/editor/action/condense',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI生成需要较长时间
  })
}

// 生成学术化动作
export function generateAcademicAction(data) {
  return request({
    url: '/editor/action/academic',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI生成需要较长时间
  })
}

// 块级AI问答
export function askBlockAI(data) {
  return request({
    url: '/editor/action/ask-ai',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 生成图表
export function generateChart(data) {
  return request({
    url: '/editor/action/generate-chart',
    method: 'post',
    data,
    timeout: 120000  // 增加到120秒，AI生成图表需要较长时间
  })
}

// 大纲转正文
export function outlineToContent(data) {
  return request({
    url: '/editor/action/outline-to-content',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 批量执行动作
export function batchActions(actions) {
  return request({
    url: '/editor/action/batch',
    method: 'post',
    data: actions
  })
}

// ==================== 文档导出 ====================

// 获取支持的导出格式
export function getExportFormats() {
  return request({
    url: '/export/formats',
    method: 'get'
  })
}

// 导出为Markdown
export function exportMarkdown(data) {
  return request({
    url: '/export/markdown',
    method: 'post',
    data,
    responseType: 'blob'
  })
}

// 导出为HTML
export function exportHtml(data) {
  return request({
    url: '/export/html',
    method: 'post',
    data,
    responseType: 'blob'
  })
}

// 导出为Word
export function exportWord(data) {
  return request({
    url: '/export/word',
    method: 'post',
    data,
    responseType: 'blob'
  })
}

// 导出为LaTeX
export function exportLatex(data) {
  return request({
    url: '/export/latex',
    method: 'post',
    data,
    responseType: 'blob'
  })
}

// ==================== 多Agent并行教学系统 ====================

// 并行教学
export function parallelTeach(data) {
  return request({
    url: '/parallel-tutor/teach',
    method: 'post',
    data,
    timeout: 120000
  })
}

// 获取并行教学系统状态
export function getParallelTutorStatus() {
  return request({
    url: '/parallel-tutor/status',
    method: 'get'
  })
}

// 仅获取知识讲解
export function getKnowledgeOnly(topic, courseId) {
  return request({
    url: '/parallel-tutor/knowledge-only',
    method: 'post',
    params: { topic, course_id: courseId },
    timeout: 120000  // 增加到120秒，因为RAG检索+AI生成需要较长时间
  })
}

// 仅生成练习题
export function getQuizOnly(topic, count, difficulty) {
  return request({
    url: '/parallel-tutor/quiz-only',
    method: 'post',
    params: { topic, count, difficulty },
    timeout: 120000  // 增加到120秒，因为AI生成题目需要较长时间
  })
}

// 批改答案
export function gradeAnswers(data) {
  return request({
    url: '/parallel-tutor/grade',
    method: 'post',
    data,
    timeout: 90000  // 增加到90秒，AI批改和生成解析需要时间
  })
}

// 推荐同类型巩固题目
export function recommendSimilarQuestions(data) {
  return request({
    url: '/parallel-tutor/recommend-similar',
    method: 'post',
    data,
    timeout: 90000  // 增加到90秒，AI生成巩固题目需要时间
  })
}

// 生成教学总结
export function generateTutorSummary(data) {
  return request({
    url: '/parallel-tutor/tutor-summary',
    method: 'post',
    data,
    timeout: 90000  // 增加到90秒，AI生成教学总结需要时间
  })
}


// Force reload
