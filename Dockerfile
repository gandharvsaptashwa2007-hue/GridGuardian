# GridGuardian Production & Replay Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency specifications
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir xgboost shap

# Copy application source code and configurations
COPY src/ ./src/
COPY apps/ ./apps/
COPY configs/ ./configs/
COPY contracts/ ./contracts/
COPY artifacts/ ./artifacts/
COPY data/processed/ ./data/processed/

# Install gridguardian package in editable mode
RUN pip install --no-cache-dir -e . --no-build-isolation

EXPOSE 8000

ENV GRIDGUARDIAN_ENV=production
ENV API_HOST=0.0.0.0
ENV API_PORT=8000

CMD ["python", "-m", "uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
