# ---------- Backend image ----------
FROM python:3.9-slim AS backend

# System deps (git, build tools if needed)
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy and install Python dependencies
# If your requirements.txt is in backend/, change the COPY path accordingly
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ ./backend/

# Make sure the SapBERT model directory exists (will be mounted as a volume)
RUN mkdir -p backend/var/models/sapbert_model

# Environment variables (override in docker-compose or at runtime)
ENV API_TOKEN=""
ENV API_URL=""
ENV PYTHONUNBUFFERED=1

WORKDIR /app/backend

# Expose Django dev server port
EXPOSE 8000

# Run Django development server
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]


# ---------- Frontend image ----------
FROM node:20-alpine AS frontend

WORKDIR /app

# Install frontend dependencies
COPY frontend/package*.json ./
RUN npm install

# Copy Angular app
COPY frontend/ .

# Expose Angular dev server port
EXPOSE 4200

# Run Angular dev server
# Adjust if your package.json uses a different script
CMD ["npm", "start", "--", "--host", "0.0.0.0", "--port", "4200"]
