const API_BASE = '/api'

async function request<T>(url: string): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`)
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`)
  }
  return response.json()
}

async function postRequest<T>(url: string, body: unknown): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(data.detail || `API error: ${response.status}`)
  }
  return response.json()
}

async function deleteRequest<T>(url: string): Promise<T> {
  const response = await fetch(`${API_BASE}${url}`, { method: 'DELETE' })
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`)
  }
  return response.json()
}

export function useApi() {
  return {
    getSubjects: () => request<import('../types').Subject[]>('/subjects'),
    getSubject: (id: number) => request<import('../types').Subject>(`/subjects/${id}`),
    getPapers: (subjectId: number, params?: { year?: string; search?: string; page?: number; per_page?: number }) => {
      const searchParams = new URLSearchParams()
      if (params?.year) searchParams.set('year', params.year)
      if (params?.search) searchParams.set('search', params.search)
      if (params?.page) searchParams.set('page', String(params.page))
      if (params?.per_page) searchParams.set('per_page', String(params.per_page))
      const qs = searchParams.toString()
      return request<import('../types').PaperListResponse>(`/subjects/${subjectId}/papers${qs ? '?' + qs : ''}`)
    },
    searchQuestions: (subjectId: number, params: { num?: number; keyword?: string; page?: number; per_page?: number }) => {
      const searchParams = new URLSearchParams()
      if (params.num !== undefined) searchParams.set('num', String(params.num))
      if (params.keyword) searchParams.set('keyword', params.keyword)
      if (params.page) searchParams.set('page', String(params.page))
      if (params.per_page) searchParams.set('per_page', String(params.per_page))
      return request<import('../types').QuestionListResponse>(`/subjects/${subjectId}/questions/search?${searchParams}`)
    },
    getQuizQuestions: (subjectId: number, params?: { count?: number; min_num?: number; max_num?: number }) => {
      const searchParams = new URLSearchParams()
      if (params?.count) searchParams.set('count', String(params.count))
      if (params?.min_num) searchParams.set('min_num', String(params.min_num))
      if (params?.max_num) searchParams.set('max_num', String(params.max_num))
      return request<import('../types').QuizQuestion[]>(`/subjects/${subjectId}/questions/quiz?${searchParams}`)
    },
    getAnswer: (questionId: number) => request<import('../types').Answer>(`/questions/${questionId}/answer`),
    getSectionAnswer: (sectionId: number) => request<import('../types').Answer>(`/sections/${sectionId}/answer`),
    getSections: (subjectId: number, type?: string) => {
      const qs = type ? `?type=${encodeURIComponent(type)}` : ''
      return request<import('../types').Section[]>(`/subjects/${subjectId}/sections${qs}`)
    },
    getStats: () => request<import('../types').Stats>('/stats'),
    getTopics: (subjectId: number, limit?: number) => {
      const qs = limit ? `?limit=${limit}` : ''
      return request<string[]>(`/subjects/${subjectId}/topics${qs}`)
    },
    generateQuestions: (subjectId: number, params: { count?: number; difficulty?: string; topic?: string; use_existing_as_example?: boolean }) =>
      postRequest<import('../types').AIQuestionListResponse>(`/subjects/${subjectId}/questions/generate`, params),
    getAIQuestions: (subjectId: number, params?: { page?: number; per_page?: number }) => {
      const searchParams = new URLSearchParams()
      if (params?.page) searchParams.set('page', String(params.page))
      if (params?.per_page) searchParams.set('per_page', String(params.per_page))
      const qs = searchParams.toString()
      return request<import('../types').AIQuestionListResponse>(`/subjects/${subjectId}/ai-questions${qs ? '?' + qs : ''}`)
    },
    deleteAIQuestion: (questionId: number) => deleteRequest<{ message: string }>(`/ai-questions/${questionId}`),
    clearAIQuestions: (subjectId: number) => deleteRequest<{ message: string }>(`/subjects/${subjectId}/ai-questions`),
  }
}
