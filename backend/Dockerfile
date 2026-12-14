FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MALLOC_ARENA_MAX=2

WORKDIR /app

# Install system dependencies required by Playwright Chromium, Pillow & C++ verification sandbox
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    g++ \
    libatomic1 \
    fonts-liberation \
    fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install .

# Install Headless Chromium + OS dependencies for Playwright PDF & 9:16 PNG rendering
RUN playwright install --with-deps chromium

COPY app ./app

EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
