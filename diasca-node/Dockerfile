FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY app app
RUN pip install --no-cache-dir . httpx==0.29.0
COPY alembic.ini .
COPY alembic alembic
COPY local local
COPY example example
USER 10001
EXPOSE 8000
CMD ["sh","-ec","python -m local.migrate && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
