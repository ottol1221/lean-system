<script setup lang="ts">
import type { Subject } from '../types'
import PaperList from '../components/paper/PaperList.vue'

defineProps<{ subject: Subject }>()
</script>

<template>
  <PaperList :subject="subject" />
</template>
