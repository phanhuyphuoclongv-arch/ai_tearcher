<template>
  <div class="comic-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2 class="page-title">🎨 知识点漫画生成</h2>
      <p class="page-subtitle">将抽象的知识点转化为生动有趣的漫画故事</p>
    </div>

    <el-row :gutter="20">
      <!-- 左侧：生成表单 -->
      <el-col :span="8">
        <el-card class="form-card" shadow="never">
          <template #header>
            <span class="card-title">✨ 创建漫画</span>
          </template>

          <el-form :model="comicForm" label-width="100px">
            <el-form-item label="知识点">
              <el-input
                v-model="comicForm.knowledge_point"
                type="textarea"
                :rows="3"
                placeholder="输入课程中的知识点，例如：Python函数定义、数据结构与算法、光合作用原理、牛顿运动定律..."
                maxlength="500"
                show-word-limit
              />
            </el-form-item>

            <el-form-item label="漫画风格">
              <el-select v-model="comicForm.style" placeholder="选择风格" style="width: 100%">
                <el-option
                  v-for="style in comicStyles"
                  :key="style.style"
                  :label="style.name"
                  :value="style.style"
                >
                  <div class="style-option">
                    <span class="style-name">{{ style.name }}</span>
                    <span class="style-desc">{{ style.description }}</span>
                  </div>
                </el-option>
              </el-select>
            </el-form-item>

            <el-form-item label="漫画格数">
              <el-slider v-model="comicForm.panel_count" :min="1" :max="8" :marks="panelMarks" />
              <div class="panel-count-display">{{ comicForm.panel_count }}格</div>
            </el-form-item>

            <el-form-item label="目标受众">
              <el-radio-group v-model="comicForm.target_audience">
                <el-radio label="幼儿园小朋友">幼儿园</el-radio>
                <el-radio label="小学生">小学生</el-radio>
                <el-radio label="中学生">中学生</el-radio>
                <el-radio label="大学生">大学生</el-radio>
              </el-radio-group>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                @click="handleGenerate"
                :loading="generating"
                :disabled="!comicForm.knowledge_point"
                style="width: 100%"
              >
                <el-icon><MagicStick /></el-icon>
                {{ generating ? '生成中...' : '开始生成' }}
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 风格预览提示 -->
          <el-alert
            v-if="selectedStyle"
            :title="`当前风格：${selectedStyle.name}`"
            type="info"
            :closable="false"
            class="style-alert"
          >
            <p>{{ selectedStyle.description }}</p>
          </el-alert>

          <!-- 经典人物展示 -->
          <el-card v-if="selectedStyle && selectedStyle.characters" class="characters-card" shadow="never">
            <template #header>
              <span class="card-title">👥 经典人物</span>
            </template>
            <div class="characters-content">
              <p class="characters-text">{{ selectedStyle.characters }}</p>
            </div>
          </el-card>
        </el-card>

        <!-- 生成历史 -->
        <el-card class="history-card" shadow="never" style="margin-top: 20px;">
          <template #header>
            <span class="card-title">📚 生成历史</span>
          </template>

          <div v-loading="loadingHistory" class="history-list">
            <div
              v-for="comic in history"
              :key="comic.id"
              class="history-item"
              @click="viewComic(comic)"
            >
              <div class="history-info">
                <div class="history-title">{{ comic.knowledge_point }}</div>
                <div class="history-meta">
                  <el-tag size="small">{{ getStyleName(comic.style) }}</el-tag>
                  <span class="history-time">{{ formatTime(comic.create_time) }}</span>
                </div>
              </div>
              <el-icon class="history-arrow"><ArrowRight /></el-icon>
            </div>

            <el-empty v-if="history.length === 0" description="暂无生成历史" />
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：漫画展示 -->
      <el-col :span="16">
        <el-card class="display-card" shadow="never">
          <template #header>
            <div class="display-header">
              <span class="card-title">🖼️ 漫画预览</span>
              <div v-if="currentComic" class="display-actions">
                <el-button
                  v-if="currentComic.status === 'completed' && currentComic.final_image_url"
                  type="success"
                  size="small"
                  @click="downloadComic"
                >
                  <el-icon><Download /></el-icon>
                  下载
                </el-button>
                <el-button
                  type="danger"
                  size="small"
                  @click="handleDelete"
                >
                  <el-icon><Delete /></el-icon>
                  删除
                </el-button>
              </div>
            </div>
          </template>

          <!-- 生成中状态 -->
          <div v-if="generating" class="generating-state">
            <el-progress
              type="circle"
              :percentage="generatingProgress"
              :status="generatingProgress === 100 ? 'success' : undefined"
            />
            <p class="generating-text">
              {{ generatingStage }}
            </p>
            <p class="generating-tip">预计需要 1-3 分钟，请耐心等待...</p>
          </div>

          <!-- 漫画展示 -->
          <div v-else-if="currentComic" class="comic-display">
            <!-- 生成失败 -->
            <el-result
              v-if="currentComic.status === 'failed'"
              icon="error"
              title="生成失败"
              :sub-title="currentComic.error_message || '未知错误'"
            >
              <template #extra>
                <el-button type="primary" @click="resetForm">重新生成</el-button>
              </template>
            </el-result>

            <!-- 生成完成 -->
            <div v-else-if="currentComic.status === 'completed'" class="comic-content">
              <h3 class="comic-title">{{ currentComic.title }}</h3>

              <!-- 完整漫画 -->
              <div v-if="currentComic.final_image_url" class="comic-image-wrapper">
                <el-image
                  :src="getImageUrl(currentComic.final_image_url)"
                  fit="contain"
                  class="comic-image"
                  :preview-src-list="[getImageUrl(currentComic.final_image_url)]"
                >
                  <template #placeholder>
                    <div class="image-placeholder">
                      <el-icon><Picture /></el-icon>
                      <span>加载中...</span>
                    </div>
                  </template>
                  <template #error>
                    <div class="image-error">
                      <el-icon><PictureFilled /></el-icon>
                      <span>加载失败</span>
                    </div>
                  </template>
                </el-image>
              </div>

              <!-- 单格图片（备用显示） -->
              <el-collapse v-else-if="currentComic.image_urls && currentComic.image_urls.length > 0" style="margin-top: 20px;">
                <el-collapse-item title="查看单格图片" name="panels">
                  <div class="panel-images">
                    <div
                      v-for="(url, index) in currentComic.image_urls"
                      :key="index"
                      class="panel-item"
                    >
                      <el-image
                        :src="url"
                        fit="cover"
                        class="panel-image"
                        :preview-src-list="currentComic.image_urls"
                        :initial-index="index"
                      >
                        <template #error>
                          <div class="image-error">加载失败</div>
                        </template>
                      </el-image>
                      <span class="panel-number">第{{ index + 1 }}格</span>
                    </div>
                  </div>
                </el-collapse-item>
              </el-collapse>
            </div>

            <!-- 生成中 -->
            <el-result
              v-else-if="currentComic.status === 'generating'"
              icon="info"
              title="正在生成中..."
              sub-title="漫画正在创作中，请稍候"
            >
              <template #extra>
                <el-button @click="checkStatus">刷新状态</el-button>
              </template>
            </el-result>
          </div>

          <!-- 空状态 -->
          <el-result
            v-else
            icon="info"
            title="开始创作您的知识点漫画"
            sub-title="在左侧输入知识点，选择风格，点击生成按钮"
          >
            <template #extra>
              <div class="empty-illustration">
                <div class="illustration-text">💡</div>
                <p class="illustration-tip">提示：尝试输入"光合作用"、"重力"、"水的蒸发"等知识点</p>
              </div>
            </template>
          </el-result>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { generateComic, getComicStyles, getComicHistory, getComicDetail, deleteComic } from '../api'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  MagicStick,
  ArrowRight,
  Download,
  Delete,
  Picture,
  PictureFilled
} from '@element-plus/icons-vue'

// 表单数据
const comicForm = ref({
  knowledge_point: '',
  style: 'cute',
  panel_count: 4,
  target_audience: '小学生'
})

// 风格列表
const comicStyles = ref([])

// 生成状态
const generating = ref(false)
const generatingProgress = ref(0)
const generatingStage = ref('准备中...')

// 历史记录
const history = ref([])
const loadingHistory = ref(false)

// 当前漫画
const currentComic = ref(null)

// 格数标记
const panelMarks = {
  1: '1格',
  2: '2格',
  4: '4格',
  6: '6格',
  8: '8格'
}

// 当前选中的风格
const selectedStyle = computed(() => {
  return comicStyles.value.find(s => s.style === comicForm.value.style)
})

onMounted(async () => {
  await loadStyles()
  await loadHistory()
})

const loadStyles = async () => {
  try {
    const res = await getComicStyles()
    comicStyles.value = res.styles
  } catch (error) {
    console.error('加载风格失败:', error)
    ElMessage.error('加载风格失败')
  }
}

const loadHistory = async () => {
  try {
    loadingHistory.value = true
    const res = await getComicHistory({ limit: 10 })
    history.value = res
  } catch (error) {
    console.error('加载历史失败:', error)
  } finally {
    loadingHistory.value = false
  }
}

const handleGenerate = async () => {
  if (!comicForm.value.knowledge_point) {
    ElMessage.warning('请输入知识点')
    return
  }

  try {
    generating.value = true
    generatingProgress.value = 0
    generatingStage.value = '正在生成分镜脚本...'

    const res = await generateComic(comicForm.value)

    // 模拟进度
    const progressInterval = setInterval(() => {
      if (generatingProgress.value < 90) {
        generatingProgress.value += 10
        if (generatingProgress.value < 30) {
          generatingStage.value = '正在生成分镜脚本...'
        } else if (generatingProgress.value < 70) {
          generatingStage.value = '正在绘制漫画画面...'
        } else {
          generatingStage.value = '正在合成完整漫画...'
        }
      }
    }, 1000)

    // 轮询检查状态
    let pollCount = 0
    const maxPolls = 100  // 最多轮询100次（5分钟）

    const checkInterval = setInterval(async () => {
      pollCount++

      try {
        const detail = await getComicDetail(res.comic_id)
        currentComic.value = detail

        if (detail.status === 'completed') {
          clearInterval(checkInterval)
          clearInterval(progressInterval)
          generatingProgress.value = 100
          generating.value = false
          ElMessage.success('漫画生成成功！')
          await loadHistory()
        } else if (detail.status === 'failed') {
          clearInterval(checkInterval)
          clearInterval(progressInterval)
          generating.value = false
          ElMessage.error(detail.error_message || '漫画生成失败')
        } else if (pollCount >= maxPolls) {
          clearInterval(checkInterval)
          clearInterval(progressInterval)
          generating.value = false
          ElMessage.warning('生成时间过长，请稍后在历史记录中查看')
        }
      } catch (error) {
        // 超时或其他错误时继续轮询，不中断
        console.error('检查状态失败:', error.message)
        if (pollCount >= maxPolls) {
          clearInterval(checkInterval)
          clearInterval(progressInterval)
          generating.value = false
          ElMessage.warning('生成时间过长，请稍后在历史记录中查看')
        }
      }
    }, 3000)

  } catch (error) {
    console.error('生成失败:', error)
    ElMessage.error(error.response?.data?.detail || '生成失败')
    generating.value = false
  }
}

const viewComic = async (comic) => {
  try {
    const detail = await getComicDetail(comic.id)
    currentComic.value = detail
  } catch (error) {
    console.error('加载漫画失败:', error)
    ElMessage.error('加载漫画失败')
  }
}

const checkStatus = async () => {
  if (!currentComic.value) return

  try {
    const detail = await getComicDetail(currentComic.value.id)
    currentComic.value = detail

    if (detail.status === 'completed') {
      ElMessage.success('漫画生成完成！')
      await loadHistory()
    }
  } catch (error) {
    console.error('检查状态失败:', error)
  }
}

const handleDelete = async () => {
  if (!currentComic.value) return

  try {
    await ElMessageBox.confirm('确定要删除这个漫画吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await deleteComic(currentComic.value.id)
    ElMessage.success('删除成功')
    currentComic.value = null
    await loadHistory()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

const downloadComic = () => {
  if (!currentComic.value?.final_image_url) return

  const link = document.createElement('a')
  link.href = getImageUrl(currentComic.value.final_image_url)
  link.download = `${currentComic.value.title || '漫画'}.png`
  link.click()
}

const resetForm = () => {
  comicForm.value = {
    knowledge_point: '',
    style: 'cute',
    panel_count: 4,
    target_audience: '小学生'
  }
  currentComic.value = null
}

const getStyleName = (style) => {
  const styleObj = comicStyles.value.find(s => s.style === style)
  return styleObj ? styleObj.name : style
}

const formatTime = (time) => {
  const date = new Date(time)
  const now = new Date()
  const diff = now - date

  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return `${Math.floor(diff / 86400000)}天前`
}

const getImageUrl = (url) => {
  if (!url) return ''
  if (url.startsWith('http')) return url
  return `http://localhost:8000${url}`
}
</script>

<style scoped>
.comic-page {
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
}

.page-header {
  text-align: center;
  margin-bottom: 30px;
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

.card-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

/* 风格选项 */
.style-option {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.style-name {
  font-weight: 500;
  color: #303133;
}

.style-desc {
  font-size: 12px;
  color: #909399;
}

/* 格数显示 */
.panel-count-display {
  text-align: center;
  font-size: 14px;
  color: #606266;
  margin-top: 10px;
}

/* 风格提示 */
.style-alert p {
  margin: 5px 0 0 0;
  font-size: 13px;
  color: #606266;
}

/* 经典人物卡片 */
.characters-card {
  margin-top: 20px;
  border: 1px solid #e4e7ed;
}

.characters-card :deep(.el-card__header) {
  padding: 12px 16px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e8ecf1 100%);
  border-bottom: 1px solid #e4e7ed;
}

.characters-content {
  padding: 8px 0;
}

.characters-text {
  margin: 0;
  font-size: 14px;
  line-height: 1.8;
  color: #606266;
  font-style: italic;
}

/* 历史记录 */
.history-list {
  max-height: 400px;
  overflow-y: auto;
}

.history-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.3s;
}

.history-item:hover {
  border-color: #667eea;
  background-color: #f5f7fa;
}

.history-info {
  flex: 1;
}

.history-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 5px;
}

.history-meta {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: #909399;
}

.history-arrow {
  color: #909399;
}

/* 漫画展示 */
.display-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.comic-display {
  min-height: 500px;
}

.comic-content {
  text-align: center;
}

.comic-title {
  margin: 0 0 20px 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.comic-image-wrapper {
  display: flex;
  justify-content: center;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.comic-image {
  max-width: 100%;
  max-height: 700px;
  border-radius: 8px;
}

.image-placeholder,
.image-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 300px;
  color: #909399;
}

.image-placeholder .el-icon,
.image-error .el-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

/* 单格图片 */
.panel-images {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 15px;
}

.panel-item {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
}

.panel-image {
  width: 100%;
  height: 200px;
}

.panel-number {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 5px;
  background-color: rgba(0, 0, 0, 0.6);
  color: white;
  text-align: center;
  font-size: 12px;
}

/* 生成中状态 */
.generating-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 400px;
}

.generating-text {
  margin-top: 20px;
  font-size: 18px;
  font-weight: 500;
  color: #303133;
}

.generating-tip {
  margin-top: 10px;
  font-size: 14px;
  color: #909399;
}

/* 空状态 */
.empty-illustration {
  text-align: center;
}

.illustration-text {
  font-size: 64px;
  margin-bottom: 20px;
}

.illustration-tip {
  font-size: 14px;
  color: #909399;
  line-height: 1.8;
}
</style>
