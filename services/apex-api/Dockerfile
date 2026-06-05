FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends jq && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY services /app/services
ENV PYTHONPATH=/app/services/apex-api
CMD ["uvicorn", "apex_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
