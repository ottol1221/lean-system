<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import type { Subject, AIQuestion } from '../../types'
import { useApi } from '../../composables/useApi'

const props = defineProps<{ subject: Subject }>()
const api = useApi()

const count = ref(5)
const difficulty = ref('medium')
const selectedTopic = ref('')
const customTopic = ref('')
const useExamples = ref(true)
const loading = ref(false)
const error = ref('')
const generatedQuestions = ref<AIQuestion[]>([])
const savedQuestions = ref<AIQuestion[]>([])
const showAnswer = ref<Record<number, boolean>>({})
const activeView = ref<'generate' | 'history'>('generate')
const topics = ref<string[]>([])
const topicsLoading = ref(false)

const difficulties = [
  { value: 'easy', label: '简单' },
  { value: 'medium', label: '中等' },
  { value: 'hard', label: '困难' },
]

const topic = computed(() => selectedTopic.value === '__custom__' ? customTopic.value : selectedTopic.value)

onMounted(() => {
  fetchSavedQuestions()
  fetchTopics()
})

// 当学科变化时重新获取主题
watch(() => props.subject.id, () => {
  fetchTopics()
  selectedTopic.value = ''
  customTopic.value = ''
})

async function fetchTopics() {
  topicsLoading.value = true
  try {
    topics.value = await api.getTopics(props.subject.id, 20)
  } catch (e) {
    console.error('获取主题失败:', e)
    topics.value = []
  } finally {
    topicsLoading.value = false
  }
}

async function generate() {
  loading.value = true
  error.value = ''
  try {
    const resp = await api.generateQuestions(props.subject.id, {
      count: count.value,
      difficulty: difficulty.value,
      topic: topic.value,
      use_existing_as_example: useExamples.value,
    })
    generatedQuestions.value = resp.items
    await fetchSavedQuestions()
  } catch (e: any) {
    error.value = e.message || '生成失败'
  } finally {
    loading.value = false
  }
}

async function fetchSavedQuestions() {
  try {
    const resp = await api.getAIQuestions(props.subject.id, { per_page: 100 })
    savedQuestions.value = resp.items
  } catch (e) {
    console.error(e)
  }
}

async function deleteQuestion(id: number) {
  try {
    await api.deleteAIQuestion(id)
    savedQuestions.value = savedQuestions.value.filter(q => q.id !== id)
    generatedQuestions.value = generatedQuestions.value.filter(q => q.id !== id)
  } catch (e) {
    console.error(e)
  }
}

async function clearAll() {
  if (!confirm('确定清空所有AI题目？')) return
  try {
    await api.clearAIQuestions(props.subject.id)
    savedQuestions.value = []
    generatedQuestions.value = []
  } catch (e) {
    console.error(e)
  }
}

function toggleAnswer(id: number) {
  showAnswer.value[id] = !showAnswer.value[id]
}
</script>

<template>
  <div>
    <!-- Tab切换 -->
    <div class="flex gap-2 mb-4">
      <button
        @click="activeView = 'generate'"
        class="px-3 py-1 text-sm rounded cursor-pointer"
        :class="activeView === 'generate' ? 'bg-gray-800 text-white' : 'bg-white border hover:bg-gray-50'"
      >
        AI出题
      </button>
      <button
        @click="activeView = 'history'"
        class="px-3 py-1 text-sm rounded cursor-pointer"
        :class="activeView === 'history' ? 'bg-gray-800 text-white' : 'bg-white border hover:bg-gray-50'"
      >
        历史题目 ({{ savedQuestions.length }})
      </button>
    </div>

    <!-- AI出题面板 -->
    <div v-if="activeView === 'generate'" class="bg-white border rounded p-4 mb-4">
      <div class="flex flex-wrap items-end gap-4">
        <div>
          <label class="block text-sm text-gray-600 mb-1">题数</label>
          <input v-model.number="count" type="number" min="1" max="20" class="px-2 py-1 border rounded text-sm w-20" />
        </div>
        <div>
          <label class="block text-sm text-gray-600 mb-1">难度</label>
          <select v-model="difficulty" class="px-2 py-1 border rounded text-sm">
            <option v-for="d in difficulties" :key="d.value" :value="d.value">{{ d.label }}</option>
          </select>
        </div>
        <div class="min-w-48">
          <label class="block text-sm text-gray-600 mb-1">知识点/主题</label>
          <select v-model="selectedTopic" class="px-2 py-1 border rounded text-sm w-full" :disabled="topicsLoading">
            <option value="">{{ topicsLoading ? '加载中...' : '不限主题' }}</option>
            <option v-for="t in topics" :key="t" :value="t">{{ t }}</option>
            <option value="__custom__">自定义...</option>
          </select>
        </div>
        <div v-if="selectedTopic === '__custom__'" class="min-w-48">
          <label class="block text-sm text-gray-600 mb-1">自定义主题</label>
          <input v-model="customTopic" class="px-2 py-1 border rounded text-sm w-full" placeholder="输入主题关键词" />
        </div>
        <div class="flex items-center gap-2">
          <input id="use-examples" v-model="useExamples" type="checkbox" class="cursor-pointer" />
          <label for="use-examples" class="text-sm text-gray-600 cursor-pointer">参考真题</label>
        </div>
        <button
          @click="generate"
          :disabled="loading"
          class="px-4 py-1.5 bg-gray-800 text-white rounded text-sm cursor-pointer hover:bg-gray-700 disabled:opacity-50"
        >
          {{ loading ? '生成中...' : '开始生成' }}
        </button>
      </div>
      <p v-if="error" class="text-red-500 text-sm mt-2">{{ error }}</p>
    </div>

    <!-- 生成结果 -->
    <div v-if="activeView === 'generate' && generatedQuestions.length" class="space-y-3">
      <h3 class="text-sm font-medium text-gray-700">本次生成 {{ generatedQuestions.length }} 题</h3>
      <div
        v-for="(q, i) in generatedQuestions"
        :key="q.id"
        class="bg-white border rounded p-4"
      >
        <div class="flex items-start justify-between mb-2">
          <span class="text-sm text-gray-500">第 {{ i + 1 }} 题</span>
          <button @click="deleteQuestion(q.id)" class="text-gray-400 hover:text-red-500 text-sm cursor-pointer">删除</button>
        </div>
        <div class="question-content text-sm" v-html="q.html_content"></div>
        <button
          @click="toggleAnswer(q.id)"
          class="mt-2 px-3 py-1 bg-white border rounded text-sm cursor-pointer hover:bg-gray-50"
        >
          {{ showAnswer[q.id] ? '收起答案' : '查看答案' }}
        </button>
        <div v-if="showAnswer[q.id] && q.answer_html" class="mt-2 p-3 bg-gray-50 rounded text-sm answer-content" v-html="q.answer_html"></div>
      </div>
    </div>

    <!-- 历史题目 -->
    <div v-if="activeView === 'history'" class="space-y-3">
      <div v-if="savedQuestions.length" class="flex justify-between items-center mb-2">
        <span class="text-sm text-gray-500">共 {{ savedQuestions.length }} 题</span>
        <button @click="clearAll" class="text-sm text-red-500 hover:text-red-700 cursor-pointer">清空全部</button>
      </div>
      <div v-if="!savedQuestions.length" class="py-8 text-center text-gray-400">
        暂无AI题目，请先生成
      </div>
      <div
        v-for="q in savedQuestions"
        :key="q.id"
        class="bg-white border rounded p-4"
      >
        <div class="flex items-start justify-between mb-2">
          <div class="flex items-center gap-2">
            <span class="text-sm text-gray-500">#{{ q.question_num }}</span>
            <span v-if="q.difficulty" class="text-xs px-1.5 py-0.5 rounded"
              :class="{
                'bg-green-100 text-green-700': q.difficulty === 'easy',
                'bg-yellow-100 text-yellow-700': q.difficulty === 'medium',
                'bg-red-100 text-red-700': q.difficulty === 'hard',
              }"
            >
              {{ q.difficulty === 'easy' ? '简单' : q.difficulty === 'medium' ? '中等' : '困难' }}
            </span>
            <span v-if="q.topic" class="text-xs text-gray-400">{{ q.topic }}</span>
          </div>
          <button @click="deleteQuestion(q.id)" class="text-gray-400 hover:text-red-500 text-sm cursor-pointer">删除</button>
        </div>
        <div class="question-content text-sm" v-html="q.html_content"></div>
        <button
          @click="toggleAnswer(q.id)"
          class="mt-2 px-3 py-1 bg-white border rounded text-sm cursor-pointer hover:bg-gray-50"
        >
          {{ showAnswer[q.id] ? '收起答案' : '查看答案' }}
        </button>
        <div v-if="showAnswer[q.id] && q.answer_html" class="mt-2 p-3 bg-gray-50 rounded text-sm answer-content" v-html="q.answer_html"></div>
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
