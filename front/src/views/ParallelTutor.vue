<template>
  <div class="parallel-tutor-page">
    <!-- 顶部标题区域 -->
    <div class="page-header">
      <div class="header-content">
        <h1 class="page-title">
          <el-icon><Connection /></el-icon>
          多Agent并行教学系统
        </h1>
        <p class="page-subtitle">Knowledge Agent + Quiz Agent 并行协作，Tutor Agent 整合教学</p>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/notes')" type="success" plain>
          <el-icon><Edit /></el-icon>
          学习笔记
        </el-button>
        <el-button @click="$router.push('/wrong-questions')" type="warning" plain>
          <el-icon><DocumentCopy /></el-icon>
          错题本
        </el-button>
        <el-button @click="showSystemStatus" type="info" plain>
          <el-icon><Monitor /></el-icon>
          系统状态
        </el-button>
      </div>
    </div>

    <!-- 学习进度步骤条 -->
    <div class="progress-steps" v-if="currentPhase !== 'input'">
      <el-steps :active="phaseIndex" finish-status="success" align-center>
        <el-step title="知识学习" description="阅读知识点" />
        <el-step title="练习测验" description="完成题目" />
        <el-step title="批改解析" description="查看结果" />
        <el-step title="巩固提升" description="错题巩固" />
        <el-step title="教学总结" description="AI总结" />
      </el-steps>
    </div>

    <!-- 输入区域 -->
    <div class="input-section" v-if="currentPhase === 'input'">
      <el-card shadow="hover" class="input-card">
        <div class="input-form">
          <el-input
            v-model="userQuery"
            type="textarea"
            :rows="3"
            placeholder="请输入您想学习的主题，例如：请帮我讲解梯度下降算法，并出几道练习题"
            class="query-input"
            @keyup.ctrl.enter="handleSubmit"
          />
          <div class="input-options">
            <div class="option-group">
              <span class="option-label">难度:</span>
              <el-radio-group v-model="difficulty" size="small">
                <el-radio-button value="easy">简单</el-radio-button>
                <el-radio-button value="medium">中等</el-radio-button>
                <el-radio-button value="hard">困难</el-radio-button>
              </el-radio-group>
            </div>
            <div class="option-group">
              <span class="option-label">题目数量:</span>
              <el-input-number v-model="questionCount" :min="1" :max="10" size="small" />
            </div>
            <div class="option-group">
              <span class="option-label">关联课程:</span>
              <el-select v-model="selectedCourseId" placeholder="选择课程(可选)" clearable size="small" style="width: 180px;">
                <el-option
                  v-for="course in courses"
                  :key="course.id"
                  :label="course.title"
                  :value="course.id"
                />
              </el-select>
            </div>
            <el-button type="primary" @click="handleSubmit" :loading="loading" :disabled="!userQuery.trim()">
              <el-icon><Promotion /></el-icon>
              开始教学
            </el-button>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 执行状态 -->
    <div class="execution-status" v-if="loading || executionInfo.agents_used.length > 0">
      <el-card shadow="never" class="status-card">
        <div class="status-content">
          <div class="agents-status">
            <span class="status-label">Agent执行状态:</span>
            <el-tag
              v-for="agent in allAgents"
              :key="agent"
              :type="getAgentTagType(agent)"
              effect="plain"
              class="agent-tag"
            >
              <el-icon v-if="loading && isAgentRunning(agent)" class="is-loading"><Loading /></el-icon>
              <el-icon v-else-if="executionInfo.agents_used.includes(agent)"><CircleCheck /></el-icon>
              {{ agent }}
            </el-tag>
          </div>
          <div class="execution-time" v-if="executionInfo.execution_time_ms > 0">
            <el-icon><Timer /></el-icon>
            执行耗时: {{ executionInfo.execution_time_ms.toFixed(0) }}ms
          </div>
        </div>
      </el-card>
    </div>

    <!-- 主内容区域：左右分栏 -->
    <div class="main-content" v-if="hasResult">
      <!-- 左侧：知识讲解 -->
      <div class="left-panel">
        <el-card shadow="hover" class="panel-card knowledge-card">
          <template #header>
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><Reading /></el-icon>
                <span>知识讲解</span>
              </div>
              <el-tag v-if="leftPanel.confidence > 0" type="success" size="small">
                置信度: {{ (leftPanel.confidence * 100).toFixed(0) }}%
              </el-tag>
            </div>
          </template>

          <div class="panel-content" v-loading="knowledgeLoading" element-loading-text="Knowledge Agent 生成中...">
            <div v-if="leftPanel.error" class="error-message">
              <el-alert :title="leftPanel.error" type="error" show-icon :closable="false" />
            </div>
            <div v-else-if="leftPanel.content" class="knowledge-content" v-html="renderedKnowledge"></div>
            <el-empty v-else-if="!knowledgeLoading" description="等待知识生成..." />
          </div>

          <!-- 来源引用 -->
          <div class="sources-section" v-if="leftPanel.sources && leftPanel.sources.length > 0">
            <el-divider content-position="left">
              <el-icon><Document /></el-icon>
              参考来源
            </el-divider>
            <div class="sources-list">
              <el-tag
                v-for="(source, index) in leftPanel.sources"
                :key="index"
                type="info"
                effect="plain"
                class="source-tag"
              >
                {{ source.title || `来源${index + 1}` }}
                <span v-if="source.score" class="source-score">({{ (source.score * 100).toFixed(0) }}%)</span>
              </el-tag>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 右侧：练习题 -->
      <div class="right-panel">
        <el-card shadow="hover" class="panel-card quiz-card">
          <template #header>
            <div class="panel-header">
              <div class="panel-title">
                <el-icon><EditPen /></el-icon>
                <span>{{ isReinforcementMode ? '巩固练习' : '练习题目' }}</span>
                <el-tag v-if="isReinforcementMode" type="warning" size="small" style="margin-left: 8px;">巩固模式</el-tag>
              </div>
              <div class="difficulty-tags" v-if="currentQuestions.length > 0 && !isReinforcementMode">
                <el-tag size="small" type="success" v-if="rightPanel.difficulty_distribution?.easy">
                  简单: {{ rightPanel.difficulty_distribution.easy }}
                </el-tag>
                <el-tag size="small" type="warning" v-if="rightPanel.difficulty_distribution?.medium">
                  中等: {{ rightPanel.difficulty_distribution.medium }}
                </el-tag>
                <el-tag size="small" type="danger" v-if="rightPanel.difficulty_distribution?.hard">
                  困难: {{ rightPanel.difficulty_distribution.hard }}
                </el-tag>
              </div>
            </div>
          </template>

          <div class="panel-content" v-loading="quizLoading" element-loading-text="Quiz Agent 生成中...">
            <div v-if="rightPanel.error && !isReinforcementMode" class="error-message">
              <el-alert :title="rightPanel.error" type="error" show-icon :closable="false" />
            </div>
            <div v-else-if="currentQuestions.length > 0" class="quiz-content">
              <div
                v-for="(question, qIndex) in currentQuestions"
                :key="question.id || qIndex"
                class="question-item"
                :class="{
                  'correct-question': showGradeResults && gradeResults[qIndex]?.is_correct,
                  'wrong-question': showGradeResults && gradeResults[qIndex] && !gradeResults[qIndex].is_correct
                }"
              >
                <div class="question-header">
                  <span class="question-number">题目 {{ qIndex + 1 }}</span>
                  <div class="question-tags">
                    <el-tag :type="getDifficultyType(question.difficulty)" size="small">
                      {{ getDifficultyText(question.difficulty) }}
                    </el-tag>
                    <el-tag v-if="question.is_reinforcement" type="warning" size="small">巩固题</el-tag>
                    <el-tag v-if="showGradeResults && gradeResults[qIndex]"
                            :type="gradeResults[qIndex].is_correct ? 'success' : 'danger'"
                            size="small">
                      {{ gradeResults[qIndex].is_correct ? '正确' : '错误' }}
                    </el-tag>
                  </div>
                </div>
                <div class="question-text">{{ question.text }}</div>
                <el-radio-group v-model="currentAnswers[qIndex]" class="choices-group">
                  <el-radio
                    v-for="(choice, cIndex) in question.choices"
                    :key="cIndex"
                    :value="choice.charAt(0)"
                    :disabled="showGradeResults"
                    class="choice-item"
                    :class="{
                      'correct-choice': showGradeResults && choice.charAt(0) === question.answer,
                      'wrong-choice': showGradeResults && currentAnswers[qIndex] === choice.charAt(0) && currentAnswers[qIndex] !== question.answer
                    }"
                  >
                    {{ choice }}
                    <el-icon v-if="showGradeResults && choice.charAt(0) === question.answer" class="correct-icon"><CircleCheck /></el-icon>
                    <el-icon v-if="showGradeResults && currentAnswers[qIndex] === choice.charAt(0) && currentAnswers[qIndex] !== question.answer" class="wrong-icon"><CircleClose /></el-icon>
                  </el-radio>
                </el-radio-group>

                <!-- 答案解析（批改后显示） -->
                <div v-if="showGradeResults && gradeResults[qIndex]" class="explanation-section">
                  <el-alert
                    :type="gradeResults[qIndex].is_correct ? 'success' : 'warning'"
                    :closable="false"
                    class="grade-alert"
                  >
                    <template #title>
                      <span v-if="gradeResults[qIndex].is_correct">回答正确！</span>
                      <span v-else>正确答案是：{{ gradeResults[qIndex].correct_answer }}</span>
                    </template>
                  </el-alert>
                  <div class="explanation-content">
                    <div class="explanation-title">
                      <el-icon><InfoFilled /></el-icon>
                      解析
                    </div>
                    <div class="explanation-text">{{ gradeResults[qIndex].explanation }}</div>
                    <div v-if="gradeResults[qIndex].knowledge_point" class="knowledge-point-tag">
                      <el-tag type="info" size="small">知识点：{{ gradeResults[qIndex].knowledge_point }}</el-tag>
                    </div>
                    <!-- 错题操作按钮 -->
                    <div v-if="!gradeResults[qIndex].is_correct" class="wrong-actions">
                      <el-button
                        type="warning"
                        size="small"
                        @click="addQuestionToWrongBook(qIndex)"
                        :loading="addingToWrongBook[qIndex]"
                      >
                        <el-icon><Collection /></el-icon>
                        加入错题本
                      </el-button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <el-empty v-else-if="!quizLoading" description="等待题目生成..." />
          </div>
          <div class="quiz-actions" v-if="currentQuestions.length > 0">
            <!-- 未批改状态：显示提交按钮 -->
            <div v-if="!showGradeResults" class="submit-section">
              <el-button type="primary" @click="submitForGrading" :loading="gradingLoading" :disabled="!canSubmit">
                <el-icon><Check /></el-icon>
                提交答案
              </el-button>
              <span class="answer-progress">已答 {{ answeredCount }}/{{ currentQuestions.length }} 题</span>
            </div>

            <!-- 批改后状态 -->
            <div v-else class="graded-section">
              <!-- 得分展示 -->
              <div class="score-display">
                <el-result
                  :icon="currentScore >= 60 ? 'success' : 'warning'"
                  :title="`得分: ${currentScore}分`"
                  :sub-title="`正确 ${currentCorrectCount}/${currentQuestions.length} 题`"
                />
              </div>

              <!-- 操作按钮 -->
              <div class="action-buttons">
                <!-- 有错题时显示巩固选项 -->
                <div v-if="hasWrongQuestions && !isReinforcementMode" class="reinforcement-option">
                  <el-button type="warning" @click="getReinforcementQuestions" :loading="reinforcementLoading">
                    <el-icon><Refresh /></el-icon>
                    获取巩固题目 ({{ wrongQuestionCount }}道错题)
                  </el-button>
                </div>

                <!-- 生成教学总结按钮 -->
                <el-button type="success" @click="generateSummary" :loading="summaryLoading">
                  <el-icon><UserFilled /></el-icon>
                  {{ isReinforcementMode ? '生成最终总结' : '生成教学总结' }}
                </el-button>

                <!-- 重新开始 -->
                <el-button @click="resetAll" type="info" plain>
                  <el-icon><RefreshRight /></el-icon>
                  重新开始
                </el-button>
              </div>
            </div>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 教学总结区域 -->
    <div class="tutor-section" v-if="teachingSummary">
      <el-card shadow="hover" class="tutor-card">
        <template #header>
          <div class="panel-header">
            <div class="panel-title">
              <el-icon><UserFilled /></el-icon>
              <span>AI教师总结</span>
            </div>
            <el-tag v-if="masteryLevel" :type="getMasteryTagType(masteryLevel)" size="small">
              {{ masteryLevel }}
            </el-tag>
          </div>
        </template>
        <div class="tutor-content" v-html="renderedSummary"></div>

        <!-- 学习建议 -->
        <div v-if="learningSuggestions.length > 0" class="suggestions-section">
          <el-divider content-position="left">
            <el-icon><Opportunity /></el-icon>
            学习建议
          </el-divider>
          <ul class="suggestions-list">
            <li v-for="(suggestion, index) in learningSuggestions" :key="index">
              {{ suggestion }}
            </li>
          </ul>
        </div>
      </el-card>
    </div>

    <!-- 系统状态对话框 -->
    <el-dialog v-model="statusDialogVisible" title="系统状态" width="500px">
      <div class="system-status">
        <el-descriptions :column="1" border>
          <el-descriptions-item label="系统状态">
            <el-tag type="success">{{ systemStatus.status }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="系统描述">
            {{ systemStatus.description }}
          </el-descriptions-item>
        </el-descriptions>
        <el-divider>可用Agent</el-divider>
        <div class="agent-list">
          <div v-for="agent in systemStatus.agents" :key="agent.name" class="agent-item">
            <div class="agent-name">
              <el-icon><Cpu /></el-icon>
              {{ agent.name }}
            </div>
            <div class="agent-desc">{{ agent.description }}</div>
            <el-tag :type="agent.status === 'active' ? 'success' : 'danger'" size="small">
              {{ agent.status === 'active' ? '运行中' : '离线' }}
            </el-tag>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 浮动笔记按钮 -->
    <el-button
      v-if="currentPhase !== 'input'"
      type="success"
      class="floating-note-btn"
      @click="openNoteDialog"
      circle
      size="large"
    >
      <el-icon><Edit /></el-icon>
    </el-button>

    <!-- 笔记对话框 -->
    <el-dialog v-model="noteDialogVisible" title="创建学习笔记" width="600px">
      <el-form :model="noteForm" label-width="80px">
        <el-form-item label="标题">
          <el-input v-model="noteForm.title" placeholder="请输入笔记标题" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="noteForm.content" type="textarea" :rows="8" placeholder="记录您的学习心得..." />
        </el-form-item>
        <el-form-item label="笔记类型">
          <el-select v-model="noteForm.note_type" placeholder="选择类型">
            <el-option label="文本笔记" value="text" />
            <el-option label="思维导图" value="mindmap" />
            <el-option label="总结摘要" value="summary" />
            <el-option label="问题记录" value="question" />
          </el-select>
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
import { ElMessage } from 'element-plus'
import {
  Connection, Monitor, Promotion, Loading, CircleCheck, Timer,
  Reading, Document, EditPen, Check, CircleClose, RefreshRight,
  UserFilled, Cpu, Refresh, InfoFilled, Collection, DocumentCopy
} from '@element-plus/icons-vue'
import MarkdownIt from 'markdown-it'
import {
  parallelTeach,
  getParallelTutorStatus,
  getCourses,
  gradeAnswers,
  recommendSimilarQuestions,
  generateTutorSummary,
  getKnowledgeOnly,
  getQuizOnly,
  addWrongQuestion,
  createNote
} from '@/api'

const md = new MarkdownIt()

// ==================== 基础状态 ====================
const loading = ref(false)
const userQuery = ref('')
const difficulty = ref('medium')
const questionCount = ref(3)
const selectedCourseId = ref(null)
const courses = ref([])
const currentTopic = ref('')

// 学习阶段: input -> learning -> quiz -> graded -> reinforcement -> summary
const currentPhase = ref('input')

// ==================== 执行信息 ====================
const executionInfo = ref({
  agents_used: [],
  execution_time_ms: 0
})
const allAgents = ['KnowledgeAgent', 'QuizAgent', 'TutorAgent']

// ==================== 面板数据 ====================
const leftPanel = ref({
  type: 'knowledge',
  content: '',
  sources: [],
  confidence: 0,
  error: null
})

const rightPanel = ref({
  type: 'quiz',
  questions: [],
  difficulty_distribution: {},
  error: null
})

// ==================== 题目和答案 ====================
const originalQuestions = ref([])  // 原始题目
const reinforcementQuestions = ref([])  // 巩固题目
const currentAnswers = ref([])  // 当前答案
const isReinforcementMode = ref(false)  // 是否在巩固模式

// ==================== 批改结果 ====================
const showGradeResults = ref(false)
const gradeResults = ref([])
const currentScore = ref(0)
const currentCorrectCount = ref(0)
const weakPoints = ref([])

// 保存初次测验结果用于最终总结
const initialQuizResults = ref(null)
const reinforcementGradeResults = ref(null)

// ==================== 加载状态 ====================
const knowledgeLoading = ref(false)  // 知识面板加载状态
const quizLoading = ref(false)       // 题目面板加载状态
const gradingLoading = ref(false)
const reinforcementLoading = ref(false)
const summaryLoading = ref(false)
const addingToWrongBook = ref({})    // 加入错题本加载状态（按题目索引）

// ==================== 笔记功能 ====================
const noteDialogVisible = ref(false)
const savingNote = ref(false)
const noteForm = ref({
  title: '',
  content: '',
  note_type: 'text'  // 使用数据库定义的枚举值
})

// ==================== 教学总结 ====================
const teachingSummary = ref('')
const learningSuggestions = ref([])
const masteryLevel = ref('')

// ==================== 系统状态 ====================
const statusDialogVisible = ref(false)
const systemStatus = ref({
  status: 'unknown',
  agents: [],
  description: ''
})

// ==================== 计算属性 ====================
const hasResult = computed(() => {
  // 当开始加载时就显示面板，让用户看到并行加载效果
  return knowledgeLoading.value || quizLoading.value ||
    leftPanel.value.content || currentQuestions.value.length > 0 ||
    leftPanel.value.error || rightPanel.value.error
})

const currentQuestions = computed(() => {
  return isReinforcementMode.value ? reinforcementQuestions.value : originalQuestions.value
})

const renderedKnowledge = computed(() => {
  if (!leftPanel.value.content) return ''
  return md.render(leftPanel.value.content)
})

const renderedSummary = computed(() => {
  if (!teachingSummary.value) return ''
  return md.render(teachingSummary.value)
})

const canSubmit = computed(() => {
  return currentQuestions.value.length > 0 &&
    currentAnswers.value.filter(a => a !== null && a !== undefined && a !== '').length === currentQuestions.value.length
})

const answeredCount = computed(() => {
  return currentAnswers.value.filter(a => a !== null && a !== undefined && a !== '').length
})

const hasWrongQuestions = computed(() => {
  return gradeResults.value.some(r => !r.is_correct)
})

const wrongQuestionCount = computed(() => {
  return gradeResults.value.filter(r => !r.is_correct).length
})

const phaseIndex = computed(() => {
  const phases = ['input', 'learning', 'quiz', 'graded', 'reinforcement', 'summary']
  return phases.indexOf(currentPhase.value)
})

// ==================== 方法 ====================

// 提取主题（简单处理）
const extractTopic = (input) => {
  let topic = input
  const removeWords = ['请', '帮我', '讲解', '解释', '学习', '了解', '练习', '题目', '出题', '并', '和', '以及']
  removeWords.forEach(word => {
    topic = topic.replace(new RegExp(word, 'g'), '')
  })
  return topic.trim() || input
}

// 开始教学 - 并行调用两个API
const handleSubmit = async () => {
  if (!userQuery.value.trim()) {
    ElMessage.warning('请输入学习主题')
    return
  }

  loading.value = true
  resetResults()
  currentPhase.value = 'learning'

  // 提取主题
  const topic = extractTopic(userQuery.value)
  currentTopic.value = topic

  // 设置各自的加载状态
  knowledgeLoading.value = true
  quizLoading.value = true

  const startTime = Date.now()

  // 并行调用两个API - 用户可以看到左右面板各自独立加载
  const knowledgePromise = getKnowledgeOnly(topic, selectedCourseId.value)
    .then(response => {
      knowledgeLoading.value = false
      if (response.success) {
        leftPanel.value = {
          type: 'knowledge',
          content: response.content || '',
          sources: response.sources || [],
          confidence: response.confidence || 0,
          error: response.error
        }
        // 更新Agent状态
        if (!executionInfo.value.agents_used.includes('KnowledgeAgent')) {
          executionInfo.value.agents_used.push('KnowledgeAgent')
        }
      } else {
        leftPanel.value.error = response.error || '知识生成失败'
      }
    })
    .catch(error => {
      knowledgeLoading.value = false
      leftPanel.value.error = error.message || '知识生成失败'
    })

  const quizPromise = getQuizOnly(topic, questionCount.value, difficulty.value)
    .then(response => {
      quizLoading.value = false
      if (response.success) {
        rightPanel.value = {
          type: 'quiz',
          questions: response.questions || [],
          difficulty_distribution: response.difficulty_distribution || {},
          error: response.error
        }
        originalQuestions.value = response.questions || []
        currentAnswers.value = new Array(originalQuestions.value.length).fill('')
        // 更新Agent状态
        if (!executionInfo.value.agents_used.includes('QuizAgent')) {
          executionInfo.value.agents_used.push('QuizAgent')
        }
      } else {
        rightPanel.value.error = response.error || '题目生成失败'
      }
    })
    .catch(error => {
      quizLoading.value = false
      rightPanel.value.error = error.message || '题目生成失败'
    })

  // 等待两个请求都完成
  try {
    await Promise.all([knowledgePromise, quizPromise])

    executionInfo.value.execution_time_ms = Date.now() - startTime
    currentPhase.value = 'quiz'
    ElMessage.success('知识和题目并行生成完成，请开始作答')
  } catch (error) {
    console.error('并行教学请求失败:', error)
    ElMessage.error('请求失败: ' + (error.message || '未知错误'))
  } finally {
    loading.value = false
  }
}

// 提交答案进行批改
const submitForGrading = async () => {
  if (!canSubmit.value) {
    ElMessage.warning('请完成所有题目后再提交')
    return
  }

  gradingLoading.value = true

  try {
    const response = await gradeAnswers({
      topic: currentTopic.value,
      questions: currentQuestions.value,
      user_answers: currentAnswers.value
    })

    if (response.success) {
      gradeResults.value = response.results
      currentScore.value = response.score
      currentCorrectCount.value = response.correct_count
      weakPoints.value = response.weak_points || []
      showGradeResults.value = true

      // 保存结果
      if (!isReinforcementMode.value) {
        initialQuizResults.value = {
          score: response.score,
          correct_count: response.correct_count,
          total_count: response.total_count,
          weak_points: response.weak_points || []
        }
        currentPhase.value = 'graded'
      } else {
        reinforcementGradeResults.value = {
          score: response.score,
          correct_count: response.correct_count,
          total_count: response.total_count
        }
      }

      ElMessage.success('批改完成')
    } else {
      ElMessage.error('批改失败')
    }
  } catch (error) {
    console.error('批改请求失败:', error)
    ElMessage.error('批改失败: ' + (error.message || '未知错误'))
  } finally {
    gradingLoading.value = false
  }
}

// 获取巩固题目
const getReinforcementQuestions = async () => {
  reinforcementLoading.value = true

  try {
    // 获取错题
    const wrongQuestions = gradeResults.value
      .filter(r => !r.is_correct)
      .map((r) => ({
        ...originalQuestions.value[r.question_index],
        knowledge_point: r.knowledge_point
      }))

    const response = await recommendSimilarQuestions({
      topic: currentTopic.value,
      wrong_questions: wrongQuestions,
      difficulty: difficulty.value,
      count: 2
    })

    if (response.success && response.reinforcement_questions.length > 0) {
      reinforcementQuestions.value = response.reinforcement_questions
      currentAnswers.value = new Array(reinforcementQuestions.value.length).fill('')
      isReinforcementMode.value = true
      showGradeResults.value = false
      gradeResults.value = []
      currentPhase.value = 'reinforcement'

      ElMessage.success(`已生成 ${reinforcementQuestions.value.length} 道巩固题目`)
    } else {
      ElMessage.warning('暂无巩固题目')
    }
  } catch (error) {
    console.error('获取巩固题目失败:', error)
    ElMessage.error('获取巩固题目失败: ' + (error.message || '未知错误'))
  } finally {
    reinforcementLoading.value = false
  }
}

// 生成教学总结
const generateSummary = async () => {
  summaryLoading.value = true
  executionInfo.value.agents_used.push('TutorAgent')

  try {
    const response = await generateTutorSummary({
      topic: currentTopic.value,
      knowledge_content: leftPanel.value.content,
      quiz_results: initialQuizResults.value || {
        score: currentScore.value,
        correct_count: currentCorrectCount.value,
        total_count: currentQuestions.value.length,
        weak_points: weakPoints.value
      },
      reinforcement_results: reinforcementGradeResults.value
    })

    if (response.success) {
      teachingSummary.value = response.teaching_summary
      learningSuggestions.value = response.learning_suggestions || []
      masteryLevel.value = response.mastery_level || ''
      currentPhase.value = 'summary'

      ElMessage.success('教学总结生成完成')
    } else {
      ElMessage.error('生成总结失败')
    }
  } catch (error) {
    console.error('生成总结失败:', error)
    ElMessage.error('生成总结失败: ' + (error.message || '未知错误'))
  } finally {
    summaryLoading.value = false
  }
}

// 重置所有结果
const resetResults = () => {
  leftPanel.value = { type: 'knowledge', content: '', sources: [], confidence: 0, error: null }
  rightPanel.value = { type: 'quiz', questions: [], difficulty_distribution: {}, error: null }
  originalQuestions.value = []
  reinforcementQuestions.value = []
  currentAnswers.value = []
  isReinforcementMode.value = false
  showGradeResults.value = false
  gradeResults.value = []
  currentScore.value = 0
  currentCorrectCount.value = 0
  weakPoints.value = []
  initialQuizResults.value = null
  reinforcementGradeResults.value = null
  teachingSummary.value = ''
  learningSuggestions.value = []
  masteryLevel.value = ''
  executionInfo.value = { agents_used: [], execution_time_ms: 0 }
  knowledgeLoading.value = false
  quizLoading.value = false
}

// 完全重新开始
const resetAll = () => {
  resetResults()
  currentPhase.value = 'input'
  currentTopic.value = ''
}

// 辅助方法
const getAgentTagType = (agent) => {
  if (loading.value && isAgentRunning(agent)) return 'warning'
  if (executionInfo.value.agents_used.includes(agent)) return 'success'
  return 'info'
}

const isAgentRunning = (agent) => {
  const order = ['KnowledgeAgent', 'QuizAgent', 'TutorAgent']
  const currentIndex = executionInfo.value.agents_used.length
  return order.indexOf(agent) === currentIndex
}

const getDifficultyType = (diff) => {
  const types = { easy: 'success', medium: 'warning', hard: 'danger' }
  return types[diff] || 'info'
}

const getDifficultyText = (diff) => {
  const texts = { easy: '简单', medium: '中等', hard: '困难' }
  return texts[diff] || diff
}

const getMasteryTagType = (level) => {
  if (level.includes('优秀')) return 'success'
  if (level.includes('良好') || level.includes('进步')) return 'warning'
  return 'danger'
}

const showSystemStatus = async () => {
  try {
    const status = await getParallelTutorStatus()
    systemStatus.value = status
    statusDialogVisible.value = true
  } catch (error) {
    ElMessage.error('获取系统状态失败')
  }
}

const loadCourses = async () => {
  try {
    const data = await getCourses()
    courses.value = data || []
  } catch (error) {
    console.error('加载课程列表失败:', error)
  }
}

// 加入错题本
const addQuestionToWrongBook = async (qIndex) => {
  const question = currentQuestions.value[qIndex]
  const gradeResult = gradeResults.value[qIndex]

  if (!question || !gradeResult) return

  try {
    addingToWrongBook.value[qIndex] = true
    await addWrongQuestion({
      question_id: null, // 并行教学生成的题目没有question_id
      user_answer: currentAnswers.value[qIndex],
      wrong_answer: currentAnswers.value[qIndex],
      correct_answer: gradeResult.correct_answer,
      explanation: gradeResult.explanation,
      course_id: selectedCourseId.value,
      chapter_id: null,
      question_text: question.text,
      question_type: 'single_choice',
      options: JSON.stringify(question.choices)
    })
    ElMessage.success('已加入错题本')
  } catch (error) {
    console.error('加入错题本失败:', error)
    ElMessage.error(error.response?.data?.detail || '加入错题本失败')
  } finally {
    addingToWrongBook.value[qIndex] = false
  }
}

// 打开笔记对话框
const openNoteDialog = () => {
  noteForm.value.title = `${currentTopic.value} - 学习笔记`
  noteForm.value.content = ''
  noteForm.value.note_type = 'text'  // 使用数据库定义的枚举值
  noteDialogVisible.value = true
}

// 保存笔记
const saveNote = async () => {
  if (!noteForm.value.title || !noteForm.value.content) {
    ElMessage.warning('请填写标题和内容')
    return
  }

  try {
    savingNote.value = true
    await createNote({
      ...noteForm.value,
      course_id: selectedCourseId.value,
      chapter_id: null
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

onMounted(() => {
  loadCourses()
})
</script>

<style scoped>
.parallel-tutor-page {
  padding: 24px;
  max-width: 1600px;
  margin: 0 auto;
}

/* 页面头部 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 28px;
  font-weight: 700;
  color: #303133;
  margin: 0;
}

.page-title .el-icon {
  color: #667eea;
}

.page-subtitle {
  margin: 8px 0 0 0;
  color: #909399;
  font-size: 14px;
}

/* 进度步骤条 */
.progress-steps {
  margin-bottom: 24px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

/* 输入区域 */
.input-section {
  margin-bottom: 24px;
}

.input-card {
  background: linear-gradient(135deg, #f5f7fa 0%, #fff 100%);
}

.input-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.query-input :deep(.el-textarea__inner) {
  font-size: 15px;
  line-height: 1.6;
}

.input-options {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.option-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.option-label {
  color: #606266;
  font-size: 14px;
}

/* 执行状态 */
.execution-status {
  margin-bottom: 24px;
}

.status-card {
  background: #f9fafb;
}

.status-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.agents-status {
  display: flex;
  align-items: center;
  gap: 12px;
}

.status-label {
  color: #606266;
  font-size: 14px;
}

.agent-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.execution-time {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 13px;
}

/* 主内容区域 - 左右分栏 */
.main-content {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  margin-bottom: 24px;
}

.panel-card {
  height: 100%;
  min-height: 500px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.panel-content {
  min-height: 300px;
}

/* 知识面板 */
.knowledge-card .panel-title .el-icon {
  color: #409eff;
}

.knowledge-content {
  line-height: 1.8;
  color: #303133;
}

.knowledge-content :deep(h1),
.knowledge-content :deep(h2),
.knowledge-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
  color: #303133;
}

.knowledge-content :deep(p) {
  margin-bottom: 12px;
}

.knowledge-content :deep(code) {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
}

.knowledge-content :deep(pre) {
  background: #f5f7fa;
  padding: 16px;
  border-radius: 8px;
  overflow-x: auto;
}

.knowledge-content :deep(ul),
.knowledge-content :deep(ol) {
  padding-left: 20px;
  margin-bottom: 12px;
}

/* 来源引用 */
.sources-section {
  margin-top: 20px;
}

.sources-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.source-tag {
  cursor: pointer;
}

.source-score {
  margin-left: 4px;
  opacity: 0.7;
}

/* 练习面板 */
.quiz-card .panel-title .el-icon {
  color: #e6a23c;
}

.difficulty-tags {
  display: flex;
  gap: 8px;
}

.quiz-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.question-item {
  padding: 16px;
  background: #f9fafb;
  border-radius: 8px;
  border-left: 4px solid #dcdfe6;
  transition: all 0.3s;
}

.question-item.correct-question {
  border-left-color: #67c23a;
  background: #f0f9eb;
}

.question-item.wrong-question {
  border-left-color: #f56c6c;
  background: #fef0f0;
}

.question-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.question-number {
  font-weight: 600;
  color: #303133;
}

.question-tags {
  display: flex;
  gap: 8px;
}

.question-text {
  font-size: 15px;
  color: #303133;
  margin-bottom: 16px;
  line-height: 1.6;
}

.choices-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.choice-item {
  display: flex;
  align-items: center;
  padding: 10px 12px;
  background: #fff;
  border-radius: 6px;
  margin-right: 0 !important;
  transition: all 0.3s;
}

.choice-item.correct-choice {
  background: #e1f3d8;
  border: 1px solid #67c23a;
}

.choice-item.wrong-choice {
  background: #fde2e2;
  border: 1px solid #f56c6c;
}

.correct-icon {
  color: #67c23a;
  margin-left: 8px;
}

.wrong-icon {
  color: #f56c6c;
  margin-left: 8px;
}

/* 解析区域 */
.explanation-section {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px dashed #dcdfe6;
}

.grade-alert {
  margin-bottom: 12px;
}

.explanation-content {
  background: #fff;
  padding: 12px;
  border-radius: 6px;
}

.explanation-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.explanation-text {
  color: #606266;
  line-height: 1.6;
}

.knowledge-point-tag {
  margin-top: 8px;
}

/* 操作按钮区域 */
.quiz-actions {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #ebeef5;
}

.submit-section {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}

.answer-progress {
  color: #909399;
  font-size: 14px;
}

.graded-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}

.score-display {
  width: 100%;
}

.score-display :deep(.el-result) {
  padding: 16px 0;
}

.action-buttons {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
}

.reinforcement-option {
  width: 100%;
  text-align: center;
  margin-bottom: 8px;
}

/* 教学总结区域 */
.tutor-section {
  margin-bottom: 24px;
}

.tutor-card .panel-title .el-icon {
  color: #67c23a;
}

.tutor-content {
  line-height: 1.8;
  color: #303133;
}

.tutor-content :deep(h1),
.tutor-content :deep(h2),
.tutor-content :deep(h3) {
  margin-top: 20px;
  margin-bottom: 12px;
}

.tutor-content :deep(p) {
  margin-bottom: 12px;
}

/* 学习建议 */
.suggestions-section {
  margin-top: 20px;
}

.suggestions-list {
  padding-left: 20px;
  margin: 0;
}

.suggestions-list li {
  color: #606266;
  line-height: 1.8;
  margin-bottom: 8px;
}

/* 系统状态对话框 */
.system-status {
  padding: 16px 0;
}

.agent-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.agent-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f9fafb;
  border-radius: 8px;
}

.agent-name {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
  min-width: 140px;
}

.agent-desc {
  flex: 1;
  color: #606266;
  font-size: 13px;
}

/* 错误消息 */
.error-message {
  margin-bottom: 16px;
}

/* 错题操作按钮 */
.wrong-actions {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #e4e7ed;
}

/* 浮动笔记按钮 */
.floating-note-btn {
  position: fixed;
  bottom: 80px;
  right: 40px;
  z-index: 1000;
  box-shadow: 0 4px 12px rgba(82, 196, 26, 0.4);
}

.floating-note-btn:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 16px rgba(82, 196, 26, 0.5);
}

/* 响应式 */
@media (max-width: 1200px) {
  .main-content {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .parallel-tutor-page {
    padding: 16px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .input-options {
    flex-direction: column;
    align-items: flex-start;
  }

  .status-content {
    flex-direction: column;
    gap: 12px;
    align-items: flex-start;
  }
}
</style>
