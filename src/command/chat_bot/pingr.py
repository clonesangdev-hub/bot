from app.core.index import *
def handle_pingr(this, message, data, userId, threadId, type):
    try:
        this.setPinnedConversations(pinned=True, threadId=str(threadId), type=type)
        this.sendMSuccess("Pinned conversation!", userId, threadId, type, data=data)
    except Exception as e:
        this.sendMFailed(f"Error: {e}", userId, threadId, type, data=data)
dependencies = {
    "name": "pingr",
    "permission": 4,
    "cooldown": 3,
    "description": "Pin conversation",
    "main": handle_pingr,
}