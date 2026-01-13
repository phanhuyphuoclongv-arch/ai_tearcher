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
                :rows="15"
                placeholder="开始记录你的学习笔记..."
              />
            </el-form-item>
          </el-form>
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { getNotes, createNote, updateNote, deleteNote as deleteNoteAPI, getCourses } from '../api'

const notes = ref([])
const selectedNote = ref(null)
const courses = ref([])
const searchKeyword = ref('')
const loading = ref(false)
const saving = ref(false)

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

.empty-state {
  min-height: 500px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
