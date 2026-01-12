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
            
            <el-button type="primary" size="large" class="enroll-btn">
              <el-icon><Plus /></el-icon>
              加入学习
            </el-button>
          </div>
        </div>
      </el-card>
      
      <!-- 章节列表 -->
      <el-card class="chapters-card" shadow="never">
        <template #header>
          <h2 class="section-title">📚 课程章节</h2>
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
              </div>
            </template>
            
            <div class="chapter-content">
              <p v-if="chapter.content" class="content-text">{{ chapter.content }}</p>
              <div v-if="chapter.video_url" class="video-section">
                <el-icon><VideoPlay /></el-icon>
                <span>视频时长: {{ formatDuration(chapter.duration) }}</span>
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
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getCourseDetail, getChapters } from '../api'
import { ElMessage } from 'element-plus'
import { View, User, Plus, Document, VideoPlay } from '@element-plus/icons-vue'

const route = useRoute()
const loading = ref(true)
const course = ref(null)
const chapters = ref([])
const activeChapter = ref(null)

onMounted(async () => {
  await loadCourseDetail()
  await loadChapters()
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
</style>
