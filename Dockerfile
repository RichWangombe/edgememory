FROM docker.io/library/python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    wget \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY edge_memory ./edge_memory
COPY tests ./tests
COPY pytest.ini ./
COPY README.md .

ENV APP_HOST=0.0.0.0 \
    APP_PORT=8000

EXPOSE 8000

CMD ["uvicorn", "edge_memory.main:app", "--host", "0.0.0.0", "--port", "8000"]
