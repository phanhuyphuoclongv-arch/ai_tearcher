<template>
  <div class="podcast-container">
    <el-card class="header-card">
      <div class="header-content">
        <div>
          <h2>🎙️ 播客工作室</h2>
          <p class="subtitle">从聊天、博客、答题记录生成播客并在线播放</p>
        </div>
        <el-button type="primary" size="large" @click="showGenerateDialog = true">
          <el-icon><Plus /></el-icon>
          生成新播客
        </el-button>
      </div>
    </el-card>

    <!-- 播客列表 -->
    <el-card class="list-card" v-loading="loading">
      <template #header>
        <div class="card-header">
          <span>我的播客</span>
          <el-tag>共 {{ podcasts.length }} 集</el-tag>
        </div>
      </template>

      <el-empty v-if="podcasts.length === 0" description="还没有播客，快去生成一集吧！" />

      <div class="podcast-list" v-else>
        <div class="podcast-item" v-for="podcast in podcasts" :key="podcast.id">
          <div class="podcast-header">
            <h3>{{ podcast.title }}</h3>
            <el-tag :type="podcast.status === 'ready' ? 'success' : 'info'">
              {{ podcast.status === 'ready' ? '可播放' : '草稿' }}
            </el-tag>
          </div>

          <div class="podcast-meta">
            <span><el-icon><Clock /></el-icon> {{ formatDate(podcast.create_time) }}</span>
            <span><el-icon><Timer /></el-icon> 约 {{ formatDuration(podcast.duration_est_sec) }}</span>
            <span><el-icon><Document /></el-icon> {{ getSourceType(podcast.source_type) }}</span>
          </div>

          <div class="podcast-actions">
            <el-button
              type="primary"
              size="small"
              @click="playPodcast(podcast)"
              :disabled="isPlaying && currentPodcast?.id === podcast.id"
            >
              <el-icon v-if="isPlaying && currentPodcast?.id === podcast.id"><VideoPause /></el-icon>
              <el-icon v-else><VideoPlay /></el-icon>
              {{ isPlaying && currentPodcast?.id === podcast.id ? '播放中' : '播放' }}
            </el-button>

            <el-button size="small" @click="viewScript(podcast)">
              <el-icon><View /></el-icon>
              查看稿件
            </el-button>

            <el-button
              size="small"
              type="success"
              @click="markReady(podcast.id)"
              v-if="podcast.status === 'draft'"
            >
              <el-icon><Check /></el-icon>
              标记为可播放
            </el-button>

            <el-button size="small" type="danger" @click="deletePodcast(podcast.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 播放器 -->
    <el-card class="player-card" v-if="currentPodcast">
      <div class="player-content">
        <div class="player-info">
          <h3>{{ currentPodcast.title }}</h3>
          <p>{{ playbackStatus }}</p>
        </div>

        <div class="player-controls">
          <el-button-group>
            <el-button @click="togglePlay" :type="isPlaying ? 'warning' : 'primary'">
              <el-icon v-if="isPlaying"><VideoPause /></el-icon>
              <el-icon v-else><VideoPlay /></el-icon>
              {{ isPlaying ? '暂停' : '播放' }}
            </el-button>

            <el-button @click="stopPlay" type="danger">
              <el-icon><Close /></el-icon>
              停止
            </el-button>
          </el-button-group>

          <div class="speed-control">
            <span>语速:</span>
            <el-radio-group v-model="playbackRate" @change="changeRate" size="small">
              <el-radio-button :label="0.75">0.75x</el-radio-button>
              <el-radio-button :label="1.0">1.0x</el-radio-button>
              <el-radio-button :label="1.25">1.25x</el-radio-button>
              <el-radio-button :label="1.5">1.5x</el-radio-button>
            </el-radio-group>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 生成播客对话框 -->
    <el-dialog
      v-model="showGenerateDialog"
      title="生成播客"
      width="600px"
    >
      <el-form :model="generateForm" label-width="100px">
        <el-form-item label="来源类型">
          <el-select v-model="generateForm.sourceType" style="width: 100%">
            <el-option label="聊天历史" value="chat" />
            <el-option label="博客文章" value="blog" />
            <el-option label="答题记录" value="attempt" />
          </el-select>
        </el-form-item>

        <el-form-item
          :label="generateForm.sourceType === 'chat' ? '对话ID' : generateForm.sourceType === 'blog' ? '博客ID' : '答题ID'"
        >
          <el-input
            v-model="generateForm.sourceId"
            :placeholder="'请输入' + (generateForm.sourceType === 'chat' ? '对话ID' : generateForm.sourceType === 'blog' ? '博客ID' : '答题记录ID')"
          />
        </el-form-item>

        <el-form-item label="播客风格">
          <el-select v-model="generateForm.style" style="width: 100%">
            <el-option label="讲解式" value="lecture" />
            <el-option label="复习式" value="review" />
          </el-select>
        </el-form-item>

        <el-form-item label="语速">
          <el-radio-group v-model="generateForm.speed">
            <el-radio label="slow">慢速</el-radio>
            <el-radio label="normal">正常</el-radio>
            <el-radio label="fast">快速</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="语言">
          <el-radio-group v-model="generateForm.language">
            <el-radio label="zh">中文</el-radio>
            <el-radio label="en">英文</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="generatePodcast" :loading="generating">
          生成播客
        </el-button>
      </template>
    </el-dialog>

    <!-- 查看稿件对话框 -->
    <el-dialog
      v-model="showScriptDialog"
      :title="currentScript?.title"
      width="80%"
      top="5vh"
    >
      <div class="script-content">
        <el-tabs v-model="scriptTab">
          <el-tab-pane label="Markdown格式" name="markdown">
            <div v-html="renderMarkdown(currentScript?.script_md || '')"></div>
          </el-tab-pane>
          <el-tab-pane label="纯文本(朗读)" name="plain">
            <pre class="plain-text">{{ currentScript?.script_plain }}</pre>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus, Clock, Timer, Document, VideoPlay, VideoPause,
  View, Check, Delete, Close
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt()

const API_BASE = 'http://localhost:8000/api/v1'

const loading = ref(false)
const generating = ref(false)
const podcasts = ref([])
const showGenerateDialog = ref(false)
const showScriptDialog = ref(false)
const currentPodcast = ref(null)
const currentScript = ref(null)
const scriptTab = ref('markdown')

// 播放器状态
const isPlaying = ref(false)
const playbackStatus = ref('准备播放')
const playbackRate = ref(1.0)
let speechSynthesis = null
let utterance = null

const generateForm = ref({
  sourceType: 'chat',
  sourceId: '',
  style: 'lecture',
  speed: 'normal',
  language: 'zh'
})

// 获取token
const getToken = () => localStorage.getItem('token')

// 获取播客列表
const fetchPodcasts = async () => {
  loading.value = true
  try {
    const response = await axios.get(`${API_BASE}/podcast/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    podcasts.value = response.data.episodes || []
  } catch (error) {
    ElMessage.error('获取播客列表失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// 生成播客
const generatePodcast = async () => {
  if (!generateForm.value.sourceId) {
    ElMessage.warning('请输入来源ID')
    return
  }

  generating.value = true
  try {
    let endpoint = ''
    let payload = {
      style: generateForm.value.style,
      language: generateForm.value.language,
      speed: generateForm.value.speed
    }

    if (generateForm.value.sourceType === 'chat') {
      endpoint = '/podcast/generate_from_chat'
      payload.conversation_id = generateForm.value.sourceId
    } else if (generateForm.value.sourceType === 'blog') {
      endpoint = '/podcast/generate_from_blog'
      payload.blog_id = parseInt(generateForm.value.sourceId)
    } else if (generateForm.value.sourceType === 'attempt') {
      endpoint = '/podcast/generate_from_attempt'
      payload.attempt_id = parseInt(generateForm.value.sourceId)
    }

    const response = await axios.post(
      `${API_BASE}${endpoint}`,
      payload,
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )

    ElMessage.success('播客生成成功!')
    showGenerateDialog.value = false
    generateForm.value.sourceId = ''
    await fetchPodcasts()
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generating.value = false
  }
}

// 播放播客
const playPodcast = (podcast) => {
  if (isPlaying.value && currentPodcast.value?.id === podcast.id) {
    pausePlay()
    return
  }

  stopPlay()
  currentPodcast.value = podcast

  // 初始化 Web Speech API
  if ('speechSynthesis' in window) {
    speechSynthesis = window.speechSynthesis
    utterance = new SpeechSynthesisUtterance(podcast.script_plain)

    utterance.lang = podcast.language === 'en' ? 'en-US' : 'zh-CN'
    utterance.rate = playbackRate.value
    utterance.pitch = 1.0
    utterance.volume = 1.0

    utterance.onstart = () => {
      isPlaying.value = true
      playbackStatus.value = '正在播放...'
    }

    utterance.onend = () => {
      isPlaying.value = false
      playbackStatus.value = '播放完成'
    }

    utterance.onerror = (event) => {
      isPlaying.value = false
      playbackStatus.value = '播放出错'
      ElMessage.error('播放失败: ' + event.error)
    }

    speechSynthesis.speak(utterance)
  } else {
    ElMessage.error('您的浏览器不支持语音合成功能')
  }
}

// 暂停/继续播放
const togglePlay = () => {
  if (!speechSynthesis) return

  if (isPlaying.value) {
    speechSynthesis.pause()
    isPlaying.value = false
    playbackStatus.value = '已暂停'
  } else {
    speechSynthesis.resume()
    isPlaying.value = true
    playbackStatus.value = '正在播放...'
  }
}

// 暂停播放
const pausePlay = () => {
  if (speechSynthesis && isPlaying.value) {
    speechSynthesis.pause()
    isPlaying.value = false
    playbackStatus.value = '已暂停'
  }
}

// 停止播放
const stopPlay = () => {
  if (speechSynthesis) {
    speechSynthesis.cancel()
    isPlaying.value = false
    playbackStatus.value = '已停止'
  }
}

// 改变语速
const changeRate = () => {
  if (utterance) {
    utterance.rate = playbackRate.value
    if (isPlaying.value) {
      // 重新播放以应用新语速
      const wasPlaying = isPlaying.value
      stopPlay()
      if (wasPlaying && currentPodcast.value) {
        playPodcast(currentPodcast.value)
      }
    }
  }
}

// 查看稿件
const viewScript = (podcast) => {
  currentScript.value = podcast
  showScriptDialog.value = true
}

// 标记为可播放
const markReady = async (id) => {
  try {
    await axios.post(
      `${API_BASE}/podcast/${id}/ready`,
      {},
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )
    ElMessage.success('已标记为可播放')
    await fetchPodcasts()
  } catch (error) {
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message))
  }
}

// 删除播客
const deletePodcast = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这集播客吗?', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    // 注意: 后端可能没有实现删除接口,这里先保留
    ElMessage.warning('删除功能暂未实现')
  } catch (error) {
    // 用户取消
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  return new Date(dateStr).toLocaleString('zh-CN')
}

// 格式化时长
const formatDuration = (seconds) => {
  const minutes = Math.floor(seconds / 60)
  const secs = seconds % 60
  return `${minutes}分${secs}秒`
}

// 获取来源类型文本
const getSourceType = (type) => {
  const types = {
    chat: '聊天历史',
    blog: '博客文章',
    attempt: '答题记录'
  }
  return types[type] || type
}

// 渲染Markdown
const renderMarkdown = (markdown) => {
  return md.render(markdown)
}

onMounted(() => {
  fetchPodcasts()
})

onUnmounted(() => {
  stopPlay()
})
</script>

<style scoped>
.podcast-container {
  max-width: 1200px;
  margin: 0 auto;
}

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
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.list-card {
  min-height: 400px;
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.podcast-list {
  display: grid;
  gap: 16px;
}

.podcast-item {
  padding: 20px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  transition: all 0.3s;
}

.podcast-item:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  border-color: #52c41a;
}

.podcast-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.podcast-header h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.podcast-meta {
  display: flex;
  gap: 20px;
  margin-bottom: 16px;
  color: #909399;
  font-size: 14px;
}

.podcast-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.podcast-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.player-card {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  width: 90%;
  max-width: 800px;
  z-index: 1000;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
}

.player-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.player-info h3 {
  margin: 0 0 8px 0;
  font-size: 18px;
}

.player-info p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.player-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
}

.speed-control {
  display: flex;
  align-items: center;
  gap: 12px;
}

.script-content {
  max-height: 70vh;
  overflow-y: auto;
}

.script-content :deep(.el-tabs__content) {
  padding: 20px;
}

.script-content :deep(h1),
.script-content :deep(h2),
.script-content :deep(h3) {
  margin-top: 24px;
  margin-bottom: 16px;
}

.script-content :deep(p) {
  margin-bottom: 16px;
  line-height: 1.8;
}

.plain-text {
  white-space: pre-wrap;
  word-wrap: break-word;
  line-height: 1.8;
  font-family: 'Microsoft YaHei', sans-serif;
  font-size: 16px;
}

@media (max-width: 768px) {
  .player-card {
    width: 95%;
  }

  .player-controls {
    flex-direction: column;
    align-items: stretch;
  }

  .speed-control {
    justify-content: center;
  }
}
</style>
