<template>
  <div class="admin-console">
    <!-- 顶部标题区 -->
    <div class="console-header">
      <div class="header-left">
        <h1 class="console-title">
          <el-icon class="title-icon"><Monitor /></el-icon>
          管理员控制台
        </h1>
        <p class="console-subtitle">AI智能体助手 - 自然语言管理系统</p>
      </div>
      <div class="header-right">
        <el-tag type="success" size="large">
          <el-icon><User /></el-icon>
          管理员
        </el-tag>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="console-content">
      <!-- 左侧：智能指令面板 -->
      <div class="command-panel">
        <div class="panel-header">
          <span class="panel-title">智能指令</span>
          <el-tag type="info">自然语言</el-tag>
        </div>

        <!-- 指令输入区 -->
        <div class="command-input-area">
          <el-input
            v-model="commandInput"
            type="textarea"
            :rows="3"
            placeholder="输入管理指令，例如：显示用户统计、今天新注册的用户、生成周报..."
            @keyup.enter.ctrl="executeCommand"
          />
          <div class="input-actions">
            <el-button type="primary" @click="executeCommand" :loading="executing">
              <el-icon><Promotion /></el-icon>
              执行指令
            </el-button>
            <el-dropdown @command="handleQuickCommand">
              <el-button>
                快捷指令 <el-icon><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="显示用户统计">用户统计</el-dropdown-item>
                  <el-dropdown-item command="今天新注册的用户">今日新用户</el-dropdown-item>
                  <el-dropdown-item command="显示所有教师">教师列表</el-dropdown-item>
                  <el-dropdown-item command="课程统计数据">课程统计</el-dropdown-item>
                  <el-dropdown-item command="内容统计">内容统计</el-dropdown-item>
                  <el-dropdown-item command="最近7天的学习数据">学习数据</el-dropdown-item>
                  <el-dropdown-item command="生成周报" divided>生成周报</el-dropdown-item>
                  <el-dropdown-item command="生成月报">生成月报</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </div>

        <!-- 执行结果区 -->
        <div class="result-area">
          <div class="result-header">
            <span>执行结果</span>
            <el-button v-if="lastResult" text size="small" @click="clearResult">清除</el-button>
          </div>

          <div v-if="!lastResult" class="empty-result">
            <el-icon class="empty-icon"><Document /></el-icon>
            <p>输入指令开始管理</p>
          </div>

          <div v-else class="result-content">
            <!-- 摘要 -->
            <div v-if="lastResult.summary" class="result-summary">
              <el-icon><InfoFilled /></el-icon>
              {{ lastResult.summary }}
            </div>

            <!-- 错误信息 -->
            <el-alert v-if="!lastResult.success" type="error" :closable="false">
              {{ lastResult.error }}
              <div v-if="lastResult.suggestions" class="suggestions">
                <p>您可以尝试：</p>
                <el-tag v-for="s in lastResult.suggestions" :key="s" size="small"
                        class="suggestion-tag" @click="commandInput = s">
                  {{ s }}
                </el-tag>
              </div>
            </el-alert>

            <!-- 数据展示 -->
            <div v-if="lastResult.result" class="data-display">
              <!-- 用户列表 -->
              <el-table v-if="lastResult.tool === 'user_list'" :data="lastResult.result.users"
                        stripe size="small" max-height="400">
                <el-table-column prop="id" label="ID" width="60" />
                <el-table-column prop="username" label="用户名" width="120" />
                <el-table-column prop="email" label="邮箱" />
                <el-table-column prop="role" label="角色" width="80">
                  <template #default="{ row }">
                    <el-tag :type="getRoleType(row.role)" size="small">{{ row.role }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="status" label="状态" width="70">
                  <template #default="{ row }">
                    <el-tag :type="row.status === '正常' ? 'success' : 'danger'" size="small">
                      {{ row.status }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="create_time" label="注册时间" width="140" />
              </el-table>

              <!-- 课程列表 -->
              <el-table v-else-if="lastResult.tool === 'course_list'" :data="lastResult.result.courses"
                        stripe size="small" max-height="400">
                <el-table-column prop="id" label="ID" width="60" />
                <el-table-column prop="title" label="课程名称" />
                <el-table-column prop="category" label="分类" width="100" />
                <el-table-column prop="level" label="难度" width="80" />
                <el-table-column prop="student_count" label="学习人数" width="90" />
                <el-table-column prop="status" label="状态" width="70" />
              </el-table>

              <!-- 统计数据 -->
              <div v-else-if="lastResult.tool === 'user_stats'" class="stats-grid">
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.total }}</div>
                  <div class="stat-label">总用户数</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.today_new }}</div>
                  <div class="stat-label">今日新增</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.week_new }}</div>
                  <div class="stat-label">本周新增</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.active_7days }}</div>
                  <div class="stat-label">7日活跃</div>
                </div>
              </div>

              <!-- 课程统计 -->
              <div v-else-if="lastResult.tool === 'course_stats'" class="stats-grid">
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.total }}</div>
                  <div class="stat-label">总课程数</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.published }}</div>
                  <div class="stat-label">已发布</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.total_enrollments }}</div>
                  <div class="stat-label">总学习人次</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.total_views }}</div>
                  <div class="stat-label">总浏览量</div>
                </div>
              </div>

              <!-- 内容统计 -->
              <div v-else-if="lastResult.tool === 'content_stats'" class="stats-grid">
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.blog?.total || 0 }}</div>
                  <div class="stat-label">博客总数</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.podcast?.total || 0 }}</div>
                  <div class="stat-label">播客总数</div>
                </div>
                <div class="stat-card">
                  <div class="stat-value">{{ lastResult.result.knowledge_base?.documents || 0 }}</div>
                  <div class="stat-label">知识库文档</div>
                </div>
              </div>

              <!-- 学习统计 -->
              <div v-else-if="lastResult.tool === 'learning_stats'" class="learning-stats">
                <div class="stats-grid">
                  <div class="stat-card">
                    <div class="stat-value">{{ lastResult.result.chat_count }}</div>
                    <div class="stat-label">对话次数</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-value">{{ lastResult.result.quiz_total }}</div>
                    <div class="stat-label">答题次数</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-value">{{ lastResult.result.quiz_accuracy }}%</div>
                    <div class="stat-label">答题正确率</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-value">{{ lastResult.result.active_learners }}</div>
                    <div class="stat-label">活跃学习者</div>
                  </div>
                </div>
              </div>

              <!-- 报告 -->
              <div v-else-if="lastResult.tool === 'generate_report'" class="report-display">
                <h4>{{ lastResult.result.report_type }} 运营报告</h4>
                <p class="report-meta">生成时间: {{ lastResult.result.generated_at }} | 统计周期: {{ lastResult.result.period }}</p>
                <div class="report-summary">
                  <div class="summary-item" v-for="(value, key) in lastResult.result.summary" :key="key">
                    <span class="summary-label">{{ formatLabel(key) }}</span>
                    <span class="summary-value">{{ value }}</span>
                  </div>
                </div>
              </div>

              <!-- 通用JSON展示 -->
              <pre v-else class="json-display">{{ JSON.stringify(lastResult.result, null, 2) }}</pre>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：仪表板 -->
      <div class="dashboard-panel">
        <div class="panel-header">
          <span class="panel-title">系统概览</span>
          <el-button text size="small" @click="refreshDashboard" :loading="loadingDashboard">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>

        <div v-if="loadingDashboard" class="loading-state">
          <el-icon class="loading-icon"><Loading /></el-icon>
          <span>加载中...</span>
        </div>

        <div v-else class="dashboard-content">
          <!-- 用户概览 -->
          <div class="dashboard-section">
            <h4><el-icon><User /></el-icon> 用户概览</h4>
            <div class="mini-stats">
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.user_stats?.total || 0 }}</span>
                <span class="mini-label">总用户</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.user_stats?.today_new || 0 }}</span>
                <span class="mini-label">今日新增</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.user_stats?.active_7days || 0 }}</span>
                <span class="mini-label">7日活跃</span>
              </div>
            </div>
          </div>

          <!-- 课程概览 -->
          <div class="dashboard-section">
            <h4><el-icon><Reading /></el-icon> 课程概览</h4>
            <div class="mini-stats">
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.course_stats?.total || 0 }}</span>
                <span class="mini-label">总课程</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.course_stats?.published || 0 }}</span>
                <span class="mini-label">已发布</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.course_stats?.total_enrollments || 0 }}</span>
                <span class="mini-label">学习人次</span>
              </div>
            </div>
          </div>

          <!-- 内容概览 -->
          <div class="dashboard-section">
            <h4><el-icon><Document /></el-icon> 内容概览</h4>
            <div class="mini-stats">
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.content_stats?.blog?.total || 0 }}</span>
                <span class="mini-label">博客</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.content_stats?.podcast?.total || 0 }}</span>
                <span class="mini-label">播客</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.content_stats?.knowledge_base?.documents || 0 }}</span>
                <span class="mini-label">文档</span>
              </div>
            </div>
          </div>

          <!-- 学习数据 -->
          <div class="dashboard-section">
            <h4><el-icon><TrendCharts /></el-icon> 学习数据 (7天)</h4>
            <div class="mini-stats">
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.learning_stats?.chat_count || 0 }}</span>
                <span class="mini-label">对话</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.learning_stats?.quiz_total || 0 }}</span>
                <span class="mini-label">答题</span>
              </div>
              <div class="mini-stat">
                <span class="mini-value">{{ dashboard.learning_stats?.quiz_accuracy || 0 }}%</span>
                <span class="mini-label">正确率</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Monitor, User, Promotion, ArrowDown, Document, InfoFilled,
  Refresh, Loading, Reading, TrendCharts
} from '@element-plus/icons-vue'
import axios from 'axios'

const API_BASE = 'http://localhost:8000/api/v1'

// 状态
const commandInput = ref('')
const executing = ref(false)
const lastResult = ref(null)
const loadingDashboard = ref(false)
const dashboard = ref({})

// 获取Token
const getToken = () => localStorage.getItem('token')

// 执行指令
const executeCommand = async () => {
  if (!commandInput.value.trim()) {
    ElMessage.warning('请输入指令')
    return
  }

  executing.value = true
  try {
    const response = await axios.post(`${API_BASE}/admin-agent/command`, {
      command: commandInput.value
    }, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    lastResult.value = response.data
    if (response.data.success) {
      ElMessage.success('指令执行成功')
    }
  } catch (error) {
    if (error.response?.status === 403) {
      ElMessage.error('需要管理员权限')
    } else {
      ElMessage.error('执行失败: ' + (error.response?.data?.detail || error.message))
    }
    lastResult.value = {
      success: false,
      error: error.response?.data?.detail || error.message
    }
  } finally {
    executing.value = false
  }
}

// 快捷指令
const handleQuickCommand = (command) => {
  commandInput.value = command
  executeCommand()
}

// 清除结果
const clearResult = () => {
  lastResult.value = null
}

// 刷新仪表板
const refreshDashboard = async () => {
  loadingDashboard.value = true
  try {
    const response = await axios.get(`${API_BASE}/admin-agent/dashboard`, {
      headers: { Authorization: `Bearer ${getToken()}` }
    })
    dashboard.value = response.data
  } catch (error) {
    console.error('获取仪表板数据失败:', error)
  } finally {
    loadingDashboard.value = false
  }
}

// 辅助函数
const getRoleType = (role) => {
  const types = { admin: 'danger', teacher: 'warning', student: '' }
  return types[role] || 'info'
}

const formatLabel = (key) => {
  const labels = {
    total_users: '总用户数',
    new_users: '新增用户',
    active_users: '活跃用户',
    total_courses: '总课程数',
    total_chats: '对话次数',
    quiz_accuracy: '答题正确率'
  }
  return labels[key] || key
}

// 初始化
onMounted(() => {
  refreshDashboard()
})
</script>

<style scoped>
.admin-console {
  min-height: calc(100vh - 60px);
  background: #f0f2f5;
  padding: 24px;
}

/* 顶部标题区 */
.console-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 24px;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  border-radius: 12px;
  color: #fff;
}

.console-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 8px 0;
  font-size: 28px;
}

.title-icon { font-size: 32px; }

.console-subtitle {
  margin: 0;
  opacity: 0.8;
  font-size: 14px;
}

/* 主内容区 */
.console-content {
  display: flex;
  gap: 24px;
  height: calc(100vh - 200px);
}

/* 左侧指令面板 */
.command-panel {
  flex: 1;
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

/* 指令输入区 */
.command-input-area {
  padding: 20px;
  border-bottom: 1px solid #e4e7ed;
}

.input-actions {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}

/* 结果区 */
.result-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  border-bottom: 1px solid #e4e7ed;
  font-weight: 500;
  color: #606266;
}

.empty-result {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.3;
}

.result-content {
  flex: 1;
  padding: 20px;
  overflow-y: auto;
}

.result-summary {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: #f0f9eb;
  border-radius: 8px;
  color: #67c23a;
  margin-bottom: 16px;
  font-weight: 500;
}

.suggestions {
  margin-top: 12px;
}

.suggestion-tag {
  margin: 4px;
  cursor: pointer;
}

.suggestion-tag:hover {
  background: #409eff;
  color: #fff;
}

/* 统计卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 20px;
  text-align: center;
  color: #fff;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  opacity: 0.9;
}

/* 报告展示 */
.report-display {
  background: #fafafa;
  border-radius: 8px;
  padding: 20px;
}

.report-display h4 {
  margin: 0 0 8px 0;
  color: #303133;
}

.report-meta {
  color: #909399;
  font-size: 13px;
  margin-bottom: 16px;
}

.report-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.summary-item {
  background: #fff;
  padding: 12px;
  border-radius: 6px;
  text-align: center;
}

.summary-label {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.summary-value {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.json-display {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  font-size: 13px;
  overflow-x: auto;
}

/* 右侧仪表板 */
.dashboard-panel {
  width: 320px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.loading-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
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

.dashboard-content {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
}

.dashboard-section {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #e4e7ed;
}

.dashboard-section:last-child {
  border-bottom: none;
  margin-bottom: 0;
}

.dashboard-section h4 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #303133;
}

.mini-stats {
  display: flex;
  justify-content: space-between;
}

.mini-stat {
  text-align: center;
}

.mini-value {
  display: block;
  font-size: 20px;
  font-weight: 600;
  color: #409eff;
}

.mini-label {
  font-size: 12px;
  color: #909399;
}

/* 响应式 */
@media (max-width: 1200px) {
  .console-content {
    flex-direction: column;
    height: auto;
  }

  .dashboard-panel {
    width: 100%;
  }

  .stats-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 768px) {
  .admin-console { padding: 12px; }

  .console-header {
    flex-direction: column;
    gap: 16px;
    text-align: center;
  }

  .stats-grid {
    grid-template-columns: 1fr;
  }

  .report-summary {
    grid-template-columns: 1fr;
  }
}
</style>
