<template>
  <div class="learning-progress-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-left">
        <h1 class="page-title">
          <el-icon><Reading /></el-icon>
          我的学习
        </h1>
        <p class="page-subtitle">记录学习足迹，见证成长历程</p>
      </div>
      <div class="header-right">
        <el-button type="primary" plain @click="goToDashboard">
          <el-icon><DataAnalysis /></el-icon>
          查看学习分析
        </el-button>
      </div>
    </div>

    <el-row :gutter="20">
      <!-- 左侧：打卡与成就 -->
      <el-col :xs="24" :sm="24" :md="8" :lg="6">
        <!-- 打卡卡片 -->
        <el-card class="checkin-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Calendar /></el-icon> 学习打卡</span>
              <el-button
                v-if="!checkinStats.today_checked"
                type="primary"
                size="small"
                @click="handleCheckin"
                :loading="checkinLoading"
              >
                立即打卡
              </el-button>
              <el-tag v-else type="success" effect="dark">今日已打卡</el-tag>
            </div>
          </template>

          <div class="checkin-stats">
            <div class="stat-item highlight">
              <div class="stat-value">{{ checkinStats.continuous_checkin_days || 0 }}</div>
              <div class="stat-label">连续打卡</div>
              <div class="stat-unit">天</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ checkinStats.total_checkin_days || 0 }}</div>
              <div class="stat-label">累计打卡</div>
              <div class="stat-unit">天</div>
            </div>
            <div class="stat-item">
              <div class="stat-value">{{ checkinStats.total_study_hours || 0 }}</div>
              <div class="stat-label">学习时长</div>
              <div class="stat-unit">小时</div>
            </div>
          </div>
        </el-card>

        <!-- 学习等级卡片 -->
        <el-card class="level-card" shadow="hover">
          <div class="level-content">
            <div class="level-badge">
              <span class="level-number">Lv.{{ learningLevel.level }}</span>
            </div>
            <div class="level-info">
              <div class="level-title">{{ learningLevel.title }}</div>
              <el-progress
                :percentage="learningLevel.progress"
                :stroke-width="8"
                :show-text="false"
                color="#667eea"
              />
              <div class="level-hint">距离下一等级还需更多学习</div>
            </div>
          </div>
        </el-card>

        <!-- 成就徽章 -->
        <el-card class="achievement-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Trophy /></el-icon> 成就徽章</span>
              <el-tag size="small">{{ unlockedAchievements.length }}/{{ achievements.length }}</el-tag>
            </div>
          </template>
          <div class="achievement-grid">
            <div
              v-for="achievement in achievements"
              :key="achievement.id"
              :class="['achievement-item', { unlocked: achievement.unlocked }]"
              :title="achievement.description"
            >
              <div class="achievement-icon">{{ achievement.icon }}</div>
              <div class="achievement-name">{{ achievement.name }}</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：学习日历与继续学习 -->
      <el-col :xs="24" :sm="24" :md="16" :lg="18">
        <!-- 继续学习卡片 -->
        <el-card class="continue-card" shadow="hover" v-if="lastStudyRecord">
          <div class="continue-content">
            <div class="continue-info">
              <el-icon class="continue-icon"><VideoPlay /></el-icon>
              <div class="continue-text">
                <div class="continue-title">继续学习</div>
                <div class="continue-course">{{ lastStudyRecord.course_name || '上次学习的课程' }}</div>
                <div class="continue-chapter">{{ lastStudyRecord.chapter_name || '章节' }} - 进度 {{ lastStudyRecord.progress || 0 }}%</div>
              </div>
            </div>
            <el-button type="primary" size="large" @click="continueLearning">
              <el-icon><CaretRight /></el-icon>
              继续学习
            </el-button>
          </div>
        </el-card>

        <!-- 学习日历热力图 -->
        <el-card class="calendar-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Calendar /></el-icon> 学习日历 (近30天)</span>
              <el-button text size="small" @click="refreshCalendar" :loading="calendarLoading">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </template>

          <div class="calendar-heatmap" v-loading="calendarLoading">
            <div class="calendar-grid">
              <div
                v-for="(day, index) in calendarDays"
                :key="index"
                :class="['calendar-day', getHeatLevel(day.studyMinutes)]"
                :title="getDayTooltip(day)"
              >
                <span class="day-number">{{ day.dayOfMonth }}</span>
              </div>
            </div>
            <div class="calendar-legend">
              <span class="legend-label">少</span>
              <div class="legend-item heat-0"></div>
              <div class="legend-item heat-1"></div>
              <div class="legend-item heat-2"></div>
              <div class="legend-item heat-3"></div>
              <div class="legend-item heat-4"></div>
              <span class="legend-label">多</span>
            </div>
          </div>
        </el-card>

        <!-- 课程学习进度 -->
        <el-card class="course-progress-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Collection /></el-icon> 课程学习进度</span>
              <el-select
                v-model="selectedCourse"
                placeholder="选择课程"
                @change="loadCourseProgress"
                style="width: 200px;"
                size="small"
              >
                <el-option
                  v-for="course in courses"
                  :key="course.id"
                  :label="course.title"
                  :value="course.id"
                />
              </el-select>
            </div>
          </template>

          <div v-loading="progressLoading">
            <el-empty v-if="!selectedCourse" description="请选择课程查看进度" :image-size="80" />
            <div v-else-if="courseProgress.length === 0">
              <el-empty description="暂无学习记录" :image-size="80" />
            </div>
            <div v-else class="progress-list">
              <div
                v-for="item in courseProgress"
                :key="item.id"
                class="progress-item"
                @click="goToChapter(item)"
              >
                <div class="progress-header">
                  <span class="chapter-name">章节 #{{ item.chapter_id }}</span>
                  <el-tag
                    :type="item.is_completed ? 'success' : 'info'"
                    size="small"
                    effect="plain"
                  >
                    {{ item.is_completed ? '已完成' : '学习中' }}
                  </el-tag>
                </div>
                <el-progress
                  :percentage="item.progress"
                  :color="getProgressColor(item.progress)"
                  :stroke-width="10"
                />
                <div class="progress-meta">
                  <span><el-icon><Clock /></el-icon> {{ Math.round(item.duration / 60) }}分钟</span>
                  <span><el-icon><Timer /></el-icon> {{ formatDateTime(item.update_time) }}</span>
                </div>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Reading, Calendar, Trophy, VideoPlay, CaretRight, Refresh,
  Collection, Clock, Timer, DataAnalysis
} from '@element-plus/icons-vue'
import { useLearningData } from '@/composables/useLearningData'
import { getCheckinStats, checkin, getCheckinHistory, getCourseProgress, getCourses } from '@/api'

const router = useRouter()

// 使用统一数据管理层
const {
  overview,
  fetchOverview,
  learningLevel
} = useLearningData()

// 本地状态
const checkinStats = ref({
  total_checkin_days: 0,
  continuous_checkin_days: 0,
  total_study_hours: 0,
  today_checked: false
})
const checkinHistory = ref([])
const courses = ref([])
const selectedCourse = ref(null)
const courseProgress = ref([])
const lastStudyRecord = ref(null)
const calendarDays = ref([])

// 加载状态
const checkinLoading = ref(false)
const progressLoading = ref(false)
const calendarLoading = ref(false)

// 成就系统
const achievements = ref([
  { id: 1, name: '初来乍到', icon: '🎯', description: '完成首次打卡', unlocked: false },
  { id: 2, name: '坚持不懈', icon: '🔥', description: '连续打卡7天', unlocked: false },
  { id: 3, name: '学习达人', icon: '📚', description: '累计学习50小时', unlocked: false },
  { id: 4, name: '知识探索者', icon: '🔍', description: '完成10个章节', unlocked: false },
  { id: 5, name: '满分学霸', icon: '💯', description: '答题正确率达到90%', unlocked: false },
  { id: 6, name: '月度冠军', icon: '🏆', description: '连续打卡30天', unlocked: false }
])

const unlockedAchievements = computed(() => achievements.value.filter(a => a.unlocked))

// 初始化
onMounted(async () => {
  await Promise.all([
    loadCheckinStats(),
    loadCheckinHistory(),
    fetchOverview(),
    loadCourses(),
    generateCalendarDays()
  ])
  updateAchievements()
  findLastStudyRecord()
})

// 加载打卡统计
const loadCheckinStats = async () => {
  try {
    checkinStats.value = await getCheckinStats()
  } catch (error) {
    console.error('加载打卡统计失败:', error)
  }
}

// 加载打卡历史
const loadCheckinHistory = async () => {
  try {
    checkinHistory.value = await getCheckinHistory(30)
  } catch (error) {
    console.error('加载打卡历史失败:', error)
  }
}

// 加载课程列表
const loadCourses = async () => {
  try {
    courses.value = await getCourses()
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

// 加载课程进度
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

// 打卡
const handleCheckin = async () => {
  try {
    checkinLoading.value = true
    await checkin({ study_duration: 0, note: '' })
    ElMessage.success('打卡成功！继续保持！')
    await Promise.all([loadCheckinStats(), loadCheckinHistory()])
    updateAchievements()
    generateCalendarDays()
  } catch (error) {
    ElMessage.error('打卡失败，请稍后重试')
  } finally {
    checkinLoading.value = false
  }
}

// 生成日历数据
const generateCalendarDays = async () => {
  calendarLoading.value = true
  const days = []
  const today = new Date()

  // 创建打卡日期集合
  const checkinDates = new Set(
    checkinHistory.value.map(h => new Date(h.checkin_date).toDateString())
  )

  for (let i = 29; i >= 0; i--) {
    const date = new Date(today)
    date.setDate(date.getDate() - i)
    const dateStr = date.toDateString()

    // 查找该日期的学习记录
    const record = checkinHistory.value.find(
      h => new Date(h.checkin_date).toDateString() === dateStr
    )

    days.push({
      date: date,
      dayOfMonth: date.getDate(),
      studyMinutes: record ? Math.round(record.study_duration / 60) : 0,
      checked: checkinDates.has(dateStr)
    })
  }

  calendarDays.value = days
  calendarLoading.value = false
}

const refreshCalendar = () => {
  loadCheckinHistory().then(() => generateCalendarDays())
}

// 获取热力图等级
const getHeatLevel = (minutes) => {
  if (minutes === 0) return 'heat-0'
  if (minutes < 30) return 'heat-1'
  if (minutes < 60) return 'heat-2'
  if (minutes < 120) return 'heat-3'
  return 'heat-4'
}

// 获取日期提示
const getDayTooltip = (day) => {
  const dateStr = `${day.date.getMonth() + 1}月${day.dayOfMonth}日`
  if (day.studyMinutes === 0) return `${dateStr}: 未学习`
  return `${dateStr}: 学习${day.studyMinutes}分钟`
}

// 更新成就状态
const updateAchievements = () => {
  const stats = checkinStats.value
  const ov = overview.value || {}

  achievements.value[0].unlocked = stats.total_checkin_days >= 1
  achievements.value[1].unlocked = stats.continuous_checkin_days >= 7
  achievements.value[2].unlocked = stats.total_study_hours >= 50
  achievements.value[3].unlocked = (ov.completed_chapters || 0) >= 10
  achievements.value[4].unlocked = (ov.accuracy_rate || 0) >= 90
  achievements.value[5].unlocked = stats.continuous_checkin_days >= 30
}

// 查找最近学习记录
const findLastStudyRecord = () => {
  if (overview.value?.recent_progress?.length > 0) {
    const recent = overview.value.recent_progress[0]
    lastStudyRecord.value = {
      course_id: recent.course_id,
      chapter_id: recent.chapter_id,
      course_name: `课程 ${recent.course_id}`,
      chapter_name: `章节 ${recent.chapter_id}`,
      progress: recent.progress
    }
  }
}

// 继续学习
const continueLearning = () => {
  if (lastStudyRecord.value) {
    router.push(`/course/${lastStudyRecord.value.course_id}/chapter/${lastStudyRecord.value.chapter_id}`)
  } else {
    router.push('/courses')
  }
}

// 跳转到章节
const goToChapter = (item) => {
  router.push(`/course/${selectedCourse.value}/chapter/${item.chapter_id}`)
}

// 跳转到学习分析
const goToDashboard = () => {
  router.push('/dashboard')
}

// 工具函数
const formatDateTime = (dateStr) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleDateString('zh-CN')
}

const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 50) return '#E6A23C'
  return '#409EFF'
}
</script>

<style scoped>
.learning-progress-page {
  padding: 24px;
  background: #f5f7fa;
  min-height: calc(100vh - 60px);
}

/* 页面标题 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: #fff;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 24px;
}

.page-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

/* 卡片通用样式 */
.el-card {
  border-radius: 12px;
  margin-bottom: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header span {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
}

/* 打卡卡片 */
.checkin-card .checkin-stats {
  display: flex;
  justify-content: space-around;
  text-align: center;
}

.checkin-stats .stat-item {
  padding: 12px;
}

.checkin-stats .stat-item.highlight .stat-value {
  color: #667eea;
}

.checkin-stats .stat-value {
  font-size: 32px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.checkin-stats .stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.checkin-stats .stat-unit {
  font-size: 11px;
  color: #c0c4cc;
}

/* 等级卡片 */
.level-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.level-card :deep(.el-card__body) {
  padding: 20px;
}

.level-content {
  display: flex;
  align-items: center;
  gap: 16px;
  color: #fff;
}

.level-badge {
  width: 60px;
  height: 60px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.level-number {
  font-size: 18px;
  font-weight: 700;
}

.level-info {
  flex: 1;
}

.level-title {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 8px;
}

.level-hint {
  font-size: 11px;
  opacity: 0.8;
  margin-top: 6px;
}

/* 成就卡片 */
.achievement-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.achievement-item {
  text-align: center;
  padding: 12px 8px;
  border-radius: 8px;
  background: #f5f7fa;
  cursor: pointer;
  transition: all 0.3s;
  opacity: 0.4;
}

.achievement-item.unlocked {
  opacity: 1;
  background: linear-gradient(135deg, #fff9e6 0%, #fff3cd 100%);
}

.achievement-icon {
  font-size: 28px;
  margin-bottom: 6px;
}

.achievement-name {
  font-size: 11px;
  color: #606266;
}

/* 继续学习卡片 */
.continue-card {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.continue-card :deep(.el-card__body) {
  padding: 20px;
}

.continue-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: #fff;
}

.continue-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.continue-icon {
  font-size: 48px;
  opacity: 0.9;
}

.continue-title {
  font-size: 12px;
  opacity: 0.9;
}

.continue-course {
  font-size: 18px;
  font-weight: 600;
  margin: 4px 0;
}

.continue-chapter {
  font-size: 13px;
  opacity: 0.9;
}

/* 日历热力图 */
.calendar-heatmap {
  padding: 10px 0;
}

.calendar-grid {
  display: grid;
  grid-template-columns: repeat(10, 1fr);
  gap: 6px;
  margin-bottom: 16px;
}

.calendar-day {
  aspect-ratio: 1;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  color: #606266;
  cursor: pointer;
  transition: transform 0.2s;
}

.calendar-day:hover {
  transform: scale(1.1);
}

.calendar-day.heat-0 { background: #ebeef5; }
.calendar-day.heat-1 { background: #d9ecff; color: #409eff; }
.calendar-day.heat-2 { background: #a0cfff; color: #fff; }
.calendar-day.heat-3 { background: #409eff; color: #fff; }
.calendar-day.heat-4 { background: #337ecc; color: #fff; }

.calendar-legend {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 11px;
  color: #909399;
}

.legend-item {
  width: 16px;
  height: 16px;
  border-radius: 3px;
}

/* 课程进度 */
.progress-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.progress-item {
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.progress-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.chapter-name {
  font-weight: 600;
  color: #303133;
}

.progress-meta {
  display: flex;
  gap: 16px;
  margin-top: 10px;
  font-size: 12px;
  color: #909399;
}

.progress-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 响应式 */
@media (max-width: 768px) {
  .learning-progress-page {
    padding: 12px;
  }

  .page-header {
    flex-direction: column;
    text-align: center;
    gap: 12px;
  }

  .calendar-grid {
    grid-template-columns: repeat(6, 1fr);
  }

  .achievement-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
