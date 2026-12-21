from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def methodsCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["methods"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "methods", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"methods command error: {e}")
dependencies = {
    "name":        "methods",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh methods (dạng text, gõ 'methods 2' để sang trang)",
    "main":        methodsCommand,
}