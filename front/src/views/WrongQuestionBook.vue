<template>
  <div class="wrong-question-book-page">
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
        <el-col :span="12">
          <el-select v-model="filterType" placeholder="筛选类型" @change="loadWrongQuestions" style="width: 100%;">
            <el-option label="全部错题" :value="null" />
            <el-option label="未掌握" :value="false" />
            <el-option label="已掌握" :value="true" />
          </el-select>
        </el-col>
        <el-col :span="12">
          <el-button type="primary" @click="practiceMode = !practiceMode">
            {{ practiceMode ? '退出练习' : '开始练习' }}
          </el-button>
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
              <el-radio v-for="option in parseOptions(getQuestionOptions(currentQuestion))" :key="option" :label="option" class="option-item">
                {{ option }}
              </el-radio>
            </el-radio-group>

            <!-- 多选题 -->
            <el-checkbox-group v-else-if="currentQuestion.question_type === 'multiple_choice'" v-model="practiceAnswersArray" class="options-group">
              <el-checkbox v-for="option in parseOptions(getQuestionOptions(currentQuestion))" :key="option" :label="option" class="option-item">
                {{ option }}
              </el-checkbox>
            </el-checkbox-group>

            <!-- 填空/简答 -->
            <el-input v-else v-model="practiceAnswer" type="textarea" :rows="3" placeholder="请输入答案" />

            <div class="practice-actions">
              <el-button @click="submitPractice" type="primary" :loading="submitting">提交答案</el-button>
              <el-button @click="nextQuestion">下一题</el-button>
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
        <el-table v-else :data="wrongQuestions" style="width: 100%">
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
          <el-table-column label="操作" width="200">
            <template #default="scope">
              <el-button size="small" @click="markAsMastered(scope.row)" v-if="!scope.row.is_mastered">
                标记掌握
              </el-button>
              <el-button size="small" type="danger" @click="handleDelete(scope.row.id)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-empty v-if="wrongQuestions.length === 0" description="暂无错题记录" />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getWrongQuestions, getWrongQuestionStats, deleteWrongQuestion, updateWrongQuestion, practiceWrongQuestion } from '../api'

const stats = ref({
  total_wrong: 0,
  mastered_count: 0,
  unmastered_count: 0
})

const wrongQuestions = ref([])
const filterType = ref(null)
const loading = ref(false)

const practiceMode = ref(false)
const currentQuestion = ref(null)
const currentIndex = ref(0)
const practiceAnswer = ref('')
const practiceAnswersArray = ref([])
const practiceResult = ref(null)
const submitting = ref(false)

onMounted(async () => {
  await Promise.all([
    loadStats(),
    loadWrongQuestions()
  ])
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
    wrongQuestions.value = await getWrongQuestions({
      is_mastered: filterType.value
    })
  } catch (error) {
    ElMessage.error('加载错题列表失败')
  } finally {
    loading.value = false
  }
}

const markAsMastered = async (row) => {
  try {
    await updateWrongQuestion(row.id, { is_mastered: true })
    ElMessage.success('已标记为掌握')
    await Promise.all([
      loadStats(),
      loadWrongQuestions()
    ])
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这道错题吗？', '提示', {
      type: 'warning'
    })
    await deleteWrongQuestion(id)
    ElMessage.success('删除成功')
    await Promise.all([
      loadStats(),
      loadWrongQuestions()
    ])
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const startPractice = () => {
  practiceMode.value = true
  currentIndex.value = 0
  loadNextQuestion()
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
      await Promise.all([
        loadStats(),
        loadWrongQuestions()
      ])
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

const getQuestionTypeText = (type) => {
  const map = {
    single_choice: '单选',
    multiple_choice: '多选',
    fill_blank: '填空',
    short_answer: '简答'
  }
  return map[type] || type
}

const getQuestionTypeColor = (type) => {
  const map = {
    single_choice: 'primary',
    multiple_choice: 'success',
    fill_blank: 'warning',
    short_answer: 'info'
  }
  return map[type] || ''
}

const parseOptions = (optionsStr) => {
  try {
    return JSON.parse(optionsStr)
  } catch {
    return []
  }
}

const getQuestionOptions = (question) => {
  // 这里需要从题目数据中获取选项
  // 暂时返回空数组
  return '[]'
}
</script>

<style scoped>
.wrong-question-book-page {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.practice-mode {
  max-width: 800px;
  margin: 0 auto;
}

.question-card {
  margin-bottom: 20px;
}

.question-header {
  margin-bottom: 15px;
}

.question-content {
  font-size: 16px;
  line-height: 1.8;
  margin-bottom: 20px;
}

.options-group {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 20px;
}

.option-item {
  padding: 10px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
}

.practice-actions {
  margin-top: 20px;
}
</style>
