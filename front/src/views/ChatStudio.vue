<template>
  <div class="chat-studio">
    <!-- 顶部标题区 -->
    <div class="studio-header">
      <div class="header-left">
        <h1 class="studio-title">
          <el-icon class="title-icon"><ChatDotRound /></el-icon>
          AI智能对话中心
        </h1>
        <p class="studio-subtitle">支持多格式文件上传、智能分析、一键生成博客/播客/思维导图</p>
      </div>
      <div class="header-right">
        <el-tag v-if="sessionId" type="info" size="small">会话ID: {{ sessionId }}</el-tag>
        <el-button @click="startNewSession" :disabled="loading">
          <el-icon><RefreshRight /></el-icon>
          新对话
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- 左侧：对话区 -->
      <div :class="['chat-panel', { 'panel-collapsed': sidePanelCollapsed }]">
        <!-- 对话消息区 -->
        <div class="chat-messages" ref="messagesRef">
          <!-- 欢迎信息 -->
          <div v-if="messages.length === 0" class="welcome-section">
            <div class="welcome-icon">
              <el-icon><Cpu /></el-icon>
            </div>
            <h2>欢迎使用AI智能对话中心</h2>
            <p>我可以帮你分析文档、解答问题、生成内容</p>

            <!-- 功能卡片 -->
            <div class="feature-cards">
              <div class="feature-card" @click="showUploadDialog('document')">
                <el-icon class="feature-icon"><Document /></el-icon>
                <span class="feature-title">文档分析</span>
                <span class="feature-desc">PDF/Word/PPT</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('image')">
                <el-icon class="feature-icon"><Picture /></el-icon>
                <span class="feature-title">图片理解</span>
                <span class="feature-desc">识别/分析/OCR</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('code')">
                <el-icon class="feature-icon"><Monitor /></el-icon>
                <span class="feature-title">代码分析</span>
                <span class="feature-desc">审查/解释/优化</span>
              </div>
              <div class="feature-card" @click="showUploadDialog('data')">
                <el-icon class="feature-icon"><DataAnalysis /></el-icon>
                <span class="feature-title">数据分析</span>
                <span class="feature-desc">Excel/CSV/JSON</span>
              </div>
            </div>

            <!-- 快捷问题 -->
            <div class="quick-questions">
              <h4>快速开始</h4>
              <div class="question-tags">
                <el-tag @click="askQuestion('请解释一下机器学习的基本概念')">机器学习基础</el-tag>
                <el-tag @click="askQuestion('如何理解深度学习中的神经网络？')">神经网络原理</el-tag>
                <el-tag @click="askQuestion('Python数据分析常用库有哪些？')">Python数据分析</el-tag>
                <el-tag @click="askQuestion('什么是RAG检索增强生成？')">RAG技术</el-tag>
              </div>
            </div>
          </div>

          <!-- 消息列表 -->
          <div v-for="(msg, index) in messages" :key="index" :class="['message', msg.role]">
            <div class="message-avatar">
              <el-icon v-if="msg.role === 'assistant'"><Cpu /></el-icon>
              <el-icon v-else><User /></el-icon>
            </div>
            <div class="message-body">
              <div class="message-header">
                <span class="message-name">{{ msg.role === 'user' ? '我' : 'AI助教' }}</span>
                <span class="message-time">{{ msg.time }}</span>
              </div>

              <!-- 附件预览 -->
              <div v-if="msg.attachments && msg.attachments.length > 0" class="message-attachments">
                <div v-for="(att, attIdx) in msg.attachments" :key="attIdx" class="attachment-item">
                  <el-icon :class="getFileIconClass(att.type)">
                    <component :is="getFileIcon(att.type)" />
                  </el-icon>
                  <span class="attachment-name">{{ att.name }}</span>
                  <span class="attachment-size">{{ formatFileSize(att.size) }}</span>
                </div>
              </div>

              <!-- 图片预览 -->
              <div v-if="msg.images && msg.images.length > 0" class="message-images">
                <el-image
                  v-for="(img, imgIdx) in msg.images"
                  :key="imgIdx"
                  :src="img"
                  fit="cover"
                  class="preview-image"
                  :preview-src-list="msg.images"
                />
              </div>

              <!-- 消息内容 -->
              <div class="message-content" v-html="renderMarkdown(msg.content)"></div>

              <!-- 引用来源 -->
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
                  <div v-for="(cit, citIdx) in msg.citations" :key="citIdx" class="citation-item">
                    <span class="citation-badge">[{{ citIdx + 1 }}]</span>
                    <span class="citation-source">{{ cit.source }}</span>
                    <span v-if="cit.page" class="citation-page">第{{ cit.page }}页</span>
                    <div class="citation-snippet">{{ cit.snippet }}</div>
                  </div>
                </div>
              </div>

              <!-- 消息操作 -->
              <div v-if="msg.role === 'assistant'" class="message-actions">
                <el-button size="small" text @click="copyMessage(msg.content)">
                  <el-icon><CopyDocument /></el-icon> 复制
                </el-button>
                <el-button size="small" text @click="regenerateMessage(index)">
                  <el-icon><RefreshRight /></el-icon> 重新生成
                </el-button>
              </div>
            </div>
          </div>

          <!-- 加载中 -->
          <div v-if="loading" class="message assistant">
            <div class="message-avatar"><el-icon><Cpu /></el-icon></div>
            <div class="message-body">
              <div class="typing-indicator">
                <span></span><span></span><span></span>
                <span class="typing-text">{{ loadingText }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 输入区域 -->
        <div class="chat-input-area">
          <!-- 附件预览栏 -->
          <div v-if="pendingFiles.length > 0" class="pending-files">
            <div v-for="(file, idx) in pendingFiles" :key="idx" class="pending-file">
              <el-icon :class="getFileIconClass(file.type)">
                <component :is="getFileIcon(file.type)" />
              </el-icon>
              <span class="file-name">{{ file.name }}</span>
              <span class="file-size">{{ formatFileSize(file.size) }}</span>
              <el-button type="danger" circle size="small" @click="removePendingFile(idx)">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 图片预览栏 -->
          <div v-if="pendingImages.length > 0" class="pending-images">
            <div v-for="(img, idx) in pendingImages" :key="idx" class="pending-image">
              <el-image :src="img.preview" fit="cover" />
              <el-button type="danger" circle size="small" class="remove-btn" @click="removePendingImage(idx)">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 工具栏 -->
          <div class="input-toolbar">
            <div class="toolbar-left">
              <el-upload
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleFileSelect"
                multiple
                accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.csv,.json,.txt,.md,.py,.js,.java,.cpp,.c,.html,.css"
              >
                <el-tooltip content="上传文档" placement="top">
                  <el-button circle>
                    <el-icon><FolderAdd /></el-icon>
                  </el-button>
                </el-tooltip>
              </el-upload>

              <el-upload
                :auto-upload="false"
                :show-file-list="false"
                :on-change="handleImageSelect"
                multiple
                accept="image/*"
              >
                <el-tooltip content="上传图片" placement="top">
                  <el-button circle>
                    <el-icon><Picture /></el-icon>
                  </el-button>
                </el-tooltip>
              </el-upload>

              <el-tooltip content="语音输入" placement="top">
                <el-button circle @click="toggleVoiceInput" :type="isRecording ? 'danger' : ''">
                  <el-icon><Microphone /></el-icon>
                </el-button>
              </el-tooltip>

              <el-divider direction="vertical" />

              <el-dropdown @command="handleQuickAction">
                <el-button circle>
                  <el-icon><MagicStick /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="summarize">总结内容</el-dropdown-item>
                    <el-dropdown-item command="translate">翻译文本</el-dropdown-item>
                    <el-dropdown-item command="explain">详细解释</el-dropdown-item>
                    <el-dropdown-item command="simplify">简化表达</el-dropdown-item>
                    <el-dropdown-item command="expand">扩展内容</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>

            <div class="toolbar-right">
              <el-select v-model="chatMode" size="small" style="width: 120px">
                <el-option label="智能对话" value="chat" />
                <el-option label="文档问答" value="rag" />
                <el-option label="代码助手" value="code" />
                <el-option label="创意写作" value="creative" />
              </el-select>
            </div>
          </div>

          <!-- 输入框 -->
          <div class="input-row">
            <el-input
              v-model="inputText"
              type="textarea"
              :autosize="{ minRows: 1, maxRows: 6 }"
              placeholder="输入消息，支持上传文件和图片..."
              @keydown.enter.ctrl="sendMessage"
              @keydown.enter.meta="sendMessage"
            />
            <el-button
              type="primary"
              :loading="loading"
              :disabled="!canSend"
              @click="sendMessage"
              class="send-btn"
            >
              <el-icon><Promotion /></el-icon>
            </el-button>
          </div>
          <div class="input-hint">
            <span>Ctrl + Enter 发送</span>
            <span v-if="pendingFiles.length > 0 || pendingImages.length > 0">
              | 已选择 {{ pendingFiles.length + pendingImages.length }} 个文件
            </span>
          </div>
        </div>
      </div>

      <!-- 右侧：功能面板 -->
      <div class="side-panel" :class="{ collapsed: sidePanelCollapsed }">
        <div class="panel-toggle" @click="sidePanelCollapsed = !sidePanelCollapsed">
          <el-icon><DArrowRight v-if="sidePanelCollapsed" /><DArrowLeft v-else /></el-icon>
        </div>

        <div v-show="!sidePanelCollapsed" class="panel-content">
          <el-tabs v-model="activePanel" stretch>
            <!-- 输出生成 -->
            <el-tab-pane label="生成" name="generate">
              <div class="generate-section">
                <h4>一键生成</h4>
                <div class="generate-buttons">
                  <el-button @click="generateOutput('blog')" :loading="generating === 'blog'" :disabled="!sessionId">
                    <el-icon><Document /></el-icon>
                    生成博客
                  </el-button>
                  <el-button @click="generateOutput('podcast')" :loading="generating === 'podcast'" :disabled="!sessionId">
                    <el-icon><Headset /></el-icon>
                    生成播客
                  </el-button>
                  <el-button @click="generateOutput('mindmap')" :loading="generating === 'mindmap'" :disabled="!sessionId">
                    <el-icon><Share /></el-icon>
                    思维导图
                  </el-button>
                  <el-button @click="generateOutput('flashcard')" :loading="generating === 'flashcard'" :disabled="!sessionId">
                    <el-icon><Postcard /></el-icon>
                    记忆卡片
                  </el-button>
                  <el-button @click="generateOutput('quiz')" :loading="generating === 'quiz'" :disabled="!sessionId">
                    <el-icon><EditPen /></el-icon>
                    生成题目
                  </el-button>
                  <el-button @click="generateOutput('summary')" :loading="generating === 'summary'" :disabled="!sessionId">
                    <el-icon><Tickets /></el-icon>
                    对话总结
                  </el-button>
                </div>

                <el-divider />

                <h4>导出对话</h4>
                <div class="export-buttons">
                  <el-button size="small" @click="exportChat('markdown')">
                    <el-icon><Document /></el-icon> Markdown
                  </el-button>
                  <el-button size="small" @click="exportChat('pdf')">
                    <el-icon><Document /></el-icon> PDF
                  </el-button>
                  <el-button size="small" @click="exportChat('json')">
                    <el-icon><Document /></el-icon> JSON
                  </el-button>
                </div>
              </div>
            </el-tab-pane>

            <!-- 资料推荐 -->
            <el-tab-pane label="资料" name="discover">
              <div class="discover-section">
                <el-input
                  v-model="discoverQuery"
                  placeholder="搜索相关资料..."
                  @keyup.enter="fetchDiscoverSources"
                >
                  <template #append>
                    <el-button @click="fetchDiscoverSources" :loading="discoverLoading">
                      <el-icon><Search /></el-icon>
                    </el-button>
                  </template>
                </el-input>

                <div v-if="discoverLoading" class="discover-loading">
                  <el-icon class="is-loading"><Loading /></el-icon>
                  <span>搜索中...</span>
                </div>

                <div v-else-if="discoverResults" class="discover-results">
                  <div v-if="discoverResults.recommended?.length > 0" class="result-list">
                    <div v-for="(item, idx) in discoverResults.recommended" :key="idx" class="result-item">
                      <div class="result-header">
                        <span class="result-rank">#{{ item.rank }}</span>
                        <span class="result-source">{{ item.source }}</span>
                        <span class="result-score">{{ (item.score * 100).toFixed(0) }}%</span>
                      </div>
                      <div class="result-snippet">{{ item.snippet }}</div>
                    </div>
                  </div>
                  <el-empty v-else description="暂无推荐资料" />
                </div>
              </div>
            </el-tab-pane>

            <!-- 历史记录 -->
            <el-tab-pane label="历史" name="history">
              <div class="history-section">
                <div v-if="chatHistory.length === 0" class="empty-history">
                  <el-empty description="暂无历史对话" />
                </div>
                <div v-else class="history-list">
                  <div
                    v-for="(session, idx) in chatHistory"
                    :key="idx"
                    class="history-item"
                    @click="loadSession(session)"
                  >
                    <div class="history-title">{{ session.title || '未命名对话' }}</div>
                    <div class="history-meta">
                      <span>{{ session.messageCount }} 条消息</span>
                      <span>{{ formatDate(session.time) }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>

            <!-- 设置 -->
            <el-tab-pane label="设置" name="settings">
              <div class="settings-section">
                <el-form label-position="top" size="small">
                  <el-form-item label="AI模型">
                    <el-select v-model="settings.model" style="width: 100%">
                      <el-option label="GPT-4o (推荐)" value="gpt-4o" />
                      <el-option label="GPT-4o-mini (快速)" value="gpt-4o-mini" />
                      <el-option label="GPT-4 Turbo" value="gpt-4-turbo" />
                    </el-select>
                  </el-form-item>

                  <el-form-item label="回复风格">
                    <el-select v-model="settings.style" style="width: 100%">
                      <el-option label="简洁" value="concise" />
                      <el-option label="详细" value="detailed" />
                      <el-option label="学术" value="academic" />
                      <el-option label="通俗" value="casual" />
                    </el-select>
                  </el-form-item>

                  <el-form-item label="温度 (创造性)">
                    <el-slider v-model="settings.temperature" :min="0" :max="1" :step="0.1" show-stops />
                  </el-form-item>

                  <el-form-item label="启用RAG检索">
                    <el-switch v-model="settings.enableRAG" />
                  </el-form-item>

                  <el-form-item label="显示引用来源">
                    <el-switch v-model="settings.showCitations" />
                  </el-form-item>

                  <el-form-item label="自动滚动">
                    <el-switch v-model="settings.autoScroll" />
                  </el-form-item>
                </el-form>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" :title="uploadDialogTitle" width="500px">
      <el-upload
        class="upload-area"
        drag
        :auto-upload="false"
        :on-change="handleDialogFileSelect"
        :accept="uploadAccept"
        multiple
      >
        <el-icon class="upload-icon"><Upload /></el-icon>
        <div class="upload-text">将文件拖到此处，或点击上传</div>
        <div class="upload-hint">{{ uploadHint }}</div>
      </el-upload>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmUpload">确认上传</el-button>
      </template>
    </el-dialog>

    <!-- 生成结果对话框 -->
    <el-dialog v-model="generateResultVisible" :title="generateResultTitle" width="700px">
      <div class="generate-result-content" v-html="renderMarkdown(generateResultContent)"></div>
      <template #footer>
        <el-button @click="copyGenerateResult">
          <el-icon><CopyDocument /></el-icon> 复制
        </el-button>
        <el-button type="primary" @click="downloadGenerateResult">
          <el-icon><Download /></el-icon> 下载
        </el-button>
        <el-button @click="generateResultVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ChatDotRound, RefreshRight, Cpu, User, Document, Picture, Monitor, DataAnalysis,
  ArrowDown, ArrowUp, CopyDocument, Close, FolderAdd, Microphone, MagicStick,
  Promotion, DArrowRight, DArrowLeft, Headset, Share, Postcard, EditPen,
  Tickets, Search, Loading, Upload, Download
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt({ html: true, linkify: true, typographer: true })
const router = useRouter()
const API_BASE = 'http://localhost:8000/api/v1'
const getToken = () => localStorage.getItem('token')

// ==================== 状态定义 ====================
const messagesRef = ref(null)
const messages = ref([])
const inputText = ref('')
const loading = ref(false)
const loadingText = ref('正在思考中...')
const sessionId = ref('')
const chatMode = ref('chat')

// 文件上传
const pendingFiles = ref([])
const pendingImages = ref([])
const uploadDialogVisible = ref(false)
const uploadDialogTitle = ref('')
const uploadAccept = ref('')
const uploadHint = ref('')
const uploadType = ref('')
const dialogFiles = ref([])

// 语音输入
const isRecording = ref(false)

// 侧边面板
const sidePanelCollapsed = ref(false)
const activePanel = ref('generate')
const expandedCitations = ref(new Set())

// 生成功能
const generating = ref('')
const generateResultVisible = ref(false)
const generateResultTitle = ref('')
const generateResultContent = ref('')

// 资料发现
const discoverQuery = ref('')
const discoverLoading = ref(false)
const discoverResults = ref(null)

// 历史记录
const chatHistory = ref([])

// 设置
const settings = ref({
  model: 'gpt-4o',
  style: 'detailed',
  temperature: 0.7,
  enableRAG: true,
  showCitations: true,
  autoScroll: true
})

// ==================== 计算属性 ====================
const canSend = computed(() => {
  return inputText.value.trim() || pendingFiles.value.length > 0 || pendingImages.value.length > 0
})

// ==================== 生命周期 ====================
onMounted(() => {
  loadChatHistory()
})

// ==================== 消息发送 ====================
const sendMessage = async () => {
  if (!canSend.value || loading.value) return

  const userContent = inputText.value.trim()
  const files = [...pendingFiles.value]
  const images = [...pendingImages.value]

  // 构建用户消息
  const userMessage = {
    role: 'user',
    content: userContent,
    time: formatTime(new Date()),
    attachments: files.map(f => ({ name: f.name, type: f.type, size: f.size })),
    images: images.map(img => img.preview)
  }
  messages.value.push(userMessage)

  // 清空输入
  inputText.value = ''
  pendingFiles.value = []
  pendingImages.value = []

  loading.value = true
  loadingText.value = files.length > 0 ? '正在分析文件...' : '正在思考中...'
  scrollToBottom()

  try {
    const formData = new FormData()
    formData.append('question', userContent)
    formData.append('mode', chatMode.value)
    if (sessionId.value) {
      formData.append('session_id', sessionId.value)
    }

    // 添加文件
    files.forEach(file => {
      formData.append('files', file.raw)
    })

    // 添加图片
    images.forEach(img => {
      formData.append('images', img.raw)
    })

    // 添加设置
    formData.append('enable_rag', settings.value.enableRAG)
    formData.append('style', settings.value.style)

    const response = await axios.post(`${API_BASE}/chat/multimodal`, formData, {
      headers: {
        Authorization: `Bearer ${getToken()}`,
        'Content-Type': 'multipart/form-data'
      }
    })

    sessionId.value = response.data.session_id

    // 添加AI回复
    messages.value.push({
      role: 'assistant',
      content: response.data.answer,
      time: formatTime(new Date()),
      citations: settings.value.showCitations ? (response.data.citations || []) : []
    })

  } catch (error) {
    console.error('发送失败:', error)
    messages.value.push({
      role: 'assistant',
      content: `抱歉，处理请求时出错了：${error.response?.data?.detail || error.message}`,
      time: formatTime(new Date())
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const askQuestion = (question) => {
  inputText.value = question
  sendMessage()
}

const regenerateMessage = async (index) => {
  // 找到对应的用户消息
  let userMsgIndex = index - 1
  while (userMsgIndex >= 0 && messages.value[userMsgIndex].role !== 'user') {
    userMsgIndex--
  }
  if (userMsgIndex < 0) return

  const userMsg = messages.value[userMsgIndex]
  // 删除当前AI回复
  messages.value.splice(index, 1)

  // 重新发送
  inputText.value = userMsg.content
  await sendMessage()
}

// ==================== 文件处理 ====================
const handleFileSelect = (uploadFile) => {
  const file = uploadFile.raw
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.warning('文件大小不能超过50MB')
    return
  }
  pendingFiles.value.push({
    name: file.name,
    type: file.type,
    size: file.size,
    raw: file
  })
}

const handleImageSelect = async (uploadFile) => {
  const file = uploadFile.raw
  if (file.size > 20 * 1024 * 1024) {
    ElMessage.warning('图片大小不能超过20MB')
    return
  }
  const preview = await fileToBase64(file)
  pendingImages.value.push({
    name: file.name,
    preview,
    raw: file
  })
}

const removePendingFile = (index) => {
  pendingFiles.value.splice(index, 1)
}

const removePendingImage = (index) => {
  pendingImages.value.splice(index, 1)
}

const showUploadDialog = (type) => {
  uploadType.value = type
  dialogFiles.value = []

  const configs = {
    document: {
      title: '上传文档',
      accept: '.pdf,.doc,.docx,.ppt,.pptx,.txt,.md',
      hint: '支持 PDF、Word、PPT、TXT、Markdown'
    },
    image: {
      title: '上传图片',
      accept: 'image/*',
      hint: '支持 PNG、JPG、WEBP、GIF'
    },
    code: {
      title: '上传代码文件',
      accept: '.py,.js,.ts,.java,.cpp,.c,.go,.rs,.html,.css,.json',
      hint: '支持 Python、JavaScript、Java、C++ 等'
    },
    data: {
      title: '上传数据文件',
      accept: '.xlsx,.xls,.csv,.json',
      hint: '支持 Excel、CSV、JSON'
    }
  }

  const config = configs[type]
  uploadDialogTitle.value = config.title
  uploadAccept.value = config.accept
  uploadHint.value = config.hint
  uploadDialogVisible.value = true
}

const handleDialogFileSelect = (uploadFile) => {
  dialogFiles.value.push(uploadFile)
}

const confirmUpload = () => {
  dialogFiles.value.forEach(file => {
    if (uploadType.value === 'image') {
      handleImageSelect(file)
    } else {
      handleFileSelect(file)
    }
  })
  uploadDialogVisible.value = false
  dialogFiles.value = []
}

// ==================== 语音输入 ====================
const toggleVoiceInput = () => {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    ElMessage.warning('您的浏览器不支持语音输入')
    return
  }

  if (isRecording.value) {
    stopRecording()
  } else {
    startRecording()
  }
}

let recognition = null
const startRecording = () => {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  recognition = new SpeechRecognition()
  recognition.lang = 'zh-CN'
  recognition.continuous = true
  recognition.interimResults = true

  recognition.onresult = (event) => {
    let transcript = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript
    }
    inputText.value = transcript
  }

  recognition.onerror = () => {
    isRecording.value = false
    ElMessage.error('语音识别出错')
  }

  recognition.onend = () => {
    isRecording.value = false
  }

  recognition.start()
  isRecording.value = true
  ElMessage.success('开始录音，请说话...')
}

const stopRecording = () => {
  if (recognition) {
    recognition.stop()
  }
  isRecording.value = false
}

// ==================== 快捷操作 ====================
const handleQuickAction = (action) => {
  const prompts = {
    summarize: '请总结以上内容的要点',
    translate: '请将以上内容翻译成英文',
    explain: '请详细解释以上内容',
    simplify: '请用更简单的语言解释以上内容',
    expand: '请扩展以上内容，提供更多细节'
  }
  inputText.value = prompts[action] || ''
}

// ==================== 生成功能 ====================
const generateOutput = async (type) => {
  if (!sessionId.value) {
    ElMessage.warning('请先进行对话')
    return
  }

  generating.value = type

  try {
    let endpoint = ''
    let payload = {}

    switch (type) {
      case 'blog':
        endpoint = '/blog/generate_from_chat'
        payload = { conversation_id: sessionId.value, style: 'tutorial', language: 'zh' }
        break
      case 'podcast':
        endpoint = '/podcast-v2/generate'
        payload = { source_type: 'chat', source_id: sessionId.value, template: 'lecture', language: 'zh' }
        break
      case 'mindmap':
        endpoint = '/concept-map/generate'
        payload = { conversation_id: sessionId.value }
        break
      case 'flashcard':
        endpoint = '/study/generate-flashcards'
        payload = { conversation_id: sessionId.value }
        break
      case 'quiz':
        endpoint = '/question/generate-from-chat'
        payload = { conversation_id: sessionId.value, count: 5 }
        break
      case 'summary':
        endpoint = '/chat/summarize'
        payload = { session_id: sessionId.value }
        break
    }

    const response = await axios.post(`${API_BASE}${endpoint}`, payload, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    // 处理不同类型的响应
    if (type === 'blog' || type === 'podcast') {
      ElMessage.success('生成成功！正在跳转...')
      setTimeout(() => {
        router.push(type === 'blog' ? '/blog' : '/podcast')
      }, 1000)
    } else if (type === 'mindmap') {
      ElMessage.success('思维导图生成成功！正在跳转...')
      setTimeout(() => {
        router.push('/concept-map')
      }, 1000)
    } else {
      // 显示结果对话框
      generateResultTitle.value = getGenerateTitle(type)
      generateResultContent.value = formatGenerateResult(type, response.data)
      generateResultVisible.value = true
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generating.value = ''
  }
}

const getGenerateTitle = (type) => {
  const titles = {
    flashcard: '记忆卡片',
    quiz: '生成的题目',
    summary: '对话总结'
  }
  return titles[type] || '生成结果'
}

const formatGenerateResult = (type, data) => {
  if (type === 'summary') {
    return data.summary || data.content || JSON.stringify(data, null, 2)
  }
  if (type === 'flashcard') {
    if (Array.isArray(data.cards)) {
      return data.cards.map((card, i) =>
        `### 卡片 ${i + 1}\n**问题:** ${card.front}\n\n**答案:** ${card.back}`
      ).join('\n\n---\n\n')
    }
  }
  if (type === 'quiz') {
    if (Array.isArray(data.questions)) {
      return data.questions.map((q, i) =>
        `### 题目 ${i + 1}\n${q.content}\n\n**答案:** ${q.answer}`
      ).join('\n\n---\n\n')
    }
  }
  return JSON.stringify(data, null, 2)
}

const copyGenerateResult = () => {
  navigator.clipboard.writeText(generateResultContent.value)
  ElMessage.success('已复制到剪贴板')
}

const downloadGenerateResult = () => {
  const blob = new Blob([generateResultContent.value], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${generateResultTitle.value}.md`
  a.click()
  URL.revokeObjectURL(url)
}

// ==================== 导出对话 ====================
const exportChat = (format) => {
  if (messages.value.length === 0) {
    ElMessage.warning('暂无对话内容')
    return
  }

  let content = ''
  let filename = `对话记录_${new Date().toISOString().slice(0, 10)}`
  let mimeType = ''

  if (format === 'markdown') {
    content = messages.value.map(msg => {
      const role = msg.role === 'user' ? '**我**' : '**AI助教**'
      return `${role} (${msg.time})\n\n${msg.content}\n`
    }).join('\n---\n\n')
    filename += '.md'
    mimeType = 'text/markdown'
  } else if (format === 'json') {
    content = JSON.stringify(messages.value, null, 2)
    filename += '.json'
    mimeType = 'application/json'
  } else if (format === 'pdf') {
    ElMessage.info('PDF导出功能开发中')
    return
  }

  const blob = new Blob([content], { type: `${mimeType};charset=utf-8` })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('导出成功')
}

// ==================== 资料发现 ====================
const fetchDiscoverSources = async () => {
  if (!discoverQuery.value.trim()) {
    const lastUserMsg = messages.value.filter(m => m.role === 'user').pop()
    if (lastUserMsg) {
      discoverQuery.value = lastUserMsg.content
    } else {
      ElMessage.warning('请输入搜索关键词')
      return
    }
  }

  discoverLoading.value = true
  try {
    const response = await axios.get(`${API_BASE}/discover`, {
      params: { query: discoverQuery.value, top_k: 8 },
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    discoverResults.value = response.data
  } catch (error) {
    ElMessage.error('搜索失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    discoverLoading.value = false
  }
}

// ==================== 历史记录 ====================
const loadChatHistory = async () => {
  try {
    const response = await axios.get(`${API_BASE}/chat/sessions`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    chatHistory.value = response.data.sessions || []
  } catch (error) {
    console.error('加载历史记录失败:', error)
  }
}

const loadSession = async (session) => {
  try {
    const response = await axios.get(`${API_BASE}/chat/session/${session.id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    sessionId.value = session.id
    messages.value = response.data.messages || []
    ElMessage.success('已加载历史对话')
  } catch (error) {
    ElMessage.error('加载失败: ' + (error.response?.data?.detail || error.message))
  }
}

const startNewSession = () => {
  sessionId.value = ''
  messages.value = []
  pendingFiles.value = []
  pendingImages.value = []
  inputText.value = ''
  ElMessage.success('已开始新对话')
}

// ==================== 工具函数 ====================
const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

const formatTime = (date) => {
  const d = new Date(date)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const formatDate = (date) => {
  if (!date) return ''
  return new Date(date).toLocaleDateString('zh-CN')
}

const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

const fileToBase64 = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.readAsDataURL(file)
    reader.onload = () => resolve(reader.result)
    reader.onerror = error => reject(error)
  })
}

const getFileIcon = (type) => {
  if (!type) return 'Document'
  if (type.includes('pdf')) return 'Document'
  if (type.includes('word') || type.includes('doc')) return 'Document'
  if (type.includes('excel') || type.includes('sheet') || type.includes('csv')) return 'DataAnalysis'
  if (type.includes('image')) return 'Picture'
  if (type.includes('json') || type.includes('javascript') || type.includes('python')) return 'Monitor'
  return 'Document'
}

const getFileIconClass = (type) => {
  if (!type) return 'icon-doc'
  if (type.includes('pdf')) return 'icon-pdf'
  if (type.includes('word') || type.includes('doc')) return 'icon-word'
  if (type.includes('excel') || type.includes('sheet')) return 'icon-excel'
  if (type.includes('image')) return 'icon-image'
  if (type.includes('json') || type.includes('javascript') || type.includes('python')) return 'icon-code'
  return 'icon-doc'
}

const toggleCitations = (index) => {
  if (expandedCitations.value.has(index)) {
    expandedCitations.value.delete(index)
  } else {
    expandedCitations.value.add(index)
  }
}

const copyMessage = (content) => {
  navigator.clipboard.writeText(content)
  ElMessage.success('已复制到剪贴板')
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value && settings.value.autoScroll) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}
</script>

<style scoped>
.chat-studio {
  min-height: calc(100vh - 60px);
  background: #f5f7fa;
  padding: 24px;
  display: flex;
  flex-direction: column;
}

/* 顶部标题区 */
.studio-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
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

.title-icon { font-size: 30px; }

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 主内容区 */
.studio-content {
  flex: 1;
  display: flex;
  gap: 20px;
  min-height: 0;
  position: relative;
}

/* 对话面板 */
.chat-panel {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  margin-right: 340px; /* 为固定侧边面板留出空间 */
  transition: margin-right 0.3s;
}

.chat-panel.panel-collapsed {
  margin-right: 60px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
  background: #fafafa;
}

/* 欢迎区域 */
.welcome-section {
  text-align: center;
  padding: 40px 20px;
}

.welcome-icon {
  width: 80px;
  height: 80px;
  margin: 0 auto 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.welcome-icon .el-icon {
  font-size: 40px;
  color: #fff;
}

.welcome-section h2 {
  margin: 0 0 8px 0;
  color: #303133;
}

.welcome-section > p {
  margin: 0 0 30px 0;
  color: #909399;
}

/* 功能卡片 */
.feature-cards {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 30px;
}

.feature-card {
  padding: 20px;
  background: #f9fafb;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
  border: 2px solid transparent;
}

.feature-card:hover {
  background: #fff;
  border-color: #667eea;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.2);
}

.feature-icon {
  font-size: 32px;
  color: #667eea;
  margin-bottom: 8px;
}

.feature-title {
  display: block;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.feature-desc {
  display: block;
  font-size: 12px;
  color: #909399;
}

/* 快捷问题 */
.quick-questions h4 {
  margin: 0 0 12px 0;
  color: #606266;
}

.question-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.question-tags .el-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.question-tags .el-tag:hover {
  transform: scale(1.05);
}

/* 消息样式 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: messageIn 0.3s ease-out;
}

@keyframes messageIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.message.user { flex-direction: row-reverse; }

.message-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 20px;
  color: #fff;
}

.message.assistant .message-avatar {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.message.user .message-avatar {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.message-body {
  max-width: 70%;
}

.message.user .message-body { text-align: right; }

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.message.user .message-header { justify-content: flex-end; }

.message-name {
  font-weight: 600;
  font-size: 13px;
  color: #303133;
}

.message-time {
  font-size: 11px;
  color: #c0c4cc;
}

/* 附件样式 */
.message-attachments {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.message.user .message-attachments { justify-content: flex-end; }

.attachment-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #f0f2f5;
  border-radius: 6px;
  font-size: 12px;
}

.attachment-name { color: #303133; }
.attachment-size { color: #909399; }

.icon-pdf { color: #f5222d; }
.icon-word { color: #2f54eb; }
.icon-excel { color: #52c41a; }
.icon-image { color: #fa8c16; }
.icon-code { color: #722ed1; }
.icon-doc { color: #909399; }

/* 图片预览 */
.message-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.message.user .message-images { justify-content: flex-end; }

.preview-image {
  width: 120px;
  height: 120px;
  border-radius: 8px;
  cursor: pointer;
}

/* 消息内容 */
.message-content {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  display: inline-block;
  text-align: left;
}

.message.assistant .message-content {
  background: #fff;
  color: #303133;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.message.user .message-content {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-content :deep(p) { margin: 0 0 8px 0; }
.message-content :deep(p:last-child) { margin: 0; }
.message-content :deep(pre) {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
}
.message-content :deep(code) {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

/* 引用来源 */
.citations-section {
  margin-top: 10px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #f9fafb;
  overflow: hidden;
}

.citations-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f0f2f5;
  cursor: pointer;
  font-size: 13px;
  color: #606266;
}

.citations-header:hover { background: #e8eaed; }

.toggle-icon { margin-left: auto; }

.citations-list { padding: 10px; }

.citation-item {
  padding: 10px;
  margin-bottom: 8px;
  background: #fff;
  border-radius: 6px;
  border-left: 3px solid #667eea;
}

.citation-item:last-child { margin-bottom: 0; }

.citation-badge {
  display: inline-block;
  padding: 2px 8px;
  background: #667eea;
  color: #fff;
  border-radius: 10px;
  font-size: 11px;
  margin-right: 8px;
}

.citation-source {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.citation-page {
  font-size: 12px;
  color: #909399;
  margin-left: 8px;
}

.citation-snippet {
  margin-top: 6px;
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
}

/* 消息操作 */
.message-actions {
  margin-top: 8px;
  display: flex;
  gap: 8px;
}

/* 打字指示器 */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 16px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.typing-indicator span:not(.typing-text) {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #667eea;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) { animation-delay: 0.2s; }
.typing-indicator span:nth-child(3) { animation-delay: 0.4s; }

.typing-text {
  color: #909399;
  font-size: 13px;
  margin-left: 8px;
}

@keyframes typing {
  0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
  30% { transform: translateY(-8px); opacity: 1; }
}

/* 输入区域 */
.chat-input-area {
  padding: 16px 20px;
  background: #fff;
  border-top: 1px solid #e4e7ed;
}

.pending-files, .pending-images {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
}

.pending-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 8px;
  font-size: 13px;
}

.file-name {
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size { color: #909399; font-size: 12px; }

.pending-image {
  position: relative;
  width: 80px;
  height: 80px;
}

.pending-image .el-image {
  width: 100%;
  height: 100%;
  border-radius: 8px;
}

.pending-image .remove-btn {
  position: absolute;
  top: -8px;
  right: -8px;
}

.input-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.input-row {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

.input-row .el-textarea { flex: 1; }

.send-btn {
  width: 50px;
  height: 50px;
  font-size: 20px;
}

.input-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  text-align: right;
}

/* 侧边面板 - 固定定位 */
.side-panel {
  width: 320px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  position: fixed;
  right: 24px;
  top: 164px; /* header高度 + padding */
  bottom: 24px;
  transition: width 0.3s, right 0.3s;
  z-index: 100;
}

.side-panel.collapsed {
  width: 40px;
}

.panel-toggle {
  position: absolute;
  left: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: #fff;
  border-radius: 12px 0 0 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: -2px 0 8px rgba(0, 0, 0, 0.1);
  z-index: 10;
}

.panel-toggle:hover { background: #f5f7fa; }

.panel-content {
  flex: 1;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.panel-content :deep(.el-tabs) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.panel-content :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

/* 生成区域 */
.generate-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.generate-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.generate-buttons .el-button {
  justify-content: flex-start;
}

.export-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 资料发现 */
.discover-section .el-input { margin-bottom: 16px; }

.discover-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px;
  color: #909399;
}

.result-list { display: flex; flex-direction: column; gap: 12px; }

.result-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 3px solid #667eea;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.result-rank {
  padding: 2px 8px;
  background: #667eea;
  color: #fff;
  border-radius: 10px;
  font-size: 11px;
}

.result-source {
  flex: 1;
  font-weight: 600;
  font-size: 13px;
}

.result-score {
  font-size: 12px;
  color: #52c41a;
}

.result-snippet {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
}

/* 历史记录 */
.history-list { display: flex; flex-direction: column; gap: 8px; }

.history-item {
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.history-title {
  font-weight: 600;
  font-size: 14px;
  color: #303133;
  margin-bottom: 4px;
}

.history-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

/* 设置区域 */
.settings-section .el-form-item { margin-bottom: 16px; }

/* 上传对话框 */
.upload-area {
  width: 100%;
}

.upload-area :deep(.el-upload-dragger) {
  width: 100%;
  height: 200px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.upload-icon {
  font-size: 48px;
  color: #667eea;
  margin-bottom: 12px;
}

.upload-text {
  font-size: 14px;
  color: #606266;
  margin-bottom: 4px;
}

.upload-hint {
  font-size: 12px;
  color: #909399;
}

/* 生成结果对话框 */
.generate-result-content {
  max-height: 400px;
  overflow-y: auto;
  line-height: 1.8;
}

/* 响应式 */
@media (max-width: 1200px) {
  .chat-panel {
    margin-right: 0;
  }
  .chat-panel.panel-collapsed {
    margin-right: 0;
  }
  .side-panel {
    position: fixed;
    right: 12px;
    top: auto;
    bottom: 12px;
    width: 300px;
    max-height: 60vh;
    border-radius: 12px;
  }
  .side-panel.collapsed {
    width: 40px;
    height: 40px;
    max-height: 40px;
  }
  .feature-cards { grid-template-columns: repeat(2, 1fr); }
}

@media (max-width: 768px) {
  .chat-studio { padding: 12px; }
  .studio-header { flex-direction: column; gap: 12px; text-align: center; }
  .feature-cards { grid-template-columns: 1fr; }
  .message-body { max-width: 85%; }
  .side-panel {
    right: 8px;
    bottom: 8px;
    width: calc(100% - 16px);
    max-height: 50vh;
  }
  .side-panel.collapsed {
    width: 40px;
    height: 40px;
  }
}

/* 滚动条 */
.chat-messages::-webkit-scrollbar { width: 6px; }
.chat-messages::-webkit-scrollbar-thumb { background: #dcdfe6; border-radius: 3px; }
.chat-messages::-webkit-scrollbar-thumb:hover { background: #c0c4cc; }
</style>
