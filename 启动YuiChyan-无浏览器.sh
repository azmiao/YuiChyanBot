#!/usr/bin/env bash
set -euo pipefail
export YUICHYAN_NO_BROWSER=1
exec "$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/启动YuiChyan.sh" "$@"
