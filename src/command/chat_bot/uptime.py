import time
from app.core.index import *
def get_uptime(this):
    if not hasattr(this, "_uptime_start"):
        this._uptime_start = time.time()
    elapsed = time.time() - this._uptime_start
    days = int(elapsed // 86400)
    hours = int((elapsed % 86400) // 3600)
    minutes = int((elapsed % 3600) // 60)
    seconds = int(elapsed % 60)
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)
def handle_uptime(this, message, data, userId, threadId, type):
    bot_name = getattr(this, "bot", "Bot")
    this.sendMessage(Message(text=f"{bot_name} Uptime: {get_uptime(this)}"), threadId, type)
dependencies = {
    "name": "uptime",
    "permission": 0,
    "cooldown": 10,
    "description": "Check bot uptime",
    "main": handle_uptime,
}