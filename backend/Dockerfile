FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app
RUN mkdir -p /app/.data

EXPOSE 8000
CMD ["bash", "-lc", "python scripts/seed_demo_data.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
