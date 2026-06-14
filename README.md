# AI智慧医疗知识库与辅助诊疗平台

基于 **大模型(LLM) + RAG检索增强生成 + 向量数据库** 的全栈智慧医疗平台。
集医院业务管理（医生/病人/预约/病历/医保）与 AI 能力（智能问诊、辅助诊疗、相似病例推荐、医疗知识问答）于一体。

> 需求详见 [需求文档.md](需求文档.md)。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue3 + Vite + Element Plus + Pinia + Vue Router + Axios + ECharts |
| 后端 | Python + FastAPI + SQLAlchemy 2.x + Pydantic v2 + JWT(bcrypt) |
| 数据库 | MySQL 9.x（可切 SQLite 免配置） |
| 向量库 | 内存余弦检索（默认）/ Chroma（可选） |
| 大模型 | Mock（默认）/ 通义千问 Qwen(DashScope) / OpenAI 兼容(含 Ollama) |

## 目录结构

```
.
├── backend/                 FastAPI 后端
│   ├── app/
│   │   ├── core/            配置、数据库、安全(JWT)、依赖
│   │   ├── models/          16 张 ORM 表
│   │   ├── schemas/         Pydantic 模型
│   │   ├── api/v1/          各业务路由
│   │   ├── services/        AI / Embedding / 向量库 / RAG
│   │   └── main.py          应用入口
│   ├── init_db.py           建表 + 种子数据
│   ├── requirements.txt
│   └── .env.example
└── frontend/                Vue3 前端
    ├── src/
    │   ├── api/ router/ store/ layouts/ components/ views/
    └── package.json
```

## 快速开始

### 方式一：一键启动（推荐，演示/答辩用）⭐

前端已打包进 `frontend/dist`，由后端一并托管，**只需启动后端一个进程**：

- **双击项目根目录的 `启动.bat`**，或
- 在 VS Code 中右键运行 `backend/app/main.py`（需先把解释器选为 `backend/.venv/Scripts/python.exe`），或
- 命令行：
  ```bash
  cd backend
  .venv/Scripts/python.exe app/main.py
  ```

然后浏览器打开 **http://localhost:8000** —— 界面、接口、API 文档(`/docs`)全在这一个端口。

> 改了前端代码后，需在 `frontend` 重新执行 `npm run build`，后端会自动托管最新产物。

### 方式二：前后端分离（开发调试用）

改前端代码能即时热更新，适合日常开发。需开两个终端：



```bash
cd backend
python -m venv .venv
# Windows(Git Bash): source .venv/Scripts/activate
# Windows(PowerShell): .venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # 然后按需修改 .env
```

**数据库二选一：**

- **方式 A：SQLite（零配置，先跑通）** —— 编辑 `.env`：
  ```
  DB_DRIVER=sqlite
  ```
- **方式 B：MySQL 9.x（推荐，贴近生产）** —— 编辑 `.env`：
  ```
  DB_DRIVER=mysql
  DB_USER=root
  DB_PASSWORD=你的MySQL密码
  DB_NAME=smart_medical
  ```
  数据库会在 `init_db.py` 中自动创建，无需手动建库。

**建表 + 写入种子数据，然后启动：**

```bash
python init_db.py                 # 建表并写入演示数据
uvicorn app.main:app --reload --port 8000
```

打开 http://127.0.0.1:8000/docs 查看 / 测试全部接口。

### 2. 前端

> ⚠️ 需要 Node.js（建议 18+）。当前机器未检测到 node，请先安装：https://nodejs.org/

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:5173 （已配置代理到后端 8000）。

## 演示账号

| 角色 | 账号 | 密码 |
|------|------|------|
| 管理员 | `admin` | `admin123` |
| 医生 | `doctor1` ~ `doctor5` | `123456` |
| 病人 | `patient1` ~ `patient3` | `123456` |

## AI 配置（可选，默认 Mock 即可演示完整流程）

编辑 `backend/.env`：

**通义千问 Qwen：**
```
AI_DRIVER=dashscope
DASHSCOPE_API_KEY=sk-xxxx
QWEN_MODEL=qwen-plus
```
需安装：`pip install dashscope`

**OpenAI 兼容 / 本地 Ollama**（本机检测到已装 Ollama）：
```
AI_DRIVER=openai
OPENAI_API_KEY=ollama                       # Ollama 任意值即可
OPENAI_BASE_URL=http://localhost:11434/v1   # Ollama 默认地址
OPENAI_MODEL=qwen2.5                         # 已 ollama pull 的模型
```
需安装：`pip install openai`

> 切换 `AI_DRIVER` 后即调用真实大模型；调用失败会自动降级回本地 Mock，保证不中断。

## 向量库（可选）

默认 `VECTOR_DRIVER=memory`（内存余弦检索，零依赖，进程重启后由数据库自动重建索引）。
若要用 Chroma 持久化：
```
VECTOR_DRIVER=chroma
```
需安装：`pip install chromadb`（注：Python 3.14 可能暂无预编译包，建议用 3.11/3.12）。

## 核心功能

- ✅ 多角色登录鉴权（JWT + 登录日志），三端独立界面
- ✅ 医生 / 病人 / 科室 / 预约 / 病历全流程 CRUD
- ✅ 知识库：上传(PDF/Word/MD/TXT) → 解析 → 切片 → 向量化 → RAG 检索
- ✅ AI 智能问诊（病人端右下角聊天窗，带知识引用）
- ✅ AI 辅助诊疗（检索历史病例 + 知识库 + 大模型综合输出）
- ✅ 相似病例推荐（Embedding 向量检索 TopK）
- ✅ 医生在线创作，发布即同步进 RAG 知识库
- ✅ 管理员看板（ECharts）+ Excel 批量导入导出 + 向量库管理

## 说明

- 本平台为教学 / 毕业设计演示用途，AI 输出不能替代专业医疗诊断。
- Python 3.14 环境下核心依赖均可正常安装；重型 AI 库（chromadb / sentence-transformers）做了可选化处理。
