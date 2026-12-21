from api.util.Enum import PermissionLevel
from src.services.utils.jsonio import read_settings, write_settings
MIN_SIZE = 2
MAX_SIZE = 50
def SizeCommand(self, message, data, userId, threadId, type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split()
    is_title = len(parts) >= 2 and parts[1].lower() == "-st"
    size_arg = parts[2] if is_title and len(parts) >= 3 else (parts[1] if not is_title and len(parts) >= 2 else None)
    cfg = read_settings(self.uid)
    if not size_arg or not size_arg.isdigit():
        cur_body = cfg.get("bodyFontSize", 11)
        cur_title = cfg.get("titleFontSize", 12)
        self.replyMessageStyle(
            f"Cu phap:\nsize <co chu> - doi co chu thuong\nsize -st <co chu> - doi co chu tieu de (SUCCESS/WARNING...)\n\n"
            f"VD: size 16\nVD: size -st 14\n\n"
            f"Co chu thuong hien tai: {cur_body}\nCo chu tieu de hien tai: {cur_title}",
            data, threadId, type, color="yl", title="SIZE", userId=userId
        )
        return
    size = int(size_arg)
    if size < MIN_SIZE or size > MAX_SIZE:
        self.replyMessageStyle(
            f"Co chu phai tu {MIN_SIZE} den {MAX_SIZE}.",
            data, threadId, type, color="r", title="SIZE", userId=userId
        )
        return
    if is_title:
        cfg["titleFontSize"] = size
        write_settings(self.uid, cfg)
        self.replyMessageStyle(
            f"Da doi size chu tieu de (SUCCESS/WARNING...) cua bot thanh {size}.",
            data, threadId, type, color="gr", title="SUCCESS", userId=userId
        )
    else:
        cfg["bodyFontSize"] = size
        write_settings(self.uid, cfg)
        self.replyMessageStyle(
            f"Da doi size chu thuong cua bot thanh {size}.",
            data, threadId, type, color="gr", title="SUCCESS", userId=userId
        )
dependencies = {
    "name": "size",
    "permission": PermissionLevel.BOT_ADMIN.value,
    "cooldown": 3,
    "description": "size <co> doi chu thuong, size -st <co> doi chu tieu de (SUCCESS/WARNING...)",
    "main": SizeCommand,
}