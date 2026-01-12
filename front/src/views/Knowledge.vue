<template>
  <div class="knowledge-page">
    <div class="page-header">
      <h2 class="page-title">📚 知识库管理</h2>
      <p class="page-subtitle">上传和管理课程相关的文档资料</p>
    </div>
    
    <!-- 上传区域 -->
    <el-card class="upload-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>上传文档</span>
        </div>
      </template>
      
      <el-upload
        class="upload-area"
        drag
        :action="uploadAction"
        :headers="uploadHeaders"
        :data="uploadData"
        :on-success="handleUploadSuccess"
        :on-error="handleUploadError"
        :before-upload="beforeUpload"
        accept=".pdf,.docx,.md,.txt"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="upload-text">
          <div class="title">点击或拖拽文件到此处上传</div>
          <div class="tip">支持PDF、DOCX、Markdown、TXT格式，单个文件不超过100MB</div>
        </div>
      </el-upload>
      
      <el-form :model="uploadForm" label-width="80px" class="upload-form">
        <el-form-item label="文档标题">
          <el-input v-model="uploadForm.title" placeholder="请输入文档标题" />
        </el-form-item>
        
        <el-form-item label="分类">
          <el-input v-model="uploadForm.category" placeholder="如：Python、算法、前端等" />
        </el-form-item>
        
        <el-form-item label="关联课程">
          <el-select v-model="uploadForm.course_id" placeholder="选择关联课程（可选）" clearable>
            <el-option
              v-for="course in courses"
              :key="course.id"
              :label="course.title"
              :value="course.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="描述">
          <el-input
            v-model="uploadForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入文档描述"
          />
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 筛选栏 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filterForm">
        <el-form-item label="分类">
          <el-input v-model="filterForm.category" placeholder="输入分类" clearable @change="loadDocuments" />
        </el-form-item>
        
        <el-form-item label="课程">
          <el-select v-model="filterForm.course_id" placeholder="选择课程" clearable @change="loadDocuments">
            <el-option label="全部课程" :value="null" />
            <el-option
              v-for="course in courses"
              :key="course.id"
              :label="course.title"
              :value="course.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="loadDocuments">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 文档列表 -->
    <el-card class="documents-card" shadow="never">
      <template #header>
        <div class="card-header">
          <span>文档列表</span>
          <el-button type="primary" size="small" @click="loadDocuments">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      
      <el-table :data="documents" stripe>
        <el-table-column prop="title" label="文档标题" min-width="200">
          <template #default="{ row }">
            <div class="doc-title">
              <el-icon>{{ getFileIcon(row.file_type) }}</el-icon>
              <span>{{ row.title }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="category" label="分类" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.category" size="small">{{ row.category }}</el-tag>
            <span v-else class="empty-text">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="file_type" label="文件类型" width="100">
          <template #default="{ row }">
            <el-tag type="info" size="small">{{ row.file_type.toUpperCase() }}</el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="file_size" label="文件大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.file_size) }}
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="create_time" label="上传时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.create_time) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="viewDocument(row)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button type="danger" link @click="deleteDocument(row)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <el-empty v-if="documents.length === 0" description="暂无文档" />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getDocuments, getCourses } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  UploadFilled,
  Search,
  Refresh,
  View,
  Delete,
  Document as DocumentIcon
} from '@element-plus/icons-vue'
import request from '../utils/request'

const uploadForm = ref({
  title: '',
  category: '',
  course_id: null,
  description: ''
})

const filterForm = ref({
  category: '',
  course_id: null
})

const courses = ref([])
const documents = ref([])

const uploadAction = computed(() => {
  return `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'}/knowledge/upload`
})

const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return {
    Authorization: `Bearer ${token}`
  }
})

const uploadData = computed(() => {
  return {
    title: uploadForm.value.title,
    category: uploadForm.value.category,
    course_id: uploadForm.value.course_id,
    description: uploadForm.value.description
  }
})

onMounted(async () => {
  await loadCourses()
  await loadDocuments()
})

const loadCourses = async () => {
  try {
    courses.value = await getCourses()
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

const loadDocuments = async () => {
  try {
    documents.value = await getDocuments({
      category: filterForm.value.category || undefined,
      course_id: filterForm.value.course_id
    })
  } catch (error) {
    console.error('加载文档列表失败:', error)
    ElMessage.error('加载文档列表失败')
  }
}

const beforeUpload = (file) => {
  const allowedTypes = ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'text/markdown', 'text/plain']
  const isAllowed = allowedTypes.includes(file.type) || file.name.endsWith('.md')
  const isLt100M = file.size / 1024 / 1024 < 100
  
  if (!isAllowed) {
    ElMessage.error('只支持PDF、DOCX、Markdown、TXT格式的文件')
    return false
  }
  
  if (!isLt100M) {
    ElMessage.error('文件大小不能超过100MB')
    return false
  }
  
  if (!uploadForm.value.title) {
    ElMessage.warning('请先填写文档标题')
    return false
  }
  
  return true
}

const handleUploadSuccess = (response) => {
  ElMessage.success('上传成功')
  uploadForm.value = {
    title: '',
    category: '',
    course_id: null,
    description: ''
  }
  loadDocuments()
}

const handleUploadError = (error) => {
  console.error('上传失败:', error)
  ElMessage.error('上传失败')
}

const viewDocument = (doc) => {
  ElMessage.info('文档预览功能开发中...')
}

const deleteDocument = async (doc) => {
  try {
    await ElMessageBox.confirm('确定要删除这个文档吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await request.delete(`/knowledge/documents/${doc.id}`)
    ElMessage.success('删除成功')
    loadDocuments()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

const getFileIcon = (fileType) => {
  const icons = {
    pdf: '📄',
    docx: '📝',
    md: '📋',
    txt: '📃'
  }
  return icons[fileType] || '📄'
}

const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i]
}

const getStatusType = (status) => {
  const types = {
    0: 'info',
    1: 'success',
    2: 'warning'
  }
  return types[status] || 'info'
}

const getStatusText = (status) => {
  const texts = {
    0: '禁用',
    1: '启用',
    2: '处理中'
  }
  return texts[status] || '未知'
}

const formatTime = (timeStr) => {
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.knowledge-page {
  max-width: 1400px;
  margin: 0 auto;
}

.page-header {
  text-align: center;
  margin-bottom: 30px;
}

.page-title {
  margin: 0 0 10px 0;
  font-size: 32px;
  font-weight: 600;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.page-subtitle {
  margin: 0;
  color: #909399;
  font-size: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 上传区域 */
.upload-card {
  margin-bottom: 20px;
}

.upload-area {
  margin-bottom: 20px;
}

.upload-area :deep(.el-upload-dragger) {
  padding: 40px;
}

.upload-icon {
  font-size: 60px;
  color: #52c41a;
  margin-bottom: 15px;
}

.upload-text .title {
  font-size: 16px;
  color: #303133;
  margin-bottom: 8px;
}

.upload-text .tip {
  font-size: 14px;
  color: #909399;
}

.upload-form {
  margin-top: 20px;
}

/* 筛选栏 */
.filter-card {
  margin-bottom: 20px;
}

/* 文档列表 */
.documents-card {
  min-height: 400px;
}

.doc-title {
  display: flex;
  align-items: center;
  gap: 8px;
}

.empty-text {
  color: #c0c4cc;
}
</style>
