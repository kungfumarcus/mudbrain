FROM python:3.11-slim

WORKDIR /app
ENV PYTHONPATH=/app

COPY lib/mudbrain_mud /app/mudbrain_mud
COPY agent-host/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY agent-host/ .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
