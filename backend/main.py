"""
FastAPI 入口

路由概览:
- /api/auth/{register,login,me}      用户注册 / 登录 / 当前用户
- /api/documents/{upload,list,delete} 文档增 / 查 / 删
- /api/chat/sessions[...]            会话 CRUD
- /api/chat/stream                   SSE 流式问答

身份解析策略 (多用户隔离的入口):
- 优先 `Authorization: Bearer <jwt>`  -> 注册用户  -> user_id = "u_<int>"
- 退化 `X-User-Id: <uuid>`            -> 匿名用户  -> user_id = "a_<uuid>"
- 两个都没有 -> 401

`user_id` 统一带前缀后传给 RAGEngine,作为 ChromaDB metadata filter 的 key。
"""

from __future__ import annotations

# 必须先加载 .env,否则 HF_ENDPOINT / DEEPSEEK_* 等变量
# 会在 import rag_engine -> huggingface_hub 时被读为默认值
from dotenv import load_dotenv
load_dotenv()

import json
import logging
import os
import secrets
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Generator, Optional

import bcrypt
import jwt
from fastapi import (
    Depends,
    FastAPI,
    File,
    Header,
    HTTPException,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    select,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    sessionmaker,
)

from rag_engine import (
    LLMNotAvailableError,
    RAGEngine,
    RAGEngineError,
    SOURCES_DELIMITER,
    UnsupportedFileTypeError,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("backend.main")


# =============================================================================
# 配置
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent


def _resolve_frontend_dist() -> Optional[Path]:
    """
    解析前端构建产物目录,兼容三种运行模式:
      1) PyInstaller 单文件模式: sys._MEIPASS/frontend_dist (打包脚本会把 dist 复制进去)
      2) 开发期: 与 backend 同级的 ../frontend/dist
      3) 都没找到: 返回 None,只跑 API 模式
    """
    import sys

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundled = Path(sys._MEIPASS) / "frontend_dist"
        if bundled.exists():
            return bundled

    dev_path = BASE_DIR.parent / "frontend" / "dist"
    if dev_path.exists():
        return dev_path

    return None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ⚠️ 生产环境务必在 .env 中固定 JWT_SECRET,否则进程重启后所有 token 失效
    JWT_SECRET: str = secrets.token_urlsafe(32)
    JWT_ALG: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24 * 7

    DB_URL: str = f"sqlite:///{BASE_DIR / 'data' / 'app.db'}"
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    CHROMA_DIR: Path = BASE_DIR / "data" / "chroma_db"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    MAX_UPLOAD_MB: int = 20


settings = Settings()
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)


# =============================================================================
# 数据库 (SQLite + SQLAlchemy 同步)
# =============================================================================

class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), index=True)  # 已带 u_/a_ 前缀
    title: Mapped[str] = mapped_column(String(255), default="新会话")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(16))  # user / assistant
    content: Mapped[str] = mapped_column(Text)
    sources_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)


db_engine = create_engine(
    settings.DB_URL,
    connect_args={"check_same_thread": False},
    future=True,
)
SessionLocal = sessionmaker(
    db_engine, autocommit=False, autoflush=False, expire_on_commit=False
)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =============================================================================
# 认证工具
# =============================================================================

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except (ValueError, TypeError):
        return False


def create_jwt(subject: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": now,
        "exp": now + timedelta(hours=settings.JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)


def decode_jwt(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None


# =============================================================================
# 用户身份依赖
# =============================================================================

def get_user_id(
    authorization: Annotated[Optional[str], Header()] = None,
    x_user_id: Annotated[Optional[str], Header()] = None,
) -> str:
    """从请求头解析 user_id —— JWT 优先,匿名 UUID 兜底。"""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(None, 1)[1].strip()
        sub = decode_jwt(token)
        if sub:
            return f"u_{sub}"

    if x_user_id:
        anon_id = x_user_id.strip()
        try:
            uuid.UUID(anon_id)
        except ValueError:
            raise HTTPException(400, "X-User-Id 必须是合法 UUID")
        return f"a_{anon_id}"

    raise HTTPException(401, "缺少身份: Authorization Bearer 或 X-User-Id")


def require_registered_user(
    authorization: Annotated[Optional[str], Header()] = None,
    db: Session = Depends(get_db),
) -> User:
    """要求登录用户。匿名访问会被拒绝。"""
    if not (authorization and authorization.lower().startswith("bearer ")):
        raise HTTPException(401, "需要登录")
    sub = decode_jwt(authorization.split(None, 1)[1].strip())
    if not sub:
        raise HTTPException(401, "无效或过期的 token")
    user = db.execute(select(User).where(User.id == int(sub))).scalar_one_or_none()
    if user is None:
        raise HTTPException(401, "用户不存在")
    return user


# =============================================================================
# Pydantic 请求/响应模型
# =============================================================================

class RegisterReq(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=6, max_length=128)


class LoginReq(BaseModel):
    username: str
    password: str


class AuthResp(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class MeResp(BaseModel):
    id: int
    username: str


class UploadResp(BaseModel):
    filename: str
    chunks: int


class DocumentList(BaseModel):
    documents: list[str]


class ChatReq(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    session_id: Optional[int] = None
    mode: str = Field(default="deepseek", pattern="^(deepseek|ollama)$")


class SessionCreateReq(BaseModel):
    title: Optional[str] = None


class SessionItem(BaseModel):
    id: int
    title: str
    created_at: datetime


class MessageItem(BaseModel):
    id: int
    role: str
    content: str
    sources: Optional[list] = None
    created_at: datetime


# =============================================================================
# 应用生命周期
# =============================================================================

rag_engine: Optional[RAGEngine] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global rag_engine
    Base.metadata.create_all(db_engine)
    logger.info("数据库表已就绪 -> %s", settings.DB_URL)

    rag_engine = RAGEngine(persist_dir=settings.CHROMA_DIR)
    logger.info("RAGEngine 已加载,持久化路径 -> %s", settings.CHROMA_DIR)

    yield

    logger.info("应用退出")


app = FastAPI(title="AI 多用户知识库 API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# 路由: 认证
# =============================================================================

@app.post("/api/auth/register", response_model=AuthResp)
def register(req: RegisterReq, db: Session = Depends(get_db)):
    exists = db.execute(select(User).where(User.username == req.username)).scalar_one_or_none()
    if exists:
        raise HTTPException(400, "用户名已存在")
    user = User(username=req.username, password_hash=hash_password(req.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return AuthResp(access_token=create_jwt(str(user.id)), username=user.username)


@app.post("/api/auth/login", response_model=AuthResp)
def login(req: LoginReq, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.username == req.username)).scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(401, "用户名或密码错误")
    return AuthResp(access_token=create_jwt(str(user.id)), username=user.username)


@app.get("/api/auth/me", response_model=MeResp)
def me(user: User = Depends(require_registered_user)):
    return MeResp(id=user.id, username=user.username)


# =============================================================================
# 路由: 文档管理
# =============================================================================

ALLOWED_EXTS = {".pdf", ".docx", ".doc", ".md", ".markdown", ".txt", ".log"}


@app.post("/api/documents/upload", response_model=UploadResp)
async def upload_document(
    file: UploadFile = File(...),
    user_id: str = Depends(get_user_id),
):
    if not file.filename:
        raise HTTPException(400, "文件名缺失")

    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTS:
        raise HTTPException(400, f"不支持的文件类型: {suffix}")

    contents = await file.read()
    if not contents:
        raise HTTPException(400, "空文件")
    if len(contents) > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"文件超过 {settings.MAX_UPLOAD_MB}MB")

    # 保存到 uploads/<user_id>/<filename>,各用户文件物理隔离
    user_dir = settings.UPLOAD_DIR / user_id
    user_dir.mkdir(parents=True, exist_ok=True)
    save_path = user_dir / file.filename
    save_path.write_bytes(contents)

    try:
        assert rag_engine is not None
        chunks = rag_engine.process_and_store(save_path, file.filename, user_id)
    except UnsupportedFileTypeError as e:
        raise HTTPException(400, str(e))
    except RAGEngineError as e:
        logger.exception("文档入库失败")
        raise HTTPException(500, str(e))

    return UploadResp(filename=file.filename, chunks=chunks)


@app.get("/api/documents", response_model=DocumentList)
def list_documents(user_id: str = Depends(get_user_id)):
    assert rag_engine is not None
    return DocumentList(documents=rag_engine.list_user_documents(user_id))


@app.delete("/api/documents/{filename}")
def delete_document(filename: str, user_id: str = Depends(get_user_id)):
    assert rag_engine is not None
    try:
        deleted = rag_engine.delete_user_document(filename, user_id)
    except RAGEngineError as e:
        raise HTTPException(500, str(e))

    # 同步删除磁盘原文件 (best-effort)
    fpath = settings.UPLOAD_DIR / user_id / filename
    if fpath.exists():
        try:
            fpath.unlink()
        except OSError as e:
            logger.warning("删除原始文件失败 %s: %s", fpath, e)

    return {"filename": filename, "deleted": deleted}


# =============================================================================
# 路由: 会话管理
# =============================================================================

@app.get("/api/chat/sessions", response_model=list[SessionItem])
def list_sessions(
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(ChatSession)
        .where(ChatSession.user_id == user_id)
        .order_by(ChatSession.created_at.desc())
    ).scalars().all()
    return [SessionItem(id=r.id, title=r.title, created_at=r.created_at) for r in rows]


@app.post("/api/chat/sessions", response_model=SessionItem)
def create_session(
    req: SessionCreateReq,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db),
):
    s = ChatSession(user_id=user_id, title=req.title or "新会话")
    db.add(s)
    db.commit()
    db.refresh(s)
    return SessionItem(id=s.id, title=s.title, created_at=s.created_at)


@app.get("/api/chat/sessions/{sid}/messages", response_model=list[MessageItem])
def list_messages(
    sid: int,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db),
):
    session = db.execute(select(ChatSession).where(ChatSession.id == sid)).scalar_one_or_none()
    if session is None or session.user_id != user_id:
        raise HTTPException(404, "会话不存在")

    rows = db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == sid)
        .order_by(ChatMessage.created_at.asc())
    ).scalars().all()

    result: list[MessageItem] = []
    for r in rows:
        result.append(
            MessageItem(
                id=r.id,
                role=r.role,
                content=r.content,
                sources=json.loads(r.sources_json) if r.sources_json else None,
                created_at=r.created_at,
            )
        )
    return result


@app.delete("/api/chat/sessions/{sid}")
def delete_session(
    sid: int,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db),
):
    session = db.execute(select(ChatSession).where(ChatSession.id == sid)).scalar_one_or_none()
    if session is None or session.user_id != user_id:
        raise HTTPException(404, "会话不存在")
    db.execute(ChatMessage.__table__.delete().where(ChatMessage.session_id == sid))
    db.delete(session)
    db.commit()
    return {"deleted": sid}


# =============================================================================
# 路由: SSE 流式问答
# =============================================================================

def _sse(event: Optional[str], data: dict) -> bytes:
    """SSE 单条事件序列化。"""
    payload = json.dumps(data, ensure_ascii=False)
    if event:
        return f"event: {event}\ndata: {payload}\n\n".encode("utf-8")
    return f"data: {payload}\n\n".encode("utf-8")


@app.post("/api/chat/stream")
def chat_stream(
    req: ChatReq,
    user_id: str = Depends(get_user_id),
    db: Session = Depends(get_db),
):
    if rag_engine is None:
        raise HTTPException(503, "RAG 引擎未就绪")

    # 1) 找/建会话
    if req.session_id is not None:
        session = db.execute(
            select(ChatSession).where(ChatSession.id == req.session_id)
        ).scalar_one_or_none()
        if session is None or session.user_id != user_id:
            raise HTTPException(404, "会话不存在")
    else:
        session = ChatSession(user_id=user_id, title=req.query[:30])
        db.add(session)
        db.commit()
        db.refresh(session)

    # 2) 先记录用户消息
    db.add(ChatMessage(session_id=session.id, role="user", content=req.query))
    db.commit()

    # 闭包要用的字面值,避免持有 detached ORM 对象
    session_id = session.id
    query = req.query
    mode = req.mode

    def event_stream() -> Generator[bytes, None, None]:
        # 头:把 session_id 下发,前端可据此更新路由
        yield _sse("meta", {"session_id": session_id})

        full_parts: list[str] = []
        sources_payload: list = []

        try:
            assert rag_engine is not None
            for chunk in rag_engine.ask_stream(query, user_id, mode=mode):
                # 末尾的 sources 行 (rag_engine 用 [SOURCES] 作分隔符)
                if SOURCES_DELIMITER in chunk:
                    try:
                        raw = chunk.split(SOURCES_DELIMITER, 1)[1].strip()
                        sources_payload = json.loads(raw).get("sources", [])
                        yield _sse("sources", {"sources": sources_payload})
                    except (json.JSONDecodeError, IndexError):
                        logger.warning("无法解析 sources 行: %r", chunk[:200])
                    continue

                full_parts.append(chunk)
                yield _sse(None, {"content": chunk})

        except LLMNotAvailableError as e:
            yield _sse("error", {"error": str(e), "code": "LLM_UNAVAILABLE"})
        except RAGEngineError as e:
            yield _sse("error", {"error": str(e), "code": "RAG_ERROR"})
        except Exception as e:  # noqa: BLE001
            logger.exception("流式问答异常")
            yield _sse("error", {"error": str(e), "code": "INTERNAL"})
        finally:
            # 持久化助手回复 —— 单独开 session,避免与请求 db 冲突
            full_text = "".join(full_parts)
            if full_text:
                inner = SessionLocal()
                try:
                    inner.add(ChatMessage(
                        session_id=session_id,
                        role="assistant",
                        content=full_text,
                        sources_json=(
                            json.dumps(sources_payload, ensure_ascii=False)
                            if sources_payload else None
                        ),
                    ))
                    inner.commit()
                except Exception:
                    logger.exception("持久化助手回复失败")
                finally:
                    inner.close()

            yield b"data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # 关闭 Nginx 缓冲,SSE 必加
            "Connection": "keep-alive",
        },
    )


# =============================================================================
# 健康检查
# =============================================================================

@app.get("/api/health")
def health():
    return {"status": "ok", "rag_ready": rag_engine is not None}


# =============================================================================
# 前端静态资源挂载 (生产 / 打包模式)
# 必须放在所有 /api/* 路由 *之后*,否则 StaticFiles 会拦截掉 API 路径
# =============================================================================

_FRONTEND_DIST = _resolve_frontend_dist()
if _FRONTEND_DIST is not None:
    logger.info("挂载前端静态资源 -> %s", _FRONTEND_DIST)
    # html=True 让 / 自动 fallback 到 index.html,支持 Vue Router 的 history 模式
    app.mount(
        "/",
        StaticFiles(directory=str(_FRONTEND_DIST), html=True),
        name="frontend",
    )
else:
    logger.info("未找到前端 dist 目录,只提供 API。前端请用 vite dev 单独启动")


if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    # 开发模式可通过环境变量 RELOAD=1 启用热重载;打包/部署默认关闭
    use_reload = os.getenv("RELOAD", "0") == "1"

    # 启动后稍延迟自动打开浏览器 —— 仅在「单文件运行 / 打包」模式下,
    # 避免 reload 模式下 watchdog 子进程也触发一次打开
    if not use_reload and os.getenv("NO_BROWSER", "0") != "1":
        def _open_browser():
            url = f"http://localhost:{os.getenv('PORT', '8000')}/"
            try:
                webbrowser.open(url)
            except Exception:  # noqa: BLE001
                logger.warning("无法自动打开浏览器,请手动访问 %s", url)

        threading.Timer(1.8, _open_browser).start()

    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=use_reload,
    )
