<template>
  <div class="web-layout">
    <!-- 顶部导航栏 -->
    <header class="top-header">
      <div class="header-container">
        <div class="logo-section">
          <h1 class="logo-title">🎓 AI智能助教</h1>
        </div>
        
        <div class="user-section">
          <el-dropdown trigger="click">
            <div class="user-avatar">
              <el-icon><User /></el-icon>
              <span class="username">{{ userStore.userInfo?.username }}</span>
              <el-icon class="arrow"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="$router.push('/profile')">
                  <el-icon><User /></el-icon>
                  个人中心
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">
                  <el-icon><SwitchButton /></el-icon>
                  退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </header>
    
    <!-- 主体区域：左侧边栏 + 右侧内容 -->
    <div class="main-wrapper">
      <!-- 左侧边栏 -->
      <aside class="left-sidebar">
        <nav class="sidebar-menu">
          <router-link to="/chat" class="menu-item">
            <el-icon class="menu-icon"><ChatDotRound /></el-icon>
            <span class="menu-text">AI对话</span>
          </router-link>
          
          <router-link to="/courses" class="menu-item">
            <el-icon class="menu-icon"><Reading /></el-icon>
            <span class="menu-text">课程</span>
          </router-link>
          
          <router-link to="/practice" class="menu-item">
            <el-icon class="menu-icon"><EditPen /></el-icon>
            <span class="menu-text">题库</span>
          </router-link>

          <router-link to="/blog" class="menu-item">
            <el-icon class="menu-icon"><Document /></el-icon>
            <span class="menu-text">博客</span>
          </router-link>

          <router-link to="/podcast" class="menu-item">
            <el-icon class="menu-icon"><Microphone /></el-icon>
            <span class="menu-text">播客</span>
          </router-link>

          <router-link to="/concept-map" class="menu-item">
            <el-icon class="menu-icon"><Connection /></el-icon>
            <span class="menu-text">概念地图</span>
          </router-link>

          <router-link to="/multimodal" class="menu-item">
            <el-icon class="menu-icon"><Picture /></el-icon>
            <span class="menu-text">作业批改</span>
          </router-link>

          <router-link to="/socratic" class="menu-item">
            <el-icon class="menu-icon"><QuestionFilled /></el-icon>
            <span class="menu-text">苏格拉底</span>
          </router-link>

          <router-link to="/parallel-tutor" class="menu-item">
            <el-icon class="menu-icon"><Cpu /></el-icon>
            <span class="menu-text">并行教学</span>
          </router-link>

          <router-link to="/knowledge-graph" class="menu-item">
            <el-icon class="menu-icon"><Share /></el-icon>
            <span class="menu-text">知识图谱</span>
          </router-link>

          <router-link to="/mindmap-studio" class="menu-item">
            <el-icon class="menu-icon"><SetUp /></el-icon>
            <span class="menu-text">思维导图</span>
          </router-link>

          <router-link to="/comic" class="menu-item">
            <el-icon class="menu-icon"><PictureFilled /></el-icon>
            <span class="menu-text">漫画生成</span>
          </router-link>

          <router-link to="/wrong-questions" class="menu-item">
            <el-icon class="menu-icon"><DocumentCopy /></el-icon>
            <span class="menu-text">错题本</span>
          </router-link>

          <router-link to="/notes" class="menu-item">
            <el-icon class="menu-icon"><Edit /></el-icon>
            <span class="menu-text">学习笔记</span>
          </router-link>

          <router-link to="/learning-progress" class="menu-item">
            <el-icon class="menu-icon"><TrendCharts /></el-icon>
            <span class="menu-text">我的学习</span>
          </router-link>

          <router-link to="/dashboard" class="menu-item">
            <el-icon class="menu-icon"><DataAnalysis /></el-icon>
            <span class="menu-text">学习分析</span>
          </router-link>

          <router-link to="/knowledge" class="menu-item" v-if="isTeacherOrAdmin">
            <el-icon class="menu-icon"><FolderOpened /></el-icon>
            <span class="menu-text">知识库</span>
          </router-link>
          
          <router-link to="/user-management" class="menu-item" v-if="isAdmin">
            <el-icon class="menu-icon"><UserFilled /></el-icon>
            <span class="menu-text">信息管理</span>
          </router-link>

          <router-link to="/admin-console" class="menu-item" v-if="isAdmin">
            <el-icon class="menu-icon"><Monitor /></el-icon>
            <span class="menu-text">管理控制台</span>
          </router-link>
        </nav>
      </aside>
      
      <!-- 主内容区域 -->
      <main class="main-container">
        <div class="content-wrapper">
          <router-view />
        </div>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { ElMessageBox } from 'element-plus'
import {
  ChatDotRound,
  Reading,
  EditPen,
  Document,
  DocumentCopy,
  Microphone,
  ChatLineRound,
  Connection,
  FolderOpened,
  UserFilled,
  User,
  ArrowDown,
  SwitchButton,
  Picture,
  PictureFilled,
  QuestionFilled,
  Share,
  TrendCharts,
  Edit,
  DataAnalysis,
  Monitor,
  SetUp,
  Cpu
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)
const routeTitle = computed(() => route.meta?.title || '')
const isTeacherOrAdmin = computed(() => 
  ['teacher', 'admin'].includes(userStore.userInfo?.role)
)
const isAdmin = computed(() => 
  userStore.userInfo?.role === 'admin'
)

const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗?', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    userStore.logout()
    router.push('/login')
  } catch (error) {
    // 取消退出
  }
}
</script>

<style scoped>
.web-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f5f7fa;
}

/* 顶部导航栏 */
.top-header {
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  position: sticky;
  top: 0;
  z-index: 1000;
  height: 60px;
}

.header-container {
  height: 100%;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

/* Logo区域 */
.logo-section {
  flex-shrink: 0;
}

.logo-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  color: #fff;
  letter-spacing: 1px;
}

/* 用户区域 */
.user-section {
  flex-shrink: 0;
}

.user-avatar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background-color: rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.3s;
  color: #fff;
}

.user-avatar:hover {
  background-color: rgba(255, 255, 255, 0.3);
}

.username {
  font-size: 14px;
  font-weight: 500;
}

.arrow {
  font-size: 12px;
}

/* 主体区域 */
.main-wrapper {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* 左侧边栏 */
.left-sidebar {
  width: 240px;
  background-color: #fff;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.05);
  overflow-y: auto;
  flex-shrink: 0;
}

.sidebar-menu {
  padding: 24px 0;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 24px;
  color: #606266;
  text-decoration: none;
  transition: all 0.3s;
  font-size: 16px;
  border-left: 4px solid transparent;
}

.menu-item:hover {
  background-color: #f5f7fa;
  color: #52c41a;
}

.menu-item.router-link-active {
  background-color: #f0f9ff;
  color: #52c41a;
  border-left-color: #52c41a;
  font-weight: 500;
}

.menu-icon {
  font-size: 20px;
}

.menu-text {
  flex: 1;
  font-weight: 500;
}

/* 主内容区域 */
.main-container {
  flex: 1;
  overflow-y: auto;
  background-color: #f5f7fa;
}

.content-wrapper {
  padding: 24px;
  min-height: calc(100vh - 60px);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .left-sidebar {
    width: 60px;
  }
  
  .menu-text {
    display: none;
  }
  
  .menu-item {
    justify-content: center;
    padding: 14px 12px;
  }
  
  .logo-title {
    font-size: 16px;
  }
  
  .username {
    display: none;
  }
  
  .content-wrapper {
    padding: 16px;
  }
}
</style>
