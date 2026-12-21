from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def managerCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["manager"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "manager", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"manager command error: {e}")
dependencies = {
    "name":        "manager",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh manager (dạng text, gõ 'manager 2' để sang trang)",
    "main":        managerCommand,
}