FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate seed data at build time
RUN python seed_data.py

EXPOSE 10001

CMD ["gunicorn", "--bind", "0.0.0.0:10001", "--workers", "1", "--timeout", "120", "app:app"]
