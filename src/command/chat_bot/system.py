from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def systemCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["system"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "system", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"system command error: {e}")
dependencies = {
    "name":        "system",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh system (dạng text, gõ 'system 2' để sang trang)",
    "main":        systemCommand,
}