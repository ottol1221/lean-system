<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useSubjectsStore } from '../stores/subjects'

const router = useRouter()
const store = useSubjectsStore()

onMounted(() => {
  store.fetchSubjects()
})

function goSubject(id: number) {
  router.push(`/subject/${id}`)
}

const totalPapers = () => store.subjects.reduce((sum, s) => sum + s.paper_count, 0)
</script>

<template>
  <div class="max-w-6xl mx-auto px-4 py-8">
    <!-- Header -->
    <header class="text-center mb-8">
      <h1 class="text-3xl font-bold text-gray-800 mb-2">广东省广州市中考模拟卷</h1>
      <p class="text-gray-600">广州市各地区中考模拟试题集合</p>
      <p v-if="!store.loading" class="text-sm text-gray-500 mt-2">
        共 <strong>{{ totalPapers() }}</strong> 份试卷，涵盖 <strong>{{ store.subjects.length }}</strong> 个学科
      </p>
    </header>

    <!-- Loading -->
    <div v-if="store.loading" class="text-center py-12 text-gray-400">加载中...</div>

    <!-- Error -->
    <div v-else-if="store.error" class="text-center py-12 text-red-400">{{ store.error }}</div>

    <!-- Subject Grid -->
    <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
      <div
        v-for="subj in store.subjects"
        :key="subj.id"
        class="bg-white rounded-xl overflow-hidden shadow-lg hover:shadow-xl transition-all duration-300 cursor-pointer hover:-translate-y-1"
        @click="goSubject(subj.id)"
      >
        <div
          class="p-6 text-white text-center"
          :style="{ background: subj.gradient || subj.color || '#667eea' }"
        >
          <div class="text-4xl mb-2">{{ subj.icon || '📁' }}</div>
          <h2 class="text-xl font-semibold">{{ subj.name }}</h2>
        </div>
        <div class="p-4 text-center">
          <div class="text-2xl font-bold text-gray-800">{{ subj.paper_count }}</div>
          <div class="text-sm text-gray-500">份试卷</div>
        </div>
      </div>
    </div>

    <!-- Footer -->
    <footer class="text-center text-gray-400 text-sm mt-8">
      提示：启动本地服务器以获得最佳浏览体验
    </footer>
  </div>
</template>
