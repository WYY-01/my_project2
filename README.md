# 文档内容提取器

> 一个轻量级的**文档内容智能提取**工具:上传 PDF / Word / Markdown 等文档,通过自然语言提问,系统基于语义检索从你的文档中精准提取答案,并标注每段回答的原文出处。
>
> 底层基于 **ChromaDB Metadata Filter** 实现多用户逻辑隔离 —— 单实例向量库、按 `user_id` 元数据过滤,既省内存又能支持任意数量的用户。
> <img width="3164" height="1736" alt="image" src="https://github.com/user-attachments/assets/2c5a4a11-cf92-407e-92d2-549d73c0b768" />

> <img width="3149" height="1772" alt="image" src="https://github.com/user-attachments/assets/3d8ce095-4e4f-45dd-b205-fb2b11f586da" />


## ✨ 特性

- **多用户逻辑隔离** — 所有用户共享同一个 Chroma collection,通过 `metadata.user_id` 过滤,无需为每个用户起独立向量库
- **双身份机制** — 匿名 UUID (前端 localStorage) + 注册登录 (JWT) 同时支持,前者一键上手、后者跨设备同步
- **流式问答** — Server-Sent Events 推流,LLM 边生成边显示;末尾追加检索来源
- **双模 LLM** — DeepSeek (OpenAI 兼容) 或本地 Ollama 任选其一
- **CPU 友好** — Embedding 走本地 `BAAI/bge-small-zh-v1.5`,显存占用 < 512MB
- **多格式文档** — PDF / DOCX / Markdown / TXT

## 🧩 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.10+ · FastAPI · LangChain · ChromaDB · SQLAlchemy · Uvicorn |
| 前端 | Vue 3 (Vite) · Element Plus · Pinia · Vue Router · Axios |
| 数据 | SQLite (业务) · ChromaDB (向量) · 本地文件系统 (原始文档) |
| 部署 | Docker · Docker Compose · Nginx |

## 📁 目录结构

```
AI_MODEL_TEST/
├── backend/
│   ├── main.py              # FastAPI 入口 + 路由
│   ├── rag_engine.py        # RAG 引擎 (多用户隔离的核心)
│   ├── requirements.txt
│   ├── .env.example
│   └── data/                # 运行时生成 (已 gitignore)
│       ├── app.db           # SQLite: users / chat_sessions / chat_messages
│       ├── chroma_db/       # 向量库持久化
│       └── uploads/<user_id>/  # 原始文档,按用户分目录
├── frontend/                # (待生成) Vue 3 + Vite
├── docker-compose.yml       # (待生成)
├── .gitignore
└── README.md
```

## 🚀 后端快速开始

### 1. 准备环境

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 2. 安装依赖

```bash
# ⚠️ Windows 用户先单独装 CPU 版 torch,避免拉到 ~2GB 的 GPU 版
pip install torch --index-url https://download.pytorch.org/whl/cpu

pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 至少修改:
#   JWT_SECRET       -> python -c "import secrets; print(secrets.token_urlsafe(48))"
#   DEEPSEEK_API_KEY -> 申请: https://platform.deepseek.com/api_keys
```

> 国内网络下载 bge 模型受限时,在 `.env` 中取消 `HF_ENDPOINT=https://hf-mirror.com` 的注释。

### 4. 启动

```bash
python main.py
# 或:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

首次启动会下载 `BAAI/bge-small-zh-v1.5` 模型 (约 95MB),完成后访问:

- API 文档: <http://localhost:8000/docs>
- 健康检查: <http://localhost:8000/api/health>

## 📡 API 概览

所有非 `/auth/*` 接口都需在 Header 中携带身份:

```http
Authorization: Bearer <jwt>           # 登录用户
# 或
X-User-Id: <uuid-v4>                  # 匿名用户 (前端生成,localStorage 持久化)
```

| Method | Path | 说明 |
|---|---|---|
| POST | `/api/auth/register` | 注册 (返回 JWT) |
| POST | `/api/auth/login` | 登录 (返回 JWT) |
| GET | `/api/auth/me` | 当前登录用户 |
| POST | `/api/documents/upload` | 上传文档 (multipart) |
| GET | `/api/documents` | 列出本人文档 |
| DELETE | `/api/documents/{filename}` | 删除文档 |
| GET | `/api/chat/sessions` | 会话列表 |
| POST | `/api/chat/sessions` | 新建会话 |
| GET | `/api/chat/sessions/{id}/messages` | 会话消息历史 |
| DELETE | `/api/chat/sessions/{id}` | 删除会话 |
| POST | `/api/chat/stream` | **SSE 流式问答** |

### SSE 事件格式

```
event: meta
data: {"session_id": 42}

data: {"content": "Claude"}

data: {"content": " is"}

event: sources
data: {"sources": [{"source": "ai.pdf", "snippet": "..."}]}

data: [DONE]
```

## 🔐 多用户隔离实现

```python
# 入库时注入 metadata
chunk.metadata = {"source": filename, "user_id": user_id}

# 检索时过滤 (用户只能搜到自己的)
retriever = vector_store.as_retriever(
    search_kwargs={"filter": {"user_id": user_id}}
)

# 删除时复合过滤
collection.delete(where={"$and": [
    {"user_id": user_id},
    {"source": filename},
]})
```

`user_id` 在 [main.py](backend/main.py) 中统一加前缀:
- `u_<int>` — 注册用户 (JWT 解析)
- `a_<uuid>` — 匿名用户 (前端 UUID)

避免不同身份命名空间冲突。

## 🎨 前端 (待生成)

```bash
cd frontend
npm install
npm run dev    # 默认 http://localhost:5173
```

## 🐳 Docker 部署 (待生成)

```bash
docker compose up -d --build
# 后端: http://localhost:8000
# 前端: http://localhost (nginx 80)
```

## 🛠 开发提示

- 日志: 后端 `logging.INFO`,关键操作打 `[user=...]` 前缀方便排障
- 并发: `RAGEngine` 内部用 `threading.Lock` 串行化写入,避免 Chroma 文件竞争
- 流式落库: SSE generator 的 `finally` 块单独开 DB session 写入助手回复,不依赖请求上下文
- bge 模型首次下载缓存到 `~/.cache/huggingface`,可通过 `HF_HOME` 改到项目内

## 📜 License

仅供学习交流。
