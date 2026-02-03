<template>
  <div class="notes-page">
    <el-row :gutter="20">
      <!-- 左侧：笔记列表 -->
      <el-col :span="8">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📝 我的笔记</span>
              <el-button type="primary" size="small" @click="createNewNote">+ 新建</el-button>
            </div>
          </template>

          <el-input v-model="searchKeyword" placeholder="搜索笔记..." prefix-icon="Search" style="margin-bottom: 15px;" />

          <div class="notes-list" v-loading="loading">
            <div
              v-for="note in filteredNotes"
              :key="note.id"
              class="note-item"
              :class="{ active: selectedNote?.id === note.id }"
              @click="selectNote(note)"
            >
              <div class="note-title">{{ note.title }}</div>
              <div class="note-meta">
                <el-tag size="small" :type="getNoteTypeColor(note.note_type)">
                  {{ getNoteTypeText(note.note_type) }}
                </el-tag>
                <span class="note-time">{{ formatDate(note.update_time) }}</span>
              </div>
              <div v-if="note.ai_tags && note.ai_tags.length" class="note-ai-tags">
                <el-tag v-for="tag in note.ai_tags.slice(0, 3)" :key="tag.name" size="small" type="info" effect="plain">
                  {{ tag.name }}
                </el-tag>
              </div>
            </div>

            <el-empty v-if="notes.length === 0" description="暂无笔记，点击新建开始记录" />
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：笔记编辑器 -->
      <el-col :span="16">
        <el-card v-if="selectedNote">
          <template #header>
            <div class="card-header">
              <el-input v-model="selectedNote.title" placeholder="笔记标题" style="width: 300px;" />
              <el-space>
                <el-select v-model="selectedNote.note_type" style="width: 120px;">
                  <el-option label="普通笔记" value="text" />
                  <el-option label="思维导图" value="mindmap" />
                  <el-option label="摘要" value="summary" />
                  <el-option label="问题" value="question" />
                </el-select>
                <el-button type="primary" @click="saveNote" :loading="saving">保存</el-button>
                <el-button type="danger" @click="deleteNote">删除</el-button>
              </el-space>
            </div>
          </template>

          <el-form label-width="80px">
            <el-form-item label="关联课程">
              <el-select v-model="selectedNote.course_id" placeholder="选择课程（可选）" style="width: 100%;">
                <el-option v-for="course in courses" :key="course.id" :label="course.title" :value="course.id" />
              </el-select>
            </el-form-item>

            <el-form-item label="标签">
              <el-input v-model="selectedNote.tags" placeholder="用逗号分隔，如：数学,公式,重点" />
            </el-form-item>

            <el-form-item label="内容">
              <el-input
                v-model="selectedNote.content"
                type="textarea"
                :rows="12"
                placeholder="开始记录你的学习笔记..."
              />
            </el-form-item>
          </el-form>

          <!-- AI增强功能区 -->
          <el-divider content-position="left">AI 智能助手</el-divider>
          <div class="ai-features">
            <el-space wrap>
              <el-dropdown @command="handleSummarize">
                <el-button type="success" :loading="aiLoading.summarize">
                  📋 AI摘要 <el-icon class="el-icon--right"><arrow-down /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="brief">简短摘要 (50字)</el-dropdown-item>
                    <el-dropdown-item command="standard">标准摘要 (200字)</el-dropdown-item>
                    <el-dropdown-item command="detailed">详细摘要 (500字)</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>

              <el-dropdown @command="handleOptimize">
                <el-button type="warning" :loading="aiLoading.optimize">
                  ✨ AI优化 <el-icon class="el-icon--right"><arrow-down /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="clarity">清晰度优化</el-dropdown-item>
                    <el-dropdown-item command="completeness">完整性补充</el-dropdown-item>
                    <el-dropdown-item command="style">风格调整</el-dropdown-item>
                    <el-dropdown-item command="structure">结构重组</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>

              <el-button type="info" @click="handleGenerateTags" :loading="aiLoading.tags">
                🏷️ AI标签
              </el-button>

              <el-button type="primary" @click="handleGenerateMindmap" :loading="aiLoading.mindmap">
                🧠 思维导图
              </el-button>
            </el-space>
          </div>

          <!-- AI摘要结果展示 -->
          <el-card v-if="summaryResult" class="ai-result-card" shadow="hover">
            <template #header>
              <div class="ai-result-header">
                <span>📋 AI摘要</span>
                <el-button size="small" text @click="summaryResult = null">关闭</el-button>
              </div>
            </template>
            <div class="summary-content">{{ summaryResult.summary }}</div>
            <div v-if="summaryResult.key_points && summaryResult.key_points.length" class="key-points">
              <strong>关键点：</strong>
              <ul>
                <li v-for="(point, idx) in summaryResult.key_points" :key="idx">{{ point }}</li>
              </ul>
            </div>
            <div v-if="summaryResult.keywords && summaryResult.keywords.length" class="keywords">
              <strong>关键词：</strong>
              <el-tag v-for="kw in summaryResult.keywords" :key="kw" size="small" style="margin-right: 5px;">{{ kw }}</el-tag>
            </div>
            <div v-if="summaryResult.reading_time" class="reading-time">
              预计阅读时间：{{ summaryResult.reading_time }}
            </div>
          </el-card>

          <!-- AI优化结果展示 -->
          <el-card v-if="optimizeResult" class="ai-result-card" shadow="hover">
            <template #header>
              <div class="ai-result-header">
                <span>✨ AI优化结果</span>
                <el-space>
                  <el-button size="small" type="primary" @click="applyOptimized">应用优化</el-button>
                  <el-button size="small" text @click="optimizeResult = null">关闭</el-button>
                </el-space>
              </div>
            </template>
            <el-tabs>
              <el-tab-pane label="优化后内容">
                <div class="optimized-content">{{ optimizeResult.optimized }}</div>
              </el-tab-pane>
              <el-tab-pane label="修改记录" v-if="optimizeResult.changes && optimizeResult.changes.length">
                <div v-for="(change, idx) in optimizeResult.changes" :key="idx" class="change-item">
                  <el-tag :type="getChangeTypeColor(change.type)" size="small">{{ change.type }}</el-tag>
                  <span>{{ change.content }}</span>
                </div>
              </el-tab-pane>
              <el-tab-pane label="建议" v-if="optimizeResult.suggestions && optimizeResult.suggestions.length">
                <ul>
                  <li v-for="(sug, idx) in optimizeResult.suggestions" :key="idx">{{ sug }}</li>
                </ul>
              </el-tab-pane>
            </el-tabs>
          </el-card>

          <!-- AI标签结果展示 -->
          <el-card v-if="tagsResult" class="ai-result-card" shadow="hover">
            <template #header>
              <div class="ai-result-header">
                <span>🏷️ AI生成标签</span>
                <el-space>
                  <el-button size="small" type="primary" @click="applyTags">应用标签</el-button>
                  <el-button size="small" text @click="tagsResult = null">关闭</el-button>
                </el-space>
              </div>
            </template>
            <div class="tags-list">
              <el-tag
                v-for="tag in tagsResult.tags"
                :key="tag.name"
                :type="getTagTypeColor(tag.type)"
                effect="plain"
                style="margin: 5px;"
              >
                {{ tag.name }}
                <span class="tag-confidence">({{ Math.round(tag.confidence * 100) }}%)</span>
              </el-tag>
            </div>
            <div v-if="tagsResult.knowledge_points && tagsResult.knowledge_points.length" class="knowledge-points">
              <strong>知识点：</strong>
              <span v-for="(kp, idx) in tagsResult.knowledge_points" :key="idx">
                {{ kp }}{{ idx < tagsResult.knowledge_points.length - 1 ? '、' : '' }}
              </span>
            </div>
          </el-card>
        </el-card>

        <el-card v-else class="empty-state">
          <el-empty description="选择左侧笔记查看，或创建新笔记">
            <el-button type="primary" @click="createNewNote">创建第一篇笔记</el-button>
          </el-empty>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import {
  getNotes, createNote, updateNote, deleteNote as deleteNoteAPI, getCourses,
  summarizeNote, optimizeNote, generateNoteTags, generateNoteMindmap, applyOptimizedContent
} from '../api'

const router = useRouter()

const notes = ref([])
const selectedNote = ref(null)
const courses = ref([])
const searchKeyword = ref('')
const loading = ref(false)
const saving = ref(false)

// AI功能状态
const aiLoading = ref({
  summarize: false,
  optimize: false,
  tags: false,
  mindmap: false
})

// AI结果
const summaryResult = ref(null)
const optimizeResult = ref(null)
const tagsResult = ref(null)
const mindmapResult = ref(null)

const filteredNotes = computed(() => {
  if (!searchKeyword.value) return notes.value
  return notes.value.filter(n =>
    n.title.toLowerCase().includes(searchKeyword.value.toLowerCase()) ||
    n.content.toLowerCase().includes(searchKeyword.value.toLowerCase())
  )
})

onMounted(async () => {
  await Promise.all([
    loadNotes(),
    loadCourses()
  ])
})

const loadNotes = async () => {
  try {
    loading.value = true
    notes.value = await getNotes()
  } catch (error) {
    ElMessage.error('加载笔记失败')
  } finally {
    loading.value = false
  }
}

const loadCourses = async () => {
  try {
    courses.value = await getCourses()
  } catch (error) {
    console.error('加载课程失败:', error)
  }
}

const selectNote = (note) => {
  selectedNote.value = { ...note }
  // 清空AI结果
  summaryResult.value = null
  optimizeResult.value = null
  tagsResult.value = null
  mindmapResult.value = null
}

const createNewNote = () => {
  selectedNote.value = {
    title: '新笔记',
    content: '',
    note_type: 'text',
    course_id: null,
    chapter_id: null,
    tags: '',
    is_public: false
  }
  // 清空AI结果
  summaryResult.value = null
  optimizeResult.value = null
  tagsResult.value = null
  mindmapResult.value = null
}

const saveNote = async () => {
  if (!selectedNote.value.title.trim()) {
    ElMessage.warning('请输入笔记标题')
    return
  }

  try {
    saving.value = true
    if (selectedNote.value.id) {
      await updateNote(selectedNote.value.id, selectedNote.value)
      ElMessage.success('保存成功')
    } else {
      const newNote = await createNote(selectedNote.value)
      selectedNote.value.id = newNote.id
      ElMessage.success('创建成功')
    }
    await loadNotes()
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const deleteNote = async () => {
  try {
    await ElMessageBox.confirm('确定要删除这篇笔记吗？', '提示', { type: 'warning' })
    await deleteNoteAPI(selectedNote.value.id)
    ElMessage.success('删除成功')
    selectedNote.value = null
    await loadNotes()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// AI功能处理
const handleSummarize = async (level) => {
  if (!selectedNote.value?.id) {
    ElMessage.warning('请先保存笔记')
    return
  }
  try {
    aiLoading.value.summarize = true
    summaryResult.value = await summarizeNote(selectedNote.value.id, {
      summary_level: level,
      format: 'bullet'
    })

    // 检查是否使用了降级方案
    if (summaryResult.value.fallback) {
      ElMessage.warning('摘要生成使用了降级方案，结果可能不够准确')
    } else if (summaryResult.value.error) {
      ElMessage.warning(`摘要生成部分成功: ${summaryResult.value.error}`)
    } else {
      ElMessage.success('摘要生成成功')
    }
  } catch (error) {
    console.error('摘要生成失败:', error)
    const errorMsg = error.response?.data?.detail || error.message || '生成摘要失败'
    ElMessage.error({
      message: `生成摘要失败: ${errorMsg}`,
      duration: 5000,
      showClose: true
    })
  } finally {
    aiLoading.value.summarize = false
  }
}

const handleOptimize = async (type) => {
  if (!selectedNote.value?.id) {
    ElMessage.warning('请先保存笔记')
    return
  }
  try {
    aiLoading.value.optimize = true
    optimizeResult.value = await optimizeNote(selectedNote.value.id, {
      optimize_type: type,
      target_style: 'academic',
      keep_original: true
    })

    if (optimizeResult.value.error) {
      ElMessage.warning(`优化部分成功: ${optimizeResult.value.error}`)
    } else {
      ElMessage.success('优化完成')
    }
  } catch (error) {
    console.error('优化失败:', error)
    const errorMsg = error.response?.data?.detail || error.message || '优化失败'
    ElMessage.error({
      message: `优化失败: ${errorMsg}`,
      duration: 5000,
      showClose: true
    })
  } finally {
    aiLoading.value.optimize = false
  }
}

const handleGenerateTags = async () => {
  if (!selectedNote.value?.id) {
    ElMessage.warning('请先保存笔记')
    return
  }
  try {
    aiLoading.value.tags = true
    tagsResult.value = await generateNoteTags(selectedNote.value.id, {
      tag_count: 5,
      tag_type: 'auto'
    })
    ElMessage.success('标签生成成功')
  } catch (error) {
    ElMessage.error('生成标签失败')
  } finally {
    aiLoading.value.tags = false
  }
}

const handleGenerateMindmap = async () => {
  if (!selectedNote.value?.id) {
    ElMessage.warning('请先保存笔记')
    return
  }
  try {
    aiLoading.value.mindmap = true
    const result = await generateNoteMindmap(selectedNote.value.id, {
      map_type: 'hierarchy',
      max_depth: 3
    })

    // 将思维导图数据保存到localStorage，然后跳转到思维导图工作室
    if (result.map_data) {
      const mindmapData = {
        name: selectedNote.value.title || '笔记思维导图',
        children: result.map_data.nodes.filter(n => n.parent === 'root').map(node =>
          buildMindmapTree(node, result.map_data.nodes)
        )
      }

      // 保存到localStorage供思维导图工作室使用
      localStorage.setItem('mindmap_from_note', JSON.stringify({
        data: mindmapData,
        format: 'json',
        source: 'note',
        noteTitle: selectedNote.value.title
      }))

      ElMessage.success('思维导图已生成，正在跳转到思维导图工作室...')

      // 跳转到思维导图工作室
      setTimeout(() => {
        router.push('/mindmap-studio')
      }, 500)
    }
  } catch (error) {
    ElMessage.error('生成思维导图失败')
  } finally {
    aiLoading.value.mindmap = false
  }
}

// 构建思维导图树结构
const buildMindmapTree = (node, allNodes) => {
  const children = allNodes.filter(n => n.parent === node.id)
  const treeNode = {
    name: node.label,
    nodeType: 'normal',
    collapsed: false
  }

  if (children.length > 0) {
    treeNode.children = children.map(child => buildMindmapTree(child, allNodes))
  }

  return treeNode
}

const applyOptimized = async () => {
  if (!optimizeResult.value?.optimized) return
  try {
    await applyOptimizedContent(selectedNote.value.id)
    selectedNote.value.content = optimizeResult.value.optimized
    optimizeResult.value = null
    ElMessage.success('已应用优化内容')
    await loadNotes()
  } catch (error) {
    ElMessage.error('应用失败')
  }
}

const applyTags = () => {
  if (!tagsResult.value?.tags) return
  const tagNames = tagsResult.value.tags.map(t => t.name).join(',')
  selectedNote.value.tags = tagNames
  tagsResult.value = null
  ElMessage.success('已应用标签')
}

const formatDate = (dateStr) => {
  const date = new Date(dateStr)
  const now = new Date()
  const diff = now - date

  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return Math.floor(diff / 60000) + '分钟前'
  if (diff < 86400000) return Math.floor(diff / 3600000) + '小时前'
  return date.toLocaleDateString()
}

const getNoteTypeText = (type) => {
  const map = { text: '普通', mindmap: '导图', summary: '摘要', question: '问题' }
  return map[type] || type
}

const getNoteTypeColor = (type) => {
  const map = { text: '', mindmap: 'success', summary: 'warning', question: 'danger' }
  return map[type] || ''
}

const getChangeTypeColor = (type) => {
  const map = { '补充': 'success', '优化': 'warning', '修正': 'danger' }
  return map[type] || 'info'
}

const getTagTypeColor = (type) => {
  const map = { knowledge: 'primary', concept: 'success', difficulty: 'warning' }
  return map[type] || 'info'
}
</script>

<style scoped>
.notes-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.notes-list {
  max-height: 600px;
  overflow-y: auto;
}

.note-item {
  padding: 12px;
  border-bottom: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}

.note-item:hover {
  background: #f5f7fa;
}

.note-item.active {
  background: #e6f7ff;
  border-left: 3px solid #1890ff;
}

.note-title {
  font-weight: 500;
  margin-bottom: 5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.note-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: #909399;
}

.note-ai-tags {
  margin-top: 5px;
}

.empty-state {
  min-height: 500px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.ai-features {
  margin: 15px 0;
}

.ai-result-card {
  margin-top: 15px;
}

.ai-result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.summary-content {
  line-height: 1.8;
  margin-bottom: 15px;
}

.key-points ul {
  margin: 10px 0;
  padding-left: 20px;
}

.keywords {
  margin: 10px 0;
}

.reading-time {
  color: #909399;
  font-size: 12px;
  margin-top: 10px;
}

.optimized-content {
  line-height: 1.8;
  white-space: pre-wrap;
}

.change-item {
  margin: 10px 0;
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.tags-list {
  margin-bottom: 15px;
}

.tag-confidence {
  font-size: 10px;
  color: #909399;
}

.knowledge-points {
  margin-top: 10px;
  color: #606266;
}

.mindmap-container {
  padding: 10px;
}

.mindmap-tree {
  margin-bottom: 15px;
}

.mindmap-node {
  margin: 8px 0;
}

.mindmap-summary {
  color: #606266;
  font-size: 14px;
  border-top: 1px solid #eee;
  padding-top: 10px;
}
</style>
