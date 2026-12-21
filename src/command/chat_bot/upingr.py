from app.core.index import *
def handle_upingr(this, message, data, userId, threadId, type):
    try:
        this.setPinnedConversations(pinned=False, threadId=str(threadId), type=type)
        this.sendMSuccess("Unpinned conversation!", userId, threadId, type, data=data)
    except Exception as e:
        this.sendMFailed(f"Error: {e}", userId, threadId, type, data=data)
dependencies = {
    "name": "upingr",
    "permission": 4,
    "cooldown": 3,
    "description": "Unpin conversation",
    "main": handle_upingr,
}