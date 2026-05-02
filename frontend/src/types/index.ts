export interface Subject {
  id: number
  name: string
  folder: string
  color: string | null
  icon: string | null
  gradient: string | null
  is_english: number
  skip_questions: number
  paper_count: number
  question_count: number
}

export interface Paper {
  id: number
  name: string
  filename: string
  year: string
  question_count: number
  has_answer_file: number
}

export interface PaperListResponse {
  items: Paper[]
  total: number
  page: number
  per_page: number
}

export interface Question {
  id: number
  question_num: number
  text_content: string | null
  html_content: string | null
  answer_text: string | null
  paper_name: string | null
  paper_filename: string | null
  answer_url: string | null
}

export interface QuestionListResponse {
  items: Question[]
  total: number
  page: number
  per_page: number
}

export interface Answer {
  answer_text: string | null
  answer_html: string | null
  answer_url: string | null
}

export interface QuizQuestion {
  id: number
  question_num: number
  html_content: string | null
  answer_text: string | null
  options: { letter: string; content: string; img_src?: string | null }[]
  paper_filename: string | null
}

export interface Section {
  id: number
  section_type: string
  section_name: string
  section_index: number
  text_content: string | null
  html_content: string | null
  paper_name: string | null
  paper_filename: string | null
  answer_url: string | null
}

export interface Stats {
  total_papers: number
  total_questions: number
  subjects: {
    name: string
    folder: string
    paper_count: number
    question_count: number
  }[]
}

export interface AIQuestion {
  id: number
  question_num: number | null
  html_content: string | null
  answer_text: string | null
  answer_html: string | null
  difficulty: string | null
  topic: string | null
  source: string | null
  created_at: string | null
}

export interface AIQuestionListResponse {
  items: AIQuestion[]
  total: number
}
