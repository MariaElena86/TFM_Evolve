FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
COPY pyproject.toml README.md LICENSE requirements.txt ./
COPY src/ src/
COPY app/ app/

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install -r requirements.txt \
    && /opt/venv/bin/pip install --no-deps .

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
COPY app/ app/
COPY config/ config/
COPY scripts/ scripts/
COPY data/ data/

RUN useradd --create-home --shell /bin/bash app \
    && mkdir -p /app/data/bronze /app/data/silver /app/data/gold /app/data/processed \
    && chown -R app:app /app
USER app

EXPOSE 8000 8501 8888
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=3)"

CMD ["uvicorn", "app.api_fastapi:app", "--host", "0.0.0.0", "--port", "8000"]
