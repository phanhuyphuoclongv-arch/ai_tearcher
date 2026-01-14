/**
 * useLearningData.js - 统一学习数据管理层
 * 提供缓存、计算属性和数据获取方法
 */
import { ref, computed } from 'vue'
import { getProgressOverview, getCheckinStats as apiGetCheckinStats, getDashboardOverview, getWeakPoints, getAISuggestions } from '@/api'

// 缓存配置
const CACHE_DURATION = 5 * 60 * 1000 // 5分钟缓存

// 全局缓存状态
const cache = {
  overview: { data: null, timestamp: 0 },
  checkinStats: { data: null, timestamp: 0 },
  dashboardOverview: { data: null, timestamp: 0 },
  weakPoints: { data: null, timestamp: 0 },
  suggestions: { data: null, timestamp: 0 }
}

// 响应式数据
const overview = ref(null)
const checkinStats = ref(null)
const dashboardOverview = ref(null)
const weakPoints = ref([])
const suggestions = ref([])
const loading = ref({
  overview: false,
  checkinStats: false,
  dashboardOverview: false,
  weakPoints: false,
  suggestions: false
})
const error = ref({
  overview: null,
  checkinStats: null,
  dashboardOverview: null,
  weakPoints: null,
  suggestions: null
})

/**
 * 检查缓存是否有效
 */
const isCacheValid = (cacheKey) => {
  const cached = cache[cacheKey]
  return cached.data && (Date.now() - cached.timestamp < CACHE_DURATION)
}

/**
 * 更新缓存
 */
const updateCache = (cacheKey, data) => {
  cache[cacheKey] = {
    data,
    timestamp: Date.now()
  }
}

/**
 * 清除指定缓存
 */
const clearCache = (cacheKey) => {
  if (cacheKey) {
    cache[cacheKey] = { data: null, timestamp: 0 }
  } else {
    // 清除所有缓存
    Object.keys(cache).forEach(key => {
      cache[key] = { data: null, timestamp: 0 }
    })
  }
}

/**
 * 获取学习概览数据
 */
const fetchOverview = async (forceRefresh = false) => {
  if (!forceRefresh && isCacheValid('overview')) {
    overview.value = cache.overview.data
    return overview.value
  }

  loading.value.overview = true
  error.value.overview = null

  try {
    const data = await getProgressOverview()
    overview.value = data
    updateCache('overview', data)
    return data
  } catch (err) {
    console.error('获取学习概览失败:', err)
    error.value.overview = err.message || '获取数据失败'
    return null
  } finally {
    loading.value.overview = false
  }
}

/**
 * 获取签到统计数据
 */
const fetchCheckinStats = async (forceRefresh = false) => {
  if (!forceRefresh && isCacheValid('checkinStats')) {
    checkinStats.value = cache.checkinStats.data
    return checkinStats.value
  }

  loading.value.checkinStats = true
  error.value.checkinStats = null

  try {
    const data = await apiGetCheckinStats()
    checkinStats.value = data
    updateCache('checkinStats', data)
    return data
  } catch (err) {
    console.error('获取签到统计失败:', err)
    error.value.checkinStats = err.message || '获取数据失败'
    return null
  } finally {
    loading.value.checkinStats = false
  }
}

/**
 * 获取仪表盘概览数据
 * @param {string} timePeriod - 时间周期: week/month/all
 */
const fetchDashboardOverview = async (timePeriod = 'week', forceRefresh = false) => {
  const cacheKey = 'dashboardOverview'

  if (!forceRefresh && isCacheValid(cacheKey)) {
    dashboardOverview.value = cache[cacheKey].data
    return dashboardOverview.value
  }

  loading.value.dashboardOverview = true
  error.value.dashboardOverview = null

  try {
    const data = await getDashboardOverview(timePeriod)
    dashboardOverview.value = data
    updateCache(cacheKey, data)
    return data
  } catch (err) {
    console.error('获取仪表盘数据失败:', err)
    error.value.dashboardOverview = err.message || '获取数据失败'
    return null
  } finally {
    loading.value.dashboardOverview = false
  }
}

/**
 * 获取薄弱知识点
 */
const fetchWeakPoints = async (forceRefresh = false) => {
  if (!forceRefresh && isCacheValid('weakPoints')) {
    weakPoints.value = cache.weakPoints.data
    return weakPoints.value
  }

  loading.value.weakPoints = true
  error.value.weakPoints = null

  try {
    const response = await getWeakPoints(6)
    const data = response?.weak_points || []
    weakPoints.value = data
    updateCache('weakPoints', data)
    return data
  } catch (err) {
    console.error('获取薄弱知识点失败:', err)
    error.value.weakPoints = err.message || '获取数据失败'
    return []
  } finally {
    loading.value.weakPoints = false
  }
}

/**
 * 获取AI学习建议
 */
const fetchSuggestions = async (forceRefresh = false) => {
  if (!forceRefresh && isCacheValid('suggestions')) {
    suggestions.value = cache.suggestions.data
    return suggestions.value
  }

  loading.value.suggestions = true
  error.value.suggestions = null

  try {
    const response = await getAISuggestions()
    const data = response?.suggestions || []
    suggestions.value = data
    updateCache('suggestions', data)
    return data
  } catch (err) {
    console.error('获取AI建议失败:', err)
    error.value.suggestions = err.message || '获取数据失败'
    return []
  } finally {
    loading.value.suggestions = false
  }
}

/**
 * 计算属性：学习等级
 */
const learningLevel = computed(() => {
  if (!overview.value) return { level: 1, title: '初学者', progress: 0 }

  const totalStudyDays = overview.value.total_study_days || 0
  const totalQuestions = overview.value.total_questions || 0

  // 基于学习天数和题目数计算等级
  const score = totalStudyDays * 10 + totalQuestions * 2

  if (score >= 1000) return { level: 10, title: '学习大师', progress: 100 }
  if (score >= 800) return { level: 9, title: '资深学者', progress: (score - 800) / 200 * 100 }
  if (score >= 600) return { level: 8, title: '高级学员', progress: (score - 600) / 200 * 100 }
  if (score >= 450) return { level: 7, title: '进阶学员', progress: (score - 450) / 150 * 100 }
  if (score >= 300) return { level: 6, title: '中级学员', progress: (score - 300) / 150 * 100 }
  if (score >= 200) return { level: 5, title: '活跃学员', progress: (score - 200) / 100 * 100 }
  if (score >= 120) return { level: 4, title: '勤奋学员', progress: (score - 120) / 80 * 100 }
  if (score >= 60) return { level: 3, title: '入门学员', progress: (score - 60) / 60 * 100 }
  if (score >= 20) return { level: 2, title: '新手学员', progress: (score - 20) / 40 * 100 }
  return { level: 1, title: '初学者', progress: score / 20 * 100 }
})

/**
 * 计算属性：总学习天数
 */
const totalStudyDays = computed(() => {
  return overview.value?.total_study_days || 0
})

/**
 * 计算属性：连续学习天数
 */
const streakDays = computed(() => {
  return checkinStats.value?.current_streak || 0
})

/**
 * 计算属性：本周学习时长（小时）
 */
const weeklyStudyHours = computed(() => {
  if (!dashboardOverview.value) return 0
  return Math.round((dashboardOverview.value.weekly_study_minutes || 0) / 60 * 10) / 10
})

/**
 * 计算属性：正确率
 */
const accuracyRate = computed(() => {
  if (!overview.value) return 0
  const total = overview.value.total_questions || 0
  const correct = overview.value.correct_questions || 0
  if (total === 0) return 0
  return Math.round(correct / total * 100)
})

/**
 * 计算属性：是否有薄弱知识点
 */
const hasWeakPoints = computed(() => {
  return weakPoints.value && weakPoints.value.length > 0
})

/**
 * 刷新所有数据
 */
const refreshAll = async () => {
  clearCache()
  await Promise.all([
    fetchOverview(true),
    fetchCheckinStats(true),
    fetchDashboardOverview('week', true),
    fetchWeakPoints(true),
    fetchSuggestions(true)
  ])
}

/**
 * 导出 composable
 */
export function useLearningData() {
  return {
    // 响应式数据
    overview,
    checkinStats,
    dashboardOverview,
    weakPoints,
    suggestions,
    loading,
    error,

    // 计算属性
    learningLevel,
    totalStudyDays,
    streakDays,
    weeklyStudyHours,
    accuracyRate,
    hasWeakPoints,

    // 方法
    fetchOverview,
    fetchCheckinStats,
    fetchDashboardOverview,
    fetchWeakPoints,
    fetchSuggestions,
    clearCache,
    refreshAll,
    isCacheValid
  }
}

export default useLearningData
