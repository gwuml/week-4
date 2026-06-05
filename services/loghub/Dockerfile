FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends jq && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY services/loghub /app/services/loghub
ENV PYTHONPATH=/app/services/loghub
EXPOSE 8000
CMD ["python", "-m", "http.server", "8000"]
