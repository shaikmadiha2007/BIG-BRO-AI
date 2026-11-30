# Runs API + frontend together on port 3000. Build context = project root.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY backend /app/backend
COPY frontend /app/frontend
RUN mkdir -p /data
ENV PORT=3000 DB_PATH=/data/bigbro.db
EXPOSE 3000
WORKDIR /app/backend
CMD ["python", "-m", "app.main"]
