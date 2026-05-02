<script setup lang="ts">
import { ref } from 'vue'
import type { Subject, Section, Answer } from '../../types'
import { useApi } from '../../composables/useApi'

const props = defineProps<{ subject: Subject }>()
const api = useApi()

const selectedType = ref('')
const sections = ref<Section[]>([])
const loading = ref(false)
const answers = ref<Record<number, Answer>>({})
const showAnswer = ref<Record<number, boolean>>({})
const loadingAnswer = ref<Record<number, boolean>>({})

const sectionTypes = ['语法选择', '完形填空', '阅读理解', '阅读填空', '写作', '其他']

async function loadSections() {
  if (!selectedType.value) return
  loading.value = true
  try {
    sections.value = await api.getSections(props.subject.id, selectedType.value)
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

async function toggleAnswer(sec: Section) {
  if (showAnswer.value[sec.id]) {
    showAnswer.value[sec.id] = false
    return
  }
  showAnswer.value[sec.id] = true
  if (!answers.value[sec.id]) {
    loadingAnswer.value[sec.id] = true
    try {
      answers.value[sec.id] = await api.getSectionAnswer(sec.id)
    } catch (e) {
      console.error(e)
    } finally {
      loadingAnswer.value[sec.id] = false
    }
  }
}

function copyAll() {
  const text = sections.value.map(s => s.text_content || '').join('\n\n')
  navigator.clipboard.writeText(text)
}
</script>

<template>
  <div>
    <!-- Filter -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <label class="text-gray-600 text-sm">题型:</label>
      <select v-model="selectedType" @change="loadSections" class="px-2 py-1 border rounded text-sm">
        <option value="">请选择题型</option>
        <option v-for="t in sectionTypes" :key="t" :value="t">{{ t }}</option>
      </select>
      <button v-if="sections.length" @click="copyAll" class="px-3 py-1 bg-white border rounded text-sm cursor-pointer hover:bg-gray-50">
        复制全部
      </button>
      <span v-if="sections.length" class="text-gray-400 text-sm ml-auto">{{ sections.length }} 条</span>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="py-8 text-center text-gray-400">加载中...</div>

    <!-- Results -->
    <div v-else-if="sections.length" class="space-y-3">
      <div v-for="sec in sections" :key="sec.id" class="bg-white border rounded p-3">
        <div class="flex items-center justify-between mb-2">
          <span class="text-sm font-medium text-gray-700">{{ sec.section_name }}</span>
          <span class="text-xs text-gray-400">{{ sec.paper_name }}</span>
        </div>
        <div class="text-sm text-gray-600 max-h-40 overflow-y-auto" v-html="sec.html_content || sec.text_content"></div>
        <div class="mt-2 flex items-center gap-2">
          <button @click="toggleAnswer(sec)" class="text-xs text-blue-600 hover:underline cursor-pointer">
            {{ showAnswer[sec.id] ? '收起答案' : '查看答案' }}
          </button>
          <a v-if="sec.answer_url" :href="sec.answer_url" target="_blank" class="text-xs text-blue-600 hover:underline">
            完整答案 →
          </a>
        </div>
        <div v-if="showAnswer[sec.id]" class="mt-2 p-2 bg-gray-50 rounded text-sm">
          <div v-if="loadingAnswer[sec.id]" class="text-gray-400">加载中...</div>
          <div v-else-if="answers[sec.id]?.answer_html" v-html="answers[sec.id].answer_html" class="answer-content"></div>
          <div v-else class="text-gray-400">暂无答案</div>
        </div>
      </div>
    </div>

    <!-- Empty -->
    <div v-else-if="selectedType && !loading" class="py-8 text-center text-gray-400">无结果</div>
    <div v-else-if="!selectedType" class="py-8 text-center text-gray-400">请选择题型</div>
  </div>
</template>

<style scoped>
.answer-content :deep(img) {
  max-width: 100%;
  height: auto;
}
</style>
