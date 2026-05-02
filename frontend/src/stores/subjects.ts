import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Subject } from '../types'
import { useApi } from '../composables/useApi'

export const useSubjectsStore = defineStore('subjects', () => {
  const subjects = ref<Subject[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const api = useApi()

  const getSubjectById = computed(() => {
    return (id: number) => subjects.value.find(s => s.id === id)
  })

  async function fetchSubjects() {
    loading.value = true
    error.value = null
    try {
      subjects.value = await api.getSubjects()
    } catch (e) {
      error.value = (e as Error).message
    } finally {
      loading.value = false
    }
  }

  return { subjects, loading, error, getSubjectById, fetchSubjects }
})
