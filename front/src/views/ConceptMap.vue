<template>
  <div class="concept-map-page">
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">🗺️ 概念地图</h2>
        <p class="page-subtitle">可视化知识概念之间的关联关系</p>
      </div>
      <div class="header-actions">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索概念..."
          clearable
          style="width: 200px; margin-right: 12px;"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button type="primary" @click="showRebuildDialog = true" :loading="rebuilding">
          <el-icon><Refresh /></el-icon>
          重建地图
        </el-button>
      </div>
    </div>

    <el-card class="map-card" shadow="never">
      <!-- 加载状态 -->
      <div v-if="loading" class="loading-container">
        <el-icon class="is-loading loading-icon"><Loading /></el-icon>
        <p>正在加载概念地图...</p>
      </div>

      <!-- 空状态 -->
      <div v-else-if="!graphData.nodes || graphData.nodes.length === 0" class="empty-container">
        <el-empty description="暂无概念地图数据">
          <el-button type="warning" @click="handleSeedData" :loading="seeding" style="margin-right: 12px;">
            <el-icon><Document /></el-icon>
            生成示例数据
          </el-button>
          <el-button type="primary" @click="showRebuildDialog = true">
            <el-icon><Plus /></el-icon>
            创建概念地图
          </el-button>
        </el-empty>
      </div>

      <!-- 图表容器 -->
      <div v-else class="chart-container">
        <div ref="chartRef" class="echarts-graph"></div>
        <div class="graph-legend">
          <div class="legend-item">
            <span class="legend-dot" style="background: #409eff;"></span>
            <span>节点大小 = 出现频率</span>
          </div>
          <div class="legend-item">
            <span class="legend-dot" style="background: #67c23a;"></span>
            <span>边粗细 = 共现强度</span>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 重建对话框 -->
    <el-dialog
      v-model="showRebuildDialog"
      title="重建概念地图"
      width="500px"
    >
      <el-form :model="rebuildForm" label-width="100px">
        <el-form-item label="课程范围">
          <el-select
            v-model="rebuildForm.course_id"
            placeholder="全部课程"
            clearable
            style="width: 100%"
          >
            <el-option label="全部课程" :value="null" />
            <el-option
              v-for="course in courseOptions"
              :key="course.id"
              :label="course.name"
              :value="course.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="章节范围">
          <el-select
            v-model="rebuildForm.chapter_id"
            placeholder="全部章节"
            clearable
            :disabled="!rebuildForm.course_id || loadingChapters"
            :loading="loadingChapters"
            style="width: 100%"
          >
            <el-option label="全部章节" :value="null" />
            <el-option
              v-for="chapter in chapterOptions"
              :key="chapter.id"
              :label="chapter.title"
              :value="chapter.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="最大节点数">
          <el-slider
            v-model="rebuildForm.max_nodes"
            :min="10"
            :max="200"
            :step="5"
            show-input
            @change="clampMaxNodes"
          />
        </el-form-item>
        <el-form-item label="构建策略">
          <el-radio-group v-model="rebuildForm.strategy">
            <el-radio label="cooccur">共现策略</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRebuildDialog = false">取消</el-button>
        <el-button type="primary" @click="handleRebuild" :loading="rebuilding">
          开始重建
        </el-button>
      </template>
    </el-dialog>

    <!-- 节点详情抽屉 -->
    <el-drawer
      v-model="showNodeDetail"
      :title="`概念详情: ${selectedNode?.name || ''}`"
      size="50%"
      direction="rtl"
    >
      <div v-if="nodeDetailLoading" class="detail-loading">
        <el-icon class="is-loading"><Loading /></el-icon>
        <span>正在加载详情...</span>
      </div>
      <div v-else-if="nodeDetail" class="node-detail-content">
        <!-- 定义 -->
        <div class="detail-section">
          <h3 class="section-title">
            <el-icon><Document /></el-icon>
            概念定义
          </h3>
          <div class="definition-text">{{ nodeDetail.definition }}</div>
        </div>

        <!-- 常见误区 -->
        <div class="detail-section" v-if="nodeDetail.misconceptions && nodeDetail.misconceptions.length > 0">
          <h3 class="section-title">
            <el-icon><Warning /></el-icon>
            常见误区
          </h3>
          <ul class="misconceptions-list">
            <li v-for="(item, index) in nodeDetail.misconceptions" :key="index">
              {{ item }}
            </li>
          </ul>
        </div>

        <!-- 示例问题 -->
        <div class="detail-section" v-if="nodeDetail.example_questions && nodeDetail.example_questions.length > 0">
          <h3 class="section-title">
            <el-icon><QuestionFilled /></el-icon>
            示例问题
          </h3>
          <ul class="questions-list">
            <li v-for="(item, index) in nodeDetail.example_questions" :key="index">
              {{ item }}
            </li>
          </ul>
        </div>

        <!-- 引用来源 -->
        <div class="detail-section" v-if="nodeDetail.citations && nodeDetail.citations.length > 0">
          <h3 class="section-title">
            <el-icon><Link /></el-icon>
            引用来源
          </h3>
          <div class="citations-list">
            <div
              v-for="(citation, index) in nodeDetail.citations"
              :key="index"
              class="citation-card"
            >
              <div class="citation-header">
                <span class="citation-badge">[{{ index + 1 }}]</span>
                <span class="citation-source">{{ citation.source }}</span>
                <span class="citation-score">{{ (citation.score * 100).toFixed(0) }}%</span>
              </div>
              <div class="citation-snippet">{{ citation.snippet }}</div>
              <div class="citation-meta" v-if="citation.page">
                第 {{ citation.page }} 页
              </div>
            </div>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, Loading, Plus, Document, Warning, QuestionFilled, Link, Search } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { rebuildConceptMap, getConceptMap, getNodeDetail, getCourses, getChapters, seedSampleData } from '../api'

const chartRef = ref(null)
let chartInstance = null

const loading = ref(false)
const rebuilding = ref(false)
const seeding = ref(false)
const showRebuildDialog = ref(false)
const showNodeDetail = ref(false)
const nodeDetailLoading = ref(false)

const graphData = ref({
  nodes: [],
  edges: []
})

const rebuildForm = ref({
  course_id: null,
  chapter_id: null,
  max_nodes: 20,
  strategy: 'cooccur'
})

const selectedNode = ref(null)
const nodeDetail = ref(null)

// 课程和章节数据
const courseOptions = ref([])
const chapterOptions = ref([])
const loadingChapters = ref(false)

// 搜索概念
const searchKeyword = ref('')

onMounted(() => {
  loadConceptMap()
  loadCourses()
})

// 加载课程列表
const loadCourses = async () => {
  try {
    const response = await getCourses()
    courseOptions.value = response.courses || response || []
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

// 加载章节列表
const loadChapters = async (courseId) => {
  if (!courseId) {
    chapterOptions.value = []
    return
  }

  loadingChapters.value = true
  try {
    const response = await getChapters(courseId)
    chapterOptions.value = response.chapters || response || []
  } catch (error) {
    console.error('加载章节列表失败:', error)
    chapterOptions.value = []
  } finally {
    loadingChapters.value = false
  }
}

// 监听课程变化
watch(() => rebuildForm.value.course_id, (newCourseId) => {
  rebuildForm.value.chapter_id = null
  chapterOptions.value = []
  if (newCourseId) {
    loadChapters(newCourseId)
  }
})

// 监听搜索关键词变化
watch(searchKeyword, (keyword) => {
  if (chartInstance && keyword) {
    highlightSearchNode(keyword)
  } else if (chartInstance) {
    // 清除高亮
    chartInstance.dispatchAction({
      type: 'downplay',
      seriesIndex: 0
    })
  }
})

// 高亮搜索节点
const highlightSearchNode = (keyword) => {
  const matchedNode = graphData.value.nodes.find(node =>
    node.name.toLowerCase().includes(keyword.toLowerCase())
  )

  if (matchedNode && chartInstance) {
    // 高亮节点
    chartInstance.dispatchAction({
      type: 'highlight',
      seriesIndex: 0,
      dataIndex: graphData.value.nodes.findIndex(n => n.id === matchedNode.id)
    })

    // 居中显示
    chartInstance.dispatchAction({
      type: 'showTip',
      seriesIndex: 0,
      dataIndex: graphData.value.nodes.findIndex(n => n.id === matchedNode.id)
    })
  }
}

// 加载概念地图
const loadConceptMap = async () => {
  loading.value = true
  try {
    const response = await getConceptMap({
      course_id: rebuildForm.value.course_id,
      chapter_id: rebuildForm.value.chapter_id
    })

    graphData.value = {
      nodes: response.nodes || [],
      edges: response.edges || []
    }

    if (graphData.value.nodes.length > 0) {
      nextTick(() => {
        initChart()
      })
    }
  } catch (error) {
    console.error('加载概念地图失败:', error)
    ElMessage.error('加载概念地图失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// 校验并限制max_nodes值
const clampMaxNodes = () => {
  if (rebuildForm.value.max_nodes < 10) {
    rebuildForm.value.max_nodes = 10
  } else if (rebuildForm.value.max_nodes > 200) {
    rebuildForm.value.max_nodes = 200
  }
}

// 重建概念地图
const handleRebuild = async () => {
  // 校验max_nodes
  clampMaxNodes()

  rebuilding.value = true
  try {
    const response = await rebuildConceptMap(rebuildForm.value)

    // 显示详细的成功信息
    const nodesCount = response.nodes_count || 0
    const edgesCount = response.edges_count || 0
    ElMessage.success(`概念地图重建成功！生成了 ${nodesCount} 个节点和 ${edgesCount} 条边`)

    showRebuildDialog.value = false

    // 自动刷新地图
    await loadConceptMap()
  } catch (error) {
    console.error('重建概念地图失败:', error)
    ElMessage.error('重建概念地图失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    rebuilding.value = false
  }
}

// 生成示例数据
const handleSeedData = async () => {
  seeding.value = true
  try {
    const response = await seedSampleData()
    const inserted = response.inserted || 0
    ElMessage.success(`成功生成 ${inserted} 条示例数据！现在可以重建概念地图了`)

    // 提示用户重建概念地图
    setTimeout(() => {
      showRebuildDialog.value = true
    }, 500)
  } catch (error) {
    console.error('生成示例数据失败:', error)
    ElMessage.error('生成示例数据失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    seeding.value = false
  }
}

// 初始化图表
const initChart = () => {
  if (!chartRef.value) return

  // 销毁旧实例
  if (chartInstance) {
    chartInstance.dispose()
  }

  chartInstance = echarts.init(chartRef.value)

  // 转换数据格式
  const nodes = graphData.value.nodes.map(node => ({
    id: node.id,
    name: node.name,
    value: node.frequency,
    symbolSize: Math.max(20, Math.min(80, node.frequency * 2)), // 根据频率调整大小
    itemStyle: {
      color: getNodeColor(node.importance)
    },
    label: {
      show: true,
      fontSize: 12
    }
  }))

  const links = graphData.value.edges.map(edge => ({
    source: edge.source_id,
    target: edge.target_id,
    value: edge.cooccur_count,
    lineStyle: {
      width: Math.max(1, Math.min(5, edge.weight * 5)), // 根据权重调整粗细
      curveness: 0.2
    }
  }))

  const option = {
    title: {
      text: `概念地图 (${nodes.length}个概念)`,
      left: 'center',
      top: 10,
      textStyle: {
        fontSize: 16,
        fontWeight: 'normal'
      }
    },
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        if (params.dataType === 'node') {
          return `
            <strong>${params.data.name}</strong><br/>
            出现频率: ${params.data.value}
          `
        } else if (params.dataType === 'edge') {
          return `
            共现次数: ${params.data.value}
          `
        }
      }
    },
    series: [
      {
        type: 'graph',
        layout: 'force',
        data: nodes,
        links: links,
        roam: true,
        label: {
          show: true,
          position: 'right',
          formatter: '{b}'
        },
        force: {
          repulsion: 200,
          edgeLength: 100,
          gravity: 0.1
        },
        emphasis: {
          focus: 'adjacency',
          lineStyle: {
            width: 5
          }
        }
      }
    ]
  }

  chartInstance.setOption(option)

  // 监听节点点击事件
  chartInstance.on('click', (params) => {
    if (params.dataType === 'node') {
      handleNodeClick(params.data)
    }
  })

  // 响应式调整
  window.addEventListener('resize', () => {
    chartInstance?.resize()
  })
}

// 获取节点颜色
const getNodeColor = (importance) => {
  if (importance >= 0.8) return '#f56c6c' // 高重要性 - 红色
  if (importance >= 0.5) return '#409eff' // 中重要性 - 蓝色
  return '#67c23a' // 低重要性 - 绿色
}

// 处理节点点击
const handleNodeClick = async (nodeData) => {
  selectedNode.value = nodeData
  showNodeDetail.value = true
  nodeDetailLoading.value = true
  nodeDetail.value = null

  try {
    const response = await getNodeDetail(nodeData.id)
    nodeDetail.value = response
  } catch (error) {
    console.error('获取节点详情失败:', error)
    ElMessage.error('获取节点详情失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    nodeDetailLoading.value = false
  }
}
</script>

<style scoped>
.concept-map-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 30px;
  gap: 20px;
}

.header-left {
  flex: 1;
}

.header-actions {
  display: flex;
  gap: 12px;
  flex-shrink: 0;
}

.page-title {
  margin: 0 0 10px 0;
  font-size: 32px;
  font-weight: 600;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.page-subtitle {
  margin: 0;
  color: #909399;
  font-size: 16px;
}

.map-card {
  border-radius: 12px;
  overflow: hidden;
  min-height: 600px;
}

.map-card :deep(.el-card__body) {
  padding: 0;
  height: calc(100vh - 250px);
  min-height: 600px;
}

.loading-container,
.empty-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 60px 20px;
}

.loading-icon {
  font-size: 48px;
  color: #409eff;
  margin-bottom: 16px;
}

.loading-container p {
  color: #909399;
  font-size: 16px;
}

.chart-container {
  position: relative;
  width: 100%;
  height: 100%;
}

.echarts-graph {
  width: 100%;
  height: 100%;
}

.graph-legend {
  position: absolute;
  top: 60px;
  right: 20px;
  background: rgba(255, 255, 255, 0.95);
  padding: 15px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 13px;
  color: #606266;
}

.legend-item:last-child {
  margin-bottom: 0;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.detail-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  gap: 16px;
  color: #909399;
}

.node-detail-content {
  padding: 20px;
}

.detail-section {
  margin-bottom: 30px;
}

.detail-section:last-child {
  margin-bottom: 0;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.definition-text {
  padding: 15px;
  background-color: #f0f9ff;
  border-left: 4px solid #409eff;
  border-radius: 6px;
  line-height: 1.8;
  color: #606266;
}

.misconceptions-list,
.questions-list {
  margin: 0;
  padding-left: 24px;
}

.misconceptions-list li,
.questions-list li {
  margin-bottom: 12px;
  line-height: 1.6;
  color: #606266;
}

.misconceptions-list li:last-child,
.questions-list li:last-child {
  margin-bottom: 0;
}

.citations-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.citation-card {
  padding: 12px;
  background-color: #fff;
  border-radius: 6px;
  border-left: 3px solid #409eff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.citation-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.citation-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 20px;
  padding: 0 6px;
  background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  border-radius: 10px;
}

.citation-source {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
  flex: 1;
}

.citation-score {
  font-size: 12px;
  color: #67c23a;
  font-weight: 600;
  padding: 2px 8px;
  background-color: #f0f9ff;
  border-radius: 4px;
}

.citation-snippet {
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
  padding: 8px 10px;
  background-color: #fafafa;
  border-radius: 4px;
  border-left: 2px solid #e4e7ed;
  margin-bottom: 8px;
}

.citation-meta {
  font-size: 12px;
  color: #909399;
}

@media (max-width: 768px) {
  .page-title {
    font-size: 24px;
  }

  .map-card :deep(.el-card__body) {
    height: calc(100vh - 200px);
  }

  .graph-legend {
    top: 50px;
    right: 10px;
    padding: 10px;
  }
}
</style>
