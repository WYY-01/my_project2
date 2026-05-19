"""
RAG 引擎 —— 基于 ChromaDB metadata filter 的多用户逻辑隔离。

关键设计:
- 所有用户共享一个 Chroma collection,通过 metadata 中的 `user_id` 字段做逻辑隔离;
- Embedding 与 LLM 均强制运行于 CPU,适配低显存环境;
- LLM 推理走 DeepSeek (OpenAI 兼容) 或本地 Ollama 双模式,流式输出 + 末尾追加来源。
"""

from __future__ import annotations

# 必须在任何深度学习库 import 之前禁用 GPU,避免 torch / transformers 触发 CUDA 初始化
import os
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import json
import logging
import threading
from pathlib import Path
from typing import Generator, Iterable, List, Optional

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Embedding / 向量库
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# 文档加载器
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
)

# LLM 客户端 —— 软依赖,缺失时降级到另一种模式
from langchain_openai import ChatOpenAI

try:
    from langchain_ollama import ChatOllama
except ImportError:  # pragma: no cover
    ChatOllama = None  # type: ignore[assignment]


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

DEFAULT_EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"
DEFAULT_COLLECTION_NAME = "multi_user_knowledge_base"
DEFAULT_PERSIST_DIR = Path(__file__).parent / "data" / "chroma_db"

RAG_PROMPT_TEMPLATE = """你是一个专业的知识库分析助手,正在基于用户私人档案中的文档回答问题。

回答原则:
1. 【参考资料】可能包含来自多份文档的零散片段(简历、报告、文章等),你需要 **主动综合、归纳、提炼**,而不是简单复述。
2. 当用户问"有什么技能 / 经历 / 观点 / 信息"时,即使文档没有显式"技能清单"这样的标题,也要从工作经历、项目描述、课程描述、引用工具/技术名词中 **提炼归纳** 出答案;不要因为没看到完美匹配的标题就拒绝。
3. 仅当资料 **完全不涉及** 提问主题时,才说明"参考资料中未涵盖此话题",并简要说明文档主要在讲什么,帮用户判断是否需要补充资料。
4. 资料中可能混有中英文,正确解读后用用户提问的语言作答。
5. 回答要 **结构化**:适当使用分类小标题、要点列表、加粗关键术语,提升可读性。
6. 回答末尾可附一句"以上信息来自:档案 X、档案 Y",但 **不要** 编造引用编号。

【参考资料】
{context}

【用户问题】
{question}

【你的回答】
"""

SOURCES_DELIMITER = "[SOURCES]"


# ---------------------------------------------------------------------------
# 异常
# ---------------------------------------------------------------------------

class RAGEngineError(Exception):
    """RAG 引擎相关异常基类。"""


class UnsupportedFileTypeError(RAGEngineError):
    """不支持的文档格式。"""


class LLMNotAvailableError(RAGEngineError):
    """LLM 模式不可用 (未配置 key / 未安装依赖)。"""


# ---------------------------------------------------------------------------
# 主类
# ---------------------------------------------------------------------------

class RAGEngine:
    """多用户隔离的 RAG 引擎。

    Parameters
    ----------
    persist_dir : str | Path | None
        ChromaDB 持久化目录,默认 ``backend/data/chroma_db``。
    collection_name : str
        Chroma collection 名称,所有用户共享。
    embedding_model : str
        HuggingFace 模型名,默认 ``BAAI/bge-small-zh-v1.5``。
    chunk_size : int
        切片字符数。
    chunk_overlap : int
        相邻切片重叠字符数。
    """

    # 加载/写入向量库时的进程内锁,避免并发上传/删除引发 Chroma 文件竞争
    _store_lock = threading.Lock()

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        collection_name: str = DEFAULT_COLLECTION_NAME,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
        chunk_size: int = 800,
        chunk_overlap: int = 150,
    ) -> None:
        self.persist_dir = Path(persist_dir) if persist_dir else DEFAULT_PERSIST_DIR
        self.persist_dir.mkdir(parents=True, exist_ok=True)

        self.collection_name = collection_name

        logger.info("加载本地 Embedding 模型: %s (device=cpu)", embedding_model)
        # BGE 系列推荐开启 normalize_embeddings,余弦相似度更稳定
        self.embeddings = HuggingFaceEmbeddings(
            model_name=embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        logger.info("初始化 Chroma 向量库 -> %s", self.persist_dir)
        self.vector_store = Chroma(
            collection_name=self.collection_name,
            embedding_function=self.embeddings,
            persist_directory=str(self.persist_dir),
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", "。", "!", "?", ".", "!", "?", ";", ";", " ", ""],
            length_function=len,
        )

    # ------------------------------------------------------------------
    # 文档加载与入库
    # ------------------------------------------------------------------

    @staticmethod
    def _load_documents(file_path: Path) -> List[Document]:
        """根据文件扩展名选择 loader。"""
        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            return PyPDFLoader(str(file_path)).load()
        if suffix in {".docx", ".doc"}:
            return Docx2txtLoader(str(file_path)).load()
        if suffix in {".md", ".markdown"}:
            return UnstructuredMarkdownLoader(str(file_path)).load()
        if suffix in {".txt", ".log"}:
            return TextLoader(str(file_path), encoding="utf-8", autodetect_encoding=True).load()
        raise UnsupportedFileTypeError(f"不支持的文件类型: {suffix}")

    def process_and_store(
        self,
        file_path: str | Path,
        filename: str,
        user_id: str,
    ) -> int:
        """解析文档 -> 切片 -> 注入 metadata -> 写入向量库。

        Returns
        -------
        int
            写入的切片数量。
        """
        if not user_id:
            raise ValueError("user_id 不能为空")
        if not filename:
            raise ValueError("filename 不能为空")

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        logger.info("[user=%s] 解析文档: %s", user_id, filename)
        raw_docs = self._load_documents(path)
        if not raw_docs:
            raise RAGEngineError(f"文档为空或解析失败: {filename}")

        chunks = self.text_splitter.split_documents(raw_docs)
        if not chunks:
            raise RAGEngineError(f"文档切片结果为空: {filename}")

        # 关键:为每个切片注入 user_id + source,后续检索/删除据此过滤
        for chunk in chunks:
            chunk.metadata = {
                **(chunk.metadata or {}),
                "source": filename,
                "user_id": user_id,
            }

        with self._store_lock:
            self.vector_store.add_documents(chunks)

        logger.info(
            "[user=%s] 入库完成: %s, 切片数=%d", user_id, filename, len(chunks)
        )
        return len(chunks)

    # ------------------------------------------------------------------
    # 检索 + 流式问答
    # ------------------------------------------------------------------

    @staticmethod
    def _build_llm(mode: str):
        """根据 mode 构建流式 LLM 客户端。"""
        mode = (mode or "deepseek").lower()

        if mode == "deepseek":
            api_key = os.getenv("DEEPSEEK_API_KEY") or os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise LLMNotAvailableError(
                    "未检测到 DEEPSEEK_API_KEY,请在环境变量或 .env 中配置"
                )
            base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
            model_name = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
            return ChatOpenAI(
                model=model_name,
                api_key=api_key,
                base_url=base_url,
                temperature=0.3,
                streaming=True,
                timeout=60,
            )

        if mode == "ollama":
            if ChatOllama is None:
                raise LLMNotAvailableError(
                    "langchain-ollama 未安装,请先 `pip install langchain-ollama`"
                )
            model_name = os.getenv("OLLAMA_MODEL", "qwen2:7b")
            base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            return ChatOllama(
                model=model_name,
                base_url=base_url,
                temperature=0.3,
            )

        raise LLMNotAvailableError(f"未知 LLM 模式: {mode}")

    @staticmethod
    def _format_context(docs: Iterable[Document]) -> str:
        """把检索到的切片拼成 prompt 上下文。"""
        blocks: List[str] = []
        for idx, doc in enumerate(docs, start=1):
            source = doc.metadata.get("source", "未知来源")
            blocks.append(f"[片段 {idx} | 来源: {source}]\n{doc.page_content.strip()}")
        return "\n\n".join(blocks) if blocks else "(无)"

    @staticmethod
    def _extract_sources(docs: Iterable[Document]) -> List[dict]:
        """去重提取来源信息,用于流末尾下发给前端。"""
        seen: dict[str, dict] = {}
        for doc in docs:
            src = doc.metadata.get("source", "未知来源")
            snippet = doc.page_content.strip().replace("\n", " ")
            if src not in seen:
                seen[src] = {
                    "source": src,
                    "snippet": snippet[:160] + ("…" if len(snippet) > 160 else ""),
                }
        return list(seen.values())

    def ask_stream(
        self,
        query: str,
        user_id: str,
        mode: str = "deepseek",
        top_k: int = 8,
    ) -> Generator[str, None, None]:
        """对单个用户的知识库做流式问答。

        Yields
        ------
        str
            正常情况下逐字 yield LLM 输出;
            流末尾追加一个特殊行: ``\\n\\ndata: [SOURCES] {json}\\n\\n``,
            前端按此分隔符提取参考文献。
        """
        if not query or not query.strip():
            raise ValueError("query 不能为空")
        if not user_id:
            raise ValueError("user_id 不能为空")

        # 1) 带 user_id 过滤的 MMR retriever
        #    MMR (Maximal Marginal Relevance) 在保证相关性的同时提高多样性,
        #    避免同一段落附近的多个 chunk 占满 top_k 把更有信息的远端片段挤掉
        retriever = self.vector_store.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": top_k,
                "fetch_k": top_k * 4,   # 先取 32 个候选,再 MMR 重排到 8
                "lambda_mult": 0.55,    # 0=最大多样 1=最大相关,折中
                "filter": {"user_id": user_id},
            },
        )

        # 2) 检索 (一次性拿到 docs,后面 LLM 流式生成时复用 sources)
        try:
            retrieved_docs: List[Document] = retriever.invoke(query)
        except Exception as exc:  # noqa: BLE001
            logger.exception("[user=%s] 检索失败", user_id)
            raise RAGEngineError(f"向量检索失败: {exc}") from exc

        context_text = self._format_context(retrieved_docs)
        sources_payload = self._extract_sources(retrieved_docs)

        # 3) 组装 prompt
        prompt = ChatPromptTemplate.from_template(RAG_PROMPT_TEMPLATE)
        messages = prompt.format_messages(context=context_text, question=query)

        # 4) 构建 LLM
        llm = self._build_llm(mode)

        # 5) 流式吐字
        logger.info(
            "[user=%s] 开始流式生成: mode=%s, 命中切片=%d",
            user_id, mode, len(retrieved_docs),
        )
        try:
            for chunk in llm.stream(messages):
                # ChatOpenAI / ChatOllama 流式返回 AIMessageChunk,取 content
                content = getattr(chunk, "content", None)
                if content:
                    yield content
        except Exception as exc:  # noqa: BLE001
            logger.exception("[user=%s] LLM 流式调用失败", user_id)
            yield f"\n\n[ERROR] LLM 调用失败: {exc}"
            return

        # 6) 流末尾下发来源
        sources_line = (
            f"\n\ndata: {SOURCES_DELIMITER} "
            f"{json.dumps({'sources': sources_payload}, ensure_ascii=False)}\n\n"
        )
        yield sources_line

    # ------------------------------------------------------------------
    # 删除
    # ------------------------------------------------------------------

    def delete_user_document(self, filename: str, user_id: str) -> int:
        """精准删除指定用户的指定文件向量。

        Returns
        -------
        int
            被删除的向量数量 (尽力而为,若 Chroma 不返回则为 -1)。
        """
        if not user_id:
            raise ValueError("user_id 不能为空")
        if not filename:
            raise ValueError("filename 不能为空")

        where_clause = {
            "$and": [
                {"user_id": user_id},
                {"source": filename},
            ]
        }

        with self._store_lock:
            # 先查一下,方便日志记录命中数
            try:
                hit = self.vector_store.get(where=where_clause)
                hit_ids: List[str] = hit.get("ids", []) if isinstance(hit, dict) else []
            except Exception:  # noqa: BLE001
                hit_ids = []

            try:
                # langchain-chroma 的 delete 接受 ids 或直接传 where 给底层 collection
                if hit_ids:
                    self.vector_store.delete(ids=hit_ids)
                else:
                    # 兜底:直接调底层 collection
                    self.vector_store._collection.delete(where=where_clause)  # noqa: SLF001
            except Exception as exc:  # noqa: BLE001
                logger.exception(
                    "[user=%s] 删除文档失败: %s", user_id, filename
                )
                raise RAGEngineError(f"删除文档失败: {exc}") from exc

        deleted = len(hit_ids) if hit_ids else -1
        logger.info(
            "[user=%s] 已删除文档向量: %s, 数量=%s",
            user_id, filename, deleted,
        )
        return deleted

    # ------------------------------------------------------------------
    # 辅助
    # ------------------------------------------------------------------

    def list_user_documents(self, user_id: str) -> List[str]:
        """列出用户已上传的所有文档名 (去重)。"""
        if not user_id:
            raise ValueError("user_id 不能为空")
        try:
            data = self.vector_store.get(where={"user_id": user_id})
            metadatas = data.get("metadatas", []) if isinstance(data, dict) else []
        except Exception:  # noqa: BLE001
            logger.exception("[user=%s] 列出文档失败", user_id)
            return []
        return sorted({m.get("source") for m in metadatas if m and m.get("source")})
