"""Provider-agnostic AI question generation service."""

import json
import re
from abc import ABC, abstractmethod
from typing import AsyncGenerator, Optional, List, Dict

import httpx

from ..config import AI_PROVIDER, AI_API_KEY, AI_MODEL, AI_BASE_URL, AI_DEFAULT_MODELS, AI_DEFAULT_BASE_URLS


class GeneratedQuestion:
    """AI生成的题目"""

    def __init__(self, html_content: str, answer_text: str, answer_html: str = ''):
        self.html_content = html_content
        self.answer_text = answer_text
        self.answer_html = answer_html


class AIProvider(ABC):
    """AI Provider抽象基类"""

    def __init__(self, api_key: str, model: str = '', base_url: str = ''):
        self.api_key = api_key
        self.model = model or self.default_model
        url = base_url or self.default_base_url
        # 去掉末尾的 /v1 避免重复拼接
        url = url.rstrip('/')
        if url.endswith('/v1'):
            url = url[:-3]
        self.base_url = url

    @property
    @abstractmethod
    def default_model(self) -> str:
        pass

    @property
    @abstractmethod
    def default_base_url(self) -> str:
        pass

    @abstractmethod
    async def generate(self, prompt: str, count: int) -> list[GeneratedQuestion]:
        pass

    def _build_prompt(self, subject_name: str, count: int, difficulty: str, topic: str, examples: list[dict]) -> str:
        """构建生成prompt"""
        difficulty_map = {'easy': '简单', 'medium': '中等', 'hard': '困难'}
        difficulty_cn = difficulty_map.get(difficulty, '中等')

        prompt = f"""你是一位资深的{subject_name}教师，正在为广州中考学生出题。

请生成{count}道{subject_name}选择题，难度为{difficulty_cn}。"""

        if topic:
            prompt += f"\n主题/知识点：{topic}"

        prompt += """

要求：
1. 每道题必须是选择题，有A、B、C、D四个选项
2. 题目内容要符合广州中考考纲
3. 题目表述清晰、准确，无歧义
4. 每道题必须有唯一正确答案

请以JSON格式返回，格式如下：
```json
[
  {
    "question": "题目内容（可包含HTML标签如<sup>、<sub>等）",
    "options": {
      "A": "选项A内容",
      "B": "选项B内容",
      "C": "选项C内容",
      "D": "选项D内容"
    },
    "answer": "A",
    "explanation": "解析说明"
  }
]
```

只返回JSON数组，不要其他内容。"""

        if examples:
            prompt += "\n\n以下是该学科的一些真题示例（含答案），请参考其风格和难度：\n"
            for i, ex in enumerate(examples[:3], 1):
                html = ex.get('html_content', '')
                answer = ex.get('answer_text', '')
                # 提取纯文本用于prompt（去掉HTML标签）
                import re
                text = re.sub(r'<[^>]+>', '', html)[:300]
                if text:
                    prompt += f"\n示例{i}（答案：{answer}）：{text}"

        return prompt

    def _parse_response(self, text: str) -> list[GeneratedQuestion]:
        """解析AI返回的JSON为题目列表"""
        # 尝试提取JSON
        json_match = re.search(r'\[[\s\S]*\]', text)
        if not json_match:
            return []

        try:
            items = json.loads(json_match.group())
        except json.JSONDecodeError:
            return []

        questions = []
        for item in items:
            question_text = item.get('question', '')
            options = item.get('options', {})
            answer = item.get('answer', '').upper()
            explanation = item.get('explanation', '')

            # 构建HTML
            html_parts = [f'<p>{question_text}</p>']
            html_parts.append('<div class="options">')
            for letter in ['A', 'B', 'C', 'D']:
                if letter in options:
                    html_parts.append(f'<p>{letter}. {options[letter]}</p>')
            html_parts.append('</div>')
            html_content = '\n'.join(html_parts)

            # 构建答案HTML
            answer_html = f'<p><strong>答案：{answer}</strong></p>'
            if explanation:
                answer_html += f'<p><strong>解析：</strong>{explanation}</p>'

            questions.append(GeneratedQuestion(
                html_content=html_content,
                answer_text=answer,
                answer_html=answer_html,
            ))

        return questions


class ClaudeProvider(AIProvider):
    """Anthropic Claude API"""

    @property
    def default_model(self) -> str:
        return AI_DEFAULT_MODELS['claude']

    @property
    def default_base_url(self) -> str:
        return AI_DEFAULT_BASE_URLS['claude']

    async def generate(self, prompt: str, count: int) -> list[GeneratedQuestion]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f'{self.base_url}/v1/messages',
                headers={
                    'x-api-key': self.api_key,
                    'anthropic-version': '2023-06-01',
                    'content-type': 'application/json',
                },
                json={
                    'model': self.model,
                    'max_tokens': 4096,
                    'messages': [{'role': 'user', 'content': prompt}],
                },
            )
            response.raise_for_status()
            data = response.json()
            text = data['content'][0]['text']
            return self._parse_response(text)


class OpenAIProvider(AIProvider):
    """OpenAI API (兼容其他OpenAI格式API)"""

    @property
    def default_model(self) -> str:
        return AI_DEFAULT_MODELS['openai']

    @property
    def default_base_url(self) -> str:
        return AI_DEFAULT_BASE_URLS['openai']

    async def generate(self, prompt: str, count: int) -> list[GeneratedQuestion]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f'{self.base_url}/v1/chat/completions',
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': self.model,
                    'messages': [{'role': 'user', 'content': prompt}],
                    'max_tokens': 4096,
                },
            )
            response.raise_for_status()
            data = response.json()
            text = data['choices'][0]['message']['content']
            return self._parse_response(text)


class GeminiProvider(AIProvider):
    """Google Gemini API"""

    @property
    def default_model(self) -> str:
        return AI_DEFAULT_MODELS['gemini']

    @property
    def default_base_url(self) -> str:
        return AI_DEFAULT_BASE_URLS['gemini']

    async def generate(self, prompt: str, count: int) -> list[GeneratedQuestion]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f'{self.base_url}/v1beta/models/{self.model}:generateContent?key={self.api_key}',
                headers={'Content-Type': 'application/json'},
                json={
                    'contents': [{'parts': [{'text': prompt}]}],
                    'generationConfig': {'maxOutputTokens': 4096},
                },
            )
            response.raise_for_status()
            data = response.json()
            text = data['candidates'][0]['content']['parts'][0]['text']
            return self._parse_response(text)


def get_provider() -> AIProvider:
    """工厂函数：根据配置返回对应的AI Provider"""
    api_key = AI_API_KEY
    if not api_key:
        raise ValueError('未配置AI_API_KEY，请设置环境变量')

    model = AI_MODEL
    base_url = AI_BASE_URL

    providers = {
        'claude': ClaudeProvider,
        'openai': OpenAIProvider,
        'gemini': GeminiProvider,
    }

    provider_class = providers.get(AI_PROVIDER)
    if not provider_class:
        raise ValueError(f'不支持的AI provider: {AI_PROVIDER}，可选: {", ".join(providers.keys())}')

    return provider_class(api_key=api_key, model=model, base_url=base_url)
