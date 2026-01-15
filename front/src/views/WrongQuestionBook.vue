<template>
  <div class="wrong-question-book-page">
    <el-row :gutter="20">
      <!-- 左侧：错题列表和统计 -->
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>📕 我的错题本</span>
              <el-space>
                <el-tag type="danger">总错题: {{ stats.total_wrong }}</el-tag>
                <el-tag type="warning">未掌握: {{ stats.unmastered_count }}</el-tag>
                <el-tag type="success">已掌握: {{ stats.mastered_count }}</el-tag>
              </el-space>
            </div>
          </template>

          <el-row :gutter="20" style="margin-bottom: 20px;">
            <el-col :span="8">
              <el-select v-model="filterType" placeholder="筛选类型" @change="loadWrongQuestions" style="width: 100%;">
                <el-option label="全部错题" :value="null" />
                <el-option label="未掌握" :value="false" />
                <el-option label="已掌握" :value="true" />
              </el-select>
            </el-col>
            <el-col :span="16">
              <el-space>
                <el-button type="primary" @click="togglePracticeMode">
                  {{ practiceMode ? '退出练习' : '开始练习' }}
                </el-button>
                <el-button type="success" @click="showReviewPlanDialog = true">
                  📅 生成复习计划
                </el-button>
                <el-button type="warning" @click="handleWeaknessAnalysis">
                  📊 薄弱分析
                </el-button>
              </el-space>
            </el-col>
          </el-row>

          <div v-loading="loading">
            <!-- 练习模式 -->
            <div v-if="practiceMode && currentQuestion" class="practice-mode">
              <el-card class="question-card">
                <div class="question-header">
                  <el-tag :type="getQuestionTypeColor(currentQuestion.question_type)">
                    {{ getQuestionTypeText(currentQuestion.question_type) }}
                  </el-tag>
                  <el-tag v-if="currentQuestion.is_mastered" type="success">已掌握</el-tag>
                  <el-tag type="danger">错误次数: {{ currentQuestion.wrong_count }}</el-tag>
                </div>

                <div class="question-content">{{ currentQuestion.question_text }}</div>

                <!-- 单选题 -->
                <el-radio-group v-if="currentQuestion.question_type === 'single_choice'" v-model="practiceAnswer" class="options-group">
                  <el-radio v-for="option in parseOptions(currentQuestion.options)" :key="option" :label="option" class="option-item">
                    {{ option }}
                  </el-radio>
                </el-radio-group>

                <!-- 多选题 -->
                <el-checkbox-group v-else-if="currentQuestion.question_type === 'multiple_choice'" v-model="practiceAnswersArray" class="options-group">
                  <el-checkbox v-for="option in parseOptions(currentQuestion.options)" :key="option" :label="option" class="option-item">
                    {{ option }}
                  </el-checkbox>
                </el-checkbox-group>

                <!-- 填空/简答 -->
                <el-input v-else v-model="practiceAnswer" type="textarea" :rows="3" placeholder="请输入答案" />

                <div class="practice-actions">
                  <el-button @click="submitPractice" type="primary" :loading="submitting">提交答案</el-button>
                  <el-button @click="nextQuestion">下一题</el-button>
                  <el-button type="info" @click="handleSocraticTutor">🎓 AI引导学习</el-button>
                  <el-button type="warning" @click="handleGenerateSimilar">📝 生成相似题</el-button>
                </div>

                <!-- 答案解析 -->
                <el-alert v-if="practiceResult" :type="practiceResult.is_correct ? 'success' : 'error'" :closable="false" style="margin-top: 20px;">
                  <template #title>
                    {{ practiceResult.is_correct ? '✅ 回答正确！' : '❌ 回答错误' }}
                  </template>
                  <p><strong>正确答案：</strong>{{ practiceResult.correct_answer }}</p>
                  <p v-if="practiceResult.explanation"><strong>解析：</strong>{{ practiceResult.explanation }}</p>
                </el-alert>
              </el-card>
            </div>

            <!-- 列表模式 -->
            <el-table v-else :data="wrongQuestions" style="width: 100%" @row-click="selectQuestion">
              <el-table-column prop="question_text" label="题目" show-overflow-tooltip />
              <el-table-column prop="question_type" label="题型" width="100">
                <template #default="scope">
                  <el-tag :type="getQuestionTypeColor(scope.row.question_type)" size="small">
                    {{ getQuestionTypeText(scope.row.question_type) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column prop="wrong_count" label="错误次数" width="100" />
              <el-table-column prop="is_mastered" label="状态" width="100">
                <template #default="scope">
                  <el-tag v-if="scope.row.is_mastered" type="success" size="small">已掌握</el-tag>
                  <el-tag v-else type="danger" size="small">未掌握</el-tag>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="280">
                <template #default="scope">
                  <el-space>
                    <el-button size="small" @click.stop="markAsMastered(scope.row)" v-if="!scope.row.is_mastered">
                      标记掌握
                    </el-button>
                    <el-button size="small" type="info" @click.stop="startSocraticForQuestion(scope.row)">
                      AI引导
                    </el-button>
                    <el-button size="small" type="danger" @click.stop="handleDelete(scope.row.id)">
                      删除
                    </el-button>
                  </el-space>
                </template>
              </el-table-column>
            </el-table>

            <el-empty v-if="wrongQuestions.length === 0" description="暂无错题记录" />
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：AI功能面板 -->
      <el-col :span="8">
        <!-- 薄弱知识点分析 -->
        <el-card v-if="weaknessReport" class="ai-panel">
          <template #header>
            <div class="panel-header">
              <span>📊 薄弱知识点分析</span>
              <el-button size="small" text @click="weaknessReport = null">关闭</el-button>
            </div>
          </template>
          <div class="weakness-summary">{{ weaknessReport.summary }}</div>
          <div v-for="kp in weaknessReport.knowledge_points" :key="kp.point" class="weakness-item">
            <div class="weakness-header">
              <span class="point-name">{{ kp.point }}</span>
              <el-tag :type="getSeverityColor(kp.severity)" size="small">
                {{ getSeverityText(kp.severity) }}
              </el-tag>
            </div>
            <el-progress :percentage="Math.round(kp.mastery_rate * 100)" :status="getProgressStatus(kp.mastery_rate)" />
            <div class="weakness-actions">
              <span v-for="action in kp.suggested_actions.slice(0, 2)" :key="action" class="action-item">
                {{ action }}
              </span>
            </div>
          </div>
          <div v-if="learningPath && learningPath.length" class="learning-path">
            <strong>学习路径建议：</strong>
            <ol>
              <li v-for="(step, idx) in learningPath" :key="idx">{{ step }}</li>
            </ol>
          </div>
        </el-card>

        <!-- 复习计划 -->
        <el-card v-if="reviewPlan" class="ai-panel">
          <template #header>
            <div class="panel-header">
              <span>📅 {{ reviewPlan.plan_name }}</span>
              <el-button size="small" text @click="reviewPlan = null">关闭</el-button>
            </div>
          </template>
          <div class="plan-stats">
            <el-tag>总题数: {{ reviewPlan.statistics.total_questions }}</el-tag>
            <el-tag type="info">计划天数: {{ reviewPlan.statistics.total_days }}</el-tag>
          </div>
          <el-timeline>
            <el-timeline-item
              v-for="day in reviewPlan.schedule.slice(0, 5)"
              :key="day.day"
              :type="day.completed ? 'success' : 'primary'"
            >
              <div class="schedule-day">
                <strong>第{{ day.day }}天 ({{ day.date }})</strong>
                <el-tag size="small">{{ day.focus }}</el-tag>
              </div>
              <div class="schedule-info">
                {{ day.questions.length }}道题 · 约{{ day.estimated_time }}分钟
              </div>
            </el-timeline-item>
          </el-timeline>
        </el-card>

        <!-- 相似题目 -->
        <el-card v-if="similarQuestions && similarQuestions.length" class="ai-panel">
          <template #header>
            <div class="panel-header">
              <span>📝 相似练习题</span>
              <el-button size="small" text @click="similarQuestions = null">关闭</el-button>
            </div>
          </template>
          <div v-for="(sq, idx) in similarQuestions" :key="idx" class="similar-question">
            <div class="sq-header">
              <el-tag size="small">题目 {{ idx + 1 }}</el-tag>
            </div>
            <div class="sq-content">{{ sq.question }}</div>
            <el-collapse>
              <el-collapse-item title="查看答案">
                <p><strong>答案：</strong>{{ sq.answer }}</p>
                <p><strong>解析：</strong>{{ sq.explanation }}</p>
              </el-collapse-item>
            </el-collapse>
          </div>
        </el-card>

        <!-- 苏格拉底引导对话 -->
        <el-card v-if="socraticSession" class="ai-panel socratic-panel">
          <template #header>
            <div class="panel-header">
              <span>🎓 AI引导学习</span>
              <el-button size="small" text @click="socraticSession = null">关闭</el-button>
            </div>
          </template>
          <el-progress :percentage="Math.round(socraticSession.progress * 100)" :format="() => '理解进度'" />
          <div class="socratic-conversation">
            <div v-for="(msg, idx) in socraticConversation" :key="idx" :class="['message', msg.role]">
              <div class="message-content">{{ msg.content }}</div>
            </div>
          </div>
          <div class="socratic-input" v-if="socraticSession.should_continue !== false">
            <el-input v-model="socraticAnswer" placeholder="输入你的思考..." @keyup.enter="continueSocratic" />
            <el-button type="primary" @click="continueSocratic" :loading="socraticLoading">回答</el-button>
          </div>
          <div v-else class="socratic-complete">
            <el-result icon="success" title="学习完成" sub-title="你已经理解了这道题目！" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 复习计划对话框 -->
    <el-dialog v-model="showReviewPlanDialog" title="生成复习计划" width="400px">
      <el-form label-width="100px">
        <el-form-item label="计划类型">
          <el-select v-model="planForm.plan_type" style="width: 100%;">
            <el-option label="艾宾浩斯记忆法" value="ebbinghaus" />
            <el-option label="强化训练" value="intensive" />
            <el-option label="自定义" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="计划天数">
          <el-input-number v-model="planForm.days" :min="3" :max="30" />
        </el-form-item>
        <el-form-item label="每日时间">
          <el-input-number v-model="planForm.daily_time" :min="10" :max="120" /> 分钟
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showReviewPlanDialog = false">取消</el-button>
        <el-button type="primary" @click="generateReviewPlan" :loading="planLoading">生成计划</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getWrongQuestions, getWrongQuestionStats, deleteWrongQuestion,
  updateWrongQuestion, practiceWrongQuestion,
  generateSimilarQuestions, generateReviewPlan as apiGenerateReviewPlan,
  getWeaknessAnalysis, startSocraticTutor, continueSocraticTutor
} from '../api'

const stats = ref({ total_wrong: 0, mastered_count: 0, unmastered_count: 0 })
const wrongQuestions = ref([])
const filterType = ref(null)
const loading = ref(false)

// 练习模式
const practiceMode = ref(false)
const currentQuestion = ref(null)
const currentIndex = ref(0)
const practiceAnswer = ref('')
const practiceAnswersArray = ref([])
const practiceResult = ref(null)
const submitting = ref(false)

// AI功能状态
const weaknessReport = ref(null)
const learningPath = ref([])
const reviewPlan = ref(null)
const similarQuestions = ref(null)
const socraticSession = ref(null)
const socraticConversation = ref([])
const socraticAnswer = ref('')
const socraticLoading = ref(false)

// 对话框
const showReviewPlanDialog = ref(false)
const planForm = ref({ plan_type: 'ebbinghaus', days: 7, daily_time: 30 })
const planLoading = ref(false)

onMounted(async () => {
  await Promise.all([loadStats(), loadWrongQuestions()])
})

const loadStats = async () => {
  try {
    stats.value = await getWrongQuestionStats()
  } catch (error) {
    console.error('加载统计失败:', error)
  }
}

const loadWrongQuestions = async () => {
  try {
    loading.value = true
    wrongQuestions.value = await getWrongQuestions({ is_mastered: filterType.value })
  } catch (error) {
    ElMessage.error('加载错题列表失败')
  } finally {
    loading.value = false
  }
}

const togglePracticeMode = () => {
  practiceMode.value = !practiceMode.value
  if (practiceMode.value) {
    currentIndex.value = 0
    loadNextQuestion()
  }
}

const loadNextQuestion = () => {
  const unmastered = wrongQuestions.value.filter(q => !q.is_mastered)
  if (unmastered.length === 0) {
    ElMessage.success('所有错题都已掌握！')
    practiceMode.value = false
    return
  }
  currentQuestion.value = unmastered[currentIndex.value % unmastered.length]
  practiceResult.value = null
  practiceAnswer.value = ''
  practiceAnswersArray.value = []
}

const selectQuestion = (row) => {
  currentQuestion.value = row
  practiceMode.value = true
  practiceResult.value = null
  practiceAnswer.value = ''
}

const submitPractice = async () => {
  let answer = practiceAnswer.value
  if (currentQuestion.value.question_type === 'multiple_choice') {
    answer = JSON.stringify(practiceAnswersArray.value)
  }
  if (!answer) {
    ElMessage.warning('请先作答')
    return
  }
  try {
    submitting.value = true
    practiceResult.value = await practiceWrongQuestion(currentQuestion.value.id, answer)
    if (practiceResult.value.is_correct) {
      ElMessage.success('回答正确！')
      await Promise.all([loadStats(), loadWrongQuestions()])
    } else {
      ElMessage.error('回答错误，继续加油！')
    }
  } catch (error) {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

const nextQuestion = () => {
  currentIndex.value++
  loadNextQuestion()
}

const markAsMastered = async (row) => {
  try {
    await updateWrongQuestion(row.id, { is_mastered: true })
    ElMessage.success('已标记为掌握')
    await Promise.all([loadStats(), loadWrongQuestions()])
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这道错题吗？', '提示', { type: 'warning' })
    await deleteWrongQuestion(id)
    ElMessage.success('删除成功')
    await Promise.all([loadStats(), loadWrongQuestions()])
  } catch (error) {
    if (error !== 'cancel') ElMessage.error('删除失败')
  }
}

// AI功能
const handleWeaknessAnalysis = async () => {
  try {
    loading.value = true
    const result = await getWeaknessAnalysis({ time_range: 30 })
    weaknessReport.value = result.weakness_report
    learningPath.value = result.learning_path || []
    ElMessage.success('分析完成')
  } catch (error) {
    ElMessage.error('分析失败')
  } finally {
    loading.value = false
  }
}

const generateReviewPlan = async () => {
  try {
    planLoading.value = true
    reviewPlan.value = await apiGenerateReviewPlan(planForm.value)
    showReviewPlanDialog.value = false
    ElMessage.success('复习计划生成成功')
  } catch (error) {
    ElMessage.error('生成失败')
  } finally {
    planLoading.value = false
  }
}

const handleGenerateSimilar = async () => {
  if (!currentQuestion.value) return
  try {
    loading.value = true
    const result = await generateSimilarQuestions(currentQuestion.value.id, {
      count: 3, difficulty: 'same', variation: 'medium'
    })
    similarQuestions.value = result.similar_questions || []
    ElMessage.success('相似题目生成成功')
  } catch (error) {
    ElMessage.error('生成失败')
  } finally {
    loading.value = false
  }
}

const handleSocraticTutor = async () => {
  if (!currentQuestion.value) return
  await startSocraticForQuestion(currentQuestion.value)
}

const startSocraticForQuestion = async (question) => {
  try {
    socraticLoading.value = true
    const result = await startSocraticTutor(question.id, { mode: 'guided' })
    socraticSession.value = result
    socraticConversation.value = result.conversation || []
    ElMessage.success('AI引导已开始')
  } catch (error) {
    ElMessage.error('启动失败')
  } finally {
    socraticLoading.value = false
  }
}

const continueSocratic = async () => {
  if (!socraticAnswer.value.trim() || !socraticSession.value) return
  try {
    socraticLoading.value = true
    socraticConversation.value.push({ role: 'student', content: socraticAnswer.value })
    const result = await continueSocraticTutor({
      session_id: socraticSession.value.session_id,
      user_answer: socraticAnswer.value
    })
    socraticConversation.value.push({ role: 'tutor', content: result.feedback })
    if (result.next_question) {
      socraticConversation.value.push({ role: 'tutor', content: result.next_question })
    }
    socraticSession.value.progress = result.progress
    socraticSession.value.should_continue = result.should_continue
    socraticAnswer.value = ''
  } catch (error) {
    ElMessage.error('对话失败')
  } finally {
    socraticLoading.value = false
  }
}

const parseOptions = (optionsStr) => {
  if (!optionsStr) return []
  try { return JSON.parse(optionsStr) } catch { return [] }
}

const getQuestionTypeText = (type) => {
  const map = { single_choice: '单选', multiple_choice: '多选', fill_blank: '填空', short_answer: '简答' }
  return map[type] || type
}

const getQuestionTypeColor = (type) => {
  const map = { single_choice: 'primary', multiple_choice: 'success', fill_blank: 'warning', short_answer: 'info' }
  return map[type] || ''
}

const getSeverityColor = (severity) => {
  const map = { high: 'danger', medium: 'warning', low: 'success' }
  return map[severity] || 'info'
}

const getSeverityText = (severity) => {
  const map = { high: '薄弱', medium: '一般', low: '良好' }
  return map[severity] || severity
}

const getProgressStatus = (rate) => {
  if (rate < 0.3) return 'exception'
  if (rate < 0.6) return 'warning'
  return 'success'
}
</script>

<style scoped>
.wrong-question-book-page { padding: 20px; }
.card-header, .panel-header { display: flex; justify-content: space-between; align-items: center; }
.practice-mode { max-width: 100%; }
.question-card { margin-bottom: 20px; }
.question-header { margin-bottom: 15px; }
.question-content { font-size: 16px; line-height: 1.8; margin-bottom: 20px; }
.options-group { display: flex; flex-direction: column; gap: 10px; margin-bottom: 20px; }
.option-item { padding: 10px; border: 1px solid #dcdfe6; border-radius: 4px; }
.practice-actions { margin-top: 20px; }

.ai-panel { margin-bottom: 15px; }
.weakness-summary { margin-bottom: 15px; color: #606266; }
.weakness-item { margin-bottom: 15px; padding: 10px; background: #f5f7fa; border-radius: 4px; }
.weakness-header { display: flex; justify-content: space-between; margin-bottom: 8px; }
.point-name { font-weight: 500; }
.weakness-actions { margin-top: 8px; font-size: 12px; color: #909399; }
.action-item { display: block; }
.learning-path { margin-top: 15px; padding: 10px; background: #e6f7ff; border-radius: 4px; }
.learning-path ol { margin: 10px 0 0 20px; padding: 0; }

.plan-stats { margin-bottom: 15px; }
.schedule-day { display: flex; justify-content: space-between; align-items: center; }
.schedule-info { font-size: 12px; color: #909399; margin-top: 5px; }

.similar-question { margin-bottom: 15px; padding: 10px; background: #f5f7fa; border-radius: 4px; }
.sq-header { margin-bottom: 8px; }
.sq-content { line-height: 1.6; }

.socratic-panel { max-height: 500px; overflow-y: auto; }
.socratic-conversation { margin: 15px 0; max-height: 300px; overflow-y: auto; }
.message { padding: 10px; margin: 8px 0; border-radius: 8px; }
.message.tutor { background: #e6f7ff; }
.message.student { background: #f0f0f0; text-align: right; }
.socratic-input { display: flex; gap: 10px; }
.socratic-complete { text-align: center; padding: 20px; }
</style>
