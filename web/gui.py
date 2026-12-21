"""Unified WebSocket Gateway adapter (replaces legacy Flask GUI server)."""
import os
import time
from app.ws import ws_hub, start_ws_gateway


def set_runtime(mainclient, clientlist):
    ws_hub.set_runtime(mainclient=mainclient, clientlist=clientlist)


def start_gui(port=None, debug=False):
    target_port = int(port or os.environ.get("PORT", os.environ.get("WS_PORT", "8080")))
    return start_ws_gateway(host="0.0.0.0", port=target_port)


if __name__ == "__main__":
    start_gui()
    while True:
        time.sleep(1)
