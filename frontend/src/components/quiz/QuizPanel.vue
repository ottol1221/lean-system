<script setup lang="ts">
import { ref, computed } from 'vue'
import type { Subject, QuizQuestion, Answer } from '../../types'
import { useApi } from '../../composables/useApi'

const props = defineProps<{ subject: Subject }>()
const api = useApi()

const quizCount = ref(10)
const minNum = ref(1)
const maxNum = ref(50)
const questions = ref<QuizQuestion[]>([])
const currentIndex = ref(0)
const selectedOption = ref<string | null>(null)
const answered = ref(false)
const score = ref(0)
const wrongQuestions = ref<{ question: QuizQuestion; selected: string }[]>([])
const quizFinished = ref(false)
const loading = ref(false)
const answers = ref<Record<number, Answer>>({})
const showDetail = ref<Record<number, boolean>>({})

const currentQuestion = computed(() => questions.value[currentIndex.value])
const progress = computed(() => questions.value.length ? `${currentIndex.value + 1}/${questions.value.length}` : '')

async function startQuiz() {
  loading.value = true
  try {
    questions.value = await api.getQuizQuestions(props.subject.id, {
      count: quizCount.value,
      min_num: minNum.value,
      max_num: maxNum.value,
    })
    currentIndex.value = 0
    selectedOption.value = null
    answered.value = false
    score.value = 0
    wrongQuestions.value = []
    quizFinished.value = false
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

function selectOption(letter: string) {
  if (answered.value) return
  selectedOption.value = letter
}

function confirmAnswer() {
  if (!selectedOption.value || !currentQuestion.value) return
  answered.value = true

  const correct = currentQuestion.value.answer_text?.trim().toUpperCase()
  if (selectedOption.value === correct) {
    score.value++
  } else {
    wrongQuestions.value.push({
      question: currentQuestion.value,
      selected: selectedOption.value,
    })
  }
}

function nextQuestion() {
  if (currentIndex.value < questions.value.length - 1) {
    currentIndex.value++
    selectedOption.value = null
    answered.value = false
  } else {
    quizFinished.value = true
  }
}

function retryWrong() {
  questions.value = wrongQuestions.value.map(w => w.question)
  currentIndex.value = 0
  selectedOption.value = null
  answered.value = false
  score.value = 0
  wrongQuestions.value = []
  quizFinished.value = false
}

async function toggleDetail(q: QuizQuestion) {
  if (showDetail.value[q.id]) {
    showDetail.value[q.id] = false
    return
  }
  showDetail.value[q.id] = true
  if (!answers.value[q.id]) {
    try {
      answers.value[q.id] = await api.getAnswer(q.id)
    } catch (e) {
      console.error(e)
    }
  }
}

function getOptionClass(letter: string) {
  if (!answered.value) {
    return selectedOption.value === letter
      ? 'bg-blue-100 border-blue-500'
      : 'bg-white border-gray-200 hover:border-gray-400'
  }
  const correct = currentQuestion.value?.answer_text?.trim().toUpperCase()
  if (letter === correct) return 'bg-green-100 border-green-500'
  if (letter === selectedOption.value && letter !== correct) return 'bg-red-100 border-red-500'
  return 'bg-white border-gray-200'
}
</script>

<template>
  <div>
    <!-- Quiz Controls -->
    <div v-if="!questions.length || quizFinished" class="bg-white border rounded p-4 mb-4">
      <div class="flex flex-wrap items-center gap-3">
        <label class="text-sm text-gray-600">题数:</label>
        <input v-model.number="quizCount" type="number" min="1" max="50" class="px-2 py-1 border rounded text-sm w-16" />
        <label class="text-sm text-gray-600">题号范围:</label>
        <input v-model.number="minNum" type="number" min="1" class="px-2 py-1 border rounded text-sm w-16" />
        <span class="text-gray-400">-</span>
        <input v-model.number="maxNum" type="number" max="50" class="px-2 py-1 border rounded text-sm w-16" />
        <button
          @click="startQuiz"
          :disabled="loading"
          class="px-4 py-1 bg-gray-800 text-white rounded text-sm cursor-pointer hover:bg-gray-700 disabled:opacity-50"
        >
          {{ loading ? '加载中...' : '开始刷题' }}
        </button>
      </div>
    </div>

    <!-- Quiz Result -->
    <div v-if="quizFinished" class="bg-white border rounded p-4 mb-4">
      <h3 class="text-lg font-medium mb-2">刷题完成</h3>
      <p class="text-gray-600">
        答对 <strong class="text-green-600">{{ score }}</strong> / {{ questions.length + wrongQuestions.length }} 题
      </p>
      <div v-if="wrongQuestions.length" class="mt-3">
        <h4 class="text-sm font-medium text-gray-700 mb-2">错题回顾:</h4>
        <div
          v-for="(w, i) in wrongQuestions"
          :key="i"
          class="border rounded p-2 mb-2 text-sm"
        >
          <div class="question-content" v-html="w.question.html_content"></div>
          <div class="mt-1">
            <span class="text-red-600">你的答案: {{ w.selected }}</span>
            <span class="text-green-600 ml-3">正确答案: {{ w.question.answer_text }}</span>
          </div>
        </div>
        <button @click="retryWrong" class="mt-2 px-4 py-1 bg-orange-500 text-white rounded text-sm cursor-pointer hover:bg-orange-600">
          重做错题
        </button>
      </div>
    </div>

    <!-- Current Question -->
    <div v-if="currentQuestion && !quizFinished" class="bg-white border rounded p-4">
      <!-- Progress -->
      <div class="flex items-center justify-between mb-3">
        <span class="text-sm text-gray-500">{{ progress }}</span>
        <span v-if="answered" class="text-sm" :class="selectedOption === currentQuestion.answer_text?.trim().toUpperCase() ? 'text-green-600' : 'text-red-600'">
          {{ selectedOption === currentQuestion.answer_text?.trim().toUpperCase() ? '回答正确!' : '回答错误' }}
        </span>
      </div>

      <!-- Question -->
      <div class="question-content mb-4" v-html="currentQuestion.html_content"></div>

      <!-- Options -->
      <div v-if="currentQuestion.options.length" class="space-y-2 mb-4">
        <div
          v-for="opt in currentQuestion.options"
          :key="opt.letter"
          @click="selectOption(opt.letter)"
          class="border rounded p-2 cursor-pointer transition-colors text-sm"
          :class="getOptionClass(opt.letter)"
        >
          <strong class="mr-1">{{ opt.letter }}.</strong>
          <img v-if="opt.img_src" :src="opt.img_src" class="inline-block max-h-16 ml-1" />
          <span v-else>{{ opt.content }}</span>
        </div>
      </div>

      <!-- Actions -->
      <div class="flex gap-2">
        <button
          v-if="!answered"
          @click="confirmAnswer"
          :disabled="!selectedOption"
          class="px-4 py-2 bg-gray-800 text-white rounded text-sm cursor-pointer hover:bg-gray-700 disabled:opacity-50"
        >
          确认答案
        </button>
        <button
          v-else
          @click="nextQuestion"
          class="px-4 py-2 bg-gray-800 text-white rounded text-sm cursor-pointer hover:bg-gray-700"
        >
          {{ currentIndex < questions.length - 1 ? '下一题' : '查看结果' }}
        </button>
        <button
          v-if="answered"
          @click="toggleDetail(currentQuestion)"
          class="px-4 py-2 bg-white border rounded text-sm cursor-pointer hover:bg-gray-50"
        >
          {{ showDetail[currentQuestion.id] ? '收起解析' : '查看解析' }}
        </button>
      </div>

      <!-- Answer Detail -->
      <div v-if="answered && showDetail[currentQuestion.id]" class="mt-3 p-3 bg-gray-50 rounded text-sm">
        <div v-if="answers[currentQuestion.id]?.answer_html" v-html="answers[currentQuestion.id].answer_html" class="answer-content"></div>
        <div v-else class="text-gray-400">暂无解析</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.question-content :deep(img) {
  max-width: 100%;
  height: auto;
}
.answer-content :deep(img) {
  max-width: 100%;
  height: auto;
}
</style>
