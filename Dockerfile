FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    YUICHYAN_CONFIG_DIR=/data/config

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:0.11.19,source=/uv,target=/usr/local/bin/uv \
    UV_NO_CACHE=1 UV_PYTHON_DOWNLOADS=never uv sync --locked --no-dev --no-install-project --no-install-package opencv-python \
    && apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 tzdata \
    && .venv/bin/python -m playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*

COPY yuiChyan ./yuiChyan
COPY runYuiChyan.py ./runYuiChyan.py

EXPOSE 2333
CMD ["/app/.venv/bin/python", "/app/runYuiChyan.py"]
