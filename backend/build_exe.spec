# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec — 把后端 + 前端 dist + bge 模型缓存打包成单一可执行目录。

使用前提:
  1. 已在 frontend 目录执行过 `npm run build`,生成 frontend/dist
  2. 已在 backend/.venv 中装好 requirements,且至少启动过一次后端
     (这样 ~/.cache/huggingface 里会有 bge 模型可一起打包,避免离线机器联网下载)

用法:
  cd backend
  .venv\\Scripts\\python.exe -m PyInstaller build_exe.spec --noconfirm

产物:
  backend/dist/DocExtractor/DocExtractor.exe   ← 双击即可启动 (附带必要 dll/pyd)
"""

from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_submodules,
    copy_metadata,
)

# ---------------------------------------------------------------------------
ROOT = Path(SPECPATH).resolve()                        # backend/
FRONTEND_DIST = ROOT.parent / "frontend" / "dist"
HF_CACHE = Path.home() / ".cache" / "huggingface" / "hub"
BGE_DIR = HF_CACHE / "models--BAAI--bge-small-zh-v1.5"

# ---------------------------------------------------------------------------
# datas: 额外打包到 _MEIPASS 的目录/文件
# ---------------------------------------------------------------------------
datas = []

if not FRONTEND_DIST.exists():
    raise SystemExit(
        f"❌ 找不到 {FRONTEND_DIST},请先在 frontend 目录执行 `npm run build`"
    )
datas.append((str(FRONTEND_DIST), "frontend_dist"))

# 把本地已下载好的 bge 模型缓存一并打入,部署机器即可离线启动
if BGE_DIR.exists():
    datas.append((str(BGE_DIR), "hf_cache/hub/models--BAAI--bge-small-zh-v1.5"))
    print(f"[spec] 已包含 bge 模型缓存: {BGE_DIR}")
else:
    print(f"[spec] ⚠️  本地无 bge 模型缓存,打包后首次启动需联网下载")

# 第三方包的 metadata —— 不少库通过 importlib.metadata 读版本/entry_points
for pkg in [
    "tqdm", "regex", "requests", "packaging", "filelock", "numpy",
    "tokenizers", "huggingface-hub", "safetensors",
    "transformers", "sentence-transformers",
    "fastapi", "starlette", "uvicorn", "pydantic", "click", "anyio",
    "chromadb", "langchain", "langchain-core", "langchain-community",
    "langchain-chroma", "langchain-huggingface", "langchain-openai",
    "langchain-text-splitters", "langchain-ollama", "openai",
    "bcrypt", "pyjwt", "python-multipart", "SQLAlchemy",
]:
    try:
        datas += copy_metadata(pkg)
    except Exception as e:
        print(f"[spec] copy_metadata({pkg}) 失败: {e}")

# 第三方包随包的资源文件
for pkg in [
    "chromadb", "langchain", "langchain_core", "langchain_community",
    "sentence_transformers", "transformers", "tiktoken",
]:
    try:
        datas += collect_data_files(pkg)
    except Exception:
        pass

# ---------------------------------------------------------------------------
# hiddenimports: PyInstaller 静态分析抓不到的动态 import
# ---------------------------------------------------------------------------
hiddenimports = []
for pkg in [
    "chromadb", "langchain", "langchain_core", "langchain_community",
    "langchain_chroma", "langchain_huggingface", "langchain_openai",
    "langchain_text_splitters", "langchain_ollama",
    "sentence_transformers", "transformers",
    "pypdf", "docx2txt", "unstructured", "markdown",
    "sqlalchemy.dialects.sqlite", "aiosqlite",
]:
    try:
        hiddenimports += collect_submodules(pkg)
    except Exception:
        pass

hiddenimports += [
    "tiktoken_ext",
    "tiktoken_ext.openai_public",
    "pkg_resources",
    "encodings", "encodings.idna",
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
]

# ---------------------------------------------------------------------------
# PyInstaller 标准块
# ---------------------------------------------------------------------------
a = Analysis(
    ['main.py'],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'matplotlib', 'PIL', 'IPython', 'pytest',
        'notebook', 'jupyter', 'sphinx',
    ],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='DocExtractor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,                # UPX 对 torch.dll 这种大库容易出问题,关掉
    console=True,             # 保留控制台,看启动日志方便排错
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='DocExtractor',
)
