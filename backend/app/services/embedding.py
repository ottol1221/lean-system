"""Provider-agnostic embedding service for semantic search."""

import json
import math
from abc import ABC, abstractmethod
from typing import Optional, List, Tuple

import httpx

from ..config import (
    EMBEDDING_PROVIDER, EMBEDDING_API_KEY, EMBEDDING_MODEL, EMBEDDING_BASE_URL,
    EMBEDDING_DIMENSION, EMBEDDING_DEFAULT_MODELS, EMBEDDING_DEFAULT_BASE_URLS,
    AI_API_KEY,
)


class EmbeddingProvider(ABC):
    """Embedding Provider抽象基类"""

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
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """批量生成嵌入向量"""
        pass


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI Embedding API (兼容其他OpenAI格式API)"""

    @property
    def default_model(self) -> str:
        return EMBEDDING_DEFAULT_MODELS['openai']

    @property
    def default_base_url(self) -> str:
        return EMBEDDING_DEFAULT_BASE_URLS['openai']

    async def embed(self, texts: List[str]) -> List[List[float]]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f'{self.base_url}/v1/embeddings',
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': self.model,
                    'input': texts,
                },
            )
            response.raise_for_status()
            data = response.json()
            # 按index排序确保顺序正确
            sorted_data = sorted(data['data'], key=lambda x: x['index'])
            return [item['embedding'] for item in sorted_data]


class CohereEmbeddingProvider(EmbeddingProvider):
    """Cohere Embedding API"""

    @property
    def default_model(self) -> str:
        return EMBEDDING_DEFAULT_MODELS['cohere']

    @property
    def default_base_url(self) -> str:
        return EMBEDDING_DEFAULT_BASE_URLS['cohere']

    async def embed(self, texts: List[str]) -> List[List[float]]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f'{self.base_url}/v1/embed',
                headers={
                    'Authorization': f'Bearer {self.api_key}',
                    'Content-Type': 'application/json',
                },
                json={
                    'model': self.model,
                    'texts': texts,
                    'input_type': 'search_document',
                    'embedding_types': ['float'],
                },
            )
            response.raise_for_status()
            data = response.json()
            return data['embeddings']['float']


def get_embedding_provider() -> EmbeddingProvider:
    """工厂函数：根据配置返回对应的Embedding Provider"""
    api_key = EMBEDDING_API_KEY or AI_API_KEY
    if not api_key:
        raise ValueError('未配置EMBEDDING_API_KEY或AI_API_KEY')

    model = EMBEDDING_MODEL
    base_url = EMBEDDING_BASE_URL

    providers = {
        'openai': OpenAIEmbeddingProvider,
        'cohere': CohereEmbeddingProvider,
    }

    provider_class = providers.get(EMBEDDING_PROVIDER)
    if not provider_class:
        raise ValueError(f'不支持的Embedding provider: {EMBEDDING_PROVIDER}，可选: {", ".join(providers.keys())}')

    return provider_class(api_key=api_key, model=model, base_url=base_url)


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """计算余弦相似度"""
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot_product / (norm_a * norm_b)


def find_most_similar(
    query_embedding: List[float],
    candidate_embeddings: List[Tuple[int, List[float]]],
    top_k: int = 3,
) -> List[int]:
    """找出最相似的候选项"""
    similarities = []
    for id_, embedding in candidate_embeddings:
        sim = cosine_similarity(query_embedding, embedding)
        similarities.append((id_, sim))
    similarities.sort(key=lambda x: x[1], reverse=True)
    return [id_ for id_, _ in similarities[:top_k]]
