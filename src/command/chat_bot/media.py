from app.core.index import *
from src.command.chat_bot.menu_text import handle_text_menu
def mediaCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split() or ["media"]
        config = load_command_config(self.uid)
        handle_text_menu(self, "media", args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"media command error: {e}")
dependencies = {
    "name":        "media",
    "permission":  0,
    "cooldown":    3,
    "description": "Danh sách lệnh media (dạng text, gõ 'media 2' để sang trang)",
    "main":        mediaCommand,
}