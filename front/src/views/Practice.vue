<template>
  <div class="practice-page">
    <div class="page-header">
      <h2 class="page-title">📝 智能练习</h2>
      <p class="page-subtitle">通过练习巩固知识，提升学习效果</p>
    </div>
    
    <!-- 筛选栏 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filterForm" class="filter-form">
        <el-form-item label="课程">
          <el-select v-model="filterForm.course_id" placeholder="选择课程" clearable @change="loadQuestions">
            <el-option label="全部课程" :value="null" />
            <el-option
              v-for="course in courses"
              :key="course.id"
              :label="course.title"
              :value="course.id"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="难度">
          <el-select v-model="filterForm.difficulty" placeholder="选择难度" clearable @change="loadQuestions">
            <el-option label="全部难度" :value="null" />
            <el-option label="简单" value="easy" />
            <el-option label="中等" value="medium" />
            <el-option label="困难" value="hard" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="题型">
          <el-select v-model="filterForm.question_type" placeholder="选择题型" clearable @change="loadQuestions">
            <el-option label="全部题型" :value="null" />
            <el-option label="单选题" value="single_choice" />
            <el-option label="多选题" value="multiple_choice" />
            <el-option label="填空题" value="fill_blank" />
            <el-option label="简答题" value="short_answer" />
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="startPractice" :disabled="questions.length === 0">
            <el-icon><VideoPlay /></el-icon>
            开始练习
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 题目列表 -->
    <el-card v-if="!practicing" class="questions-card" shadow="never">
      <div class="questions-list">
        <div
          v-for="(question, index) in questions"
          :key="question.id"
          class="question-item"
          @click="viewQuestion(question)"
        >
          <div class="question-number">{{ index + 1 }}</div>
          <div class="question-content">
            <div class="question-text">{{ question.question }}</div>
            <div class="question-meta">
              <el-tag size="small" :type="getDifficultyType(question.difficulty)">
                {{ getDifficultyText(question.difficulty) }}
              </el-tag>
              <el-tag size="small">{{ getQuestionTypeText(question.question_type) }}</el-tag>
              <span class="score">{{ question.score }}分</span>
            </div>
          </div>
          <el-icon class="arrow-icon"><ArrowRight /></el-icon>
        </div>
      </div>
      
      <el-empty v-if="questions.length === 0" description="暂无题目" />
    </el-card>
    
    <!-- 练习界面 -->
    <el-card v-else class="practice-card" shadow="never">
      <div class="practice-header">
        <h3>第 {{ currentQuestionIndex + 1 }} / {{ questions.length }} 题</h3>
        <el-button type="danger" text @click="exitPractice">退出练习</el-button>
      </div>
      
      <div class="practice-content">
        <div class="question-info">
          <el-tag :type="getDifficultyType(currentQuestion.difficulty)">
            {{ getDifficultyText(currentQuestion.difficulty) }}
          </el-tag>
          <el-tag>{{ getQuestionTypeText(currentQuestion.question_type) }}</el-tag>
          <span class="question-score">{{ currentQuestion.score }}分</span>
        </div>
        
        <div class="question-title">{{ currentQuestion.question }}</div>
        
        <!-- 选择题选项 -->
        <el-radio-group
          v-if="currentQuestion.question_type === 'single_choice'"
          v-model="userAnswer"
          class="options-group"
        >
          <el-radio
            v-for="(option, index) in parseOptions(currentQuestion.options)"
            :key="index"
            :label="option"
            class="option-item"
          >
            {{ option }}
          </el-radio>
        </el-radio-group>
        
        <el-checkbox-group
          v-else-if="currentQuestion.question_type === 'multiple_choice'"
          v-model="userAnswerArray"
          class="options-group"
        >
          <el-checkbox
            v-for="(option, index) in parseOptions(currentQuestion.options)"
            :key="index"
            :label="option"
            class="option-item"
          >
            {{ option }}
          </el-checkbox>
        </el-checkbox-group>
        
        <!-- 填空题/简答题 -->
        <el-input
          v-else
          v-model="userAnswer"
          :type="currentQuestion.question_type === 'short_answer' ? 'textarea' : 'text'"
          :rows="5"
          placeholder="请输入答案"
          class="answer-input"
        />
        
        <!-- 答题结果 -->
        <div v-if="showResult" class="result-section">
          <el-alert
            :title="answerResult.is_correct ? '✅ 回答正确！' : '❌ 回答错误'"
            :type="answerResult.is_correct ? 'success' : 'error'"
            :closable="false"
          >
            <template #default>
              <div class="result-content">
                <p><strong>正确答案：</strong>{{ answerResult.correct_answer }}</p>
                <p v-if="answerResult.explanation"><strong>解析：</strong>{{ answerResult.explanation }}</p>
                <p><strong>得分：</strong>{{ answerResult.score }} / {{ currentQuestion.score }}</p>
                <div v-if="!answerResult.is_correct" class="wrong-actions">
                  <el-button type="warning" size="small" @click="addToWrongBook" :loading="addingToWrong">
                    <el-icon><Collection /></el-icon>
                    加入错题本
                  </el-button>
                </div>
              </div>
            </template>
          </el-alert>
        </div>
      </div>
      
      <div class="practice-actions">
        <el-button @click="prevQuestion" :disabled="currentQuestionIndex === 0">
          上一题
        </el-button>
        <el-button type="primary" @click="submitAnswer" :loading="submitting" v-if="!showResult">
          提交答案
        </el-button>
        <el-button type="primary" @click="nextQuestion" v-else>
          {{ currentQuestionIndex < questions.length - 1 ? '下一题' : '完成练习' }}
        </el-button>
      </div>
    </el-card>

    <!-- 浮动创建笔记按钮 -->
    <el-button
      v-if="practicing"
      type="success"
      class="floating-note-btn"
      @click="openNoteDialog"
      circle
      size="large"
    >
      <el-icon><Edit /></el-icon>
    </el-button>

    <!-- 创建笔记对话框 -->
    <el-dialog v-model="noteDialogVisible" title="创建题目笔记" width="600px">
      <el-form :model="noteForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="noteForm.title" placeholder="请输入笔记标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="noteForm.content" type="textarea" :rows="8" placeholder="记录您的解题思路..." />
        </el-form-item>
        <el-form-item label="笔记类型">
          <el-select v-model="noteForm.note_type" placeholder="选择类型">
            <el-option label="文本笔记" value="text" />
            <el-option label="思维导图" value="mindmap" />
            <el-option label="总结摘要" value="summary" />
            <el-option label="问题记录" value="question" />
          </el-select>
        </el-form-item>
        <el-form-item label="关联题目" v-if="currentQuestion">
          <el-input :value="currentQuestion.question" type="textarea" :rows="2" disabled />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="noteDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveNote" :loading="savingNote">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { getQuestions, submitAnswer as submitAnswerAPI, getCourses, addWrongQuestion, createNote } from '../api'
import { ElMessage } from 'element-plus'
import { VideoPlay, ArrowRight, Collection, Edit } from '@element-plus/icons-vue'

const filterForm = ref({
  course_id: null,
  difficulty: null,
  question_type: null
})

const courses = ref([])
const questions = ref([])
const practicing = ref(false)
const currentQuestionIndex = ref(0)
const userAnswer = ref('')
const userAnswerArray = ref([])
const showResult = ref(false)
const answerResult = ref(null)
const submitting = ref(false)
const addingToWrong = ref(false)

// Note dialog state
const noteDialogVisible = ref(false)
const savingNote = ref(false)
const noteForm = ref({
  title: '',
  content: '',
  note_type: 'text'  // 使用数据库定义的枚举值
})

const currentQuestion = computed(() => questions.value[currentQuestionIndex.value])

onMounted(async () => {
  await loadCourses()
  await loadQuestions()
})

const loadCourses = async () => {
  try {
    courses.value = await getCourses()
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

const loadQuestions = async () => {
  try {
    questions.value = await getQuestions({
      course_id: filterForm.value.course_id,
      difficulty: filterForm.value.difficulty,
      question_type: filterForm.value.question_type,
      limit: 50
    })
  } catch (error) {
    console.error('加载题目失败:', error)
    ElMessage.error('加载题目失败')
  }
}

const startPractice = () => {
  if (questions.value.length === 0) {
    ElMessage.warning('没有可用的题目')
    return
  }
  
  practicing.value = true
  currentQuestionIndex.value = 0
  resetAnswer()
}

const exitPractice = () => {
  practicing.value = false
  currentQuestionIndex.value = 0
  resetAnswer()
}

const viewQuestion = (question) => {
  // 可以跳转到题目详情或直接开始答题
  startPractice()
}

const resetAnswer = () => {
  userAnswer.value = ''
  userAnswerArray.value = []
  showResult.value = false
  answerResult.value = null
}

const submitAnswer = async () => {
  let answer = userAnswer.value
  
  // 多选题需要转换为JSON格式
  if (currentQuestion.value.question_type === 'multiple_choice') {
    answer = JSON.stringify(userAnswerArray.value.sort())
  }
  
  if (!answer || answer === '[]') {
    ElMessage.warning('请先作答')
    return
  }
  
  try {
    submitting.value = true
    answerResult.value = await submitAnswerAPI({
      question_id: currentQuestion.value.id,
      user_answer: answer
    })
    showResult.value = true
  } catch (error) {
    console.error('提交失败:', error)
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

const nextQuestion = () => {
  if (currentQuestionIndex.value < questions.value.length - 1) {
    currentQuestionIndex.value++
    resetAnswer()
  } else {
    ElMessage.success('练习完成！')
    exitPractice()
  }
}

const prevQuestion = () => {
  if (currentQuestionIndex.value > 0) {
    currentQuestionIndex.value--
    resetAnswer()
  }
}

const addToWrongBook = async () => {
  try {
    addingToWrong.value = true
    await addWrongQuestion({
      question_id: currentQuestion.value.id,
      user_answer: userAnswer.value || JSON.stringify(userAnswerArray.value),
      wrong_answer: userAnswer.value || JSON.stringify(userAnswerArray.value),
      correct_answer: answerResult.value.correct_answer,
      explanation: answerResult.value.explanation || currentQuestion.value.explanation,
      course_id: currentQuestion.value.course_id,
      chapter_id: currentQuestion.value.chapter_id
    })
    ElMessage.success('已加入错题本')
  } catch (error) {
    console.error('加入错题本失败:', error)
    ElMessage.error(error.response?.data?.detail || '加入错题本失败')
  } finally {
    addingToWrong.value = false
  }
}

const parseOptions = (optionsStr) => {
  try {
    return JSON.parse(optionsStr)
  } catch {
    return []
  }
}

const getDifficultyText = (difficulty) => {
  const map = { easy: '简单', medium: '中等', hard: '困难' }
  return map[difficulty] || difficulty
}

const getDifficultyType = (difficulty) => {
  const map = { easy: 'success', medium: 'warning', hard: 'danger' }
  return map[difficulty] || ''
}

const getQuestionTypeText = (type) => {
  const map = {
    single_choice: '单选题',
    multiple_choice: '多选题',
    fill_blank: '填空题',
    short_answer: '简答题'
  }
  return map[type] || type
}

const openNoteDialog = () => {
  if (!currentQuestion.value) return
  noteForm.value.title = `题目笔记 - ${currentQuestion.value.question.substring(0, 20)}...`
  noteForm.value.content = ''
  noteDialogVisible.value = true
}

const saveNote = async () => {
  if (!noteForm.value.title || !noteForm.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  try {
    savingNote.value = true
    await createNote({
      ...noteForm.value,
      course_id: currentQuestion.value.course_id,
      chapter_id: currentQuestion.value.chapter_id
    })
    ElMessage.success('笔记创建成功')
    noteDialogVisible.value = false
    // 重置表单
    noteForm.value = {
      title: '',
      content: '',
      note_type: 'text'  // 使用数据库定义的枚举值
    }
  } catch (error) {
    console.error('创建笔记失败:', error)
    ElMessage.error('创建笔记失败')
  } finally {
    savingNote.value = false
  }
}
</script>

<style scoped>
.practice-page {
  max-width: 1000px;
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

/* 筛选栏 */
.filter-card {
  margin-bottom: 20px;
}

.filter-form {
  margin-bottom: 0;
}

/* 题目列表 */
.questions-card {
  min-height: 400px;
}

.questions-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.question-item {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 20px;
  background-color: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.question-item:hover {
  border-color: #52c41a;
  box-shadow: 0 2px 12px rgba(82, 196, 26, 0.15);
}

.question-number {
  width: 40px;
  height: 40px;
  background: linear-gradient(135deg, #52c41a 0%, #95de64 100%);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  flex-shrink: 0;
}

.question-content {
  flex: 1;
}

.question-text {
  margin-bottom: 10px;
  font-size: 16px;
  color: #303133;
  font-weight: 500;
}

.question-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.score {
  color: #ff6b6b;
  font-weight: 600;
}

.arrow-icon {
  color: #909399;
  font-size: 18px;
}

/* 练习界面 */
.practice-card {
  min-height: 500px;
}

.practice-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 20px;
  border-bottom: 1px solid #ebeef5;
  margin-bottom: 30px;
}

.practice-header h3 {
  margin: 0;
  font-size: 20px;
  color: #303133;
}

.practice-content {
  min-height: 350px;
}

.question-info {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}

.question-score {
  color: #ff6b6b;
  font-weight: 600;
  margin-left: auto;
}

.question-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 30px;
  line-height: 1.8;
}

.options-group {
  display: flex;
  flex-direction: column;
  gap: 15px;
  margin-bottom: 30px;
}

.option-item {
  padding: 15px;
  border: 2px solid #ebeef5;
  border-radius: 8px;
  transition: all 0.3s;
}

.option-item:hover {
  border-color: #52c41a;
  background-color: #f0f9ff;
}

.answer-input {
  margin-bottom: 30px;
}

.result-section {
  margin-top: 30px;
}

.result-content p {
  margin: 10px 0;
  line-height: 1.8;
}

.practice-actions {
  display: flex;
  justify-content: space-between;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

/* 浮动笔记按钮 */
.floating-note-btn {
  position: fixed;
  bottom: 60px;
  right: 60px;
  z-index: 1000;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  transition: all 0.3s;
}

.floating-note-btn:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.2);
}
</style>
