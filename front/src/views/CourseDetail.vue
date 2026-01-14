<template>
  <div class="course-detail-page">
    <!-- Loading -->
    <el-skeleton v-if="loading" :rows="10" animated />
    
    <!-- 课程详情 -->
    <div v-else-if="course" class="course-container">
      <!-- 课程头部 -->
      <el-card class="course-header" shadow="never">
        <div class="header-content">
          <img :src="course.cover_image" :alt="course.title" class="cover-image" />
          <div class="header-info">
            <h1 class="course-title">{{ course.title }}</h1>
            <p class="course-desc">{{ course.description }}</p>
            
            <div class="course-meta">
              <el-tag>{{ getCategoryText(course.category) }}</el-tag>
              <el-tag :type="getLevelType(course.level)">{{ getLevelText(course.level) }}</el-tag>
              <span class="meta-item">
                <el-icon><View /></el-icon>
                {{ course.view_count }} 浏览
              </span>
              <span class="meta-item">
                <el-icon><User /></el-icon>
                {{ course.student_count }} 学生
              </span>
            </div>
            
            <el-button
              v-if="!isEnrolled"
              type="primary"
              size="large"
              class="enroll-btn"
              @click="handleEnroll"
              :loading="enrolling"
            >
              <el-icon><Plus /></el-icon>
              加入学习
            </el-button>

            <el-button
              v-else
              type="danger"
              size="large"
              class="enroll-btn"
              @click="handleUnenroll"
              :loading="enrolling"
              plain
            >
              <el-icon><Minus /></el-icon>
              退出学习
            </el-button>
          </div>
        </div>
      </el-card>
      
      <!-- 章节列表 -->
      <el-card class="chapters-card" shadow="never">
        <template #header>
          <div class="section-header">
            <h2 class="section-title">📚 课程章节</h2>
            <el-button v-if="isEnrolled && chapters.length > 0" type="primary" @click="startLearning">
              <el-icon><VideoPlay /></el-icon>
              开始学习
            </el-button>
          </div>
        </template>

        <el-collapse v-model="activeChapter" accordion>
          <el-collapse-item
            v-for="chapter in chapters"
            :key="chapter.id"
            :name="chapter.id"
          >
            <template #title>
              <div class="chapter-title">
                <el-icon><Document /></el-icon>
                <span>{{ chapter.title }}</span>
                <el-tag v-if="chapter.is_free" size="small" type="success" class="free-tag">免费</el-tag>
                <el-tag v-if="chapterProgress[chapter.id]?.is_completed" size="small" type="info" class="completed-tag">已完成</el-tag>
              </div>
            </template>

            <div class="chapter-content">
              <p v-if="chapter.content" class="content-text">{{ chapter.content }}</p>
              <div class="chapter-actions">
                <div v-if="chapter.video_url" class="video-section">
                  <el-icon><VideoPlay /></el-icon>
                  <span>视频时长: {{ formatDuration(chapter.duration) }}</span>
                </div>
                <el-button
                  v-if="isEnrolled"
                  type="primary"
                  size="small"
                  @click.stop="goToChapter(chapter.id)"
                >
                  <el-icon><CaretRight /></el-icon>
                  {{ chapterProgress[chapter.id]?.is_completed ? '复习章节' : '开始学习' }}
                </el-button>
                <el-button
                  v-else-if="chapter.is_free"
                  type="success"
                  size="small"
                  @click.stop="goToChapter(chapter.id)"
                >
                  <el-icon><CaretRight /></el-icon>
                  免费试学
                </el-button>
                <el-tag v-else type="warning" size="small">加入课程后学习</el-tag>
              </div>
            </div>
          </el-collapse-item>
        </el-collapse>

        <el-empty v-if="chapters.length === 0" description="暂无章节" />
      </el-card>
    </div>
    
    <!-- 错误状态 -->
    <el-result v-else icon="error" title="加载失败" sub-title="课程不存在或已被删除">
      <template #extra>
        <el-button type="primary" @click="$router.push('/courses')">返回课程列表</el-button>
      </template>
    </el-result>

    <!-- 浮动创建笔记按钮 -->
    <el-button
      v-if="course"
      type="primary"
      class="floating-note-btn"
      @click="openNoteDialog"
      circle
      size="large"
    >
      <el-icon><Edit /></el-icon>
    </el-button>

    <!-- 创建笔记对话框 -->
    <el-dialog v-model="noteDialogVisible" title="创建课程笔记" width="600px">
      <el-form :model="noteForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="noteForm.title" placeholder="请输入笔记标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="noteForm.content" type="textarea" :rows="8" placeholder="记录您的学习心得..." />
        </el-form-item>
        <el-form-item label="笔记类型">
          <el-select v-model="noteForm.note_type" placeholder="选择类型">
            <el-option label="学习笔记" value="study_note" />
            <el-option label="错题整理" value="wrong_answer_review" />
            <el-option label="思考总结" value="thinking_summary" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联课程">
          <el-input :value="course?.title" disabled />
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
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCourseDetail, getChapters, enrollCourse, unenrollCourse, checkEnrollment, createNote, getCourseProgress } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { View, User, Plus, Minus, Document, VideoPlay, Edit, CaretRight } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const loading = ref(true)
const course = ref(null)
const chapters = ref([])
const activeChapter = ref(null)
const enrolling = ref(false)
const isEnrolled = ref(false)
const chapterProgress = ref({})

// Note dialog state
const noteDialogVisible = ref(false)
const savingNote = ref(false)
const noteForm = ref({
  title: '',
  content: '',
  note_type: 'study_note',
  course_id: null
})

onMounted(async () => {
  await loadCourseDetail()
  await loadChapters()
  await checkEnrollStatus()
  await loadChapterProgress()
})

const loadCourseDetail = async () => {
  try {
    loading.value = true
    course.value = await getCourseDetail(route.params.id)
  } catch (error) {
    console.error('加载课程详情失败:', error)
    ElMessage.error('加载课程详情失败')
  } finally {
    loading.value = false
  }
}

const loadChapters = async () => {
  try {
    chapters.value = await getChapters(route.params.id)
  } catch (error) {
    console.error('加载章节列表失败:', error)
  }
}

const getCategoryText = (category) => {
  const categories = {
    '编程语言': '💻 编程语言',
    '计算机基础': '📚 计算机基础',
    'Web开发': '🌐 Web开发',
    '人工智能': '🤖 人工智能',
    '数据库': '🗄️ 数据库',
    '操作系统': '🖥️ 操作系统'
  }
  return categories[category] || category
}

const getLevelText = (level) => {
  const levels = {
    beginner: '初级',
    intermediate: '中级',
    advanced: '高级'
  }
  return levels[level] || level
}

const getLevelType = (level) => {
  const types = {
    beginner: 'success',
    intermediate: 'warning',
    advanced: 'danger'
  }
  return types[level] || ''
}

const formatDuration = (seconds) => {
  const minutes = Math.floor(seconds / 60)
  return `${minutes}分钟`
}

const checkEnrollStatus = async () => {
  try {
    const result = await checkEnrollment(route.params.id)
    isEnrolled.value = result.enrolled
  } catch (error) {
    // 未登录或检查失败，默认为未加入
    isEnrolled.value = false
  }
}

const handleEnroll = async () => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    return
  }

  try {
    enrolling.value = true
    await enrollCourse(route.params.id)
    ElMessage.success('加入学习成功！')
    isEnrolled.value = true

    // 更新课程学生数
    if (course.value) {
      course.value.student_count += 1
    }
  } catch (error) {
    ElMessage.error('加入学习失败')
  } finally {
    enrolling.value = false
  }
}

const handleUnenroll = async () => {
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    return
  }

  try {
    await ElMessageBox.confirm('确定要退出学习该课程吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    enrolling.value = true
    await unenrollCourse(route.params.id)
    ElMessage.success('退出学习成功！')
    isEnrolled.value = false

    // 更新课程学生数
    if (course.value && course.value.student_count > 0) {
      course.value.student_count -= 1
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('退出学习失败')
    }
  } finally {
    enrolling.value = false
  }
}

const openNoteDialog = () => {
  if (!course.value) return
  noteForm.value.course_id = course.value.id
  noteForm.value.title = `${course.value.title} - 学习笔记`
  noteForm.value.content = ''
  noteDialogVisible.value = true
}

const saveNote = async () => {
  if (!noteForm.value.title || !noteForm.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  try {
    savingNote.value = true
    await createNote({
      ...noteForm.value,
      course_id: course.value.id
    })
    ElMessage.success('笔记创建成功')
    noteDialogVisible.value = false
    // 重置表单
    noteForm.value = {
      title: '',
      content: '',
      note_type: 'study_note',
      course_id: null
    }
  } catch (error) {
    console.error('创建笔记失败:', error)
    ElMessage.error('创建笔记失败')
  } finally {
    savingNote.value = false
  }
}

// 加载章节学习进度
const loadChapterProgress = async () => {
  try {
    const progressData = await getCourseProgress(route.params.id)
    if (Array.isArray(progressData)) {
      progressData.forEach(p => {
        chapterProgress.value[p.chapter_id] = p
      })
    }
  } catch (error) {
    console.error('加载章节进度失败:', error)
  }
}

// 跳转到章节学习页面
const goToChapter = (chapterId) => {
  router.push(`/course/${route.params.id}/chapter/${chapterId}`)
}

// 开始学习（从第一章开始）
const startLearning = () => {
  if (chapters.value.length > 0) {
    // 找到第一个未完成的章节，如果都完成了就从第一章开始
    const uncompletedChapter = chapters.value.find(c => !chapterProgress.value[c.id]?.is_completed)
    const targetChapter = uncompletedChapter || chapters.value[0]
    goToChapter(targetChapter.id)
  }
}
</script>

<style scoped>
.course-detail-page {
  max-width: 1200px;
  margin: 0 auto;
}

/* 课程头部 */
.course-header {
  margin-bottom: 30px;
}

.header-content {
  display: flex;
  gap: 30px;
}

.cover-image {
  width: 300px;
  height: 225px;
  object-fit: cover;
  border-radius: 12px;
  flex-shrink: 0;
}

.header-info {
  flex: 1;
}

.course-title {
  margin: 0 0 15px 0;
  font-size: 32px;
  font-weight: 700;
  color: #303133;
}

.course-desc {
  margin: 0 0 20px 0;
  font-size: 16px;
  color: #606266;
  line-height: 1.8;
}

.course-meta {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-bottom: 30px;
  flex-wrap: wrap;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  color: #909399;
  font-size: 14px;
}

.enroll-btn {
  padding: 12px 40px;
  font-size: 16px;
}

/* 章节列表 */
.chapters-card {
  margin-bottom: 30px;
}

.section-title {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.chapter-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 16px;
  font-weight: 500;
  flex: 1;
}

.free-tag {
  margin-left: auto;
}

.chapter-content {
  padding: 15px 0;
}

.content-text {
  margin: 0 0 15px 0;
  color: #606266;
  line-height: 1.8;
}

.video-section {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 15px;
  background-color: #f5f7fa;
  border-radius: 6px;
  color: #409eff;
  font-size: 14px;
}

/* 章节操作区域 */
.chapter-actions {
  display: flex;
  align-items: center;
  gap: 15px;
  margin-top: 15px;
  flex-wrap: wrap;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.completed-tag {
  margin-left: 8px;
}

/* 响应式 */
@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
  }
  
  .cover-image {
    width: 100%;
    height: auto;
  }
  
  .course-title {
    font-size: 24px;
  }
}

/* 浮动笔记按钮 */
.floating-note-btn {
  position: fixed;
  bottom: 60px;
  right: 60px;
  z-index: 1000;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transition: all 0.3s;
}

.floating-note-btn:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
}
</style>
