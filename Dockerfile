# ============================================================
# Stage 1: Build - namesti Python pakete
# ============================================================
FROM python:3.11-slim AS builder

WORKDIR /build

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ============================================================
# Stage 2: Runtime - minimalna slika
# ============================================================
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# Sistemske odvisnosti za Tesseract OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-slv \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Kopiraj Python pakete iz build stage
COPY --from=builder /install /usr/local

# Non-root uporabnik
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /sbin/nologin appuser

# Delovni direktorij
WORKDIR /app

# Data direktorij z ustreznimi pravicami
RUN mkdir -p /app/data/scans && chown -R appuser:appuser /app/data

# Kopiraj aplikacijo
COPY --chown=appuser:appuser app/ ./app/

# Preklopi na non-root uporabnika
USER appuser

# Port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Zazeni z 4 workerji da en GPT-4o klic ne blokira vse
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
