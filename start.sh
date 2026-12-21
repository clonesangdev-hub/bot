#!/bin/bash
set -u
cd "$(dirname "$0")" || exit 1

export PYTHONUNBUFFERED=1
export PYTHONIOENCODING=utf-8
export TZ="${TZ:-Asia/Ho_Chi_Minh}"
export PORT="${PORT:-8080}"

if [ -f ".venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source ".venv/bin/activate"
elif [ -f "venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "venv/bin/activate"
fi

if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
else
    echo "[ERROR] Khong tim thay python3 hoac python."
    exit 1
fi

echo "Starting zBot (Unified WebSocket Gateway on port $PORT) with $PYTHON ($($PYTHON --version 2>&1))"

if [ -f "requirements.txt" ]; then
    if ! "$PYTHON" -c "import aiohttp, PIL, httpx, websocket, Crypto, attr, requests, bs4, dotenv, yt_dlp, filetype, emoji, munch, qrcode, psutil, pygments, imageio_ffmpeg" >/dev/null 2>&1; then
        echo "[INFO] Phat hien thieu thu vien, dang cai dat requirements.txt..."
        "$PYTHON" -m pip install --no-cache-dir -r requirements.txt || exit 1
    fi
fi

if [ "${USE_WATCHDOG:-0}" = "1" ] || [ "${1:-}" = "--watchdog" ]; then
    exec bash ./watchdog.sh
fi

exec "$PYTHON" -u main.py "$@"
