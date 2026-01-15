<template>
  <div class="socratic-container">
    <!-- 快捷操作按钮 -->
    <div class="quick-actions">
      <el-button @click="$router.push('/notes')" type="success" plain size="small">
        <el-icon><Edit /></el-icon>
        学习笔记
      </el-button>
      <el-button @click="$router.push('/wrong-questions')" type="warning" plain size="small">
        <el-icon><DocumentCopy /></el-icon>
        错题本
      </el-button>
    </div>

    <!-- 左侧介绍 -->
    <div class="sidebar">
      <div class="intro-section">
        <h3>苏格拉底式学习</h3>
        <p class="intro-text">
          通过引导性问题帮助你自己思考和理解问题，而不是直接给出答案。
        </p>
        <div class="features">
          <div class="feature-item">
            <el-icon><QuestionFilled /></el-icon>
            <span>引导式提问</span>
          </div>
          <div class="feature-item">
            <el-icon><Promotion /></el-icon>
            <span>循序渐进</span>
          </div>
          <div class="feature-item">
            <el-icon><TrophyBase /></el-icon>
            <span>自主发现答案</span>
          </div>
        </div>
      </div>

      <!-- 课程选择 -->
      <div class="course-select">
        <h4>选择课程</h4>
        <el-select v-model="selectedCourse" placeholder="选择课程" clearable>
          <el-option
            v-for="course in courses"
            :key="course.id"
            :label="course.name"
            :value="course.id"
          />
        </el-select>
      </div>

      <!-- 会话状态 -->
      <div v-if="sessionState" class="session-info">
        <h4>当前会话</h4>
        <div class="info-item">
          <span class="label">理解程度:</span>
          <el-tag :type="getUnderstandingType(sessionState.understanding_level)">
            {{ getUnderstandingLabel(sessionState.understanding_level) }}
          </el-tag>
        </div>
        <div class="info-item">
          <span class="label">追问次数:</span>
          <span>{{ sessionState.current_step }} / {{ sessionState.max_questions }}</span>
        </div>
        <div class="info-item">
          <span class="label">提示次数:</span>
          <span>{{ sessionState.hints_count }}</span>
        </div>
        <el-progress
          :percentage="(sessionState.current_step / sessionState.max_questions) * 100"
          :stroke-width="8"
          :show-text="false"
        />
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 未开始状态 -->
      <div v-if="!sessionId" class="start-section">
        <div class="start-card">
          <el-icon class="start-icon"><ChatLineSquare /></el-icon>
          <h2>开始苏格拉底式学习</h2>
          <p>输入你想要探讨的问题，AI老师将通过引导性问题帮助你自己思考和理解。</p>

          <div class="question-input">
            <el-input
              v-model="initialQuestion"
              type="textarea"
              :rows="4"
              placeholder="例如：什么是神经网络？RAG是如何工作的？"
            />
          </div>

          <div class="options">
            <el-form-item label="最大追问次数">
              <el-slider v-model="maxQuestions" :min="3" :max="10" :step="1" show-stops />
            </el-form-item>
          </div>

          <el-button type="primary" size="large" @click="startSession" :loading="loading">
            开始探讨
          </el-button>
        </div>
      </div>

      <!-- 对话进行中 -->
      <div v-else class="chat-section">
        <div class="chat-header">
          <div class="question-badge">
            <el-icon><QuestionFilled /></el-icon>
            <span>{{ originalQuestion }}</span>
          </div>
          <div class="header-actions">
            <el-button type="warning" plain @click="revealAnswer" :loading="loading">
              揭示答案
            </el-button>
            <el-button @click="resetSession">
              新问题
            </el-button>
          </div>
        </div>

        <!-- 对话消息 -->
        <div class="chat-messages" ref="chatMessagesRef">
          <div v-for="(msg, index) in messages" :key="index"
               :class="['message', msg.role]">
            <div class="message-avatar">
              <el-icon v-if="msg.role === 'assistant'"><Service /></el-icon>
              <el-icon v-else><User /></el-icon>
            </div>
            <div class="message-content">
              <div class="message-text" v-html="renderMarkdown(msg.content)"></div>
              <div v-if="msg.followUp" class="follow-up-question">
                <el-icon><QuestionFilled /></el-icon>
                <span>{{ msg.followUp }}</span>
              </div>
              <div v-if="msg.hint" class="hint-box">
                <el-icon><InfoFilled /></el-icon>
                <span>{{ msg.hint }}</span>
              </div>
              <div v-if="msg.type" class="message-type">
                <el-tag size="small" :type="getMessageTypeTag(msg.type)">
                  {{ getMessageTypeLabel(msg.type) }}
                </el-tag>
              </div>
            </div>
          </div>

          <div v-if="loading" class="message assistant">
            <div class="message-avatar">
              <el-icon><Service /></el-icon>
            </div>
            <div class="message-content">
              <div class="typing-indicator">
                <span></span><span></span><span></span>
              </div>
            </div>
          </div>
        </div>

        <!-- 输入区域 -->
        <div class="chat-input-area" v-if="canContinue">
          <el-input
            v-model="userInput"
            type="textarea"
            :rows="2"
            placeholder="输入你的思考和回答..."
            @keyup.ctrl.enter="sendResponse"
          />
          <div class="input-actions">
            <span class="hint-text">Ctrl + Enter 发送</span>
            <el-button type="primary" @click="sendResponse" :loading="loading">
              发送回答
            </el-button>
          </div>
        </div>

        <!-- 对话结束 -->
        <div v-else class="session-ended">
          <el-result
            :icon="sessionState?.status === 'completed' ? 'success' : 'info'"
            :title="sessionState?.status === 'completed' ? '恭喜你理解了这个概念！' : '对话已结束'"
          >
            <template #extra>
              <el-button type="primary" @click="resetSession">探讨新问题</el-button>
            </template>
          </el-result>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  QuestionFilled, Promotion, TrophyBase, ChatLineSquare,
  Service, User, InfoFilled
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import {
  getCourses,
  startSocraticSession,
  respondSocratic,
  revealSocraticAnswer
} from '@/api'

const md = new MarkdownIt()

// 状态
const loading = ref(false)
const selectedCourse = ref(null)
const courses = ref([])

// 会话状态
const sessionId = ref(null)
const sessionState = ref(null)
const originalQuestion = ref('')
const messages = ref([])
const userInput = ref('')
const initialQuestion = ref('')
const maxQuestions = ref(5)

const chatMessagesRef = ref(null)

// 计算属性
const canContinue = computed(() => {
  if (!sessionState.value) return false
  return sessionState.value.status === 'active'
})

// 初始化
onMounted(async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('获取课程列表失败:', e)
  }
})

// 渲染Markdown
const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

// 开始会话
const startSession = async () => {
  if (!initialQuestion.value.trim()) {
    ElMessage.warning('请输入你想探讨的问题')
    return
  }

  loading.value = true
  try {
    const res = await startSocraticSession({
      question: initialQuestion.value,
      course_id: selectedCourse.value,
      max_questions: maxQuestions.value
    })

    const data = res.data || res
    sessionId.value = data.session_id
    sessionState.value = data.session_state
    originalQuestion.value = initialQuestion.value

    messages.value = [{
      role: 'assistant',
      content: data.response,
      followUp: data.follow_up_question,
      type: data.response_type
    }]

    initialQuestion.value = ''
    await nextTick()
    scrollToBottom()
  } catch (e) {
    console.error('开始会话失败:', e)
    ElMessage.error('开始会话失败，请重试')
  } finally {
    loading.value = false
  }
}

// 发送回答
const sendResponse = async () => {
  if (!userInput.value.trim()) {
    ElMessage.warning('请输入你的回答')
    return
  }

  const input = userInput.value
  userInput.value = ''

  messages.value.push({
    role: 'user',
    content: input
  })

  loading.value = true
  await nextTick()
  scrollToBottom()

  try {
    const res = await respondSocratic({
      session_id: sessionId.value,
      response: input
    })

    const data = res.data || res
    sessionState.value = data.session_state

    messages.value.push({
      role: 'assistant',
      content: data.response,
      followUp: data.follow_up_question,
      hint: data.hint,
      type: data.response_type
    })

    await nextTick()
    scrollToBottom()
  } catch (e) {
    console.error('发送回答失败:', e)
    ElMessage.error('发送失败，请重试')
  } finally {
    loading.value = false
  }
}

// 揭示答案
const revealAnswer = async () => {
  loading.value = true
  try {
    const res = await revealSocraticAnswer({
      session_id: sessionId.value
    })

    const data = res.data || res
    sessionState.value = data.session_state

    messages.value.push({
      role: 'assistant',
      content: data.response,
      type: 'reveal'
    })

    await nextTick()
    scrollToBottom()
  } catch (e) {
    console.error('揭示答案失败:', e)
    ElMessage.error('操作失败，请重试')
  } finally {
    loading.value = false
  }
}

// 重置会话
const resetSession = () => {
  sessionId.value = null
  sessionState.value = null
  originalQuestion.value = ''
  messages.value = []
  userInput.value = ''
}

// 滚动到底部
const scrollToBottom = () => {
  if (chatMessagesRef.value) {
    chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
  }
}

// 辅助函数
const getUnderstandingType = (level) => {
  const types = {
    'none': 'danger',
    'partial': 'warning',
    'mostly': 'primary',
    'complete': 'success'
  }
  return types[level] || 'info'
}

const getUnderstandingLabel = (level) => {
  const labels = {
    'none': '尚未理解',
    'partial': '部分理解',
    'mostly': '大部分理解',
    'complete': '完全理解'
  }
  return labels[level] || '未知'
}

const getMessageTypeTag = (type) => {
  const types = {
    'question': 'primary',
    'hint': 'warning',
    'confirmation': 'success',
    'reveal': 'info'
  }
  return types[type] || ''
}

const getMessageTypeLabel = (type) => {
  const labels = {
    'question': '引导问题',
    'hint': '提示',
    'confirmation': '确认理解',
    'reveal': '答案揭示'
  }
  return labels[type] || type
}
</script>

<style scoped>
.socratic-container {
  display: flex;
  height: calc(100vh - 60px);
  background: #f5f7fa;
  position: relative;
}

.quick-actions {
  position: absolute;
  top: 20px;
  right: 20px;
  z-index: 100;
  display: flex;
  gap: 8px;
}

.sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.intro-section h3 {
  margin: 0 0 12px 0;
  color: #303133;
}

.intro-text {
  color: #606266;
  font-size: 14px;
  line-height: 1.6;
  margin: 0 0 16px 0;
}

.features {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-item {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #606266;
  font-size: 14px;
}

.feature-item .el-icon {
  color: #52c41a;
}

.course-select h4, .session-info h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 14px;
}

.session-info {
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
}

.info-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  font-size: 14px;
}

.info-item .label {
  color: #909399;
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 开始区域 */
.start-section {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.start-card {
  background: #fff;
  padding: 40px;
  border-radius: 12px;
  text-align: center;
  max-width: 600px;
  width: 100%;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.start-icon {
  font-size: 64px;
  color: #52c41a;
  margin-bottom: 20px;
}

.start-card h2 {
  margin: 0 0 12px 0;
  color: #303133;
}

.start-card p {
  color: #606266;
  margin: 0 0 24px 0;
  line-height: 1.6;
}

.question-input {
  margin-bottom: 20px;
}

.options {
  margin-bottom: 24px;
  text-align: left;
}

/* 对话区域 */
.chat-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
}

.question-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
  border-radius: 20px;
  font-size: 14px;
  max-width: 60%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
}

.message.user .message-avatar {
  background: #e4e7ed;
  color: #606266;
}

.message-content {
  flex: 1;
  max-width: calc(100% - 60px);
}

.message-text {
  background: #fff;
  padding: 16px;
  border-radius: 12px;
  line-height: 1.8;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.message.user .message-text {
  background: #f0f9eb;
}

.message-text :deep(p) {
  margin: 0 0 12px 0;
}

.message-text :deep(p:last-child) {
  margin-bottom: 0;
}

.follow-up-question {
  margin-top: 12px;
  padding: 12px 16px;
  background: #fff7e6;
  border-left: 3px solid #faad14;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: #d48806;
}

.follow-up-question .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}

.hint-box {
  margin-top: 12px;
  padding: 12px 16px;
  background: #e6f7ff;
  border-left: 3px solid #1890ff;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: #096dd9;
}

.hint-box .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}

.message-type {
  margin-top: 8px;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 16px;
  background: #fff;
  border-radius: 12px;
  width: fit-content;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #52c41a;
  border-radius: 50%;
  animation: typing 1.4s infinite ease-in-out;
}

.typing-indicator span:nth-child(1) { animation-delay: 0s; }
.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.4; }
  30% { transform: translateY(-8px); opacity: 1; }
}

/* 输入区域 */
.chat-input-area {
  padding: 16px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.hint-text {
  color: #909399;
  font-size: 12px;
}

/* 会话结束 */
.session-ended {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
}

/* 响应式 */
@media (max-width: 768px) {
  .socratic-container {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
  }

  .question-badge {
    max-width: 50%;
  }
}
</style>
