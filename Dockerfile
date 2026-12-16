# ==================== // STAGE 1 // =====================
# ========= // DEPENDENCY BUILDER // =========

FROM python:3.14-slim AS builder

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src

ENV UV_PROJECT_ENVIRONMENT=/opt/venv
RUN uv sync --frozen --no-dev

# =============== // STAGE 2 // ===============
# ============ // CLI RUNTIME // ===============

FROM python:3.14-slim AS runtime

LABEL logs.app="state-of-dams"

WORKDIR /app

ARG SUPERCRONIC_VERSION=v0.2.29
ARG TARGETARCH
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && curl -fsSL -o /usr/local/bin/supercronic \
       "https://github.com/aptible/supercronic/releases/download/${SUPERCRONIC_VERSION}/supercronic-linux-${TARGETARCH}" \
    && chmod +x /usr/local/bin/supercronic \
    && apt-get purge -y curl && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /opt/venv /opt/venv

COPY . .

ENV PATH="/opt/venv/bin:$PATH"
ENV TZ=Africa/Johannesburg

RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

CMD ["supercronic", "-json", "-passthrough-logs", "/app/config/crontab"]
