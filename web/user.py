"""Unified WebSocket Gateway adapter (replaces legacy Flask User server)."""
import os
import time
from app.ws import ws_hub, start_ws_gateway


def start_user(port=None):
    target_port = int(port or os.environ.get("PORT", os.environ.get("WS_PORT", "8080")))
    return start_ws_gateway(host="0.0.0.0", port=target_port)


if __name__ == "__main__":
    start_user()
    while True:
        time.sleep(1)
