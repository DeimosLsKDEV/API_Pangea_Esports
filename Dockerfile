FROM python:3.11-slim

WORKDIR /app

# Dependencias del sistema para psycopg2 y asyncpg
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev python3-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requeriments.txt .
RUN pip install --no-cache-dir -r requeriments.txt

COPY alembic.ini .
COPY alembic/ alembic/
COPY app/ app/

EXPOSE 4000

CMD ["uvicorn", "app.main:api_pangea_esports", "--host", "0.0.0.0", "--port", "4000"]
