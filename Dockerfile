FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    YUICHYAN_CONFIG_DIR=/data/config

WORKDIR /app
COPY pyproject.toml uv.lock ./
# Debian 12 的 Chromium 运行库；无头截图不需要 Playwright 通用工具组中的 Xvfb。
RUN --mount=type=bind,from=ghcr.io/astral-sh/uv:0.11.19,source=/uv,target=/usr/local/bin/uv \
    UV_NO_CACHE=1 UV_PYTHON_DOWNLOADS=never uv sync --locked --no-dev --no-install-project --no-install-package opencv-python \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        fonts-liberation fonts-noto-color-emoji fonts-wqy-zenhei \
        libasound2 libatk-bridge2.0-0 libatk1.0-0 libatomic1 libatspi2.0-0 \
        libcairo2 libcups2 libdbus-1-3 libdrm2 libfontconfig1 libfreetype6 libgbm1 \
        libglib2.0-0 libnspr4 libnss3 libpango-1.0-0 libwayland-client0 \
        libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 tzdata \
    && .venv/bin/python -m playwright install --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*

COPY yuiChyan ./yuiChyan
COPY runYuiChyan.py ./runYuiChyan.py

EXPOSE 2333
CMD ["/app/.venv/bin/python", "/app/runYuiChyan.py"]
