from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def warCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["war"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "war", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"war command error: {e}")
dependencies = {
    "name":        "war",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh war (dạng text, gõ 'war 2' để sang trang)",
    "main":        warCommand,
}