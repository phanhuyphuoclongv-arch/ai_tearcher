<template>
  <div class="notifications-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>🔔 消息通知</span>
          <el-space>
            <el-badge :value="unreadCount" :hidden="unreadCount === 0">
              <el-button @click="filterUnread = !filterUnread" :type="filterUnread ? 'primary' : ''">
                {{ filterUnread ? '只看未读' : '全部通知' }}
              </el-button>
            </el-badge>
            <el-button @click="markAllRead" :disabled="unreadCount === 0">全部已读</el-button>
          </el-space>
        </div>
      </template>

      <div v-loading="loading">
        <el-timeline v-if="notifications.length > 0">
          <el-timeline-item
            v-for="notify in notifications"
            :key="notify.id"
            :timestamp="formatDateTime(notify.create_time)"
            placement="top"
            :color="notify.is_read ? '#dcdfe6' : '#409EFF'"
          >
            <el-card class="notification-card" :class="{ unread: !notify.is_read }">
              <div class="notification-header">
                <div class="notification-title">
                  <el-tag :type="getNotificationTypeColor(notify.type)" size="small">
                    {{ getNotificationTypeText(notify.type) }}
                  </el-tag>
                  <span v-if="notify.priority > 0" class="priority-badge">
                    <el-tag :type="notify.priority === 2 ? 'danger' : 'warning'" size="small">
                      {{ notify.priority === 2 ? '紧急' : '重要' }}
                    </el-tag>
                  </span>
                </div>
                <el-button
                  v-if="!notify.is_read"
                  type="primary"
                  size="small"
                  link
                  @click="markAsRead(notify.id)"
                >
                  标记已读
                </el-button>
              </div>

              <h4 class="notification-content">{{ notify.title }}</h4>
              <p class="notification-description">{{ notify.content }}</p>

              <div v-if="notify.link_url" class="notification-action">
                <el-button type="primary" size="small" @click="goToLink(notify.link_url)">
                  查看详情
                </el-button>
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>

        <el-empty v-else description="暂无通知消息" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { getNotifications, markAsRead as markAsReadAPI, markAllRead as markAllReadAPI, getUnreadCount } from '../api'

const router = useRouter()
const notifications = ref([])
const unreadCount = ref(0)
const filterUnread = ref(false)
const loading = ref(false)

let refreshTimer = null

onMounted(async () => {
  await Promise.all([
    loadNotifications(),
    loadUnreadCount()
  ])

  // 每30秒刷新一次未读数量
  refreshTimer = setInterval(loadUnreadCount, 30000)
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
  }
})

const loadNotifications = async () => {
  try {
    loading.value = true
    notifications.value = await getNotifications({ unread_only: filterUnread.value })
  } catch (error) {
    ElMessage.error('加载通知失败')
  } finally {
    loading.value = false
  }
}

const loadUnreadCount = async () => {
  try {
    const result = await getUnreadCount()
    unreadCount.value = result.count
  } catch (error) {
    console.error('获取未读数量失败:', error)
  }
}

const markAsRead = async (notifyId) => {
  try {
    await markAsReadAPI(notifyId)

    const notify = notifications.value.find(n => n.id === notifyId)
    if (notify) {
      notify.is_read = 1
    }

    await loadUnreadCount()
    ElMessage.success('已标记为已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const markAllRead = async () => {
  try {
    await markAllReadAPI()

    notifications.value.forEach(n => n.is_read = 1)
    await loadUnreadCount()

    ElMessage.success('全部标记为已读')
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const goToLink = (url) => {
  if (url.startsWith('http')) {
    window.open(url)
  } else {
    router.push(url)
  }
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

const getNotificationTypeText = (type) => {
  const map = {
    system: '系统',
    course: '课程',
    assignment: '作业',
    reminder: '提醒',
    achievement: '成就'
  }
  return map[type] || type
}

const getNotificationTypeColor = (type) => {
  const map = {
    system: 'info',
    course: 'success',
    assignment: 'warning',
    reminder: 'danger',
    achievement: ''
  }
  return map[type] || ''
}
</script>

<style scoped>
.notifications-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.notification-card {
  margin-bottom: 10px;
  transition: all 0.3s;
}

.notification-card.unread {
  border-left: 3px solid #409EFF;
  background: #f0f9ff;
}

.notification-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.notification-title {
  display: flex;
  align-items: center;
  gap: 10px;
}

.notification-content {
  margin: 10px 0;
  font-size: 16px;
  color: #303133;
}

.notification-description {
  color: #606266;
  line-height: 1.6;
  margin-bottom: 10px;
}

.notification-action {
  margin-top: 10px;
}
</style>
