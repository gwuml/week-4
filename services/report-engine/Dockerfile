FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends jq && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services/report-engine /app/services/report-engine
ENV PYTHONPATH=/app/services/report-engine
EXPOSE 8000
CMD ["python", "-m", "http.server", "8000"]
