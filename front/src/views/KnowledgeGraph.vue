<template>
  <div class="knowledge-graph-container">
    <!-- 左侧控制面板 -->
    <div class="sidebar">
      <h3>知识图谱</h3>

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
            <el-tag size="small" :type="getEntityTypeColor(entity.type)">
              {{ entity.type }}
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
            <span class="stat-value">{{ graphData.edges?.length || 0 }}</span>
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
      </div>

      <!-- 操作按钮 -->
      <div class="control-section">
        <el-button type="primary" @click="loadGraph" :loading="loading">
          刷新图谱
        </el-button>
        <el-button @click="resetView">
          重置视图
        </el-button>
      </div>
    </div>

    <!-- 主内容区 - 图谱展示 -->
    <div class="main-content">
      <div v-if="loading" class="loading-overlay">
        <el-icon class="loading-icon"><Loading /></el-icon>
        <span>加载知识图谱中...</span>
      </div>

      <div v-else-if="!graphData || !graphData.nodes?.length" class="empty-state">
        <el-empty description="暂无知识图谱数据">
          <el-button type="primary" @click="loadGraph">加载图谱</el-button>
        </el-empty>
      </div>

      <div v-else ref="chartRef" class="graph-chart"></div>

      <!-- 节点详情面板 -->
      <transition name="slide">
        <div v-if="selectedNode" class="node-detail-panel">
          <div class="panel-header">
            <h3>{{ selectedNode.name }}</h3>
            <el-button type="text" @click="selectedNode = null">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="panel-content">
            <div class="detail-item">
              <span class="label">类型:</span>
              <el-tag :type="getEntityTypeColor(selectedNode.type)">
                {{ getEntityTypeLabel(selectedNode.type) }}
              </el-tag>
            </div>
            <div v-if="selectedNode.description" class="detail-item">
              <span class="label">描述:</span>
              <p>{{ selectedNode.description }}</p>
            </div>
            <div v-if="selectedNode.importance" class="detail-item">
              <span class="label">重要度:</span>
              <el-progress
                :percentage="selectedNode.importance * 100"
                :stroke-width="8"
              />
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
                  <el-tag size="small" :type="getEntityTypeColor(rel.type)">
                    {{ rel.type }}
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
                提问
              </el-button>
              <div v-if="ragAnswer" class="rag-answer">
                <p>{{ ragAnswer }}</p>
              </div>
            </div>
          </div>
        </div>
      </transition>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Search, Loading, Close } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import {
  getCourses,
  getConceptMap,
  searchKGEntities,
  graphRAGQuery
} from '@/api'

// 状态
const loading = ref(false)
const searching = ref(false)
const ragLoading = ref(false)
const selectedCourse = ref(null)
const courses = ref([])
const graphData = ref(null)
const searchQuery = ref('')
const searchResults = ref([])
const selectedNode = ref(null)
const relatedEntities = ref([])
const ragQuery = ref('')
const ragAnswer = ref('')

// 显示选项
const showLabels = ref(true)
const showRelationLabels = ref(false)
const nodeSize = ref(30)

// ECharts实例
const chartRef = ref(null)
let chartInstance = null

// 初始化
onMounted(async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('获取课程列表失败:', e)
  }
})

onUnmounted(() => {
  if (chartInstance) {
    chartInstance.dispose()
  }
})

// 监听显示选项变化
watch([showLabels, showRelationLabels, nodeSize], () => {
  if (graphData.value) {
    renderGraph()
  }
})

// 加载图谱数据
const loadGraph = async () => {
  loading.value = true
  try {
    const res = await getConceptMap({
      course_id: selectedCourse.value
    })

    const data = res.data || res
    graphData.value = {
      nodes: data.nodes || [],
      edges: data.edges || []
    }

    await nextTick()
    renderGraph()
  } catch (e) {
    console.error('加载图谱失败:', e)
    ElMessage.error('加载知识图谱失败')
  } finally {
    loading.value = false
  }
}

// 渲染图谱
const renderGraph = () => {
  if (!chartRef.value || !graphData.value) return

  if (!chartInstance) {
    chartInstance = echarts.init(chartRef.value)
  }

  const nodes = graphData.value.nodes.map(node => ({
    id: String(node.id),
    name: node.name,
    symbolSize: nodeSize.value * (node.importance || 0.5 + 0.5),
    category: getEntityCategory(node.type),
    itemStyle: {
      color: getEntityColor(node.type)
    },
    label: {
      show: showLabels.value
    },
    ...node
  }))

  const edges = graphData.value.edges.map(edge => ({
    source: String(edge.source),
    target: String(edge.target),
    value: edge.weight || 1,
    lineStyle: {
      width: (edge.weight || 0.5) * 3
    },
    label: {
      show: showRelationLabels.value,
      formatter: edge.type || ''
    }
  }))

  const categories = [
    { name: 'concept' },
    { name: 'term' },
    { name: 'formula' },
    { name: 'tool' },
    { name: 'method' },
    { name: 'other' }
  ]

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          return `<strong>${params.data.name}</strong><br/>
                  类型: ${params.data.type || '未知'}<br/>
                  ${params.data.description ? '描述: ' + params.data.description.substring(0, 50) + '...' : ''}`
        }
        return `${params.data.source} → ${params.data.target}`
      }
    },
    legend: {
      data: categories.map(c => c.name),
      orient: 'vertical',
      right: 10,
      top: 20
    },
    series: [{
      type: 'graph',
      layout: 'force',
      data: nodes,
      links: edges,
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
        formatter: '{c}'
      },
      force: {
        repulsion: 300,
        gravity: 0.1,
        edgeLength: [100, 200]
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: {
          width: 4
        }
      }
    }]
  }

  chartInstance.setOption(option, true)

  // 点击事件
  chartInstance.off('click')
  chartInstance.on('click', (params) => {
    if (params.dataType === 'node') {
      selectNode(params.data)
    }
  })
}

// 选择节点
const selectNode = async (node) => {
  selectedNode.value = node
  relatedEntities.value = []
  ragAnswer.value = ''
  ragQuery.value = ''

  // 从图谱数据中获取相关实体
  if (graphData.value) {
    const nodeId = String(node.id)
    const relatedIds = new Set()

    graphData.value.edges.forEach(edge => {
      if (String(edge.source) === nodeId) {
        relatedIds.add(String(edge.target))
      }
      if (String(edge.target) === nodeId) {
        relatedIds.add(String(edge.source))
      }
    })

    relatedEntities.value = graphData.value.nodes.filter(n =>
      relatedIds.has(String(n.id))
    ).slice(0, 10)
  }
}

// 聚焦节点
const focusNode = (entity) => {
  if (chartInstance && entity) {
    chartInstance.dispatchAction({
      type: 'focusNodeAdjacency',
      dataIndex: graphData.value.nodes.findIndex(n => n.id === entity.id)
    })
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
    console.error('搜索失败:', e)
    // 降级到本地搜索
    if (graphData.value) {
      const query = searchQuery.value.toLowerCase()
      searchResults.value = graphData.value.nodes.filter(n =>
        n.name.toLowerCase().includes(query)
      ).slice(0, 10)
    }
  } finally {
    searching.value = false
  }
}

// GraphRAG查询
const askGraphRAG = async () => {
  if (!ragQuery.value.trim() || !selectedNode.value) return

  ragLoading.value = true
  try {
    const res = await graphRAGQuery({
      query: `关于${selectedNode.value.name}: ${ragQuery.value}`,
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
    chartInstance.dispatchAction({
      type: 'restore'
    })
  }
  selectedNode.value = null
}

// 辅助函数
const getEntityCategory = (type) => {
  const categories = ['concept', 'term', 'formula', 'tool', 'method']
  const index = categories.indexOf(type)
  return index >= 0 ? index : 5
}

const getEntityColor = (type) => {
  const colors = {
    'concept': '#52c41a',
    'term': '#1890ff',
    'formula': '#722ed1',
    'tool': '#fa8c16',
    'method': '#eb2f96',
    'example': '#13c2c2',
    'person': '#faad14'
  }
  return colors[type] || '#909399'
}

const getEntityTypeColor = (type) => {
  const colors = {
    'concept': 'success',
    'term': 'primary',
    'formula': 'warning',
    'tool': '',
    'method': 'danger'
  }
  return colors[type] || 'info'
}

const getEntityTypeLabel = (type) => {
  const labels = {
    'concept': '概念',
    'term': '术语',
    'formula': '公式',
    'tool': '工具',
    'method': '方法',
    'example': '示例',
    'person': '人物'
  }
  return labels[type] || type
}
</script>

<style scoped>
.knowledge-graph-container {
  display: flex;
  height: calc(100vh - 60px);
  background: #f5f7fa;
}

.sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  padding: 20px;
  overflow-y: auto;
}

.sidebar h3 {
  margin: 0 0 20px 0;
  color: #303133;
}

.control-section {
  margin-bottom: 24px;
}

.control-section h4 {
  margin: 0 0 12px 0;
  color: #303133;
  font-size: 14px;
}

.control-section .el-select {
  width: 100%;
}

.control-section .el-checkbox {
  display: block;
  margin-bottom: 8px;
}

.slider-option {
  margin-top: 12px;
}

.slider-option span {
  font-size: 12px;
  color: #606266;
}

.search-results {
  margin-top: 12px;
  max-height: 200px;
  overflow-y: auto;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  cursor: pointer;
  border-radius: 4px;
  transition: background 0.2s;
}

.search-item:hover {
  background: #f5f7fa;
}

.stats {
  display: flex;
  gap: 20px;
}

.stat-item {
  text-align: center;
}

.stat-value {
  display: block;
  font-size: 24px;
  font-weight: 600;
  color: #52c41a;
}

.stat-label {
  font-size: 12px;
  color: #909399;
}

.control-section .el-button {
  width: 100%;
  margin-bottom: 8px;
}

/* 主内容区 */
.main-content {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.9);
  z-index: 10;
}

.loading-icon {
  font-size: 48px;
  color: #52c41a;
  animation: spin 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.empty-state {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.graph-chart {
  width: 100%;
  height: 100%;
}

/* 节点详情面板 */
.node-detail-panel {
  position: absolute;
  top: 20px;
  right: 20px;
  width: 320px;
  max-height: calc(100% - 40px);
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: #fff;
}

.panel-header h3 {
  margin: 0;
  font-size: 16px;
}

.panel-header .el-button {
  color: #fff;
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
  margin-bottom: 4px;
}

.detail-item p {
  margin: 0;
  line-height: 1.6;
  color: #606266;
}

.related-section, .query-section {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #e4e7ed;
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
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 14px;
  line-height: 1.6;
}

.rag-answer p {
  margin: 0;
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
@media (max-width: 768px) {
  .knowledge-graph-container {
    flex-direction: column;
  }

  .sidebar {
    width: 100%;
    border-right: none;
    border-bottom: 1px solid #e4e7ed;
    max-height: 300px;
  }

  .node-detail-panel {
    width: calc(100% - 40px);
    max-height: 50%;
    bottom: 20px;
    top: auto;
  }
}
</style>
