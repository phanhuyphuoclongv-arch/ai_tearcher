<template>
  <div class="chapter-learning-page">
    <!-- 顶部导航栏 -->
    <div class="learning-header">
      <div class="header-left">
        <el-button text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回课程
        </el-button>
        <div class="course-info">
          <span class="course-title">{{ course?.title || '加载中...' }}</span>
          <el-icon><ArrowRight /></el-icon>
          <span class="chapter-title">{{ currentChapter?.title || '章节' }}</span>
        </div>
      </div>
      <div class="header-right">
        <el-tag :type="isCompleted ? 'success' : 'info'" effect="plain">
          {{ isCompleted ? '已完成' : `进度 ${progress}%` }}
        </el-tag>
        <el-button type="primary" @click="markComplete" :disabled="isCompleted" :loading="saving">
          <el-icon><Check /></el-icon>
          标记完成
        </el-button>
      </div>
    </div>

    <div class="learning-container">
      <!-- 左侧章节列表 -->
      <aside class="chapter-sidebar" :class="{ collapsed: sidebarCollapsed }">
        <div class="sidebar-header">
          <span v-if="!sidebarCollapsed">章节目录</span>
          <el-button text @click="sidebarCollapsed = !sidebarCollapsed">
            <el-icon>
              <Fold v-if="!sidebarCollapsed" />
              <Expand v-else />
            </el-icon>
          </el-button>
        </div>
        <div class="chapter-list" v-if="!sidebarCollapsed">
          <div
            v-for="(chapter, index) in chapters"
            :key="chapter.id"
            :class="['chapter-item', { active: chapter.id === currentChapterId, completed: chapterProgress[chapter.id]?.is_completed }]"
            @click="switchChapter(chapter.id)"
          >
            <div class="chapter-index">{{ index + 1 }}</div>
            <div class="chapter-info">
              <div class="chapter-name">{{ chapter.title }}</div>
              <div class="chapter-meta">
                <span v-if="chapter.duration">{{ formatDuration(chapter.duration) }}</span>
                <el-icon v-if="chapterProgress[chapter.id]?.is_completed" class="completed-icon"><CircleCheck /></el-icon>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <!-- 主内容区域 -->
      <main class="learning-main" v-loading="loading">
        <!-- 视频播放区域 -->
        <div class="video-section" v-if="currentChapter?.video_url">
          <div class="video-container">
            <video
              ref="videoRef"
              :src="currentChapter.video_url"
              controls
              @timeupdate="onVideoTimeUpdate"
              @ended="onVideoEnded"
              @play="onVideoPlay"
              @pause="onVideoPause"
            >
              您的浏览器不支持视频播放
            </video>
          </div>
          <div class="video-controls">
            <el-slider
              v-model="videoProgress"
              :max="videoDuration"
              :format-tooltip="formatVideoTime"
              @change="seekVideo"
            />
            <div class="video-info">
              <span>{{ formatVideoTime(videoCurrentTime) }} / {{ formatVideoTime(videoDuration) }}</span>
              <div class="playback-rate">
                <span>播放速度:</span>
                <el-select v-model="playbackRate" size="small" @change="changePlaybackRate">
                  <el-option label="0.5x" :value="0.5" />
                  <el-option label="0.75x" :value="0.75" />
                  <el-option label="1.0x" :value="1" />
                  <el-option label="1.25x" :value="1.25" />
                  <el-option label="1.5x" :value="1.5" />
                  <el-option label="2.0x" :value="2" />
                </el-select>
              </div>
            </div>
          </div>
        </div>

        <!-- 章节内容区域 -->
        <div class="content-section">
          <el-tabs v-model="activeTab">
            <el-tab-pane label="章节内容" name="content">
              <div class="chapter-content" v-html="renderedContent"></div>
              <el-empty v-if="!currentChapter?.content" description="暂无章节内容" />
            </el-tab-pane>

            <el-tab-pane label="学习笔记" name="notes">
              <div class="notes-section">
                <div class="notes-header">
                  <span>我的笔记</span>
                  <el-button type="primary" size="small" @click="saveNote" :loading="savingNote">
                    <el-icon><DocumentAdd /></el-icon>
                    保存笔记
                  </el-button>
                </div>
                <el-input
                  v-model="noteContent"
                  type="textarea"
                  :rows="10"
                  placeholder="在这里记录学习笔记..."
                />
              </div>
            </el-tab-pane>

            <el-tab-pane label="章节测验" name="quiz">
              <div class="quiz-section">
                <el-button type="primary" @click="startQuiz" v-if="!quizStarted">
                  <el-icon><EditPen /></el-icon>
                  开始测验
                </el-button>
                <div v-else class="quiz-content">
                  <div v-for="(question, index) in quizQuestions" :key="index" class="quiz-question">
                    <div class="question-title">{{ index + 1 }}. {{ question.question }}</div>
                    <el-radio-group v-model="quizAnswers[index]" class="question-options">
                      <el-radio
                        v-for="(option, optIndex) in question.options"
                        :key="optIndex"
                        :value="optIndex"
                        :disabled="quizSubmitted"
                      >
                        {{ option }}
                        <el-icon v-if="quizSubmitted && optIndex === question.correct" class="correct-icon"><CircleCheck /></el-icon>
                        <el-icon v-if="quizSubmitted && quizAnswers[index] === optIndex && optIndex !== question.correct" class="wrong-icon"><CircleClose /></el-icon>
                      </el-radio>
                    </el-radio-group>
                  </div>
                  <div class="quiz-actions">
                    <el-button type="primary" @click="submitQuiz" v-if="!quizSubmitted" :loading="submittingQuiz">
                      提交答案
                    </el-button>
                    <div v-else class="quiz-result">
                      <el-result
                        :icon="quizScore >= 60 ? 'success' : 'warning'"
                        :title="`得分: ${quizScore}分`"
                        :sub-title="`正确 ${correctCount}/${quizQuestions.length} 题`"
                      >
                        <template #extra>
                          <el-button @click="resetQuiz">重新测验</el-button>
                        </template>
                      </el-result>
                    </div>
                  </div>
                </div>
                <el-empty v-if="quizStarted && quizQuestions.length === 0" description="暂无测验题目" />
              </div>
            </el-tab-pane>

            <el-tab-pane label="AI助手" name="ai">
              <div class="ai-section">
                <div class="ai-chat-messages" ref="chatMessagesRef">
                  <div v-for="(msg, index) in aiMessages" :key="index" :class="['ai-message', msg.role]">
                    <div class="message-content">{{ msg.content }}</div>
                  </div>
                </div>
                <div class="ai-input">
                  <el-input
                    v-model="aiQuestion"
                    placeholder="有问题？问问AI助手..."
                    @keyup.enter="askAI"
                  >
                    <template #append>
                      <el-button @click="askAI" :loading="aiLoading">
                        <el-icon><Promotion /></el-icon>
                      </el-button>
                    </template>
                  </el-input>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </main>
    </div>

    <!-- 学习计时器 -->
    <div class="study-timer">
      <el-icon><Timer /></el-icon>
      <span>学习时长: {{ formatStudyTime(studyDuration) }}</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft, ArrowRight, Check, Fold, Expand, CircleCheck, CircleClose,
  DocumentAdd, EditPen, Promotion, Timer
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt()
import {
  getCourseDetail, getChapters, getCourseProgress, createProgress, updateProgress,
  createNote, agentGenerateQuiz, chat
} from '@/api'

const route = useRoute()
const router = useRouter()

// 路由参数
const courseId = computed(() => parseInt(route.params.courseId))
const currentChapterId = computed(() => parseInt(route.params.chapterId))

// 数据状态
const course = ref(null)
const chapters = ref([])
const currentChapter = ref(null)
const chapterProgress = ref({})
const loading = ref(false)
const saving = ref(false)

// 侧边栏
const sidebarCollapsed = ref(false)

// 视频相关
const videoRef = ref(null)
const videoProgress = ref(0)
const videoDuration = ref(0)
const videoCurrentTime = ref(0)
const playbackRate = ref(1)
const isPlaying = ref(false)

// 学习进度
const progress = ref(0)
const isCompleted = ref(false)
const progressId = ref(null)

// 学习计时
const studyDuration = ref(0)
const studyTimer = ref(null)
const studyStartTime = ref(null)

// 标签页
const activeTab = ref('content')

// 笔记
const noteContent = ref('')
const savingNote = ref(false)

// 测验
const quizStarted = ref(false)
const quizQuestions = ref([])
const quizAnswers = ref([])
const quizSubmitted = ref(false)
const quizScore = ref(0)
const correctCount = ref(0)
const submittingQuiz = ref(false)

// AI助手
const aiMessages = ref([
  { role: 'assistant', content: '你好！我是AI学习助手，有任何关于本章节的问题都可以问我。' }
])
const aiQuestion = ref('')
const aiLoading = ref(false)
const chatMessagesRef = ref(null)

// 渲染Markdown内容
const renderedContent = computed(() => {
  if (!currentChapter.value?.content) return ''
  return md.render(currentChapter.value.content)
})

// 初始化
onMounted(async () => {
  await loadData()
  startStudyTimer()
})

onUnmounted(() => {
  stopStudyTimer()
  saveProgress()
})

// 监听章节变化
watch(currentChapterId, async () => {
  await loadChapterData()
})

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    // 并行加载课程和章节数据
    const [courseData, chaptersData] = await Promise.all([
      getCourseDetail(courseId.value),
      getChapters(courseId.value)
    ])
    course.value = courseData
    chapters.value = chaptersData

    // 加载学习进度
    await loadAllProgress()

    // 加载当前章节
    await loadChapterData()
  } catch (error) {
    console.error('加载数据失败:', error)
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

// 加载所有章节进度
const loadAllProgress = async () => {
  try {
    const progressData = await getCourseProgress(courseId.value)
    if (Array.isArray(progressData)) {
      progressData.forEach(p => {
        chapterProgress.value[p.chapter_id] = p
      })
    }
  } catch (error) {
    console.error('加载进度失败:', error)
  }
}

// 加载当前章节数据
const loadChapterData = async () => {
  const chapter = chapters.value.find(c => c.id === currentChapterId.value)
  if (chapter) {
    currentChapter.value = chapter

    // 加载该章节的进度
    const chapterProg = chapterProgress.value[currentChapterId.value]
    if (chapterProg) {
      progress.value = chapterProg.progress || 0
      isCompleted.value = chapterProg.is_completed || false
      progressId.value = chapterProg.id
    } else {
      progress.value = 0
      isCompleted.value = false
      progressId.value = null
    }

    // 重置测验状态
    resetQuiz()
  }
}

// 切换章节
const switchChapter = (chapterId) => {
  if (chapterId !== currentChapterId.value) {
    saveProgress()
    router.push(`/course/${courseId.value}/chapter/${chapterId}`)
  }
}

// 返回课程
const goBack = () => {
  saveProgress()
  router.push(`/course/${courseId.value}`)
}

// 学习计时器
const startStudyTimer = () => {
  studyStartTime.value = Date.now()
  studyTimer.value = setInterval(() => {
    studyDuration.value = Math.floor((Date.now() - studyStartTime.value) / 1000)
  }, 1000)
}

const stopStudyTimer = () => {
  if (studyTimer.value) {
    clearInterval(studyTimer.value)
    studyTimer.value = null
  }
}

// 保存学习进度
const saveProgress = async () => {
  if (!currentChapterId.value || studyDuration.value < 5) return

  try {
    const progressData = {
      course_id: courseId.value,
      chapter_id: currentChapterId.value,
      duration: studyDuration.value,
      progress: progress.value,
      is_completed: isCompleted.value ? 1 : 0
    }

    if (progressId.value) {
      await updateProgress(progressId.value, progressData)
    } else {
      const result = await createProgress(progressData)
      progressId.value = result.id
    }

    // 更新本地缓存
    chapterProgress.value[currentChapterId.value] = {
      ...progressData,
      id: progressId.value
    }
  } catch (error) {
    console.error('保存进度失败:', error)
  }
}

// 标记完成
const markComplete = async () => {
  saving.value = true
  try {
    progress.value = 100
    isCompleted.value = true
    await saveProgress()
    ElMessage.success('章节已完成！')

    // 检查是否有下一章节
    const currentIndex = chapters.value.findIndex(c => c.id === currentChapterId.value)
    if (currentIndex < chapters.value.length - 1) {
      const nextChapter = chapters.value[currentIndex + 1]
      ElMessage.info(`下一章节: ${nextChapter.title}`)
    }
  } catch (error) {
    ElMessage.error('标记完成失败')
  } finally {
    saving.value = false
  }
}

// 视频相关方法
const onVideoTimeUpdate = () => {
  if (videoRef.value) {
    videoCurrentTime.value = videoRef.value.currentTime
    videoProgress.value = videoRef.value.currentTime

    // 更新学习进度
    if (videoDuration.value > 0) {
      const videoPercent = Math.floor((videoCurrentTime.value / videoDuration.value) * 100)
      if (videoPercent > progress.value) {
        progress.value = Math.min(videoPercent, 100)
      }
    }
  }
}

const onVideoEnded = () => {
  isPlaying.value = false
  progress.value = 100
}

const onVideoPlay = () => {
  isPlaying.value = true
  if (videoRef.value) {
    videoDuration.value = videoRef.value.duration || 0
  }
}

const onVideoPause = () => {
  isPlaying.value = false
}

const seekVideo = (value) => {
  if (videoRef.value) {
    videoRef.value.currentTime = value
  }
}

const changePlaybackRate = (rate) => {
  if (videoRef.value) {
    videoRef.value.playbackRate = rate
  }
}

// 保存笔记
const saveNote = async () => {
  if (!noteContent.value.trim()) {
    ElMessage.warning('请输入笔记内容')
    return
  }

  savingNote.value = true
  try {
    await createNote({
      course_id: courseId.value,
      chapter_id: currentChapterId.value,
      title: `${currentChapter.value?.title || '章节'} - 学习笔记`,
      content: noteContent.value,
      note_type: 'study'
    })
    ElMessage.success('笔记保存成功')
  } catch (error) {
    ElMessage.error('保存笔记失败')
  } finally {
    savingNote.value = false
  }
}

// 测验相关方法
const startQuiz = async () => {
  quizStarted.value = true
  submittingQuiz.value = true

  try {
    const content = currentChapter.value?.content || currentChapter.value?.title || ''
    const result = await agentGenerateQuiz({
      topic: currentChapter.value?.title || '本章节内容',
      content: content.substring(0, 2000),
      count: 5,
      difficulty: 'medium'
    })

    if (result.questions && result.questions.length > 0) {
      quizQuestions.value = result.questions.map(q => ({
        question: q.question,
        options: q.options || ['A', 'B', 'C', 'D'],
        correct: q.correct_index || 0
      }))
      quizAnswers.value = new Array(quizQuestions.value.length).fill(null)
    } else {
      // 使用默认测验题
      quizQuestions.value = [
        {
          question: `关于"${currentChapter.value?.title}"，以下哪个说法是正确的？`,
          options: ['选项A', '选项B', '选项C', '选项D'],
          correct: 0
        }
      ]
      quizAnswers.value = [null]
    }
  } catch (error) {
    console.error('生成测验失败:', error)
    ElMessage.warning('测验生成失败，请稍后重试')
    quizStarted.value = false
  } finally {
    submittingQuiz.value = false
  }
}

const submitQuiz = () => {
  if (quizAnswers.value.some(a => a === null)) {
    ElMessage.warning('请完成所有题目')
    return
  }

  submittingQuiz.value = true

  // 计算得分
  let correct = 0
  quizQuestions.value.forEach((q, i) => {
    if (quizAnswers.value[i] === q.correct) {
      correct++
    }
  })

  correctCount.value = correct
  quizScore.value = Math.round((correct / quizQuestions.value.length) * 100)
  quizSubmitted.value = true
  submittingQuiz.value = false

  // 更新进度
  if (quizScore.value >= 60 && progress.value < 100) {
    progress.value = Math.max(progress.value, 80)
  }
}

const resetQuiz = () => {
  quizStarted.value = false
  quizQuestions.value = []
  quizAnswers.value = []
  quizSubmitted.value = false
  quizScore.value = 0
  correctCount.value = 0
}

// AI助手
const askAI = async () => {
  if (!aiQuestion.value.trim()) return

  const question = aiQuestion.value
  aiMessages.value.push({ role: 'user', content: question })
  aiQuestion.value = ''
  aiLoading.value = true

  try {
    const context = `当前学习章节: ${currentChapter.value?.title}\n章节内容摘要: ${currentChapter.value?.content?.substring(0, 500) || '无'}`

    const result = await chat({
      message: question,
      context: context,
      mode: 'study'
    })

    aiMessages.value.push({
      role: 'assistant',
      content: result.response || result.message || '抱歉，我暂时无法回答这个问题。'
    })
  } catch (error) {
    aiMessages.value.push({
      role: 'assistant',
      content: '抱歉，发生了错误，请稍后重试。'
    })
  } finally {
    aiLoading.value = false
    nextTick(() => {
      if (chatMessagesRef.value) {
        chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
      }
    })
  }
}

// 格式化方法
const formatDuration = (seconds) => {
  if (!seconds) return ''
  const mins = Math.floor(seconds / 60)
  return `${mins}分钟`
}

const formatVideoTime = (seconds) => {
  if (!seconds || isNaN(seconds)) return '00:00'
  const mins = Math.floor(seconds / 60)
  const secs = Math.floor(seconds % 60)
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
}

const formatStudyTime = (seconds) => {
  const hours = Math.floor(seconds / 3600)
  const mins = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60
  if (hours > 0) {
    return `${hours}小时${mins}分${secs}秒`
  }
  return `${mins}分${secs}秒`
}
</script>

<style scoped>
.chapter-learning-page {
  min-height: 100vh;
  background: #f5f7fa;
  display: flex;
  flex-direction: column;
}

/* 顶部导航栏 */
.learning-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.course-info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #606266;
  font-size: 14px;
}

.course-title {
  color: #303133;
  font-weight: 500;
}

.chapter-title {
  color: #667eea;
  font-weight: 600;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 主容器 */
.learning-container {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* 侧边栏 */
.chapter-sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
}

.chapter-sidebar.collapsed {
  width: 50px;
}

.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #ebeef5;
  font-weight: 600;
  color: #303133;
}

.chapter-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.chapter-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 4px;
}

.chapter-item:hover {
  background: #f5f7fa;
}

.chapter-item.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.chapter-item.completed .chapter-index {
  background: #67c23a;
  color: #fff;
}

.chapter-index {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #f0f2f5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}

.chapter-item.active .chapter-index {
  background: rgba(255, 255, 255, 0.2);
}

.chapter-info {
  flex: 1;
  min-width: 0;
}

.chapter-name {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chapter-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  opacity: 0.8;
  margin-top: 4px;
}

.completed-icon {
  color: #67c23a;
}

.chapter-item.active .completed-icon {
  color: #fff;
}

/* 主内容区域 */
.learning-main {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

/* 视频区域 */
.video-section {
  background: #000;
  border-radius: 12px;
  overflow: hidden;
  margin-bottom: 24px;
}

.video-container {
  position: relative;
  padding-top: 56.25%;
}

.video-container video {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
}

.video-controls {
  padding: 16px;
  background: #1a1a1a;
}

.video-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #fff;
  font-size: 13px;
  margin-top: 8px;
}

.playback-rate {
  display: flex;
  align-items: center;
  gap: 8px;
}

.playback-rate span {
  color: #909399;
}

/* 内容区域 */
.content-section {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.05);
}

.chapter-content {
  line-height: 1.8;
  color: #303133;
}

.chapter-content :deep(h1),
.chapter-content :deep(h2),
.chapter-content :deep(h3) {
  margin-top: 24px;
  margin-bottom: 16px;
  color: #303133;
}

.chapter-content :deep(p) {
  margin-bottom: 16px;
}

.chapter-content :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.chapter-content :deep(pre) {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

/* 笔记区域 */
.notes-section {
  padding: 16px 0;
}

.notes-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  font-weight: 600;
}

/* 测验区域 */
.quiz-section {
  padding: 16px 0;
}

.quiz-content {
  margin-top: 16px;
}

.quiz-question {
  margin-bottom: 24px;
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
}

.question-title {
  font-weight: 600;
  margin-bottom: 12px;
  color: #303133;
}

.question-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.question-options :deep(.el-radio) {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  background: #fff;
  border-radius: 6px;
  margin-right: 0;
}

.correct-icon {
  color: #67c23a;
  margin-left: 8px;
}

.wrong-icon {
  color: #f56c6c;
  margin-left: 8px;
}

.quiz-actions {
  margin-top: 24px;
  text-align: center;
}

.quiz-result {
  margin-top: 16px;
}

/* AI助手区域 */
.ai-section {
  display: flex;
  flex-direction: column;
  height: 400px;
}

.ai-chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
  margin-bottom: 16px;
}

.ai-message {
  margin-bottom: 16px;
}

.ai-message.user {
  text-align: right;
}

.ai-message.user .message-content {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  display: inline-block;
  padding: 10px 16px;
  border-radius: 16px 16px 4px 16px;
  max-width: 80%;
}

.ai-message.assistant .message-content {
  background: #fff;
  display: inline-block;
  padding: 10px 16px;
  border-radius: 16px 16px 16px 4px;
  max-width: 80%;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.ai-input {
  flex-shrink: 0;
}

/* 学习计时器 */
.study-timer {
  position: fixed;
  bottom: 24px;
  right: 24px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  border-radius: 24px;
  box-shadow: 0 4px 16px rgba(102, 126, 234, 0.4);
  font-size: 14px;
  font-weight: 500;
}

/* 响应式 */
@media (max-width: 768px) {
  .chapter-sidebar {
    display: none;
  }

  .learning-main {
    padding: 16px;
  }

  .learning-header {
    flex-direction: column;
    gap: 12px;
    padding: 12px 16px;
  }

  .study-timer {
    bottom: 16px;
    right: 16px;
    padding: 8px 16px;
    font-size: 12px;
  }
}
</style>
