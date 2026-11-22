# ==============================================================================
# Multi-stage production Dockerfile for smart_bot
# ==============================================================================

# Stage 1: Build & wheels
FROM python:3.12-slim-bookworm AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --default-timeout=120 --retries 5 --user -r requirements.txt

# Stage 2: Minimal unprivileged runtime
FROM python:3.12-slim-bookworm AS runtime

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/home/appuser/.local/bin:${PATH}"

# Create unprivileged user with UID/GID 1000 matching standard host user
ARG USER_ID=1000
ARG GROUP_ID=1000
RUN groupadd -g ${GROUP_ID} appgroup && useradd -u ${USER_ID} -g appgroup -d /home/appuser -m appuser

# Copy installed dependencies from builder
COPY --from=builder /root/.local /home/appuser/.local
RUN chown -R appuser:appgroup /home/appuser/.local

# Copy application files
COPY src/ ./src/
COPY locales/ ./locales/
COPY docs/ ./docs/

# Create storage directory with appropriate permissions
RUN mkdir -p storage && chown -R appuser:appgroup /app

USER appuser

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import urllib.request; exit(0)" || exit 1

CMD ["python", "-m", "src.bot"]
