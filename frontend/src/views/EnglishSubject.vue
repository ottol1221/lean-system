<script setup lang="ts">
import { ref } from 'vue'
import type { Subject } from '../types'
import PaperList from '../components/paper/PaperList.vue'
import SectionFilter from '../components/english/SectionFilter.vue'

defineProps<{ subject: Subject }>()

const activeTab = ref(1)
</script>

<template>
  <div>
    <div class="flex flex-wrap gap-2 mb-4">
      <button
        @click="activeTab = 1"
        class="px-4 py-2 rounded cursor-pointer transition-colors"
        :class="activeTab === 1 ? 'bg-gray-800 text-white' : 'bg-white text-gray-700 border hover:bg-gray-50'"
      >试卷列表</button>
      <button
        @click="activeTab = 2"
        class="px-4 py-2 rounded cursor-pointer transition-colors"
        :class="activeTab === 2 ? 'bg-gray-800 text-white' : 'bg-white text-gray-700 border hover:bg-gray-50'"
      >题型分类</button>
    </div>

    <PaperList v-if="activeTab === 1" :subject="subject" />
    <SectionFilter v-else :subject="subject" />
  </div>
</template>
