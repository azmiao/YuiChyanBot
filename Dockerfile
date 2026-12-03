FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never \
    YUICHYAN_CONFIG_DIR=/data/config

RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 libgl1 libglib2.0-0 tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir uv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project \
    && .venv/bin/python -m playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*

COPY yuiChyan ./yuiChyan
COPY runYuiChyan.py ./runYuiChyan.py

EXPOSE 2333
CMD ["/app/.venv/bin/python", "/app/runYuiChyan.py"]
