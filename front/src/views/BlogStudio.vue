<template>
  <div class="blog-studio">
    <!-- 顶部标题区 -->
    <div class="studio-header">
      <div class="header-left">
        <h1 class="studio-title">
          <el-icon class="title-icon"><Edit /></el-icon>
          博客工作室
        </h1>
        <p class="studio-subtitle">AI智能生成博客，一键发布到多个平台</p>
      </div>
      <div class="header-right">
        <el-button type="primary" size="large" @click="openCreateDialog">
          <el-icon><Plus /></el-icon>
          创建博客
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="studio-content">
      <!-- 左侧：博客列表 -->
      <div class="blog-list-panel">
        <div class="panel-header">
          <span class="panel-title">我的博客</span>
          <el-tag type="success">{{ blogs.length }} 篇</el-tag>
        </div>

        <div class="filter-bar">
          <el-input v-model="searchQuery" placeholder="搜索博客..." clearable size="small">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </div>

        <el-scrollbar class="blog-scrollbar">
          <div v-if="loading" class="loading-state">
            <el-icon class="loading-icon"><Loading /></el-icon>
            <span>加载中...</span>
          </div>

          <el-empty v-else-if="filteredBlogs.length === 0" description="暂无博客" />

          <div v-else class="blog-items">
            <div
              v-for="blog in filteredBlogs"
              :key="blog.id"
              :class="['blog-item', { active: currentBlog?.id === blog.id }]"
              @click="selectBlog(blog)"
            >
              <div class="item-cover">
                <el-icon class="cover-icon"><Document /></el-icon>
              </div>
              <div class="item-info">
                <h4 class="item-title">{{ blog.title }}</h4>
                <div class="item-meta">
                  <span><el-icon><Clock /></el-icon> {{ formatDate(blog.create_time) }}</span>
                </div>
                <div class="item-tags">
                  <el-tag v-for="tag in (blog.tags || []).slice(0, 3)" :key="tag" size="small" type="info">
                    {{ tag }}
                  </el-tag>
                </div>
              </div>
            </div>
          </div>
        </el-scrollbar>
      </div>

      <!-- 右侧：博客详情和发布 -->
      <div class="blog-detail-panel">
        <div v-if="!currentBlog" class="empty-detail">
          <el-icon class="empty-icon"><Edit /></el-icon>
          <h3>选择一篇博客查看详情</h3>
          <p>或者创建一篇新的博客</p>
          <el-button type="primary" @click="openCreateDialog">
            <el-icon><Plus /></el-icon>
            创建博客
          </el-button>
        </div>

        <template v-else>
          <!-- 博客预览区 -->
          <div class="blog-preview-section">
            <div class="preview-header">
              <h2 class="blog-title">{{ currentBlog.title }}</h2>
              <div class="blog-meta">
                <el-tag size="small">{{ currentBlog.style || '教程' }}</el-tag>
                <span class="meta-date">
                  <el-icon><Calendar /></el-icon>
                  {{ formatDate(currentBlog.create_time) }}
                </span>
              </div>
            </div>

            <el-tabs v-model="previewTab" class="preview-tabs">
              <el-tab-pane label="预览" name="preview">
                <div class="markdown-preview" v-html="renderMarkdown(currentBlog.content)"></div>
              </el-tab-pane>
              <el-tab-pane label="Markdown" name="markdown">
                <el-input
                  v-model="editContent"
                  type="textarea"
                  :rows="20"
                  placeholder="博客内容..."
                  class="markdown-editor"
                />
              </el-tab-pane>
            </el-tabs>
          </div>

          <!-- 多平台发布区 -->
          <div class="publish-section">
            <div class="section-header">
              <h3><el-icon><Share /></el-icon> 多平台发布</h3>
              <el-button type="primary" size="small" @click="publishToSelected" :loading="publishing" :disabled="selectedPlatforms.length === 0">
                <el-icon><Promotion /></el-icon>
                一键发布 ({{ selectedPlatforms.length }})
              </el-button>
            </div>

            <div class="platform-grid">
              <div
                v-for="platform in platforms"
                :key="platform.id"
                :class="['platform-card', { selected: selectedPlatforms.includes(platform.id), configured: platform.configured }]"
                @click="togglePlatform(platform.id)"
              >
                <div class="platform-icon" :style="{ background: platform.color }">
                  <span class="icon-text">{{ platform.icon }}</span>
                </div>
                <div class="platform-info">
                  <span class="platform-name">{{ platform.name }}</span>
                  <span class="platform-status">
                    <el-icon v-if="platform.configured" color="#52c41a"><CircleCheck /></el-icon>
                    <el-icon v-else color="#909399"><Warning /></el-icon>
                    {{ platform.configured ? '已配置' : '未配置' }}
                  </span>
                </div>
                <el-checkbox v-model="selectedPlatforms" :label="platform.id" @click.stop />
              </div>
            </div>

            <!-- 发布状态 -->
            <div v-if="publishResults.length > 0" class="publish-results">
              <h4>发布结果</h4>
              <div class="result-list">
                <div v-for="result in publishResults" :key="result.platform" :class="['result-item', result.status]">
                  <span class="result-platform">{{ getPlatformName(result.platform) }}</span>
                  <span class="result-status">
                    <el-icon v-if="result.status === 'success'"><CircleCheck /></el-icon>
                    <el-icon v-else-if="result.status === 'error'"><CircleClose /></el-icon>
                    <el-icon v-else class="is-loading"><Loading /></el-icon>
                    {{ result.message }}
                  </span>
                  <a v-if="result.url" :href="result.url" target="_blank" class="result-link">查看</a>
                </div>
              </div>
            </div>
          </div>

          <!-- 操作按钮 -->
          <div class="action-buttons">
            <el-button @click="downloadBlog">
              <el-icon><Download /></el-icon>
              下载
            </el-button>
            <el-button @click="copyContent">
              <el-icon><CopyDocument /></el-icon>
              复制
            </el-button>
            <el-button @click="openSettingsDialog">
              <el-icon><Setting /></el-icon>
              平台设置
            </el-button>
            <el-button type="danger" @click="deleteBlog(currentBlog.id)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </template>
      </div>
    </div>

    <!-- 创建博客对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建新博客" width="600px" :close-on-click-modal="false">
      <el-form :model="createForm" label-width="100px" class="create-form">
        <el-form-item label="内容来源">
          <el-radio-group v-model="createForm.sourceType">
            <el-radio-button label="chat">
              <el-icon><ChatDotRound /></el-icon> 对话记录
            </el-radio-button>
            <el-radio-button label="document">
              <el-icon><Document /></el-icon> 文档
            </el-radio-button>
            <el-radio-button label="custom">
              <el-icon><Edit /></el-icon> 自定义
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item v-if="createForm.sourceType === 'chat'" label="对话ID">
          <el-input v-model="createForm.sourceId" placeholder="请输入对话会话ID" />
        </el-form-item>

        <el-form-item v-if="createForm.sourceType === 'document'" label="文档ID">
          <el-input v-model="createForm.sourceId" placeholder="请输入文档ID" />
        </el-form-item>

        <el-form-item v-if="createForm.sourceType === 'custom'" label="主题">
          <el-input v-model="createForm.topic" placeholder="请输入博客主题" />
        </el-form-item>

        <el-form-item v-if="createForm.sourceType === 'custom'" label="内容要点">
          <el-input v-model="createForm.content" type="textarea" :rows="4" placeholder="请输入内容要点..." />
        </el-form-item>

        <el-form-item label="博客风格">
          <el-select v-model="createForm.style" style="width: 100%">
            <el-option label="教程式 - 步骤清晰" value="tutorial" />
            <el-option label="技术分析 - 深度解读" value="technical" />
            <el-option label="经验分享 - 实战总结" value="experience" />
            <el-option label="入门指南 - 通俗易懂" value="beginner" />
            <el-option label="对比评测 - 客观分析" value="comparison" />
          </el-select>
        </el-form-item>

        <el-form-item label="目标语言">
          <el-radio-group v-model="createForm.language">
            <el-radio label="zh">中文</el-radio>
            <el-radio label="en">英文</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="createBlog" :loading="creating">
          <el-icon><MagicStick /></el-icon>
          生成博客
        </el-button>
      </template>
    </el-dialog>

    <!-- 平台设置对话框 -->
    <el-dialog v-model="showSettingsDialog" title="平台配置" width="700px">
      <el-tabs v-model="settingsTab">
        <el-tab-pane v-for="platform in platforms" :key="platform.id" :label="platform.name" :name="platform.id">
          <div class="platform-settings">
            <el-alert v-if="!platform.configured" type="warning" :closable="false" show-icon>
              {{ platform.name }} 尚未配置，请填写以下信息以启用自动发布
            </el-alert>

            <el-form :model="platformConfigs[platform.id]" label-width="120px" class="settings-form">
              <template v-if="platform.id === 'csdn'">
                <el-form-item label="Cookie">
                  <el-input v-model="platformConfigs.csdn.cookie" type="textarea" :rows="3" placeholder="请输入CSDN的Cookie" />
                </el-form-item>
                <el-form-item label="文章分类">
                  <el-select v-model="platformConfigs.csdn.category" style="width: 100%">
                    <el-option label="人工智能" value="ai" />
                    <el-option label="后端开发" value="backend" />
                    <el-option label="前端开发" value="frontend" />
                    <el-option label="数据库" value="database" />
                  </el-select>
                </el-form-item>
              </template>

              <template v-else-if="platform.id === 'juejin'">
                <el-form-item label="Cookie">
                  <el-input v-model="platformConfigs.juejin.cookie" type="textarea" :rows="3" placeholder="请输入掘金的Cookie" />
                </el-form-item>
                <el-form-item label="文章分类">
                  <el-select v-model="platformConfigs.juejin.category" style="width: 100%">
                    <el-option label="前端" value="frontend" />
                    <el-option label="后端" value="backend" />
                    <el-option label="人工智能" value="ai" />
                    <el-option label="开发工具" value="tools" />
                  </el-select>
                </el-form-item>
              </template>

              <template v-else-if="platform.id === 'notion'">
                <el-form-item label="API Token">
                  <el-input v-model="platformConfigs.notion.token" placeholder="请输入Notion Integration Token" />
                </el-form-item>
                <el-form-item label="Database ID">
                  <el-input v-model="platformConfigs.notion.databaseId" placeholder="请输入目标Database ID" />
                </el-form-item>
              </template>

              <template v-else-if="platform.id === 'github'">
                <el-form-item label="Personal Token">
                  <el-input v-model="platformConfigs.github.token" placeholder="请输入GitHub Personal Access Token" />
                </el-form-item>
                <el-form-item label="仓库">
                  <el-input v-model="platformConfigs.github.repo" placeholder="username/repo-name" />
                </el-form-item>
                <el-form-item label="分支">
                  <el-input v-model="platformConfigs.github.branch" placeholder="main" />
                </el-form-item>
                <el-form-item label="文件路径">
                  <el-input v-model="platformConfigs.github.path" placeholder="_posts/" />
                </el-form-item>
              </template>

              <template v-else-if="platform.id === 'telegram'">
                <el-form-item label="Bot Token">
                  <el-input v-model="platformConfigs.telegram.botToken" placeholder="请输入Telegram Bot Token" />
                </el-form-item>
                <el-form-item label="频道ID">
                  <el-input v-model="platformConfigs.telegram.channelId" placeholder="@channel_name 或 -100xxxxxxxxxx" />
                </el-form-item>
              </template>

              <template v-else-if="platform.id === 'zhihu'">
                <el-form-item label="Cookie">
                  <el-input v-model="platformConfigs.zhihu.cookie" type="textarea" :rows="3" placeholder="请输入知乎的Cookie" />
                </el-form-item>
              </template>

              <el-form-item>
                <el-button type="primary" @click="savePlatformConfig(platform.id)">
                  <el-icon><Check /></el-icon>
                  保存配置
                </el-button>
                <el-button @click="testPlatformConfig(platform.id)" :loading="testingPlatform === platform.id">
                  <el-icon><Connection /></el-icon>
                  测试连接
                </el-button>
              </el-form-item>
            </el-form>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Edit, Plus, Search, Loading, Document, Clock, Calendar, Share,
  Promotion, CircleCheck, CircleClose, Warning, Download, CopyDocument,
  Setting, Delete, ChatDotRound, MagicStick, Check, Connection
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import axios from 'axios'

const md = new MarkdownIt({ html: true, linkify: true })
const API_BASE = 'http://localhost:8000/api/v1'

// ==================== 状态定义 ====================
const loading = ref(false)
const creating = ref(false)
const publishing = ref(false)
const blogs = ref([])
const currentBlog = ref(null)
const searchQuery = ref('')
const previewTab = ref('preview')
const editContent = ref('')
const showCreateDialog = ref(false)
const showSettingsDialog = ref(false)
const settingsTab = ref('csdn')
const testingPlatform = ref('')

// 选中的平台
const selectedPlatforms = ref([])
const publishResults = ref([])

// 平台配置
const platforms = ref([
  { id: 'csdn', name: 'CSDN', icon: 'C', color: '#fc5531', configured: false },
  { id: 'juejin', name: '掘金', icon: '掘', color: '#1e80ff', configured: false },
  { id: 'zhihu', name: '知乎', icon: '知', color: '#0084ff', configured: false },
  { id: 'notion', name: 'Notion', icon: 'N', color: '#000000', configured: false },
  { id: 'github', name: 'GitHub', icon: 'G', color: '#24292e', configured: false },
  { id: 'telegram', name: 'Telegram', icon: 'T', color: '#0088cc', configured: false }
])

// 平台配置数据
const platformConfigs = ref({
  csdn: { cookie: '', category: 'ai' },
  juejin: { cookie: '', category: 'frontend' },
  zhihu: { cookie: '' },
  notion: { token: '', databaseId: '' },
  github: { token: '', repo: '', branch: 'main', path: '_posts/' },
  telegram: { botToken: '', channelId: '' }
})

// 创建表单
const createForm = ref({
  sourceType: 'chat',
  sourceId: '',
  topic: '',
  content: '',
  style: 'tutorial',
  language: 'zh'
})

// ==================== 计算属性 ====================
const filteredBlogs = computed(() => {
  if (!searchQuery.value) return blogs.value
  const query = searchQuery.value.toLowerCase()
  return blogs.value.filter(blog =>
    blog.title.toLowerCase().includes(query) ||
    (blog.tags || []).some(tag => tag.toLowerCase().includes(query))
  )
})

// ==================== 生命周期 ====================
onMounted(async () => {
  await fetchBlogs()
  loadPlatformConfigs()
})

// 监听当前博客变化
watch(currentBlog, (blog) => {
  if (blog) {
    editContent.value = blog.content || ''
  }
})

// ==================== API调用 ====================
const getToken = () => localStorage.getItem('token')

const fetchBlogs = async () => {
  loading.value = true
  try {
    const response = await axios.get(`${API_BASE}/blog/`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    // 映射后端字段名到前端使用的字段名
    const rawBlogs = response.data.blogs || response.data || []
    blogs.value = rawBlogs.map(blog => ({
      ...blog,
      content: blog.content_md || blog.content || ''  // 兼容 content_md 和 content
    }))
  } catch (error) {
    console.error('获取博客列表失败:', error)
  } finally {
    loading.value = false
  }
}

const createBlog = async () => {
  const form = createForm.value
  if (form.sourceType !== 'custom' && !form.sourceId) {
    ElMessage.warning('请输入来源ID')
    return
  }
  if (form.sourceType === 'custom' && !form.topic) {
    ElMessage.warning('请输入博客主题')
    return
  }

  creating.value = true
  try {
    let endpoint = '/blog/generate'
    let payload = { style: form.style, language: form.language }

    if (form.sourceType === 'chat') {
      endpoint = '/blog/generate_from_chat'
      payload.conversation_id = form.sourceId
    } else if (form.sourceType === 'document') {
      endpoint = '/blog/generate_from_document'
      payload.document_id = form.sourceId
    } else {
      payload.topic = form.topic
      payload.content = form.content
    }

    const response = await axios.post(`${API_BASE}${endpoint}`, payload, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })

    ElMessage.success('博客生成成功!')
    showCreateDialog.value = false
    await fetchBlogs()
    if (response.data.blog) {
      selectBlog(response.data.blog)
    }
  } catch (error) {
    ElMessage.error('生成失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    creating.value = false
  }
}

const deleteBlog = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这篇博客吗?', '警告', {
      confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning'
    })
    await axios.delete(`${API_BASE}/blog/${id}`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    ElMessage.success('删除成功')
    if (currentBlog.value?.id === id) currentBlog.value = null
    await fetchBlogs()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message))
    }
  }
}

// ==================== 多平台发布 ====================
const selectBlog = (blog) => {
  // 确保 content 字段存在（兼容 content_md）
  currentBlog.value = {
    ...blog,
    content: blog.content_md || blog.content || ''
  }
  publishResults.value = []
}

const togglePlatform = (platformId) => {
  const index = selectedPlatforms.value.indexOf(platformId)
  if (index === -1) {
    selectedPlatforms.value.push(platformId)
  } else {
    selectedPlatforms.value.splice(index, 1)
  }
}

const publishToSelected = async () => {
  if (!currentBlog.value) {
    ElMessage.warning('请先选择一篇博客')
    return
  }
  if (selectedPlatforms.value.length === 0) {
    ElMessage.warning('请选择至少一个发布平台')
    return
  }

  publishing.value = true
  publishResults.value = selectedPlatforms.value.map(p => ({
    platform: p, status: 'pending', message: '发布中...'
  }))

  for (const platformId of selectedPlatforms.value) {
    try {
      const result = await publishToPlatform(platformId)
      const idx = publishResults.value.findIndex(r => r.platform === platformId)
      if (idx !== -1) {
        publishResults.value[idx] = {
          platform: platformId, status: 'success', message: '发布成功', url: result.url
        }
      }
    } catch (error) {
      const idx = publishResults.value.findIndex(r => r.platform === platformId)
      if (idx !== -1) {
        // 获取详细错误信息
        let errorMsg = error.response?.data?.detail || error.message || '发布失败'
        // 如果是CSDN的403错误，提供更友好的提示
        if (platformId === 'csdn' && (errorMsg.includes('403') || errorMsg.includes('反爬虫'))) {
          errorMsg = 'CSDN有反爬虫机制，请使用"复制内容"功能手动发布'
        }
        publishResults.value[idx] = {
          platform: platformId, status: 'error', message: errorMsg
        }
      }
    }
  }
  publishing.value = false
  ElMessage.success('发布任务完成')
}

const publishToPlatform = async (platformId) => {
  const config = platformConfigs.value[platformId]
  const blog = currentBlog.value

  const response = await axios.post(`${API_BASE}/blog/publish/${platformId}`, {
    blog_id: blog.id,
    title: blog.title,
    content: blog.content,
    tags: blog.tags || [],
    config: config
  }, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })
  return response.data
}

// ==================== 平台配置管理 ====================
const loadPlatformConfigs = () => {
  const saved = localStorage.getItem('blog_platform_configs')
  if (saved) {
    try {
      const configs = JSON.parse(saved)
      Object.assign(platformConfigs.value, configs)
      // 更新平台配置状态
      platforms.value.forEach(p => {
        p.configured = checkPlatformConfigured(p.id)
      })
    } catch (e) {
      console.error('加载平台配置失败:', e)
    }
  }
}

const checkPlatformConfigured = (platformId) => {
  const config = platformConfigs.value[platformId]
  if (!config) return false
  switch (platformId) {
    case 'csdn': return !!config.cookie
    case 'juejin': return !!config.cookie
    case 'zhihu': return !!config.cookie
    case 'notion': return !!config.token && !!config.databaseId
    case 'github': return !!config.token && !!config.repo
    case 'telegram': return !!config.botToken && !!config.channelId
    default: return false
  }
}

const savePlatformConfig = (platformId) => {
  localStorage.setItem('blog_platform_configs', JSON.stringify(platformConfigs.value))
  const platform = platforms.value.find(p => p.id === platformId)
  if (platform) {
    platform.configured = checkPlatformConfigured(platformId)
  }
  ElMessage.success('配置已保存')
}

const testPlatformConfig = async (platformId) => {
  testingPlatform.value = platformId
  try {
    await axios.post(`${API_BASE}/blog/test-platform/${platformId}`, {
      config: platformConfigs.value[platformId]
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    ElMessage.success('连接测试成功')
  } catch (error) {
    ElMessage.error('连接测试失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    testingPlatform.value = ''
  }
}

// ==================== 辅助函数 ====================
const openCreateDialog = () => {
  createForm.value = {
    sourceType: 'chat', sourceId: '', topic: '', content: '',
    style: 'tutorial', language: 'zh'
  }
  showCreateDialog.value = true
}

const openSettingsDialog = () => {
  showSettingsDialog.value = true
}

const renderMarkdown = (text) => {
  if (!text) return ''
  return md.render(text)
}

const formatDate = (dateStr) => {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString('zh-CN')
}

const getPlatformName = (platformId) => {
  const platform = platforms.value.find(p => p.id === platformId)
  return platform ? platform.name : platformId
}

const downloadBlog = () => {
  if (!currentBlog.value) return
  const content = currentBlog.value.content
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${currentBlog.value.title}.md`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('下载成功')
}

const copyContent = () => {
  if (!currentBlog.value) return
  navigator.clipboard.writeText(currentBlog.value.content)
  ElMessage.success('已复制到剪贴板')
}
</script>

<style scoped>
.blog-studio {
  min-height: calc(100vh - 60px);
  background: #f5f7fa;
  padding: 24px;
}

/* 顶部标题区 */
.studio-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  color: #fff;
}

.studio-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 28px;
}

.title-icon { font-size: 32px; }

.studio-subtitle {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

/* 主内容区 */
.studio-content {
  display: flex;
  gap: 24px;
  height: calc(100vh - 200px);
}

/* 左侧博客列表 */
.blog-list-panel {
  width: 360px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #e4e7ed;
}

.panel-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.filter-bar {
  padding: 12px 20px;
  border-bottom: 1px solid #e4e7ed;
}

.blog-scrollbar {
  flex: 1;
  overflow: hidden;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  color: #909399;
}

.loading-icon {
  font-size: 32px;
  animation: spin 1s linear infinite;
  margin-bottom: 12px;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.blog-items { padding: 12px; }

.blog-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  margin-bottom: 8px;
}

.blog-item:hover { background: #f5f7fa; }

.blog-item.active {
  background: #f0f5ff;
  border: 1px solid #667eea;
}

.item-cover {
  width: 50px;
  height: 50px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cover-icon {
  font-size: 24px;
  color: #fff;
}

.item-info {
  flex: 1;
  min-width: 0;
}

.item-title {
  margin: 0 0 6px 0;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-meta {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
}

.item-meta span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.item-tags {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

/* 右侧详情面板 */
.blog-detail-panel {
  flex: 1;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.empty-detail {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.empty-icon {
  font-size: 80px;
  margin-bottom: 20px;
  opacity: 0.3;
}

.empty-detail h3 {
  margin: 0 0 8px 0;
  color: #606266;
}

.empty-detail p {
  margin: 0 0 20px 0;
}

/* 博客预览区 */
.blog-preview-section {
  flex: 1;
  padding: 24px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.preview-header {
  margin-bottom: 16px;
}

.blog-title {
  margin: 0 0 12px 0;
  font-size: 24px;
  color: #303133;
}

.blog-meta {
  display: flex;
  align-items: center;
  gap: 16px;
}

.meta-date {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  color: #909399;
}

.preview-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.preview-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow-y: auto;
}

.markdown-preview {
  line-height: 1.8;
  color: #303133;
}

.markdown-preview :deep(h1),
.markdown-preview :deep(h2),
.markdown-preview :deep(h3) {
  margin-top: 24px;
  margin-bottom: 12px;
  color: #303133;
}

.markdown-preview :deep(p) {
  margin-bottom: 12px;
}

.markdown-preview :deep(pre) {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.markdown-preview :deep(code) {
  background: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 13px;
}

.markdown-editor {
  font-family: 'Monaco', 'Menlo', monospace;
  font-size: 14px;
}

/* 多平台发布区 */
.publish-section {
  padding: 20px 24px;
  border-top: 1px solid #e4e7ed;
  background: #fafafa;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.platform-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.platform-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  background: #fff;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.platform-card:hover {
  border-color: #667eea;
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.2);
}

.platform-card.selected {
  border-color: #667eea;
  background: #f0f5ff;
}

.platform-card.configured .platform-status {
  color: #52c41a;
}

.platform-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.icon-text {
  color: #fff;
  font-weight: 700;
  font-size: 16px;
}

.platform-info {
  flex: 1;
  min-width: 0;
}

.platform-name {
  display: block;
  font-weight: 500;
  font-size: 14px;
  color: #303133;
}

.platform-status {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #909399;
}

/* 发布结果 */
.publish-results {
  margin-top: 16px;
  padding: 16px;
  background: #fff;
  border-radius: 8px;
}

.publish-results h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: 6px;
  background: #f5f7fa;
}

.result-item.success { background: #f0f9eb; }
.result-item.error { background: #fef0f0; }
.result-item.pending { background: #fdf6ec; }

.result-platform {
  font-weight: 500;
  min-width: 60px;
}

.result-status {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.result-item.success .result-status { color: #52c41a; }
.result-item.error .result-status { color: #f56c6c; }
.result-item.pending .result-status { color: #e6a23c; }

.result-link {
  color: #667eea;
  text-decoration: none;
  font-size: 13px;
}

.result-link:hover { text-decoration: underline; }

/* 操作按钮 */
.action-buttons {
  padding: 16px 24px;
  border-top: 1px solid #e4e7ed;
  display: flex;
  gap: 12px;
}

/* 创建对话框 */
.create-form {
  max-height: 50vh;
  overflow-y: auto;
}

/* 平台设置 */
.platform-settings {
  padding: 16px 0;
}

.platform-settings .el-alert {
  margin-bottom: 20px;
}

.settings-form {
  margin-top: 16px;
}

/* 响应式 */
@media (max-width: 1200px) {
  .studio-content {
    flex-direction: column;
    height: auto;
  }

  .blog-list-panel {
    width: 100%;
    max-height: 300px;
  }

  .blog-detail-panel {
    min-height: 500px;
  }

  .platform-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .blog-studio { padding: 12px; }

  .studio-header {
    flex-direction: column;
    gap: 16px;
    text-align: center;
  }

  .platform-grid {
    grid-template-columns: 1fr;
  }
}
</style>
