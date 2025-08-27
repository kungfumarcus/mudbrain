FROM python:3.11-slim

WORKDIR /app

# Copy shared library
COPY mudbrain-shared/ /app/mudbrain-shared/

# Copy news service
COPY mudbrain-news/requirements.txt .
RUN pip install -r requirements.txt

COPY mudbrain-news/ .

EXPOSE 8003

CMD ["python", "main.py"]
