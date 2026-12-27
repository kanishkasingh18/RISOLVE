# Multi-stage Docker build for RISOLVE
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app

# Install dependencies
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

# Copy backend application and scripts
COPY backend ./backend
COPY scripts ./scripts
COPY risolve.db ./risolve.db

# Copy built frontend assets
COPY --from=frontend-builder /app/frontend/dist ./frontend/dist

# Expose port
EXPOSE 8000

ENV PYTHONPATH=/app/backend
ENV RISOLVE_ENV=production
ENV RISOLVE_AUTH_MODE=production
ENV DATABASE_URL=sqlite:////app/risolve.db
ENV LOG_LEVEL=INFO

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
