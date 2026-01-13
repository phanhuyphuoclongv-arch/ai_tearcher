<template>
  <div class="podcast-studio">
    <!-- 顶部标题区 -->
    <div class="studio-header">
      <div class="header-left">
        <h1 class="studio-title">
          <el-icon class="title-icon"><Headset /></el-icon>
          播客工作室
        </h1>
        <p class="studio-subtitle">从聊天、博客、答题记录生成专业播客，支持多音色、双主持人</p>
      </div>
      <el-button type="primary" size="large" @click="openCreateDialog">
        <el-icon><Plus /></el-icon>
        创建播客
      </el-button>
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- 左侧：播客列表 -->
      <div class="podcast-list-panel">
        <div class="panel-header">
          <span class="panel-title">我的播客</span>
          <el-tag type="success">{{ podcasts.length }} 集</el-tag>
        </div>

        <div class="filter-bar">
          <el-radio-group v-model="filterStatus" size="small">
            <el-radio-button label="">全部</el-radio-button>
            <el-radio-button label="ready">可播放</el-radio-button>
            <el-radio-button label="draft">草稿</el-radio-button>
          </el-radio-group>
        </div>

        <el-scrollbar class="podcast-scrollbar">
          <div v-if="loading" class="loading-state">
            <el-icon class="loading-icon"><Loading /></el-icon>
            <span>加载中...</span>
          </div>

          <el-empty v-else-if="filteredPodcasts.length === 0" description="暂无播客" />

          <div v-else class="podcast-items">
            <div
              v-for="podcast in filteredPodcasts"
              :key="podcast.id"
              :class="['podcast-item', { active: currentPodcast?.id === podcast.id }]"
              @click="selectPodcast(podcast)"
            >
              <div class="item-cover">
                <el-icon class="cover-icon"><Microphone /></el-icon>
                <div class="item-status" :class="podcast.status">
                  {{ podcast.status === 'ready' ? '可播放' : '草稿' }}
                </div>
              </div>
              <div class="item-info">
                <h4 class="item-title">{{ podcast.title }}</h4>
                <div class="item-meta">
                  <span><el-icon><Clock /></el-icon> {{ formatDuration(podcast.duration_est_sec) }}</span>
                  <span><el-icon><Calendar /></el-icon> {{ formatDate(podcast.create_time) }}</span>
                </div>
                <el-tag size="small" :type="getSourceTypeTag(podcast.source_type)">
                  {{ getSourceTypeLabel(podcast.source_type) }}
                </el-tag>
              </div>
            </div>
          </div>
        </el-scrollbar>
      </div>

      <!-- 右侧：播放器和详情 -->
      <div class="player-detail-panel">
        <div v-if="!currentPodcast" class="empty-player">
          <el-icon class="empty-icon"><Headset /></el-icon>
          <h3>选择一个播客开始收听</h3>
          <p>或者创建一个新的播客</p>
          <el-button type="primary" @click="openCreateDialog">
            <el-icon><Plus /></el-icon>
            创建播客
          </el-button>
        </div>

        <template v-else>
          <!-- 播放器区域 -->
          <div class="player-section">
            <div class="player-cover">
              <div class="cover-art">
                <el-icon class="cover-main-icon"><Headset /></el-icon>
              </div>
              <div class="cover-info">
                <h2 class="player-title">{{ currentPodcast.title }}</h2>
                <div class="player-meta">
                  <el-tag size="small">{{ getSourceTypeLabel(currentPodcast.source_type) }}</el-tag>
                  <span class="meta-duration">
                    <el-icon><Timer /></el-icon>
                    {{ formatDuration(currentPodcast.duration_est_sec) }}
                  </span>
                </div>
              </div>
            </div>

            <!-- 音频波形可视化 -->
            <div class="waveform-container">
              <canvas ref="waveformCanvas" class="waveform-canvas"></canvas>
              <div class="progress-bar" @click="seekAudio">
                <div class="progress-track">
                  <div class="progress-fill" :style="{ width: progressPercent + '%' }"></div>
                  <div class="progress-handle" :style="{ left: progressPercent + '%' }"></div>
                </div>
              </div>
              <div class="time-display">
                <span>{{ formatTime(currentTime) }}</span>
                <span>{{ formatTime(duration) }}</span>
              </div>
            </div>

            <!-- 播放控制 -->
            <div class="player-controls">
              <div class="control-buttons">
                <el-button circle @click="skipBackward">
                  <el-icon><DArrowLeft /></el-icon>
                </el-button>
                <el-button
                  type="primary"
                  circle
                  size="large"
                  class="play-btn"
                  @click="togglePlay"
                >
                  <el-icon v-if="isPlaying"><VideoPause /></el-icon>
                  <el-icon v-else><VideoPlay /></el-icon>
                </el-button>
                <el-button circle @click="skipForward">
                  <el-icon><DArrowRight /></el-icon>
                </el-button>
              </div>

              <div class="control-options">
                <div class="speed-control">
                  <span class="control-label">语速</span>
                  <el-select v-model="playbackRate" size="small" @change="changePlaybackRate">
                    <el-option label="0.5x" :value="0.5" />
                    <el-option label="0.75x" :value="0.75" />
                    <el-option label="1.0x" :value="1.0" />
                    <el-option label="1.25x" :value="1.25" />
                    <el-option label="1.5x" :value="1.5" />
                    <el-option label="2.0x" :value="2.0" />
                  </el-select>
                </div>

                <div class="volume-control">
                  <el-icon @click="toggleMute">
                    <Mute v-if="isMuted" />
                    <Microphone v-else />
                  </el-icon>
                  <el-slider v-model="volume" :max="100" size="small" @input="changeVolume" />
                </div>
              </div>
            </div>
          </div>

          <!-- 稿件内容 -->
          <div class="script-section">
            <el-tabs v-model="activeTab">
              <el-tab-pane label="播客稿件" name="script">
                <div class="script-content" v-html="renderMarkdown(currentPodcast.script_md)"></div>
              </el-tab-pane>
              <el-tab-pane label="纯文本" name="plain">
                <pre class="plain-content">{{ currentPodcast.script_plain }}</pre>
              </el-tab-pane>
            </el-tabs>
          </div>

          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button @click="downloadScript">
              <el-icon><Download /></el-icon>
              下载稿件
            </el-button>
            <el-button type="danger" @click="deletePodcast(currentPodcast.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </template>
      </div>
    </div>

    <!-- 隐藏的音频元素 -->
    <audio
      ref="audioPlayer"
      @timeupdate="onTimeUpdate"
      @loadedmetadata="onLoadedMetadata"
      @ended="onEnded"
      @error="onAudioError"
    ></audio>

    <!-- 创建播客对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      title="创建新播客"
      width="700px"
      :close-on-click-modal="false"
    >
      <el-form :model="createForm" label-width="100px" class="create-form">
        <!-- 来源选择 -->
        <el-form-item label="内容来源">
          <el-radio-group v-model="createForm.sourceType" @change="onSourceTypeChange">
            <el-radio-button label="chat">
              <el-icon><ChatDotRound /></el-icon> 聊天记录
            </el-radio-button>
            <el-radio-button label="blog">
              <el-icon><Document /></el-icon> 博客文章
            </el-radio-button>
            <el-radio-button label="attempt">
              <el-icon><EditPen /></el-icon> 答题记录
            </el-radio-button>
            <el-radio-button label="custom">
              <el-icon><Edit /></el-icon> 自定义
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <!-- 来源ID输入 -->
        <el-form-item v-if="createForm.sourceType !== 'custom'" :label="sourceIdLabel">
          <el-input v-model="createForm.sourceId" :placeholder="sourceIdPlaceholder" />
        </el-form-item>

        <!-- 自定义内容 -->
        <el-form-item v-else label="内容">
          <el-input
            v-model="createForm.customContent"
            type="textarea"
            :rows="6"
            placeholder="输入你想要转换为播客的内容..."
          />
        </el-form-item>

        <!-- 播客模板 -->
        <el-form-item label="播客风格">
          <el-select v-model="createForm.template" style="width: 100%">
            <el-option
              v-for="(tpl, key) in templates"
              :key="key"
              :label="tpl.name"
              :value="key"
            >
              <div class="template-option">
                <span class="tpl-name">{{ tpl.name }}</span>
                <span class="tpl-desc">{{ tpl.description }}</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <!-- 主持人音色 -->
        <el-form-item label="主持人音色">
          <el-select v-model="createForm.voiceHost" style="width: 100%" filterable>
            <el-option-group
              v-for="group in voiceGroups"
              :key="group.label"
              :label="group.label"
            >
              <el-option
                v-for="voice in group.voices"
                :key="voice.id"
                :label="voice.name"
                :value="voice.id"
              >
                <div class="voice-option">
                  <span class="voice-name">{{ voice.name }}</span>
                  <el-tag size="small" :type="voice.gender === 'female' ? 'danger' : 'primary'">
                    {{ voice.gender === 'female' ? '女' : voice.gender === 'male' ? '男' : '中性' }}
                  </el-tag>
                </div>
              </el-option>
            </el-option-group>
          </el-select>
          <div class="voice-preview" v-if="selectedHostVoice">
            <span class="preview-desc">{{ selectedHostVoice.description }}</span>
          </div>
        </el-form-item>

        <!-- 双主持人模式 -->
        <el-form-item label="双主持人">
          <el-switch v-model="createForm.enableGuest" />
          <span class="switch-hint">开启后将生成对话式播客</span>
        </el-form-item>

        <!-- 嘉宾音色 -->
        <el-form-item v-if="createForm.enableGuest" label="嘉宾音色">
          <el-select v-model="createForm.voiceGuest" style="width: 100%" filterable>
            <el-option-group
              v-for="group in voiceGroups"
              :key="group.label"
              :label="group.label"
            >
              <el-option
                v-for="voice in group.voices"
                :key="voice.id"
                :label="voice.name"
                :value="voice.id"
              >
                <div class="voice-option">
                  <span class="voice-name">{{ voice.name }}</span>
                  <el-tag size="small" :type="voice.gender === 'female' ? 'danger' : 'primary'">
                    {{ voice.gender === 'female' ? '女' : voice.gender === 'male' ? '男' : '中性' }}
                  </el-tag>
                </div>
              </el-option>
            </el-option-group>
          </el-select>
        </el-form-item>

        <!-- 语速和语言 -->
        <el-form-item label="语速">
          <el-radio-group v-model="createForm.speed">
            <el-radio label="slow">慢速</el-radio>
            <el-radio label="normal">正常</el-radio>
            <el-radio label="fast">快速</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="语言">
          <el-radio-group v-model="createForm.language">
            <el-radio label="zh">中文</el-radio>
            <el-radio label="en">英文</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 生成音频选项 -->
        <el-form-item label="生成音频">
          <el-switch v-model="createForm.generateAudio" />
          <span class="switch-hint">关闭后仅生成稿件，可稍后生成音频</span>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createPodcast" :loading="creating">
          <el-icon><Microphone /></el-icon>
          生成播客
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Headset, Plus, Microphone, Clock, Calendar, Timer, Loading,
  VideoPlay, VideoPause, DArrowLeft, DArrowRight, Mute,
  Download, Delete, ChatDotRound, Document, EditPen, Edit
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt()
const API_BASE = 'http://localhost:8000/api/v1'

// ==================== 状态定义 ====================
const loading = ref(false)
const creating = ref(false)
const podcasts = ref([])
const currentPodcast = ref(null)
const filterStatus = ref('')
const showCreateDialog = ref(false)
const activeTab = ref('script')

// 音色和模板
const voices = ref([])
const templates = ref({})

// 播放器状态
const audioPlayer = ref(null)
const waveformCanvas = ref(null)
const isPlaying = ref(false)
const isMuted = ref(false)
const currentTime = ref(0)
const duration = ref(0)
const volume = ref(80)
const playbackRate = ref(1.0)
const progressPercent = ref(0)

// 浏览器TTS备用 - 分段播放解决Chrome 15秒限制
let currentUtterance = null
let isTTSPlaying = false
let ttsChunks = []
let currentChunkIndex = 0
let ttsKeepAliveTimer = null
let ttsProgressTimer = null  // TTS进度更新定时器

// 创建表单
const createForm = ref({
  sourceType: 'chat',
  sourceId: '',
  customContent: '',
  template: 'lecture',
  voiceHost: 'zh_xiaoxiao',
  voiceGuest: 'zh_yunxi',
  enableGuest: false,
  speed: 'normal',
  language: 'zh',
  generateAudio: true
})

// ==================== 计算属性 ====================
const filteredPodcasts = computed(() => {
  if (!filterStatus.value) return podcasts.value
  return podcasts.value.filter(p => p.status === filterStatus.value)
})

const sourceIdLabel = computed(() => {
  const labels = { chat: '对话ID', blog: '博客ID', attempt: '答题ID' }
  return labels[createForm.value.sourceType] || 'ID'
})

const sourceIdPlaceholder = computed(() => {
  const placeholders = {
    chat: '请输入对话会话ID',
    blog: '请输入博客文章ID',
    attempt: '请输入答题记录ID'
  }
  return placeholders[createForm.value.sourceType] || '请输入ID'
})

const voiceGroups = computed(() => {
  const groups = {}
  voices.value.forEach(voice => {
    const lang = voice.language.startsWith('zh') ? '中文音色' : '英文音色'
    if (!groups[lang]) groups[lang] = []
    groups[lang].push(voice)
  })
  return Object.entries(groups).map(([label, voices]) => ({ label, voices }))
})

const selectedHostVoice = computed(() => {
  return voices.value.find(v => v.id === createForm.value.voiceHost)
})

// ==================== 生命周期 ====================
onMounted(async () => {
  await Promise.all([
    fetchPodcasts(),
    fetchVoices(),
    fetchTemplates()
  ])
  initWaveform()
})

onUnmounted(() => {
  stopPlayback()
})

// ==================== API调用 ====================
const getToken = () => localStorage.getItem('token')

const fetchPodcasts = async () => {
  loading.value = true
  try {
    const response = await axios.get(`${API_BASE}/podcast-v2/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    podcasts.value = response.data.episodes || []
  } catch (error) {
    console.error('获取播客列表失败:', error)
  } finally {
    loading.value = false
  }
}

const fetchVoices = async () => {
  try {
    const response = await axios.get(`${API_BASE}/podcast-v2/voices`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    voices.value = response.data.voices || []
  } catch (error) {
    console.error('获取音色列表失败:', error)
    // 使用默认音色
    voices.value = [
      { id: 'zh_xiaoxiao', name: '晓晓 (女声-温柔)', language: 'zh-CN', gender: 'female', description: '温柔甜美的女声' },
      { id: 'zh_yunxi', name: '云希 (男声-专业)', language: 'zh-CN', gender: 'male', description: '专业稳重的男声' },
      { id: 'zh_xiaoyi', name: '晓伊 (女声-活泼)', language: 'zh-CN', gender: 'female', description: '活泼开朗的女声' },
      { id: 'en_jenny', name: 'Jenny (Female)', language: 'en-US', gender: 'female', description: 'Friendly female voice' },
      { id: 'en_guy', name: 'Guy (Male)', language: 'en-US', gender: 'male', description: 'Professional male voice' }
    ]
  }
}

const fetchTemplates = async () => {
  try {
    const response = await axios.get(`${API_BASE}/podcast-v2/templates`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    templates.value = response.data.templates || {}
  } catch (error) {
    console.error('获取模板列表失败:', error)
    // 使用默认模板
    templates.value = {
      lecture: { name: '讲解式', description: '单人深度讲解', hosts: 1 },
      dialogue: { name: '对话式', description: '双人对话讨论', hosts: 2 },
      review: { name: '复习式', description: '错题复习巩固', hosts: 1 },
      story: { name: '故事式', description: '用故事讲知识', hosts: 1 }
    }
  }
}

const createPodcast = async () => {
  const form = createForm.value

  if (form.sourceType !== 'custom' && !form.sourceId) {
    ElMessage.warning('请输入来源ID')
    return
  }
  if (form.sourceType === 'custom' && !form.customContent) {
    ElMessage.warning('请输入自定义内容')
    return
  }

  creating.value = true
  try {
    let endpoint = '/podcast-v2/generate'
    let payload = {
      source_type: form.sourceType,
      source_id: form.sourceType === 'custom' ? form.customContent : form.sourceId,
      template: form.enableGuest ? 'dialogue' : form.template,
      voice_host: form.voiceHost,
      voice_guest: form.enableGuest ? form.voiceGuest : null,
      language: form.language,
      speed: form.speed,
      generate_audio: form.generateAudio
    }

    const response = await axios.post(`${API_BASE}${endpoint}`, payload, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    ElMessage.success('播客生成成功!')
    showCreateDialog.value = false
    await fetchPodcasts()

    // 自动选中新创建的播客
    if (response.data.episode) {
      selectPodcast(response.data.episode)
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    creating.value = false
  }
}

const deletePodcast = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这集播客吗?', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await axios.delete(`${API_BASE}/podcast-v2/${id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    ElMessage.success('删除成功')
    if (currentPodcast.value?.id === id) {
      currentPodcast.value = null
      stopPlayback()
    }
    await fetchPodcasts()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// ==================== 播放控制 ====================
const selectPodcast = (podcast) => {
  if (currentPodcast.value?.id === podcast.id) return

  stopPlayback()
  currentPodcast.value = podcast
  currentTime.value = 0
  progressPercent.value = 0

  // 设置预估时长（从播客数据中获取）
  if (podcast.duration_est_sec) {
    duration.value = podcast.duration_est_sec
  } else {
    // 如果没有预估时长，根据文本长度估算（中文约240字/分钟）
    const textLength = podcast.script_plain?.length || 0
    duration.value = Math.ceil(textLength / 4) // 约4字/秒
  }

  // 如果有音频URL，加载音频
  if (podcast.meta?.audio_url) {
    loadAudio(podcast.meta.audio_url)
  }
}

const loadAudio = (url) => {
  if (audioPlayer.value) {
    audioPlayer.value.src = API_BASE.replace('/api/v1', '') + url
    audioPlayer.value.load()
  }
}

const togglePlay = () => {
  if (!currentPodcast.value) return

  if (isPlaying.value) {
    pausePlayback()
  } else {
    startPlayback()
  }
}

const startPlayback = () => {
  // 检查是否有真正可用的音频文件
  const hasValidAudio = currentPodcast.value?.meta?.audio_url &&
    audioPlayer.value?.src &&
    audioPlayer.value.src !== '' &&
    !audioPlayer.value.src.endsWith('/') &&
    audioPlayer.value.readyState > 0  // 音频已加载

  if (hasValidAudio) {
    audioPlayer.value.play().catch(err => {
      console.log('音频播放失败，使用TTS:', err)
      startBrowserTTS()
    })
    isPlaying.value = true
  } else {
    // 直接使用浏览器TTS
    console.log('使用浏览器TTS播放')
    startBrowserTTS()
  }
}

const pausePlayback = () => {
  if (audioPlayer.value?.src && audioPlayer.value.src !== '' && !audioPlayer.value.src.endsWith('/')) {
    audioPlayer.value.pause()
  } else if (isTTSPlaying && window.speechSynthesis) {
    window.speechSynthesis.pause()
  }
  isPlaying.value = false
}

const stopPlayback = () => {
  if (audioPlayer.value) {
    audioPlayer.value.pause()
    audioPlayer.value.currentTime = 0
  }
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel()
  }
  // 清理分段播放状态
  stopTTSKeepAlive()
  stopTTSProgress()
  isTTSPlaying = false
  currentUtterance = null
  ttsChunks = []
  currentChunkIndex = 0
  isPlaying.value = false
  currentTime.value = 0
  progressPercent.value = 0
}

// 将文本分割成小段（每段约100字，避免Chrome 15秒限制）
const splitTextToChunks = (text) => {
  const chunks = []
  // 按句子分割（句号、问号、感叹号、换行）
  const sentences = text.split(/(?<=[。！？\n])/g).filter(s => s.trim())

  let currentChunk = ''
  for (const sentence of sentences) {
    if (currentChunk.length + sentence.length > 100) {
      if (currentChunk) chunks.push(currentChunk.trim())
      currentChunk = sentence
    } else {
      currentChunk += sentence
    }
  }
  if (currentChunk.trim()) chunks.push(currentChunk.trim())

  return chunks.length > 0 ? chunks : [text]
}

// 播放下一个分段
const playNextChunk = () => {
  if (currentChunkIndex >= ttsChunks.length) {
    // 所有分段播放完毕
    stopTTSKeepAlive()
    stopTTSProgress()
    isTTSPlaying = false
    isPlaying.value = false
    progressPercent.value = 100
    currentTime.value = duration.value
    drawWaveform()
    ElMessage.success('播放完成')
    return
  }

  // 更新进度
  updateTTSProgress()

  const chunkText = ttsChunks[currentChunkIndex]
  currentUtterance = new SpeechSynthesisUtterance(chunkText)
  currentUtterance.lang = 'zh-CN'
  currentUtterance.rate = playbackRate.value
  currentUtterance.volume = volume.value / 100

  currentUtterance.onend = () => {
    currentChunkIndex++
    // 继续播放下一段
    if (isTTSPlaying) {
      playNextChunk()
    }
  }

  currentUtterance.onerror = (e) => {
    if (e.error === 'interrupted' || e.error === 'canceled') {
      // 被中断，不做处理
      return
    }
    console.error('TTS错误:', e.error)
    stopTTSKeepAlive()
    stopTTSProgress()
    isTTSPlaying = false
    isPlaying.value = false
  }

  window.speechSynthesis.speak(currentUtterance)
}

// 更新TTS进度
const updateTTSProgress = () => {
  if (ttsChunks.length > 0) {
    progressPercent.value = (currentChunkIndex / ttsChunks.length) * 100
    currentTime.value = Math.floor((currentChunkIndex / ttsChunks.length) * duration.value)
    drawWaveform()
  }
}

// 启动TTS进度定时器
const startTTSProgress = () => {
  stopTTSProgress()
  ttsProgressTimer = setInterval(() => {
    if (isTTSPlaying) {
      updateTTSProgress()
    }
  }, 500)
}

// 停止TTS进度定时器
const stopTTSProgress = () => {
  if (ttsProgressTimer) {
    clearInterval(ttsProgressTimer)
    ttsProgressTimer = null
  }
}

// Chrome TTS keep-alive（每10秒暂停/恢复一次防止被中断）
const startTTSKeepAlive = () => {
  stopTTSKeepAlive()
  ttsKeepAliveTimer = setInterval(() => {
    if (window.speechSynthesis.speaking && !window.speechSynthesis.paused) {
      window.speechSynthesis.pause()
      window.speechSynthesis.resume()
    }
  }, 10000)
}

const stopTTSKeepAlive = () => {
  if (ttsKeepAliveTimer) {
    clearInterval(ttsKeepAliveTimer)
    ttsKeepAliveTimer = null
  }
}

const startBrowserTTS = () => {
  if (!currentPodcast.value?.script_plain) {
    ElMessage.warning('播客内容为空，无法播放')
    return
  }

  if (!('speechSynthesis' in window)) {
    ElMessage.warning('您的浏览器不支持语音合成')
    return
  }

  // 停止之前的播放
  window.speechSynthesis.cancel()
  stopTTSKeepAlive()
  stopTTSProgress()

  // 分割文本
  const text = currentPodcast.value.script_plain
  ttsChunks = splitTextToChunks(text)
  currentChunkIndex = 0

  console.log(`TTS分段播放: 共${ttsChunks.length}段`)

  isTTSPlaying = true
  isPlaying.value = true

  // 启动keep-alive和进度更新
  startTTSKeepAlive()
  startTTSProgress()

  // 开始播放第一段
  playNextChunk()
  ElMessage.success(`开始语音播放 (共${ttsChunks.length}段)`)
}

const skipBackward = () => {
  if (audioPlayer.value) {
    audioPlayer.value.currentTime = Math.max(0, audioPlayer.value.currentTime - 10)
  }
}

const skipForward = () => {
  if (audioPlayer.value) {
    audioPlayer.value.currentTime = Math.min(duration.value, audioPlayer.value.currentTime + 10)
  }
}

const seekAudio = (event) => {
  if (!audioPlayer.value || !duration.value) return
  const rect = event.currentTarget.getBoundingClientRect()
  const percent = (event.clientX - rect.left) / rect.width
  audioPlayer.value.currentTime = percent * duration.value
}

const changePlaybackRate = () => {
  if (audioPlayer.value) {
    audioPlayer.value.playbackRate = playbackRate.value
  }
  if (utterance) {
    utterance.rate = playbackRate.value
  }
}

const changeVolume = () => {
  if (audioPlayer.value) {
    audioPlayer.value.volume = volume.value / 100
  }
  isMuted.value = volume.value === 0
}

const toggleMute = () => {
  isMuted.value = !isMuted.value
  if (audioPlayer.value) {
    audioPlayer.value.muted = isMuted.value
  }
}

// 音频事件处理
const onTimeUpdate = () => {
  if (audioPlayer.value) {
    currentTime.value = audioPlayer.value.currentTime
    progressPercent.value = (currentTime.value / duration.value) * 100
    drawWaveform()
  }
}

const onLoadedMetadata = () => {
  if (audioPlayer.value) {
    duration.value = audioPlayer.value.duration
  }
}

const onEnded = () => {
  isPlaying.value = false
  progressPercent.value = 100
}

const onAudioError = () => {
  console.log('音频加载失败，使用浏览器TTS')
}

// ==================== 波形可视化 ====================
const initWaveform = () => {
  drawWaveform()
}

const drawWaveform = () => {
  const canvas = waveformCanvas.value
  if (!canvas) return

  const ctx = canvas.getContext('2d')
  const width = canvas.width = canvas.offsetWidth * 2
  const height = canvas.height = canvas.offsetHeight * 2
  ctx.scale(2, 2)

  const displayWidth = width / 2
  const displayHeight = height / 2

  ctx.clearRect(0, 0, displayWidth, displayHeight)

  // 绘制波形条
  const barCount = 60
  const barWidth = displayWidth / barCount - 2
  const progressBars = Math.floor((progressPercent.value / 100) * barCount)

  for (let i = 0; i < barCount; i++) {
    const barHeight = Math.random() * (displayHeight * 0.6) + displayHeight * 0.2
    const x = i * (barWidth + 2)
    const y = (displayHeight - barHeight) / 2

    ctx.fillStyle = i < progressBars ? '#52c41a' : '#e4e7ed'
    ctx.fillRect(x, y, barWidth, barHeight)
  }
}

// ==================== 辅助函数 ====================
const openCreateDialog = () => {
  createForm.value = {
    sourceType: 'chat',
    sourceId: '',
    customContent: '',
    template: 'lecture',
    voiceHost: 'zh_xiaoxiao',
    voiceGuest: 'zh_yunxi',
    enableGuest: false,
    speed: 'normal',
    language: 'zh',
    generateAudio: true
  }
  showCreateDialog.value = true
}

const onSourceTypeChange = () => {
  createForm.value.sourceId = ''
  createForm.value.customContent = ''
}

const formatDuration = (seconds) => {
  if (!seconds) return '0:00'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins}:${secs.toString().padStart(2, '0')}`
}

const formatTime = (seconds) => {
  return formatDuration(seconds)
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

const getSourceTypeLabel = (type) => {
  const labels = { chat: '聊天', blog: '博客', attempt: '答题', custom: '自定义' }
  return labels[type] || type
}

const getSourceTypeTag = (type) => {
  const tags = { chat: 'primary', blog: 'success', attempt: 'warning', custom: 'info' }
  return tags[type] || ''
}

const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

const downloadScript = () => {
  if (!currentPodcast.value) return

  const content = currentPodcast.value.script_plain
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${currentPodcast.value.title}.txt`
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.podcast-studio {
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
  padding: 24px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border-radius: 12px;
  color: #fff;
}

.studio-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 28px;
}

.title-icon {
  font-size: 32px;
}

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

/* 主内容区 */
.studio-content {
  display: flex;
  gap: 24px;
  height: calc(100vh - 200px);
}

/* 左侧播客列表 */
.podcast-list-panel {
  width: 360px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e4e7ed;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.filter-bar {
  padding: 12px 20px;
  border-bottom: 1px solid #e4e7ed;
}

.podcast-scrollbar {
  flex: 1;
  overflow: hidden;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  color: #909399;
}

.loading-icon {
  font-size: 32px;
  animation: spin 1s linear infinite;
  margin-bottom: 12px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.podcast-items {
  padding: 12px;
}

.podcast-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 8px;
}

.podcast-item:hover {
  background: #f5f7fa;
}

.podcast-item.active {
  background: #f0f9eb;
  border: 1px solid #52c41a;
}

.item-cover {
  width: 60px;
  height: 60px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  flex-shrink: 0;
}

.cover-icon {
  font-size: 24px;
  color: #fff;
}

.item-status {
  position: absolute;
  bottom: -4px;
  right: -4px;
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 4px;
  color: #fff;
}

.item-status.ready {
  background: #52c41a;
}

.item-status.draft {
  background: #909399;
}

.item-info {
  flex: 1;
  min-width: 0;
}

.item-title {
  margin: 0 0 6px 0;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
}

.item-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 右侧播放器和详情 */
.player-detail-panel {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.empty-player {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.empty-icon {
  font-size: 80px;
  margin-bottom: 20px;
  opacity: 0.3;
}

.empty-player h3 {
  margin: 0 0 8px 0;
  color: #606266;
}

.empty-player p {
  margin: 0 0 20px 0;
}

/* 播放器区域 */
.player-section {
  padding: 24px;
  border-bottom: 1px solid #e4e7ed;
}

.player-cover {
  display: flex;
  gap: 20px;
  margin-bottom: 24px;
}

.cover-art {
  width: 120px;
  height: 120px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 16px rgba(82, 196, 26, 0.3);
}

.cover-main-icon {
  font-size: 48px;
  color: #fff;
}

.cover-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.player-title {
  margin: 0 0 12px 0;
  font-size: 24px;
  color: #303133;
}

.player-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}

.meta-duration {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #909399;
  font-size: 14px;
}

/* 波形可视化 */
.waveform-container {
  margin-bottom: 20px;
}

.waveform-canvas {
  width: 100%;
  height: 60px;
  border-radius: 4px;
}

.progress-bar {
  margin-top: 8px;
  cursor: pointer;
}

.progress-track {
  height: 6px;
  background: #e4e7ed;
  border-radius: 3px;
  position: relative;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #52c41a, #95de64);
  border-radius: 3px;
  transition: width 0.1s;
}

.progress-handle {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 14px;
  height: 14px;
  background: #52c41a;
  border-radius: 50%;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.time-display {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

/* 播放控制 */
.player-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.control-buttons {
  display: flex;
  align-items: center;
  gap: 12px;
}

.play-btn {
  width: 56px !important;
  height: 56px !important;
  font-size: 24px !important;
}

.control-options {
  display: flex;
  align-items: center;
  gap: 24px;
}

.speed-control, .volume-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

.control-label {
  font-size: 12px;
  color: #909399;
}

.volume-control {
  width: 150px;
}

.volume-control .el-slider {
  flex: 1;
}

/* 稿件内容 */
.script-section {
  flex: 1;
  padding: 0 24px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.script-section :deep(.el-tabs) {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.script-section :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
}

.script-content {
  line-height: 1.8;
  color: #606266;
}

.script-content :deep(h1),
.script-content :deep(h2),
.script-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
  color: #303133;
}

.script-content :deep(p) {
  margin-bottom: 12px;
}

.plain-content {
  white-space: pre-wrap;
  word-wrap: break-word;
  line-height: 1.8;
  font-family: inherit;
  margin: 0;
  color: #606266;
}

/* 操作按钮 */
.action-buttons {
  padding: 16px 24px;
  border-top: 1px solid #e4e7ed;
  display: flex;
  gap: 12px;
}

/* 创建对话框样式 */
.create-form {
  max-height: 60vh;
  overflow-y: auto;
}

.template-option {
  display: flex;
  flex-direction: column;
}

.tpl-name {
  font-weight: 500;
}

.tpl-desc {
  font-size: 12px;
  color: #909399;
}

.voice-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.voice-preview {
  margin-top: 8px;
}

.preview-desc {
  font-size: 12px;
  color: #909399;
}

.switch-hint {
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}

/* 响应式 */
@media (max-width: 1200px) {
  .studio-content {
    flex-direction: column;
    height: auto;
  }

  .podcast-list-panel {
    width: 100%;
    max-height: 300px;
  }

  .player-detail-panel {
    min-height: 500px;
  }
}

@media (max-width: 768px) {
  .podcast-studio {
    padding: 12px;
  }

  .studio-header {
    flex-direction: column;
    gap: 16px;
    text-align: center;
  }

  .player-cover {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }

  .player-controls {
    flex-direction: column;
    gap: 16px;
  }

  .control-options {
    flex-direction: column;
  }
}
</style>
