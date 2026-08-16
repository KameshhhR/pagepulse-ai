FROM python:3.12-slim

WORKDIR /app

# System deps for psycopg2 / bcrypt build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# --workers 4 for basic vertical scaling in a single container; front this
# with multiple container replicas behind a load balancer for horizontal scaling.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
