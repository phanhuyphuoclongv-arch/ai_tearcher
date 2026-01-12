<template>
  <div class="login-container">
    <!-- 左侧介绍区域 -->
    <div class="left-section">
      <div class="intro-content">
        <h1 class="system-title">🎓 AI智能助教系统</h1>
        <p class="system-desc">基于人工智能技术的智能教学辅助平台</p>
        <div class="features">
          <div class="feature-item">
            <span class="feature-icon">💬</span>
            <div class="feature-text">
              <h3>智能对话</h3>
              <p>24小时在线答疑，即时响应学习需求</p>
            </div>
          </div>
          <div class="feature-item">
            <span class="feature-icon">📚</span>
            <div class="feature-text">
              <h3>课程管理</h3>
              <p>系统化的课程资源，轻松掌握知识体系</p>
            </div>
          </div>
          <div class="feature-item">
            <span class="feature-icon">✍️</span>
            <div class="feature-text">
              <h3>智能练习</h3>
              <p>个性化题目推荐，巩固学习效果</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 右侧登录区域 -->
    <div class="right-section">
      <div class="login-box">
        <h2 class="login-title">用户登录</h2>
        <p class="login-subtitle">欢迎回来，请登录您的账号</p>
        
        <el-form :model="loginForm" :rules="rules" ref="loginFormRef" class="login-form">
          <el-form-item prop="email">
            <el-input 
              v-model="loginForm.email" 
              placeholder="请输入邮箱" 
              prefix-icon="Message"
              size="large"
            />
          </el-form-item>
          
          <el-form-item prop="password">
            <el-input 
              v-model="loginForm.password" 
              type="password" 
              placeholder="请输入密码" 
              prefix-icon="Lock"
              show-password 
              size="large"
            />
          </el-form-item>
          
          <el-form-item>
            <el-button 
              type="primary" 
              @click="handleLogin" 
              :loading="loading" 
              size="large"
              class="login-btn"
            >
              登录
            </el-button>
          </el-form-item>
          
          <div class="register-link">
            还没有账号? <router-link to="/register">立即注册</router-link>
          </div>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()
const loginFormRef = ref(null)
const loading = ref(false)

const loginForm = reactive({
  email: '',
  password: ''
})

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ]
}

const handleLogin = async () => {
  try {
    await loginFormRef.value.validate()
    loading.value = true
    
    await userStore.loginAction(loginForm)
    
    ElMessage.success('登录成功')
    
    // 等待一下确保token存储完毕
    await new Promise(resolve => setTimeout(resolve, 100))
    
    router.push('/')
  } catch (error) {
    console.error('登录失败:', error)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
}

/* 左侧介绍区域 */
.left-section {
  flex: 0 0 70%;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 60px;
  color: white;
}

.intro-content {
  max-width: 500px;
}

.system-title {
  font-size: 48px;
  font-weight: bold;
  margin: 0 0 20px 0;
  line-height: 1.2;
}

.system-desc {
  font-size: 20px;
  margin: 0 0 60px 0;
  opacity: 0.95;
  line-height: 1.6;
}

.features {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 20px;
}

.feature-icon {
  font-size: 40px;
  flex-shrink: 0;
}

.feature-text h3 {
  margin: 0 0 8px 0;
  font-size: 20px;
  font-weight: 600;
}

.feature-text p {
  margin: 0;
  font-size: 15px;
  opacity: 0.9;
  line-height: 1.5;
}

/* 右侧登录区域 */
.right-section {
  flex: 0 0 30%;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 30px;
}

.login-box {
  width: 100%;
  background: white;
  padding: 0;
}

.login-title {
  margin: 0 0 10px 0;
  font-size: 32px;
  font-weight: 700;
  color: #333;
  text-align: center;
}

.login-subtitle {
  margin: 0 0 40px 0;
  font-size: 14px;
  color: #666;
  text-align: center;
}

.login-form {
  margin-top: 30px;
}

.login-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border: none;
}

.login-btn:hover {
  background: linear-gradient(135deg, #3da015 0%, #7ac74f 100%);
}

.register-link {
  text-align: center;
  font-size: 14px;
  color: #666;
  margin-top: 20px;
}

.register-link a {
  color: #52c41a;
  text-decoration: none;
  font-weight: 600;
}

.register-link a:hover {
  text-decoration: underline;
}

/* 响应式设计 */
@media (max-width: 968px) {
  .login-container {
    flex-direction: column;
  }
  
  .left-section {
    padding: 40px 30px;
    min-height: 50vh;
  }
  
  .system-title {
    font-size: 36px;
  }
  
  .right-section {
    padding: 40px 30px;
  }
  
  .login-box {
    padding: 40px 30px;
  }
}
</style>
