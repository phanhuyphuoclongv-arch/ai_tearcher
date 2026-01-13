<template>
  <div class="dashboard-page">
    <!-- 统计卡片 -->
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card class="stat-card today">
          <div class="stat-content">
            <div class="stat-value">{{ overview.today_study_minutes }}</div>
            <div class="stat-label">今日学习(分钟)</div>
          </div>
          <el-icon class="stat-icon"><Timer /></el-icon>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card week">
          <div class="stat-content">
            <div class="stat-value">{{ overview.week_study_hours }}</div>
            <div class="stat-label">本周学习(小时)</div>
          </div>
          <el-icon class="stat-icon"><TrendCharts /></el-icon>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card wrong">
          <div class="stat-content">
            <div class="stat-value">{{ overview.wrong_questions }}</div>
            <div class="stat-label">待掌握错题</div>
          </div>
          <el-icon class="stat-icon"><WarningFilled /></el-icon>
        </el-card>
      </el-col>

      <el-col :span="6">
        <el-card class="stat-card notes">
          <div class="stat-content">
            <div class="stat-value">{{ overview.note_count }}</div>
            <div class="stat-label">学习笔记</div>
          </div>
          <el-icon class="stat-icon"><Document /></el-icon>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="16">
        <el-card>
          <template #header>
            <span>📊 本周学习趋势</span>
          </template>
          <div ref="chartRef" style="height: 300px;"></div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card>
          <template #header>
            <span>📈 课程进度</span>
          </template>
          <div class="course-progress-list" v-loading="courseLoading">
            <div v-for="course in courseProgress" :key="course.course_id" class="course-progress-item">
              <div class="course-info">
                <span>课程 #{{ course.course_id }}</span>
                <span>{{ course.progress }}%</span>
              </div>
              <el-progress :percentage="course.progress" :color="getProgressColor(course.progress)" />
            </div>
            <el-empty v-if="courseProgress.length === 0" description="暂无课程进度" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 详细统计 -->
    <el-row style="margin-top: 20px;">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span>📈 学习数据总览</span>
          </template>

          <el-descriptions :column="4" border>
            <el-descriptions-item label="总学习时长">{{ overview.total_study_hours }} 小时</el-descriptions-item>
            <el-descriptions-item label="已掌握题目">{{ overview.mastered_questions }} 道</el-descriptions-item>
            <el-descriptions-item label="待掌握题目">{{ overview.wrong_questions }} 道</el-descriptions-item>
            <el-descriptions-item label="笔记数量">{{ overview.note_count }} 篇</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import { Timer, TrendCharts, WarningFilled, Document } from '@element-plus/icons-vue'
import { getDashboardOverview, getCourseProgress as getDashboardCourseProgress } from '../api'

const overview = ref({
  today_study_minutes: 0,
  week_study_hours: 0,
  total_study_hours: 0,
  wrong_questions: 0,
  mastered_questions: 0,
  note_count: 0,
  week_trend: []
})

const courseProgress = ref([])
const courseLoading = ref(false)
const chartRef = ref(null)

onMounted(async () => {
  await Promise.all([
    loadOverview(),
    loadCourseProgress()
  ])

  if (overview.value.week_trend.length > 0) {
    initChart()
  }
})

const loadOverview = async () => {
  try {
    overview.value = await getDashboardOverview()
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

const loadCourseProgress = async () => {
  try {
    courseLoading.value = true
    courseProgress.value = await getDashboardCourseProgress()
  } catch (error) {
    console.error('加载课程进度失败:', error)
  } finally {
    courseLoading.value = false
  }
}

const initChart = () => {
  const chart = echarts.init(chartRef.value)
  const option = {
    tooltip: {
      trigger: 'axis'
    },
    xAxis: {
      type: 'category',
      data: overview.value.week_trend.map(t => t.date)
    },
    yAxis: {
      type: 'value',
      name: '学习时长(分钟)'
    },
    series: [{
      data: overview.value.week_trend.map(t => t.duration),
      type: 'line',
      smooth: true,
      areaStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ]
        }
      },
      itemStyle: {
        color: '#409EFF'
      }
    }]
  }
  chart.setOption(option)

  window.addEventListener('resize', () => {
    chart.resize()
  })
}

const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 50) return '#E6A23C'
  return '#F56C6C'
}
</script>

<style scoped>
.dashboard-page {
  padding: 20px;
}

.stat-card {
  position: relative;
  overflow: hidden;
}

.stat-card.today { border-top: 3px solid #409EFF; }
.stat-card.week { border-top: 3px solid #67C23A; }
.stat-card.wrong { border-top: 3px solid #F56C6C; }
.stat-card.notes { border-top: 3px solid #E6A23C; }

.stat-content {
  position: relative;
  z-index: 1;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #303133;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 5px;
}

.stat-icon {
  position: absolute;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 48px;
  opacity: 0.1;
  color: #303133;
}

.course-progress-list {
  max-height: 300px;
  overflow-y: auto;
}

.course-progress-item {
  margin-bottom: 15px;
}

.course-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
  font-size: 14px;
}
</style>
