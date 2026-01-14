<template>
  <div class="parallel-tutor-page">
    <!-- 顶部标题区域 -->
    <div class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <el-icon><Connection /></el-icon>
          多Agent并行教学系统
        </h1>
        <p class="page-subtitle">Knowledge Agent + Quiz Agent 并行协作，Tutor Agent 整合教学</p>
      </div>
      <div class="header-actions">
        <el-button @click="showSystemStatus" type="info" plain>
          <el-icon><Monitor /></el-icon>
          系统状态
        </el-button>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-section">
      <el-card shadow="hover" class="input-card">
        <div class="input-form">
          <el-input
            v-model="userQuery"
            type="textarea"
            :rows="3"
            placeholder="请输入您想学习的主题，例如：请帮我讲解梯度下降算法，并出几道练习题"
            class="query-input"
            @keyup.ctrl.enter="handleSubmit"
          />
          <div class="input-options">
            <div class="option-group">
              <span class="option-label">难度:</span>
              <el-radio-group v-model="difficulty" size="small">
                <el-radio-button value="easy">简单</el-radio-button>
                <el-radio-button value="medium">中等</el-radio-button>
                <el-radio-button value="hard">困难</el-radio-button>
              </el-radio-group>
            </div>
            <div class="option-group">
              <span class="option-label">题目数量:</span>
              <el-input-number v-model="questionCount" :min="1" :max="10" size="small" />
            </div>
            <div class="option-group">
              <span class="option-label">关联课程:</span>
              <el-select v-model="selectedCourseId" placeholder="选择课程(可选)" clearable size="small" style="width: 180px;">
                <el-option
                  v-for="course in courses"
                  :key="course.id"
                  :label="course.title"
                  :value="course.id"
                />
              </el-select>
            </div>
            <el-button type="primary" @click="handleSubmit" :loading="loading" :disabled="!userQuery.trim()">
              <el-icon><Promotion /></el-icon>
              开始教学
            </el-button>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 执行状态 -->
    <div class="execution-status" v-if="loading || executionInfo.agents_used.length > 0">
      <el-card shadow="never" class="status-card">
        <div class="status-content">
          <div class="agents-status">
            <span class="status-label">Agent执行状态:</span>
            <el-tag
              v-for="agent in allAgents"
              :key="agent"
              :type="getAgentTagType(agent)"
              effect="plain"
              class="agent-tag"
            >
              <el-icon v-if="loading && isAgentRunning(agent)" class="is-loading"><Loading /></el-icon>
              <el-icon v-else-if="executionInfo.agents_used.includes(agent)"><CircleCheck /></el-icon>
              {{ agent }}
            </el-tag>
          </div>
          <div class="execution-time" v-if="executionInfo.execution_time_ms > 0">
            <el-icon><Timer /></el-icon>
            执行耗时: {{ executionInfo.execution_time_ms.toFixed(0) }}ms
          </div>
        </div>
      </el-card>
    </div>

    <!-- 主内容区域：左右分栏 -->
    <div class="main-content" v-if="hasResult">
      <!-- 左侧：知识讲解 -->
      <div class="left-panel">
        <el-card shadow="hover" class="panel-card knowledge-card">
          <template #header>
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><Reading /></el-icon>
                <span>知识讲解</span>
              </div>
              <el-tag v-if="leftPanel.confidence > 0" type="success" size="small">
                置信度: {{ (leftPanel.confidence * 100).toFixed(0) }}%
              </el-tag>
            </div>
          </template>

          <div class="panel-content" v-loading="loading && !leftPanel.content">
            <div v-if="leftPanel.error" class="error-message">
              <el-alert :title="leftPanel.error" type="error" show-icon :closable="false" />
            </div>
            <div v-else-if="leftPanel.content" class="knowledge-content" v-html="renderedKnowledge"></div>
            <el-empty v-else description="等待知识生成..." />
          </div>

          <!-- 来源引用 -->
          <div class="sources-section" v-if="leftPanel.sources && leftPanel.sources.length > 0">
            <el-divider content-position="left">
              <el-icon><Document /></el-icon>
              参考来源
            </el-divider>
            <div class="sources-list">
              <el-tag
                v-for="(source, index) in leftPanel.sources"
                :key="index"
                type="info"
                effect="plain"
                class="source-tag"
              >
                {{ source.title || `来源${index + 1}` }}
                <span v-if="source.score" class="source-score">({{ (source.score * 100).toFixed(0) }}%)</span>
              </el-tag>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：练习题 -->
      <div class="right-panel">
        <el-card shadow="hover" class="panel-card quiz-card">
          <template #header>
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><EditPen /></el-icon>
                <span>练习题目</span>
              </div>
              <div class="difficulty-tags" v-if="rightPanel.difficulty_distribution">
                <el-tag size="small" type="success" v-if="rightPanel.difficulty_distribution.easy">
                  简单: {{ rightPanel.difficulty_distribution.easy }}
                </el-tag>
                <el-tag size="small" type="warning" v-if="rightPanel.difficulty_distribution.medium">
                  中等: {{ rightPanel.difficulty_distribution.medium }}
                </el-tag>
                <el-tag size="small" type="danger" v-if="rightPanel.difficulty_distribution.hard">
                  困难: {{ rightPanel.difficulty_distribution.hard }}
                </el-tag>
              </div>
            </div>
          </template>

          <div class="panel-content" v-loading="loading && rightPanel.questions.length === 0">
            <div v-if="rightPanel.error" class="error-message">
              <el-alert :title="rightPanel.error" type="error" show-icon :closable="false" />
            </div>
            <div v-else-if="rightPanel.questions.length > 0" class="quiz-content">
              <div
                v-for="(question, qIndex) in rightPanel.questions"
                :key="question.id || qIndex"
                class="question-item"
              >
                <div class="question-header">
                  <span class="question-number">题目 {{ qIndex + 1 }}</span>
                  <el-tag :type="getDifficultyType(question.difficulty)" size="small">
                    {{ getDifficultyText(question.difficulty) }}
                  </el-tag>
                </div>
                <div class="question-text">{{ question.text }}</div>
                <el-radio-group v-model="userAnswers[qIndex]" class="choices-group">
                  <el-radio
                    v-for="(choice, cIndex) in question.choices"
                    :key="cIndex"
                    :value="choice.charAt(0)"
                    :disabled="showAnswers"
                    class="choice-item"
                  >
                    {{ choice }}
                    <el-icon v-if="showAnswers && choice.charAt(0) === question.answer" class="correct-icon"><CircleCheck /></el-icon>
                    <el-icon v-if="showAnswers && userAnswers[qIndex] === choice.charAt(0) && userAnswers[qIndex] !== question.answer" class="wrong-icon"><CircleClose /></el-icon>
                  </el-radio>
                </el-radio-group>

                <!-- 答案解析 -->
                <el-collapse v-if="showAnswers && question.explanation" class="explanation-collapse">
                  <el-collapse-item title="查看解析">
                    <div class="explanation-content">{{ question.explanation }}</div>
                  </el-collapse-item>
                </el-collapse>
              </div>
            </div>
            <el-empty v-else description="等待题目生成..." />
          </div>

          <!-- 提交答案按钮 -->
          <div class="quiz-actions" v-if="rightPanel.questions.length > 0">
            <el-button v-if="!showAnswers" type="primary" @click="submitAnswers" :disabled="!canSubmit">
              <el-icon><Check /></el-icon>
              提交答案
            </el-button>
            <div v-else class="quiz-result">
              <el-result
                :icon="quizScore >= 60 ? 'success' : 'warning'"
                :title="`得分: ${quizScore}分`"
                :sub-title="`正确 ${correctCount}/${rightPanel.questions.length} 题`"
              />
              <el-button @click="resetQuiz" type="info" plain>
                <el-icon><RefreshRight /></el-icon>
                重新作答
              </el-button>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 教学整合区域 -->
    <div class="tutor-section" v-if="teachingText">
      <el-card shadow="hover" class="tutor-card">
        <template #header>
          <div class="panel-header">
            <div class="panel-title">
              <el-icon><UserFilled /></el-icon>
              <span>AI教师总结</span>
            </div>
          </div>
        </template>
        <div class="tutor-content" v-html="renderedTeaching"></div>
      </el-card>
    </div>

    <!-- 系统状态对话框 -->
    <el-dialog v-model="statusDialogVisible" title="系统状态" width="500px">
      <div class="system-status">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="系统状态">
            <el-tag type="success">{{ systemStatus.status }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="系统描述">
            {{ systemStatus.description }}
          </el-descriptions-item>
        </el-descriptions>
        <el-divider>可用Agent</el-divider>
        <div class="agent-list">
          <div v-for="agent in systemStatus.agents" :key="agent.name" class="agent-item">
            <div class="agent-name">
              <el-icon><Cpu /></el-icon>
              {{ agent.name }}
            </div>
            <div class="agent-desc">{{ agent.description }}</div>
            <el-tag :type="agent.status === 'active' ? 'success' : 'danger'" size="small">
              {{ agent.status === 'active' ? '运行中' : '离线' }}
            </el-tag>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Connection, Monitor, Promotion, Loading, CircleCheck, Timer,
  Reading, Document, EditPen, Check, CircleClose, RefreshRight,
  UserFilled, Cpu
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import { parallelTeach, getParallelTutorStatus, getCourses } from '@/api'

const md = new MarkdownIt()

// 状态
const loading = ref(false)
const userQuery = ref('')
const difficulty = ref('medium')
const questionCount = ref(3)
const selectedCourseId = ref(null)
const courses = ref([])

// 执行信息
const executionInfo = ref({
  agents_used: [],
  execution_time_ms: 0
})

// 所有Agent列表
const allAgents = ['KnowledgeAgent', 'QuizAgent', 'TutorAgent']

// 左侧面板数据（知识）
const leftPanel = ref({
  type: 'knowledge',
  content: '',
  sources: [],
  confidence: 0,
  error: null
})

// 右侧面板数据（练习）
const rightPanel = ref({
  type: 'quiz',
  questions: [],
  difficulty_distribution: {},
  error: null
})

// 教学整合文本
const teachingText = ref('')

// 用户答案
const userAnswers = ref([])
const showAnswers = ref(false)
const quizScore = ref(0)
const correctCount = ref(0)

// 系统状态
const statusDialogVisible = ref(false)
const systemStatus = ref({
  status: 'unknown',
  agents: [],
  description: ''
})

// 计算属性
const hasResult = computed(() => {
  return leftPanel.value.content || rightPanel.value.questions.length > 0 || leftPanel.value.error || rightPanel.value.error
})

const renderedKnowledge = computed(() => {
  if (!leftPanel.value.content) return ''
  return md.render(leftPanel.value.content)
})

const renderedTeaching = computed(() => {
  if (!teachingText.value) return ''
  return md.render(teachingText.value)
})

const canSubmit = computed(() => {
  return rightPanel.value.questions.length > 0 &&
    userAnswers.value.filter(a => a !== null && a !== undefined).length === rightPanel.value.questions.length
})

// 方法
const handleSubmit = async () => {
  if (!userQuery.value.trim()) {
    ElMessage.warning('请输入学习主题')
    return
  }

  loading.value = true
  resetResults()

  try {
    const response = await parallelTeach({
      query: userQuery.value,
      course_id: selectedCourseId.value,
      difficulty: difficulty.value,
      question_count: questionCount.value
    })

    if (response.success) {
      // 更新左侧面板
      leftPanel.value = {
        type: response.left_panel?.type || 'knowledge',
        content: response.left_panel?.content || '',
        sources: response.left_panel?.sources || [],
        confidence: response.left_panel?.confidence || 0,
        error: response.left_panel?.error
      }

      // 更新右侧面板
      rightPanel.value = {
        type: response.right_panel?.type || 'quiz',
        questions: response.right_panel?.questions || [],
        difficulty_distribution: response.right_panel?.difficulty_distribution || {},
        error: response.right_panel?.error
      }

      // 初始化用户答案数组
      userAnswers.value = new Array(rightPanel.value.questions.length).fill(null)

      // 更新教学文本
      teachingText.value = response.teaching_text || ''

      // 更新执行信息
      executionInfo.value = {
        agents_used: response.agents_used || [],
        execution_time_ms: response.execution_time_ms || 0
      }

      ElMessage.success('教学内容生成完成')
    } else {
      ElMessage.error('生成失败，请重试')
    }
  } catch (error) {
    console.error('并行教学请求失败:', error)
    ElMessage.error('请求失败: ' + (error.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

const resetResults = () => {
  leftPanel.value = { type: 'knowledge', content: '', sources: [], confidence: 0, error: null }
  rightPanel.value = { type: 'quiz', questions: [], difficulty_distribution: {}, error: null }
  teachingText.value = ''
  userAnswers.value = []
  showAnswers.value = false
  quizScore.value = 0
  correctCount.value = 0
  executionInfo.value = { agents_used: [], execution_time_ms: 0 }
}

const getAgentTagType = (agent) => {
  if (loading.value && isAgentRunning(agent)) return 'warning'
  if (executionInfo.value.agents_used.includes(agent)) return 'success'
  return 'info'
}

const isAgentRunning = (agent) => {
  // 简单的运行状态判断
  const order = ['KnowledgeAgent', 'QuizAgent', 'TutorAgent']
  const currentIndex = executionInfo.value.agents_used.length
  return order.indexOf(agent) === currentIndex
}

const getDifficultyType = (diff) => {
  const types = { easy: 'success', medium: 'warning', hard: 'danger' }
  return types[diff] || 'info'
}

const getDifficultyText = (diff) => {
  const texts = { easy: '简单', medium: '中等', hard: '困难' }
  return texts[diff] || diff
}

const submitAnswers = () => {
  let correct = 0
  rightPanel.value.questions.forEach((q, i) => {
    if (userAnswers.value[i] === q.answer) {
      correct++
    }
  })
  correctCount.value = correct
  quizScore.value = Math.round((correct / rightPanel.value.questions.length) * 100)
  showAnswers.value = true
}

const resetQuiz = () => {
  userAnswers.value = new Array(rightPanel.value.questions.length).fill(null)
  showAnswers.value = false
  quizScore.value = 0
  correctCount.value = 0
}

const showSystemStatus = async () => {
  try {
    const status = await getParallelTutorStatus()
    systemStatus.value = status
    statusDialogVisible.value = true
  } catch (error) {
    ElMessage.error('获取系统状态失败')
  }
}

const loadCourses = async () => {
  try {
    const data = await getCourses()
    courses.value = data || []
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

onMounted(() => {
  loadCourses()
})
</script>

<style scoped>
.parallel-tutor-page {
  padding: 24px;
  max-width: 1600px;
  margin: 0 auto;
}

/* 页面头部 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  margin: 0;
}

.page-title .el-icon {
  color: #667eea;
}

.page-subtitle {
  margin: 8px 0 0 0;
  color: #909399;
  font-size: 14px;
}

/* 输入区域 */
.input-section {
  margin-bottom: 24px;
}

.input-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #fff 100%);
}

.input-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.query-input :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.6;
}

.input-options {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.option-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.option-label {
  color: #606266;
  font-size: 14px;
}

/* 执行状态 */
.execution-status {
  margin-bottom: 24px;
}

.status-card {
  background: #f9fafb;
}

.status-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.agents-status {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-label {
  color: #606266;
  font-size: 14px;
}

.agent-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.execution-time {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 13px;
}

/* 主内容区域 - 左右分栏 */
.main-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  margin-bottom: 24px;
}

.panel-card {
  height: 100%;
  min-height: 500px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.panel-content {
  min-height: 300px;
}

/* 知识面板 */
.knowledge-card .panel-title .el-icon {
  color: #409eff;
}

.knowledge-content {
  line-height: 1.8;
  color: #303133;
}

.knowledge-content :deep(h1),
.knowledge-content :deep(h2),
.knowledge-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
  color: #303133;
}

.knowledge-content :deep(p) {
  margin-bottom: 12px;
}

.knowledge-content :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.knowledge-content :deep(pre) {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.knowledge-content :deep(ul),
.knowledge-content :deep(ol) {
  padding-left: 20px;
  margin-bottom: 12px;
}

/* 来源引用 */
.sources-section {
  margin-top: 20px;
}

.sources-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.source-tag {
  cursor: pointer;
}

.source-score {
  margin-left: 4px;
  opacity: 0.7;
}

/* 练习面板 */
.quiz-card .panel-title .el-icon {
  color: #e6a23c;
}

.difficulty-tags {
  display: flex;
  gap: 8px;
}

.quiz-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.question-item {
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.question-number {
  font-weight: 600;
  color: #303133;
}

.question-text {
  font-size: 15px;
  color: #303133;
  margin-bottom: 16px;
  line-height: 1.6;
}

.choices-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.choice-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  background: #fff;
  border-radius: 6px;
  margin-right: 0 !important;
}

.correct-icon {
  color: #67c23a;
  margin-left: 8px;
}

.wrong-icon {
  color: #f56c6c;
  margin-left: 8px;
}

.explanation-collapse {
  margin-top: 12px;
}

.explanation-content {
  color: #606266;
  line-height: 1.6;
}

.quiz-actions {
  margin-top: 20px;
  text-align: center;
}

.quiz-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}

/* 教学整合区域 */
.tutor-section {
  margin-bottom: 24px;
}

.tutor-card .panel-title .el-icon {
  color: #67c23a;
}

.tutor-content {
  line-height: 1.8;
  color: #303133;
}

.tutor-content :deep(h1),
.tutor-content :deep(h2),
.tutor-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
}

.tutor-content :deep(p) {
  margin-bottom: 12px;
}

/* 系统状态对话框 */
.system-status {
  padding: 16px 0;
}

.agent-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.agent-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
}

.agent-name {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
  min-width: 140px;
}

.agent-desc {
  flex: 1;
  color: #606266;
  font-size: 13px;
}

/* 错误消息 */
.error-message {
  margin-bottom: 16px;
}

/* 响应式 */
@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .parallel-tutor-page {
    padding: 16px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .input-options {
    flex-direction: column;
    align-items: flex-start;
  }

  .status-content {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }
}
</style>
