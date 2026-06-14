# 接口详解：ai.py / knowledge.py / misc.py

> 本文档逐函数讲解 `backend/app/api/v1/` 下与**向量数据库、AI**相关的三个路由文件，
> 说明每个路由、辅助函数、用到的类的作用、参数、返回值与内部逻辑。

**三个文件的分工：**

| 文件 | 角色 | 与 AI/向量库的关系 |
|------|------|-------------------|
| `knowledge.py` | 知识库管理 | 把文档**写入**向量库（入库端） |
| `ai.py` | AI 能力 | 从向量库**检索**并调大模型（消费端） |
| `misc.py` | 医生作品 | 作品发布后**自动同步**进向量库 |

**公共依赖（三个文件都用到）：**

- `Depends(get_db)`：FastAPI 依赖注入，提供一个数据库会话 `Session`（用完自动关闭）。
- `Depends(get_current_user)`：解析请求头的 JWT 令牌，返回当前登录 `User`；未登录则 401。
- `Depends(require_role("admin", ...))`：在登录基础上再校验角色，无权限则 403。
- `rag_service`：RAG 服务（切片、向量化、检索、问答）。
- `ai_service`：大模型对话服务。
- `embed_text` / `cosine_similarity`：把文本转向量、算两个向量的相似度。

---

# 一、knowledge.py —— 医疗知识库（向量库的「入库端」）

`router = APIRouter(prefix="/knowledge", tags=["知识库"])`
所有路由前缀 `/api/v1/knowledge`。

## 用到的模型类（ORM）

| 类 | 对应表 | 说明 |
|----|--------|------|
| `KnowledgeDocument` | `knowledge_document` | 一篇知识文档（标题、类别、全文、向量化状态等） |
| `DocumentChunk` | `document_chunk` | 文档切片（原文存这里，与向量库用 `vector_id` 关联） |
| `User` | `user` | 当前用户（记录上传者） |

## 用到的 Schema 类（数据格式）

| 类 | 用途 |
|----|------|
| `KnowledgeCreate` | 在线录入知识的入参（title / category / content） |
| `KnowledgeOut` | 知识文档的出参（id / title / category / chunk_count / embed_status…） |
| `SearchRequest` | 语义检索入参（query / top_k / category） |

## 函数 / 路由逐个讲解

### `_parse_file(path, file_type)` — 文件解析（辅助函数）
把上传的文件解析成纯文本。
- TXT / Markdown：直接读文本。
- PDF：用 `pypdf.PdfReader` 逐页提取文字（**懒加载**，用到才 import）。
- Word：用 `python-docx` 读所有段落。
- 解析失败或缺库时返回提示字符串，不抛异常中断。

> 设计点：解析库做成可选懒加载，没装也不影响主流程（只是该格式解析不了）。

### `GET /knowledge` → `list_knowledge(category, keyword)`
知识文档列表。可按 `category`（类别）过滤、按 `keyword`（标题模糊）搜索，按 id 倒序返回。
返回 `List[KnowledgeOut]`。这是**普通数据库查询**，不涉及向量。

### `GET /knowledge/{doc_id}` → `get_knowledge(doc_id)`
查单篇文档详情（含全文 content、切片数、向量化状态）。找不到返回 404。

### `POST /knowledge` → `create_knowledge(payload)` ⭐入库
**在线录入知识并即时向量化**。权限：管理员或医生。
流程：
1. 用 `KnowledgeCreate` 创建 `KnowledgeDocument` 记录（source_type=online）。
2. 存库拿到 id。
3. **调用 `rag_service.index_document(db, doc)`**：把全文切片→向量化→写入向量库 + `document_chunk` 表。
4. 返回文档（此时 `embed_status=done`、`chunk_count` 已更新）。

### `POST /knowledge/upload` → `upload_knowledge(file, title, category)` ⭐入库
**上传文件 → 解析 → 切片 → Embedding → 写入向量库**。权限：管理员或医生。
注意这里参数是 `UploadFile`（文件）+ `Form` 表单字段，不是 JSON。
流程：
1. 确保上传目录存在（`settings.upload_path`，绝对路径）。
2. 保存文件到磁盘。
3. `_parse_file()` 解析成文本。
4. 建 `KnowledgeDocument`（source_type=upload，记录文件路径、类型）。
5. `rag_service.index_document()` 向量化入库。

### `POST /knowledge/search` → `search_knowledge(payload)` ⭐检索
**语义检索（RAG 召回）**。入参 `SearchRequest`。
直接调 `rag_service.retrieve(query, top_k, category)`，返回最相似的 TopK 切片
（含 vector_id / 相似度 score / 原文 document / 元数据 metadata）。
管理员后台「知识库管理」用它测试检索效果。

### `DELETE /knowledge/{doc_id}` → `delete_knowledge(doc_id)`
删除文档。权限：仅管理员。
先 `rag_service.remove_document()` 删除该文档在**向量库**和 `document_chunk` 表里的所有切片，
再删 `knowledge_document` 记录。保证向量库与数据库一致。

### `POST /knowledge/{doc_id}/reindex` → `reindex(doc_id)`
**重建某文档的向量索引**。权限：仅管理员。
先删旧切片，再 `index_document()` 重新切片向量化。用于内容更新或索引损坏时。

### `GET /knowledge/vector/stats` → `vector_stats()`
**向量库统计**。权限：仅管理员。返回：
- `vector_driver`：当前向量库类型（chroma / memory）
- `vector_count`：向量库里的向量总数（`get_store().count()`）
- `document_count` / `chunk_count`：文档数 / 切片数

---

# 二、ai.py —— AI 能力（向量库的「消费端」）

`router = APIRouter(prefix="/ai", tags=["AI能力"])`，前缀 `/api/v1/ai`。

## 用到的模型类

| 类 | 用途 |
|----|------|
| `CaseLibrary` | 病例库（相似病例检索的数据源） |
| `ChatHistory` | AI 对话记录（每问每答各存一条） |
| `Department` / `Doctor` | 推荐主治医师时用 |
| `DoctorArticle` | 标注引用是哪位医生的著作 |

## 用到的 Schema 类

| 类 | 用途 |
|----|------|
| `ChatRequest` | 问诊入参（message / session_id / scene / category） |
| `ChatResponse` | 问诊出参（answer / references / recommended_doctors / session_id） |
| `DiagnoseRequest` | 诊疗/病例入参（symptoms / patient_id） |

## 辅助函数

### `_enrich_author(db, references)` — 标注医生著作作者
遍历检索到的引用，若某条 `category == "doctor"`（医生著作），
就用它的标题去 `doctor_article` 表反查，找到作者医生，给引用加上 `author` 字段。
→ 这就是聊天窗里"**张伟医生著作**"标签的来源。

### `_recommend_doctors(db, text, top_k=3)` — 推荐主治医师 ⭐向量匹配
核心算法：
1. 把病情文本 `text` 向量化：`qv = embed_text(text)`。
2. 对每位医生，把"擅长领域 + 简介"向量化，与 `qv` 算**余弦相似度**。
3. 按相似度排序，取 Top3（过滤掉相似度≤0 的）。
4. 返回医生信息 + 科室名 + 匹配分。
→ 例如"心慌胸闷"会匹配到擅长心血管的医生。**这是用向量相似度做的智能推荐**。

### `_similar_cases(db, symptoms, top_k=5)` — 相似病例检索 ⭐向量匹配
1. 病情向量化 `qv`。
2. 对病例库每条，把"疾病+症状+诊断"向量化与 `qv` 算余弦相似度。
3. 排序取 TopK，返回病例（含治疗方案、结果、相似度）。

## 路由逐个讲解

### `POST /ai/chat` → `chat(payload)` ⭐核心：智能问诊
病人/用户提问，一次返回**四块**内容。流程：
1. 生成或沿用 `session_id`（会话 ID，用 `uuid` 生成）。
2. 把用户这句话存入 `chat_history`（role=user）。
3. **`rag_service.answer_with_rag(message)`**：RAG 检索知识库 + 调大模型，
   得到 `answer`（大模型建议）和 `references`（知识库依据）。
4. `_enrich_author()`：给引用标注医生著作作者。
5. 若 `scene == "consult"`（问诊场景），`_recommend_doctors()` 推荐主治医师。
6. 把 AI 回答存入 `chat_history`（role=assistant）。
7. 返回 `ChatResponse`：answer + references + recommended_doctors + session_id。

> 四块内容来源：
> ① answer = 大模型；② references = 向量检索；③ author = 反查作品表；④ recommended = 向量匹配医生。

### `POST /ai/diagnose` → `diagnose(payload)` ⭐医生辅助诊疗
医生输入病情，综合三路信息让大模型分析。流程：
1. `_similar_cases()` 取 Top3 相似病例。
2. `rag_service.retrieve()` 取 Top4 知识库切片。
3. 把两者拼成"参考资料"上下文 `context`。
4. 构造提示词（要求输出：初步诊断 / 推荐检查 / 治疗建议 / 风险分析）。
5. `ai_service.chat(messages, context)` 调大模型生成。
6. 返回 `analysis`（大模型分析）+ `similar_cases`（相似病例）+ `references`（知识引用）。

### `POST /ai/similar-cases` → `similar_cases(payload)`
单独的相似病例推荐接口，直接返回 `_similar_cases()` 的 Top5。

### `GET /ai/history` → `chat_history(session_id)`
查当前用户的对话历史（可按会话过滤），最多 100 条，按时间正序。

---

# 三、misc.py —— 医生作品（向量库的「自动同步源」）

`router = APIRouter(tags=["医生作品"])`（无统一前缀，路由是 `/articles`）。
> 注：医保/缴费已迁到 `billing.py`，此文件现在只负责医生作品。

## 用到的模型类

| 类 | 用途 |
|----|------|
| `DoctorArticle` | 医生作品（文章/病例/论文/诊疗规范） |
| `KnowledgeDocument` | 作品发布后同步进知识库时创建 |
| `Doctor` | 校验当前医生身份 |

## 用到的 Schema 类

| 类 | 用途 |
|----|------|
| `ArticleIn` | 作品入参（title / article_type / content / status…） |
| `ArticleOut` | 作品出参 |

## 路由 / 函数逐个讲解

### `GET /articles` → `list_articles(doctor_id, status)`
作品列表，可按医生、状态（草稿/已发布）过滤，按更新时间倒序。

### `GET /articles/{article_id}` → `get_article(article_id)`
查单篇作品，找不到 404。

### `_current_doctor(db, current)` — 辅助函数
根据当前登录用户查对应的 `Doctor` 记录；不是医生则 403。

### `POST /articles` → `create_article(payload)`
医生新建作品。权限：仅医生。
建 `DoctorArticle` 后调用 `_maybe_sync()` 判断是否要同步进知识库。

### `PUT /articles/{article_id}` → `update_article(article_id, payload)`
编辑作品。权限：仅医生。更新字段后同样调 `_maybe_sync()`。

### `_maybe_sync(db, article)` ⭐关键：作品自动进知识库
这是 misc.py 与向量库的连接点。逻辑：
1. 只有当作品 `status == "published"` 且尚未同步（`synced == 0`）时才执行。
2. 用作品内容创建一条 `KnowledgeDocument`，**category="doctor"**（医生知识）。
3. **调用 `rag_service.index_document()`** 把它切片、向量化、写入向量库。
4. 标记 `article.synced = 1`，避免重复同步。

→ 效果：医生一发布文章，AI 立刻就能在问诊时检索并引用它（还会标注作者）。
这就是需求里"**医生在线创作实时更新知识库**"的实现。

---

# 四、三个文件如何协同（一张图）

```
  knowledge.py / misc.py（写入端）            ai.py（消费端）
  ┌─────────────────────────────┐          ┌──────────────────────────┐
  │ 上传文档 / 在线录入          │          │ 病人问诊 /ai/chat         │
  │ 医生发布作品(misc)          │          │ 医生诊疗 /ai/diagnose     │
  │        │ index_document()   │          │        │ retrieve()        │
  │        ▼                     │          │        ▼                  │
  │   切片 + Embedding           │          │   向量检索 TopK           │
  └────────┬────────────────────┘          └────────┬──────────────────┘
           ▼                                         ▼
      ┌──────────────────────────────────────────────────┐
      │   向量数据库 Chroma  +  MySQL(document_chunk)       │
      └──────────────────────────────────────────────────┘
                                                   │
                                                   ▼
                                         ai_service → 通义千问 Qwen
                                         （基于检索资料生成回答）
```

**一句话总结：**
- `knowledge.py` 和 `misc.py` 负责把知识**喂进**向量库；
- `ai.py` 负责从向量库**取出**最相关的知识，交给大模型生成有依据的回答，
  并额外用向量相似度做"相似病例推荐"和"推荐主治医师"。
