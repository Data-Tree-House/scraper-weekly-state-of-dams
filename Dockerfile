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

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv

COPY . .

ENV PATH="/opt/venv/bin:$PATH"

RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["scraper", "-v", "hello", "Johan"]
