<template>
  <div class="courses-page">
    <div class="page-header">
      <h2 class="page-title">📚 课程中心</h2>
      <p class="page-subtitle">探索和学习优质课程内容</p>
    </div>
    
    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-select v-model="filterLevel" placeholder="难度筛选" clearable style="width: 150px" @change="loadCourses">
        <el-option label="初级" value="beginner" />
        <el-option label="中级" value="intermediate" />
        <el-option label="高级" value="advanced" />
      </el-select>
      
      <el-input
        v-model="searchKeyword"
        placeholder="搜索课程..."
        style="width: 300px"
        clearable
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
    </div>
    
    <!-- 课程列表 -->
    <div class="courses-grid" v-if="courses.length > 0">
      <div class="course-card" v-for="course in filteredCourses" :key="course.id" @click="goToCourse(course.id)">
        <div class="course-image">
          <img :src="course.cover_image || 'https://via.placeholder.com/400x200?text=Course'" :alt="course.title" />
          <div class="course-badge">
            <el-tag :type="getLevelType(course.level)" size="small">{{ getCourseLevel(course.level) }}</el-tag>
          </div>
        </div>
        
        <div class="course-body">
          <h3 class="course-title">{{ course.title }}</h3>
          <p class="course-desc">{{ course.description || '暂无课程介绍' }}</p>
          
          <div class="course-footer">
            <div class="course-stats">
              <span class="stat-item">
                <el-icon><User /></el-icon>
                {{ course.student_count }}
              </span>
              <span class="stat-item">
                <el-icon><View /></el-icon>
                {{ course.view_count }}
              </span>
            </div>
            <el-button type="primary" text>
              进入学习 <el-icon><ArrowRight /></el-icon>
            </el-button>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 空状态 -->
    <el-empty v-else description="暂无课程" :image-size="200">
      <el-button type="primary">刷新</el-button>
    </el-empty>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { getCourses } from '../api'
import { User, View, ArrowRight, Search } from '@element-plus/icons-vue'

const router = useRouter()
const courses = ref([])
const filterLevel = ref('')
const searchKeyword = ref('')

onMounted(() => {
  loadCourses()
})

const loadCourses = async () => {
  try {
    const params = { status: 1 }
    if (filterLevel.value) {
      params.level = filterLevel.value
    }
    const data = await getCourses(params)
    courses.value = data
  } catch (error) {
    console.error('加载课程失败:', error)
  }
}

const filteredCourses = computed(() => {
  if (!searchKeyword.value) {
    return courses.value
  }
  return courses.value.filter(course => 
    course.title.toLowerCase().includes(searchKeyword.value.toLowerCase())
  )
})

const goToCourse = (id) => {
  router.push(`/course/${id}`)
}

const getCourseLevel = (level) => {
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
</script>

<style scoped>
.courses-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  text-align: center;
  margin-bottom: 40px;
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
  margin: 0;
  color: #909399;
  font-size: 16px;
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  gap: 15px;
  margin-bottom: 30px;
  padding: 20px;
  background-color: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

/* 课程网格 */
.courses-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 25px;
}

.course-card {
  background-color: #fff;
  border-radius: 12px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.course-card:hover {
  transform: translateY(-8px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.course-image {
  position: relative;
  width: 100%;
  height: 200px;
  overflow: hidden;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.course-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.3s;
}

.course-card:hover .course-image img {
  transform: scale(1.05);
}

.course-badge {
  position: absolute;
  top: 12px;
  right: 12px;
}

.course-body {
  padding: 20px;
}

.course-title {
  margin: 0 0 12px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.course-desc {
  margin: 0 0 15px 0;
  font-size: 14px;
  color: #909399;
  line-height: 1.6;
  height: 44px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.course-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 15px;
  border-top: 1px solid #f0f2f5;
}

.course-stats {
  display: flex;
  gap: 20px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 14px;
  color: #909399;
}

.stat-item .el-icon {
  font-size: 16px;
}

/* 响应式 */
@media (max-width: 768px) {
  .courses-grid {
    grid-template-columns: 1fr;
  }
  
  .filter-bar {
    flex-direction: column;
  }
  
  .filter-bar .el-select,
  .filter-bar .el-input {
    width: 100% !important;
  }
}
</style>
