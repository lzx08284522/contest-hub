FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PLAYWRIGHT_BROWSERS_PATH=/opt/browsers \
    CONTEST_PUBLIC=1 CONTEST_BIND=0.0.0.0 AI_PROVIDER=mock AI_CACHE_ENABLED=false
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    python -m playwright install --with-deps chromium && \
    apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk && \
    rm -rf /var/lib/apt/lists/* && useradd -m hub && chown hub:hub /app
COPY --chown=hub:hub . .
USER hub
EXPOSE 5000
CMD ["python", "serve.py"]
