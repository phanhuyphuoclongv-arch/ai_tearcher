<template>
  <div class="roleplay-container">
    <!-- Header -->
    <el-card class="header-card">
      <div class="header-content">
        <div>
          <h2>🎭 角色扮演学习</h2>
          <p class="subtitle">教师追问模式 / 答辩模拟 - 深度互动学习</p>
        </div>
      </div>
    </el-card>

    <!-- Setup Panel (before session starts) -->
    <el-card v-if="!sessionStarted" class="setup-card">
      <template #header>
        <span>开始新会话</span>
      </template>

      <el-form :model="setupForm" label-width="100px">
        <el-form-item label="模式选择">
          <el-radio-group v-model="setupForm.mode">
            <el-radio label="teacher_followup">
              <span class="mode-label">教师追问</span>
              <span class="mode-desc">苏格拉底式对话，引导深入思考</span>
            </el-radio>
            <el-radio label="defense">
              <span class="mode-label">答辩模拟</span>
              <span class="mode-desc">专业答辩，带评分反馈</span>
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="主题">
          <el-input
            v-model="setupForm.topic"
            placeholder="例如：RAG检索增强生成技术"
            clearable
          />
        </el-form-item>

        <el-form-item label="最大轮次">
          <el-input-number
            v-model="setupForm.max_rounds"
            :min="2"
            :max="10"
            :step="1"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="startSession" :loading="starting">
            开始会话
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Chat Area (after session starts) -->
    <el-card v-if="sessionStarted" class="chat-card">
      <template #header>
        <div class="chat-header">
          <div>
            <el-tag :type="setupForm.mode === 'defense' ? 'danger' : 'success'">
              {{ setupForm.mode === 'defense' ? '答辩模拟' : '教师追问' }}
            </el-tag>
            <span class="topic-text">{{ setupForm.topic }}</span>
            <span class="round-info">轮次: {{ currentRound }}/{{ setupForm.max_rounds }}</span>
          </div>
          <el-button type="danger" size="small" @click="endSession" :loading="ending">
            结束会话
          </el-button>
        </div>
      </template>

      <!-- Messages -->
      <div class="messages-area" ref="messagesArea">
        <div
          v-for="(msg, index) in messages"
          :key="index"
          :class="['message-item', msg.role]"
        >
          <div class="message-avatar">
            <el-icon v-if="msg.role === 'user'"><User /></el-icon>
            <el-icon v-else><Cpu /></el-icon>
          </div>

          <div class="message-content">
            <div class="message-header">
              <span class="message-name">{{ msg.role === 'user' ? '我' : (setupForm.mode === 'defense' ? 'AI评委' : 'AI老师') }}</span>
            </div>
            <div class="message-text">{{ msg.content }}</div>

            <!-- Citations -->
            <div v-if="msg.citations && msg.citations.length > 0" class="citations-section">
              <div class="citations-header" @click="toggleCitations(index)">
                <el-icon><Document /></el-icon>
                <span>引用来源 ({{ msg.citations.length }})</span>
                <el-icon class="toggle-icon">
                  <ArrowDown v-if="!expandedCitations.has(index)" />
                  <ArrowUp v-else />
                </el-icon>
              </div>

              <div v-show="expandedCitations.has(index)" class="citations-list">
                <div
                  v-for="(citation, citIndex) in msg.citations"
                  :key="citIndex"
                  class="citation-item"
                >
                  <div class="citation-header">
                    <span class="citation-badge">[{{ citIndex + 1 }}]</span>
                    <span class="citation-source">{{ citation.source }}</span>
                    <span class="citation-page" v-if="citation.page">第 {{ citation.page }} 页</span>
                    <span class="citation-score">{{ (citation.score * 100).toFixed(0) }}%</span>
                  </div>
                  <div class="citation-snippet">{{ citation.snippet }}</div>
                </div>
              </div>
            </div>

            <!-- Rubric (Defense mode only) -->
            <div v-if="msg.rubric && setupForm.mode === 'defense'" class="rubric-section">
              <div class="rubric-header">
                <el-icon><Medal /></el-icon>
                <span>评分反馈</span>
              </div>
              <div class="rubric-scores">
                <div class="score-item">
                  <span class="score-label">逻辑性</span>
                  <el-progress :percentage="(msg.rubric.logic / 5) * 100" :color="getScoreColor(msg.rubric.logic)" />
                  <span class="score-value">{{ msg.rubric.logic }}/5</span>
                </div>
                <div class="score-item">
                  <span class="score-label">证据支持</span>
                  <el-progress :percentage="(msg.rubric.evidence / 5) * 100" :color="getScoreColor(msg.rubric.evidence)" />
                  <span class="score-value">{{ msg.rubric.evidence }}/5</span>
                </div>
                <div class="score-item">
                  <span class="score-label">技术深度</span>
                  <el-progress :percentage="(msg.rubric.tech_depth / 5) * 100" :color="getScoreColor(msg.rubric.tech_depth)" />
                  <span class="score-value">{{ msg.rubric.tech_depth }}/5</span>
                </div>
                <div class="score-item">
                  <span class="score-label">表达清晰</span>
                  <el-progress :percentage="(msg.rubric.clarity / 5) * 100" :color="getScoreColor(msg.rubric.clarity)" />
                  <span class="score-value">{{ msg.rubric.clarity }}/5</span>
                </div>
                <div class="score-total">
                  <span class="total-label">总分</span>
                  <span class="total-value">{{ msg.rubric.total }}/20</span>
                </div>
              </div>
              <div class="rubric-feedback">{{ msg.rubric.feedback }}</div>
            </div>
          </div>
        </div>

        <!-- Loading -->
        <div v-if="loading" class="message-item assistant">
          <div class="message-avatar">
            <el-icon><Cpu /></el-icon>
          </div>
          <div class="message-content">
            <div class="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
              <span class="typing-text">思考中...</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Input Area -->
      <div class="input-area" v-if="!isDone">
        <el-input
          v-model="userInput"
          type="textarea"
          :rows="3"
          placeholder="输入你的回答... (Ctrl+Enter 发送)"
          @keydown.ctrl.enter="sendMessage"
        />
        <div class="input-actions">
          <div class="meta-info">
            <span class="session-id">会话ID: {{ sessionId }}</span>
          </div>
          <el-button type="primary" @click="sendMessage" :loading="loading">
            发送
          </el-button>
        </div>
      </div>

      <div v-else class="session-ended">
        <el-alert type="success" :closable="false">
          <template #title>
            会话已结束 ({{ currentRound }} 轮)
          </template>
        </el-alert>
      </div>
    </el-card>

    <!-- Summary Dialog -->
    <el-dialog v-model="showSummary" title="会话总结" width="70%">
      <div class="summary-content">
        <div class="summary-text">{{ summary }}</div>

        <div v-if="finalRubric && setupForm.mode === 'defense'" class="final-rubric">
          <h3>最终评分</h3>
          <div class="rubric-scores">
            <div class="score-item">
              <span class="score-label">逻辑性</span>
              <el-progress :percentage="(finalRubric.logic / 5) * 100" :color="getScoreColor(finalRubric.logic)" />
              <span class="score-value">{{ finalRubric.logic }}/5</span>
            </div>
            <div class="score-item">
              <span class="score-label">证据支持</span>
              <el-progress :percentage="(finalRubric.evidence / 5) * 100" :color="getScoreColor(finalRubric.evidence)" />
              <span class="score-value">{{ finalRubric.evidence }}/5</span>
            </div>
            <div class="score-item">
              <span class="score-label">技术深度</span>
              <el-progress :percentage="(finalRubric.tech_depth / 5) * 100" :color="getScoreColor(finalRubric.tech_depth)" />
              <span class="score-value">{{ finalRubric.tech_depth }}/5</span>
            </div>
            <div class="score-item">
              <span class="score-label">表达清晰</span>
              <el-progress :percentage="(finalRubric.clarity / 5) * 100" :color="getScoreColor(finalRubric.clarity)" />
              <span class="score-value">{{ finalRubric.clarity }}/5</span>
            </div>
            <div class="score-total">
              <span class="total-label">总分</span>
              <span class="total-value">{{ finalRubric.total }}/20</span>
            </div>
          </div>
          <div class="rubric-feedback">{{ finalRubric.feedback }}</div>
        </div>
      </div>

      <template #footer>
        <el-button @click="showSummary = false">关闭</el-button>
        <el-button type="primary" @click="resetSession">开始新会话</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { User, Cpu, Document, ArrowDown, ArrowUp, Medal } from '@element-plus/icons-vue'
import { startRoleplay, turnRoleplay, endRoleplay } from '../api'

const setupForm = ref({
  mode: 'teacher_followup',
  topic: '',
  max_rounds: 4
})

const sessionStarted = ref(false)
const sessionId = ref('')
const currentRound = ref(0)
const isDone = ref(false)
const messages = ref([])
const userInput = ref('')
const loading = ref(false)
const starting = ref(false)
const ending = ref(false)
const expandedCitations = ref(new Set())
const messagesArea = ref(null)
const showSummary = ref(false)
const summary = ref('')
const finalRubric = ref(null)

const startSession = async () => {
  if (!setupForm.value.topic.trim()) {
    ElMessage.warning('请输入主题')
    return
  }

  starting.value = true
  try {
    const response = await startRoleplay({
      mode: setupForm.value.mode,
      topic: setupForm.value.topic,
      max_rounds: setupForm.value.max_rounds
    })

    sessionId.value = response.session.session_id
    currentRound.value = response.session.round_index
    sessionStarted.value = true

    // Add AI's first message
    messages.value.push({
      role: 'assistant',
      content: response.assistant_message,
      citations: response.citations || []
    })

    scrollToBottom()
    ElMessage.success('会话已开始')
  } catch (error) {
    ElMessage.error('启动失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    starting.value = false
  }
}

const sendMessage = async () => {
  if (!userInput.value.trim()) {
    ElMessage.warning('请输入内容')
    return
  }

  const userMessage = userInput.value
  userInput.value = ''

  // Add user message
  messages.value.push({
    role: 'user',
    content: userMessage
  })

  scrollToBottom()
  loading.value = true

  try {
    const response = await turnRoleplay({
      session_id: sessionId.value,
      user_message: userMessage
    })

    currentRound.value = response.round_index
    isDone.value = response.is_done

    // Add AI response
    messages.value.push({
      role: 'assistant',
      content: response.assistant_message,
      citations: response.citations || [],
      rubric: response.rubric
    })

    scrollToBottom()

    if (isDone.value) {
      ElMessage.success('会话已完成所有轮次')
    }
  } catch (error) {
    ElMessage.error('发送失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

const endSession = async () => {
  ending.value = true
  try {
    const response = await endRoleplay({
      session_id: sessionId.value
    })

    summary.value = response.summary
    finalRubric.value = response.final_rubric
    showSummary.value = true
    isDone.value = true

    ElMessage.success('会话已结束')
  } catch (error) {
    ElMessage.error('结束失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    ending.value = false
  }
}

const resetSession = () => {
  sessionStarted.value = false
  sessionId.value = ''
  currentRound.value = 0
  isDone.value = false
  messages.value = []
  userInput.value = ''
  showSummary.value = false
  summary.value = ''
  finalRubric.value = null
  expandedCitations.value.clear()
}

const toggleCitations = (index) => {
  if (expandedCitations.value.has(index)) {
    expandedCitations.value.delete(index)
  } else {
    expandedCitations.value.add(index)
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesArea.value) {
      messagesArea.value.scrollTop = messagesArea.value.scrollHeight
    }
  })
}

const getScoreColor = (score) => {
  if (score >= 4) return '#67c23a'
  if (score >= 3) return '#e6a23c'
  return '#f56c6c'
}
</script>

<style scoped>
.roleplay-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

/* Header */
.header-card {
  margin-bottom: 20px;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-content h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: #303133;
}

.subtitle {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

/* Setup Form */
.setup-card {
  margin-bottom: 20px;
}

.mode-label {
  font-weight: 600;
  margin-right: 8px;
}

.mode-desc {
  font-size: 12px;
  color: #909399;
}

/* Chat Area */
.chat-card {
  margin-bottom: 20px;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.topic-text {
  margin-left: 12px;
  font-weight: 600;
  color: #303133;
}

.round-info {
  margin-left: 12px;
  font-size: 14px;
  color: #909399;
}

/* Messages Area */
.messages-area {
  max-height: 600px;
  overflow-y: auto;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 20px;
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-item.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background-color: #409eff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 20px;
}

.message-item.user .message-avatar {
  background-color: #67c23a;
  margin-left: 12px;
}

.message-item.assistant .message-avatar {
  background-color: #409eff;
  margin-right: 12px;
}

.message-content {
  flex: 1;
  max-width: 70%;
}

.message-header {
  margin-bottom: 8px;
}

.message-name {
  font-weight: 600;
  font-size: 14px;
  color: #303133;
}

.message-text {
  background-color: white;
  padding: 12px 16px;
  border-radius: 8px;
  line-height: 1.6;
  color: #303133;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  white-space: pre-wrap;
  word-wrap: break-word;
}

.message-item.user .message-text {
  background-color: #409eff;
  color: white;
}

/* Citations */
.citations-section {
  margin-top: 12px;
  background-color: #f0f9ff;
  border: 1px solid #b3d8ff;
  border-radius: 4px;
  overflow: hidden;
}

.citations-header {
  padding: 10px 12px;
  background-color: #ecf5ff;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #409eff;
  font-weight: 500;
  transition: background-color 0.2s;
}

.citations-header:hover {
  background-color: #d9ecff;
}

.toggle-icon {
  margin-left: auto;
  transition: transform 0.3s;
}

.citations-list {
  padding: 12px;
  animation: slideDown 0.3s ease-out;
}

@keyframes slideDown {
  from {
    opacity: 0;
    max-height: 0;
  }
  to {
    opacity: 1;
    max-height: 500px;
  }
}

.citation-item {
  background-color: white;
  padding: 12px;
  border-radius: 4px;
  margin-bottom: 8px;
  border-left: 3px solid #409eff;
}

.citation-item:last-child {
  margin-bottom: 0;
}

.citation-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.citation-badge {
  background-color: #409eff;
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
}

.citation-source {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.citation-page {
  font-size: 12px;
  color: #909399;
}

.citation-score {
  margin-left: auto;
  background-color: #67c23a;
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 600;
}

.citation-snippet {
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
}

/* Rubric Section */
.rubric-section {
  margin-top: 12px;
  background-color: #fef0f0;
  border: 1px solid #fbc4c4;
  border-radius: 4px;
  padding: 16px;
}

.rubric-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  font-size: 16px;
  font-weight: 600;
  color: #f56c6c;
}

.rubric-scores {
  display: grid;
  gap: 12px;
}

.score-item {
  display: grid;
  grid-template-columns: 80px 1fr 60px;
  align-items: center;
  gap: 12px;
}

.score-label {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.score-value {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  text-align: right;
}

.score-total {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 2px solid #fbc4c4;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.total-label {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.total-value {
  font-size: 20px;
  font-weight: 700;
  color: #f56c6c;
}

.rubric-feedback {
  margin-top: 12px;
  padding: 12px;
  background-color: white;
  border-radius: 4px;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
}

/* Typing Indicator */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.typing-indicator span:not(.typing-text) {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #409eff;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.7;
  }
  30% {
    transform: translateY(-10px);
    opacity: 1;
  }
}

.typing-text {
  margin-left: 8px;
  font-size: 14px;
  color: #909399;
}

/* Input Area */
.input-area {
  margin-top: 20px;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.meta-info {
  font-size: 12px;
  color: #909399;
}

.session-id {
  font-family: monospace;
}

/* Session Ended */
.session-ended {
  margin-top: 20px;
}

/* Summary Dialog */
.summary-content {
  max-height: 600px;
  overflow-y: auto;
}

.summary-text {
  font-size: 14px;
  line-height: 1.8;
  color: #303133;
  white-space: pre-wrap;
  margin-bottom: 24px;
}

.final-rubric {
  background-color: #fef0f0;
  border: 1px solid #fbc4c4;
  border-radius: 4px;
  padding: 20px;
}

.final-rubric h3 {
  margin: 0 0 16px 0;
  font-size: 18px;
  color: #f56c6c;
}

/* Responsive */
@media (max-width: 768px) {
  .roleplay-container {
    padding: 10px;
  }

  .message-content {
    max-width: 85%;
  }

  .messages-area {
    max-height: 400px;
  }

  .score-item {
    grid-template-columns: 70px 1fr 50px;
    gap: 8px;
  }

  .input-actions {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
}
</style>
