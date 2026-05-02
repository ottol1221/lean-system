<script setup lang="ts">
import { ref } from 'vue'
import type { Subject } from '../types'
import PaperList from '../components/paper/PaperList.vue'
import QuestionList from '../components/question/QuestionList.vue'
import QuizPanel from '../components/quiz/QuizPanel.vue'
import AIGenerate from '../components/ai/AIGenerate.vue'

defineProps<{ subject: Subject }>()

const activeTab = ref(1)

const tabs = [
  { id: 1, label: '试卷列表' },
  { id: 2, label: '题目搜索' },
  { id: 3, label: '刷选择题' },
  { id: 4, label: 'AI出题' },
]
</script>

<template>
  <div>
    <!-- Tab Navigation -->
    <div class="flex flex-wrap gap-2 mb-4">
      <button
        v-for="tab in tabs"
        :key="tab.id"
        @click="activeTab = tab.id"
        class="px-4 py-2 rounded cursor-pointer transition-colors"
        :class="activeTab === tab.id
          ? 'bg-gray-800 text-white'
          : 'bg-white text-gray-700 border hover:bg-gray-50'"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- Tab Content -->
    <PaperList v-if="activeTab === 1" :subject="subject" />
    <QuestionList v-else-if="activeTab === 2" :subject="subject" />
    <QuizPanel v-else-if="activeTab === 3" :subject="subject" />
    <AIGenerate v-else-if="activeTab === 4" :subject="subject" />
  </div>
</template>
