<template>
  <div class="structured-message">
    <!-- 问题类型标签 -->
    <div class="message-meta">
      <el-tag :type="getTypeTagType(questionType)" size="small">
        {{ getTypeLabel(questionType) }}
      </el-tag>
      <el-tag type="info" size="small">
        {{ getDepthLabel(depth) }}
      </el-tag>
      <span class="confidence" v-if="meta?.confidence">
        置信度: {{ (meta.confidence * 100).toFixed(0) }}%
      </span>
    </div>

    <!-- 结构化内容区域 -->
    <div class="sections-container">
      <!-- 一句话总结 - 始终展开 -->
      <div class="section tldr-section" v-if="sections[0]?.content">
        <div class="section-header">
          <el-icon><Bulb /></el-icon>
          <span>{{ sections[0].title }}</span>
        </div>
        <div class="section-content tldr-content">
          {{ sections[0].content }}
        </div>
      </div>

      <!-- 其他可折叠部分 -->
      <el-collapse v-model="activeNames" class="content-collapse">
        <el-collapse-item
          v-for="section in collapsibleSections"
          :key="section.id"
          :name="section.id"
        >
          <template #title>
            <div class="collapse-title">
              <el-icon><component :is="getIconComponent(section.icon)" /></el-icon>
              <span>{{ section.title }}</span>
              <el-tag v-if="getSectionBadge(section)" size="small" type="info">
                {{ getSectionBadge(section) }}
              </el-tag>
            </div>
          </template>

          <div class="section-content">
            <!-- 基础理解 -->
            <template v-if="section.id === 'basic'">
              <div v-if="section.content?.intuition" class="content-block">
                <h5>直觉理解</h5>
                <p>{{ section.content.intuition }}</p>
              </div>
              <div v-if="section.content?.analogy" class="content-block">
                <h5>类比</h5>
                <p>{{ section.content.analogy }}</p>
              </div>
              <div v-if="section.content?.definition" class="content-block">
                <h5>定义</h5>
                <p>{{ section.content.definition }}</p>
              </div>
            </template>

            <!-- 进阶详解 -->
            <template v-else-if="section.id === 'advanced'">
              <div v-if="section.content?.components?.length" class="content-block">
                <h5>核心组件</h5>
                <ul>
                  <li v-for="(comp, idx) in section.content.components" :key="idx">
                    {{ comp }}
                  </li>
                </ul>
              </div>
              <div v-if="section.content?.workflow" class="content-block">
                <h5>工作流程</h5>
                <p>{{ section.content.workflow }}</p>
              </div>
              <div v-if="section.content?.formula" class="content-block formula-block">
                <h5>数学公式</h5>
                <pre>{{ section.content.formula }}</pre>
              </div>
            </template>

            <!-- 常见误区 -->
            <template v-else-if="section.id === 'pitfalls'">
              <div
                v-for="(pitfall, idx) in section.content"
                :key="idx"
                class="pitfall-item"
              >
                <div class="pitfall-mistake">
                  <el-icon color="#f56c6c"><CircleClose /></el-icon>
                  <span>{{ pitfall.mistake }}</span>
                </div>
                <div class="pitfall-correction">
                  <el-icon color="#67c23a"><CircleCheck /></el-icon>
                  <span>{{ pitfall.correction }}</span>
                </div>
              </div>
            </template>

            <!-- 示例 -->
            <template v-else-if="section.id === 'examples'">
              <div v-if="section.content?.text_example" class="content-block">
                <h5>示例说明</h5>
                <p>{{ section.content.text_example }}</p>
              </div>
              <div v-if="section.content?.code_snippet" class="content-block code-block">
                <h5>代码示例</h5>
                <pre><code>{{ section.content.code_snippet }}</code></pre>
              </div>
            </template>

            <!-- 练习题 -->
            <template v-else-if="section.id === 'exercises'">
              <div
                v-for="(exercise, idx) in section.content"
                :key="idx"
                class="exercise-item"
              >
                <div class="exercise-question">
                  <span class="exercise-num">{{ idx + 1 }}.</span>
                  {{ exercise.question }}
                </div>
                <div v-if="exercise.hint" class="exercise-hint">
                  <el-icon><InfoFilled /></el-icon>
                  提示: {{ exercise.hint }}
                </div>
              </div>
            </template>

            <!-- 通用内容 -->
            <template v-else>
              <div v-if="typeof section.content === 'string'">
                {{ section.content }}
              </div>
              <div v-else-if="Array.isArray(section.content)">
                <ul>
                  <li v-for="(item, idx) in section.content" :key="idx">
                    {{ typeof item === 'string' ? item : JSON.stringify(item) }}
                  </li>
                </ul>
              </div>
            </template>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>

    <!-- 引用来源 -->
    <div v-if="citations?.length" class="citations-section">
      <div class="citations-header" @click="showCitations = !showCitations">
        <el-icon><Document /></el-icon>
        <span>引用来源 ({{ citations.length }})</span>
        <el-icon class="toggle-icon">
          <ArrowDown v-if="!showCitations" />
          <ArrowUp v-else />
        </el-icon>
      </div>
      <div v-show="showCitations" class="citations-list">
        <div v-for="(cit, idx) in citations" :key="idx" class="citation-item">
          <span class="citation-badge">[{{ idx + 1 }}]</span>
          <span class="citation-source">{{ cit.source }}</span>
          <span v-if="cit.relevance" class="citation-score">
            相关度: {{ (cit.relevance * 100).toFixed(0) }}%
          </span>
        </div>
      </div>
    </div>

    <!-- 底部操作栏 -->
    <div class="message-actions">
      <el-button size="small" text @click="copyContent">
        <el-icon><CopyDocument /></el-icon> 复制
      </el-button>
      <el-button size="small" text @click="expandAll">
        <el-icon><FullScreen /></el-icon> 展开全部
      </el-button>
      <el-button size="small" text @click="collapseAll">
        <el-icon><Fold /></el-icon> 收起全部
      </el-button>
      <el-button size="small" text @click="showRaw = !showRaw">
        <el-icon><View /></el-icon> {{ showRaw ? '结构化' : '原始' }}
      </el-button>
    </div>

    <!-- 原始内容（可切换显示） -->
    <div v-if="showRaw" class="raw-content">
      <div v-html="renderedRawContent"></div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Bulb, Reading, DataAnalysis, Warning, Document, Edit,
  CircleClose, CircleCheck, InfoFilled, CopyDocument,
  FullScreen, Fold, View, ArrowDown, ArrowUp
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'

const props = defineProps({
  questionType: { type: String, default: 'general' },
  depth: { type: String, default: 'standard' },
  sections: { type: Array, default: () => [] },
  citations: { type: Array, default: () => [] },
  rawContent: { type: String, default: '' },
  meta: { type: Object, default: () => ({}) }
})

const md = new MarkdownIt()
const activeNames = ref(['basic'])
const showCitations = ref(false)
const showRaw = ref(false)

// 可折叠的部分（排除tldr）
const collapsibleSections = computed(() => {
  return props.sections.filter(s => s.id !== 'tldr' && hasContent(s.content))
})

// 检查内容是否有效
const hasContent = (content) => {
  if (!content) return false
  if (typeof content === 'string') return content.trim().length > 0
  if (Array.isArray(content)) return content.length > 0
  if (typeof content === 'object') {
    return Object.values(content).some(v => {
      if (typeof v === 'string') return v.trim().length > 0
      if (Array.isArray(v)) return v.length > 0
      return !!v
    })
  }
  return false
}

// 渲染原始Markdown内容
const renderedRawContent = computed(() => {
  return md.render(props.rawContent || '')
})

// 获取问题类型标签
const getTypeLabel = (type) => {
  const labels = {
    concept: '概念解释',
    comparison: '对比分析',
    procedure: '步骤流程',
    code: '代码实现',
    problem: '题目讲解',
    interview: '面试答辩',
    general: '通用问答'
  }
  return labels[type] || '通用问答'
}

// 获取问题类型标签颜色
const getTypeTagType = (type) => {
  const types = {
    concept: 'primary',
    comparison: 'success',
    procedure: 'warning',
    code: 'danger',
    problem: 'info',
    interview: ''
  }
  return types[type] || 'info'
}

// 获取深度标签
const getDepthLabel = (depth) => {
  const labels = {
    brief: '简洁',
    standard: '标准',
    deep: '深度'
  }
  return labels[depth] || '标准'
}

// 获取图标组件
const getIconComponent = (iconName) => {
  const icons = {
    Bulb, Reading, DataAnalysis, Warning, Document, Edit
  }
  return icons[iconName] || Document
}

// 获取部分徽章
const getSectionBadge = (section) => {
  if (section.id === 'pitfalls' && Array.isArray(section.content)) {
    return `${section.content.length}个`
  }
  if (section.id === 'exercises' && Array.isArray(section.content)) {
    return `${section.content.length}题`
  }
  return null
}

// 复制内容
const copyContent = () => {
  navigator.clipboard.writeText(props.rawContent)
  ElMessage.success('已复制到剪贴板')
}

// 展开全部
const expandAll = () => {
  activeNames.value = collapsibleSections.value.map(s => s.id)
}

// 收起全部
const collapseAll = () => {
  activeNames.value = []
}
</script>

<style scoped>
.structured-message {
  padding: 16px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.message-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.confidence {
  margin-left: auto;
  font-size: 12px;
  color: #909399;
}

.sections-container {
  margin-bottom: 16px;
}

/* 一句话总结样式 */
.tldr-section {
  background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 16px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.section-header .el-icon {
  color: #667eea;
  font-size: 18px;
}

.tldr-content {
  font-size: 15px;
  line-height: 1.6;
  color: #303133;
}

/* 折叠面板样式 */
.content-collapse {
  border: none;
}

.content-collapse :deep(.el-collapse-item__header) {
  background: #f9fafb;
  border-radius: 8px;
  padding: 0 16px;
  margin-bottom: 8px;
  border: none;
}

.content-collapse :deep(.el-collapse-item__wrap) {
  border: none;
}

.content-collapse :deep(.el-collapse-item__content) {
  padding: 16px;
  background: #fafafa;
  border-radius: 0 0 8px 8px;
  margin-top: -8px;
  margin-bottom: 8px;
}

.collapse-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}

.collapse-title .el-icon {
  color: #667eea;
}

.collapse-title .el-tag {
  margin-left: 8px;
}

/* 内容块样式 */
.content-block {
  margin-bottom: 16px;
}

.content-block:last-child {
  margin-bottom: 0;
}

.content-block h5 {
  margin: 0 0 8px 0;
  font-size: 13px;
  color: #606266;
  font-weight: 600;
}

.content-block p {
  margin: 0;
  line-height: 1.6;
  color: #303133;
}

.content-block ul {
  margin: 0;
  padding-left: 20px;
}

.content-block li {
  margin-bottom: 4px;
  line-height: 1.5;
}

/* 公式块 */
.formula-block pre {
  background: #f5f7fa;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  font-family: 'Consolas', monospace;
}

/* 代码块 */
.code-block pre {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.code-block code {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  line-height: 1.5;
}

/* 误区样式 */
.pitfall-item {
  margin-bottom: 16px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.pitfall-item:last-child {
  margin-bottom: 0;
}

.pitfall-mistake {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 8px;
  color: #f56c6c;
}

.pitfall-correction {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  color: #67c23a;
}

/* 练习题样式 */
.exercise-item {
  margin-bottom: 16px;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border-left: 3px solid #667eea;
}

.exercise-item:last-child {
  margin-bottom: 0;
}

.exercise-question {
  font-weight: 500;
  margin-bottom: 8px;
}

.exercise-num {
  color: #667eea;
  margin-right: 4px;
}

.exercise-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #909399;
  background: #f5f7fa;
  padding: 8px 12px;
  border-radius: 4px;
}

/* 引用来源 */
.citations-section {
  margin-top: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
}

.citations-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  background: #f5f7fa;
  cursor: pointer;
  font-size: 14px;
  color: #606266;
}

.citations-header:hover {
  background: #ebeef5;
}

.toggle-icon {
  margin-left: auto;
}

.citations-list {
  padding: 12px 16px;
}

.citation-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.citation-item:last-child {
  border-bottom: none;
}

.citation-badge {
  background: #667eea;
  color: #fff;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
}

.citation-source {
  flex: 1;
  font-size: 13px;
}

.citation-score {
  font-size: 12px;
  color: #67c23a;
}

/* 操作栏 */
.message-actions {
  display: flex;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

/* 原始内容 */
.raw-content {
  margin-top: 16px;
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
  line-height: 1.6;
}

.raw-content :deep(pre) {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.raw-content :deep(code) {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
}

.raw-content :deep(pre code) {
  background: transparent;
  padding: 0;
}
</style>
