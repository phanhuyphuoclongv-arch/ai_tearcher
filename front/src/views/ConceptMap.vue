<template>
  <div class="concept-map-container" :class="[`theme-${currentTheme}`]">
    <!-- 顶部工具栏 -->
    <header class="top-toolbar">
      <div class="toolbar-left">
        <h1 class="logo">
          <span class="logo-icon">🗺️</span>
          概念地图
        </h1>
        <el-divider direction="vertical" />
        <!-- 模式切换 -->
        <el-radio-group v-model="mapMode" size="small" class="mode-switch">
          <el-radio-button value="knowledge">
            <el-icon><Reading /></el-icon> 知识地图
          </el-radio-button>
          <el-radio-button value="workflow">
            <el-icon><Connection /></el-icon> 执行地图
          </el-radio-button>
        </el-radio-group>
      </div>

      <div class="toolbar-center">
        <!-- 搜索框 -->
        <div class="search-box">
          <el-input
            v-model="searchQuery"
            placeholder="搜索概念... ⌘K"
            clearable
            @keyup.enter="handleSearch"
            @clear="clearSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
      </div>

      <div class="toolbar-right">
        <!-- 布局切换 -->
        <el-dropdown @command="changeLayout" trigger="click">
          <el-button class="toolbar-btn">
            <el-icon><SetUp /></el-icon>
            <span>{{ layoutLabels[currentLayout] }}</span>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="dagre">
                <el-icon><Bottom /></el-icon> 层级布局
              </el-dropdown-item>
              <el-dropdown-item command="force">
                <el-icon><Share /></el-icon> 力导向
              </el-dropdown-item>
              <el-dropdown-item command="circular">
                <el-icon><Aim /></el-icon> 环形布局
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 生成按钮 -->
        <el-button type="primary" class="generate-btn" @click="showGenerateDialog = true">
          <el-icon><MagicStick /></el-icon>
          <span>AI生成</span>
        </el-button>

        <!-- 更多操作 -->
        <el-dropdown @command="handleAction" trigger="click">
          <el-button class="toolbar-btn">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="fitView">
                <el-icon><FullScreen /></el-icon> 适应视图
              </el-dropdown-item>
              <el-dropdown-item command="export">
                <el-icon><Download /></el-icon> 导出图片
              </el-dropdown-item>
              <el-dropdown-item command="clear" divided>
                <el-icon><Delete /></el-icon> 清空画布
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 主题切换 -->
        <el-dropdown @command="changeTheme" trigger="click">
          <el-button class="toolbar-btn">
            <el-icon><Sunny /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="light">☀️ 明亮</el-dropdown-item>
              <el-dropdown-item command="dark">🌙 暗黑</el-dropdown-item>
              <el-dropdown-item command="starry">🌌 星空</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </header>

    <!-- 主体区域 -->
    <div class="main-area">
      <!-- 左侧工具面板 -->
      <aside class="left-panel" :class="{ collapsed: leftPanelCollapsed }">
        <div class="panel-toggle" @click="leftPanelCollapsed = !leftPanelCollapsed">
          <el-icon><ArrowLeft v-if="!leftPanelCollapsed" /><ArrowRight v-else /></el-icon>
        </div>

        <div class="panel-content" v-show="!leftPanelCollapsed">
          <!-- 节点类型调色板 -->
          <div class="panel-section">
            <h3 class="section-title">节点类型</h3>
            <div class="node-palette">
              <div
                v-for="(config, type) in nodeTypes"
                :key="type"
                class="palette-item"
                :style="{ '--node-color': config.color }"
                draggable="true"
                @dragstart="onDragStart($event, type)"
              >
                <span class="palette-dot"></span>
                <span class="palette-label">{{ config.label }}</span>
              </div>
            </div>
          </div>

          <!-- 课程选择 -->
          <div class="panel-section">
            <h3 class="section-title">数据来源</h3>
            <el-select v-model="selectedCourse" placeholder="选择课程" clearable @change="loadFromCourse" style="width: 100%">
              <el-option v-for="course in courses" :key="course.id" :label="course.title || course.name" :value="course.id" />
            </el-select>
          </div>

          <!-- 过滤器 -->
          <div class="panel-section">
            <h3 class="section-title">显示过滤</h3>
            <div class="filter-tags">
              <el-check-tag
                v-for="(config, type) in nodeTypes"
                :key="type"
                :checked="!hiddenTypes.includes(type)"
                @change="toggleTypeFilter(type)"
                :style="{ '--tag-color': config.color }"
              >
                {{ config.label }}
              </el-check-tag>
            </div>
          </div>

          <!-- 快捷操作 -->
          <div class="panel-section">
            <h3 class="section-title">快捷操作</h3>
            <div class="quick-actions">
              <el-button size="small" @click="autoLayout">
                <el-icon><Refresh /></el-icon> 自动布局
              </el-button>
              <el-button size="small" @click="expandAll">
                <el-icon><FolderOpened /></el-icon> 展开全部
              </el-button>
              <el-button size="small" @click="collapseAll">
                <el-icon><Folder /></el-icon> 折叠全部
              </el-button>
            </div>
          </div>
        </div>
      </aside>

      <!-- 中间画布区域 -->
      <main class="canvas-area">
        <!-- Vue Flow 画布 -->
        <VueFlow
          ref="vueFlowRef"
          v-model:nodes="nodes"
          v-model:edges="edges"
          :default-viewport="{ zoom: 1, x: 0, y: 0 }"
          :min-zoom="0.1"
          :max-zoom="4"
          :snap-to-grid="true"
          :snap-grid="[15, 15]"
          :nodes-draggable="true"
          :nodes-connectable="true"
          :edges-updatable="true"
          fit-view-on-init
          @node-click="onNodeClick"
          @node-double-click="onNodeDoubleClick"
          @node-context-menu="onNodeContextMenu"
          @edge-click="onEdgeClick"
          @pane-click="onPaneClick"
          @drop="onDrop"
          @dragover="onDragOver"
          class="vue-flow-canvas"
        >
          <!-- 背景 -->
          <Background :variant="bgVariant" :gap="20" />

          <!-- 小地图 -->
          <MiniMap position="bottom-left" :pannable="true" :zoomable="true" />

          <!-- 控制器 -->
          <Controls position="bottom-right" />

          <!-- 自定义节点 -->
          <template #node-concept="nodeProps">
            <ConceptNode v-bind="nodeProps" @expand="expandNode" />
          </template>

          <template #node-agent="nodeProps">
            <AgentNode v-bind="nodeProps" />
          </template>
        </VueFlow>

        <!-- 加载状态 -->
        <div v-if="loading" class="loading-overlay">
          <div class="loading-spinner"></div>
          <span>{{ loadingText }}</span>
        </div>

        <!-- 空状态 -->
        <div v-if="!loading && nodes.length === 0" class="empty-state">
          <div class="empty-icon">🗺️</div>
          <h3>开始构建你的概念地图</h3>
          <p>选择课程加载数据，或使用AI生成</p>
          <div class="empty-actions">
            <el-button type="primary" @click="showGenerateDialog = true">
              <el-icon><MagicStick /></el-icon> AI生成
            </el-button>
            <el-button @click="addSampleData">
              <el-icon><Document /></el-icon> 加载示例
            </el-button>
          </div>
        </div>
      </main>

      <!-- 右侧详情面板 -->
      <aside class="right-panel" :class="{ open: selectedNode !== null }">
        <div class="panel-header">
          <div class="node-type-badge" v-if="selectedNode" :style="{ background: nodeTypes[selectedNode.data?.type]?.color || '#667eea' }">
            {{ nodeTypes[selectedNode.data?.type]?.label || '概念' }}
          </div>
          <h3 class="node-title">{{ selectedNode?.data?.label || '节点详情' }}</h3>
          <el-button class="close-btn" text @click="selectedNode = null">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>

        <div class="panel-body" v-if="selectedNode">
          <!-- 掌握度 -->
          <div class="detail-section">
            <h4>掌握度</h4>
            <div class="mastery-bar">
              <div class="mastery-fill" :style="{ width: (selectedNode.data?.mastery || 0) + '%' }"></div>
            </div>
            <div class="mastery-actions">
              <el-button size="small" @click="updateMastery(25)">初学</el-button>
              <el-button size="small" @click="updateMastery(50)">了解</el-button>
              <el-button size="small" @click="updateMastery(75)">熟悉</el-button>
              <el-button size="small" type="success" @click="updateMastery(100)">掌握</el-button>
            </div>
          </div>

          <!-- 描述 -->
          <div class="detail-section" v-if="selectedNode.data?.description">
            <h4>概念描述</h4>
            <p class="description-text">{{ selectedNode.data.description }}</p>
          </div>

          <!-- 引用来源 -->
          <div class="detail-section" v-if="selectedNode.data?.citations?.length">
            <h4>
              <el-icon><Link /></el-icon> 引用来源 ({{ selectedNode.data.citations.length }})
            </h4>
            <div class="citations-list">
              <div v-for="(cite, idx) in selectedNode.data.citations" :key="idx" class="citation-item">
                <span class="cite-badge">[{{ idx + 1 }}]</span>
                <span class="cite-text">{{ cite.snippet }}</span>
                <span class="cite-source">{{ cite.source }}</span>
              </div>
            </div>
          </div>

          <!-- 相关节点 -->
          <div class="detail-section">
            <h4>相关概念</h4>
            <div class="related-nodes">
              <div
                v-for="rel in relatedNodes"
                :key="rel.id"
                class="related-item"
                @click="focusNode(rel.id)"
              >
                <span class="rel-dot" :style="{ background: nodeTypes[rel.type]?.color }"></span>
                <span class="rel-name">{{ rel.label }}</span>
                <span class="rel-type">{{ rel.relation }}</span>
              </div>
              <div v-if="relatedNodes.length === 0" class="no-related">暂无相关概念</div>
            </div>
          </div>

          <!-- 学习操作 -->
          <div class="detail-section actions-section">
            <h4>学习操作</h4>
            <div class="action-buttons">
              <el-button type="primary" @click="startQuiz">
                <el-icon><EditPen /></el-icon> 出题练习
              </el-button>
              <el-button @click="startSocratic">
                <el-icon><ChatDotRound /></el-icon> 苏格拉底追问
              </el-button>
              <el-button @click="expandNode(selectedNode.id)">
                <el-icon><Plus /></el-icon> 扩展1-hop
              </el-button>
              <el-button @click="findPath">
                <el-icon><Guide /></el-icon> 学习路径
              </el-button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <!-- AI生成对话框 -->
    <el-dialog v-model="showGenerateDialog" title="AI生成概念地图" width="550px" class="generate-dialog">
      <el-tabs v-model="generateMode">
        <el-tab-pane label="从主题生成" name="topic">
          <el-form label-position="top">
            <el-form-item label="主题名称">
              <el-input v-model="generateTopic" placeholder="例如：机器学习、数据结构、微积分" />
            </el-form-item>
            <el-form-item label="生成深度">
              <el-slider v-model="generateDepth" :min="1" :max="4" :marks="{ 1: '精简', 2: '标准', 3: '详细', 4: '完整' }" />
            </el-form-item>
            <el-form-item label="最大节点数">
              <el-input-number v-model="generateMaxNodes" :min="10" :max="100" :step="10" />
            </el-form-item>
          </el-form>
        </el-tab-pane>
        <el-tab-pane label="从文本抽取" name="text">
          <el-form label-position="top">
            <el-form-item label="文本内容">
              <el-input v-model="generateText" type="textarea" :rows="6" placeholder="粘贴课程内容、笔记或文档..." />
            </el-form-item>
          </el-form>
        </el-tab-pane>
        <el-tab-pane label="从课程生成" name="course">
          <el-form label-position="top">
            <el-form-item label="选择课程">
              <el-select v-model="generateCourseId" placeholder="选择课程" style="width: 100%">
                <el-option v-for="c in courses" :key="c.id" :label="c.title || c.name" :value="c.id" />
              </el-select>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleGenerate" :loading="generating">
          <el-icon><MagicStick /></el-icon> 生成
        </el-button>
      </template>
    </el-dialog>

    <!-- 右键菜单 -->
    <div v-if="contextMenu.show" class="context-menu" :style="{ left: contextMenu.x + 'px', top: contextMenu.y + 'px' }">
      <div class="menu-item" @click="expandNode(contextMenu.nodeId)">
        <el-icon><Plus /></el-icon> 扩展节点
      </div>
      <div class="menu-item" @click="editNode(contextMenu.nodeId)">
        <el-icon><Edit /></el-icon> 编辑节点
      </div>
      <div class="menu-item" @click="deleteNode(contextMenu.nodeId)">
        <el-icon><Delete /></el-icon> 删除节点
      </div>
      <div class="menu-divider"></div>
      <div class="menu-item" @click="startQuizFromContext">
        <el-icon><EditPen /></el-icon> 出题练习
      </div>
      <div class="menu-item" @click="startSocraticFromContext">
        <el-icon><ChatDotRound /></el-icon> 追问学习
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { VueFlow, useVueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import {
  Reading, Connection, Search, SetUp, Bottom, Share, Aim, MagicStick,
  MoreFilled, FullScreen, Download, Delete, Sunny, ArrowLeft, ArrowRight,
  Refresh, FolderOpened, Folder, Close, Link, EditPen, ChatDotRound,
  Plus, Guide, Edit, Document
} from '@element-plus/icons-vue'
import {
  getCourses,
  getKnowledgeGraph,
  generateKnowledgeGraph,
  generateMindmap,
  expandKGEntity,
  graphRAGQuery,
  agentGenerateQuiz,
  startSocraticSession
} from '@/api'

// 自定义节点组件（内联定义）
const ConceptNode = {
  props: ['id', 'data'],
  emits: ['expand'],
  template: `
    <div class="concept-node" :style="{ '--node-color': data.color || '#667eea' }">
      <div class="node-mastery" v-if="data.mastery" :style="{ width: data.mastery + '%' }"></div>
      <div class="node-content">
        <span class="node-icon">{{ data.icon || '📚' }}</span>
        <span class="node-label">{{ data.label }}</span>
      </div>
      <div class="node-badges" v-if="data.badges?.length">
        <span v-for="b in data.badges" :key="b" class="badge">{{ b }}</span>
      </div>
    </div>
  `
}

const AgentNode = {
  props: ['id', 'data'],
  template: `
    <div class="agent-node" :class="data.status">
      <div class="agent-icon">{{ data.icon || '🤖' }}</div>
      <div class="agent-info">
        <span class="agent-name">{{ data.label }}</span>
        <span class="agent-status">{{ data.statusText || '' }}</span>
      </div>
    </div>
  `
}

// ==================== 状态定义 ====================
const vueFlowRef = ref(null)
const { fitView, addNodes, addEdges, removeNodes, getNodes, getEdges, setNodes, setEdges } = useVueFlow()

// 基础状态
const loading = ref(false)
const loadingText = ref('加载中...')
const generating = ref(false)

// 模式和主题
const mapMode = ref('knowledge') // knowledge | workflow
const currentTheme = ref('light')
const currentLayout = ref('dagre')
const bgVariant = ref('dots')

// 面板状态
const leftPanelCollapsed = ref(false)
const selectedNode = ref(null)
const relatedNodes = ref([])

// 搜索和过滤
const searchQuery = ref('')
const hiddenTypes = ref([])

// 数据
const nodes = ref([])
const edges = ref([])
const courses = ref([])
const selectedCourse = ref(null)

// 生成对话框
const showGenerateDialog = ref(false)
const generateMode = ref('topic')
const generateTopic = ref('')
const generateText = ref('')
const generateCourseId = ref(null)
const generateDepth = ref(2)
const generateMaxNodes = ref(30)

// 右键菜单
const contextMenu = ref({ show: false, x: 0, y: 0, nodeId: null })

// ==================== 常量配置 ====================
const nodeTypes = {
  concept: { label: '概念', color: '#667eea', icon: '📚' },
  term: { label: '术语', color: '#00d4ff', icon: '📖' },
  formula: { label: '公式', color: '#faad14', icon: '📐' },
  method: { label: '方法', color: '#eb2f96', icon: '🔧' },
  example: { label: '例题', color: '#722ed1', icon: '✏️' },
  tool: { label: '工具', color: '#13c2c2', icon: '🛠️' },
  application: { label: '应用', color: '#52c41a', icon: '🎯' },
  pitfall: { label: '易错点', color: '#f5222d', icon: '⚠️' }
}

const layoutLabels = {
  dagre: '层级布局',
  force: '力导向',
  circular: '环形布局'
}

// ==================== 生命周期 ====================
onMounted(async () => {
  await loadCourses()
  document.addEventListener('click', hideContextMenu)
})

onUnmounted(() => {
  document.removeEventListener('click', hideContextMenu)
})

// ==================== 数据加载 ====================
const loadCourses = async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('加载课程失败:', e)
  }
}

const loadFromCourse = async () => {
  if (!selectedCourse.value) return

  loading.value = true
  loadingText.value = '正在加载知识图谱...'

  try {
    const res = await getKnowledgeGraph(selectedCourse.value)
    const data = res.data || res
    transformToFlowData(data)
    ElMessage.success('知识图谱加载成功')
  } catch (e) {
    console.error('加载失败:', e)
    ElMessage.error('加载失败: ' + (e.message || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

// ==================== 数据转换 ====================
const transformToFlowData = (data) => {
  if (!data?.nodes) return

  // 转换节点
  const flowNodes = data.nodes.map((node, idx) => ({
    id: node.id || `node-${idx}`,
    type: 'concept',
    position: node.position || { x: (idx % 5) * 200, y: Math.floor(idx / 5) * 150 },
    data: {
      label: node.name || node.label,
      type: node.type || 'concept',
      color: nodeTypes[node.type]?.color || '#667eea',
      icon: nodeTypes[node.type]?.icon || '📚',
      description: node.description,
      mastery: node.mastery || 0,
      importance: node.importance || 5,
      citations: node.citations || []
    }
  }))

  // 转换边
  const flowEdges = (data.links || data.edges || []).map((edge, idx) => ({
    id: edge.id || `edge-${idx}`,
    source: edge.source,
    target: edge.target,
    label: edge.type || edge.label || '',
    type: 'smoothstep',
    animated: edge.type === 'prerequisite',
    style: { stroke: '#999', strokeWidth: 2 }
  }))

  nodes.value = flowNodes
  edges.value = flowEdges

  setTimeout(() => autoLayout(), 100)
}

// ==================== AI生成 ====================
const handleGenerate = async () => {
  if (generateMode.value === 'topic' && !generateTopic.value.trim()) {
    ElMessage.warning('请输入主题')
    return
  }
  if (generateMode.value === 'text' && !generateText.value.trim()) {
    ElMessage.warning('请输入文本内容')
    return
  }
  if (generateMode.value === 'course' && !generateCourseId.value) {
    ElMessage.warning('请选择课程')
    return
  }

  generating.value = true
  loading.value = true
  loadingText.value = 'AI正在生成概念地图...'

  try {
    let data = null

    if (generateMode.value === 'topic') {
      // 从主题生成 - 使用思维导图接口
      const res = await generateMindmap({
        topic: generateTopic.value,
        depth: generateDepth.value,
        domain: generateTopic.value
      })
      const mindmapData = res.data?.mindmap || res.mindmap
      if (mindmapData) {
        data = convertMindmapToGraphData(mindmapData)
      }
    } else if (generateMode.value === 'text') {
      // 从文本抽取
      const res = await generateKnowledgeGraph({
        text: generateText.value,
        domain: '通用知识',
        max_entities: generateMaxNodes.value
      })
      const graphRes = res.data?.graph || res.graph || res.data || res
      data = {
        nodes: graphRes.nodes || [],
        links: graphRes.links || graphRes.edges || []
      }
    } else if (generateMode.value === 'course') {
      // 从课程生成
      const res = await getKnowledgeGraph({ course_id: generateCourseId.value })
      data = {
        nodes: res.data?.nodes || res.nodes || [],
        links: res.data?.links || res.data?.edges || res.links || res.edges || []
      }
    }

    if (data && data.nodes && data.nodes.length > 0) {
      transformToFlowData(data)
      showGenerateDialog.value = false
      ElMessage.success('概念地图生成成功')
    } else {
      throw new Error('生成失败，未获取到有效数据')
    }
  } catch (e) {
    console.error('生成失败:', e)
    ElMessage.error('生成失败: ' + (e.response?.data?.detail || e.message || '请稍后重试'))
  } finally {
    generating.value = false
    loading.value = false
  }
}

// 将思维导图转换为图谱数据格式
const convertMindmapToGraphData = (mindmap, parentId = null, nodes = [], links = [], idCounter = { value: 0 }) => {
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
      label: '包含'
    })
  }

  if (mindmap.children && mindmap.children.length > 0) {
    mindmap.children.forEach(child => {
      convertMindmapToGraphData(child, nodeId, nodes, links, idCounter)
    })
  }

  return { nodes, links }
}

// ==================== 节点操作 ====================
const onNodeClick = ({ node }) => {
  selectedNode.value = node
  findRelatedNodes(node.id)
}

const onNodeDoubleClick = ({ node }) => {
  expandNode(node.id)
}

const onNodeContextMenu = ({ event, node }) => {
  event.preventDefault()
  contextMenu.value = {
    show: true,
    x: event.clientX,
    y: event.clientY,
    nodeId: node.id
  }
}

const onEdgeClick = ({ edge }) => {
  console.log('Edge clicked:', edge)
}

const onPaneClick = () => {
  selectedNode.value = null
  hideContextMenu()
}

const hideContextMenu = () => {
  contextMenu.value.show = false
}

const findRelatedNodes = (nodeId) => {
  const related = []
  edges.value.forEach(edge => {
    if (edge.source === nodeId) {
      const targetNode = nodes.value.find(n => n.id === edge.target)
      if (targetNode) {
        related.push({
          id: targetNode.id,
          label: targetNode.data.label,
          type: targetNode.data.type,
          relation: edge.label || '相关'
        })
      }
    } else if (edge.target === nodeId) {
      const sourceNode = nodes.value.find(n => n.id === edge.source)
      if (sourceNode) {
        related.push({
          id: sourceNode.id,
          label: sourceNode.data.label,
          type: sourceNode.data.type,
          relation: edge.label || '相关'
        })
      }
    }
  })
  relatedNodes.value = related
}

const focusNode = (nodeId) => {
  const node = nodes.value.find(n => n.id === nodeId)
  if (node) {
    selectedNode.value = node
    findRelatedNodes(nodeId)
  }
}

const expandNode = async (nodeId) => {
  const node = nodes.value.find(n => n.id === nodeId)
  if (!node) return

  loading.value = true
  loadingText.value = `正在扩展"${node.data.label}"的相关知识...`

  try {
    // 调用后端 GraphRAG 扩展接口
    const res = await expandKGEntity({
      entity_name: node.data.label,
      entity_type: node.data.type || 'concept',
      domain: selectedCourse.value ? '课程知识' : '通用知识'
    })

    const data = res.data || res
    if (data) {
      // 生成新节点位置（围绕当前节点）
      const baseX = node.position.x
      const baseY = node.position.y
      const relatedConcepts = data.related_concepts || []
      const keyPoints = data.key_points || []

      // 合并相关概念和要点
      const newItems = [...relatedConcepts, ...keyPoints.slice(0, 3)]
      const angleStep = (2 * Math.PI) / Math.max(newItems.length, 1)
      const radius = 180

      const newNodes = []
      const newEdges = []

      newItems.forEach((item, idx) => {
        const newId = `${nodeId}-exp-${idx}-${Date.now()}`
        const angle = angleStep * idx - Math.PI / 2
        const x = baseX + radius * Math.cos(angle)
        const y = baseY + radius * Math.sin(angle)

        // 判断类型
        const isKeyPoint = idx >= relatedConcepts.length
        const itemType = isKeyPoint ? 'term' : 'concept'

        newNodes.push({
          id: newId,
          type: 'concept',
          position: { x, y },
          data: {
            label: typeof item === 'string' ? item : item.name || item,
            type: itemType,
            color: nodeTypes[itemType]?.color || '#667eea',
            icon: nodeTypes[itemType]?.icon || '📚',
            mastery: 0,
            description: data.definition || '',
            expanded: true
          }
        })

        newEdges.push({
          id: `edge-${nodeId}-${newId}`,
          source: nodeId,
          target: newId,
          label: isKeyPoint ? '要点' : '相关',
          type: 'smoothstep',
          animated: true,
          style: { stroke: nodeTypes[itemType]?.color || '#999', strokeWidth: 2 }
        })
      })

      // 添加新节点和边
      nodes.value = [...nodes.value, ...newNodes]
      edges.value = [...edges.value, ...newEdges]

      // 更新原节点标记为已扩展
      node.data.expanded = true

      ElMessage.success(`已扩展 ${newNodes.length} 个相关概念`)

      // 自动调整视图
      setTimeout(() => fitView?.({ padding: 0.2 }), 200)
    }
  } catch (e) {
    console.error('节点扩展失败:', e)
    ElMessage.error('扩展失败: ' + (e.message || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

const editNode = (nodeId) => {
  ElMessage.info('节点编辑功能开发中...')
  hideContextMenu()
}

const deleteNode = (nodeId) => {
  nodes.value = nodes.value.filter(n => n.id !== nodeId)
  edges.value = edges.value.filter(e => e.source !== nodeId && e.target !== nodeId)
  if (selectedNode.value?.id === nodeId) {
    selectedNode.value = null
  }
  hideContextMenu()
  ElMessage.success('节点已删除')
}

// ==================== 掌握度 ====================
const updateMastery = (value) => {
  if (!selectedNode.value) return
  const node = nodes.value.find(n => n.id === selectedNode.value.id)
  if (node) {
    node.data.mastery = value
    selectedNode.value = { ...node }
  }
}

// ==================== 学习操作 ====================
const startQuiz = async () => {
  if (!selectedNode.value) return

  loading.value = true
  loadingText.value = `正在为"${selectedNode.value.data.label}"生成练习题...`

  try {
    const res = await agentGenerateQuiz({
      topic: selectedNode.value.data.label,
      difficulty: 'medium',
      count: 3,
      question_types: ['choice', 'fill_blank']
    })

    const data = res.data || res
    if (data && data.questions) {
      ElMessage.success({
        message: `已生成 ${data.questions.length} 道练习题，请前往练习中心查看`,
        duration: 3000
      })
      // 可以跳转到练习页面或打开对话框显示题目
    } else {
      ElMessage.info('练习题生成中，请稍后查看')
    }
  } catch (e) {
    console.error('生成练习题失败:', e)
    ElMessage.error('生成失败: ' + (e.message || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

const startSocratic = async () => {
  if (!selectedNode.value) return

  loading.value = true
  loadingText.value = `正在开始"${selectedNode.value.data.label}"的苏格拉底追问...`

  try {
    const res = await startSocraticSession({
      topic: selectedNode.value.data.label,
      context: selectedNode.value.data.description || '',
      difficulty: 'medium'
    })

    const data = res.data || res
    if (data && data.session_id) {
      ElMessage.success({
        message: '苏格拉底追问已开始，请前往学习中心继续',
        duration: 3000
      })
      // 可以跳转到苏格拉底学习页面
    }
  } catch (e) {
    console.error('开始苏格拉底追问失败:', e)
    ElMessage.error('启动失败: ' + (e.message || '请稍后重试'))
  } finally {
    loading.value = false
  }
}

const startQuizFromContext = () => {
  const node = nodes.value.find(n => n.id === contextMenu.value.nodeId)
  if (node) {
    ElMessage.info(`即将为"${node.data.label}"生成练习题...`)
  }
  hideContextMenu()
}

const startSocraticFromContext = () => {
  const node = nodes.value.find(n => n.id === contextMenu.value.nodeId)
  if (node) {
    ElMessage.info(`即将开始"${node.data.label}"的苏格拉底追问...`)
  }
  hideContextMenu()
}

const findPath = async () => {
  if (!selectedNode.value) return

  loading.value = true
  loadingText.value = '正在计算学习路径...'

  try {
    // 找到所有与当前节点相关的前置节点
    const targetId = selectedNode.value.id
    const prerequisites = []
    const visited = new Set()

    // BFS 查找前置节点
    const findPrerequisites = (nodeId, depth = 0) => {
      if (depth > 5 || visited.has(nodeId)) return
      visited.add(nodeId)

      edges.value.forEach(edge => {
        // 找到指向当前节点的边（前置关系）
        if (edge.target === nodeId) {
          const sourceNode = nodes.value.find(n => n.id === edge.source)
          if (sourceNode && !prerequisites.find(p => p.id === sourceNode.id)) {
            prerequisites.push({
              ...sourceNode,
              depth,
              relation: edge.label || '前置'
            })
            findPrerequisites(edge.source, depth + 1)
          }
        }
      })
    }

    findPrerequisites(targetId)

    if (prerequisites.length === 0) {
      ElMessage.info('该节点没有前置知识依赖')
      loading.value = false
      return
    }

    // 按深度排序（深度大的先学）
    prerequisites.sort((a, b) => b.depth - a.depth)

    // 高亮学习路径
    highlightPath([...prerequisites.map(p => p.id), targetId])

    // 显示学习路径
    const pathNames = prerequisites.map(p => p.data.label).join(' → ')
    ElMessage.success({
      message: `学习路径: ${pathNames} → ${selectedNode.value.data.label}`,
      duration: 5000
    })

  } catch (e) {
    console.error('计算学习路径失败:', e)
    ElMessage.error('计算失败')
  } finally {
    loading.value = false
  }
}

// 高亮路径
const highlightPath = (nodeIds) => {
  // 重置所有节点和边的样式
  nodes.value = nodes.value.map(node => ({
    ...node,
    style: nodeIds.includes(node.id)
      ? { opacity: 1, filter: 'drop-shadow(0 0 8px #667eea)' }
      : { opacity: 0.3 }
  }))

  edges.value = edges.value.map(edge => {
    const isInPath = nodeIds.includes(edge.source) && nodeIds.includes(edge.target)
    return {
      ...edge,
      animated: isInPath,
      style: {
        ...edge.style,
        stroke: isInPath ? '#667eea' : '#ccc',
        strokeWidth: isInPath ? 3 : 1,
        opacity: isInPath ? 1 : 0.3
      }
    }
  })

  // 3秒后恢复
  setTimeout(() => {
    resetHighlight()
  }, 5000)
}

// 重置高亮
const resetHighlight = () => {
  nodes.value = nodes.value.map(node => ({
    ...node,
    style: { opacity: 1, filter: 'none' }
  }))

  edges.value = edges.value.map(edge => ({
    ...edge,
    animated: edge.label === 'prerequisite',
    style: { ...edge.style, stroke: '#999', strokeWidth: 2, opacity: 1 }
  }))
}

// ==================== 布局和主题 ====================
const changeLayout = (layout) => {
  currentLayout.value = layout
  autoLayout()
}

const changeTheme = (theme) => {
  currentTheme.value = theme
  bgVariant.value = theme === 'dark' || theme === 'starry' ? 'dots' : 'lines'
}

const autoLayout = () => {
  if (nodes.value.length === 0) return

  // 简单的层级布局
  const nodeCount = nodes.value.length
  const cols = Math.ceil(Math.sqrt(nodeCount))
  const spacing = { x: 250, y: 150 }

  nodes.value = nodes.value.map((node, idx) => ({
    ...node,
    position: {
      x: (idx % cols) * spacing.x + 100,
      y: Math.floor(idx / cols) * spacing.y + 100
    }
  }))

  setTimeout(() => fitView?.({ padding: 0.2 }), 100)
}

// ==================== 搜索 ====================
const handleSearch = () => {
  if (!searchQuery.value.trim()) return

  const keyword = searchQuery.value.toLowerCase()
  const found = nodes.value.find(n =>
    n.data.label.toLowerCase().includes(keyword)
  )

  if (found) {
    selectedNode.value = found
    findRelatedNodes(found.id)
    ElMessage.success(`找到: ${found.data.label}`)
  } else {
    ElMessage.warning('未找到匹配的概念')
  }
}

const clearSearch = () => {
  searchQuery.value = ''
}

// ==================== 过滤 ====================
const toggleTypeFilter = (type) => {
  const idx = hiddenTypes.value.indexOf(type)
  if (idx >= 0) {
    hiddenTypes.value.splice(idx, 1)
  } else {
    hiddenTypes.value.push(type)
  }
}

// ==================== 拖拽 ====================
const onDragStart = (event, type) => {
  event.dataTransfer.setData('nodeType', type)
  event.dataTransfer.effectAllowed = 'move'
}

const onDragOver = (event) => {
  event.preventDefault()
  event.dataTransfer.dropEffect = 'move'
}

const onDrop = (event) => {
  const type = event.dataTransfer.getData('nodeType')
  if (!type) return

  const bounds = event.target.getBoundingClientRect()
  const position = {
    x: event.clientX - bounds.left,
    y: event.clientY - bounds.top
  }

  const newNode = {
    id: `node-${Date.now()}`,
    type: 'concept',
    position,
    data: {
      label: `新${nodeTypes[type]?.label || '概念'}`,
      type,
      color: nodeTypes[type]?.color || '#667eea',
      icon: nodeTypes[type]?.icon || '📚',
      mastery: 0
    }
  }

  nodes.value.push(newNode)
}

// ==================== 操作处理 ====================
const handleAction = (action) => {
  switch (action) {
    case 'fitView':
      fitView?.({ padding: 0.2 })
      break
    case 'export':
      ElMessage.info('导出功能开发中...')
      break
    case 'clear':
      nodes.value = []
      edges.value = []
      selectedNode.value = null
      ElMessage.success('画布已清空')
      break
  }
}

const expandAll = () => {
  ElMessage.info('展开全部功能开发中...')
}

const collapseAll = () => {
  ElMessage.info('折叠全部功能开发中...')
}

// ==================== 示例数据 ====================
const addSampleData = () => {
  const sampleNodes = [
    { id: 'n1', type: 'concept', position: { x: 400, y: 50 }, data: { label: '机器学习', type: 'concept', color: '#667eea', icon: '📚', mastery: 80, description: '机器学习是人工智能的一个分支' } },
    { id: 'n2', type: 'concept', position: { x: 200, y: 200 }, data: { label: '监督学习', type: 'concept', color: '#667eea', icon: '📚', mastery: 60 } },
    { id: 'n3', type: 'concept', position: { x: 400, y: 200 }, data: { label: '无监督学习', type: 'concept', color: '#667eea', icon: '📚', mastery: 40 } },
    { id: 'n4', type: 'concept', position: { x: 600, y: 200 }, data: { label: '强化学习', type: 'concept', color: '#667eea', icon: '📚', mastery: 20 } },
    { id: 'n5', type: 'concept', position: { x: 100, y: 350 }, data: { label: '线性回归', type: 'method', color: '#eb2f96', icon: '🔧', mastery: 90 } },
    { id: 'n6', type: 'concept', position: { x: 300, y: 350 }, data: { label: '决策树', type: 'method', color: '#eb2f96', icon: '🔧', mastery: 70 } },
    { id: 'n7', type: 'concept', position: { x: 400, y: 350 }, data: { label: 'K-Means', type: 'method', color: '#eb2f96', icon: '🔧', mastery: 50 } },
    { id: 'n8', type: 'concept', position: { x: 600, y: 350 }, data: { label: 'Q-Learning', type: 'method', color: '#eb2f96', icon: '🔧', mastery: 30 } },
    { id: 'n9', type: 'concept', position: { x: 200, y: 500 }, data: { label: '损失函数', type: 'formula', color: '#faad14', icon: '📐', mastery: 85 } },
    { id: 'n10', type: 'concept', position: { x: 500, y: 500 }, data: { label: '过拟合', type: 'pitfall', color: '#f5222d', icon: '⚠️', mastery: 75 } }
  ]

  const sampleEdges = [
    { id: 'e1', source: 'n1', target: 'n2', label: '包含', type: 'smoothstep' },
    { id: 'e2', source: 'n1', target: 'n3', label: '包含', type: 'smoothstep' },
    { id: 'e3', source: 'n1', target: 'n4', label: '包含', type: 'smoothstep' },
    { id: 'e4', source: 'n2', target: 'n5', label: '方法', type: 'smoothstep' },
    { id: 'e5', source: 'n2', target: 'n6', label: '方法', type: 'smoothstep' },
    { id: 'e6', source: 'n3', target: 'n7', label: '方法', type: 'smoothstep' },
    { id: 'e7', source: 'n4', target: 'n8', label: '方法', type: 'smoothstep' },
    { id: 'e8', source: 'n5', target: 'n9', label: '使用', type: 'smoothstep', animated: true },
    { id: 'e9', source: 'n6', target: 'n10', label: '易发生', type: 'smoothstep', style: { stroke: '#f5222d' } }
  ]

  nodes.value = sampleNodes
  edges.value = sampleEdges
  ElMessage.success('示例数据已加载')
}
</script>

<style scoped>
/* ==================== 容器和主题 ==================== */
.concept-map-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f5f7fa;
  overflow: hidden;
}

.concept-map-container.theme-dark {
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
}

.concept-map-container.theme-starry {
  background: linear-gradient(135deg, #0c1445 0%, #1a0a2e 50%, #16213e 100%);
}

/* ==================== 顶部工具栏 ==================== */
.top-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.3);
  z-index: 100;
}

.theme-dark .top-toolbar,
.theme-starry .top-toolbar {
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.toolbar-left, .toolbar-center, .toolbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
}

.logo-icon {
  font-size: 24px;
}

/* 模式切换 */
.mode-switch :deep(.el-radio-button__inner) {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.3);
  color: rgba(255, 255, 255, 0.9);
}

.mode-switch :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.5);
  color: #fff;
  box-shadow: none;
}

/* 搜索框 */
.search-box {
  width: 240px;
}

.search-box :deep(.el-input__wrapper) {
  background: rgba(255, 255, 255, 0.15);
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: none;
  border-radius: 20px;
}

.search-box :deep(.el-input__inner) {
  color: #fff;
}

.search-box :deep(.el-input__inner::placeholder) {
  color: rgba(255, 255, 255, 0.6);
}

.search-box :deep(.el-input__prefix) {
  color: rgba(255, 255, 255, 0.7);
}

/* 工具栏按钮 */
.toolbar-btn {
  background: rgba(255, 255, 255, 0.15) !important;
  border: 1px solid rgba(255, 255, 255, 0.2) !important;
  color: #fff !important;
}

.toolbar-btn:hover {
  background: rgba(255, 255, 255, 0.25) !important;
}

.generate-btn {
  background: linear-gradient(135deg, #00d4ff 0%, #a855f7 100%) !important;
  border: none !important;
}

.generate-btn:hover {
  opacity: 0.9;
}

/* ==================== 主体区域 ==================== */
.main-area {
  display: flex;
  flex: 1;
  overflow: hidden;
  position: relative;
}

/* ==================== 左侧面板 ==================== */
.left-panel {
  width: 240px;
  background: #fff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  transition: width 0.3s ease;
  position: relative;
  z-index: 10;
}

.left-panel.collapsed {
  width: 0;
  overflow: hidden;
}

.theme-dark .left-panel,
.theme-starry .left-panel {
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(10px);
  border-color: rgba(255, 255, 255, 0.1);
}

.panel-toggle {
  position: absolute;
  right: -12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 48px;
  background: #667eea;
  border-radius: 0 8px 8px 0;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #fff;
  z-index: 20;
  transition: background 0.2s;
}

.panel-toggle:hover {
  background: #764ba2;
}

.panel-content {
  padding: 16px;
  overflow-y: auto;
  flex: 1;
}

.panel-section {
  margin-bottom: 20px;
}

.section-title {
  margin: 0 0 12px;
  font-size: 12px;
  font-weight: 600;
  color: #909399;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.theme-dark .section-title,
.theme-starry .section-title {
  color: rgba(255, 255, 255, 0.6);
}

/* 节点调色板 */
.node-palette {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.palette-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: grab;
  transition: all 0.2s;
  border: 2px solid transparent;
}

.palette-item:hover {
  background: #e8f4ff;
  border-color: var(--node-color);
  transform: translateX(4px);
}

.theme-dark .palette-item,
.theme-starry .palette-item {
  background: rgba(255, 255, 255, 0.1);
}

.theme-dark .palette-item:hover,
.theme-starry .palette-item:hover {
  background: rgba(255, 255, 255, 0.2);
}

.palette-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--node-color);
  box-shadow: 0 0 8px var(--node-color);
}

.palette-label {
  font-size: 13px;
  color: #303133;
}

.theme-dark .palette-label,
.theme-starry .palette-label {
  color: #fff;
}

/* 过滤标签 */
.filter-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.filter-tags :deep(.el-check-tag) {
  border-radius: 12px;
  font-size: 12px;
}

/* 快捷操作 */
.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-actions .el-button {
  justify-content: flex-start;
}

/* ==================== 画布区域 ==================== */
.canvas-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.vue-flow-canvas {
  width: 100%;
  height: 100%;
}

/* Vue Flow 自定义样式 */
.vue-flow-canvas :deep(.vue-flow__node) {
  cursor: pointer;
}

.vue-flow-canvas :deep(.vue-flow__edge-path) {
  stroke-width: 2;
}

.vue-flow-canvas :deep(.vue-flow__minimap) {
  background: rgba(255, 255, 255, 0.9);
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.theme-dark .vue-flow-canvas :deep(.vue-flow__minimap),
.theme-starry .vue-flow-canvas :deep(.vue-flow__minimap) {
  background: rgba(0, 0, 0, 0.6);
}

.vue-flow-canvas :deep(.vue-flow__controls) {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  border-radius: 8px;
  overflow: hidden;
}

.vue-flow-canvas :deep(.vue-flow__controls-button) {
  background: #fff;
  border: none;
  width: 32px;
  height: 32px;
}

.vue-flow-canvas :deep(.vue-flow__controls-button:hover) {
  background: #f5f7fa;
}

.theme-dark .vue-flow-canvas :deep(.vue-flow__controls-button),
.theme-starry .vue-flow-canvas :deep(.vue-flow__controls-button) {
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
}

/* 加载状态 */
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
  z-index: 50;
  gap: 16px;
}

.theme-dark .loading-overlay,
.theme-starry .loading-overlay {
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
}

.loading-spinner {
  width: 48px;
  height: 48px;
  border: 3px solid #e4e7ed;
  border-top-color: #667eea;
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
  color: #909399;
}

.theme-dark .empty-state,
.theme-starry .empty-state {
  color: rgba(255, 255, 255, 0.7);
}

.empty-icon {
  font-size: 72px;
  margin-bottom: 16px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-12px); }
}

.empty-state h3 {
  margin: 0 0 8px;
  font-size: 20px;
  color: #303133;
}

.theme-dark .empty-state h3,
.theme-starry .empty-state h3 {
  color: #fff;
}

.empty-state p {
  margin: 0 0 20px;
  font-size: 14px;
}

.empty-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
}

/* ==================== 右侧详情面板 ==================== */
.right-panel {
  width: 0;
  background: #fff;
  border-left: 1px solid #e4e7ed;
  overflow: hidden;
  transition: width 0.3s ease;
  display: flex;
  flex-direction: column;
}

.right-panel.open {
  width: 320px;
}

.theme-dark .right-panel,
.theme-starry .right-panel {
  background: rgba(0, 0, 0, 0.5);
  backdrop-filter: blur(15px);
  border-color: rgba(255, 255, 255, 0.1);
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.node-type-badge {
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 600;
}

.node-title {
  flex: 1;
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.close-btn {
  color: rgba(255, 255, 255, 0.8) !important;
}

.close-btn:hover {
  color: #fff !important;
}

.panel-body {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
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
  color: #909399;
  text-transform: uppercase;
  letter-spacing: 1px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.theme-dark .detail-section h4,
.theme-starry .detail-section h4 {
  color: rgba(255, 255, 255, 0.6);
}

/* 掌握度条 */
.mastery-bar {
  height: 8px;
  background: #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
  margin-bottom: 10px;
}

.theme-dark .mastery-bar,
.theme-starry .mastery-bar {
  background: rgba(255, 255, 255, 0.2);
}

.mastery-fill {
  height: 100%;
  background: linear-gradient(90deg, #f5222d 0%, #faad14 50%, #52c41a 100%);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.mastery-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.mastery-actions .el-button {
  flex: 1;
  min-width: 60px;
}

/* 描述文本 */
.description-text {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
}

.theme-dark .description-text,
.theme-starry .description-text {
  color: rgba(255, 255, 255, 0.85);
}

/* 引用来源 */
.citations-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.citation-item {
  padding: 10px;
  background: #f5f7fa;
  border-radius: 8px;
  border-left: 3px solid #667eea;
}

.theme-dark .citation-item,
.theme-starry .citation-item {
  background: rgba(255, 255, 255, 0.1);
}

.cite-badge {
  display: inline-block;
  padding: 2px 6px;
  background: #667eea;
  color: #fff;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 600;
  margin-right: 8px;
}

.cite-text {
  font-size: 12px;
  color: #606266;
  display: block;
  margin-top: 6px;
  line-height: 1.5;
}

.theme-dark .cite-text,
.theme-starry .cite-text {
  color: rgba(255, 255, 255, 0.8);
}

.cite-source {
  font-size: 11px;
  color: #909399;
  display: block;
  margin-top: 4px;
}

/* 相关节点 */
.related-nodes {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.related-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.related-item:hover {
  background: #e8f4ff;
  transform: translateX(4px);
}

.theme-dark .related-item,
.theme-starry .related-item {
  background: rgba(255, 255, 255, 0.1);
}

.theme-dark .related-item:hover,
.theme-starry .related-item:hover {
  background: rgba(255, 255, 255, 0.2);
}

.rel-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.rel-name {
  flex: 1;
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.theme-dark .rel-name,
.theme-starry .rel-name {
  color: #fff;
}

.rel-type {
  font-size: 11px;
  color: #909399;
  padding: 2px 8px;
  background: rgba(0, 0, 0, 0.05);
  border-radius: 10px;
}

.theme-dark .rel-type,
.theme-starry .rel-type {
  background: rgba(255, 255, 255, 0.15);
  color: rgba(255, 255, 255, 0.7);
}

.no-related {
  text-align: center;
  color: #909399;
  font-size: 13px;
  padding: 16px;
}

/* 学习操作按钮 */
.actions-section {
  background: #f5f7fa;
  margin: 0 -16px -16px;
  padding: 16px;
  border-top: 1px solid #e4e7ed;
}

.theme-dark .actions-section,
.theme-starry .actions-section {
  background: rgba(0, 0, 0, 0.2);
  border-color: rgba(255, 255, 255, 0.1);
}

.action-buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.action-buttons .el-button {
  margin: 0;
}

/* ==================== 右键菜单 ==================== */
.context-menu {
  position: fixed;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  padding: 6px 0;
  min-width: 160px;
  z-index: 1000;
}

.theme-dark .context-menu,
.theme-starry .context-menu {
  background: rgba(30, 30, 50, 0.95);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  cursor: pointer;
  font-size: 13px;
  color: #303133;
  transition: background 0.2s;
}

.menu-item:hover {
  background: #f5f7fa;
}

.theme-dark .menu-item,
.theme-starry .menu-item {
  color: #fff;
}

.theme-dark .menu-item:hover,
.theme-starry .menu-item:hover {
  background: rgba(255, 255, 255, 0.1);
}

.menu-divider {
  height: 1px;
  background: #e4e7ed;
  margin: 6px 0;
}

.theme-dark .menu-divider,
.theme-starry .menu-divider {
  background: rgba(255, 255, 255, 0.1);
}

/* ==================== 生成对话框 ==================== */
.generate-dialog :deep(.el-dialog) {
  border-radius: 16px;
  overflow: hidden;
}

.generate-dialog :deep(.el-dialog__header) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 16px 20px;
  margin: 0;
}

.generate-dialog :deep(.el-dialog__title) {
  color: #fff;
  font-weight: 600;
}

.generate-dialog :deep(.el-dialog__headerbtn .el-dialog__close) {
  color: #fff;
}

.generate-dialog :deep(.el-dialog__body) {
  padding: 20px;
}

.generate-dialog :deep(.el-tabs__item) {
  font-size: 14px;
}

.generate-dialog :deep(.el-form-item__label) {
  font-weight: 500;
}

/* ==================== 自定义节点样式 ==================== */
.concept-node {
  position: relative;
  padding: 12px 16px;
  background: #fff;
  border-radius: 12px;
  border: 2px solid var(--node-color, #667eea);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  min-width: 120px;
  max-width: 200px;
  transition: all 0.2s;
}

.concept-node:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
}

.theme-dark .concept-node,
.theme-starry .concept-node {
  background: rgba(30, 30, 50, 0.9);
  box-shadow: 0 0 20px var(--node-color, #667eea);
}

.node-mastery {
  position: absolute;
  top: 0;
  left: 0;
  height: 4px;
  background: linear-gradient(90deg, #f5222d 0%, #faad14 50%, #52c41a 100%);
  border-radius: 12px 12px 0 0;
}

.node-content {
  display: flex;
  align-items: center;
  gap: 8px;
}

.node-icon {
  font-size: 18px;
}

.node-label {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.theme-dark .node-label,
.theme-starry .node-label {
  color: #fff;
}

.node-badges {
  display: flex;
  gap: 4px;
  margin-top: 6px;
}

.node-badges .badge {
  padding: 2px 6px;
  background: var(--node-color, #667eea);
  color: #fff;
  border-radius: 8px;
  font-size: 10px;
}

/* Agent节点样式 */
.agent-node {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 16px;
  color: #fff;
  min-width: 140px;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.agent-node.running {
  animation: pulse 2s ease-in-out infinite;
}

.agent-node.completed {
  background: linear-gradient(135deg, #52c41a 0%, #389e0d 100%);
  box-shadow: 0 4px 15px rgba(82, 196, 26, 0.4);
}

.agent-node.error {
  background: linear-gradient(135deg, #f5222d 0%, #cf1322 100%);
  box-shadow: 0 4px 15px rgba(245, 34, 45, 0.4);
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.agent-icon {
  font-size: 24px;
}

.agent-info {
  display: flex;
  flex-direction: column;
}

.agent-name {
  font-size: 14px;
  font-weight: 600;
}

.agent-status {
  font-size: 11px;
  opacity: 0.8;
}

/* ==================== 响应式 ==================== */
@media (max-width: 1200px) {
  .right-panel.open {
    width: 280px;
  }
}

@media (max-width: 992px) {
  .toolbar-center {
    display: none;
  }

  .left-panel {
    width: 200px;
  }

  .right-panel.open {
    position: absolute;
    right: 0;
    top: 0;
    bottom: 0;
    width: 300px;
    z-index: 100;
  }
}

@media (max-width: 768px) {
  .left-panel {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    z-index: 100;
  }

  .left-panel.collapsed {
    width: 0;
  }

  .search-box {
    width: 180px;
  }
}

/* ==================== 分隔线 ==================== */
:deep(.el-divider--vertical) {
  border-color: rgba(255, 255, 255, 0.3);
}

/* ==================== 下拉菜单 ==================== */
:deep(.el-dropdown-menu) {
  border-radius: 8px;
}

:deep(.el-dropdown-menu__item) {
  padding: 8px 16px;
}

:deep(.el-dropdown-menu__item .el-icon) {
  margin-right: 8px;
}
</style>
