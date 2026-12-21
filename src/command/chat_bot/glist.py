from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def glistCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["game"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "game", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"glist command error: {e}")
dependencies = {
    "name":        "glist",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh trong mục game (dạng text, gõ 'glist 2' để sang trang)",
    "main":        glistCommand,
}