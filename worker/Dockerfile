FROM redis:7-alpine AS redis-tools

FROM python:3.12-slim

WORKDIR /app

COPY --from=redis-tools /usr/local/bin/redis-cli-legacy /usr/local/bin/

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY workers.py .

ENV PYTHONUNBUFFERED=1

CMD ["python", "worker.py"]
