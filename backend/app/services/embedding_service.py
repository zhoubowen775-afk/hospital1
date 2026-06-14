"""向量化服务抽象。

默认 mock：用确定性 hash 生成稳定向量，无需任何重型依赖，
保证系统在 Python 3.14 等新环境下也能跑通 RAG 流程。
配置 AI_DRIVER 后可换成真实 embedding（dashscope / openai）。
"""
from __future__ import annotations

import hashlib
import math
from typing import List

from app.core.config import settings

EMBED_DIM = 256


def _hash_embedding(text: str, dim: int = EMBED_DIM) -> List[float]:
    """确定性伪向量：对文本分词后做 hash 落桶，L2 归一化。

    用于无 GPU / 无 API key 时的语义检索兜底——同样的词命中同样的维度，
    因此词面重合度高的文本向量更接近，足以演示相似度检索。
    """
    vec = [0.0] * dim
    tokens = text.lower().split()
    if not tokens:
        tokens = [text.lower()]
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 1.0
    # 加入字符级 bigram，提升中文（无空格分词）下的区分度
    s = text.lower()
    for i in range(len(s) - 1):
        bg = s[i:i + 2]
        h = int(hashlib.md5(bg.encode("utf-8")).hexdigest(), 16)
        vec[h % dim] += 0.5
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def embed_text(text: str) -> List[float]:
    return embed_texts([text])[0]


def embed_texts(texts: List[str]) -> List[List[float]]:
    driver = settings.ai_driver
    if driver == "dashscope" and settings.dashscope_api_key:
        try:
            return _dashscope_embed(texts)
        except Exception:
            pass  # 失败时降级到 mock
    if driver == "openai" and settings.openai_api_key:
        try:
            return _openai_embed(texts)
        except Exception:
            pass
    return [_hash_embedding(t) for t in texts]


def _dashscope_embed(texts: List[str]) -> List[List[float]]:  # pragma: no cover
    import dashscope  # 懒加载，未安装则抛异常被上层捕获

    dashscope.api_key = settings.dashscope_api_key
    resp = dashscope.TextEmbedding.call(
        model="text-embedding-v2", input=texts
    )
    return [item["embedding"] for item in resp.output["embeddings"]]


def _openai_embed(texts: List[str]) -> List[List[float]]:  # pragma: no cover
    from openai import OpenAI

    client = OpenAI(
        api_key=settings.openai_api_key, base_url=settings.openai_base_url
    )
    resp = client.embeddings.create(
        model="text-embedding-3-small", input=texts
    )
    return [d.embedding for d in resp.data]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)
