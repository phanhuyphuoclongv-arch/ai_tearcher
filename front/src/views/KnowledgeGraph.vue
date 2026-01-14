<template>
  <div class="knowledge-graph-container" ref="containerRef">
    <!-- 粒子背景画布 -->
    <canvas ref="particleCanvas" class="particle-canvas"></canvas>

    <!-- 顶部工具栏 -->
    <div class="top-toolbar">
      <div class="toolbar-left">
        <h2 class="title">
          <span class="title-icon">🌌</span>
          知识星图
        </h2>
        <el-divider direction="vertical" />
        <el-select v-model="selectedCourse" placeholder="选择课程" clearable @change="loadGraph" class="course-select">
          <el-option v-for="course in courses" :key="course.id" :label="course.name || course.title" :value="course.id" />
        </el-select>
      </div>

      <div class="toolbar-center">
        <!-- 视图模式切换 -->
        <el-radio-group v-model="layoutMode" size="small" @change="changeLayout" class="layout-group">
          <el-radio-button value="force">
            <el-icon><Connection /></el-icon> 力导向
          </el-radio-button>
          <el-radio-button value="circular">
            <el-icon><Aim /></el-icon> 径向
          </el-radio-button>
          <el-radio-button value="tree">
            <el-icon><SetUp /></el-icon> 层级
          </el-radio-button>
        </el-radio-group>
      </div>

      <div class="toolbar-right">
        <!-- 搜索框 -->
        <div class="search-box">
          <el-input
            v-model="searchQuery"
            placeholder="搜索知识节点... ⌘K"
            clearable
            @keyup.enter="searchNodes"
            @clear="clearSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>

        <!-- 主题切换 -->
        <el-dropdown @command="changeTheme" trigger="click">
          <el-button class="theme-btn">
            <el-icon><Sunny /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="starry">🌌 星空主题</el-dropdown-item>
              <el-dropdown-item command="ocean">🌊 海洋主题</el-dropdown-item>
              <el-dropdown-item command="forest">🌲 森林主题</el-dropdown-item>
              <el-dropdown-item command="light">☀️ 明亮主题</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 更多操作 -->
        <el-dropdown @command="handleAction" trigger="click">
          <el-button class="action-btn">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="reset">
                <el-icon><RefreshRight /></el-icon> 重置视图
              </el-dropdown-item>
              <el-dropdown-item command="export">
                <el-icon><Download /></el-icon> 导出图片
              </el-dropdown-item>
              <el-dropdown-item command="fullscreen">
                <el-icon><FullScreen /></el-icon> 全屏模式
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 主图谱区域 -->
    <div class="graph-main">
      <!-- ECharts 图表容器 -->
      <div ref="chartRef" class="chart-container"></div>

      <!-- 加载状态 -->
      <div v-if="loading" class="loading-overlay">
        <div class="loading-content">
          <div class="loading-spinner"></div>
          <span>{{ loadingText }}</span>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-else-if="!hasData" class="empty-state">
        <div class="empty-icon">🌌</div>
        <h3>探索知识星空</h3>
        <p>选择课程或输入文本，开始构建你的知识图谱</p>
        <div class="empty-actions">
          <el-button type="primary" @click="showGenerateDialog = true">
            <el-icon><MagicStick /></el-icon> AI生成图谱
          </el-button>
        </div>
      </div>

      <!-- 图例 -->
      <div class="legend-panel" v-if="hasData">
        <div class="legend-title">实体类型</div>
        <div class="legend-items">
          <div
            v-for="(color, type) in entityColors"
            :key="type"
            class="legend-item"
            :class="{ active: !filterTypes.length || filterTypes.includes(type) }"
            @click="toggleFilter(type)"
          >
            <span class="legend-dot" :style="{ background: color, boxShadow: `0 0 10px ${color}` }"></span>
            <span class="legend-label">{{ typeLabels[type] || type }}</span>
          </div>
        </div>
      </div>

      <!-- 统计面板 -->
      <div class="stats-panel" v-if="hasData">
        <div class="stat-item">
          <span class="stat-value">{{ graphData?.nodes?.length || 0 }}</span>
          <span class="stat-label">节点</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ graphData?.links?.length || 0 }}</span>
          <span class="stat-label">关系</span>
        </div>
      </div>

      <!-- 缩放控制 -->
      <div class="zoom-controls" v-if="hasData">
        <el-button class="zoom-btn" @click="zoomIn">
          <el-icon><ZoomIn /></el-icon>
        </el-button>
        <el-button class="zoom-btn" @click="zoomOut">
          <el-icon><ZoomOut /></el-icon>
        </el-button>
        <el-button class="zoom-btn" @click="resetZoom">
          <el-icon><Aim /></el-icon>
        </el-button>
      </div>
    </div>

    <!-- 节点详情面板 -->
    <transition name="slide-right">
      <div v-if="selectedNode" class="detail-panel">
        <div class="panel-header">
          <div class="node-badge" :style="{ background: getNodeColor(selectedNode.type), boxShadow: `0 0 20px ${getNodeColor(selectedNode.type)}` }">
            {{ typeLabels[selectedNode.type] || '概念' }}
          </div>
          <h3 class="node-title">{{ selectedNode.name }}</h3>
          <el-button class="close-btn" text @click="selectedNode = null">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>

        <div class="panel-content">
          <!-- 描述 -->
          <div class="detail-section" v-if="selectedNode.description">
            <h4>描述</h4>
            <p>{{ selectedNode.description }}</p>
          </div>

          <!-- 重要度 -->
          <div class="detail-section">
            <h4>重要度</h4>
            <div class="importance-bar">
              <div class="importance-fill" :style="{ width: (selectedNode.importance || 5) * 10 + '%', background: getNodeColor(selectedNode.type) }"></div>
            </div>
            <span class="importance-value">{{ selectedNode.importance || 5 }}/10</span>
          </div>

          <!-- 相关节点 -->
          <div class="detail-section" v-if="relatedNodes.length">
            <h4>相关概念 ({{ relatedNodes.length }})</h4>
            <div class="related-list">
              <div
                v-for="node in relatedNodes"
                :key="node.id"
                class="related-item"
                @click="focusNode(node)"
              >
                <span class="related-dot" :style="{ background: getNodeColor(node.type) }"></span>
                <span class="related-name">{{ node.name }}</span>
                <span class="related-relation">{{ node.relation }}</span>
              </div>
            </div>
          </div>

          <!-- AI问答 -->
          <div class="detail-section ai-section">
            <h4>💬 AI助手</h4>
            <div class="ai-input">
              <el-input
                v-model="aiQuestion"
                placeholder="关于这个概念提问..."
                @keyup.enter="askAI"
              />
              <el-button type="primary" @click="askAI" :loading="aiLoading">
                <el-icon><ChatDotRound /></el-icon>
              </el-button>
            </div>
            <div v-if="aiAnswer" class="ai-answer">
              <p>{{ aiAnswer }}</p>
            </div>
          </div>
        </div>
      </div>
    </transition>

    <!-- AI生成对话框 -->
    <el-dialog v-model="showGenerateDialog" title="AI生成知识图谱" width="500px" class="generate-dialog">
      <div class="generate-content">
        <el-tabs v-model="generateMode">
          <el-tab-pane label="从主题生成" name="topic">
            <el-input v-model="generateTopic" placeholder="输入主题，如：深度学习、量子力学" />
          </el-tab-pane>
          <el-tab-pane label="从文本抽取" name="text">
            <el-input v-model="generateText" type="textarea" :rows="5" placeholder="粘贴文本内容，AI将自动抽取知识图谱..." />
          </el-tab-pane>
        </el-tabs>
      </div>
      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="generateGraph" :loading="generating">
          <el-icon><MagicStick /></el-icon> 生成
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Connection, Aim, SetUp, Search, Sunny, MoreFilled, RefreshRight,
  Download, FullScreen, MagicStick, Close, ZoomIn, ZoomOut,
  ChatDotRound
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getCourses, getKnowledgeGraph, generateKnowledgeGraph, generateMindmap, chat } from '@/api'

// ==================== 状态定义 ====================
const containerRef = ref(null)
const particleCanvas = ref(null)
const chartRef = ref(null)
let chartInstance = null
let particleAnimationId = null

// 基础状态
const loading = ref(false)
const loadingText = ref('正在加载知识图谱...')
const generating = ref(false)
const selectedCourse = ref(null)
const courses = ref([])

// 图谱数据
const graphData = ref(null)
const selectedNode = ref(null)
const relatedNodes = ref([])

// 布局和主题
const layoutMode = ref('force')
const currentTheme = ref('starry')

// 搜索和过滤
const searchQuery = ref('')
const filterTypes = ref([])

// AI对话
const aiQuestion = ref('')
const aiAnswer = ref('')
const aiLoading = ref(false)

// 生成对话框
const showGenerateDialog = ref(false)
const generateMode = ref('topic')
const generateTopic = ref('')
const generateText = ref('')

// 缩放
const zoomLevel = ref(1)

// ==================== 常量配置 ====================
// 实体类型颜色 - 星空主题发光色
const entityColors = {
  concept: '#00d4ff',      // 青蓝色 - 概念
  term: '#00ff88',         // 翠绿色 - 术语
  algorithm: '#ffaa00',    // 金色 - 算法
  model: '#ff6b6b',        // 珊瑚红 - 模型
  tool: '#a855f7',         // 紫色 - 工具
  application: '#22c55e',  // 绿色 - 应用
  person: '#f97316',       // 橙色 - 人物
  theory: '#ec4899',       // 粉色 - 理论
  dataset: '#06b6d4'       // 青色 - 数据集
}

// 类型标签
const typeLabels = {
  concept: '概念',
  term: '术语',
  algorithm: '算法',
  model: '模型',
  tool: '工具',
  application: '应用',
  person: '人物',
  theory: '理论',
  dataset: '数据集'
}

// 主题配置
const themes = {
  starry: {
    background: 'linear-gradient(135deg, #0c1445 0%, #1a0a2e 50%, #16213e 100%)',
    particleColor: 'rgba(255, 255, 255, 0.6)',
    nodeGlow: true
  },
  ocean: {
    background: 'linear-gradient(135deg, #0077b6 0%, #023e8a 50%, #03045e 100%)',
    particleColor: 'rgba(144, 224, 239, 0.6)',
    nodeGlow: true
  },
  forest: {
    background: 'linear-gradient(135deg, #1b4332 0%, #2d6a4f 50%, #40916c 100%)',
    particleColor: 'rgba(183, 228, 199, 0.6)',
    nodeGlow: true
  },
  light: {
    background: 'linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%)',
    particleColor: 'rgba(100, 116, 139, 0.3)',
    nodeGlow: false
  }
}

// ==================== 计算属性 ====================
const hasData = computed(() => {
  return graphData.value && graphData.value.nodes && graphData.value.nodes.length > 0
})

// ==================== 生命周期 ====================
onMounted(async () => {
  await loadCourses()
  initParticles()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (chartInstance) chartInstance.dispose()
  if (particleAnimationId) cancelAnimationFrame(particleAnimationId)
  window.removeEventListener('resize', handleResize)
})

// ==================== 粒子背景 ====================
const initParticles = () => {
  const canvas = particleCanvas.value
  if (!canvas) return

  const ctx = canvas.getContext('2d')
  const particles = []
  const particleCount = 100

  const resizeCanvas = () => {
    canvas.width = window.innerWidth
    canvas.height = window.innerHeight
  }
  resizeCanvas()

  // 创建粒子
  for (let i = 0; i < particleCount; i++) {
    particles.push({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      size: Math.random() * 2 + 0.5,
      speedX: (Math.random() - 0.5) * 0.5,
      speedY: (Math.random() - 0.5) * 0.5,
      opacity: Math.random() * 0.5 + 0.2
    })
  }

  const animate = () => {
    const theme = themes[currentTheme.value]
    ctx.clearRect(0, 0, canvas.width, canvas.height)

    particles.forEach(p => {
      // 更新位置
      p.x += p.speedX
      p.y += p.speedY

      // 边界检测
      if (p.x < 0) p.x = canvas.width
      if (p.x > canvas.width) p.x = 0
      if (p.y < 0) p.y = canvas.height
      if (p.y > canvas.height) p.y = 0

      // 绘制粒子
      ctx.beginPath()
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2)
      ctx.fillStyle = theme.particleColor
      ctx.globalAlpha = p.opacity
      ctx.fill()
    })

    // 绘制连线
    ctx.globalAlpha = 0.1
    ctx.strokeStyle = theme.particleColor
    particles.forEach((p1, i) => {
      particles.slice(i + 1).forEach(p2 => {
        const dist = Math.hypot(p1.x - p2.x, p1.y - p2.y)
        if (dist < 120) {
          ctx.beginPath()
          ctx.moveTo(p1.x, p1.y)
          ctx.lineTo(p2.x, p2.y)
          ctx.stroke()
        }
      })
    })

    particleAnimationId = requestAnimationFrame(animate)
  }

  animate()
}

// ==================== 数据加载 ====================
const loadCourses = async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('获取课程失败:', e)
  }
}

const loadGraph = async () => {
  if (!selectedCourse.value) {
    graphData.value = null
    return
  }

  loading.value = true
  loadingText.value = '正在加载知识图谱...'

  try {
    const res = await getKnowledgeGraph({ course_id: selectedCourse.value })
    const data = res.data || res
    graphData.value = data
    await nextTick()
    renderChart()
  } catch (e) {
    console.error('加载知识图谱失败:', e)
    ElMessage.error('加载失败: ' + (e.message || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

// ==================== 图表渲染 ====================
const renderChart = () => {
  if (!chartRef.value || !graphData.value) return

  if (chartInstance) chartInstance.dispose()
  chartInstance = echarts.init(chartRef.value)

  const option = getChartOption()
  chartInstance.setOption(option, { notMerge: true })
  bindChartEvents()
}

const getChartOption = () => {
  const nodes = (graphData.value.nodes || []).map(node => ({
    id: node.id,
    name: node.name,
    symbolSize: (node.importance || 5) * 6 + 20,
    category: node.type || 'concept',
    itemStyle: {
      color: entityColors[node.type] || '#00d4ff',
      shadowColor: entityColors[node.type] || '#00d4ff',
      shadowBlur: themes[currentTheme.value].nodeGlow ? 20 : 0
    },
    label: { show: true, color: '#fff', fontSize: 12 },
    ...node
  }))

  const links = (graphData.value.links || graphData.value.edges || []).map(link => ({
    source: link.source,
    target: link.target,
    value: link.type,
    lineStyle: {
      color: 'rgba(255,255,255,0.3)',
      width: 2,
      curveness: 0.2
    },
    ...link
  }))

  const categories = Object.keys(entityColors).map(key => ({
    name: key,
    itemStyle: { color: entityColors[key] }
  }))

  const baseOption = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(0,0,0,0.8)',
      borderColor: 'rgba(255,255,255,0.2)',
      textStyle: { color: '#fff' },
      formatter: params => {
        if (params.dataType === 'node') {
          return `<strong>${params.data.name}</strong><br/>
                  类型: ${typeLabels[params.data.type] || '概念'}<br/>
                  ${params.data.description || ''}`
        }
        return `${params.data.source} → ${params.data.target}<br/>${params.data.value || ''}`
      }
    },
    series: [{
      type: 'graph',
      layout: layoutMode.value === 'force' ? 'force' : 'circular',
      data: nodes,
      links: links,
      categories: categories,
      roam: true,
      draggable: true,
      force: {
        repulsion: 300,
        gravity: 0.1,
        edgeLength: [100, 200],
        layoutAnimation: true
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 4 }
      },
      lineStyle: {
        color: 'source',
        curveness: 0.3
      }
    }]
  }

  if (layoutMode.value === 'tree') {
    baseOption.series[0].layout = 'none'
    // 简单的层级布局
    const levels = {}
    nodes.forEach((node, i) => {
      const level = node.importance ? Math.floor(node.importance / 3) : 1
      if (!levels[level]) levels[level] = []
      levels[level].push(node)
    })
    let y = 100
    Object.values(levels).forEach(levelNodes => {
      const xStep = 800 / (levelNodes.length + 1)
      levelNodes.forEach((node, i) => {
        node.x = xStep * (i + 1)
        node.y = y
      })
      y += 150
    })
  }

  return baseOption
}

const bindChartEvents = () => {
  if (!chartInstance) return

  chartInstance.off('click')
  chartInstance.on('click', params => {
    if (params.dataType === 'node') {
      selectedNode.value = { ...params.data }
      findRelatedNodes(params.data.id)
    }
  })
}

// ==================== 节点操作 ====================
const findRelatedNodes = (nodeId) => {
  const linksData = graphData.value?.links || graphData.value?.edges
  if (!linksData) {
    relatedNodes.value = []
    return
  }

  const related = []
  const nodeMap = {}
  graphData.value.nodes.forEach(n => { nodeMap[n.id] = n })

  // 关系类型的反向映射
  const reverseRelations = {
    'contains': '属于',
    '包含': '属于',
    'is_a': '包括',
    'depends_on': '被依赖',
    'prerequisite': '是前置',
    'used_for': '使用者',
    'instance_of': '有实例',
    'evolved_from': '演化为',
    'improves': '被改进',
    'part_of': '包含',
    'related_to': '相关'
  }

  linksData.forEach(link => {
    if (link.source === nodeId && nodeMap[link.target]) {
      // 当前节点是源节点 - 显示正向关系
      const relationType = link.value || link.type || '相关'
      related.push({
        ...nodeMap[link.target],
        relation: relationType
      })
    } else if (link.target === nodeId && nodeMap[link.source]) {
      // 当前节点是目标节点 - 显示反向关系
      const originalType = link.value || link.type || '相关'
      const reverseType = reverseRelations[originalType] || `被${originalType}`
      related.push({
        ...nodeMap[link.source],
        relation: reverseType
      })
    }
  })

  relatedNodes.value = related
}

const focusNode = (node) => {
  selectedNode.value = { ...node }
  findRelatedNodes(node.id)
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'highlight', name: node.name })
  }
}

const getNodeColor = (type) => entityColors[type] || '#00d4ff'

// ==================== 布局和主题 ====================
const changeLayout = () => {
  renderChart()
}

const changeTheme = (theme) => {
  currentTheme.value = theme
  if (containerRef.value) {
    containerRef.value.style.background = themes[theme].background
  }
  renderChart()
}

// ==================== 搜索和过滤 ====================
const searchNodes = () => {
  if (!searchQuery.value.trim() || !chartInstance) return

  const keyword = searchQuery.value.toLowerCase()
  const found = graphData.value?.nodes?.find(n =>
    n.name.toLowerCase().includes(keyword)
  )

  if (found) {
    focusNode(found)
    ElMessage.success(`找到节点: ${found.name}`)
  } else {
    ElMessage.warning('未找到匹配的节点')
  }
}

const clearSearch = () => {
  searchQuery.value = ''
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'downplay' })
  }
}

const toggleFilter = (type) => {
  const idx = filterTypes.value.indexOf(type)
  if (idx >= 0) {
    filterTypes.value.splice(idx, 1)
  } else {
    filterTypes.value.push(type)
  }
  renderChart()
}

// ==================== 缩放控制 ====================
const zoomIn = () => {
  zoomLevel.value = Math.min(zoomLevel.value * 1.2, 3)
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'roam', zoom: 1.2 })
  }
}

const zoomOut = () => {
  zoomLevel.value = Math.max(zoomLevel.value / 1.2, 0.5)
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'roam', zoom: 0.8 })
  }
}

const resetZoom = () => {
  zoomLevel.value = 1
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'restore' })
  }
}

// ==================== 操作处理 ====================
const handleAction = (action) => {
  switch (action) {
    case 'reset':
      resetZoom()
      break
    case 'export':
      exportImage()
      break
    case 'fullscreen':
      toggleFullscreen()
      break
  }
}

const exportImage = () => {
  if (!chartInstance) return
  const url = chartInstance.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#0c1445' })
  const link = document.createElement('a')
  link.download = 'knowledge-graph.png'
  link.href = url
  link.click()
  ElMessage.success('图片已导出')
}

const toggleFullscreen = () => {
  if (document.fullscreenElement) {
    document.exitFullscreen()
  } else {
    containerRef.value?.requestFullscreen()
  }
}

// ==================== AI生成 ====================
const generateGraph = async () => {
  if (generateMode.value === 'topic' && !generateTopic.value.trim()) {
    ElMessage.warning('请输入主题')
    return
  }
  if (generateMode.value === 'text' && !generateText.value.trim()) {
    ElMessage.warning('请输入文本内容')
    return
  }

  generating.value = true
  loading.value = true
  loadingText.value = 'AI正在生成知识图谱...'

  try {
    let res
    if (generateMode.value === 'topic') {
      // 从主题生成 - 使用思维导图接口，然后转换为图谱格式
      res = await generateMindmap({
        topic: generateTopic.value,
        depth: 3,
        domain: generateTopic.value
      })
      // 将思维导图转换为图谱格式
      const mindmapData = res.data?.mindmap || res.mindmap
      if (mindmapData) {
        graphData.value = convertMindmapToGraph(mindmapData)
      } else {
        throw new Error('生成失败，请重试')
      }
    } else {
      // 从文本抽取
      res = await generateKnowledgeGraph({
        text: generateText.value,
        domain: '通用知识',
        max_entities: 30
      })
      const data = res.data?.graph || res.graph || res.data || res
      graphData.value = {
        nodes: data.nodes || [],
        links: data.links || data.edges || []
      }
    }

    showGenerateDialog.value = false
    await nextTick()
    renderChart()
    ElMessage.success('知识图谱生成成功')
  } catch (e) {
    console.error('生成失败:', e)
    ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message || '请稍后重试'))
  } finally {
    generating.value = false
    loading.value = false
  }
}

// 将思维导图转换为图谱格式
const convertMindmapToGraph = (mindmap, parentId = null, nodes = [], links = [], idCounter = { value: 0 }) => {
  const nodeId = `n${idCounter.value++}`

  nodes.push({
    id: nodeId,
    name: mindmap.name,
    type: mindmap.nodeType || 'concept',
    importance: parentId ? 5 : 10,
    description: ''
  })

  if (parentId) {
    links.push({
      source: parentId,
      target: nodeId,
      type: 'contains',
      value: '包含'
    })
  }

  if (mindmap.children && mindmap.children.length > 0) {
    mindmap.children.forEach(child => {
      convertMindmapToGraph(child, nodeId, nodes, links, idCounter)
    })
  }

  return { nodes, links }
}

// ==================== AI问答 ====================
const askAI = async () => {
  if (!aiQuestion.value.trim() || !selectedNode.value) return

  aiLoading.value = true
  try {
    const question = `关于"${selectedNode.value.name}"这个概念，${aiQuestion.value}`
    const res = await chat({ question, mode: 'chat' })
    aiAnswer.value = res.data?.answer || res.answer || '暂无回答'
  } catch (e) {
    ElMessage.error('AI回答失败')
  } finally {
    aiLoading.value = false
  }
}

// ==================== 工具方法 ====================
const handleResize = () => {
  if (chartInstance) chartInstance.resize()
  if (particleCanvas.value) {
    particleCanvas.value.width = window.innerWidth
    particleCanvas.value.height = window.innerHeight
  }
}
</script>

<style scoped>
.knowledge-graph-container {
  position: relative;
  width: 100%;
  height: 100vh;
  background: linear-gradient(135deg, #0c1445 0%, #1a0a2e 50%, #16213e 100%);
  overflow: hidden;
}

/* 粒子背景 */
.particle-canvas {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 1;
}

/* 顶部工具栏 */
.top-toolbar {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  z-index: 100;
}

.toolbar-left, .toolbar-center, .toolbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #fff;
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-icon {
  font-size: 24px;
}

/* 课程选择器 */
.course-select {
  width: 180px;
}

.course-select :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: none;
}

.course-select :deep(.el-input__inner) {
  color: #fff;
}

.course-select :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.5);
}

/* 布局切换组 */
.layout-group :deep(.el-radio-button__inner) {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.2);
  color: rgba(255, 255, 255, 0.8);
}

.layout-group :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #00d4ff 0%, #a855f7 100%);
  border-color: transparent;
  color: #fff;
}

/* 搜索框 */
.search-box {
  width: 220px;
}

.search-box :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: none;
  border-radius: 20px;
}

.search-box :deep(.el-input__inner) {
  color: #fff;
}

.search-box :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.5);
}

.search-box :deep(.el-input__prefix) {
  color: rgba(255, 255, 255, 0.6);
}

/* 工具栏按钮 */
.theme-btn, .action-btn {
  background: rgba(255, 255, 255, 0.1) !important;
  border: 1px solid rgba(255, 255, 255, 0.2) !important;
  color: #fff !important;
}

.theme-btn:hover, .action-btn:hover {
  background: rgba(255, 255, 255, 0.2) !important;
}

/* 主图谱区域 */
.graph-main {
  position: absolute;
  top: 60px;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 10;
}

.chart-container {
  width: 100%;
  height: 100%;
}

/* 加载状态 */
.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.6);
  z-index: 50;
}

.loading-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  color: #fff;
}

.loading-spinner {
  width: 50px;
  height: 50px;
  border: 3px solid rgba(255, 255, 255, 0.2);
  border-top-color: #00d4ff;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* 空状态 */
.empty-state {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  color: #fff;
}

.empty-icon {
  font-size: 80px;
  margin-bottom: 20px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-15px); }
}

.empty-state h3 {
  font-size: 24px;
  margin: 0 0 12px;
  background: linear-gradient(135deg, #00d4ff, #a855f7);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.empty-state p {
  color: rgba(255, 255, 255, 0.6);
  margin: 0 0 24px;
}

.empty-actions :deep(.el-button) {
  background: linear-gradient(135deg, #00d4ff 0%, #a855f7 100%);
  border: none;
  padding: 12px 24px;
}

/* 图例面板 */
.legend-panel {
  position: absolute;
  left: 20px;
  bottom: 20px;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 16px;
  z-index: 20;
}

.legend-title {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  margin-bottom: 12px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.legend-items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  transition: all 0.2s;
  opacity: 0.6;
}

.legend-item.active {
  opacity: 1;
  background: rgba(255, 255, 255, 0.1);
}

.legend-item:hover {
  background: rgba(255, 255, 255, 0.15);
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.legend-label {
  font-size: 13px;
  color: #fff;
}

/* 统计面板 */
.stats-panel {
  position: absolute;
  right: 20px;
  bottom: 20px;
  display: flex;
  gap: 16px;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px;
  padding: 16px 24px;
  z-index: 20;
}

.stat-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  background: linear-gradient(135deg, #00d4ff, #a855f7);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.stat-label {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
  margin-top: 4px;
}

/* 缩放控制 */
.zoom-controls {
  position: absolute;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  gap: 8px;
  z-index: 20;
}

.zoom-btn {
  width: 40px;
  height: 40px;
  padding: 0;
  background: rgba(0, 0, 0, 0.6) !important;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.2) !important;
  border-radius: 10px !important;
  color: #fff !important;
}

.zoom-btn:hover {
  background: rgba(255, 255, 255, 0.2) !important;
  border-color: #00d4ff !important;
}

/* 节点详情面板 */
.detail-panel {
  position: absolute;
  top: 80px;
  right: 20px;
  width: 320px;
  max-height: calc(100vh - 120px);
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(15px);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 16px;
  overflow: hidden;
  z-index: 30;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: rgba(255, 255, 255, 0.05);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.node-badge {
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
  color: #fff;
}

.node-title {
  flex: 1;
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.close-btn {
  color: rgba(255, 255, 255, 0.6) !important;
}

.close-btn:hover {
  color: #fff !important;
}

.panel-content {
  padding: 16px;
  overflow-y: auto;
  max-height: calc(100vh - 220px);
}

.detail-section {
  margin-bottom: 20px;
}

.detail-section:last-child {
  margin-bottom: 0;
}

.detail-section h4 {
  margin: 0 0 10px;
  font-size: 12px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.6);
  text-transform: uppercase;
  letter-spacing: 1px;
}

.detail-section p {
  margin: 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.9);
  line-height: 1.6;
}

/* 重要度条 */
.importance-bar {
  height: 6px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 3px;
  overflow: hidden;
  margin-bottom: 6px;
}

.importance-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.3s ease;
}

.importance-value {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
}

/* 相关节点列表 */
.related-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.related-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.related-item:hover {
  background: rgba(255, 255, 255, 0.1);
  transform: translateX(4px);
}

.related-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.related-name {
  flex: 1;
  font-size: 13px;
  color: #fff;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.related-relation {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.5);
  padding: 2px 8px;
  background: rgba(255, 255, 255, 0.1);
  border-radius: 10px;
}

/* AI问答区域 */
.ai-section {
  background: rgba(255, 255, 255, 0.03);
  margin: 0 -16px -16px;
  padding: 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.ai-input {
  display: flex;
  gap: 8px;
}

.ai-input :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: none;
}

.ai-input :deep(.el-input__inner) {
  color: #fff;
}

.ai-input :deep(.el-button) {
  background: linear-gradient(135deg, #00d4ff 0%, #a855f7 100%);
  border: none;
}

.ai-answer {
  margin-top: 12px;
  padding: 12px;
  background: rgba(0, 212, 255, 0.1);
  border-radius: 10px;
  border-left: 3px solid #00d4ff;
}

.ai-answer p {
  margin: 0;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.9);
  line-height: 1.6;
}

/* 生成对话框 */
.generate-dialog :deep(.el-dialog) {
  background: rgba(20, 20, 40, 0.95);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 16px;
}

.generate-dialog :deep(.el-dialog__header) {
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.generate-dialog :deep(.el-dialog__title) {
  color: #fff;
}

.generate-dialog :deep(.el-dialog__body) {
  padding: 20px;
}

.generate-content :deep(.el-tabs__item) {
  color: rgba(255, 255, 255, 0.6);
}

.generate-content :deep(.el-tabs__item.is-active) {
  color: #00d4ff;
}

.generate-content :deep(.el-input__wrapper),
.generate-content :deep(.el-textarea__inner) {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: none;
  color: #fff;
}

.generate-dialog :deep(.el-dialog__footer) {
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

/* 动画 */
.slide-right-enter-active,
.slide-right-leave-active {
  transition: all 0.3s ease;
}

.slide-right-enter-from,
.slide-right-leave-to {
  opacity: 0;
  transform: translateX(30px);
}

/* 分隔线 */
:deep(.el-divider--vertical) {
  border-color: rgba(255, 255, 255, 0.2);
}

/* 响应式 */
@media (max-width: 768px) {
  .toolbar-center {
    display: none;
  }

  .search-box {
    width: 150px;
  }

  .detail-panel {
    width: 280px;
    right: 10px;
  }

  .legend-panel {
    left: 10px;
    bottom: 10px;
  }

  .stats-panel {
    right: 10px;
    bottom: 10px;
  }
}
</style>
