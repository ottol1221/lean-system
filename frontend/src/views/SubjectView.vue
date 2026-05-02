<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useSubjectsStore } from '../stores/subjects'
import StandardSubject from './StandardSubject.vue'
import EnglishSubject from './EnglishSubject.vue'
import OtherSubject from './OtherSubject.vue'

const route = useRoute()
const router = useRouter()
const store = useSubjectsStore()

const subjectId = computed(() => Number(route.params.id))
const subject = computed(() => store.getSubjectById(subjectId.value))

onMounted(() => {
  if (store.subjects.length === 0) {
    store.fetchSubjects()
  }
})

function goBack() {
  router.push('/')
}
</script>

<template>
  <div class="min-h-screen bg-gray-100">
    <!-- Header -->
    <header class="bg-gray-800 text-white px-4 py-3">
      <button @click="goBack" class="text-white hover:text-gray-300 cursor-pointer">← 返回</button>
      <h1 class="text-lg font-medium mt-1">
        {{ subject?.name || '加载中...' }}试卷
      </h1>
    </header>

    <!-- Content -->
    <div class="max-w-6xl mx-auto px-4 py-4">
      <div v-if="!subject" class="text-center py-12 text-gray-400">加载中...</div>
      <EnglishSubject v-else-if="subject.is_english" :subject="subject" />
      <OtherSubject v-else-if="subject.skip_questions" :subject="subject" />
      <StandardSubject v-else :subject="subject" />
    </div>
  </div>
</template>
