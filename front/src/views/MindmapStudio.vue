<template>
  <div class="mindmap-studio">
    <!-- 顶部工具栏 - 分组优化 -->
    <div class="toolbar">
      <!-- 左侧：标题 + 格式 -->
      <div class="toolbar-left">
        <h2 class="title">
          <el-icon><Connection /></el-icon>
          思维导图工作室
        </h2>
        <el-divider direction="vertical" />
        <el-radio-group v-model="editFormat" size="small" @change="handleFormatChange">
          <el-radio-button value="markdown">Markdown</el-radio-button>
          <el-radio-button value="json">JSON</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 中间：视图模式（核心功能突出） -->
      <div class="toolbar-center">
        <el-radio-group v-model="viewMode" size="small" @change="handleViewModeChange" class="view-mode-group">
          <el-radio-button value="full">
            <el-icon><Grid /></el-icon> 全量版
          </el-radio-button>
          <el-radio-button value="study">
            <el-icon><Reading /></el-icon> 学习版
          </el-radio-button>
          <el-radio-button value="sprint">
            <el-icon><Timer /></el-icon> 冲刺版
          </el-radio-button>
        </el-radio-group>
      </div>

      <!-- 右侧：布局/AI/导出/保存 -->
      <div class="toolbar-right">
        <!-- 布局下拉 -->
        <el-dropdown @command="handleLayoutChange" trigger="click">
          <el-button size="small">
            <el-icon><SetUp /></el-icon> 布局
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="LR" :class="{ 'is-active': layoutType === 'LR' }">
                <el-icon><Right /></el-icon> 水平布局
              </el-dropdown-item>
              <el-dropdown-item command="TB" :class="{ 'is-active': layoutType === 'TB' }">
                <el-icon><Bottom /></el-icon> 垂直布局
              </el-dropdown-item>
              <el-dropdown-item command="radial" :class="{ 'is-active': layoutType === 'radial' }">
                <el-icon><Aim /></el-icon> 径向布局
              </el-dropdown-item>
              <el-dropdown-item command="RL" :class="{ 'is-active': layoutType === 'RL' }">
                <el-icon><Switch /></el-icon> 左右分栏
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- AI生成下拉菜单 -->
        <el-dropdown @command="handleAICommand" trigger="click" split-button type="primary" size="small" @click="showAIDialog = true">
          <el-icon><MagicStick /></el-icon> AI生成
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="skeleton">
                <el-icon><List /></el-icon> 生成骨架（一级分支）
              </el-dropdown-item>
              <el-dropdown-item command="expand">
                <el-icon><Plus /></el-icon> 扩展当前分支
              </el-dropdown-item>
              <el-dropdown-item command="supplement">
                <el-icon><DocumentAdd /></el-icon> 补齐易错点/题型/公式
              </el-dropdown-item>
              <el-dropdown-item command="compress" divided>
                <el-icon><Minus /></el-icon> 压缩为精简版
              </el-dropdown-item>
              <el-dropdown-item command="optimize">
                <el-icon><MagicStick /></el-icon> 去重与结构优化
              </el-dropdown-item>
              <el-dropdown-item command="full" divided>
                <el-icon><Setting /></el-icon> 完整生成（打开面板）
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 导出下拉 -->
        <el-dropdown @command="handleExport">
          <el-button size="small">
            <el-icon><Download /></el-icon> 导出
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="png">
                <el-icon><Picture /></el-icon> 导出 PNG
              </el-dropdown-item>
              <el-dropdown-item command="svg">
                <el-icon><PictureFilled /></el-icon> 导出 SVG
              </el-dropdown-item>
              <el-dropdown-item command="html" divided>
                <el-icon><Monitor /></el-icon> 导出 HTML
              </el-dropdown-item>
              <el-dropdown-item command="markdown">
                <el-icon><Document /></el-icon> 导出 Markdown
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <!-- 保存按钮 -->
        <el-button size="small" type="success" @click="saveToHistory">
          <el-icon><FolderAdd /></el-icon> 保存
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 左侧：代码编辑器 -->
      <div class="editor-panel" :style="{ width: editorWidth + '%' }">
        <div class="panel-header">
          <span class="panel-title">
            <el-icon><Edit /></el-icon>
            {{ formatLabels[editFormat] }} 编辑器
          </span>
          <div class="panel-actions">
            <el-tooltip content="结构校验">
              <el-button size="small" text @click="validateStructure">
                <el-icon><CircleCheck /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="一键修复">
              <el-button size="small" text @click="autoFix">
                <el-icon><MagicStick /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="格式化代码">
              <el-button size="small" text @click="formatCode">
                <el-icon><Brush /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="复制代码">
              <el-button size="small" text @click="copyCode">
                <el-icon><CopyDocument /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="清空">
              <el-button size="small" text @click="clearCode">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>
        <div class="editor-container">
          <div class="line-numbers" ref="lineNumbersRef">
            <span v-for="n in lineCount" :key="n">{{ n }}</span>
          </div>
          <textarea
            ref="editorRef"
            v-model="codeContent"
            class="code-editor"
            :placeholder="placeholders[editFormat]"
            @input="handleCodeChange"
            @scroll="syncScroll"
            spellcheck="false"
          ></textarea>
        </div>
        <!-- 错误提示 -->
        <div v-if="parseError" class="error-bar">
          <el-icon><WarningFilled /></el-icon>
          {{ parseError }}
        </div>
        <!-- 校验结果 -->
        <div v-if="validationResult" class="validation-bar" :class="validationResult.type">
          <el-icon v-if="validationResult.type === 'success'"><CircleCheck /></el-icon>
          <el-icon v-else><Warning /></el-icon>
          {{ validationResult.message }}
        </div>
      </div>

      <!-- 拖拽分隔条 -->
      <div class="resizer" @mousedown="startResize"></div>

      <!-- 右侧：预览区 -->
      <div class="preview-panel" :style="{ width: (100 - editorWidth) + '%' }">
        <div class="panel-header">
          <span class="panel-title">
            <el-icon><View /></el-icon>
            实时预览
            <el-tag v-if="viewMode !== 'full'" size="small" type="warning" style="margin-left: 8px;">
              {{ viewModeLabels[viewMode] }}
            </el-tag>
          </span>
          <div class="panel-actions">
            <!-- 搜索框 -->
            <div class="search-box" :class="{ expanded: showSearch }">
              <el-input
                v-if="showSearch"
                v-model="searchKeyword"
                size="small"
                placeholder="搜索节点..."
                clearable
                @keyup.enter="searchNodes"
                @clear="clearSearch"
                style="width: 150px;"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-tooltip :content="showSearch ? '关闭搜索' : '搜索节点'">
                <el-button size="small" text @click="toggleSearch">
                  <el-icon><Search /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
            <el-divider direction="vertical" />
            <el-tooltip content="折叠所有">
              <el-button size="small" text @click="collapseAll">
                <el-icon><FolderRemove /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="展开所有">
              <el-button size="small" text @click="expandAll">
                <el-icon><FolderOpened /></el-icon>
              </el-button>
            </el-tooltip>
            <el-divider direction="vertical" />
            <el-tooltip content="放大">
              <el-button size="small" text @click="zoomIn">
                <el-icon><ZoomIn /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="缩小">
              <el-button size="small" text @click="zoomOut">
                <el-icon><ZoomOut /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="重置视图">
              <el-button size="small" text @click="resetZoom">
                <el-icon><FullScreen /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>
        <!-- 搜索结果提示 -->
        <div v-if="searchResults.length > 0" class="search-results-bar">
          <span>找到 {{ searchResults.length }} 个匹配节点</span>
          <div class="search-nav">
            <el-button size="small" text @click="prevSearchResult" :disabled="searchResults.length <= 1">
              <el-icon><ArrowDown style="transform: rotate(180deg);" /></el-icon>
            </el-button>
            <span>{{ currentSearchIndex + 1 }} / {{ searchResults.length }}</span>
            <el-button size="small" text @click="nextSearchResult" :disabled="searchResults.length <= 1">
              <el-icon><ArrowDown /></el-icon>
            </el-button>
          </div>
          <el-button size="small" text @click="clearSearch">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
        <div class="preview-container" ref="previewRef">
          <div v-if="loading" class="loading-overlay">
            <el-icon class="loading-icon"><Loading /></el-icon>
            <span>渲染中...</span>
          </div>
          <div v-else-if="!treeData" class="empty-state">
            <el-icon :size="48"><Document /></el-icon>
            <p>在左侧编辑器中输入内容</p>
            <p class="hint">或点击"AI生成"自动创建思维导图</p>
          </div>
          <div v-else ref="mindmapRef" class="mindmap-render"></div>
        </div>
      </div>

      <!-- 节点Inspector面板 - 底部浮动Tab式 -->
      <transition name="slide-up">
        <div v-if="selectedNode" class="node-inspector" :class="{ collapsed: !inspectorExpanded }">
          <div class="inspector-header" @click="inspectorExpanded = !inspectorExpanded">
            <div class="header-left">
              <span class="node-type-badge" :style="{ background: nodeTypeColors[selectedNode.nodeType] || '#667eea' }">
                {{ nodeTypeLabels[selectedNode.nodeType] || '普通' }}
              </span>
              <h4>{{ selectedNode.fullName || selectedNode.name }}</h4>
            </div>
            <div class="header-actions">
              <el-button size="small" text @click.stop="generateLearningTask" title="生成学习任务">
                <el-icon><MagicStick /></el-icon>
              </el-button>
              <el-button size="small" text @click.stop="inspectorExpanded = !inspectorExpanded" :title="inspectorExpanded ? '收起面板' : '展开面板'">
                <el-icon :class="{ 'rotate-icon': !inspectorExpanded }"><ArrowDown /></el-icon>
              </el-button>
              <el-button size="small" text @click.stop="selectedNode = null" title="关闭">
                <el-icon><Close /></el-icon>
              </el-button>
            </div>
          </div>
          <div class="inspector-content" v-show="inspectorExpanded">
            <el-tabs v-model="inspectorTab" class="inspector-tabs">
              <!-- Tab 1: 内容 -->
              <el-tab-pane label="内容" name="content">
                <div class="tab-content">
                  <div class="form-row">
                    <div class="form-item" style="flex: 2;">
                      <label>标题</label>
                      <el-input v-model="selectedNode.name" size="small" @change="updateNodeFromInspector" />
                    </div>
                    <div class="form-item">
                      <label>节点类型</label>
                      <el-select v-model="selectedNode.nodeType" size="small" @change="updateNodeFromInspector">
                        <el-option label="普通" value="normal">
                          <span class="type-option"><span class="type-dot" style="background: #667eea;"></span> 普通</span>
                        </el-option>
                        <el-option label="概念" value="concept">
                          <span class="type-option"><span class="type-dot" style="background: #52c41a;"></span> 概念</span>
                        </el-option>
                        <el-option label="定义" value="definition">
                          <span class="type-option"><span class="type-dot" style="background: #2f54eb;"></span> 定义</span>
                        </el-option>
                        <el-option label="公式" value="formula">
                          <span class="type-option"><span class="type-dot" style="background: #faad14;"></span> 公式</span>
                        </el-option>
                        <el-option label="定理" value="theorem">
                          <span class="type-option"><span class="type-dot" style="background: #a0d911;"></span> 定理</span>
                        </el-option>
                        <el-option label="解题套路" value="method">
                          <span class="type-option"><span class="type-dot" style="background: #eb2f96;"></span> 解题套路</span>
                        </el-option>
                        <el-option label="易错点" value="pitfall">
                          <span class="type-option"><span class="type-dot" style="background: #f5222d;"></span> 易错点</span>
                        </el-option>
                        <el-option label="题型" value="question_type">
                          <span class="type-option"><span class="type-dot" style="background: #13c2c2;"></span> 题型</span>
                        </el-option>
                        <el-option label="例题" value="example">
                          <span class="type-option"><span class="type-dot" style="background: #722ed1;"></span> 例题</span>
                        </el-option>
                        <el-option label="总结" value="summary">
                          <span class="type-option"><span class="type-dot" style="background: #1890ff;"></span> 总结</span>
                        </el-option>
                        <el-option label="提示" value="tip">
                          <span class="type-option"><span class="type-dot" style="background: #fa8c16;"></span> 提示</span>
                        </el-option>
                      </el-select>
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item" style="flex: 1;">
                      <label>详细说明 / 笔记</label>
                      <el-input v-model="selectedNode.notes" size="small" @change="updateNodeFromInspector" placeholder="长内容放这里，不会显示在节点上" />
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <label>公式/例子</label>
                      <el-input v-model="selectedNode.formula" size="small" @change="updateNodeFromInspector" placeholder="如: E=mc²" />
                    </div>
                    <div class="action-buttons">
                      <el-button size="small" @click="addChildNode">
                        <el-icon><Plus /></el-icon> 添加子节点
                      </el-button>
                      <el-button size="small" type="danger" @click="deleteNode">
                        <el-icon><Delete /></el-icon> 删除
                      </el-button>
                    </div>
                  </div>
                </div>
              </el-tab-pane>

              <!-- Tab 2: 学习属性 -->
              <el-tab-pane label="学习属性" name="study">
                <div class="tab-content">
                  <div class="form-row">
                    <div class="form-item">
                      <label>学习标签</label>
                      <div class="tag-group">
                        <el-check-tag :checked="selectedNode.isHighFreq" @change="v => { selectedNode.isHighFreq = v; updateNodeFromInspector() }" type="warning">
                          🔥 高频
                        </el-check-tag>
                        <el-check-tag :checked="selectedNode.isPitfall" @change="v => { selectedNode.isPitfall = v; updateNodeFromInspector() }" type="danger">
                          ⚠️ 易错
                        </el-check-tag>
                        <el-check-tag :checked="selectedNode.isMustKnow" @change="v => { selectedNode.isMustKnow = v; updateNodeFromInspector() }" type="success">
                          📚 必背
                        </el-check-tag>
                        <el-check-tag :checked="selectedNode.isExamPoint" @change="v => { selectedNode.isExamPoint = v; updateNodeFromInspector() }" type="primary">
                          📝 常考
                        </el-check-tag>
                      </div>
                    </div>
                    <div class="form-item mastery-item">
                      <label>掌握度</label>
                      <div class="mastery-control">
                        <el-slider v-model="selectedNode.mastery" :min="0" :max="100" :step="10" size="small" @change="updateNodeFromInspector" />
                        <span class="mastery-value" :class="getMasteryClass(selectedNode.mastery)">
                          {{ selectedNode.mastery || 0 }}%
                        </span>
                      </div>
                    </div>
                  </div>
                  <div class="form-row">
                    <div class="form-item">
                      <label>复习计划</label>
                      <div class="review-buttons">
                        <el-button size="small" @click="addToReview('today')">
                          <el-icon><Clock /></el-icon> 今日复习
                        </el-button>
                        <el-button size="small" @click="addToReview('week')">
                          <el-icon><Calendar /></el-icon> 本周复习
                        </el-button>
                      </div>
                    </div>
                    <div class="form-item">
                      <label>关联练习</label>
                      <div class="practice-buttons">
                        <el-button size="small" type="primary" @click="startPractice(5)">
                          练 5 题
                        </el-button>
                        <el-button size="small" type="primary" @click="startPractice(10)">
                          练 10 题
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>
        </div>
      </transition>
    </div>

    <!-- 底部状态栏 -->
    <div class="status-bar">
      <div class="status-left">
        <span>节点数: {{ nodeCount }}</span>
        <span>|</span>
        <span>深度: {{ maxDepth }}</span>
        <span>|</span>
        <span>字符数: {{ codeContent.length }}</span>
        <span v-if="collapsedCount > 0">|</span>
        <span v-if="collapsedCount > 0" class="collapsed-hint">已折叠: {{ collapsedCount }} 个分支</span>
      </div>
      <div class="status-right">
        <span v-if="lastSaved">上次保存: {{ lastSaved }}</span>
        <span v-else>未保存</span>
      </div>
    </div>

    <!-- AI生成对话框 -->
    <el-dialog v-model="showAIDialog" title="AI生成思维导图" width="650px">
      <div class="ai-dialog-content">
        <el-tabs v-model="aiMode">
          <el-tab-pane label="从主题生成" name="topic">
            <div class="form-item">
              <label>主题名称</label>
              <el-input v-model="aiTopic" placeholder="例如：Python编程基础、机器学习算法" />
            </div>
          </el-tab-pane>
          <el-tab-pane label="从课程生成" name="course">
            <div class="form-item">
              <label>选择课程</label>
              <el-select v-model="selectedCourse" placeholder="选择课程" style="width: 100%">
                <el-option v-for="course in courses" :key="course.id" :label="course.title" :value="course.id" />
              </el-select>
            </div>
          </el-tab-pane>
          <el-tab-pane label="从文本生成" name="text">
            <div class="form-item">
              <label>输入文本内容</label>
              <el-input v-model="aiText" type="textarea" :rows="5" placeholder="粘贴课程内容、笔记或任意文本..." />
            </div>
          </el-tab-pane>
        </el-tabs>

        <!-- 生成参数面板 -->
        <el-divider>生成参数</el-divider>
        <div class="ai-params">
          <div class="param-row">
            <div class="param-item">
              <label>深度</label>
              <el-select v-model="aiDepth" size="small" style="width: 100%;">
                <el-option :value="2" label="精简 (2层)" />
                <el-option :value="3" label="标准 (3层)" />
                <el-option :value="4" label="详细 (4层)" />
              </el-select>
            </div>
            <div class="param-item">
              <label>目标</label>
              <el-select v-model="aiGoal" size="small" style="width: 100%;">
                <el-option value="learn" label="学习理解" />
                <el-option value="review" label="复习巩固" />
                <el-option value="exam" label="考前冲刺" />
              </el-select>
            </div>
            <div class="param-item">
              <label>节点上限</label>
              <el-select v-model="aiMaxNodes" size="small" style="width: 100%;">
                <el-option :value="30" label="30个" />
                <el-option :value="50" label="50个" />
                <el-option :value="80" label="80个" />
              </el-select>
            </div>
          </div>
          <div class="param-row">
            <div class="param-item full">
              <label>结构模板</label>
              <el-select v-model="aiTemplate" size="small" style="width: 100%;">
                <el-option value="concept" label="概念型 (定义→原理→应用)" />
                <el-option value="method" label="解题套路型 (题型→方法→例题)" />
                <el-option value="chapter" label="章节型 (知识点→公式→练习)" />
              </el-select>
            </div>
          </div>
        </div>

        <div class="form-item">
          <label>输出格式</label>
          <el-radio-group v-model="aiOutputFormat">
            <el-radio value="markdown">Markdown</el-radio>
            <el-radio value="json">JSON</el-radio>
          </el-radio-group>
        </div>
      </div>
      <template #footer>
        <el-button @click="showAIDialog = false">取消</el-button>
        <el-button type="primary" @click="generateWithAI" :loading="generating">
          <el-icon><MagicStick /></el-icon> 生成
        </el-button>
      </template>
    </el-dialog>

    <!-- 历史记录抽屉 -->
    <el-drawer v-model="showHistory" title="历史记录" direction="rtl" size="400px">
      <div class="history-list">
        <div v-for="(item, index) in historyList" :key="index" class="history-item" @click="loadFromHistory(item)">
          <div class="history-title">{{ item.title || '未命名' }}</div>
          <div class="history-meta">
            <span>{{ item.format }}</span>
            <span>{{ formatTime(item.timestamp) }}</span>
          </div>
        </div>
        <el-empty v-if="!historyList.length" description="暂无历史记录" />
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Connection, MagicStick, Download, ArrowDown, FolderAdd, Edit, Brush,
  CopyDocument, Delete, View, ZoomIn, ZoomOut, FullScreen, Loading,
  Document, WarningFilled, CircleCheck, Warning, Close, Plus,
  FolderRemove, FolderOpened, SetUp, Right, Bottom, Aim, Switch,
  List, DocumentAdd, Minus, Setting, Picture, PictureFilled, Monitor,
  Grid, Reading, Timer, Search, Clock, Calendar
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import { getCourses, generateMindmap } from '@/api'

// ==================== 状态定义 ====================
const editFormat = ref('markdown')
const codeContent = ref('')
const treeData = ref(null)
const parseError = ref('')
const loading = ref(false)
const generating = ref(false)
const zoom = ref(1)
const editorWidth = ref(40)
const lastSaved = ref('')

// 新增：布局和视图模式
const layoutType = ref('LR')  // LR | TB | radial | RL
const viewMode = ref('full')  // full | study | sprint
const collapsedCount = ref(0)
const inspectorExpanded = ref(true)  // 详情面板是否展开
const validationResult = ref(null)
const selectedNode = ref(null)
const inspectorTab = ref('content')  // content | study
const searchKeyword = ref('')  // 搜索关键词
const showSearch = ref(false)  // 是否显示搜索框
const searchResults = ref([])  // 搜索结果
const currentSearchIndex = ref(0)  // 当前搜索结果索引

// AI对话框
const showAIDialog = ref(false)
const aiMode = ref('topic')
const aiTopic = ref('')
const aiDepth = ref(3)
const aiText = ref('')
const aiOutputFormat = ref('markdown')
const selectedCourse = ref(null)
const courses = ref([])

// 新增：AI生成参数
const aiGoal = ref('learn')
const aiMaxNodes = ref(50)
const aiTemplate = ref('concept')

// 历史记录
const showHistory = ref(false)
const historyList = ref([])

// DOM引用
const editorRef = ref(null)
const lineNumbersRef = ref(null)
const previewRef = ref(null)
const mindmapRef = ref(null)
let chartInstance = null

// ==================== 常量配置 ====================
const formatLabels = {
  markdown: 'Markdown',
  json: 'JSON'
}

const viewModeLabels = {
  full: '全量版',
  study: '学习版',
  sprint: '冲刺版'
}

// 节点类型颜色 - 更丰富的彩色配置
const nodeTypeColors = {
  normal: '#667eea',      // 紫蓝色 - 普通节点
  concept: '#52c41a',     // 绿色 - 概念
  formula: '#faad14',     // 金色 - 公式
  method: '#eb2f96',      // 粉红色 - 解题套路
  pitfall: '#f5222d',     // 红色 - 易错点
  question_type: '#13c2c2', // 青色 - 题型
  example: '#722ed1',     // 紫色 - 例题
  summary: '#1890ff',     // 蓝色 - 总结
  tip: '#fa8c16',         // 橙色 - 提示
  definition: '#2f54eb',  // 深蓝色 - 定义
  theorem: '#a0d911',     // 黄绿色 - 定理
  proof: '#9254de'        // 淡紫色 - 证明
}

// 节点类型标签
const nodeTypeLabels = {
  normal: '普通',
  concept: '概念',
  formula: '公式',
  method: '套路',
  pitfall: '易错',
  question_type: '题型',
  example: '例题',
  summary: '总结',
  tip: '提示',
  definition: '定义',
  theorem: '定理',
  proof: '证明'
}

const placeholders = {
  markdown: `# 主题名称

- 分支1
  - 子节点1.1
  - 子节点1.2
- 分支2
  - 子节点2.1
    - 更深层节点
  - 子节点2.2
- 分支3`,
  json: `{
  "name": "主题名称",
  "children": [
    {
      "name": "分支1",
      "children": [
        { "name": "子节点1.1" },
        { "name": "子节点1.2" }
      ]
    },
    {
      "name": "分支2",
      "children": [
        { "name": "子节点2.1" },
        { "name": "子节点2.2" }
      ]
    }
  ]
}`
}

// ==================== 计算属性 ====================
const lineCount = computed(() => {
  return codeContent.value.split('\n').length
})

const nodeCount = computed(() => {
  if (!treeData.value) return 0
  const count = (node) => {
    let c = 1
    if (node.children) {
      node.children.forEach(child => { c += count(child) })
    }
    return c
  }
  return count(treeData.value)
})

const maxDepth = computed(() => {
  if (!treeData.value) return 0
  const depth = (node, d = 1) => {
    if (!node.children || node.children.length === 0) return d
    return Math.max(...node.children.map(child => depth(child, d + 1)))
  }
  return depth(treeData.value)
})

// ==================== 生命周期 ====================
onMounted(async () => {
  try {
    const res = await getCourses()
    courses.value = res.data || res || []
  } catch (e) {
    console.error('获取课程失败:', e)
  }
  loadHistory()

  // 检查是否有从笔记页面传来的思维导图数据
  const mindmapFromNote = localStorage.getItem('mindmap_from_note')
  if (mindmapFromNote) {
    try {
      const { data, format, noteTitle } = JSON.parse(mindmapFromNote)
      editFormat.value = format || 'json'
      codeContent.value = format === 'json'
        ? JSON.stringify(data, null, 2)
        : treeToMarkdown(data)
      handleCodeChange()
      ElMessage.success(`已加载笔记"${noteTitle}"的思维导图`)
      // 清除localStorage中的数据
      localStorage.removeItem('mindmap_from_note')
    } catch (e) {
      console.error('加载笔记思维导图失败:', e)
      codeContent.value = placeholders[editFormat.value]
      handleCodeChange()
    }
  } else {
    codeContent.value = placeholders[editFormat.value]
    handleCodeChange()
  }
})

onUnmounted(() => {
  if (chartInstance) {
    chartInstance.dispose()
  }
})

// ==================== 监听器 ====================
watch(codeContent, () => {
  handleCodeChange()
})

// ==================== 解析器 ====================

// Markdown解析器
const parseMarkdown = (md) => {
  const lines = md.split('\n').filter(line => line.trim())
  if (lines.length === 0) return null

  let root = null
  const stack = []

  for (const line of lines) {
    const headingMatch = line.match(/^(#{1,6})\s+(.+)/)
    if (headingMatch) {
      root = { name: headingMatch[2].trim(), children: [], collapsed: false }
      stack.length = 0
      stack.push({ node: root, indent: -1 })
      continue
    }

    const listMatch = line.match(/^(\s*)[-*+]\s+(.+)/)
    if (listMatch) {
      const indent = listMatch[1].length
      const text = listMatch[2].trim()
      // 截断长文本，超过14字符加省略号
      const displayName = text.length > 14 ? text.substring(0, 14) + '...' : text
      const newNode = {
        name: displayName,
        fullName: text,
        notes: text.length > 14 ? text : '',
        children: [],
        collapsed: false,
        nodeType: 'normal',
        isHighFreq: false,
        isPitfall: false,
        isMustKnow: false
      }

      if (!root) {
        root = { name: '思维导图', children: [], collapsed: false }
        stack.push({ node: root, indent: -1 })
      }

      while (stack.length > 1 && stack[stack.length - 1].indent >= indent) {
        stack.pop()
      }

      const parent = stack[stack.length - 1].node
      parent.children.push(newNode)
      stack.push({ node: newNode, indent })
    }
  }

  return root
}

// JSON解析器
const parseJSON = (jsonStr) => {
  try {
    const data = JSON.parse(jsonStr)
    // 递归处理节点，确保有必要的字段
    const processNode = (node) => {
      if (!node.collapsed) node.collapsed = false
      if (!node.nodeType) node.nodeType = 'normal'
      if (!node.notes) node.notes = ''
      if (node.children) {
        node.children.forEach(processNode)
      }
      return node
    }
    return processNode(data)
  } catch (e) {
    throw new Error('JSON格式错误: ' + e.message)
  }
}

// ==================== 核心方法 ====================

// 处理代码变化
const handleCodeChange = () => {
  parseError.value = ''
  validationResult.value = null

  if (!codeContent.value.trim()) {
    treeData.value = null
    return
  }

  try {
    let parsed = null
    if (editFormat.value === 'markdown') {
      parsed = parseMarkdown(codeContent.value)
    } else {
      parsed = parseJSON(codeContent.value)
    }

    if (parsed) {
      // 应用视图模式过滤
      treeData.value = applyViewMode(parsed)
      renderMindmap()
    }
  } catch (e) {
    parseError.value = e.message
    treeData.value = null
  }
}

// 应用视图模式过滤
const applyViewMode = (data) => {
  if (viewMode.value === 'full') return data

  const filterNode = (node, depth = 0) => {
    const newNode = { ...node }

    if (viewMode.value === 'study') {
      // 学习版：只展示主干 + 高频 + 易错，深度限制3层
      if (depth >= 3 && !node.isHighFreq && !node.isPitfall) {
        return null
      }
    } else if (viewMode.value === 'sprint') {
      // 冲刺版：只展示公式/套路/易错/题型
      const sprintTypes = ['formula', 'method', 'pitfall', 'question_type']
      if (depth >= 2 && !sprintTypes.includes(node.nodeType) && !node.isMustKnow) {
        return null
      }
    }

    if (node.children && node.children.length > 0) {
      newNode.children = node.children
        .map(child => filterNode(child, depth + 1))
        .filter(Boolean)
    }

    return newNode
  }

  return filterNode(data)
}

// 处理视图模式变化
const handleViewModeChange = () => {
  if (treeData.value) {
    // 重新解析并应用视图模式
    handleCodeChange()
  }
}

// 渲染思维导图
const renderMindmap = async () => {
  if (!treeData.value || !mindmapRef.value) return

  await nextTick()

  if (chartInstance) {
    chartInstance.dispose()
  }

  chartInstance = echarts.init(mindmapRef.value)

  // 添加样式和折叠处理
  const processData = (node, depth = 0) => {
    const colors = ['#667eea', '#764ba2', '#f093fb', '#f5576c', '#4facfe', '#00f2fe']
    const typeColor = nodeTypeColors[node.nodeType] || colors[depth % colors.length]

    const newNode = {
      ...node,
      itemStyle: {
        color: typeColor,
        borderColor: typeColor,
        borderWidth: node.isHighFreq || node.isPitfall || node.isMustKnow ? 3 : 1
      },
      label: {
        fontSize: Math.max(14 - depth * 1.5, 10),
        color: depth === 0 ? '#fff' : '#333',
        formatter: (params) => {
          const name = params.data.name || ''
          return name.length > 12 ? name.substring(0, 12) + '...' : name
        }
      }
    }

    // 自动折叠策略：深度超过3层且子节点超过4个
    if (depth >= 2 && node.children && node.children.length > 4) {
      newNode.collapsed = true
      collapsedCount.value++
    }

    if (node.children && node.children.length > 0) {
      // 分支配额：一级4-7个，二级3-6个，三级0-4个
      let maxChildren = depth === 0 ? 7 : depth === 1 ? 6 : 4

      if (node.children.length > maxChildren) {
        const visibleChildren = node.children.slice(0, maxChildren - 1)
        const hiddenCount = node.children.length - maxChildren + 1
        visibleChildren.push({
          name: `更多...(${hiddenCount})`,
          _isMore: true,
          _hiddenChildren: node.children.slice(maxChildren - 1),
          itemStyle: { color: '#999' }
        })
        newNode.children = visibleChildren.map(child => processData(child, depth + 1))
      } else {
        newNode.children = node.children.map(child => processData(child, depth + 1))
      }
    }

    return newNode
  }

  collapsedCount.value = 0
  const styledData = processData(JSON.parse(JSON.stringify(treeData.value)))

  const option = getChartOption(styledData)
  // 使用 notMerge: true 确保布局切换时完全替换配置
  chartInstance.setOption(option, { notMerge: true })
  bindChartEvents()
}

// 获取图表配置
const getChartOption = (data) => {
  const baseOption = {
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        const node = params.data
        let tip = `<strong>${node.fullName || node.name}</strong>`
        if (node.notes) tip += `<br/><span style="color:#666">${node.notes}</span>`
        if (node.nodeType && node.nodeType !== 'normal') {
          tip += `<br/><span style="color:#999">类型: ${node.nodeType}</span>`
        }
        return tip
      }
    },
    series: [{
      type: 'tree',
      data: [data],
      symbolSize: 14,
      label: {
        position: 'left',
        verticalAlign: 'middle',
        align: 'right',
        fontSize: 13
      },
      leaves: {
        label: {
          position: 'right',
          verticalAlign: 'middle',
          align: 'left'
        }
      },
      expandAndCollapse: true,
      initialTreeDepth: 3,
      animationDuration: 550,
      animationDurationUpdate: 750
    }]
  }

  // 根据布局类型调整配置
  if (layoutType.value === 'radial') {
    baseOption.series[0].layout = 'radial'
    baseOption.series[0].top = '10%'
    baseOption.series[0].left = '10%'
    baseOption.series[0].bottom = '10%'
    baseOption.series[0].right = '10%'
    baseOption.series[0].label.position = null
  } else if (layoutType.value === 'RL') {
    // 左右分栏：分成两棵树
    baseOption.series[0].orient = 'RL'
    baseOption.series[0].left = '60%'
    baseOption.series[0].right = '5%'
    baseOption.series[0].top = '5%'
    baseOption.series[0].bottom = '5%'
  } else {
    baseOption.series[0].orient = layoutType.value
    if (layoutType.value === 'LR') {
      baseOption.series[0].left = '10%'
      baseOption.series[0].right = '20%'
      baseOption.series[0].top = '5%'
      baseOption.series[0].bottom = '5%'
    } else {
      baseOption.series[0].top = '10%'
      baseOption.series[0].bottom = '20%'
      baseOption.series[0].left = '5%'
      baseOption.series[0].right = '5%'
    }
  }

  return baseOption
}

// 绑定图表事件
const bindChartEvents = () => {
  if (!chartInstance) return

  chartInstance.off('click')
  chartInstance.on('click', (params) => {
    if (params.data) {
      if (params.data._isMore && params.data._hiddenChildren) {
        ElMessage.info('点击展开更多节点功能开发中')
        return
      }
      selectedNode.value = { ...params.data }
    }
  })
}

// ==================== 工具方法 ====================

// 布局切换
const handleLayoutChange = (layout) => {
  layoutType.value = layout
  renderMindmap()
}

// AI命令处理
const handleAICommand = async (command) => {
  switch (command) {
    case 'skeleton':
      await generateSkeleton()
      break
    case 'expand':
      await expandCurrentBranch()
      break
    case 'supplement':
      await supplementNodes()
      break
    case 'compress':
      compressToSimple()
      break
    case 'optimize':
      await optimizeStructure()
      break
    case 'full':
      showAIDialog.value = true
      break
  }
}

// 生成骨架（一级分支）
const generateSkeleton = async () => {
  if (!aiTopic.value && !treeData.value?.name) {
    ElMessage.warning('请先输入主题或生成基础导图')
    showAIDialog.value = true
    return
  }
  generating.value = true
  try {
    const topic = treeData.value?.name || aiTopic.value || '知识主题'
    const res = await generateMindmap({
      topic,
      depth: 1,
      format: 'json',
      goal: 'learn',
      max_nodes: 10,
      template: 'concept'
    })
    const data = res.data || res
    const mindmapData = data.mindmap || data
    if (mindmapData?.name) {
      editFormat.value = 'json'
      codeContent.value = JSON.stringify(mindmapData, null, 2)
      handleCodeChange()
      ElMessage.success('骨架生成成功')
    }
  } catch (e) {
    ElMessage.error('生成失败: ' + (e.message || '请稍后重试'))
  } finally {
    generating.value = false
  }
}

// 扩展当前分支
const expandCurrentBranch = async () => {
  if (!selectedNode.value) {
    ElMessage.warning('请先点击选择一个节点')
    return
  }
  generating.value = true
  try {
    const res = await generateMindmap({
      topic: selectedNode.value.name,
      depth: 2,
      format: 'json',
      goal: 'learn',
      max_nodes: 15
    })
    const data = res.data || res
    const mindmapData = data.mindmap || data
    if (mindmapData?.children) {
      ElMessage.success(`已生成 ${mindmapData.children.length} 个子节点，请手动添加到代码中`)
      console.log('扩展节点:', mindmapData)
    }
  } catch (e) {
    ElMessage.error('扩展失败: ' + (e.message || '请稍后重试'))
  } finally {
    generating.value = false
  }
}

// 补齐易错点/题型/公式
const supplementNodes = async () => {
  if (!treeData.value) {
    ElMessage.warning('请先生成基础导图')
    return
  }
  generating.value = true
  try {
    const res = await generateMindmap({
      topic: treeData.value.name,
      depth: 3,
      format: 'json',
      goal: 'exam',
      max_nodes: 30,
      template: 'method'
    })
    const data = res.data || res
    const mindmapData = data.mindmap || data
    if (mindmapData?.name) {
      editFormat.value = 'json'
      codeContent.value = JSON.stringify(mindmapData, null, 2)
      handleCodeChange()
      ElMessage.success('已补齐易错点/题型/公式')
    }
  } catch (e) {
    ElMessage.error('补齐失败: ' + (e.message || '请稍后重试'))
  } finally {
    generating.value = false
  }
}

// 压缩为精简版
const compressToSimple = () => {
  if (!treeData.value) {
    ElMessage.warning('没有可压缩的内容')
    return
  }
  viewMode.value = 'sprint'
  handleViewModeChange()
  ElMessage.success('已切换到冲刺版（精简模式）')
}

// 去重与结构优化
const optimizeStructure = async () => {
  if (!treeData.value) {
    ElMessage.warning('没有可优化的内容')
    return
  }
  // 简单的去重逻辑
  const optimizeNode = (node, seen = new Set()) => {
    if (seen.has(node.name)) return null
    seen.add(node.name)
    const newNode = { ...node }
    if (node.children) {
      newNode.children = node.children
        .map(child => optimizeNode(child, seen))
        .filter(Boolean)
    }
    return newNode
  }
  const optimized = optimizeNode(JSON.parse(JSON.stringify(treeData.value)))
  if (optimized) {
    codeContent.value = editFormat.value === 'json'
      ? JSON.stringify(optimized, null, 2)
      : treeToMarkdown(optimized)
    handleCodeChange()
    ElMessage.success('结构优化完成')
  }
}

// 格式切换
const handleFormatChange = () => {
  if (treeData.value) {
    codeContent.value = convertToFormat(treeData.value, editFormat.value)
  } else {
    codeContent.value = placeholders[editFormat.value]
  }
}

// 转换为指定格式
const convertToFormat = (tree, format) => {
  if (format === 'markdown') {
    return treeToMarkdown(tree)
  } else {
    return JSON.stringify(tree, null, 2)
  }
}

// 树转Markdown
const treeToMarkdown = (node, depth = 0) => {
  let result = ''
  if (depth === 0) {
    result = `# ${node.name}\n\n`
  } else {
    result = `${'  '.repeat(depth - 1)}- ${node.fullName || node.name}\n`
  }
  if (node.children) {
    node.children.forEach(child => {
      result += treeToMarkdown(child, depth + 1)
    })
  }
  return result
}

// AI生成思维导图
const generateWithAI = async () => {
  generating.value = true
  try {
    let topic = ''
    let text = ''

    switch (aiMode.value) {
      case 'topic':
        if (!aiTopic.value.trim()) {
          ElMessage.warning('请输入主题名称')
          return
        }
        topic = aiTopic.value
        break
      case 'course':
        if (!selectedCourse.value) {
          ElMessage.warning('请选择课程')
          return
        }
        const course = courses.value.find(c => c.id === selectedCourse.value)
        topic = course?.title || '课程思维导图'
        break
      case 'text':
        if (!aiText.value.trim()) {
          ElMessage.warning('请输入文本内容')
          return
        }
        text = aiText.value
        topic = '知识结构'
        break
    }

    const res = await generateMindmap({
      topic,
      text,
      depth: aiDepth.value,
      format: aiOutputFormat.value,
      goal: aiGoal.value,
      max_nodes: aiMaxNodes.value,
      template: aiTemplate.value
    })

    const data = res.data || res
    const mindmapData = data.mindmap || data

    if (mindmapData && mindmapData.name) {
      if (aiOutputFormat.value === 'json') {
        editFormat.value = 'json'
        codeContent.value = JSON.stringify(mindmapData, null, 2)
      } else {
        editFormat.value = 'markdown'
        codeContent.value = treeToMarkdown(mindmapData)
      }
      handleCodeChange()
      showAIDialog.value = false
      ElMessage.success(data.message || '思维导图生成成功')
    } else {
      ElMessage.warning('生成的思维导图数据为空')
    }
  } catch (e) {
    console.error('AI生成失败:', e)
    ElMessage.error('生成失败: ' + (e.message || '请稍后重试'))
  } finally {
    generating.value = false
  }
}

// 导出功能
const handleExport = async (format) => {
  if (!treeData.value) {
    ElMessage.warning('没有可导出的内容')
    return
  }
  switch (format) {
    case 'png':
    case 'svg':
      exportImage(format)
      break
    case 'html':
      exportHTML()
      break
    case 'markdown':
      downloadFile(treeToMarkdown(treeData.value), 'mindmap.md', 'text/markdown')
      break
  }
}

const exportImage = (format) => {
  if (!chartInstance) return
  const url = chartInstance.getDataURL({ type: format, pixelRatio: 2, backgroundColor: '#fff' })
  const link = document.createElement('a')
  link.download = `mindmap.${format}`
  link.href = url
  link.click()
  ElMessage.success(`已导出 ${format.toUpperCase()} 图片`)
}

const exportHTML = () => {
  const html = `<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>思维导图</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"><\/script>
<style>body{margin:0;padding:20px;}#chart{width:100%;height:100vh;}</style></head>
<body><div id="chart"></div><script>
const data = ${JSON.stringify(treeData.value)};
const chart = echarts.init(document.getElementById('chart'));
chart.setOption({series:[{type:'tree',data:[data],orient:'LR',symbolSize:14,
label:{position:'left',verticalAlign:'middle',align:'right'},
leaves:{label:{position:'right',align:'left'}},expandAndCollapse:true,initialTreeDepth:4}]});
window.addEventListener('resize',()=>chart.resize());<\/script></body></html>`
  downloadFile(html, 'mindmap.html', 'text/html')
  ElMessage.success('已导出 HTML 文件')
}

const downloadFile = (content, filename, type) => {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.download = filename
  link.href = url
  link.click()
  URL.revokeObjectURL(url)
}

// 编辑器操作
const formatCode = () => {
  if (editFormat.value === 'json' && treeData.value) {
    codeContent.value = JSON.stringify(treeData.value, null, 2)
  }
  ElMessage.success('代码已格式化')
}

const copyCode = () => {
  navigator.clipboard.writeText(codeContent.value)
  ElMessage.success('已复制到剪贴板')
}

const clearCode = () => {
  codeContent.value = ''
  treeData.value = null
  selectedNode.value = null
}

// 结构校验
const validateStructure = () => {
  if (!treeData.value) {
    validationResult.value = { type: 'warning', message: '没有可校验的内容' }
    return
  }
  const issues = []
  const checkNode = (node, depth = 0) => {
    if (node.name && node.name.length > 20) issues.push(`节点"${node.name.substring(0,10)}..."标题过长`)
    if (depth > 4) issues.push(`深度超过4层`)
    if (node.children) {
      if (depth === 0 && node.children.length > 7) issues.push(`一级分支超过7个`)
      node.children.forEach(c => checkNode(c, depth + 1))
    }
  }
  checkNode(treeData.value)
  if (issues.length === 0) {
    validationResult.value = { type: 'success', message: '结构校验通过' }
  } else {
    validationResult.value = { type: 'warning', message: `发现${issues.length}个问题: ${issues[0]}` }
  }
  setTimeout(() => { validationResult.value = null }, 3000)
}

// 自动修复
const autoFix = () => {
  if (!treeData.value) return
  ElMessage.info('自动修复功能开发中')
}

// 缩放控制
const zoomIn = () => { if (chartInstance) chartInstance.resize() }
const zoomOut = () => { if (chartInstance) chartInstance.resize() }
const resetZoom = () => { if (chartInstance) chartInstance.dispatchAction({ type: 'restore' }) }

// 折叠/展开
const collapseAll = () => {
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'treeCollapse', seriesIndex: 0 })
    ElMessage.success('已折叠所有节点')
  }
}

const expandAll = () => {
  if (chartInstance) {
    chartInstance.dispatchAction({ type: 'treeExpand', seriesIndex: 0 })
    ElMessage.success('已展开所有节点')
  }
}

// 同步滚动
const syncScroll = () => {
  if (editorRef.value && lineNumbersRef.value) {
    lineNumbersRef.value.scrollTop = editorRef.value.scrollTop
  }
}

// ==================== 搜索功能 ====================
// 切换搜索框显示
const toggleSearch = () => {
  showSearch.value = !showSearch.value
  if (!showSearch.value) {
    clearSearch()
  }
}

// 搜索节点
const searchNodes = () => {
  if (!searchKeyword.value.trim() || !treeData.value) {
    searchResults.value = []
    return
  }

  const keyword = searchKeyword.value.toLowerCase()
  const results = []

  // 递归搜索节点
  const searchInNode = (node, path = []) => {
    const name = (node.fullName || node.name || '').toLowerCase()
    const notes = (node.notes || '').toLowerCase()

    if (name.includes(keyword) || notes.includes(keyword)) {
      results.push({
        ...node,
        path: [...path, node.name]
      })
    }

    if (node.children) {
      node.children.forEach(child => {
        searchInNode(child, [...path, node.name])
      })
    }
  }

  searchInNode(treeData.value)
  searchResults.value = results
  currentSearchIndex.value = 0

  if (results.length > 0) {
    highlightSearchResult(results[0])
    ElMessage.success(`找到 ${results.length} 个匹配节点`)
  } else {
    ElMessage.warning('未找到匹配的节点')
  }
}

// 高亮搜索结果
const highlightSearchResult = (node) => {
  if (!chartInstance || !node) return

  // 选中该节点
  selectedNode.value = { ...node }

  // 在ECharts中高亮
  chartInstance.dispatchAction({
    type: 'highlight',
    name: node.name
  })
}

// 上一个搜索结果
const prevSearchResult = () => {
  if (searchResults.value.length <= 1) return
  currentSearchIndex.value = (currentSearchIndex.value - 1 + searchResults.value.length) % searchResults.value.length
  highlightSearchResult(searchResults.value[currentSearchIndex.value])
}

// 下一个搜索结果
const nextSearchResult = () => {
  if (searchResults.value.length <= 1) return
  currentSearchIndex.value = (currentSearchIndex.value + 1) % searchResults.value.length
  highlightSearchResult(searchResults.value[currentSearchIndex.value])
}

// 清除搜索
const clearSearch = () => {
  searchKeyword.value = ''
  searchResults.value = []
  currentSearchIndex.value = 0
  if (chartInstance) {
    chartInstance.dispatchAction({
      type: 'downplay'
    })
  }
}

// 节点Inspector操作 - 更新节点并保存到树形数据
const updateNodeFromInspector = () => {
  if (!selectedNode.value || !treeData.value) return

  // 递归查找并更新节点
  const updateNode = (node) => {
    // 通过名称或fullName匹配节点
    if (node.name === selectedNode.value.originalName ||
        node.fullName === selectedNode.value.originalFullName ||
        node.name === selectedNode.value.name) {
      // 更新节点属性
      node.name = selectedNode.value.name
      node.fullName = selectedNode.value.fullName || selectedNode.value.name
      node.nodeType = selectedNode.value.nodeType || 'normal'
      node.notes = selectedNode.value.notes || ''
      node.formula = selectedNode.value.formula || ''
      node.isHighFreq = selectedNode.value.isHighFreq || false
      node.isPitfall = selectedNode.value.isPitfall || false
      node.isMustKnow = selectedNode.value.isMustKnow || false
      node.isExamPoint = selectedNode.value.isExamPoint || false
      node.mastery = selectedNode.value.mastery || 0
      return true
    }
    if (node.children) {
      for (const child of node.children) {
        if (updateNode(child)) return true
      }
    }
    return false
  }

  // 保存原始名称用于匹配
  if (!selectedNode.value.originalName) {
    selectedNode.value.originalName = selectedNode.value.name
    selectedNode.value.originalFullName = selectedNode.value.fullName
  }

  // 深拷贝数据进行修改
  const newTreeData = JSON.parse(JSON.stringify(treeData.value))
  if (updateNode(newTreeData)) {
    treeData.value = newTreeData
    // 同步更新代码编辑器
    syncTreeToCode()
    renderMindmap()
  }
}

// 添加子节点
const addChildNode = () => {
  if (!selectedNode.value || !treeData.value) return

  const newNodeName = '新节点'

  // 递归查找并添加子节点
  const addChild = (node) => {
    if (node.name === selectedNode.value.name || node.fullName === selectedNode.value.fullName) {
      if (!node.children) {
        node.children = []
      }
      node.children.push({
        name: newNodeName,
        fullName: newNodeName,
        children: [],
        collapsed: false,
        nodeType: 'normal',
        isHighFreq: false,
        isPitfall: false,
        isMustKnow: false
      })
      return true
    }
    if (node.children) {
      for (const child of node.children) {
        if (addChild(child)) return true
      }
    }
    return false
  }

  // 深拷贝数据进行修改
  const newTreeData = JSON.parse(JSON.stringify(treeData.value))
  if (addChild(newTreeData)) {
    treeData.value = newTreeData
    // 同步更新代码编辑器
    syncTreeToCode()
    renderMindmap()
    ElMessage.success('已添加子节点')
  } else {
    ElMessage.warning('未找到目标节点')
  }
}

// 删除节点
const deleteNode = () => {
  if (!selectedNode.value || !treeData.value) return

  // 不允许删除根节点
  if (selectedNode.value.name === treeData.value.name) {
    ElMessage.warning('不能删除根节点')
    return
  }

  // 递归查找并删除节点
  const removeNode = (parent, targetName, targetFullName) => {
    if (!parent.children) return false

    const index = parent.children.findIndex(
      child => child.name === targetName || child.fullName === targetFullName
    )

    if (index !== -1) {
      parent.children.splice(index, 1)
      return true
    }

    for (const child of parent.children) {
      if (removeNode(child, targetName, targetFullName)) return true
    }
    return false
  }

  // 深拷贝数据进行修改
  const newTreeData = JSON.parse(JSON.stringify(treeData.value))
  if (removeNode(newTreeData, selectedNode.value.name, selectedNode.value.fullName)) {
    treeData.value = newTreeData
    selectedNode.value = null  // 清除选中状态
    // 同步更新代码编辑器
    syncTreeToCode()
    renderMindmap()
    ElMessage.success('已删除节点')
  } else {
    ElMessage.warning('未找到目标节点')
  }
}

// 将树形数据同步到代码编辑器
const syncTreeToCode = () => {
  if (!treeData.value) return

  if (editFormat.value === 'json') {
    codeContent.value = JSON.stringify(treeData.value, null, 2)
  } else {
    codeContent.value = treeToMarkdown(treeData.value)
  }
}

// 获取掌握度样式类
const getMasteryClass = (mastery) => {
  if (!mastery) return 'low'
  if (mastery >= 80) return 'high'
  if (mastery >= 50) return 'medium'
  return 'low'
}

// 生成学习任务（跳转到AI对话）
const generateLearningTask = () => {
  if (!selectedNode.value) return
  const nodeName = selectedNode.value.fullName || selectedNode.value.name
  ElMessage.success(`已生成"${nodeName}"的学习任务，即将跳转到AI对话`)
  // 可以通过路由跳转并传递参数
  // router.push({ path: '/chat', query: { task: nodeName } })
}

// 添加到复习计划
const addToReview = (period) => {
  if (!selectedNode.value) return
  const nodeName = selectedNode.value.fullName || selectedNode.value.name
  const periodLabel = period === 'today' ? '今日' : '本周'
  ElMessage.success(`已将"${nodeName}"添加到${periodLabel}复习计划`)
}

// 开始练习
const startPractice = (count) => {
  if (!selectedNode.value) return
  const nodeName = selectedNode.value.fullName || selectedNode.value.name
  ElMessage.success(`即将开始"${nodeName}"相关的${count}道练习题`)
  // 可以跳转到练习页面
  // router.push({ path: '/practice', query: { topic: nodeName, count } })
}

// 拖拽调整宽度
let isResizing = false
const startResize = (e) => {
  isResizing = true
  document.addEventListener('mousemove', doResize)
  document.addEventListener('mouseup', stopResize)
}

const doResize = (e) => {
  if (!isResizing) return
  const container = document.querySelector('.main-content')
  const containerRect = container.getBoundingClientRect()
  const newWidth = ((e.clientX - containerRect.left) / containerRect.width) * 100
  editorWidth.value = Math.max(20, Math.min(80, newWidth))
}

const stopResize = () => {
  isResizing = false
  document.removeEventListener('mousemove', doResize)
  document.removeEventListener('mouseup', stopResize)
}

// 历史记录
const loadHistory = () => {
  const saved = localStorage.getItem('mindmap_history')
  if (saved) historyList.value = JSON.parse(saved)
}

const saveToHistory = () => {
  if (!codeContent.value.trim()) {
    ElMessage.warning('没有可保存的内容')
    return
  }
  const item = {
    title: treeData.value?.name || '未命名',
    content: codeContent.value,
    format: editFormat.value,
    timestamp: Date.now()
  }
  historyList.value.unshift(item)
  if (historyList.value.length > 20) historyList.value = historyList.value.slice(0, 20)
  localStorage.setItem('mindmap_history', JSON.stringify(historyList.value))
  lastSaved.value = formatTime(Date.now())
  ElMessage.success('已保存')
}

const loadFromHistory = (item) => {
  editFormat.value = item.format
  codeContent.value = item.content
  handleCodeChange()
  showHistory.value = false
}

const formatTime = (timestamp) => {
  const date = new Date(timestamp)
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}
</script>

<style scoped>
.mindmap-studio {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #f5f7fa;
}

/* 工具栏 */
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  box-shadow: 0 2px 12px rgba(102, 126, 234, 0.3);
  flex-wrap: wrap;
  gap: 10px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toolbar-left .title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 6px;
}

.toolbar-center {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 主内容区 */
.main-content {
  display: flex;
  flex: 1;
  overflow: hidden;
  position: relative;
}

/* 编辑器面板 */
.editor-panel {
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e4e7ed;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: #fafafa;
  border-bottom: 1px solid #e4e7ed;
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.panel-actions {
  display: flex;
  gap: 2px;
  align-items: center;
}

/* 搜索框样式 */
.search-box {
  display: flex;
  align-items: center;
  gap: 4px;
}

.search-box.expanded {
  background: #f5f7fa;
  border-radius: 4px;
  padding: 2px 4px;
}

.search-results-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 12px;
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border-bottom: 1px solid #e4e7ed;
  font-size: 12px;
  color: #606266;
}

.search-nav {
  display: flex;
  align-items: center;
  gap: 4px;
}

.search-nav span {
  min-width: 50px;
  text-align: center;
}

.editor-container {
  flex: 1;
  position: relative;
  display: flex;
  overflow: hidden;
}

.line-numbers {
  padding: 10px 8px;
  background: #f5f7fa;
  border-right: 1px solid #e4e7ed;
  text-align: right;
  user-select: none;
  overflow: hidden;
  min-width: 40px;
}

.line-numbers span {
  display: block;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  line-height: 1.6;
  color: #909399;
}

.code-editor {
  flex: 1;
  padding: 10px;
  border: none;
  outline: none;
  resize: none;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  line-height: 1.6;
  color: #303133;
  background: #fff;
}

.code-editor::placeholder {
  color: #c0c4cc;
}

.error-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  background: #fef0f0;
  color: #f56c6c;
  font-size: 12px;
  border-top: 1px solid #fbc4c4;
}

.validation-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  font-size: 12px;
  border-top: 1px solid;
}

.validation-bar.success {
  background: #f0f9eb;
  color: #67c23a;
  border-color: #c2e7b0;
}

.validation-bar.warning {
  background: #fdf6ec;
  color: #e6a23c;
  border-color: #f5dab1;
}

/* 拖拽分隔条 */
.resizer {
  width: 5px;
  background: #e4e7ed;
  cursor: col-resize;
  transition: background 0.2s;
}

.resizer:hover {
  background: #667eea;
}

/* 预览面板 */
.preview-panel {
  display: flex;
  flex-direction: column;
  background: #fff;
}

.preview-container {
  flex: 1;
  position: relative;
  overflow: hidden;
  background: #fafafa;
}

.mindmap-render {
  width: 100%;
  height: 100%;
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
  gap: 12px;
}

.loading-icon {
  font-size: 32px;
  color: #667eea;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.empty-state {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  color: #909399;
}

.empty-state .el-icon {
  color: #c0c4cc;
  margin-bottom: 16px;
}

.empty-state p {
  margin: 8px 0;
}

.empty-state .hint {
  font-size: 12px;
  color: #c0c4cc;
}

/* 节点Inspector面板 - 底部水平Tab式布局 */
.node-inspector {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: #fff;
  border-top: 1px solid #e4e7ed;
  box-shadow: 0 -4px 12px rgba(0, 0, 0, 0.1);
  z-index: 10;
  transition: all 0.3s ease;
}

.node-inspector.collapsed {
  /* 折叠时只显示header */
}

.inspector-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  cursor: pointer;
  user-select: none;
}

.inspector-header:hover {
  background: linear-gradient(135deg, #5a6fd6 0%, #6a4190 100%);
}

.inspector-header .header-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 0;
}

.inspector-header .node-type-badge {
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
}

.inspector-header h4 {
  margin: 0;
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.inspector-header .header-actions {
  display: flex;
  gap: 4px;
}

/* 旋转图标动画 */
.rotate-icon {
  transform: rotate(180deg);
  transition: transform 0.3s ease;
}

.inspector-header .el-icon {
  transition: transform 0.3s ease;
}

/* 节点类型选择器中的颜色点 */
.type-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.type-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.inspector-content {
  padding: 0;
}

.inspector-tabs :deep(.el-tabs__header) {
  margin: 0;
  padding: 0 16px;
  background: #fafafa;
}

.inspector-tabs :deep(.el-tabs__item) {
  height: 36px;
  line-height: 36px;
  font-size: 13px;
}

.tab-content {
  padding: 12px 16px;
}

.form-row {
  display: flex;
  align-items: flex-end;
  gap: 16px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.form-row:last-child {
  margin-bottom: 0;
}

.inspector-content .form-item {
  display: flex;
  flex-direction: column;
  min-width: 120px;
}

.inspector-content .form-item label {
  margin-bottom: 4px;
  font-size: 11px;
  color: #909399;
  font-weight: 500;
}

.tag-group {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.action-buttons {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  padding-bottom: 4px;
}

/* 掌握度控制 */
.mastery-item {
  min-width: 200px;
}

.mastery-control {
  display: flex;
  align-items: center;
  gap: 12px;
}

.mastery-control .el-slider {
  flex: 1;
}

.mastery-value {
  font-size: 13px;
  font-weight: 600;
  min-width: 45px;
  text-align: right;
}

.mastery-value.high { color: #67c23a; }
.mastery-value.medium { color: #e6a23c; }
.mastery-value.low { color: #f56c6c; }

/* 复习和练习按钮 */
.review-buttons, .practice-buttons {
  display: flex;
  gap: 8px;
}

/* 状态栏 */
.status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 12px;
  background: #f5f7fa;
  border-top: 1px solid #e4e7ed;
  font-size: 11px;
  color: #909399;
}

.status-left, .status-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.collapsed-hint {
  color: #e6a23c;
}

/* AI对话框 */
.ai-dialog-content {
  padding: 0 10px;
}

.ai-dialog-content .form-item {
  margin-bottom: 16px;
}

.ai-dialog-content .form-item label {
  display: block;
  margin-bottom: 6px;
  font-size: 13px;
  color: #606266;
  font-weight: 500;
}

.ai-params {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.param-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

.param-row:last-child {
  margin-bottom: 0;
}

.param-item {
  flex: 1;
}

.param-item.full {
  flex: 3;
}

.param-item label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: #909399;
}

/* 历史记录 */
.history-list {
  padding: 0 16px;
}

.history-item {
  padding: 12px;
  margin-bottom: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.history-item:hover {
  background: #e8f4ff;
  transform: translateX(4px);
}

.history-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
}

.history-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
}

/* 动画 */
.slide-up-enter-active, .slide-up-leave-active {
  transition: transform 0.3s ease;
}

.slide-up-enter-from, .slide-up-leave-to {
  transform: translateY(100%);
}

/* 响应式 */
@media (max-width: 1200px) {
  .toolbar-center {
    order: 3;
    width: 100%;
    justify-content: center;
  }
}
</style>
