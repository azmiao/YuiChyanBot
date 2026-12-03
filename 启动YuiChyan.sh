#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3.13}"
VENV_DIR="${ROOT}/.venv-portable"
WHEELS_DIR="${ROOT}/wheels"
REQUIREMENTS_FILE="${ROOT}/requirements-portable.txt"
BUILD_ID_FILE="${ROOT}/portable-build-id.txt"
VENV_BUILD_ID_FILE="${VENV_DIR}/.build-id"

[[ -f "${BUILD_ID_FILE}" ]] || { echo "[错误] 缺少构建标识，请从 Linux 发布包中解压完整文件。" >&2; exit 1; }

if [[ ! -x "${VENV_DIR}/bin/python" || ! -f "${VENV_BUILD_ID_FILE}" || "$(<"${BUILD_ID_FILE}")" != "$(<"${VENV_BUILD_ID_FILE}")" ]]; then
    [[ -d "${WHEELS_DIR}" ]] || { echo "[错误] 未找到离线依赖目录：${WHEELS_DIR}" >&2; exit 1; }
    [[ -f "${REQUIREMENTS_FILE}" ]] || { echo "[错误] 未找到依赖清单：${REQUIREMENTS_FILE}" >&2; exit 1; }

    if ! command -v "${PYTHON}" >/dev/null || ! "${PYTHON}" -c 'import sys; raise SystemExit(sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 13))'; then
        echo "[错误] Linux 发布包需要 CPython 3.13；可用 PYTHON 指定解释器。" >&2
        exit 1
    fi

    echo "[1/3] 正在创建本地虚拟环境..."
    rm -rf "${VENV_DIR}"
    "${PYTHON}" -m venv "${VENV_DIR}"
    echo "[2/3] 正在离线安装 Python 依赖..."
    "${VENV_DIR}/bin/python" -m pip install --no-index --only-binary=:all: --find-links="${WHEELS_DIR}" -r "${REQUIREMENTS_FILE}"
    if [[ "${YUICHYAN_NO_BROWSER:-0}" != "1" ]]; then
        echo "[3/3] 正在联网安装 Playwright Chromium..."
        "${VENV_DIR}/bin/python" -m playwright install chromium
    else
        echo "[3/3] 无浏览器版，跳过 Playwright Chromium 安装"
    fi
    cp "${BUILD_ID_FILE}" "${VENV_BUILD_ID_FILE}"
fi

cd -- "${ROOT}"
exec "${VENV_DIR}/bin/python" "${ROOT}/runYuiChyan.py"
