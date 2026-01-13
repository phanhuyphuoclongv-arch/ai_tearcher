<template>
  <div class="knowledge-graph-container">
    <!-- 左侧控制面板 -->
    <div class="sidebar">
      <div class="sidebar-header">
        <h3>
          <el-icon><Share /></el-icon>
          知识图谱
        </h3>
      </div>

      <!-- 视图模式切换 -->
      <div class="control-section">
        <h4>视图模式</h4>
        <el-radio-group v-model="viewMode" size="small" @change="switchView">
          <el-radio-button label="graph">
            <el-icon><Connection /></el-icon> 知识图谱
          </el-radio-button>
          <el-radio-button label="mindmap">
            <el-icon><SetUp /></el-icon> 思维导图
          </el-radio-button>
        </el-radio-group>
      </div>

      <!-- 课程选择 -->
      <div class="control-section">
        <h4>选择课程</h4>
        <el-select v-model="selectedCourse" placeholder="选择课程" clearable @change="loadGraph">
          <el-option
            v-for="course in courses"
            :key="course.id"
            :label="course.name"
            :value="course.id"
          />
        </el-select>
      </div>

      <!-- 思维导图主题输入（仅在思维导图模式显示） -->
      <div class="control-section" v-if="viewMode === 'mindmap'">
        <h4>思维导图主题</h4>
        <el-input
          v-model="mindmapTopic"
          placeholder="输入主题，如：深度学习"
          @keyup.enter="handleGenerateMindmap"
        >
          <template #append>
            <el-button @click="handleGenerateMindmap" :loading="generating">
              生成
            </el-button>
          </template>
        </el-input>
        <div class="depth-control">
          <span>层级深度：</span>
          <el-slider v-model="mindmapDepth" :min="2" :max="4" :step="1" show-stops />
        </div>
      </div>

      <!-- 自定义文本输入（知识图谱模式） -->
      <div class="control-section" v-if="viewMode === 'graph'">
        <h4>自定义文本抽取</h4>
        <el-input
          v-model="customText"
          type="textarea"
          :rows="4"
          placeholder="粘贴文本内容，AI将自动抽取知识图谱..."
        />
        <el-button
          type="primary"
          size="small"
          @click="extractFromText"
          :loading="extracting"
          style="margin-top: 8px; width: 100%"
        >
          <el-icon><MagicStick /></el-icon> 抽取知识图谱
        </el-button>
      </div>

      <!-- 搜索 -->
      <div class="control-section">
        <h4>搜索实体</h4>
        <el-input
          v-model="searchQuery"
          placeholder="输入关键词搜索..."
          @keyup.enter="searchEntities"
          clearable
        >
          <template #append>
            <el-button @click="searchEntities" :loading="searching">
              <el-icon><Search /></el-icon>
            </el-button>
          </template>
        </el-input>

        <!-- 搜索结果 -->
        <div v-if="searchResults.length" class="search-results">
          <div
            v-for="entity in searchResults"
            :key="entity.id"
            class="search-item"
            @click="focusNode(entity)"
          >
            <el-tag size="small" :color="getEntityColor(entity.type)">
              {{ getEntityTypeLabel(entity.type) }}
            </el-tag>
            <span>{{ entity.name }}</span>
          </div>
        </div>
      </div>

      <!-- 图谱统计 -->
      <div class="control-section" v-if="graphData">
        <h4>图谱统计</h4>
        <div class="stats">
          <div class="stat-item">
            <span class="stat-value">{{ graphData.nodes?.length || 0 }}</span>
            <span class="stat-label">实体数</span>
          </div>
          <div class="stat-item">
            <span class="stat-value">{{ graphData.links?.length || graphData.edges?.length || 0 }}</span>
            <span class="stat-label">关系数</span>
          </div>
        </div>
      </div>

      <!-- 显示选项 -->
      <div class="control-section">
        <h4>显示选项</h4>
        <el-checkbox v-model="showLabels">显示标签</el-checkbox>
        <el-checkbox v-model="showRelationLabels">显示关系类型</el-checkbox>
        <div class="slider-option">
          <span>节点大小</span>
          <el-slider v-model="nodeSize" :min="10" :max="50" />
        </div>
        <div class="slider-option">
          <span>斥力强度</span>
          <el-slider v-model="repulsion" :min="100" :max="1000" :step="50" />
        </div>
      </div>

      <!-- 图例 -->
      <div class="control-section legend-section" v-if="viewMode === 'graph'">
        <h4>实体类型图例</h4>
        <div class="legend-items">
          <div
            v-for="(color, type) in entityColors"
            :key="type"
            class="legend-item"
            @click="filterByType(type)"
            :class="{ active: !filterTypes.length || filterTypes.includes(type) }"
          >
            <span class="legend-dot" :style="{ backgroundColor: color }"></span>
            <span>{{ typeLabels[type] || type }}</span>
          </div>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="control-section">
        <el-button type="primary" @click="loadGraph" :loading="loading">
          <el-icon><Refresh /></el-icon> 刷新图谱
        </el-button>
        <el-button @click="resetView">
          <el-icon><FullScreen /></el-icon> 重置视图
        </el-button>
        <el-button @click="exportGraph" :disabled="!graphData?.nodes?.length">
          <el-icon><Download /></el-icon> 导出图片
        </el-button>
      </div>
    </div>

    <!-- 主内容区 - 图谱展示 -->
    <div class="main-content">
      <!-- 图表容器 - 始终存在 -->
      <div ref="chartRef" class="graph-chart"></div>

      <!-- 加载遮罩 -->
      <div v-if="loading || generating || extracting" class="loading-overlay">
        <div class="loading-content">
          <el-icon class="loading-icon"><Loading /></el-icon>
          <span>{{ loadingText }}</span>
        </div>
      </div>

      <!-- 空状态提示 -->
      <div v-else-if="!hasData" class="empty-state">
        <el-empty :description="emptyDescription">
          <template #image>
            <div class="empty-icon">
              <el-icon :size="80"><Share /></el-icon>
            </div>
          </template>
          <div class="empty-actions">
            <el-button type="primary" @click="loadGraph" v-if="selectedCourse">
              生成课程知识图谱
            </el-button>
            <el-button type="primary" @click="showQuickStart = true" v-else>
              快速开始
            </el-button>
          </div>
        </el-empty>
      </div>

      <!-- 布局切换按钮（思维导图模式） -->
      <div class="layout-switcher" v-if="viewMode === 'mindmap' && hasData">
        <el-radio-group v-model="treeLayout" size="small" @change="updateTreeLayout">
          <el-radio-button label="LR">
            <el-icon><Right /></el-icon> 水平
          </el-radio-button>
          <el-radio-button label="TB">
            <el-icon><Bottom /></el-icon> 垂直
          </el-radio-button>
          <el-radio-button label="radial">
            <el-icon><Aim /></el-icon> 放射
          </el-radio-button>
        </el-radio-group>
      </div>

      <!-- 节点详情面板 -->
      <transition name="slide">
        <div v-if="selectedNode" class="node-detail-panel">
          <div class="panel-header">
            <div class="header-content">
              <el-tag :color="getEntityColor(selectedNode.type)" effect="dark">
                {{ getEntityTypeLabel(selectedNode.type) }}
              </el-tag>
              <h3>{{ selectedNode.name }}</h3>
            </div>
            <el-button type="text" @click="selectedNode = null">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="panel-content">
            <div v-if="selectedNode.description" class="detail-item">
              <span class="label">描述:</span>
              <p>{{ selectedNode.description }}</p>
            </div>
            <div v-if="selectedNode.importance" class="detail-item">
              <span class="label">重要度:</span>
              <el-progress
                :percentage="selectedNode.importance * 10"
                :stroke-width="10"
                :color="getImportanceColor(selectedNode.importance)"
              />
            </div>

            <!-- 展开详情 -->
            <div class="expand-section" v-if="!entityDetail">
              <el-button
                type="primary"
                size="small"
                @click="expandEntity"
                :loading="expandingEntity"
              >
                <el-icon><InfoFilled /></el-icon> 获取详细信息
              </el-button>
            </div>

            <!-- 详细信息 -->
            <div v-if="entityDetail" class="entity-detail-content">
              <div class="detail-item" v-if="entityDetail.definition">
                <span class="label">定义:</span>
                <p>{{ entityDetail.definition }}</p>
              </div>
              <div class="detail-item" v-if="entityDetail.key_points?.length">
                <span class="label">要点:</span>
                <ul>
                  <li v-for="(point, idx) in entityDetail.key_points" :key="idx">{{ point }}</li>
                </ul>
              </div>
              <div class="detail-item" v-if="entityDetail.examples?.length">
                <span class="label">示例:</span>
                <ul>
                  <li v-for="(example, idx) in entityDetail.examples" :key="idx">{{ example }}</li>
                </ul>
              </div>
              <div class="detail-item" v-if="entityDetail.learning_tips">
                <span class="label">学习建议:</span>
                <p class="tips">{{ entityDetail.learning_tips }}</p>
              </div>
            </div>

            <!-- 相关实体 -->
            <div v-if="relatedEntities.length" class="related-section">
              <h4>相关实体</h4>
              <div class="related-list">
                <div
                  v-for="rel in relatedEntities"
                  :key="rel.id"
                  class="related-item"
                  @click="focusNode(rel)"
                >
                  <el-tag size="small" :color="getEntityColor(rel.type)">
                    {{ getEntityTypeLabel(rel.type) }}
                  </el-tag>
                  <span>{{ rel.name }}</span>
                </div>
              </div>
            </div>

            <!-- GraphRAG查询 -->
            <div class="query-section">
              <h4>智能问答</h4>
              <el-input
                v-model="ragQuery"
                placeholder="基于此概念提问..."
                @keyup.enter="askGraphRAG"
              />
              <el-button
                type="primary"
                size="small"
                @click="askGraphRAG"
                :loading="ragLoading"
                style="margin-top: 8px;"
              >
                <el-icon><ChatDotRound /></el-icon> 提问
              </el-button>
              <div v-if="ragAnswer" class="rag-answer">
                <p>{{ ragAnswer }}</p>
              </div>
            </div>
          </div>
        </div>
      </transition>
    </div>

    <!-- 快速开始对话框 -->
    <el-dialog v-model="showQuickStart" title="快速开始" width="500px">
      <div class="quick-start-content">
        <div class="quick-option" @click="quickStartOption('course')">
          <el-icon :size="40"><Reading /></el-icon>
          <h4>从课程生成</h4>
          <p>选择一门课程，自动从课程文档中抽取知识图谱</p>
        </div>
        <div class="quick-option" @click="quickStartOption('text')">
          <el-icon :size="40"><Document /></el-icon>
          <h4>从文本抽取</h4>
          <p>粘贴任意文本，AI自动识别实体和关系</p>
        </div>
        <div class="quick-option" @click="quickStartOption('mindmap')">
          <el-icon :size="40"><SetUp /></el-icon>
          <h4>生成思维导图</h4>
          <p>输入主题，自动生成结构化思维导图</p>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Search, Loading, Close, Share, Connection, SetUp, Refresh, FullScreen,
  Download, MagicStick, Right, Bottom, Aim, InfoFilled, ChatDotRound,
  Reading, Document
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import {
  getCourses,
  getKnowledgeGraph,
  searchKGEntities,
  graphRAGQuery,
  extractKnowledgeGraph,
  generateMindmap as generateMindmapApi,
  expandKGEntity
} from '@/api'

// ==================== 状态定义 ====================
const loading = ref(false)
const generating = ref(false)
const extracting = ref(false)
const searching = ref(false)
const ragLoading = ref(false)
const expandingEntity = ref(false)

const viewMode = ref('graph')  // graph | mindmap
const treeLayout = ref('LR')   // LR | TB | radial
const selectedCourse = ref(null)
const courses = ref([])
const graphData = ref(null)
const mindmapData = ref(null)

const searchQuery = ref('')
const searchResults = ref([])
const selectedNode = ref(null)
const relatedEntities = ref([])
const entityDetail = ref(null)
const ragQuery = ref('')
const ragAnswer = ref('')

const customText = ref('')
const mindmapTopic = ref('')
const mindmapDepth = ref(3)

const showQuickStart = ref(false)
const filterTypes = ref([])

// 显示选项
const showLabels = ref(true)
const showRelationLabels = ref(false)
const nodeSize = ref(30)
const repulsion = ref(300)

// ECharts实例
const chartRef = ref(null)
let chartInstance = null

// ==================== 颜色和标签配置 ====================
const entityColors = {
  concept: '#5470c6',
  term: '#91cc75',
  algorithm: '#fac858',
  model: '#ee6666',
  tool: '#73c0de',
  application: '#3ba272',
  person: '#fc8452',
  theory: '#9a60b4',
  dataset: '#ea7ccc'
}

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

const relationLabels = {
  contains: '包含',
  is_a: '是一种',
  depends_on: '依赖',
  prerequisite: '前置',
  related_to: '相关',
  used_for: '用于',
  instance_of: '实例',
  evolved_from: '演化自',
  improves: '改进',
  part_of: '属于'
}

// ==================== 计算属性 ====================
const hasData = computed(() => {
  if (viewMode.value === 'mindmap') {
    return mindmapData.value && mindmapData.value.name
  }
  return graphData.value && graphData.value.nodes && graphData.value.nodes.length > 0
})

const loadingText = computed(() => {
  if (generating.value) return 'AI正在生成思维导图...'
  if (extracting.value) return 'AI正在抽取知识图谱...'
  return '加载知识图谱中...'
})

const emptyDescription = computed(() => {
  if (viewMode.value === 'mindmap') {
    return '输入主题生成思维导图'
  }
  return selectedCourse.value ? '点击生成课程知识图谱' : '选择课程或输入文本生成知识图谱'
})

// ==================== 生命周期 ====================
onMounted(async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('获取课程列表失败:', e)
  }

  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (chartInstance) {
    chartInstance.dispose()
  }
  window.removeEventListener('resize', handleResize)
})

// ==================== 监听器 ====================
watch([showLabels, showRelationLabels, nodeSize, repulsion], () => {
  if (hasData.value) {
    renderChart()
  }
})

watch(viewMode, () => {
  selectedNode.value = null
  entityDetail.value = null
})

// ==================== 方法 ====================
const handleResize = () => {
  if (chartInstance) {
    chartInstance.resize()
  }
}

const switchView = () => {
  if (hasData.value) {
    nextTick(() => renderChart())
  }
}

// 加载图谱
const loadGraph = async () => {
  if (!selectedCourse.value && viewMode.value === 'graph') {
    ElMessage.warning('请先选择课程')
    return
  }

  loading.value = true
  try {
    if (viewMode.value === 'graph') {
      console.log('开始加载知识图谱，课程ID:', selectedCourse.value)
      const res = await getKnowledgeGraph({ course_id: selectedCourse.value })
      console.log('API返回数据:', res)
      const data = res.data || res
      graphData.value = {
        nodes: data.nodes || [],
        links: data.links || data.edges || [],
        categories: data.categories || []
      }
      console.log('处理后的图谱数据:', graphData.value)

      if (data.typeLabels) Object.assign(typeLabels, data.typeLabels)
      if (data.relationLabels) Object.assign(relationLabels, data.relationLabels)
    }

    // 先设置 loading 为 false，让容器显示出来
    loading.value = false

    // 等待 DOM 更新
    await nextTick()

    // 再渲染图表
    if (graphData.value?.nodes?.length > 0) {
      await renderChart()
      ElMessage.success(`加载成功：${graphData.value.nodes.length}个实体`)
    } else {
      ElMessage.warning('该课程暂无知识图谱数据')
    }
  } catch (e) {
    console.error('加载图谱失败:', e)
    ElMessage.error('加载知识图谱失败: ' + (e.message || '未知错误'))
    loading.value = false
  }
}

// 从文本抽取知识图谱
const extractFromText = async () => {
  if (!customText.value || customText.value.trim().length < 50) {
    ElMessage.warning('请输入至少50个字符的文本内容')
    return
  }

  extracting.value = true
  try {
    console.log('开始抽取知识图谱...')
    const res = await extractKnowledgeGraph({
      text: customText.value,
      domain: '人工智能',
      max_entities: 30
    })

    console.log('抽取API返回:', res)
    const data = res.data || res
    if (data.graph) {
      graphData.value = {
        nodes: data.graph.nodes || [],
        links: data.graph.links || [],
        categories: data.graph.categories || []
      }
      console.log('抽取的图谱数据:', graphData.value)

      // 先关闭 extracting 状态
      extracting.value = false

      await nextTick()

      if (graphData.value.nodes.length > 0) {
        await renderChart()
        ElMessage.success(data.message || `成功抽取 ${data.entity_count} 个实体`)
      } else {
        ElMessage.warning('未能从文本中抽取到实体')
      }
    } else {
      extracting.value = false
      ElMessage.warning('抽取结果为空')
    }
  } catch (e) {
    console.error('抽取知识图谱失败:', e)
    ElMessage.error('抽取知识图谱失败: ' + (e.message || '未知错误'))
    extracting.value = false
  }
}

// 生成思维导图
const handleGenerateMindmap = async () => {
  if (!mindmapTopic.value || mindmapTopic.value.trim().length < 2) {
    ElMessage.warning('请输入有效的主题')
    return
  }

  generating.value = true
  try {
    console.log('开始生成思维导图，主题:', mindmapTopic.value)
    const res = await generateMindmapApi({
      topic: mindmapTopic.value,
      depth: mindmapDepth.value,
      domain: '人工智能'
    })

    console.log('思维导图API返回:', res)
    const data = res.data || res
    if (data.mindmap) {
      mindmapData.value = data.mindmap
      console.log('思维导图数据:', mindmapData.value)

      // 先关闭 generating 状态
      generating.value = false

      await nextTick()

      if (mindmapData.value && mindmapData.value.name) {
        await renderChart()
        ElMessage.success(data.message || '思维导图生成成功')
      } else {
        ElMessage.warning('生成的思维导图数据为空')
      }
    } else {
      generating.value = false
      ElMessage.warning('思维导图生成失败')
    }
  } catch (e) {
    console.error('生成思维导图失败:', e)
    ElMessage.error('生成思维导图失败: ' + (e.message || '未知错误'))
    generating.value = false
  }
}

// 渲染图表
const renderChart = async () => {
  if (!chartRef.value) {
    console.warn('chartRef 不存在')
    return
  }

  // 等待 DOM 更新完成
  await nextTick()

  // 确保容器有尺寸
  const container = chartRef.value
  if (!container.clientWidth || !container.clientHeight) {
    console.warn('图表容器尺寸为0，尝试设置默认尺寸')
    // 强制设置容器尺寸
    container.style.width = '100%'
    container.style.height = '100%'
    container.style.minHeight = '500px'
    // 再次等待 DOM 更新
    await nextTick()
  }

  // 如果实例已存在，先销毁
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }

  // 初始化 ECharts
  try {
    chartInstance = echarts.init(chartRef.value)
  } catch (e) {
    console.error('ECharts 初始化失败:', e)
    return
  }

  let option
  if (viewMode.value === 'mindmap' && mindmapData.value) {
    option = getMindmapOption()
  } else if (graphData.value && graphData.value.nodes && graphData.value.nodes.length > 0) {
    option = getGraphOption()
  } else {
    console.warn('没有数据可渲染')
    return
  }

  chartInstance.setOption(option, true)
  bindChartEvents()

  // 延迟调整大小确保正确渲染
  setTimeout(() => {
    if (chartInstance) {
      chartInstance.resize()
    }
  }, 100)
}

// 获取知识图谱配置
const getGraphOption = () => {
  const nodes = graphData.value.nodes.map(node => ({
    id: String(node.id),
    name: node.name,
    symbolSize: nodeSize.value * ((node.importance || 5) / 5),
    category: node.type || node.category,
    itemStyle: {
      color: entityColors[node.type] || entityColors[node.category] || '#999',
      shadowBlur: 10,
      shadowColor: 'rgba(0, 0, 0, 0.3)'
    },
    label: {
      show: showLabels.value,
      fontSize: 12,
      color: '#333'
    },
    ...node
  }))

  // 过滤类型
  const filteredNodes = filterTypes.value.length
    ? nodes.filter(n => filterTypes.value.includes(n.category))
    : nodes

  const nodeIds = new Set(filteredNodes.map(n => n.id))

  const links = (graphData.value.links || graphData.value.edges || [])
    .filter(link => nodeIds.has(String(link.source)) && nodeIds.has(String(link.target)))
    .map(link => ({
      source: String(link.source),
      target: String(link.target),
      value: link.value || link.type,
      lineStyle: {
        width: (link.weight || 1) * 2,
        color: link.lineStyle?.color || '#aaa',
        curveness: 0.2
      },
      label: {
        show: showRelationLabels.value,
        formatter: relationLabels[link.value] || link.value || '',
        fontSize: 10
      }
    }))

  const categories = Object.keys(entityColors).map(type => ({
    name: type,
    itemStyle: { color: entityColors[type] }
  }))

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          const typeLabel = typeLabels[params.data.type] || params.data.type || '未知'
          return `<strong>${params.data.name}</strong><br/>
                  类型: ${typeLabel}<br/>
                  ${params.data.description ? '描述: ' + params.data.description.substring(0, 80) + '...' : ''}`
        }
        const relLabel = relationLabels[params.data.value] || params.data.value || ''
        return `${params.data.source} → ${params.data.target}<br/>关系: ${relLabel}`
      }
    },
    legend: {
      data: categories.map(c => c.name),
      orient: 'vertical',
      right: 10,
      top: 20,
      formatter: (name) => typeLabels[name] || name
    },
    animationDuration: 1500,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      layout: 'force',
      data: filteredNodes,
      links: links,
      categories: categories,
      roam: true,
      draggable: true,
      label: {
        show: showLabels.value,
        position: 'right',
        fontSize: 12
      },
      edgeLabel: {
        show: showRelationLabels.value,
        fontSize: 10,
        formatter: (params) => relationLabels[params.data.value] || ''
      },
      force: {
        repulsion: repulsion.value,
        gravity: 0.1,
        edgeLength: [80, 200],
        layoutAnimation: true
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 4 },
        itemStyle: { shadowBlur: 20 }
      }
    }]
  }
}

// 获取思维导图配置
const getMindmapOption = () => {
  const data = mindmapData.value

  // 添加样式
  const addStyle = (node, depth = 0) => {
    const colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de', '#3ba272']
    node.itemStyle = {
      color: colors[depth % colors.length],
      borderColor: colors[depth % colors.length]
    }
    node.label = {
      fontSize: Math.max(14 - depth * 2, 10),
      color: depth === 0 ? '#fff' : '#333'
    }
    if (node.children) {
      node.children.forEach(child => addStyle(child, depth + 1))
    }
    return node
  }

  const styledData = addStyle(JSON.parse(JSON.stringify(data)))

  const baseOption = {
    tooltip: { trigger: 'item' },
    series: [{
      type: 'tree',
      data: [styledData],
      symbolSize: 12,
      label: {
        position: treeLayout.value === 'radial' ? 'radial' : 'right',
        verticalAlign: 'middle',
        fontSize: 14
      },
      leaves: {
        label: {
          position: treeLayout.value === 'radial' ? 'radial' : 'right',
          verticalAlign: 'middle'
        }
      },
      expandAndCollapse: true,
      initialTreeDepth: 3,
      animationDuration: 550,
      animationDurationUpdate: 750
    }]
  }

  if (treeLayout.value === 'radial') {
    baseOption.series[0].layout = 'radial'
    baseOption.series[0].top = '10%'
    baseOption.series[0].left = '10%'
    baseOption.series[0].bottom = '10%'
    baseOption.series[0].right = '10%'
  } else {
    baseOption.series[0].orient = treeLayout.value
    baseOption.series[0].top = '5%'
    baseOption.series[0].left = treeLayout.value === 'LR' ? '10%' : '50%'
    baseOption.series[0].bottom = '5%'
    baseOption.series[0].right = '15%'
  }

  return baseOption
}

// 绑定图表事件
const bindChartEvents = () => {
  if (!chartInstance) return

  chartInstance.off('click')
  chartInstance.on('click', (params) => {
    if (params.dataType === 'node') {
      selectNode(params.data)
    }
  })
}

// 更新树布局
const updateTreeLayout = () => {
  if (hasData.value && viewMode.value === 'mindmap') {
    renderChart()
  }
}

// 选择节点
const selectNode = (node) => {
  selectedNode.value = node
  relatedEntities.value = []
  entityDetail.value = null
  ragAnswer.value = ''
  ragQuery.value = ''

  // 获取相关实体
  if (graphData.value && viewMode.value === 'graph') {
    const nodeId = String(node.id)
    const relatedIds = new Set()

    const links = graphData.value.links || graphData.value.edges || []
    links.forEach(link => {
      if (String(link.source) === nodeId) relatedIds.add(String(link.target))
      if (String(link.target) === nodeId) relatedIds.add(String(link.source))
    })

    relatedEntities.value = graphData.value.nodes
      .filter(n => relatedIds.has(String(n.id)))
      .slice(0, 10)
  }
}

// 聚焦节点
const focusNode = (entity) => {
  if (chartInstance && entity) {
    const idx = graphData.value?.nodes?.findIndex(n => n.id === entity.id)
    if (idx >= 0) {
      chartInstance.dispatchAction({
        type: 'focusNodeAdjacency',
        dataIndex: idx
      })
    }
    selectNode(entity)
  }
}

// 搜索实体
const searchEntities = async () => {
  if (!searchQuery.value.trim()) {
    searchResults.value = []
    return
  }

  searching.value = true
  try {
    const res = await searchKGEntities({
      query: searchQuery.value,
      course_id: selectedCourse.value,
      limit: 10
    })
    searchResults.value = res.data || res || []
  } catch (e) {
    // 降级到本地搜索
    if (graphData.value) {
      const query = searchQuery.value.toLowerCase()
      searchResults.value = graphData.value.nodes
        .filter(n => n.name.toLowerCase().includes(query))
        .slice(0, 10)
    }
  } finally {
    searching.value = false
  }
}

// 展开实体详情
const expandEntity = async () => {
  if (!selectedNode.value) return

  expandingEntity.value = true
  try {
    const res = await expandKGEntity({
      entity_name: selectedNode.value.name,
      entity_type: selectedNode.value.type || 'concept',
      domain: '人工智能'
    })
    entityDetail.value = res.data?.detail || res.detail || res
  } catch (e) {
    console.error('展开实体失败:', e)
    ElMessage.error('获取详细信息失败')
  } finally {
    expandingEntity.value = false
  }
}

// GraphRAG查询
const askGraphRAG = async () => {
  if (!ragQuery.value.trim()) return

  ragLoading.value = true
  try {
    const query = selectedNode.value
      ? `关于${selectedNode.value.name}: ${ragQuery.value}`
      : ragQuery.value

    const res = await graphRAGQuery({
      query: query,
      course_id: selectedCourse.value
    })
    ragAnswer.value = res.answer || res.data?.answer || '暂无答案'
  } catch (e) {
    console.error('GraphRAG查询失败:', e)
    ragAnswer.value = '查询失败，请重试'
  } finally {
    ragLoading.value = false
  }
}

// 重置视图
const resetView = () => {
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'restore' })
  }
  selectedNode.value = null
  entityDetail.value = null
  filterTypes.value = []
}

// 导出图片
const exportGraph = () => {
  if (!chartInstance) return

  const url = chartInstance.getDataURL({
    type: 'png',
    pixelRatio: 2,
    backgroundColor: '#fff'
  })

  const link = document.createElement('a')
  link.download = `knowledge-graph-${Date.now()}.png`
  link.href = url
  link.click()

  ElMessage.success('图片导出成功')
}

// 按类型过滤
const filterByType = (type) => {
  const idx = filterTypes.value.indexOf(type)
  if (idx >= 0) {
    filterTypes.value.splice(idx, 1)
  } else {
    filterTypes.value.push(type)
  }
  renderChart()
}

// 快速开始选项
const quickStartOption = (option) => {
  showQuickStart.value = false
  if (option === 'course') {
    // 聚焦课程选择
  } else if (option === 'text') {
    viewMode.value = 'graph'
  } else if (option === 'mindmap') {
    viewMode.value = 'mindmap'
  }
}

// 辅助函数
const getEntityColor = (type) => entityColors[type] || '#909399'
const getEntityTypeLabel = (type) => typeLabels[type] || type || '未知'
const getImportanceColor = (importance) => {
  if (importance >= 8) return '#67c23a'
  if (importance >= 5) return '#e6a23c'
  return '#909399'
}
</script>

<style scoped>
.knowledge-graph-container {
  display: flex;
  height: calc(100vh - 60px);
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.sidebar {
  width: 300px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.sidebar-header {
  padding: 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.sidebar-header h3 {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
}

.control-section {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.control-section h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.control-section .el-select,
.control-section .el-input {
  width: 100%;
}

.control-section .el-radio-group {
  width: 100%;
  display: flex;
}

.control-section .el-radio-button {
  flex: 1;
}

.control-section :deep(.el-radio-button__inner) {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.control-section .el-checkbox {
  display: block;
  margin-bottom: 8px;
}

.depth-control {
  margin-top: 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.depth-control span {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
}

.depth-control .el-slider {
  flex: 1;
}

.slider-option {
  margin-top: 12px;
}

.slider-option span {
  font-size: 12px;
  color: #606266;
  display: block;
  margin-bottom: 4px;
}

.search-results {
  margin-top: 12px;
  max-height: 180px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  transition: background 0.2s;
  border-bottom: 1px solid #f5f5f5;
}

.search-item:last-child {
  border-bottom: none;
}

.search-item:hover {
  background: #f5f7fa;
}

.stats {
  display: flex;
  gap: 24px;
}

.stat-item {
  text-align: center;
  flex: 1;
  padding: 12px;
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border-radius: 8px;
}

.stat-value {
  display: block;
  font-size: 28px;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.legend-section .legend-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: #f5f7fa;
  border-radius: 12px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
  opacity: 0.6;
}

.legend-item.active {
  opacity: 1;
  background: #e8f4ff;
}

.legend-item:hover {
  opacity: 1;
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.control-section .el-button {
  width: 100%;
  margin-bottom: 8px;
}

.control-section .el-button:last-child {
  margin-bottom: 0;
}

/* 主内容区 */
.main-content {
  flex: 1;
  position: relative;
  overflow: hidden;
  background: #f8f9fa;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.95);
  z-index: 10;
}

.loading-content {
  text-align: center;
}

.loading-icon {
  font-size: 48px;
  color: #667eea;
  animation: spin 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.empty-state {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8f9fa;
  z-index: 5;
}

.empty-icon {
  color: #667eea;
  opacity: 0.5;
}

.empty-actions {
  margin-top: 16px;
}

.graph-chart {
  width: 100%;
  height: 100%;
  min-height: 500px;
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
}

.layout-switcher {
  position: absolute;
  top: 20px;
  left: 20px;
  z-index: 5;
  background: #fff;
  padding: 8px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

/* 节点详情面板 */
.node-detail-panel {
  position: absolute;
  top: 20px;
  right: 20px;
  width: 340px;
  max-height: calc(100% - 40px);
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  z-index: 10;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.header-content {
  flex: 1;
}

.header-content .el-tag {
  margin-bottom: 8px;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
  word-break: break-word;
}

.panel-header .el-button {
  color: #fff;
  padding: 4px;
}

.panel-content {
  padding: 16px;
  overflow-y: auto;
  flex: 1;
}

.detail-item {
  margin-bottom: 16px;
}

.detail-item .label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
  font-weight: 500;
}

.detail-item p {
  margin: 0;
  line-height: 1.6;
  color: #606266;
  font-size: 14px;
}

.detail-item ul {
  margin: 0;
  padding-left: 20px;
  color: #606266;
}

.detail-item li {
  margin-bottom: 4px;
  line-height: 1.5;
}

.detail-item .tips {
  background: #f0f9eb;
  padding: 10px 12px;
  border-radius: 6px;
  border-left: 3px solid #67c23a;
}

.expand-section {
  text-align: center;
  padding: 12px 0;
}

.entity-detail-content {
  border-top: 1px solid #ebeef5;
  padding-top: 16px;
  margin-top: 8px;
}

.related-section, .query-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
}

.related-section h4, .query-section h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.related-list {
  max-height: 150px;
  overflow-y: auto;
}

.related-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  cursor: pointer;
  border-radius: 4px;
  transition: background 0.2s;
}

.related-item:hover {
  background: #f5f7fa;
}

.rag-answer {
  margin-top: 12px;
  padding: 12px;
  background: linear-gradient(135deg, #667eea10 0%, #764ba210 100%);
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.6;
}

.rag-answer p {
  margin: 0;
  color: #606266;
}

/* 快速开始对话框 */
.quick-start-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.quick-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 24px;
  border: 2px solid #ebeef5;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
  text-align: center;
}

.quick-option:hover {
  border-color: #667eea;
  background: linear-gradient(135deg, #667eea10 0%, #764ba210 100%);
  transform: translateY(-2px);
}

.quick-option .el-icon {
  color: #667eea;
  margin-bottom: 12px;
}

.quick-option h4 {
  margin: 0 0 8px 0;
  color: #303133;
}

.quick-option p {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

/* 动画 */
.slide-enter-active, .slide-leave-active {
  transition: transform 0.3s ease, opacity 0.3s ease;
}

.slide-enter-from, .slide-leave-to {
  transform: translateX(100%);
  opacity: 0;
}

/* 响应式 */
@media (max-width: 1024px) {
  .sidebar {
    width: 260px;
  }

  .node-detail-panel {
    width: 300px;
  }
}

@media (max-width: 768px) {
  .knowledge-graph-container {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    max-height: 40vh;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
  }

  .node-detail-panel {
    width: calc(100% - 40px);
    max-height: 50%;
    bottom: 20px;
    top: auto;
  }

  .layout-switcher {
    top: auto;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
  }
}
</style>
