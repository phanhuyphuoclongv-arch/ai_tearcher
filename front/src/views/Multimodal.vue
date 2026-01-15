<template>
  <div class="multimodal-container">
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

    <!-- 左侧功能选择 -->
    <div class="sidebar">
      <h3>多模态功能</h3>
      <el-menu :default-active="activeMode" @select="handleModeSelect">
        <el-menu-item index="chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>图文对话</span>
        </el-menu-item>
        <el-menu-item index="solve">
          <el-icon><Edit /></el-icon>
          <span>题目解答</span>
        </el-menu-item>
        <el-menu-item index="grade">
          <el-icon><Checked /></el-icon>
          <span>手写批改</span>
        </el-menu-item>
        <el-menu-item index="analyze">
          <el-icon><Picture /></el-icon>
          <span>图片分析</span>
        </el-menu-item>
      </el-menu>

      <!-- 课程选择 -->
      <div class="course-select">
        <el-select v-model="selectedCourse" placeholder="选择课程" clearable>
          <el-option
            v-for="course in courses"
            :key="course.id"
            :label="course.name"
            :value="course.id"
          />
        </el-select>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 图文对话模式 -->
      <div v-if="activeMode === 'chat'" class="chat-mode">
        <div class="chat-header">
          <h2>图文对话</h2>
          <p>上传图片并提问，AI将分析图片内容并回答您的问题</p>
        </div>

        <!-- 对话历史 -->
        <div class="chat-messages" ref="chatMessagesRef">
          <div v-for="(msg, index) in chatMessages" :key="index"
               :class="['message', msg.role]">
            <div class="message-content">
              <div v-if="msg.image" class="message-image">
                <el-image :src="msg.image" fit="contain" :preview-src-list="[msg.image]" />
              </div>
              <div class="message-text" v-html="renderMarkdown(msg.content)"></div>
            </div>
          </div>
          <div v-if="loading" class="message assistant">
            <div class="message-content">
              <el-icon class="loading-icon"><Loading /></el-icon>
              <span>AI正在思考...</span>
            </div>
          </div>
        </div>

        <!-- 输入区域 -->
        <div class="chat-input-area">
          <div v-if="previewImage" class="image-preview">
            <el-image :src="previewImage" fit="contain" />
            <el-button type="danger" circle size="small" @click="clearImage">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="input-row">
            <el-upload
              ref="uploadRef"
              :auto-upload="false"
              :show-file-list="false"
              :on-change="handleImageSelect"
              accept="image/*"
            >
              <el-button type="primary" :icon="Picture">上传图片</el-button>
            </el-upload>
            <el-input
              v-model="chatInput"
              placeholder="输入您的问题..."
              @keyup.enter="sendChatMessage"
            />
            <el-button type="success" @click="sendChatMessage" :loading="loading">
              发送
            </el-button>
          </div>
        </div>
      </div>

      <!-- 题目解答模式 -->
      <div v-else-if="activeMode === 'solve'" class="solve-mode">
        <div class="mode-header">
          <h2>题目解答</h2>
          <p>上传题目图片，AI将识别题目并给出详细解答</p>
        </div>

        <div class="upload-area">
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
            </div>
            <div v-else class="upload-placeholder">
              <el-icon class="upload-icon"><Upload /></el-icon>
              <div class="upload-text">将题目图片拖到此处，或点击上传</div>
            </div>
          </el-upload>
        </div>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="solveQuestion"
                     :loading="loading" :disabled="!solvePreviewImage">
            开始解答
          </el-button>
          <el-button @click="clearSolveImage" :disabled="!solvePreviewImage">
            清除图片
          </el-button>
        </div>

        <!-- 解答结果 -->
        <div v-if="solveResult" class="result-card">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>解答结果</span>
                <el-tag :type="solveResult.confidence > 0.8 ? 'success' : 'warning'">
                  置信度: {{ (solveResult.confidence * 100).toFixed(0) }}%
                </el-tag>
              </div>
            </template>

            <div class="result-section">
              <h4>识别的题目</h4>
              <div class="question-text">{{ solveResult.question_text }}</div>
            </div>

            <el-divider />

            <div class="result-section">
              <h4>解答过程</h4>
              <div class="solution-text" v-html="renderMarkdown(solveResult.solution)"></div>
            </div>

            <el-divider />

            <div class="result-section">
              <h4>最终答案</h4>
              <div class="answer-text">{{ solveResult.answer }}</div>
            </div>

            <div v-if="solveResult.key_concepts?.length" class="result-section">
              <h4>涉及知识点</h4>
              <div class="concepts-tags">
                <el-tag v-for="concept in solveResult.key_concepts" :key="concept" class="concept-tag">
                  {{ concept }}
                </el-tag>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 手写批改模式 -->
      <div v-else-if="activeMode === 'grade'" class="grade-mode">
        <div class="mode-header">
          <h2>手写批改</h2>
          <p>上传手写答案图片，AI将识别并批改</p>
        </div>

        <el-row :gutter="20">
          <el-col :span="12">
            <div class="upload-section">
              <h4>上传手写答案</h4>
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
                  <el-icon class="upload-icon"><Upload /></el-icon>
                  <div class="upload-text">上传手写答案图片</div>
                </div>
              </el-upload>
            </div>
          </el-col>

          <el-col :span="12">
            <div class="reference-section">
              <h4>参考答案（可选）</h4>
              <el-input
                v-model="referenceAnswer"
                type="textarea"
                :rows="6"
                placeholder="输入参考答案，帮助AI更准确地批改..."
              />
              <h4 style="margin-top: 16px;">题目描述（可选）</h4>
              <el-input
                v-model="questionDescription"
                type="textarea"
                :rows="4"
                placeholder="输入题目描述..."
              />
            </div>
          </el-col>
        </el-row>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="gradeHandwriting"
                     :loading="loading" :disabled="!gradePreviewImage">
            开始批改
          </el-button>
          <el-button @click="clearGradeData">清除</el-button>
        </div>

        <!-- 批改结果 -->
        <div v-if="gradeResult" class="result-card">
          <el-card>
            <template #header>
              <div class="card-header">
                <span>批改结果</span>
                <el-tag :type="getScoreType(gradeResult.score)" size="large">
                  得分: {{ gradeResult.score }}/100
                </el-tag>
              </div>
            </template>

            <div class="result-section">
              <h4>识别的答案</h4>
              <div class="recognized-text">{{ gradeResult.recognized_text }}</div>
            </div>

            <el-divider />

            <div class="result-section">
              <h4>评语</h4>
              <div class="feedback-text" v-html="renderMarkdown(gradeResult.feedback)"></div>
            </div>

            <div v-if="gradeResult.corrections?.length" class="result-section">
              <h4>需要改正的地方</h4>
              <ul class="corrections-list">
                <li v-for="(correction, index) in gradeResult.corrections" :key="index">
                  {{ correction }}
                </li>
              </ul>
            </div>

            <div v-if="gradeResult.suggestions?.length" class="result-section">
              <h4>学习建议</h4>
              <ul class="suggestions-list">
                <li v-for="(suggestion, index) in gradeResult.suggestions" :key="index">
                  {{ suggestion }}
                </li>
              </ul>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 图片分析模式 -->
      <div v-else-if="activeMode === 'analyze'" class="analyze-mode">
        <div class="mode-header">
          <h2>图片分析</h2>
          <p>上传任意图片，AI将分析图片内容</p>
        </div>

        <div class="upload-area">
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
              <el-icon class="upload-icon"><Upload /></el-icon>
              <div class="upload-text">将图片拖到此处，或点击上传</div>
            </div>
          </el-upload>
        </div>

        <div class="analyze-options">
          <el-input
            v-model="analyzePrompt"
            placeholder="输入分析要求（可选），如：描述图片中的主要内容"
          />
        </div>

        <div class="action-buttons">
          <el-button type="primary" size="large" @click="analyzeImage"
                     :loading="loading" :disabled="!analyzePreviewImage">
            开始分析
          </el-button>
          <el-button @click="clearAnalyzeImage" :disabled="!analyzePreviewImage">
            清除图片
          </el-button>
        </div>

        <!-- 分析结果 -->
        <div v-if="analyzeResult" class="result-card">
          <el-card>
            <template #header>
              <span>分析结果</span>
            </template>

            <div class="result-section">
              <h4>图片描述</h4>
              <div class="description-text" v-html="renderMarkdown(analyzeResult.description)"></div>
            </div>

            <div v-if="analyzeResult.detected_objects?.length" class="result-section">
              <h4>检测到的对象</h4>
              <div class="objects-tags">
                <el-tag v-for="obj in analyzeResult.detected_objects" :key="obj" class="object-tag">
                  {{ obj }}
                </el-tag>
              </div>
            </div>

            <div v-if="analyzeResult.detected_text" class="result-section">
              <h4>检测到的文字</h4>
              <div class="detected-text">{{ analyzeResult.detected_text }}</div>
            </div>
          </el-card>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound, Edit, Checked, Picture, Upload, Close, Loading
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import {
  getCourses,
  analyzeImage as analyzeImageApi,
  solveImageQuestion,
  gradeHandwriting as gradeHandwritingApi,
  multimodalChat
} from '@/api'

const md = new MarkdownIt()

// 状态
const activeMode = ref('chat')
const loading = ref(false)
const selectedCourse = ref(null)
const courses = ref([])

// 图文对话
const chatMessages = ref([])
const chatInput = ref('')
const previewImage = ref(null)
const selectedFile = ref(null)
const chatMessagesRef = ref(null)

// 题目解答
const solvePreviewImage = ref(null)
const solveFile = ref(null)
const solveResult = ref(null)

// 手写批改
const gradePreviewImage = ref(null)
const gradeFile = ref(null)
const referenceAnswer = ref('')
const questionDescription = ref('')
const gradeResult = ref(null)

// 图片分析
const analyzePreviewImage = ref(null)
const analyzeFile = ref(null)
const analyzePrompt = ref('')
const analyzeResult = ref(null)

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

// 模式切换
const handleModeSelect = (mode) => {
  activeMode.value = mode
}

// 文件转Base64
const fileToBase64 = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result)
    reader.onerror = error => reject(error)
  })
}

// ==================== 图文对话 ====================
const handleImageSelect = async (uploadFile) => {
  selectedFile.value = uploadFile.raw
  previewImage.value = await fileToBase64(uploadFile.raw)
}

const clearImage = () => {
  selectedFile.value = null
  previewImage.value = null
}

const sendChatMessage = async () => {
  if (!chatInput.value.trim() && !selectedFile.value) {
    ElMessage.warning('请输入问题或上传图片')
    return
  }

  const userMessage = {
    role: 'user',
    content: chatInput.value,
    image: previewImage.value
  }
  chatMessages.value.push(userMessage)

  const messageText = chatInput.value
  const imageFile = selectedFile.value

  chatInput.value = ''
  clearImage()
  loading.value = true

  await nextTick()
  scrollToBottom()

  try {
    let imageBase64 = null
    if (imageFile) {
      const base64 = await fileToBase64(imageFile)
      imageBase64 = base64.split(',')[1]
    }

    const res = await multimodalChat({
      message: messageText,
      image_base64: imageBase64,
      course_id: selectedCourse.value
    })

    chatMessages.value.push({
      role: 'assistant',
      content: res.response || res.data?.response || '抱歉，无法生成回复'
    })
  } catch (e) {
    console.error('对话失败:', e)
    chatMessages.value.push({
      role: 'assistant',
      content: '抱歉，处理您的请求时出错了。请稍后重试。'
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

const clearSolveImage = () => {
  solveFile.value = null
  solvePreviewImage.value = null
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
    if (selectedCourse.value) {
      formData.append('course_id', selectedCourse.value)
    }

    const res = await solveImageQuestion(formData)
    solveResult.value = res.data || res
    ElMessage.success('题目解答完成')
  } catch (e) {
    console.error('题目解答失败:', e)
    ElMessage.error('题目解答失败，请重试')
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
  referenceAnswer.value = ''
  questionDescription.value = ''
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
    if (referenceAnswer.value) {
      formData.append('reference_answer', referenceAnswer.value)
    }
    if (questionDescription.value) {
      formData.append('question', questionDescription.value)
    }
    if (selectedCourse.value) {
      formData.append('course_id', selectedCourse.value)
    }

    const res = await gradeHandwritingApi(formData)
    gradeResult.value = res.data || res
    ElMessage.success('批改完成')
  } catch (e) {
    console.error('批改失败:', e)
    ElMessage.error('批改失败，请重试')
  } finally {
    loading.value = false
  }
}

const getScoreType = (score) => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

// ==================== 图片分析 ====================
const handleAnalyzeImageSelect = async (uploadFile) => {
  analyzeFile.value = uploadFile.raw
  analyzePreviewImage.value = await fileToBase64(uploadFile.raw)
  analyzeResult.value = null
}

const clearAnalyzeImage = () => {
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
    if (analyzePrompt.value) {
      formData.append('prompt', analyzePrompt.value)
    }

    const res = await analyzeImageApi(formData)
    analyzeResult.value = res.data || res
    ElMessage.success('分析完成')
  } catch (e) {
    console.error('图片分析失败:', e)
    ElMessage.error('图片分析失败，请重试')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.multimodal-container {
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
  width: 200px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  padding: 20px 0;
}

.sidebar h3 {
  padding: 0 20px;
  margin-bottom: 16px;
  color: #303133;
  font-size: 16px;
}

.course-select {
  padding: 20px;
  border-top: 1px solid #e4e7ed;
  margin-top: 20px;
}

.main-content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}

/* 通用模式头部 */
.chat-header, .mode-header {
  margin-bottom: 20px;
}

.chat-header h2, .mode-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
}

.chat-header p, .mode-header p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

/* 图文对话模式 */
.chat-mode {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #fff;
  border-radius: 8px;
  margin-bottom: 16px;
}

.message {
  margin-bottom: 16px;
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.message-content {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 12px;
}

.message.user .message-content {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
}

.message.assistant .message-content {
  background: #f0f2f5;
  color: #303133;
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
  line-height: 1.6;
}

.message-text :deep(p) {
  margin: 0 0 8px 0;
}

.message-text :deep(p:last-child) {
  margin-bottom: 0;
}

.loading-icon {
  animation: spin 1s linear infinite;
  margin-right: 8px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* 输入区域 */
.chat-input-area {
  background: #fff;
  padding: 16px;
  border-radius: 8px;
}

.image-preview {
  position: relative;
  display: inline-block;
  margin-bottom: 12px;
}

.image-preview .el-image {
  max-width: 150px;
  max-height: 150px;
  border-radius: 8px;
}

.image-preview .el-button {
  position: absolute;
  top: -8px;
  right: -8px;
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: center;
}

.input-row .el-input {
  flex: 1;
}

/* 上传区域 */
.upload-area {
  margin-bottom: 20px;
}

.image-uploader {
  width: 100%;
}

.image-uploader :deep(.el-upload-dragger) {
  width: 100%;
  height: 300px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.preview-container .el-image {
  max-width: 100%;
  max-height: 280px;
}

.upload-placeholder {
  text-align: center;
  color: #909399;
}

.upload-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.upload-text {
  font-size: 14px;
}

/* 操作按钮 */
.action-buttons {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

/* 结果卡片 */
.result-card {
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-section {
  margin-bottom: 16px;
}

.result-section h4 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 14px;
}

.question-text, .answer-text, .recognized-text, .detected-text {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  line-height: 1.6;
}

.answer-text {
  font-weight: 600;
  color: #52c41a;
  font-size: 16px;
}

.solution-text, .feedback-text, .description-text {
  line-height: 1.8;
}

.solution-text :deep(p), .feedback-text :deep(p), .description-text :deep(p) {
  margin: 0 0 12px 0;
}

.concepts-tags, .objects-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.concept-tag, .object-tag {
  margin: 0;
}

.corrections-list, .suggestions-list {
  margin: 0;
  padding-left: 20px;
}

.corrections-list li, .suggestions-list li {
  margin-bottom: 8px;
  line-height: 1.6;
}

/* 手写批改模式 */
.upload-section, .reference-section {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  height: 100%;
}

.upload-section h4, .reference-section h4 {
  margin: 0 0 12px 0;
  color: #303133;
}

/* 图片分析选项 */
.analyze-options {
  margin-bottom: 20px;
}

/* 响应式 */
@media (max-width: 768px) {
  .multimodal-container {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
  }

  .message-content {
    max-width: 85%;
  }
}
</style>