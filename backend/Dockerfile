FROM python:3.10-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    CUDA_VISIBLE_DEVICES=-1 \
    HF_HOME=/app/data/hf_cache \
    TOKENIZERS_PARALLELISM=false

WORKDIR /app

# 系统依赖: pdf/docx 解析、unstructured 所需 libmagic、构建链
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libmagic1 \
        curl \
    && rm -rf /var/lib/apt/lists/*

# 先单独装 CPU 版 torch,避免被 requirements 拉到 GPU 版 (~2GB)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY . .

RUN mkdir -p /app/data/uploads /app/data/chroma_db /app/data/hf_cache

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=90s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/health || exit 1

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
