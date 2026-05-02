<script setup lang="ts">
import { ref } from 'vue'
import type { Subject, Question, Answer } from '../../types'
import { useApi } from '../../composables/useApi'

const props = defineProps<{ subject: Subject }>()
const api = useApi()

const searchNum = ref('')
const searchKeyword = ref('')
const questions = ref<Question[]>([])
const loading = ref(false)
const total = ref(0)
const page = ref(1)
const answers = ref<Record<number, Answer>>({})
const showAnswer = ref<Record<number, boolean>>({})
const loadingAnswer = ref<Record<number, boolean>>({})

async function search() {
  loading.value = true
  try {
    const params: { num?: number; keyword?: string; page: number; per_page: number } = {
      page: page.value,
      per_page: 20,
    }
    if (searchNum.value) params.num = Number(searchNum.value)
    if (searchKeyword.value) params.keyword = searchKeyword.value

    const resp = await api.searchQuestions(props.subject.id, params)
    questions.value = resp.items
    total.value = resp.total
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

async function toggleAnswer(q: Question) {
  if (showAnswer.value[q.id]) {
    showAnswer.value[q.id] = false
    return
  }
  showAnswer.value[q.id] = true

  if (!answers.value[q.id] && q.answer_text) {
    loadingAnswer.value[q.id] = true
    try {
      answers.value[q.id] = await api.getAnswer(q.id)
    } catch (e) {
      console.error(e)
    } finally {
      loadingAnswer.value[q.id] = false
    }
  }
}

function copyAll() {
  const text = questions.value.map(q => q.text_content || '').join('\n\n')
  navigator.clipboard.writeText(text)
}
</script>

<template>
  <div>
    <!-- Search Controls -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <input
        v-model="searchNum"
        type="number"
        min="1"
        max="50"
        class="px-2 py-1 border rounded text-sm w-20"
        placeholder="题号"
      />
      <input
        v-model="searchKeyword"
        class="px-2 py-1 border rounded text-sm w-full sm:w-48"
        placeholder="关键词..."
        @keyup.enter="search"
      />
      <button @click="search" class="px-3 py-1 bg-gray-800 text-white rounded text-sm cursor-pointer hover:bg-gray-700">
        搜索
      </button>
      <button v-if="questions.length" @click="copyAll" class="px-3 py-1 bg-white border rounded text-sm cursor-pointer hover:bg-gray-50">
        复制全部
      </button>
      <span v-if="total" class="text-gray-400 text-sm ml-auto">{{ total }} 条结果</span>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="py-8 text-center text-gray-400">搜索中...</div>

    <!-- Results -->
    <div v-else-if="questions.length" class="space-y-3">
      <div
        v-for="q in questions"
        :key="q.id"
        class="bg-white border rounded p-3"
      >
        <!-- Question HTML -->
        <div class="question-content text-sm leading-relaxed" v-html="q.html_content || q.text_content"></div>

        <!-- Actions -->
        <div class="mt-2 flex items-center gap-2">
          <span v-if="q.answer_text" class="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded">
            答案: {{ q.answer_text }}
          </span>
          <button
            @click="toggleAnswer(q)"
            class="text-xs text-blue-600 hover:underline cursor-pointer"
          >
            {{ showAnswer[q.id] ? '收起答案' : '查看答案解析' }}
          </button>
          <span class="text-xs text-gray-400 ml-auto">{{ q.paper_name }}</span>
        </div>

        <!-- Answer Detail -->
        <div v-if="showAnswer[q.id]" class="mt-2 p-2 bg-gray-50 rounded text-sm">
          <div v-if="loadingAnswer[q.id]" class="text-gray-400">加载中...</div>
          <div v-else-if="answers[q.id]?.answer_html" v-html="answers[q.id].answer_html" class="answer-content"></div>
          <div v-else class="text-gray-400">暂无答案解析</div>
          <a v-if="q.answer_url" :href="q.answer_url" target="_blank" class="text-xs text-blue-600 hover:underline mt-1 inline-block">
            查看完整答案 →
          </a>
        </div>
      </div>
    </div>

    <!-- Empty -->
    <div v-else-if="!loading" class="py-8 text-center text-gray-400">
      输入题号或关键词开始搜索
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
