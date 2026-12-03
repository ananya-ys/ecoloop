FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt ./requirements.txt
COPY requirements-ml.txt ./requirements-ml.txt
RUN python -m pip install --no-cache-dir -r requirements-ml.txt

COPY app ./app
COPY scripts ./scripts
COPY tests ./tests
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini
RUN mkdir -p /app/uploads /app/model-cache

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
