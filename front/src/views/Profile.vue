<template>
  <div class="profile-page">
    <el-row :gutter="20">
      <!-- 左侧个人信息 -->
      <el-col :xs="24" :sm="24" :md="8" :lg="6">
        <el-card class="profile-card" shadow="never">
          <div class="profile-header">
            <el-avatar :size="100" class="avatar">
              <el-icon><User /></el-icon>
            </el-avatar>
            <h3 class="username">{{ userInfo.username }}</h3>
            <el-tag :type="getRoleType(userInfo.role)" class="role-tag">
              {{ getRoleText(userInfo.role) }}
            </el-tag>
          </div>
          
          <el-divider />
          
          <div class="info-section">
            <div class="info-item">
              <span class="label">邮箱</span>
              <span class="value">{{ userInfo.email }}</span>
            </div>
            
            <div class="info-item">
              <span class="label">手机号</span>
              <span class="value">{{ userInfo.phone || '未设置' }}</span>
            </div>
            
            <div class="info-item">
              <span class="label">注册时间</span>
              <span class="value">{{ formatTime(userInfo.create_time) }}</span>
            </div>
            
            <div class="info-item">
              <span class="label">最后登录</span>
              <span class="value">{{ formatTime(userInfo.last_login_time) }}</span>
            </div>
          </div>
          
          <el-button type="primary" class="edit-btn" @click="showEditDialog = true">
            <el-icon><Edit /></el-icon>
            编辑资料
          </el-button>
        </el-card>
        
        <!-- 学习统计（仅学生可见） -->
        <el-card v-if="userInfo.role === 'student'" class="stats-card" shadow="never">
          <template #header>
            <h3 class="card-title">📊 学习统计</h3>
          </template>
          
          <div class="stats-grid">
            <div class="stat-item">
              <div class="stat-value">12</div>
              <div class="stat-label">已学课程</div>
            </div>
            
            <div class="stat-item">
              <div class="stat-value">156</div>
              <div class="stat-label">练习题数</div>
            </div>
            
            <div class="stat-item">
              <div class="stat-value">89%</div>
              <div class="stat-label">正确率</div>
            </div>
            
            <div class="stat-item">
              <div class="stat-value">48h</div>
              <div class="stat-label">学习时长</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <!-- 右侧内容 -->
      <el-col :xs="24" :sm="24" :md="16" :lg="18">
        <el-tabs v-model="activeTab" class="profile-tabs">
          <!-- 我的课程 -->
          <el-tab-pane label="我的课程" name="courses">
            <el-card shadow="never">
              <div class="courses-grid">
                <div
                  v-for="course in myCourses"
                  :key="course.id"
                  class="course-card"
                  @click="goToCourse(course.id)"
                >
                  <img :src="course.cover_image" :alt="course.title" class="course-cover" />
                  <div class="course-info">
                    <h4 class="course-title">{{ course.title }}</h4>
                    <p class="course-desc">{{ course.description }}</p>
                    <el-progress :percentage="course.progress || 0" />
                  </div>
                </div>
              </div>
              
              <el-empty v-if="myCourses.length === 0" description="暂无课程" />
            </el-card>
          </el-tab-pane>
          
          <!-- 学习记录 -->
          <el-tab-pane label="学习记录" name="history">
            <el-card shadow="never">
              <el-timeline>
                <el-timeline-item
                  v-for="(record, index) in learningHistory"
                  :key="index"
                  :timestamp="record.time"
                  placement="top"
                >
                  <el-card>
                    <h4>{{ record.title }}</h4>
                    <p>{{ record.description }}</p>
                  </el-card>
                </el-timeline-item>
              </el-timeline>
              
              <el-empty v-if="learningHistory.length === 0" description="暂无学习记录" />
            </el-card>
          </el-tab-pane>
          
          <!-- 练习记录 -->
          <el-tab-pane label="练习记录" name="practice">
            <el-card shadow="never">
              <el-table :data="practiceRecords" stripe>
                <el-table-column prop="question" label="题目" min-width="200" />
                <el-table-column prop="isCorrect" label="结果" width="100">
                  <template #default="{ row }">
                    <el-tag :type="row.isCorrect ? 'success' : 'danger'">
                      {{ row.isCorrect ? '正确' : '错误' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="score" label="得分" width="100" />
                <el-table-column prop="time" label="答题时间" width="180" />
              </el-table>
              
              <el-empty v-if="practiceRecords.length === 0" description="暂无练习记录" />
            </el-card>
          </el-tab-pane>
          
          <!-- 账号设置 -->
          <el-tab-pane label="账号设置" name="settings">
            <el-card shadow="never">
              <el-form :model="settingsForm" label-width="100px">
                <el-form-item label="修改密码">
                  <el-button type="primary">修改密码</el-button>
                </el-form-item>
                
                <el-form-item label="邮箱通知">
                  <el-switch v-model="settingsForm.emailNotify" />
                </el-form-item>
                
                <el-form-item label="学习提醒">
                  <el-switch v-model="settingsForm.studyRemind" />
                </el-form-item>
                
                <el-form-item>
                  <el-button type="primary" @click="saveSettings">保存设置</el-button>
                </el-form-item>
              </el-form>
            </el-card>
          </el-tab-pane>
        </el-tabs>
      </el-col>
    </el-row>
    
    <!-- 编辑资料对话框 -->
    <el-dialog v-model="showEditDialog" title="编辑资料" width="500px">
      <el-form :model="editForm" label-width="80px">
        <el-form-item label="用户名">
          <el-input v-model="editForm.username" />
        </el-form-item>
        
        <el-form-item label="手机号">
          <el-input v-model="editForm.phone" />
        </el-form-item>
        
        <el-form-item label="头像URL">
          <el-input v-model="editForm.avatar" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="showEditDialog = false">取消</el-button>
        <el-button type="primary" @click="updateProfile">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { updateUserInfo, getCourses } from '../api'
import { ElMessage } from 'element-plus'
import { User, Edit } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()
const userInfo = ref(userStore.userInfo || {})

const activeTab = ref('courses')
const showEditDialog = ref(false)

const editForm = ref({
  username: '',
  phone: '',
  avatar: ''
})

const settingsForm = ref({
  emailNotify: true,
  studyRemind: true
})

const myCourses = ref([])
const learningHistory = ref([])
const practiceRecords = ref([])

onMounted(async () => {
  // 初始化编辑表单
  editForm.value = {
    username: userInfo.value.username,
    phone: userInfo.value.phone || '',
    avatar: userInfo.value.avatar || ''
  }
  
  // 加载课程数据
  await loadMyCourses()
  
  // 模拟数据
  learningHistory.value = [
    {
      time: '2024-01-20 14:30',
      title: '学习Python基础语法',
      description: '完成了变量与数据类型章节的学习'
    },
    {
      time: '2024-01-19 10:15',
      title: '练习算法题',
      description: '完成了5道排序算法相关的练习题'
    }
  ]
  
  practiceRecords.value = [
    {
      question: 'Python中哪个数据类型是不可变的？',
      isCorrect: true,
      score: 10,
      time: '2024-01-20 15:30'
    },
    {
      question: '以下算法的时间复杂度为O(n²)的是？',
      isCorrect: false,
      score: 0,
      time: '2024-01-19 11:20'
    }
  ]
})

const loadMyCourses = async () => {
  try {
    // 这里应该调用获取用户已选课程的接口
    // 暂时用获取所有课程代替
    const allCourses = await getCourses({ limit: 6 })
    myCourses.value = allCourses.map(course => ({
      ...course,
      progress: Math.floor(Math.random() * 100) // 模拟进度
    }))
  } catch (error) {
    console.error('加载课程失败:', error)
  }
}

const updateProfile = async () => {
  try {
    await updateUserInfo(editForm.value)
    
    // 更新store中的用户信息
    userInfo.value = {
      ...userInfo.value,
      ...editForm.value
    }
    userStore.userInfo = userInfo.value
    localStorage.setItem('user', JSON.stringify(userInfo.value))
    
    ElMessage.success('更新成功')
    showEditDialog.value = false
  } catch (error) {
    console.error('更新失败:', error)
    ElMessage.error('更新失败')
  }
}

const saveSettings = () => {
  ElMessage.success('设置已保存')
}

const goToCourse = (id) => {
  router.push(`/course/${id}`)
}

const getRoleText = (role) => {
  const roles = {
    student: '学生',
    teacher: '教师',
    admin: '管理员'
  }
  return roles[role] || role
}

const getRoleType = (role) => {
  const types = {
    student: 'primary',
    teacher: 'success',
    admin: 'danger'
  }
  return types[role] || ''
}

const formatTime = (timeStr) => {
  if (!timeStr) return '未知'
  const date = new Date(timeStr)
  return date.toLocaleString('zh-CN')
}
</script>

<style scoped>
.profile-page {
  max-width: 1400px;
  margin: 0 auto;
}

/* 个人信息卡片 */
.profile-card {
  margin-bottom: 20px;
}

.profile-header {
  text-align: center;
  padding: 20px 0;
}

.avatar {
  margin-bottom: 15px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
}

.username {
  margin: 0 0 10px 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.role-tag {
  margin-bottom: 10px;
}

.info-section {
  padding: 10px 0;
}

.info-item {
  display: flex;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.info-item:last-child {
  border-bottom: none;
}

.info-item .label {
  color: #909399;
  font-size: 14px;
}

.info-item .value {
  color: #303133;
  font-size: 14px;
  font-weight: 500;
}

.edit-btn {
  width: 100%;
  margin-top: 20px;
}

/* 学习统计卡片 */
.stats-card {
  margin-bottom: 20px;
}

.card-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 20px;
}

.stat-item {
  text-align: center;
  padding: 20px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #52c41a;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
}

/* 标签页 */
.profile-tabs {
  margin-bottom: 20px;
}

/* 课程网格 */
.courses-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.course-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: all 0.3s;
}

.course-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transform: translateY(-4px);
}

.course-cover {
  width: 100%;
  height: 160px;
  object-fit: cover;
}

.course-info {
  padding: 15px;
}

.course-title {
  margin: 0 0 10px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.course-desc {
  margin: 0 0 15px 0;
  font-size: 14px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

/* 响应式 */
@media (max-width: 768px) {
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .courses-grid {
    grid-template-columns: 1fr;
  }
}
</style>
