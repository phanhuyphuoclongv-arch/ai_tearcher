<template>
  <div class="learning-progress-page">
    <el-row :gutter="20">
      <!-- 左侧：打卡统计 -->
      <el-col :span="6">
        <el-card class="checkin-card">
          <template #header>
            <div class="card-header">
              <span>📅 学习打卡</span>
              <el-button v-if="!checkinStats.today_checked" type="primary" size="small" @click="handleCheckin" :loading="checkinLoading">
                立即打卡
              </el-button>
              <el-tag v-else type="success">今日已打卡</el-tag>
            </div>
          </template>

          <div class="checkin-stats">
            <div class="stat-item">
              <div class="stat-value">{{ checkinStats.continuous_checkin_days }}</div>
              <div class="stat-label">连续打卡(天)</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ checkinStats.total_checkin_days }}</div>
              <div class="stat-label">累计打卡(天)</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ checkinStats.total_study_hours }}</div>
              <div class="stat-label">学习时长(小时)</div>
            </div>
          </div>

          <div class="checkin-history">
            <h4>最近打卡</h4>
            <el-timeline :size="'small'" v-loading="historyLoading">
              <el-timeline-item v-for="item in checkinHistory.slice(0, 5)" :key="item.checkin_date">
                {{ formatDate(item.checkin_date) }}
                <span v-if="item.study_duration > 0"> - {{ Math.round(item.study_duration / 60) }}分钟</span>
              </el-timeline-item>
            </el-timeline>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：学习进度概览 -->
      <el-col :span="18">
        <el-card class="overview-card">
          <template #header>
            <span>📊 学习进度概览</span>
          </template>

          <el-row :gutter="20">
            <el-col :span="8">
              <div class="overview-item">
                <el-icon class="overview-icon" color="#409EFF"><Timer /></el-icon>
                <div class="overview-content">
                  <div class="overview-value">{{ overview.total_study_hours }}h</div>
                  <div class="overview-label">总学习时长</div>
                </div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="overview-item">
                <el-icon class="overview-icon" color="#67C23A"><SuccessFilled /></el-icon>
                <div class="overview-content">
                  <div class="overview-value">{{ overview.completed_chapters }}</div>
                  <div class="overview-label">完成章节</div>
                </div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="overview-item">
                <el-icon class="overview-icon" color="#E6A23C"><Reading /></el-icon>
                <div class="overview-content">
                  <div class="overview-value">{{ overview.in_progress_courses }}</div>
                  <div class="overview-label">学习中课程</div>
                </div>
              </div>
            </el-col>
          </el-row>

          <el-divider />

          <div class="recent-progress">
            <h3>最近学习</h3>
            <el-table :data="overview.recent_progress" style="width: 100%">
              <el-table-column prop="course_id" label="课程ID" width="100" />
              <el-table-column prop="chapter_id" label="章节ID" width="100" />
              <el-table-column prop="progress" label="进度" width="200">
                <template #default="scope">
                  <el-progress :percentage="scope.row.progress" :color="getProgressColor(scope.row.progress)" />
                </template>
              </el-table-column>
              <el-table-column prop="last_study_time" label="最后学习时间">
                <template #default="scope">
                  {{ formatDateTime(scope.row.last_study_time) }}
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>

        <!-- 课程进度详情 -->
        <el-card class="course-progress-card" style="margin-top: 20px;">
          <template #header>
            <div class="card-header">
              <span>📚 课程学习进度</span>
              <el-select v-model="selectedCourse" placeholder="选择课程" @change="loadCourseProgress" style="width: 200px;">
                <el-option v-for="course in courses" :key="course.id" :label="course.title" :value="course.id" />
              </el-select>
            </div>
          </template>

          <div v-loading="progressLoading">
            <el-empty v-if="!selectedCourse" description="请选择课程查看进度" />
            <div v-else>
              <el-timeline>
                <el-timeline-item v-for="item in courseProgress" :key="item.id" :timestamp="formatDateTime(item.update_time)">
                  <el-card>
                    <div class="progress-item">
                      <div class="progress-header">
                        <span>章节 #{{ item.chapter_id }}</span>
                        <el-tag v-if="item.is_completed" type="success" size="small">已完成</el-tag>
                        <el-tag v-else type="info" size="small">学习中</el-tag>
                      </div>
                      <el-progress :percentage="item.progress" :color="getProgressColor(item.progress)" />
                      <div class="progress-info">
                        学习时长: {{ Math.round(item.duration / 60) }}分钟
                        <span v-if="item.last_position > 0"> | 观看到: {{ Math.round(item.last_position / 60) }}分钟</span>
                      </div>
                    </div>
                  </el-card>
                </el-timeline-item>
              </el-timeline>

              <el-empty v-if="courseProgress.length === 0" description="暂无学习记录" />
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Timer, SuccessFilled, Reading } from '@element-plus/icons-vue'
import { getProgressOverview, getCheckinStats, checkin, getCheckinHistory, getCourseProgress, getCourses } from '../api'

const checkinStats = ref({
  total_checkin_days: 0,
  continuous_checkin_days: 0,
  total_study_hours: 0,
  today_checked: false
})

const checkinHistory = ref([])
const overview = ref({
  total_study_hours: 0,
  completed_chapters: 0,
  in_progress_courses: 0,
  recent_progress: []
})

const courses = ref([])
const selectedCourse = ref(null)
const courseProgress = ref([])

const checkinLoading = ref(false)
const historyLoading = ref(false)
const progressLoading = ref(false)

onMounted(async () => {
  await Promise.all([
    loadCheckinStats(),
    loadCheckinHistory(),
    loadOverview(),
    loadCourses()
  ])
})

const loadCheckinStats = async () => {
  try {
    checkinStats.value = await getCheckinStats()
  } catch (error) {
    console.error('加载打卡统计失败:', error)
  }
}

const loadCheckinHistory = async () => {
  try {
    historyLoading.value = true
    checkinHistory.value = await getCheckinHistory(30)
  } catch (error) {
    console.error('加载打卡历史失败:', error)
  } finally {
    historyLoading.value = false
  }
}

const loadOverview = async () => {
  try {
    overview.value = await getProgressOverview()
  } catch (error) {
    console.error('加载概览失败:', error)
  }
}

const loadCourses = async () => {
  try {
    courses.value = await getCourses()
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

const loadCourseProgress = async () => {
  if (!selectedCourse.value) return

  try {
    progressLoading.value = true
    courseProgress.value = await getCourseProgress(selectedCourse.value)
  } catch (error) {
    console.error('加载课程进度失败:', error)
  } finally {
    progressLoading.value = false
  }
}

const handleCheckin = async () => {
  try {
    checkinLoading.value = true
    await checkin({ study_duration: 0, note: '' })
    ElMessage.success('打卡成功！')
    await Promise.all([
      loadCheckinStats(),
      loadCheckinHistory()
    ])
  } catch (error) {
    ElMessage.error('打卡失败')
  } finally {
    checkinLoading.value = false
  }
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  return `${date.getMonth() + 1}月${date.getDate()}日`
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 50) return '#E6A23C'
  return '#F56C6C'
}
</script>

<style scoped>
.learning-progress-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.checkin-stats {
  display: flex;
  justify-content: space-around;
  margin-bottom: 20px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #409EFF;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.checkin-history h4 {
  margin-bottom: 10px;
}

.overview-card {
  margin-bottom: 20px;
}

.overview-item {
  display: flex;
  align-items: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}

.overview-icon {
  font-size: 40px;
  margin-right: 15px;
}

.overview-content {
  flex: 1;
}

.overview-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
}

.overview-label {
  font-size: 14px;
  color: #909399;
  margin-top: 5px;
}

.recent-progress h3 {
  margin-bottom: 15px;
}

.progress-item {
  padding: 10px 0;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.progress-info {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
}
</style>
