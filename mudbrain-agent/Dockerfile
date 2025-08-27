FROM python:3.11-slim

WORKDIR /app

# Copy shared library
COPY mudbrain-shared/ /app/mudbrain-shared/

# Copy agent service
COPY mudbrain-agent/requirements.txt .
RUN pip install -r requirements.txt

COPY mudbrain-agent/ .

EXPOSE 8002

CMD ["python", "main.py"]
