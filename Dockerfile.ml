FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-ml.txt .
RUN pip install -r requirements-ml.txt

COPY backend/app/__init__.py ./backend/app/__init__.py
COPY backend/app/schemas/ ./backend/app/schemas/
COPY ml/ ./ml/
COPY services/ ./services/

EXPOSE 8001
CMD ["uvicorn", "services.ml_service.main:app", "--host", "0.0.0.0", "--port", "8001"]
