from __future__ import annotations
import os
import json
import math
from api.util.Enum import MsgStyle
def _project_root() -> str:
    here = os.path.abspath(os.path.dirname(__file__))
    cur = here
    for _ in range(8):
        if os.path.exists(os.path.join(cur, "main.py")) or os.path.exists(os.path.join(cur, "start.sh")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.getcwd()
_ROOT = _project_root()
CHAT_BOT_DIR = os.path.join(_ROOT, "src", "command", "chat_bot")
CATEGORY_FOLDER_OVERRIDE = {
    "manager": os.path.join(_ROOT, "src", "command", "antimanager"),
}
OR_EXCLUDE_DIRS = {"cache", "__pycache__", "cliphot_tmp", "google_tmp", "truyen_tmp"}
OR_EXCLUDE_NAME_CONTAINS = ("tmp",)
TEXT_MAX_PER_PAGE = 15
EXCLUDE_SELF_NAMES = {
    "menu_text", "war", "media", "manager", "methods", "system",
    "or_cmd", "glist", "menu_categories",
}
_MENU_STYLE_FILE = "data/assets/cache/menu_style.json"
_DEFAULT_MENU_STYLE = "1"
def get_current_menu_style(uid) -> str:
    try:
        if os.path.exists(_MENU_STYLE_FILE):
            with open(_MENU_STYLE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get(str(uid), _DEFAULT_MENU_STYLE)
    except Exception:
        pass
    return _DEFAULT_MENU_STYLE
CATEGORY_TITLES = {
    "war": "War",
    "media": "Media",
    "game": "Game",
    "manager": "Manager",
    "methods": "Methods",
    "system": "System",
    "or": "Or",
}
def _scan_folder_names(dir_path: str) -> list[str]:
    if not os.path.isdir(dir_path):
        return []
    names = []
    for fname in sorted(os.listdir(dir_path)):
        if fname.lower().endswith(".py") and not fname.startswith("__"):
            names.append(fname[:-3])
    return names
def _list_chat_bot_subfolders() -> list[str]:
    if not os.path.isdir(CHAT_BOT_DIR):
        return []
    out = []
    for name in os.listdir(CHAT_BOT_DIR):
        if not os.path.isdir(os.path.join(CHAT_BOT_DIR, name)):
            continue
        if name.startswith("__"):
            continue
        low = name.lower()
        if low in OR_EXCLUDE_DIRS or any(pat in low for pat in OR_EXCLUDE_NAME_CONTAINS):
            continue
        out.append(name)
    return sorted(out)
def _resolve_dir_case_insensitive(parent: str, name: str) -> str:
    if os.path.isdir(parent):
        for entry in os.listdir(parent):
            if entry.lower() == name.lower() and os.path.isdir(os.path.join(parent, entry)):
                return os.path.join(parent, entry)
    return os.path.join(parent, name)
def _category_dir(category: str) -> str:
    if category in CATEGORY_FOLDER_OVERRIDE:
        return CATEGORY_FOLDER_OVERRIDE[category]
    return _resolve_dir_case_insensitive(CHAT_BOT_DIR, category)
def _scan_loose_files_in_chat_bot_root() -> list[str]:
    if not os.path.isdir(CHAT_BOT_DIR):
        return []
    names = []
    for fname in os.listdir(CHAT_BOT_DIR):
        full = os.path.join(CHAT_BOT_DIR, fname)
        if os.path.isfile(full) and fname.lower().endswith(".py") and not fname.startswith("__"):
            name = fname[:-3]
            if name.lower() in EXCLUDE_SELF_NAMES:
                continue
            names.append(name)
    return names
def get_category_names(category: str, config: dict) -> list[str]:
    category = category.lower()
    if category == "or":
        names = set(_scan_loose_files_in_chat_bot_root())
        for sub in _list_chat_bot_subfolders():
            names.update(_scan_folder_names(os.path.join(CHAT_BOT_DIR, sub)))
        for abs_path in CATEGORY_FOLDER_OVERRIDE.values():
            names.update(_scan_folder_names(abs_path))
        return sorted(names)
    return _scan_folder_names(_category_dir(category))
def _parse_page_arg(args: list[str]) -> int:
    if len(args) >= 2 and args[1].isdigit():
        return max(1, int(args[1]))
    return 1
def build_text_menu(category: str, names: list[str], page: int) -> tuple[str, int]:
    total_page = max(1, math.ceil(len(names) / TEXT_MAX_PER_PAGE))
    page = max(1, min(page, total_page))
    chunk = names[(page - 1) * TEXT_MAX_PER_PAGE: page * TEXT_MAX_PER_PAGE]
    title = CATEGORY_TITLES.get(category, category.capitalize())
    lines = [f"     {title}", f"<<page {page}>>"]
    lines.extend(chunk if chunk else ["(chưa có lệnh nào)"])
    return "\n".join(lines), total_page
def handle_text_menu(self, category: str, args: list[str], config: dict, data, threadId, type):
    page = _parse_page_arg(args)
    names = get_category_names(category, config)
    text, total_page = build_text_menu(category, names, page)
    self.replyMessageStyle(
        text, data, threadId, type,
        color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
    )