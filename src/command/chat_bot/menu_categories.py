from app.core.index import *
import re
from src.command.chat_bot.menu_text import handle_text_menu, CATEGORY_TITLES, get_current_menu_style
VALID_CATEGORIES = set(CATEGORY_TITLES.keys())
GUARDED_CATEGORIES = {"game"}
_LEADING_SYMBOL_RE = re.compile(r"^[^0-9a-zA-ZÀ-ỹ]+")
def categoryCommand(self, message, data, userId, threadId, type):
    try:
        msg_text = (message.text if hasattr(message, "text") else str(message)).strip()
        args = msg_text.split()
        first = _LEADING_SYMBOL_RE.sub("", args[0]).lower() if args else "war"
        category = first if first in VALID_CATEGORIES else "war"
        if category in GUARDED_CATEGORIES and get_current_menu_style(self.uid) != "2":
            return
        config = load_command_config(self.uid)
        handle_text_menu(self, category, args, config, data, threadId, type)
    except Exception as e:
        logger.errorw(f"menu_categories error: {e}")
dependencies = {
    "name":        "war",
    "alias":       ["media", "game", "manager", "methods", "system", "or"],
    "permission":  0,
    "cooldown":    3,
    "description": "Xem danh sách lệnh theo mục (dạng text, có phân trang: war 2)",
    "main":        categoryCommand,
}