<template>
  <div class="multimodal-studio">
    <!-- 顶部标题区 -->
    <div class="studio-header">
      <div class="header-left">
        <h1 class="studio-title">
          <el-icon class="title-icon"><Picture /></el-icon>
          多模态学习中心
        </h1>
        <p class="studio-subtitle">图文对话、题目解答、手写批改、智能图片分析</p>
      </div>
      <div class="header-right">
        <el-select v-model="selectedCourse" placeholder="选择课程" clearable style="width: 180px">
          <el-option v-for="course in courses" :key="course.id" :label="course.name" :value="course.id" />
        </el-select>
      </div>
    </div>

    <!-- 功能选项卡 -->
    <div class="mode-tabs">
      <div
        v-for="mode in modes"
        :key="mode.key"
        :class="['mode-tab', { active: activeMode === mode.key }]"
        @click="activeMode = mode.key"
      >
        <el-icon class="tab-icon"><component :is="mode.icon" /></el-icon>
        <span class="tab-label">{{ mode.label }}</span>
        <span class="tab-desc">{{ mode.desc }}</span>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- ==================== 图文对话模式 ==================== -->
      <div v-if="activeMode === 'chat'" class="chat-mode">
        <div class="chat-container">
          <!-- 对话历史 -->
          <div class="chat-messages" ref="chatMessagesRef">
            <div v-if="chatMessages.length === 0" class="chat-welcome">
              <el-icon class="welcome-icon"><ChatDotRound /></el-icon>
              <h3>开始图文对话</h3>
              <p>上传图片并提问，AI将分析图片内容并回答您的问题</p>
              <div class="quick-prompts">
                <el-tag @click="setQuickPrompt('这张图片里有什么？')">这张图片里有什么？</el-tag>
                <el-tag @click="setQuickPrompt('请解释这张图片的内容')">请解释这张图片的内容</el-tag>
                <el-tag @click="setQuickPrompt('图片中的文字是什么？')">图片中的文字是什么？</el-tag>
              </div>
            </div>

            <div v-for="(msg, index) in chatMessages" :key="index" :class="['message', msg.role]">
              <div class="message-avatar">
                <el-icon v-if="msg.role === 'assistant'"><Service /></el-icon>
                <el-icon v-else><User /></el-icon>
              </div>
              <div class="message-content">
                <div v-if="msg.image" class="message-image">
                  <el-image :src="msg.image" fit="contain" :preview-src-list="[msg.image]" />
                </div>
                <div class="message-text" v-html="renderMarkdown(msg.content)"></div>
                <div class="message-time">{{ formatTime(msg.time) }}</div>
              </div>
            </div>

            <div v-if="loading" class="message assistant">
              <div class="message-avatar"><el-icon><Service /></el-icon></div>
              <div class="message-content">
                <div class="typing-indicator">
                  <span></span><span></span><span></span>
                </div>
              </div>
            </div>
          </div>

          <!-- 输入区域 -->
          <div class="chat-input-area">
            <div v-if="chatPreviewImage" class="image-preview-bar">
              <el-image :src="chatPreviewImage" fit="cover" class="preview-thumb" />
              <span class="preview-name">{{ chatFileName }}</span>
              <el-button type="danger" circle size="small" @click="clearChatImage">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
            <div class="input-row">
              <el-upload
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleChatImageSelect"
                accept="image/*"
              >
                <el-button circle><el-icon><Picture /></el-icon></el-button>
              </el-upload>
              <el-input
                v-model="chatInput"
                placeholder="输入您的问题，可以配合图片一起发送..."
                @keyup.enter.ctrl="sendChatMessage"
                :autosize="{ minRows: 1, maxRows: 4 }"
                type="textarea"
              />
              <el-button type="primary" @click="sendChatMessage" :loading="loading" :disabled="!chatInput.trim() && !chatFile">
                <el-icon><Promotion /></el-icon>
              </el-button>
            </div>
            <div class="input-hint">Ctrl + Enter 发送</div>
          </div>
        </div>
      </div>

      <!-- ==================== 题目解答模式 ==================== -->
      <div v-else-if="activeMode === 'solve'" class="solve-mode">
        <el-row :gutter="24">
          <!-- 左侧：上传和设置 -->
          <el-col :span="10">
            <div class="upload-panel">
              <h3>上传题目图片</h3>
              <el-upload
                class="image-uploader"
                drag
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleSolveImageSelect"
                accept="image/*"
              >
                <div v-if="solvePreviewImage" class="preview-container">
                  <el-image :src="solvePreviewImage" fit="contain" />
                  <div class="preview-overlay">
                    <el-button type="primary" circle><el-icon><RefreshRight /></el-icon></el-button>
                  </div>
                </div>
                <div v-else class="upload-placeholder">
                  <el-icon class="upload-icon"><Upload /></el-icon>
                  <div class="upload-text">将题目图片拖到此处</div>
                  <div class="upload-hint">支持 PNG、JPG、WEBP 格式</div>
                </div>
              </el-upload>

              <!-- 学科选择 -->
              <div class="options-section">
                <h4>选择学科</h4>
                <el-radio-group v-model="solveSubject" size="small">
                  <el-radio-button label="math">数学</el-radio-button>
                  <el-radio-button label="physics">物理</el-radio-button>
                  <el-radio-button label="chemistry">化学</el-radio-button>
                  <el-radio-button label="biology">生物</el-radio-button>
                  <el-radio-button label="computer_science">计算机</el-radio-button>
                  <el-radio-button label="general">综合</el-radio-button>
                </el-radio-group>
              </div>

              <!-- 额外说明 -->
              <div class="options-section">
                <h4>补充说明（可选）</h4>
                <el-input
                  v-model="solvePrompt"
                  type="textarea"
                  :rows="2"
                  placeholder="如：请用初中知识解答、需要详细步骤..."
                />
              </div>

              <div class="action-buttons">
                <el-button type="primary" size="large" @click="solveQuestion" :loading="loading" :disabled="!solveFile">
                  <el-icon><MagicStick /></el-icon>
                  开始解答
                </el-button>
                <el-button @click="clearSolveData">清除</el-button>
              </div>
            </div>
          </el-col>

          <!-- 右侧：解答结果 -->
          <el-col :span="14">
            <div class="result-panel">
              <div v-if="!solveResult" class="empty-result">
                <el-icon class="empty-icon"><Document /></el-icon>
                <p>上传题目图片后，AI将识别并解答</p>
              </div>

              <div v-else class="solve-result">
                <div class="result-header">
                  <h3>解答结果</h3>
                  <div class="result-actions">
                    <el-tag :type="solveResult.confidence > 0.8 ? 'success' : 'warning'">
                      置信度: {{ (solveResult.confidence * 100).toFixed(0) }}%
                    </el-tag>
                    <el-button size="small" @click="exportResult('solve')">
                      <el-icon><Download /></el-icon> 导出
                    </el-button>
                  </div>
                </div>

                <el-collapse v-model="solveActiveCollapse">
                  <el-collapse-item title="识别的题目" name="question">
                    <div class="question-box">{{ solveResult.question_text }}</div>
                  </el-collapse-item>

                  <el-collapse-item title="解答过程" name="solution">
                    <div class="solution-content" v-html="renderMarkdown(solveResult.solution)"></div>
                  </el-collapse-item>

                  <el-collapse-item title="解题步骤" name="steps" v-if="solveResult.steps?.length">
                    <el-timeline>
                      <el-timeline-item
                        v-for="(step, index) in solveResult.steps"
                        :key="index"
                        :timestamp="'步骤 ' + (step.step || index + 1)"
                        placement="top"
                      >
                        <el-card shadow="never">
                          <h4>{{ step.description }}</h4>
                          <p>{{ step.work }}</p>
                        </el-card>
                      </el-timeline-item>
                    </el-timeline>
                  </el-collapse-item>
                </el-collapse>

                <div class="final-answer">
                  <h4>最终答案</h4>
                  <div class="answer-box">{{ solveResult.answer }}</div>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- ==================== 手写批改模式 ==================== -->
      <div v-else-if="activeMode === 'grade'" class="grade-mode">
        <el-row :gutter="24">
          <!-- 左侧：上传手写答案 -->
          <el-col :span="12">
            <div class="upload-panel">
              <h3>上传手写答案</h3>
              <el-upload
                class="image-uploader"
                drag
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleGradeImageSelect"
                accept="image/*"
              >
                <div v-if="gradePreviewImage" class="preview-container">
                  <el-image :src="gradePreviewImage" fit="contain" />
                </div>
                <div v-else class="upload-placeholder">
                  <el-icon class="upload-icon"><EditPen /></el-icon>
                  <div class="upload-text">上传手写答案图片</div>
                </div>
              </el-upload>

              <div class="options-section">
                <h4>题目描述</h4>
                <el-input v-model="gradeQuestion" type="textarea" :rows="3" placeholder="输入原题目内容..." />
              </div>

              <div class="options-section">
                <h4>标准答案</h4>
                <el-input v-model="gradeStandardAnswer" type="textarea" :rows="3" placeholder="输入标准答案..." />
              </div>

              <div class="options-section">
                <h4>满分分值</h4>
                <el-input-number v-model="gradeMaxScore" :min="1" :max="100" />
              </div>

              <div class="action-buttons">
                <el-button type="primary" size="large" @click="gradeHandwriting" :loading="loading" :disabled="!gradeFile">
                  <el-icon><Checked /></el-icon>
                  开始批改
                </el-button>
                <el-button @click="clearGradeData">清除</el-button>
              </div>
            </div>
          </el-col>

          <!-- 右侧：批改结果 -->
          <el-col :span="12">
            <div class="result-panel">
              <div v-if="!gradeResult" class="empty-result">
                <el-icon class="empty-icon"><Checked /></el-icon>
                <p>上传手写答案后，AI将识别并批改</p>
              </div>

              <div v-else class="grade-result">
                <!-- 分数展示 -->
                <div class="score-display">
                  <div class="score-circle" :class="getScoreClass(gradeResult.score)">
                    <span class="score-value">{{ gradeResult.score }}</span>
                    <span class="score-max">/ {{ gradeResult.max_score }}</span>
                  </div>
                  <div class="score-label">
                    <el-tag :type="getScoreType(gradeResult.score)" size="large">
                      {{ getScoreLabel(gradeResult.score) }}
                    </el-tag>
                  </div>
                </div>

                <!-- 识别内容 -->
                <div class="result-section">
                  <h4><el-icon><View /></el-icon> 识别的答案</h4>
                  <div class="recognized-box">{{ gradeResult.recognized_text }}</div>
                </div>

                <!-- 评语 -->
                <div class="result-section">
                  <h4><el-icon><ChatLineSquare /></el-icon> 批改评语</h4>
                  <div class="feedback-box" v-html="renderMarkdown(gradeResult.feedback)"></div>
                </div>

                <!-- 错误列表 -->
                <div v-if="gradeResult.errors?.length" class="result-section">
                  <h4><el-icon><Warning /></el-icon> 错误分析</h4>
                  <div class="errors-list">
                    <div v-for="(error, index) in gradeResult.errors" :key="index" class="error-item">
                      <el-tag type="danger" size="small">错误 {{ index + 1 }}</el-tag>
                      <span class="error-content">{{ error.error || error }}</span>
                      <span v-if="error.correct" class="error-correct">正确: {{ error.correct }}</span>
                    </div>
                  </div>
                </div>

                <div class="result-actions">
                  <el-button @click="exportResult('grade')"><el-icon><Download /></el-icon> 导出报告</el-button>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- ==================== 图片分析模式 ==================== -->
      <div v-else-if="activeMode === 'analyze'" class="analyze-mode">
        <el-row :gutter="24">
          <el-col :span="10">
            <div class="upload-panel">
              <h3>上传图片</h3>
              <el-upload
                class="image-uploader"
                drag
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleAnalyzeImageSelect"
                accept="image/*"
              >
                <div v-if="analyzePreviewImage" class="preview-container">
                  <el-image :src="analyzePreviewImage" fit="contain" />
                </div>
                <div v-else class="upload-placeholder">
                  <el-icon class="upload-icon"><PictureFilled /></el-icon>
                  <div class="upload-text">将图片拖到此处，或点击上传</div>
                  <div class="upload-hint">支持任意图片格式</div>
                </div>
              </el-upload>

              <!-- 分析模式选择 -->
              <div class="options-section">
                <h4>分析模式</h4>
                <el-radio-group v-model="analyzeMode">
                  <el-radio label="general">通用分析</el-radio>
                  <el-radio label="ocr">文字识别</el-radio>
                  <el-radio label="chart">图表解读</el-radio>
                  <el-radio label="scene">场景识别</el-radio>
                </el-radio-group>
              </div>

              <div class="options-section">
                <h4>分析要求（可选）</h4>
                <el-input
                  v-model="analyzePrompt"
                  type="textarea"
                  :rows="3"
                  placeholder="如：描述图片中的主要内容、识别图片中的文字..."
                />
              </div>

              <div class="action-buttons">
                <el-button type="primary" size="large" @click="analyzeImage" :loading="loading" :disabled="!analyzeFile">
                  <el-icon><Search /></el-icon>
                  开始分析
                </el-button>
                <el-button @click="clearAnalyzeData">清除</el-button>
              </div>
            </div>
          </el-col>

          <el-col :span="14">
            <div class="result-panel">
              <div v-if="!analyzeResult" class="empty-result">
                <el-icon class="empty-icon"><Search /></el-icon>
                <p>上传图片后，AI将进行智能分析</p>
              </div>

              <div v-else class="analyze-result">
                <div class="result-header">
                  <h3>分析结果</h3>
                  <el-button size="small" @click="exportResult('analyze')">
                    <el-icon><Download /></el-icon> 导出
                  </el-button>
                </div>

                <div class="result-section">
                  <h4><el-icon><Document /></el-icon> 图片描述</h4>
                  <div class="description-box" v-html="renderMarkdown(analyzeResult.description)"></div>
                </div>

                <div v-if="analyzeResult.detected_text" class="result-section">
                  <h4><el-icon><Reading /></el-icon> 识别的文字</h4>
                  <div class="text-box">
                    <pre>{{ analyzeResult.detected_text }}</pre>
                    <el-button size="small" @click="copyText(analyzeResult.detected_text)">
                      <el-icon><CopyDocument /></el-icon> 复制
                    </el-button>
                  </div>
                </div>

                <div v-if="analyzeResult.detected_objects?.length" class="result-section">
                  <h4><el-icon><Collection /></el-icon> 检测到的对象</h4>
                  <div class="objects-tags">
                    <el-tag v-for="obj in analyzeResult.detected_objects" :key="obj" class="object-tag">
                      {{ obj }}
                    </el-tag>
                  </div>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Picture, ChatDotRound, Edit, Checked, Upload, Close, Promotion,
  Service, User, MagicStick, Document, Download, Search, RefreshRight,
  EditPen, View, ChatLineSquare, Warning, Reading, CopyDocument,
  Collection, PictureFilled
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt()
const API_BASE = 'http://localhost:8000/api/v1'

// ==================== 状态定义 ====================
const loading = ref(false)
const activeMode = ref('chat')
const selectedCourse = ref(null)
const courses = ref([])

// 功能模式配置
const modes = [
  { key: 'chat', label: '图文对话', desc: '上传图片并提问', icon: 'ChatDotRound' },
  { key: 'solve', label: '题目解答', desc: '识别并解答题目', icon: 'Edit' },
  { key: 'grade', label: '手写批改', desc: '批改手写答案', icon: 'Checked' },
  { key: 'analyze', label: '图片分析', desc: '智能分析图片', icon: 'Picture' }
]

// 图文对话
const chatMessages = ref([])
const chatInput = ref('')
const chatPreviewImage = ref(null)
const chatFile = ref(null)
const chatFileName = ref('')
const chatMessagesRef = ref(null)

// 题目解答
const solvePreviewImage = ref(null)
const solveFile = ref(null)
const solveSubject = ref('general')
const solvePrompt = ref('')
const solveResult = ref(null)
const solveActiveCollapse = ref(['question', 'solution'])

// 手写批改
const gradePreviewImage = ref(null)
const gradeFile = ref(null)
const gradeQuestion = ref('')
const gradeStandardAnswer = ref('')
const gradeMaxScore = ref(100)
const gradeResult = ref(null)

// 图片分析
const analyzePreviewImage = ref(null)
const analyzeFile = ref(null)
const analyzeMode = ref('general')
const analyzePrompt = ref('')
const analyzeResult = ref(null)

// ==================== 生命周期 ====================
onMounted(async () => {
  try {
    const response = await axios.get(`${API_BASE}/courses/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    courses.value = response.data || []
  } catch (e) {
    console.error('获取课程列表失败:', e)
  }
})

// ==================== 工具函数 ====================
const getToken = () => localStorage.getItem('token')

const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

const formatTime = (time) => {
  if (!time) return ''
  return new Date(time).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

const fileToBase64 = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result)
    reader.onerror = error => reject(error)
  })
}

const setQuickPrompt = (prompt) => {
  chatInput.value = prompt
}

const copyText = (text) => {
  navigator.clipboard.writeText(text)
  ElMessage.success('已复制到剪贴板')
}

const getScoreClass = (score) => {
  if (score >= 80) return 'excellent'
  if (score >= 60) return 'good'
  return 'poor'
}

const getScoreType = (score) => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const getScoreLabel = (score) => {
  if (score >= 90) return '优秀'
  if (score >= 80) return '良好'
  if (score >= 60) return '及格'
  return '需努力'
}

// ==================== 图文对话 ====================
const handleChatImageSelect = async (uploadFile) => {
  chatFile.value = uploadFile.raw
  chatFileName.value = uploadFile.name
  chatPreviewImage.value = await fileToBase64(uploadFile.raw)
}

const clearChatImage = () => {
  chatFile.value = null
  chatFileName.value = ''
  chatPreviewImage.value = null
}

const sendChatMessage = async () => {
  if (!chatInput.value.trim() && !chatFile.value) {
    ElMessage.warning('请输入问题或上传图片')
    return
  }

  const userMessage = {
    role: 'user',
    content: chatInput.value,
    image: chatPreviewImage.value,
    time: new Date()
  }
  chatMessages.value.push(userMessage)

  const messageText = chatInput.value
  const imageFile = chatFile.value

  chatInput.value = ''
  clearChatImage()
  loading.value = true

  await nextTick()
  scrollToBottom()

  try {
    const formData = new FormData()
    formData.append('message', messageText)
    if (imageFile) {
      formData.append('file', imageFile)
    }

    const response = await axios.post(`${API_BASE}/multimodal/chat`, formData, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    chatMessages.value.push({
      role: 'assistant',
      content: response.data.message || '抱歉，无法生成回复',
      time: new Date()
    })
  } catch (e) {
    console.error('对话失败:', e)
    chatMessages.value.push({
      role: 'assistant',
      content: '抱歉，处理您的请求时出错了。请稍后重试。',
      time: new Date()
    })
  } finally {
    loading.value = false
    await nextTick()
    scrollToBottom()
  }
}

const scrollToBottom = () => {
  if (chatMessagesRef.value) {
    chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
  }
}

// ==================== 题目解答 ====================
const handleSolveImageSelect = async (uploadFile) => {
  solveFile.value = uploadFile.raw
  solvePreviewImage.value = await fileToBase64(uploadFile.raw)
  solveResult.value = null
}

const clearSolveData = () => {
  solveFile.value = null
  solvePreviewImage.value = null
  solvePrompt.value = ''
  solveResult.value = null
}

const solveQuestion = async () => {
  if (!solveFile.value) {
    ElMessage.warning('请先上传题目图片')
    return
  }

  loading.value = true
  try {
    const formData = new FormData()
    formData.append('file', solveFile.value)
    formData.append('subject', solveSubject.value)
    if (solvePrompt.value) {
      formData.append('prompt', solvePrompt.value)
    }

    const response = await axios.post(`${API_BASE}/multimodal/solve-question`, formData, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    solveResult.value = response.data
    ElMessage.success('题目解答完成')
  } catch (e) {
    console.error('题目解答失败:', e)
    ElMessage.error('题目解答失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

// ==================== 手写批改 ====================
const handleGradeImageSelect = async (uploadFile) => {
  gradeFile.value = uploadFile.raw
  gradePreviewImage.value = await fileToBase64(uploadFile.raw)
  gradeResult.value = null
}

const clearGradeData = () => {
  gradeFile.value = null
  gradePreviewImage.value = null
  gradeQuestion.value = ''
  gradeStandardAnswer.value = ''
  gradeResult.value = null
}

const gradeHandwriting = async () => {
  if (!gradeFile.value) {
    ElMessage.warning('请先上传手写答案图片')
    return
  }

  loading.value = true
  try {
    const formData = new FormData()
    formData.append('file', gradeFile.value)
    formData.append('question', gradeQuestion.value || '请批改此答案')
    formData.append('standard_answer', gradeStandardAnswer.value || '')
    formData.append('max_score', gradeMaxScore.value)

    const response = await axios.post(`${API_BASE}/multimodal/grade-handwriting`, formData, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    gradeResult.value = response.data
    ElMessage.success('批改完成')
  } catch (e) {
    console.error('批改失败:', e)
    ElMessage.error('批改失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

// ==================== 图片分析 ====================
const handleAnalyzeImageSelect = async (uploadFile) => {
  analyzeFile.value = uploadFile.raw
  analyzePreviewImage.value = await fileToBase64(uploadFile.raw)
  analyzeResult.value = null
}

const clearAnalyzeData = () => {
  analyzeFile.value = null
  analyzePreviewImage.value = null
  analyzePrompt.value = ''
  analyzeResult.value = null
}

const analyzeImage = async () => {
  if (!analyzeFile.value) {
    ElMessage.warning('请先上传图片')
    return
  }

  loading.value = true
  try {
    const formData = new FormData()
    formData.append('file', analyzeFile.value)

    // 根据分析模式构建提示词
    let prompt = analyzePrompt.value
    if (!prompt) {
      const modePrompts = {
        general: '请详细分析这张图片的内容',
        ocr: '请识别并提取图片中的所有文字',
        chart: '请解读这张图表，分析其中的数据和趋势',
        scene: '请描述图片中的场景、人物和活动'
      }
      prompt = modePrompts[analyzeMode.value]
    }
    formData.append('prompt', prompt)

    const response = await axios.post(`${API_BASE}/multimodal/analyze`, formData, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    analyzeResult.value = response.data
    ElMessage.success('分析完成')
  } catch (e) {
    console.error('图片分析失败:', e)
    ElMessage.error('图片分析失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

// ==================== 导出功能 ====================
const exportResult = (type) => {
  let content = ''
  let filename = ''

  if (type === 'solve' && solveResult.value) {
    content = `# 题目解答报告\n\n## 识别的题目\n${solveResult.value.question_text}\n\n## 解答过程\n${solveResult.value.solution}\n\n## 最终答案\n${solveResult.value.answer}`
    filename = '题目解答报告.md'
  } else if (type === 'grade' && gradeResult.value) {
    content = `# 批改报告\n\n## 得分: ${gradeResult.value.score}/${gradeResult.value.max_score}\n\n## 识别的答案\n${gradeResult.value.recognized_text}\n\n## 评语\n${gradeResult.value.feedback}`
    filename = '批改报告.md'
  } else if (type === 'analyze' && analyzeResult.value) {
    content = `# 图片分析报告\n\n## 图片描述\n${analyzeResult.value.description}\n\n## 识别的文字\n${analyzeResult.value.detected_text || '无'}`
    filename = '图片分析报告.md'
  }

  if (content) {
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  }
}
</script>

<style scoped>
.multimodal-studio {
  min-height: calc(100vh - 60px);
  background: #f5f7fa;
  padding: 24px;
}

/* 顶部标题区 */
.studio-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: #fff;
}

.studio-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 26px;
}

.title-icon {
  font-size: 30px;
}

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

/* 功能选项卡 */
.mode-tabs {
  display: flex;
  gap: 16px;
  margin-bottom: 24px;
}

.mode-tab {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
  border: 2px solid transparent;
  text-align: center;
}

.mode-tab:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.mode-tab.active {
  border-color: #667eea;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
}

.tab-icon {
  font-size: 32px;
  color: #667eea;
  margin-bottom: 8px;
}

.tab-label {
  display: block;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.tab-desc {
  display: block;
  font-size: 12px;
  color: #909399;
}

/* 主内容区 */
.studio-content {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  min-height: 500px;
}

/* ==================== 图文对话模式 ==================== */
.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 380px);
  min-height: 400px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #f9fafb;
  border-radius: 8px;
  margin-bottom: 16px;
}

.chat-welcome {
  text-align: center;
  padding: 60px 20px;
  color: #909399;
}

.welcome-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.3;
}

.chat-welcome h3 {
  margin: 0 0 8px 0;
  color: #606266;
}

.chat-welcome p {
  margin: 0 0 20px 0;
}

.quick-prompts {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
}

.quick-prompts .el-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.quick-prompts .el-tag:hover {
  transform: scale(1.05);
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.message.user {
  flex-direction: row-reverse;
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
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message.user .message-avatar {
  background: #e4e7ed;
  color: #606266;
}

.message-content {
  max-width: 70%;
}

.message.user .message-content {
  text-align: right;
}

.message-image {
  margin-bottom: 8px;
}

.message-image .el-image {
  max-width: 200px;
  max-height: 200px;
  border-radius: 8px;
}

.message-text {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  display: inline-block;
  text-align: left;
}

.message.assistant .message-text {
  background: #fff;
  color: #303133;
}

.message.user .message-text {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-time {
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}

.typing-indicator {
  display: flex;
  gap: 4px;
  padding: 12px 16px;
  background: #fff;
  border-radius: 12px;
}

.typing-indicator span {
  width: 8px;
  height: 8px;
  background: #667eea;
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
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
}

.image-preview-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 8px;
}

.preview-thumb {
  width: 48px;
  height: 48px;
  border-radius: 4px;
}

.preview-name {
  flex: 1;
  font-size: 13px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-row .el-textarea {
  flex: 1;
}

.input-hint {
  text-align: right;
  font-size: 11px;
  color: #909399;
  margin-top: 8px;
}

/* ==================== 通用面板样式 ==================== */
.upload-panel, .result-panel {
  background: #f9fafb;
  border-radius: 12px;
  padding: 24px;
  height: 100%;
  min-height: 500px;
}

.upload-panel h3, .result-panel h3 {
  margin: 0 0 20px 0;
  color: #303133;
  font-size: 18px;
}

.image-uploader {
  width: 100%;
  margin-bottom: 20px;
}

.image-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 220px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px dashed #dcdfe6;
  transition: all 0.3s;
}

.image-uploader :deep(.el-upload-dragger:hover) {
  border-color: #667eea;
}

.preview-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.preview-container .el-image {
  max-width: 100%;
  max-height: 200px;
}

.preview-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s;
}

.preview-container:hover .preview-overlay {
  opacity: 1;
}

.upload-placeholder {
  text-align: center;
  color: #909399;
}

.upload-icon {
  font-size: 48px;
  margin-bottom: 12px;
  color: #667eea;
}

.upload-text {
  font-size: 14px;
  margin-bottom: 4px;
}

.upload-hint {
  font-size: 12px;
  color: #c0c4cc;
}

.options-section {
  margin-bottom: 20px;
}

.options-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.action-buttons {
  display: flex;
  gap: 12px;
  margin-top: 24px;
}

/* 结果面板 */
.empty-result {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 300px;
  color: #909399;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.3;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.result-header h3 {
  margin: 0;
}

.result-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.result-section {
  margin-bottom: 20px;
}

.result-section h4 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.question-box, .recognized-box, .text-box {
  padding: 16px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
  line-height: 1.6;
}

.text-box {
  position: relative;
}

.text-box pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
}

.text-box .el-button {
  position: absolute;
  top: 8px;
  right: 8px;
}

.solution-content, .feedback-box, .description-box {
  line-height: 1.8;
}

.solution-content :deep(p), .feedback-box :deep(p), .description-box :deep(p) {
  margin: 0 0 12px 0;
}

.final-answer {
  margin-top: 24px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1) 0%, rgba(118, 75, 162, 0.1) 100%);
  border-radius: 8px;
}

.final-answer h4 {
  margin: 0 0 12px 0;
  color: #667eea;
}

.answer-box {
  font-size: 18px;
  font-weight: 600;
  color: #667eea;
}

.objects-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 手写批改分数展示 */
.score-display {
  text-align: center;
  padding: 30px;
  margin-bottom: 24px;
}

.score-circle {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

.score-circle.excellent {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
}

.score-circle.good {
  background: linear-gradient(135deg, #faad14 0%, #ffc53d 100%);
  color: #fff;
}

.score-circle.poor {
  background: linear-gradient(135deg, #ff4d4f 0%, #ff7875 100%);
  color: #fff;
}

.score-value {
  font-size: 36px;
  font-weight: 700;
  line-height: 1;
}

.score-max {
  font-size: 14px;
  opacity: 0.8;
}

.errors-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.error-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border-left: 3px solid #ff4d4f;
}

.error-content {
  flex: 1;
  color: #606266;
}

.error-correct {
  color: #52c41a;
  font-weight: 500;
}

/* 响应式 */
@media (max-width: 1200px) {
  .mode-tabs {
    flex-wrap: wrap;
  }

  .mode-tab {
    flex: 1 1 45%;
  }
}

@media (max-width: 768px) {
  .multimodal-studio {
    padding: 12px;
  }

  .studio-header {
    flex-direction: column;
    gap: 16px;
    text-align: center;
  }

  .mode-tab {
    flex: 1 1 100%;
  }

  .message-content {
    max-width: 85%;
  }
}
</style>
