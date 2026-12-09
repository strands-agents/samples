FROM python:3.12-slim

ENV HOST=0.0.0.0 \
    PORT=8000 \
    STRANDS_IMPLEMENTATION=harness \
    MODEL_PROVIDER=bedrock \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --create-home workshop && chown -R workshop:workshop /app
USER workshop

EXPOSE 8000 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; port = os.environ.get('PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2)"

CMD ["python", "server.py"]
