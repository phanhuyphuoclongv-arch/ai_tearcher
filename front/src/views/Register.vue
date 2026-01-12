<template>
  <div class="register-container">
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

    <!-- 右侧注册区域 -->
    <div class="right-section">
      <div class="register-box">
        <h2 class="register-title">用户注册</h2>
        <p class="register-subtitle">创建您的账号，开始学习之旅</p>
        
        <el-form :model="registerForm" :rules="rules" ref="registerFormRef" class="register-form">
          <el-form-item prop="email">
            <el-input 
              v-model="registerForm.email" 
              placeholder="请输入邮箱" 
              prefix-icon="Message"
              size="large"
            />
          </el-form-item>
          
          <!-- 验证码 -->
          <el-form-item prop="code">
            <div class="code-input-group">
              <el-input 
                v-model="registerForm.code" 
                placeholder="请输入验证码" 
                prefix-icon="Key"
                size="large"
                class="code-input"
              />
              <el-button 
                type="primary" 
                size="large"
                class="send-code-btn"
                :disabled="countdown > 0"
                :loading="sendingCode"
                @click="sendVerificationCode"
              >
                {{ countdown > 0 ? `${countdown}s` : '发送验证码' }}
              </el-button>
            </div>
          </el-form-item>
          
          <el-form-item prop="username">
            <el-input 
              v-model="registerForm.username" 
              placeholder="请输入用户名" 
              prefix-icon="User"
              size="large"
            />
          </el-form-item>
          
          <el-form-item prop="password">
            <el-input 
              v-model="registerForm.password" 
              type="password" 
              placeholder="请输入密码" 
              prefix-icon="Lock"
              show-password 
              size="large"
            />
          </el-form-item>
          
          <el-form-item prop="role">
            <el-select 
              v-model="registerForm.role" 
              placeholder="请选择角色" 
              size="large"
              style="width: 100%"
            >
              <el-option label="学生" value="student" />
              <el-option label="教师" value="teacher" />
            </el-select>
          </el-form-item>
          
          <el-form-item>
            <el-button 
              type="primary" 
              @click="handleRegister" 
              :loading="loading" 
              size="large"
              class="register-btn"
            >
              注册
            </el-button>
          </el-form-item>
          
          <div class="login-link">
            已有账号? <router-link to="/login">立即登录</router-link>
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
import request from '../utils/request'

const router = useRouter()
const userStore = useUserStore()
const registerFormRef = ref(null)
const loading = ref(false)
const sendingCode = ref(false)
const countdown = ref(0)
let timer = null

const registerForm = reactive({
  email: '',
  code: '',
  username: '',
  password: '',
  role: 'student'
})

const rules = {
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ],
  code: [
    { required: true, message: '请输入验证码', trigger: 'blur' },
    { len: 6, message: '验证码为6位数字', trigger: 'blur' }
  ],
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度至少6位', trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择角色', trigger: 'change' }
  ]
}

const sendVerificationCode = async () => {
  if (!registerForm.email) {
    ElMessage.warning('请先输入邮箱')
    return
  }
  
  // 验证邮箱格式
  const emailReg = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  if (!emailReg.test(registerForm.email)) {
    ElMessage.warning('请输入正确的邮箱格式')
    return
  }
  
  try {
    sendingCode.value = true
    await request.post('/auth/send-code', {
      email: registerForm.email,
      type: 'register'
    })
    
    ElMessage.success('验证码已发送，请查收邮件')
    
    // 开始倒计时
    countdown.value = 60
    timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) {
        clearInterval(timer)
      }
    }, 1000)
  } catch (error) {
    console.error('发送验证码失败:', error)
  } finally {
    sendingCode.value = false
  }
}

const handleRegister = async () => {
  try {
    await registerFormRef.value.validate()
    loading.value = true
    
    // 先验证验证码
    await request.post('/auth/verify-code', null, {
      params: {
        email: registerForm.email,
        code: registerForm.code,
        code_type: 'register'
      }
    })
    
    // 验证码正确，执行注册
    await userStore.registerAction({
      email: registerForm.email,
      username: registerForm.username,
      password: registerForm.password,
      role: registerForm.role
    })
    
    ElMessage.success('注册成功,请登录')
    router.push('/login')
  } catch (error) {
    console.error('注册失败:', error)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-container {
  display: flex;
  min-height: 100vh;
  overflow: hidden;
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

/* 右侧注册区域 */
.right-section {
  flex: 0 0 30%;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 30px;
}

.register-box {
  width: 100%;
  background: white;
  padding: 0;
}

.register-title {
  margin: 0 0 10px 0;
  font-size: 32px;
  font-weight: 700;
  color: #333;
  text-align: center;
}

.register-subtitle {
  margin: 0 0 40px 0;
  font-size: 14px;
  color: #666;
  text-align: center;
}

.register-form {
  margin-top: 30px;
}

.code-input-group {
  display: flex;
  gap: 10px;
  width: 100%;
}

.code-input {
  flex: 1;
}

.send-code-btn {
  min-width: 120px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border: none;
}

.send-code-btn:disabled {
  background: #c0c4cc;
}

.register-btn {
  width: 100%;
  height: 48px;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  border: none;
}

.register-btn:hover {
  background: linear-gradient(135deg, #3da015 0%, #7ac74f 100%);
}

.login-link {
  text-align: center;
  font-size: 14px;
  color: #666;
  margin-top: 20px;
}

.login-link a {
  color: #52c41a;
  text-decoration: none;
  font-weight: 600;
}

.login-link a:hover {
  text-decoration: underline;
}

/* 响应式设计 */
@media (max-width: 968px) {
  .register-container {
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
  
  .register-box {
    padding: 40px 30px;
  }
}
</style>
