<template>
  <div class="blog-container">
    <el-card class="header-card">
      <div class="header-content">
        <div>
          <h2>📝 博客生成</h2>
          <p class="subtitle">从聊天历史自动生成学习博客</p>
        </div>
        <el-button type="primary" size="large" @click="showGenerateDialog = true">
          <el-icon><Plus /></el-icon>
          生成新博客
        </el-button>
      </div>
    </el-card>

    <!-- 博客列表 -->
    <el-card class="list-card" v-loading="loading">
      <template #header>
        <div class="card-header">
          <span>我的博客</span>
          <el-tag>共 {{ blogs.length }} 篇</el-tag>
        </div>
      </template>

      <el-empty v-if="blogs.length === 0" description="还没有博客，快去生成一篇吧！" />

      <div class="blog-list" v-else>
        <div class="blog-item" v-for="blog in blogs" :key="blog.id">
          <div class="blog-header">
            <h3>{{ blog.title }}</h3>
            <el-tag :type="blog.status === 'published' ? 'success' : 'info'">
              {{ blog.status === 'published' ? '已发布' : '草稿' }}
            </el-tag>
          </div>

          <div class="blog-meta">
            <span><el-icon><Clock /></el-icon> {{ formatDate(blog.create_time) }}</span>
            <span><el-icon><Document /></el-icon> {{ blog.word_count }} 字</span>
          </div>

          <div class="blog-preview">
            {{ getPreview(blog.content_md) }}
          </div>

          <div class="blog-actions">
            <el-button size="small" @click="viewBlog(blog)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button size="small" @click="generatePodcast(blog)">
              <el-icon><Microphone /></el-icon>
              生成播客
            </el-button>
            <el-button size="small" type="danger" @click="deleteBlog(blog.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 生成博客对话框 -->
    <el-dialog
      v-model="showGenerateDialog"
      title="生成博客"
      width="600px"
    >
      <el-form :model="generateForm" label-width="100px">
        <el-form-item label="对话ID">
          <el-input
            v-model="generateForm.conversation_id"
            placeholder="请输入对话会话ID"
          />
          <div class="form-tip">从聊天页面复制对话ID</div>
        </el-form-item>

        <el-form-item label="博客风格">
          <el-select v-model="generateForm.style" style="width: 100%">
            <el-option label="教程式" value="tutorial" />
            <el-option label="总结式" value="summary" />
            <el-option label="深度分析" value="deep_dive" />
          </el-select>
        </el-form-item>

        <el-form-item label="语言">
          <el-radio-group v-model="generateForm.language">
            <el-radio label="zh">中文</el-radio>
            <el-radio label="en">英文</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" @click="generateBlog" :loading="generating">
          生成博客
        </el-button>
      </template>
    </el-dialog>

    <!-- 查看博客对话框 -->
    <el-dialog
      v-model="showViewDialog"
      :title="currentBlog?.title"
      width="80%"
      top="5vh"
    >
      <div class="blog-content" v-html="renderMarkdown(currentBlog?.content_md || '')"></div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Clock, Document, View, Microphone, Delete } from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt()

const API_BASE = 'http://localhost:8000/api/v1'

const loading = ref(false)
const generating = ref(false)
const blogs = ref([])
const showGenerateDialog = ref(false)
const showViewDialog = ref(false)
const currentBlog = ref(null)

const generateForm = ref({
  conversation_id: '',
  style: 'tutorial',
  language: 'zh'
})

// 获取token
const getToken = () => localStorage.getItem('token')

// 获取博客列表
const fetchBlogs = async () => {
  loading.value = true
  try {
    const response = await axios.get(`${API_BASE}/blog/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    blogs.value = response.data.blogs || []
  } catch (error) {
    ElMessage.error('获取博客列表失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

// 生成博客
const generateBlog = async () => {
  if (!generateForm.value.conversation_id) {
    ElMessage.warning('请输入对话ID')
    return
  }

  generating.value = true
  try {
    const response = await axios.post(
      `${API_BASE}/blog/generate_from_chat`,
      generateForm.value,
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )

    ElMessage.success('博客生成成功!')
    showGenerateDialog.value = false
    generateForm.value.conversation_id = ''
    await fetchBlogs()
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    generating.value = false
  }
}

// 查看博客
const viewBlog = (blog) => {
  currentBlog.value = blog
  showViewDialog.value = true
}

// 生成播客
const generatePodcast = async (blog) => {
  try {
    await ElMessageBox.confirm('确定要从这篇博客生成播客吗?', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })

    const response = await axios.post(
      `${API_BASE}/podcast/generate_from_blog`,
      {
        blog_id: blog.id,
        style: 'lecture',
        language: 'zh',
        speed: 'normal'
      },
      { headers: { Authorization: `Bearer ${getToken()}` } }
    )

    ElMessage.success('播客生成成功!请前往播客页面查看')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('生成播客失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 删除博客
const deleteBlog = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这篇博客吗?', '警告', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await axios.delete(`${API_BASE}/blog/${id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    ElMessage.success('删除成功')
    await fetchBlogs()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// 格式化日期
const formatDate = (dateStr) => {
  return new Date(dateStr).toLocaleString('zh-CN')
}

// 获取预览文本
const getPreview = (markdown) => {
  const text = markdown.replace(/[#*`\[\]]/g, '').substring(0, 150)
  return text + (markdown.length > 150 ? '...' : '')
}

// 渲染Markdown
const renderMarkdown = (markdown) => {
  return md.render(markdown)
}

onMounted(() => {
  fetchBlogs()
})
</script>

<style scoped>
.blog-container {
  max-width: 1200px;
  margin: 0 auto;
}

.header-card {
  margin-bottom: 20px;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-content h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
}

.subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.list-card {
  min-height: 400px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.blog-list {
  display: grid;
  gap: 16px;
}

.blog-item {
  padding: 20px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  transition: all 0.3s;
}

.blog-item:hover {
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  border-color: #52c41a;
}

.blog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.blog-header h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.blog-meta {
  display: flex;
  gap: 20px;
  margin-bottom: 12px;
  color: #909399;
  font-size: 14px;
}

.blog-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.blog-preview {
  color: #606266;
  line-height: 1.6;
  margin-bottom: 16px;
}

.blog-actions {
  display: flex;
  gap: 8px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.blog-content {
  padding: 20px;
  line-height: 1.8;
  font-size: 16px;
}

.blog-content :deep(h1),
.blog-content :deep(h2),
.blog-content :deep(h3) {
  margin-top: 24px;
  margin-bottom: 16px;
}

.blog-content :deep(p) {
  margin-bottom: 16px;
}

.blog-content :deep(code) {
  background-color: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Courier New', monospace;
}

.blog-content :deep(pre) {
  background-color: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}
</style>
