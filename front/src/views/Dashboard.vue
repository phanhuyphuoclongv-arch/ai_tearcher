<template>
  <div class="dashboard-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-left">
        <h1 class="page-title">
          <el-icon><DataAnalysis /></el-icon>
          学习分析
        </h1>
        <p class="page-subtitle">深度分析学习数据，发现提升空间</p>
      </div>
      <div class="header-right">
        <el-radio-group v-model="timePeriod" size="small" @change="handlePeriodChange">
          <el-radio-button value="week">本周</el-radio-button>
          <el-radio-button value="month">本月</el-radio-button>
          <el-radio-button value="all">全部</el-radio-button>
        </el-radio-group>
        <el-button type="primary" plain @click="exportReport" :loading="exporting">
          <el-icon><Download /></el-icon>
          导出报告
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-cards">
      <el-col :xs="12" :sm="6">
        <div class="stat-card today">
          <div class="stat-icon-wrapper">
            <el-icon><Timer /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ overview.today_study_minutes || 0 }}</div>
            <div class="stat-label">今日学习(分钟)</div>
            <div class="stat-trend" :class="getTrendClass(overview.today_trend)">
              <el-icon v-if="overview.today_trend > 0"><Top /></el-icon>
              <el-icon v-else-if="overview.today_trend < 0"><Bottom /></el-icon>
              <span>{{ Math.abs(overview.today_trend || 0) }}%</span>
            </div>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="stat-card week">
          <div class="stat-icon-wrapper">
            <el-icon><TrendCharts /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ overview.week_study_hours || 0 }}</div>
            <div class="stat-label">{{ timePeriod === 'week' ? '本周' : timePeriod === 'month' ? '本月' : '总计' }}学习(小时)</div>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="stat-card mastered">
          <div class="stat-icon-wrapper">
            <el-icon><SuccessFilled /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ overview.mastered_questions || 0 }}</div>
            <div class="stat-label">已掌握题目</div>
          </div>
        </div>
      </el-col>

      <el-col :xs="12" :sm="6">
        <div class="stat-card wrong">
          <div class="stat-icon-wrapper">
            <el-icon><WarningFilled /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ overview.wrong_questions || 0 }}</div>
            <div class="stat-label">待掌握错题</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="20" class="chart-section">
      <!-- 学习趋势图 -->
      <el-col :xs="24" :lg="16">
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><TrendCharts /></el-icon> 学习趋势</span>
              <el-radio-group v-model="chartType" size="small">
                <el-radio-button value="time">学习时长</el-radio-button>
                <el-radio-button value="efficiency">学习效率</el-radio-button>
              </el-radio-group>
            </div>
          </template>
          <div ref="trendChartRef" class="chart-container" v-loading="chartLoading"></div>
        </el-card>
      </el-col>

      <!-- 薄弱知识点雷达图 -->
      <el-col :xs="24" :lg="8">
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Aim /></el-icon> 知识掌握度</span>
            </div>
          </template>
          <div ref="radarChartRef" class="chart-container" v-loading="radarLoading"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 详细分析区域 -->
    <el-row :gutter="20" class="detail-section">
      <!-- 课程进度 -->
      <el-col :xs="24" :md="12" :lg="8">
        <el-card class="detail-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Reading /></el-icon> 课程进度</span>
              <el-button text size="small" @click="goToLearning">
                查看全部 <el-icon><ArrowRight /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="course-progress-list" v-loading="courseLoading">
            <div
              v-for="course in courseProgress"
              :key="course.course_id"
              class="course-progress-item"
              @click="goToCourse(course.course_id)"
            >
              <div class="course-info">
                <span class="course-name">{{ course.course_name || `课程 #${course.course_id}` }}</span>
                <span class="course-percent">{{ course.progress }}%</span>
              </div>
              <el-progress
                :percentage="course.progress"
                :color="getProgressColor(course.progress)"
                :stroke-width="8"
                :show-text="false"
              />
            </div>
            <el-empty v-if="courseProgress.length === 0" description="暂无课程进度" :image-size="60" />
          </div>
        </el-card>
      </el-col>

      <!-- 薄弱知识点 -->
      <el-col :xs="24" :md="12" :lg="8">
        <el-card class="detail-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><Warning /></el-icon> 薄弱知识点</span>
              <el-tag size="small" type="danger">{{ weakPoints.length }}个</el-tag>
            </div>
          </template>
          <div class="weak-points-list" v-loading="weakPointsLoading">
            <div
              v-for="(point, index) in weakPoints"
              :key="index"
              class="weak-point-item"
            >
              <div class="weak-point-header">
                <span class="weak-point-name">{{ point.name }}</span>
                <el-tag :type="getWeakLevelType(point.mastery)" size="small">
                  掌握度 {{ point.mastery }}%
                </el-tag>
              </div>
              <el-progress
                :percentage="point.mastery"
                :color="getWeakColor(point.mastery)"
                :stroke-width="6"
                :show-text="false"
              />
              <div class="weak-point-action">
                <el-button size="small" text type="primary" @click="practiceWeakPoint(point)">
                  <el-icon><EditPen /></el-icon> 去练习
                </el-button>
              </div>
            </div>
            <el-empty v-if="weakPoints.length === 0" description="暂无薄弱知识点" :image-size="60" />
          </div>
        </el-card>
      </el-col>

      <!-- AI学习建议 -->
      <el-col :xs="24" :md="24" :lg="8">
        <el-card class="detail-card suggestion-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span><el-icon><MagicStick /></el-icon> AI学习建议</span>
              <el-button text size="small" @click="refreshSuggestions" :loading="suggestionsLoading">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </template>
          <div class="suggestions-list" v-loading="suggestionsLoading">
            <div
              v-for="(suggestion, index) in suggestions"
              :key="index"
              class="suggestion-item"
            >
              <div class="suggestion-icon">
                <el-icon :class="getSuggestionIconClass(suggestion.type)">
                  <component :is="getSuggestionIcon(suggestion.type)" />
                </el-icon>
              </div>
              <div class="suggestion-content">
                <div class="suggestion-title">{{ suggestion.title }}</div>
                <div class="suggestion-desc">{{ suggestion.description }}</div>
              </div>
            </div>
            <el-empty v-if="suggestions.length === 0" description="暂无学习建议" :image-size="60" />
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import {
  DataAnalysis, Timer, TrendCharts, SuccessFilled, WarningFilled,
  Download, Top, Bottom, Reading, ArrowRight, Warning, EditPen,
  MagicStick, Refresh, Aim, Clock, Promotion, Document, QuestionFilled
} from '@element-plus/icons-vue'
import { useLearningData } from '@/composables/useLearningData'
import { getDashboardOverview, getCourseProgress as getDashboardCourseProgress } from '@/api'

const router = useRouter()

// 使用统一数据管理层
const {
  weakPoints,
  suggestions,
  fetchWeakPoints,
  fetchSuggestions
} = useLearningData()

// 本地状态
const timePeriod = ref('week')
const chartType = ref('time')
const exporting = ref(false)

const overview = ref({
  today_study_minutes: 0,
  week_study_hours: 0,
  total_study_hours: 0,
  wrong_questions: 0,
  mastered_questions: 0,
  note_count: 0,
  week_trend: [],
  today_trend: 0
})

const courseProgress = ref([])

// 加载状态
const chartLoading = ref(false)
const radarLoading = ref(false)
const courseLoading = ref(false)
const weakPointsLoading = ref(false)
const suggestionsLoading = ref(false)

// 图表引用
const trendChartRef = ref(null)
const radarChartRef = ref(null)
let trendChart = null
let radarChart = null

// 初始化
onMounted(async () => {
  await Promise.all([
    loadOverview(),
    loadCourseProgress(),
    loadWeakPoints(),
    loadSuggestions()
  ])

  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  if (trendChart) trendChart.dispose()
  if (radarChart) radarChart.dispose()
})

// 监听时间周期变化
watch(timePeriod, () => {
  loadOverview()
})

// 监听图表类型变化
watch(chartType, () => {
  updateTrendChart()
})

// 加载概览数据
const loadOverview = async () => {
  chartLoading.value = true
  try {
    overview.value = await getDashboardOverview(timePeriod.value)
    updateTrendChart()
  } catch (error) {
    console.error('加载统计失败:', error)
  } finally {
    chartLoading.value = false
  }
}

// 加载课程进度
const loadCourseProgress = async () => {
  courseLoading.value = true
  try {
    courseProgress.value = await getDashboardCourseProgress()
  } catch (error) {
    console.error('加载课程进度失败:', error)
  } finally {
    courseLoading.value = false
  }
}

// 加载薄弱知识点
const loadWeakPoints = async () => {
  weakPointsLoading.value = true
  try {
    await fetchWeakPoints(true)
  } catch (error) {
    console.error('加载薄弱知识点失败:', error)
  } finally {
    weakPointsLoading.value = false
  }
}

// 加载AI建议
const loadSuggestions = async () => {
  suggestionsLoading.value = true
  try {
    await fetchSuggestions(true)
  } catch (error) {
    console.error('加载AI建议失败:', error)
  } finally {
    suggestionsLoading.value = false
  }
}

const refreshSuggestions = () => {
  loadSuggestions()
}

// 初始化图表
const initCharts = () => {
  // 趋势图
  if (trendChartRef.value) {
    trendChart = echarts.init(trendChartRef.value)
    updateTrendChart()
  }

  // 雷达图
  if (radarChartRef.value) {
    radarChart = echarts.init(radarChartRef.value)
    updateRadarChart()
  }
}

// 更新趋势图
const updateTrendChart = () => {
  if (!trendChart) return

  const weekTrend = overview.value.week_trend || []
  const dates = weekTrend.map(t => t.date)
  const durations = weekTrend.map(t => t.duration)
  const questions = weekTrend.map(t => t.questions || 0)

  const option = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: chartType.value === 'time' ? ['学习时长'] : ['学习时长', '掌握题目'],
      bottom: 0
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '15%',
      top: '10%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#dcdfe6' } },
      axisLabel: { color: '#606266' }
    },
    yAxis: chartType.value === 'time' ? {
      type: 'value',
      name: '分钟',
      axisLine: { show: false },
      splitLine: { lineStyle: { color: '#ebeef5' } }
    } : [
      {
        type: 'value',
        name: '分钟',
        axisLine: { show: false },
        splitLine: { lineStyle: { color: '#ebeef5' } }
      },
      {
        type: 'value',
        name: '题目数',
        axisLine: { show: false },
        splitLine: { show: false }
      }
    ],
    series: chartType.value === 'time' ? [
      {
        name: '学习时长',
        data: durations,
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(102, 126, 234, 0.4)' },
            { offset: 1, color: 'rgba(102, 126, 234, 0.05)' }
          ])
        },
        lineStyle: { color: '#667eea', width: 3 },
        itemStyle: { color: '#667eea' }
      }
    ] : [
      {
        name: '学习时长',
        data: durations,
        type: 'bar',
        barWidth: '40%',
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#667eea' },
            { offset: 1, color: '#764ba2' }
          ]),
          borderRadius: [4, 4, 0, 0]
        }
      },
      {
        name: '掌握题目',
        data: questions,
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { color: '#67c23a', width: 2 },
        itemStyle: { color: '#67c23a' }
      }
    ]
  }

  trendChart.setOption(option)
}

// 更新雷达图
const updateRadarChart = () => {
  if (!radarChart) return

  const points = weakPoints.value.length > 0 ? weakPoints.value.slice(0, 6) : [
    { name: '基础概念', mastery: 75 },
    { name: '算法理解', mastery: 60 },
    { name: '代码实现', mastery: 80 },
    { name: '问题分析', mastery: 70 },
    { name: '综合应用', mastery: 55 }
  ]

  const option = {
    tooltip: {},
    radar: {
      indicator: points.map(p => ({ name: p.name, max: 100 })),
      radius: '65%',
      axisName: { color: '#606266', fontSize: 11 },
      splitArea: {
        areaStyle: { color: ['#f5f7fa', '#fff'] }
      }
    },
    series: [{
      type: 'radar',
      data: [{
        value: points.map(p => p.mastery),
        name: '掌握度',
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(102, 126, 234, 0.6)' },
            { offset: 1, color: 'rgba(118, 75, 162, 0.2)' }
          ])
        },
        lineStyle: { color: '#667eea', width: 2 },
        itemStyle: { color: '#667eea' }
      }]
    }]
  }

  radarChart.setOption(option)
}

// 处理窗口大小变化
const handleResize = () => {
  if (trendChart) trendChart.resize()
  if (radarChart) radarChart.resize()
}

// 处理时间周期变化
const handlePeriodChange = () => {
  loadOverview()
}

// 导出报告
const exportReport = async () => {
  exporting.value = true
  try {
    const reportContent = generateReportContent()
    const blob = new Blob([reportContent], { type: 'text/markdown;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `学习报告_${new Date().toISOString().slice(0, 10)}.md`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('报告导出成功')
  } catch (error) {
    ElMessage.error('导出失败')
  } finally {
    exporting.value = false
  }
}

// 生成报告内容
const generateReportContent = () => {
  const date = new Date().toLocaleDateString('zh-CN')
  let content = `# 学习分析报告\n\n`
  content += `生成日期: ${date}\n\n`
  content += `## 学习概览\n\n`
  content += `- 今日学习: ${overview.value.today_study_minutes} 分钟\n`
  content += `- ${timePeriod.value === 'week' ? '本周' : '本月'}学习: ${overview.value.week_study_hours} 小时\n`
  content += `- 已掌握题目: ${overview.value.mastered_questions} 道\n`
  content += `- 待掌握错题: ${overview.value.wrong_questions} 道\n\n`

  if (weakPoints.value.length > 0) {
    content += `## 薄弱知识点\n\n`
    weakPoints.value.forEach((p, i) => {
      content += `${i + 1}. ${p.name} - 掌握度 ${p.mastery}%\n`
    })
    content += '\n'
  }

  if (suggestions.value.length > 0) {
    content += `## AI学习建议\n\n`
    suggestions.value.forEach((s, i) => {
      content += `${i + 1}. **${s.title}**: ${s.description}\n`
    })
  }

  return content
}

// 跳转方法
const goToLearning = () => router.push('/learning-progress')
const goToCourse = (courseId) => router.push(`/course/${courseId}`)
const practiceWeakPoint = (point) => {
  router.push({ path: '/questions', query: { topic: point.name } })
}

// 工具函数
const getProgressColor = (percentage) => {
  if (percentage >= 80) return '#67C23A'
  if (percentage >= 50) return '#E6A23C'
  return '#F56C6C'
}

const getTrendClass = (trend) => {
  if (trend > 0) return 'trend-up'
  if (trend < 0) return 'trend-down'
  return ''
}

const getWeakLevelType = (mastery) => {
  if (mastery >= 60) return 'warning'
  return 'danger'
}

const getWeakColor = (mastery) => {
  if (mastery >= 60) return '#E6A23C'
  return '#F56C6C'
}

const getSuggestionIcon = (type) => {
  const icons = {
    time: 'Clock',
    practice: 'EditPen',
    review: 'Reading',
    goal: 'Promotion',
    default: 'MagicStick'
  }
  return icons[type] || icons.default
}

const getSuggestionIconClass = (type) => {
  const classes = {
    time: 'icon-time',
    practice: 'icon-practice',
    review: 'icon-review',
    goal: 'icon-goal'
  }
  return classes[type] || 'icon-default'
}
</script>

<style scoped>
.dashboard-page {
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

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

/* 统计卡片 */
.stat-cards {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 20px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  transition: all 0.3s;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.stat-icon-wrapper {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
  font-size: 24px;
  color: #fff;
}

.stat-card.today .stat-icon-wrapper { background: linear-gradient(135deg, #409eff, #66b1ff); }
.stat-card.week .stat-icon-wrapper { background: linear-gradient(135deg, #67c23a, #95d475); }
.stat-card.mastered .stat-icon-wrapper { background: linear-gradient(135deg, #e6a23c, #f0c78a); }
.stat-card.wrong .stat-icon-wrapper { background: linear-gradient(135deg, #f56c6c, #fab6b6); }

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  margin-top: 4px;
}

.stat-trend.trend-up { color: #67c23a; }
.stat-trend.trend-down { color: #f56c6c; }

/* 图表区域 */
.chart-section {
  margin-bottom: 20px;
}

.chart-card {
  border-radius: 12px;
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

.chart-container {
  height: 300px;
}

/* 详细分析区域 */
.detail-section {
  margin-bottom: 20px;
}

.detail-card {
  border-radius: 12px;
  height: 100%;
}

/* 课程进度 */
.course-progress-list {
  max-height: 320px;
  overflow-y: auto;
}

.course-progress-item {
  padding: 12px;
  margin-bottom: 10px;
  background: #f9fafb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.course-progress-item:hover {
  background: #f0f2f5;
  transform: translateX(4px);
}

.course-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.course-name {
  font-weight: 500;
  color: #303133;
  font-size: 13px;
}

.course-percent {
  font-weight: 600;
  color: #667eea;
  font-size: 13px;
}

/* 薄弱知识点 */
.weak-points-list {
  max-height: 320px;
  overflow-y: auto;
}

.weak-point-item {
  padding: 12px;
  margin-bottom: 10px;
  background: #fef0f0;
  border-radius: 8px;
  border-left: 3px solid #f56c6c;
}

.weak-point-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.weak-point-name {
  font-weight: 500;
  color: #303133;
  font-size: 13px;
}

.weak-point-action {
  margin-top: 8px;
  text-align: right;
}

/* AI建议 */
.suggestion-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #fff 100%);
}

.suggestions-list {
  max-height: 320px;
  overflow-y: auto;
}

.suggestion-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  margin-bottom: 10px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.suggestion-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.suggestion-icon.icon-time { background: #e6f4ff; color: #409eff; }
.suggestion-icon.icon-practice { background: #f0f9eb; color: #67c23a; }
.suggestion-icon.icon-review { background: #fdf6ec; color: #e6a23c; }
.suggestion-icon.icon-goal { background: #fef0f0; color: #f56c6c; }
.suggestion-icon.icon-default { background: #f5f0ff; color: #667eea; }

.suggestion-content {
  flex: 1;
}

.suggestion-title {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
  margin-bottom: 4px;
}

.suggestion-desc {
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
}

/* 响应式 */
@media (max-width: 768px) {
  .dashboard-page {
    padding: 12px;
  }

  .page-header {
    flex-direction: column;
    text-align: center;
    gap: 12px;
  }

  .header-right {
    flex-direction: column;
    gap: 8px;
  }

  .stat-card {
    margin-bottom: 12px;
  }

  .chart-container {
    height: 250px;
  }
}
</style>
