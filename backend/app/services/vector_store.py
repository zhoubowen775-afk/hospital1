"""向量存储抽象。

- VECTOR_DRIVER=memory：纯内存余弦相似度检索（默认，零额外依赖）。
- VECTOR_DRIVER=chroma：使用 Chroma 持久化（需要 pip install chromadb，
  在 Python 3.14 上可能暂无预编译包，故做成懒加载，导入失败自动降级到 memory）。

统一接口：add(ids, documents, embeddings, metadatas) / query(embedding, top_k) / delete(ids)
"""
from __future__ import annotations

import threading
from typing import Dict, List, Optional

from app.core.config import settings
from app.services.embedding_service import cosine_similarity


class _MemoryStore:
    """进程内向量库。重启后失效——演示/开发足够，生产可换 Chroma。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # vector_id -> (embedding, document, metadata)
        self._data: Dict[str, tuple] = {}

    def add(self, ids, documents, embeddings, metadatas=None):
        metadatas = metadatas or [{} for _ in ids]
        with self._lock:
            for i, vid in enumerate(ids):
                self._data[vid] = (embeddings[i], documents[i], metadatas[i])

    def query(self, embedding, top_k=5, where: Optional[dict] = None):
        with self._lock:
            items = list(self._data.items())
        scored = []
        for vid, (emb, doc, meta) in items:
            if where and any(meta.get(k) != v for k, v in where.items()):
                continue
            scored.append((vid, cosine_similarity(embedding, emb), doc, meta))
        scored.sort(key=lambda x: x[1], reverse=True)
        top = scored[:top_k]
        return [
            {"vector_id": vid, "score": score, "document": doc, "metadata": meta}
            for vid, score, doc, meta in top
        ]

    def delete(self, ids):
        with self._lock:
            for vid in ids:
                self._data.pop(vid, None)

    def count(self):
        return len(self._data)


class _ChromaStore:  # pragma: no cover - 依赖外部库
    def __init__(self) -> None:
        import chromadb  # 懒加载

        self._client = chromadb.PersistentClient(path=settings.chroma_dir)
        # 用 cosine 距离，与内存模式的余弦相似度一致，保证 score=1-distance 正确
        self._col = self._client.get_or_create_collection(
            "medical_knowledge", metadata={"hnsw:space": "cosine"}
        )

    def add(self, ids, documents, embeddings, metadatas=None):
        self._col.add(
            ids=ids, documents=documents, embeddings=embeddings,
            metadatas=metadatas or [{} for _ in ids],
        )

    def query(self, embedding, top_k=5, where: Optional[dict] = None):
        res = self._col.query(
            query_embeddings=[embedding], n_results=top_k, where=where or None
        )
        out = []
        for i, vid in enumerate(res["ids"][0]):
            out.append({
                "vector_id": vid,
                "score": 1 - res["distances"][0][i],
                "document": res["documents"][0][i],
                "metadata": res["metadatas"][0][i],
            })
        return out

    def delete(self, ids):
        self._col.delete(ids=ids)

    def count(self):
        return self._col.count()


_store = None


def get_store():
    """返回单例向量库；Chroma 不可用时自动降级到内存库。"""
    global _store
    if _store is None:
        if settings.vector_driver == "chroma":
            try:
                _store = _ChromaStore()
            except Exception:
                _store = _MemoryStore()
        else:
            _store = _MemoryStore()
    return _store
