FROM python:3.11-slim

WORKDIR /app

# Copy shared library
COPY mudbrain-shared/ /app/mudbrain-shared/

# Copy manager service
COPY mudbrain-manager/requirements.txt .
RUN pip install -r requirements.txt

COPY mudbrain-manager/ .

EXPOSE 8001

CMD ["python", "main.py"]
