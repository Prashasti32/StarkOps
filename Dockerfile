FROM python:3.11-slim AS api
WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM node:20-alpine AS web
WORKDIR /app
COPY frontend/package*.json ./
RUN npm install
COPY frontend .
CMD ["npm", "run", "dev", "--", "--host"]
