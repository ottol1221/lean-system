<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import Fuse from 'fuse.js'
import type { Subject, Paper } from '../../types'
import { useApi } from '../../composables/useApi'

const props = defineProps<{ subject: Subject }>()
const api = useApi()

const papers = ref<Paper[]>([])
const loading = ref(true)
const yearFilter = ref('all')
const searchQuery = ref('')
const totalPapers = ref(0)
const answerDir = '广东省广州市中考模拟卷（答案html）'

const years = computed(() => {
  const unique = [...new Set(papers.value.map(p => p.year))].sort((a, b) => b.localeCompare(a))
  return unique
})

const fuse = computed(() => new Fuse(papers.value, { keys: ['name'], threshold: 0.3 }))

const filteredPapers = computed(() => {
  let result = papers.value
  if (yearFilter.value !== 'all') {
    result = result.filter(p => p.year === yearFilter.value)
  }
  if (searchQuery.value) {
    result = fuse.value.search(searchQuery.value).map(r => r.item)
  }
  return result
})

onMounted(fetchPapers)

async function fetchAllPapers() {
  const allItems: any[] = []
  let page = 1
  let total = 0
  do {
    const resp = await api.getPapers(props.subject.id, { per_page: 200, page })
    allItems.push(...resp.items)
    total = resp.total
    page++
  } while (allItems.length < total)
  return { items: allItems, total }
}

async function fetchPapers() {
  loading.value = true
  try {
    const resp = await fetchAllPapers()
    papers.value = resp.items
    totalPapers.value = resp.total
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

function getPaperUrl(filename: string) {
  return `/data/${props.subject.folder}/${filename}`
}

function getAnswerUrl(filename: string) {
  return `/data/${answerDir}/${filename}`
}
</script>

<template>
  <div>
    <!-- Filters -->
    <div class="flex flex-wrap items-center gap-2 mb-4">
      <label class="text-gray-600 text-sm">年份:</label>
      <select v-model="yearFilter" class="px-2 py-1 border rounded text-sm">
        <option value="all">全部</option>
        <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
      </select>
      <input
        v-model="searchQuery"
        class="px-2 py-1 border rounded text-sm w-full sm:w-48"
        placeholder="搜索试卷..."
      />
      <span class="text-gray-400 text-sm ml-auto">{{ filteredPapers.length }} 份</span>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="py-8 text-center text-gray-400">加载中...</div>

    <!-- Paper List -->
    <div v-else-if="filteredPapers.length" class="bg-white border rounded divide-y divide-gray-100">
      <div
        v-for="paper in filteredPapers"
        :key="paper.id"
        class="flex items-center justify-between px-3 py-2 hover:bg-gray-50"
      >
        <a
          :href="getPaperUrl(paper.filename)"
          target="_blank"
          class="text-gray-700 hover:text-blue-600 min-w-0 flex-1 truncate text-sm"
        >
          {{ paper.name }}
          <span class="text-gray-400 text-xs ml-1">({{ paper.question_count }}题)</span>
        </a>
        <a
          v-if="paper.has_answer_file"
          :href="getAnswerUrl(paper.filename)"
          target="_blank"
          class="text-blue-600 text-xs flex-shrink-0 ml-2 hover:underline"
        >答案</a>
      </div>
    </div>

    <!-- Empty -->
    <div v-else class="py-8 text-center text-gray-400">无结果</div>
  </div>
</template>
