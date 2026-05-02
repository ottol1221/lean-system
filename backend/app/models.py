from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class SubjectOut(BaseModel):
    id: int
    name: str
    folder: str
    color: Optional[str] = None
    icon: Optional[str] = None
    gradient: Optional[str] = None
    is_english: int = 0
    skip_questions: int = 0
    paper_count: int = 0
    question_count: int = 0


class PaperOut(BaseModel):
    id: int
    name: str
    filename: str
    year: str
    question_count: int = 0
    has_answer_file: int = 0


class PaperListOut(BaseModel):
    items: List[PaperOut]
    total: int
    page: int
    per_page: int


class QuestionOut(BaseModel):
    id: int
    question_num: int
    text_content: Optional[str] = None
    html_content: Optional[str] = None
    answer_text: Optional[str] = None
    paper_name: Optional[str] = None
    paper_filename: Optional[str] = None
    answer_url: Optional[str] = None


class QuestionListOut(BaseModel):
    items: List[QuestionOut]
    total: int
    page: int
    per_page: int


class AnswerOut(BaseModel):
    answer_text: Optional[str] = None
    answer_html: Optional[str] = None
    answer_url: Optional[str] = None


class QuizQuestionOut(BaseModel):
    id: int
    question_num: int
    html_content: Optional[str] = None
    answer_text: Optional[str] = None
    options: List[Dict[str, Any]] = []
    paper_filename: Optional[str] = None


class SectionOut(BaseModel):
    id: int
    section_type: str
    section_name: str
    section_index: int
    text_content: Optional[str] = None
    html_content: Optional[str] = None
    paper_name: Optional[str] = None
    paper_filename: Optional[str] = None
    answer_url: Optional[str] = None


class StatsOut(BaseModel):
    total_papers: int
    total_questions: int
    subjects: List[Dict[str, Any]]


class AIGenerateRequest(BaseModel):
    count: int = 5
    difficulty: str = 'medium'  # easy/medium/hard
    topic: str = ''
    use_existing_as_example: bool = True


class AIQuestionOut(BaseModel):
    id: int
    question_num: Optional[int] = None
    html_content: Optional[str] = None
    answer_text: Optional[str] = None
    answer_html: Optional[str] = None
    difficulty: Optional[str] = None
    topic: Optional[str] = None
    source: Optional[str] = None
    created_at: Optional[str] = None


class AIQuestionListOut(BaseModel):
    items: List[AIQuestionOut]
    total: int
