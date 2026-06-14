# AI 与向量数据库设计说明

> 本文档详细说明本平台「向量数据库」与「AI 大模型」两大核心模块的设计与实现，
> 是项目的技术亮点所在，对应需求文档第七、八章（向量数据库设计、AI核心功能）。

涉及的源码文件：

| 文件 | 职责 |
|------|------|
| `backend/app/services/embedding_service.py` | 文本向量化（Embedding） |
| `backend/app/services/vector_store.py` | 向量数据库封装（Chroma / 内存） |
| `backend/app/services/rag_service.py` | RAG 检索增强流程（切片→检索→拼接） |
| `backend/app/services/ai_service.py` | 大模型对话（通义千问 Qwen） |
| `backend/app/api/v1/ai.py` | AI 业务接口（问诊/诊疗/相似病例/推荐医师） |
| `backend/app/api/v1/knowledge.py` | 知识库（上传/解析/入库/检索） |

---

# 第一部分：向量数据库设计

## 1.1 为什么需要向量数据库

传统数据库（MySQL）只能做**精确匹配/模糊匹配**（如 `LIKE '%高血压%'`），无法理解语义。
例如病人问"血压高怎么办"，关键词检索匹配不到标题为《高血压诊疗规范》的文档。

**向量数据库**把文字转成高维数字向量，语义相近的文字向量距离也相近，
因此能实现**语义检索**——"血压高""高血压""血压升高"都能召回同一篇资料。这是 RAG 的基础。

## 1.2 整体架构：双驱动设计

系统支持两种向量库，通过 `.env` 的 `VECTOR_DRIVER` 切换，接口完全统一：

```
                 ┌──────────────────────────┐
   业务代码  ──→  │   get_store()  统一接口   │
                 │  add / query / delete /   │
                 │  count                    │
                 └─────────┬────────────────┘
                           │
              ┌────────────┴────────────┐
              ▼                          ▼
      VECTOR_DRIVER=chroma      VECTOR_DRIVER=memory
      _ChromaStore              _MemoryStore
      （磁盘持久化，生产用）     （内存兜底，零依赖）
```

**设计意图**：Chroma 在新版 Python（如 3.14）上可能装不上，做成可切换 + 自动降级，
保证任何环境都能跑通 RAG 演示。当前项目实测在 Python 3.14 上成功启用了 Chroma。

### 当前使用：Chroma（`_ChromaStore`）

```python
self._client = chromadb.PersistentClient(path=settings.chroma_dir)
self._col = self._client.get_or_create_collection(
    "medical_knowledge", metadata={"hnsw:space": "cosine"}   # 余弦距离
)
```

- **持久化目录**：`backend/chroma_data/`（含 `chroma.sqlite3` + HNSW 索引文件）
- **距离度量**：余弦距离（cosine），与内存模式算法一致，保证 `相似度 = 1 - 距离`
- 路径用绝对路径锚定到 backend 目录，避免不同启动方式生成多个库

### 兜底方案：内存库（`_MemoryStore`）

进程内用字典存 `{向量ID: (向量, 原文, 元数据)}`，查询时遍历计算余弦相似度排序。
进程重启即清空，但系统启动时会**从 MySQL 自动重建**（见 1.5）。

## 1.3 统一接口

无论底层是 Chroma 还是内存，业务层只调用四个方法：

| 方法 | 作用 |
|------|------|
| `add(ids, documents, embeddings, metadatas)` | 写入向量 + 原文 + 元数据 |
| `query(embedding, top_k, where)` | 按向量检索最相似的 TopK，可按类别过滤 |
| `delete(ids)` | 删除指定向量 |
| `count()` | 统计向量总数 |

每条向量附带的**元数据（metadata）**：`document_id`、`category`（医学/病例/医生/医保）、
`title`、`chunk_index`。检索时可用 `where={"category": "medical"}` 限定范围。

## 1.4 存储的知识分类（对应需求第七章）

| 类别（category） | 内容 | 来源 |
|-----------------|------|------|
| `medical` 医学知识 | 诊疗规范、用药指南、防治知识 | 上传文档 / 在线录入 |
| `case` 病例知识 | 历史病例、治疗方案 | 病例库 |
| `doctor` 医生知识 | 医生发表的文章、病例总结、论文 | 医生在线创作发布后自动同步 |
| `insurance` 医保知识 | 医保政策、报销规则 | 在线录入 |

## 1.5 向量索引的初始化与重建

切片**原文**永久存在 MySQL 的 `document_chunk` 表，向量索引可随时由原文重算。
应用启动时（`main.py` 的 `lifespan`）：

- **内存模式**：每次启动都从 MySQL 重建全部向量索引（因为内存重启即空）。
- **Chroma 模式**：仅当向量库为空（首次启用/被清空）时才重建，否则直接复用磁盘数据。

```python
need_rebuild = (vector_count == 0) if driver == "chroma" else True
if need_rebuild:
    rag_service.rebuild_index_from_db(db)   # 读 document_chunk → 重新嵌入 → 写回向量库
```

这样设计的好处：**数据不丢**（MySQL 是唯一真相源），删掉 `chroma_data` 也能一键恢复。

---

# 第二部分：文本向量化（Embedding）

## 2.1 三种向量化驱动

`embed_texts()` 根据 `AI_DRIVER` 选择，失败自动降级：

| 驱动 | 说明 |
|------|------|
| `mock`（默认） | 本地哈希向量，零依赖、零成本，用于演示和无网络环境 |
| `dashscope` | 通义千问 `text-embedding-v2` 真实语义向量 |
| `openai` | OpenAI 兼容 `text-embedding-3-small` |

## 2.2 哈希向量算法（mock 模式核心）

无 GPU / 无 API Key 时，用确定性哈希生成 **256 维**伪向量（`EMBED_DIM = 256`）：

```python
def _hash_embedding(text, dim=256):
    vec = [0.0]*dim
    for 词 in text.split():                 # ① 词级哈希落桶
        vec[md5(词) % dim] += 1.0
    for 相邻两字 in text:                    # ② 字符级 bigram（提升中文区分度）
        vec[md5(两字) % dim] += 0.5
    return L2归一化(vec)
```

**原理**：相同的词/字会哈希到相同维度，因此**词面重合度高的文本，向量更接近**。
中文没有空格分词，单靠词级效果差，所以额外加入**字符二元组（bigram）**，
让"高血压"和"血压高"也能产生相似向量。这是一个轻量但有效的语义近似。

> 这是工程取舍：演示用哈希向量即可体现"语义检索"效果；
> 追求精度时切到 `dashscope` 用真实 embedding 模型即可，代码无需改动。

## 2.3 相似度计算

统一用**余弦相似度**衡量两个向量的接近程度（值越接近 1 越相似）：

```python
cosine = (A·B) / (|A| × |B|)
```

---

# 第三部分：RAG 检索增强生成

RAG（Retrieval-Augmented Generation）= 先**检索**知识库，再让大模型基于检索到的资料**生成**回答。
解决大模型"凭空编造、不懂本地医疗知识"的问题，让回答有据可依、可溯源。

## 3.1 完整流程

```
            ① 文档入库（离线）                      ② 问答（在线）
   ┌────────────────────────────┐      ┌──────────────────────────────┐
   │ 上传/录入文档                │      │ 用户提问                       │
   │   ↓ 解析(PDF/Word/MD/TXT)   │      │   ↓ Embedding 向量化           │
   │   ↓ 切片(split_text)        │      │   ↓ Chroma 检索 TopK 相关切片  │
   │   ↓ Embedding 向量化        │      │   ↓ 拼接成 Prompt 上下文       │
   │   ↓ 写入 Chroma + MySQL     │      │   ↓ 调用大模型生成回答         │
   └────────────────────────────┘      │   ↓ 返回回答 + 引用来源        │
                                        └──────────────────────────────┘
```

## 3.2 文档切片（split_text）

大文档不能整篇丢给大模型（超长、噪声多），需切成小块（chunk）：

```python
split_text(text, chunk_size=400, overlap=50)
```

- 优先**按段落**切分（保持语义完整）
- 累积到约 **400 字**为一块
- 超长段落用**滑动窗口**切，块间保留 **50 字重叠**（避免在边界切断上下文）

切片同时存两处：原文进 MySQL `document_chunk` 表，向量进向量库（互相用 `vector_id` 关联）。

## 3.3 检索（retrieve）

```python
def retrieve(query, top_k=5, category=None):
    emb = embed_text(query)                       # 问题向量化
    return store.query(emb, top_k, where=category)  # 检索最相似的 5 个切片
```

## 3.4 拼接 Prompt 并生成（answer_with_rag）

```python
context = "\n\n".join(f"[资料{i}｜{标题}] {切片内容}" for 命中切片)
reply = ai_service.chat(messages, context=context)   # 把资料作为参考喂给大模型
return { "answer": reply, "references": [标题/相似度/摘要/类别...] }
```

大模型的 System Prompt 中明确要求："基于提供的参考资料回答，并提醒最终诊断需执业医师确认"。

---

# 第四部分：大模型对话（ai_service）

## 4.1 三种驱动 + 自动降级

```python
driver = settings.ai_driver   # mock | dashscope | openai
```

| 驱动 | 模型 | 说明 |
|------|------|------|
| `mock` | 规则生成 | 无 Key 时基于检索上下文拼装可读回答，保证流程跑通 |
| `dashscope`（当前启用） | 通义千问 `qwen-plus` | 真实大模型，专业回答 |
| `openai` | gpt-4o-mini / Ollama 等 | OpenAI 兼容接口 |

**容错设计**：调用真实模型若失败（网络/额度/Key 问题），自动降级为本地 mock 回答并附错误说明，
**不中断用户体验**。

## 4.2 调用示例（dashscope）

```python
resp = dashscope.Generation.call(
    model="qwen-plus",
    messages=[{"role":"system",...}, {"role":"user","content":病情}],
    result_format="message",
)
```

---

# 第五部分：四大 AI 业务能力（ai.py）

## 5.1 智能问诊 `/ai/chat`（病人端右下角聊天窗）

病人描述病情，一次返回**四块**内容：

| 返回字段 | 内容 | 来源 |
|---------|------|------|
| `answer` | 大模型专业建议 | 通义千问（基于 RAG 上下文） |
| `references` | 知识库依据（标题/相似度/摘要/类别） | Chroma 检索 |
| `references[].author` | 若引用的是医生著作，标注**作者医生** | 按标题反查 `doctor_article` |
| `recommended_doctors` | 推荐主治医师 | 病情与医生擅长领域的向量匹配 |

**推荐主治医师算法**（`_recommend_doctors`）：把病情文本与每位医生的
"擅长领域 + 简介"分别向量化算余弦相似度，取最匹配的 Top3。
例如"心慌胸闷"→ 匹配到心血管内科医生。

## 5.2 医生辅助诊疗 `/ai/diagnose`

医生输入患者病情，系统综合三路信息让大模型分析：

```
检索历史相似病例（case_library） +
检索医疗知识库（Chroma） +
大模型综合分析
   ↓
输出：初步诊断 / 推荐检查 / 治疗建议 / 风险分析 + 相似病例列表 + 知识引用
```

## 5.3 相似病例推荐 `/ai/similar-cases`

把病情与病例库中每个病例的"疾病+症状+诊断"做向量相似度匹配，
返回 TopK 历史病例（含治疗方案、治疗结果），供医生参考。

## 5.4 医疗知识问答 / 语义检索 `/knowledge/search`

对知识库做纯语义检索，返回最相关的知识切片（管理员后台也用它测试检索效果）。

## 5.5 对话记录

每轮问答（用户问 + AI 答）都存入 `chat_history` 表，可按会话查询历史。

---

# 第六部分：数据如何流转（端到端示例）

以"医生发表文章 → 病人问诊引用到它"为例：

```
1. 医生在「在线创作」写《浅谈冠心病的早期识别与预防》并发布
      ↓ 自动同步
2. 生成 knowledge_document(category=doctor) → 切片 → 向量化 → 存入 Chroma
      ↓
3. 病人在聊天窗问"心慌胸闷怎么办"
      ↓ 向量化 → Chroma 检索
4. 命中该文章切片，作为参考喂给通义千问
      ↓
5. 返回：大模型建议 + 知识依据（标注"张伟医生著作"）+ 推荐心血管科医生
```

---

# 第七部分：技术亮点小结

1. **完整 RAG 链路**：解析→切片→向量化→检索→拼接→大模型生成，知识可溯源。
2. **双向量库可切换 + 自动降级**：Chroma 持久化为主，内存为兜底，适配各种环境。
3. **三驱动 AI + 容错降级**：mock/Qwen/OpenAI 一键切换，真实模型失败不中断。
4. **数据唯一真相源在 MySQL**：向量索引可随时重建，删库不丢数据。
5. **AI 不止于问答**：问诊融合"知识依据 + 医生著作溯源 + 智能推荐主治医师"。
6. **医生创作实时进知识库**：发表文章自动向量化，AI 立即可检索引用。

---

## 附：相关配置（backend/.env）

```ini
# AI 大模型
AI_DRIVER=dashscope                  # mock | dashscope | openai
DASHSCOPE_API_KEY=sk-xxxxxx          # 通义千问 Key
QWEN_MODEL=qwen-plus

# 向量数据库
VECTOR_DRIVER=chroma                 # chroma | memory
CHROMA_PERSIST_DIR=./chroma_data     # 自动锚定到 backend 目录
```
