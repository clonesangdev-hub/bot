#!/bin/bash
set -u
cd "$(dirname "$0")" || exit 1

export PYTHONUNBUFFERED=1
export PYTHONIOENCODING=utf-8
export TZ="${TZ:-Asia/Ho_Chi_Minh}"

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

CHILD_PID=""
STOPPING=0

_forward_signal() {
    STOPPING=1
    echo "[watchdog] Nhan tin hieu dung, dang tat bot..."
    if [ -n "$CHILD_PID" ] && kill -0 "$CHILD_PID" 2>/dev/null; then
        kill -TERM "$CHILD_PID" 2>/dev/null || true
        wait "$CHILD_PID" 2>/dev/null || true
    fi
    exit 0
}

trap _forward_signal SIGTERM SIGINT

TRIES=0
while true; do
    START_TS=$(date +%s)
    "$PYTHON" -u main.py &
    CHILD_PID=$!
    wait "$CHILD_PID"
    CODE=$?
    CHILD_PID=""
    END_TS=$(date +%s)
    RUNTIME=$((END_TS - START_TS))

    if [ "$STOPPING" -eq 1 ] || [ "$CODE" -eq 0 ] || [ "$CODE" -eq 130 ] || [ "$CODE" -eq 143 ]; then
        echo "[watchdog] Bot dung chu dong (exit $CODE), ket thuc watchdog."
        break
    fi

    if [ "$RUNTIME" -ge 120 ]; then
        TRIES=0
    fi

    TRIES=$((TRIES + 1))
    SLEEP_S=$((TRIES * 3))
    [ "$SLEEP_S" -gt 60 ] && SLEEP_S=60
    echo "[watchdog] Bot crash (exit $CODE, uptime ${RUNTIME}s), tu restart sau ${SLEEP_S}s... (lan $TRIES)"
    sleep "$SLEEP_S"
done
