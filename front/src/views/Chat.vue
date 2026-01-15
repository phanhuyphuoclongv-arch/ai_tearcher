<template>
  <div class="chat-page">
    <div class="chat-header">
      <div class="header-left">
        <h2 class="page-title">🤖 AI智能助教对话</h2>
        <p class="page-subtitle">我是你的AI学习助手，有什么问题尽管问我！</p>
        <div class="conversation-id" v-if="sessionId">
          <el-tag size="small" type="info">对话ID: {{ sessionId }}</el-tag>
        </div>
      </div>
      <div class="header-actions" v-if="messages.length > 0">
        <el-button type="warning" @click="openDiscoverDrawer">
          <el-icon><Search /></el-icon>
          资料推荐
        </el-button>
        <el-button type="success" @click="generateBlog" :loading="generatingBlog">
          <el-icon><Document /></el-icon>
          生成博客
        </el-button>
        <el-button type="primary" @click="generatePodcast" :loading="generatingPodcast">
          <el-icon><Microphone /></el-icon>
          生成播客
        </el-button>
        <el-button type="info" @click="openNoteDialog">
          <el-icon><Edit /></el-icon>
          创建笔记
        </el-button>
        <el-button @click="$router.push('/wrong-questions')" plain>
          <el-icon><DocumentCopy /></el-icon>
          错题本
        </el-button>
      </div>
    </div>
    
    <el-card class="chat-card" shadow="never">
      <div class="chat-messages" ref="messagesRef">
        <!-- 欢迎信息 -->
        <div class="welcome-message" v-if="messages.length === 0">
          <div class="welcome-icon">👋</div>
          <h3>欢迎使用AI晾能助教</h3>
          <p>你可以问我关于课程的任何问题</p>
          <div class="example-questions">
            <div class="example-item" @click="askExample('请解释一下数据结构中的树是什么？')">
              <el-icon><ChatLineRound /></el-icon>
              数据结构中的树是什么？
            </div>
            <div class="example-item" @click="askExample('如何理解面向对象编程？')">
              <el-icon><ChatLineRound /></el-icon>
              如何理解面向对象编程？
            </div>
            <div class="example-item" @click="askExample('算法复杂度怎么计算？')">
              <el-icon><ChatLineRound /></el-icon>
              算法复杂度怎么计算？
            </div>
          </div>
        </div>
        
        <!-- 对话消息 -->
        <div
          v-for="(message, index) in messages"
          :key="index"
          :class="['message-item', message.role]"
        >
          <div class="message-avatar">
            <el-icon v-if="message.role === 'user'"><User /></el-icon>
            <el-icon v-else><Cpu /></el-icon>
          </div>
          
          <div class="message-content">
            <div class="message-header">
              <span class="message-name">{{ message.role === 'user' ? '我' : 'AI助教' }}</span>
              <span class="message-time">{{ message.time }}</span>
            </div>
            <div class="message-text">
              {{ message.content }}
            </div>

            <!-- Citations 引用来源 -->
            <div v-if="message.citations && message.citations.length > 0" class="citations-section">
              <div class="citations-header" @click="toggleCitations(index)">
                <el-icon><Document /></el-icon>
                <span class="citations-title">引用来源 ({{ message.citations.length }})</span>
                <el-icon class="toggle-icon">
                  <ArrowDown v-if="!expandedCitations.has(index)" />
                  <ArrowUp v-else />
                </el-icon>
              </div>

              <div v-show="expandedCitations.has(index)" class="citations-list">
                <div
                  v-for="(citation, citIndex) in message.citations"
                  :key="citIndex"
                  class="citation-item"
                >
                  <div class="citation-header">
                    <span class="citation-badge">[{{ citIndex + 1 }}]</span>
                    <span class="citation-source">{{ citation.source }}</span>
                    <span class="citation-page" v-if="citation.page">第 {{ citation.page }} 页</span>
                    <span class="citation-score">相关度: {{ (citation.score * 100).toFixed(0) }}%</span>
                  </div>
                  <div class="citation-snippet">{{ citation.snippet }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 加载中 -->
        <div v-if="loading" class="message-item assistant">
          <div class="message-avatar">
            <el-icon><Cpu /></el-icon>
          </div>
          <div class="message-content">
            <div class="message-header">
              <span class="message-name">AI助教</span>
            </div>
            <div class="typing-indicator">
              <span></span>
              <span></span>
              <span></span>
              <span class="typing-text">正在思考中...</span>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 输入区 -->
      <div class="chat-input-area">
        <el-input
          v-model="question"
          type="textarea"
          :rows="3"
          placeholder="请输入你的问题... (Ctrl + Enter 发送)"
          @keydown.enter.ctrl="handleSend"
          class="input-box"
        />
        <div class="input-actions">
          <div class="input-tips">
            <el-icon><InfoFilled /></el-icon>
            <span>Ctrl + Enter 快捷发送</span>
          </div>
          <el-button type="primary" @click="handleSend" :loading="loading" size="large">
            <el-icon v-if="!loading"><Position /></el-icon>
            发送消息
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- Resource Discovery Drawer -->
    <el-drawer
      v-model="discoverDrawerVisible"
      title="📚 资料推荐"
      size="50%"
      direction="rtl"
    >
      <div class="discover-content">
        <div class="discover-search">
          <el-input
            v-model="discoverQuery"
            placeholder="输入关键词搜索相关资料..."
            clearable
          >
            <template #append>
              <el-button @click="fetchDiscoverSources" :loading="discoverLoading">
                <el-icon><Search /></el-icon>
              </el-button>
            </template>
          </el-input>
        </div>

        <div v-if="discoverLoading" class="discover-loading">
          <el-icon class="is-loading"><Loading /></el-icon>
          <span>正在搜索推荐资料...</span>
        </div>

        <div v-if="!discoverLoading && discoverResults" class="discover-results">
          <!-- Recommended Sources -->
          <div class="discover-section">
            <h3 class="section-title">推荐资料</h3>
            <div v-if="discoverResults.recommended && discoverResults.recommended.length > 0" class="recommended-list">
              <div
                v-for="(item, index) in discoverResults.recommended"
                :key="index"
                class="recommended-item"
              >
                <div class="recommended-header">
                  <span class="recommended-rank">#{{ item.rank }}</span>
                  <span class="recommended-source">{{ item.source }}</span>
                  <span class="recommended-score">{{ (item.score * 100).toFixed(0) }}%</span>
                </div>
                <div class="recommended-reason">
                  <el-icon><InfoFilled /></el-icon>
                  {{ item.reason }}
                </div>
                <div class="recommended-snippet">
                  {{ item.snippet }}
                </div>
                <div class="recommended-meta">
                  <span v-if="item.page">第 {{ item.page }} 页</span>
                  <span v-if="item.section_title">{{ item.section_title }}</span>
                </div>
              </div>
            </div>
            <el-empty v-else description="暂无推荐资料" />
          </div>

          <!-- Related Concepts -->
          <div class="discover-section" v-if="discoverResults.related_concepts && discoverResults.related_concepts.length > 0">
            <h3 class="section-title">相关概念</h3>
            <div class="concepts-list">
              <el-tag
                v-for="(concept, index) in discoverResults.related_concepts"
                :key="index"
                type="info"
                class="concept-tag"
              >
                {{ concept }}
              </el-tag>
            </div>
          </div>

          <!-- Next Actions -->
          <div class="discover-section" v-if="discoverResults.next_actions && discoverResults.next_actions.length > 0">
            <h3 class="section-title">学习建议</h3>
            <ul class="actions-list">
              <li v-for="(action, index) in discoverResults.next_actions" :key="index">
                {{ action }}
              </li>
            </ul>
          </div>
        </div>
      </div>
    </el-drawer>

    <!-- 创建笔记对话框 -->
    <el-dialog v-model="noteDialogVisible" title="创建学习笔记" width="600px">
      <el-form :model="noteForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="noteForm.title" placeholder="请输入笔记标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="noteForm.content" type="textarea" :rows="8" placeholder="请输入笔记内容" />
        </el-form-item>
        <el-form-item label="笔记类型">
          <el-select v-model="noteForm.note_type" placeholder="选择类型">
            <el-option label="学习笔记" value="study_note" />
            <el-option label="错题整理" value="wrong_answer_review" />
            <el-option label="思考总结" value="thinking_summary" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="noteDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveNote" :loading="savingNote">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { chat, getChatHistory, createNote } from '../api'
import { ElMessage } from 'element-plus'
import { User, ChatDotRound, Cpu, ChatLineRound, InfoFilled, Position, Document, ArrowDown, ArrowUp, Microphone, Search, Loading, Edit } from '@element-plus/icons-vue'
import axios from 'axios'

const router = useRouter()
const API_BASE = 'http://localhost:8000/api/v1'
const getToken = () => localStorage.getItem('token')

const expandedCitations = ref(new Set())

const messagesRef = ref(null)
const messages = ref([])
const question = ref('')
const loading = ref(false)
const sessionId = ref('')
const generatingBlog = ref(false)
const generatingPodcast = ref(false)

// Discover drawer state
const discoverDrawerVisible = ref(false)
const discoverQuery = ref('')
const discoverLoading = ref(false)
const discoverResults = ref(null)

// Note dialog state
const noteDialogVisible = ref(false)
const savingNote = ref(false)
const noteForm = ref({
  title: '',
  content: '',
  note_type: 'study_note'
})

onMounted(() => {
  loadHistory()
})

const loadHistory = async () => {
  try {
    const history = await getChatHistory({ limit: 10 })
    messages.value = history.map(item => ([
      {
        role: 'user',
        content: item.question,
        time: formatTime(item.create_time)
      },
      {
        role: 'assistant',
        content: item.answer,
        time: formatTime(item.create_time)
      }
    ])).flat()
    
    scrollToBottom()
  } catch (error) {
    console.error('加载历史记录失败:', error)
    // 不显示错误提示，让用户可以正常使用
  }
}

const askExample = (exampleQuestion) => {
  question.value = exampleQuestion
  handleSend()
}

const handleSend = async () => {
  if (!question.value.trim()) {
    ElMessage.warning('请输入问题')
    return
  }
  
  const userMessage = {
    role: 'user',
    content: question.value,
    time: formatTime(new Date())
  }
  
  messages.value.push(userMessage)
  const currentQuestion = question.value
  question.value = ''
  
  loading.value = true
  scrollToBottom()
  
  try {
    const response = await chat({
      question: currentQuestion,
      session_id: sessionId.value || undefined
    })
    
    sessionId.value = response.session_id

    messages.value.push({
      role: 'assistant',
      content: response.answer,
      time: formatTime(new Date()),
      citations: response.citations || [],
      rag_used: response.rag_used || false
    })
    
    scrollToBottom()
  } catch (error) {
    console.error('发送失败:', error)
    
    // 显示详细错误信息
    let errorMsg = '发送失败，请重试'
    if (error.response) {
      errorMsg = `服务器错误: ${error.response.data?.detail || error.response.statusText}`
    } else if (error.request) {
      errorMsg = '无法连接到服务器，请检查后端服务是否启动'
    }
    
    ElMessage.error(errorMsg)
    
    // 添加错误提示消息
    messages.value.push({
      role: 'assistant',
      content: `抱歉，出现了一些问题：${errorMsg}\n\n请稍后再试或联系管理员。`,
      time: formatTime(new Date())
    })
  } finally {
    loading.value = false
  }
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesRef.value) {
      messagesRef.value.scrollTop = messagesRef.value.scrollHeight
    }
  })
}

const formatTime = (date) => {
  const d = new Date(date)
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  return `${hours}:${minutes}`
}

// 生成博客
const generateBlog = async () => {
  if (!sessionId.value) {
    ElMessage.warning('请先进行对话')
    return
  }

  generatingBlog.value = true
  try {
    const response = await axios.post(
      `${API_BASE}/blog/generate_from_chat`,
      {
        conversation_id: sessionId.value,
        style: 'tutorial',
        language: 'zh'
      },
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )

    ElMessage.success('博客生成成功!正在跳转...')
    setTimeout(() => {
      router.push('/blog')
    }, 1000)
  } catch (error) {
    ElMessage.error('生成博客失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generatingBlog.value = false
  }
}

// 生成播客
const generatePodcast = async () => {
  if (!sessionId.value) {
    ElMessage.warning('请先进行对话')
    return
  }

  generatingPodcast.value = true
  try {
    const response = await axios.post(
      `${API_BASE}/podcast/generate_from_chat`,
      {
        conversation_id: sessionId.value,
        style: 'lecture',
        language: 'zh',
        speed: 'normal'
      },
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )

    ElMessage.success('播客生成成功!正在跳转...')
    setTimeout(() => {
      router.push('/podcast')
    }, 1000)
  } catch (error) {
    ElMessage.error('生成播客失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generatingPodcast.value = false
  }
}

const toggleCitations = (index) => {
  if (expandedCitations.value.has(index)) {
    expandedCitations.value.delete(index)
  } else {
    expandedCitations.value.add(index)
  }
}

// Resource Discovery functions
const openDiscoverDrawer = () => {
  // Use the last user message as default query
  const lastUserMessage = messages.value.filter(m => m.role === 'user').pop()
  if (lastUserMessage) {
    discoverQuery.value = lastUserMessage.content
  }
  discoverDrawerVisible.value = true

  // Auto-fetch if we have a query
  if (discoverQuery.value) {
    fetchDiscoverSources()
  }
}

const fetchDiscoverSources = async () => {
  if (!discoverQuery.value.trim()) {
    ElMessage.warning('请输入查询关键词')
    return
  }

  discoverLoading.value = true
  try {
    const response = await axios.get(
      `${API_BASE}/discover`,
      {
        params: {
          query: discoverQuery.value,
          top_k: 8
        },
        headers: { Authorization: `Bearer ${getToken()}` }
      }
    )

    discoverResults.value = response.data
    ElMessage.success('资料推荐成功')
  } catch (error) {
    ElMessage.error('获取推荐失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    discoverLoading.value = false
  }
}

const openNoteDialog = () => {
  // 将最近的对话内容作为笔记内容
  if (messages.value.length > 0) {
    const lastMessage = messages.value[messages.value.length - 1]
    noteForm.value.content = lastMessage.content
    noteForm.value.title = `AI对话笔记 - ${new Date().toLocaleString()}`
  }
  noteDialogVisible.value = true
}

const saveNote = async () => {
  if (!noteForm.value.title || !noteForm.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  try {
    savingNote.value = true
    await createNote(noteForm.value)
    ElMessage.success('笔记创建成功')
    noteDialogVisible.value = false
    // 重置表单
    noteForm.value = {
      title: '',
      content: '',
      note_type: 'study_note'
    }
  } catch (error) {
    console.error('创建笔记失败:', error)
    ElMessage.error('创建笔记失败')
  } finally {
    savingNote.value = false
  }
}
</script>

<style scoped>
.chat-page {
  max-width: 1000px;
  margin: 0 auto;
}

.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 30px;
  gap: 20px;
}

.header-left {
  flex: 1;
}

.header-actions {
  display: flex;
  gap: 12px;
  flex-shrink: 0;
}

.page-title {
  margin: 0 0 10px 0;
  font-size: 32px;
  font-weight: 600;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.page-subtitle {
  margin: 0 0 8px 0;
  color: #909399;
  font-size: 16px;
}

.conversation-id {
  margin-top: 8px;
}

.chat-card {
  border-radius: 12px;
  overflow: hidden;
}

.chat-card :deep(.el-card__body) {
  padding: 0;
  display: flex;
  flex-direction: column;
  height: calc(100vh - 300px);
  min-height: 600px;
}

/* 欢迎信息 */
.welcome-message {
  text-align: center;
  padding: 60px 20px;
}

.welcome-icon {
  font-size: 64px;
  margin-bottom: 20px;
}

.welcome-message h3 {
  margin: 0 0 10px 0;
  font-size: 24px;
  color: #303133;
}

.welcome-message p {
  margin: 0 0 30px 0;
  color: #909399;
  font-size: 16px;
}

.example-questions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 500px;
  margin: 0 auto;
}

.example-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 15px 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  color: #606266;
}

.example-item:hover {
  background-color: #ecf5ff;
  color: #409eff;
  transform: translateX(5px);
}

/* 消息区域 */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 30px;
  background-color: #fafafa;
}

.message-item {
  display: flex;
  gap: 15px;
  margin-bottom: 25px;
  animation: messageSlideIn 0.3s ease-out;
}

@keyframes messageSlideIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.message-avatar {
  width: 45px;
  height: 45px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 22px;
  color: #fff;
}

.message-item.user .message-avatar {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.message-item.assistant .message-avatar {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.message-content {
  flex: 1;
  max-width: 75%;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.message-name {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.message-time {
  font-size: 12px;
  color: #c0c4cc;
}

.message-text {
  background-color: #fff;
  padding: 15px 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  line-height: 1.6;
  word-wrap: break-word;
  white-space: pre-wrap;
  color: #606266;
}

.message-item.user .message-content {
  margin-left: auto;
}

.message-item.user .message-text {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
}

/* 打字指示 */
.typing-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 15px 20px;
  background-color: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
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

.typing-text {
  color: #909399;
  font-size: 14px;
  margin-left: 8px;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
    opacity: 0.5;
  }
  30% {
    transform: translateY(-10px);
    opacity: 1;
  }
}

/* 输入区域 */
.chat-input-area {
  padding: 25px;
  background-color: #fff;
  border-top: 1px solid #ebeef5;
}

.input-box {
  margin-bottom: 15px;
}

.input-box :deep(.el-textarea__inner) {
  border-radius: 8px;
  border: 2px solid #e4e7ed;
  transition: all 0.3s;
  font-size: 15px;
  resize: none;
}

.input-box :deep(.el-textarea__inner):focus {
  border-color: #52c41a;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.input-tips {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  color: #909399;
}

.input-actions .el-button {
  padding: 12px 32px;
  border-radius: 8px;
  font-size: 15px;
}

/* 滚动条样式 */
.chat-messages::-webkit-scrollbar {
  width: 6px;
}

.chat-messages::-webkit-scrollbar-thumb {
  background-color: #dcdfe6;
  border-radius: 3px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
  background-color: #c0c4cc;
}

/* Citations 引用来源样式 */
.citations-section {
  margin-top: 12px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background-color: #f9fafb;
  overflow: hidden;
}

.citations-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 15px;
  background-color: #f0f2f5;
  cursor: pointer;
  transition: background-color 0.2s;
  user-select: none;
}

.citations-header:hover {
  background-color: #e8eaed;
}

.citations-title {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
}

.toggle-icon {
  font-size: 14px;
  color: #909399;
  transition: transform 0.3s;
}

.citations-list {
  padding: 12px;
  animation: slideDown 0.3s ease-out;
}

@keyframes slideDown {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.citation-item {
  padding: 12px;
  margin-bottom: 10px;
  background-color: #fff;
  border-radius: 6px;
  border-left: 3px solid #409eff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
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
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 20px;
  padding: 0 6px;
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  border-radius: 10px;
}

.citation-source {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
  flex: 1;
}

.citation-page {
  font-size: 12px;
  color: #909399;
  padding: 2px 8px;
  background-color: #f0f2f5;
  border-radius: 4px;
}

.citation-score {
  font-size: 12px;
  color: #67c23a;
  font-weight: 600;
  padding: 2px 8px;
  background-color: #f0f9ff;
  border-radius: 4px;
}

.citation-snippet {
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
  padding: 8px 10px;
  background-color: #fafafa;
  border-radius: 4px;
  border-left: 2px solid #e4e7ed;
}

/* 响应式 */
@media (max-width: 768px) {
  .page-title {
    font-size: 24px;
  }

  .chat-card :deep(.el-card__body) {
    height: calc(100vh - 250px);
  }

  .chat-messages {
    padding: 20px 15px;
  }

  .message-content {
    max-width: 85%;
  }

  .input-tips {
    display: none;
  }

  .citation-header {
    font-size: 12px;
  }

  .citation-snippet {
    font-size: 12px;
  }
}

/* Discover Drawer Styles */
.discover-content {
  padding: 20px;
}

.discover-search {
  margin-bottom: 24px;
}

.discover-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  gap: 16px;
  color: #909399;
}

.discover-loading .el-icon {
  font-size: 48px;
}

.discover-results {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.discover-section {
  background-color: #f9fafb;
  border-radius: 8px;
  padding: 20px;
}

.section-title {
  margin: 0 0 16px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.recommended-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.recommended-item {
  background-color: white;
  border-radius: 8px;
  padding: 16px;
  border-left: 4px solid #409eff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  transition: all 0.3s;
}

.recommended-item:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateX(4px);
}

.recommended-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.recommended-rank {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32px;
  height: 24px;
  padding: 0 8px;
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  color: white;
  font-size: 12px;
  font-weight: 700;
  border-radius: 12px;
}

.recommended-source {
  flex: 1;
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.recommended-score {
  font-size: 12px;
  color: #67c23a;
  font-weight: 600;
  padding: 4px 10px;
  background-color: #f0f9ff;
  border-radius: 12px;
}

.recommended-reason {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  background-color: #fff7e6;
  border-radius: 6px;
  margin-bottom: 12px;
  font-size: 13px;
  color: #e6a23c;
  font-weight: 500;
}

.recommended-snippet {
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
  padding: 12px;
  background-color: #fafafa;
  border-radius: 6px;
  margin-bottom: 8px;
}

.recommended-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
}

.recommended-meta span {
  padding: 4px 8px;
  background-color: #f0f2f5;
  border-radius: 4px;
}

.concepts-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.concept-tag {
  font-size: 13px;
  padding: 8px 14px;
  cursor: default;
}

.actions-list {
  margin: 0;
  padding-left: 24px;
}

.actions-list li {
  margin-bottom: 12px;
  line-height: 1.6;
  color: #606266;
  font-size: 14px;
}

.actions-list li:last-child {
  margin-bottom: 0;
}
</style>
