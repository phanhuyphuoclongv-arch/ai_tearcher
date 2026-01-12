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
    params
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
    data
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
