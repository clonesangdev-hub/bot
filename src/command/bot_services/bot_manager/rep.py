from app.module.commandLoader import removeMention
from src.services.utils import rep_react as rr
def _reply(ctx, data, threadId, type, userId, msg, color="gr", title="REP"):
    ctx.replyMessageStyle(msg, data, threadId, type, color=color, title=title, userId=userId)
def _box(p, c):
    cfg = rr.get_config()
    state = "BẬT ✅" if cfg.get("enabled", False) else "TẮT ⛔"
    pool = rr._active_pool(cfg)
    return (
        f"🎯 Auto Rep Reaction\n\n"
        f"Trạng thái: {state}\n"
        f"Tỉ lệ thả: {cfg.get('chance', 40)}%\n"
        f"Danh sách đang thả: {', '.join(pool)}\n\n"
        f"  📍 {p}{c} on         : Bật thả reaction khi bị rep\n"
        f"  📍 {p}{c} off        : Tắt\n"
        f"  📍 {p}{c} status     : Xem trạng thái + danh sách\n"
        f"  📍 {p}{c} chance <%> : Đổi tỉ lệ thả (0-100), vd: {p}{c} chance 40\n"
        f"  📍 {p}{c} add <text> : Thêm text/icon\n"
        f"  📍 {p}{c} del <text> : Xoá text/icon\n"
        f"  📍 {p}{c} list       : Xem danh sách đang dùng"
    )
def repCommand(ctx, message, data, userId, threadId, type):
    p = getattr(ctx, "prefix", "/")
    c = getattr(ctx, "rawCommand", None) or getattr(ctx, "commandName", "rep")
    text = removeMention(ctx, data).strip() or (getattr(message, "text", "") or "").strip()
    if text.startswith(p):
        text = text[len(p):].strip()
    parts = text.split()
    if parts and parts[0].lower() == c.lower():
        parts = parts[1:]
    sub = parts[0].lower() if parts else ""
    if sub == "on":
        rr.set_enabled(True)
        _reply(ctx, data, threadId, type, userId, "✅ Đã BẬT thả reaction khi bị rep.")
        return
    if sub == "off":
        rr.set_enabled(False)
        _reply(ctx, data, threadId, type, userId, "⛔ Đã TẮT thả reaction khi bị rep.", color="r")
        return
    if sub in ("status", "list"):
        _reply(ctx, data, threadId, type, userId, _box(p, c), color="or")
        return
    if sub == "chance":
        if len(parts) < 2 or not parts[1].isdigit():
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} chance <số từ 0 đến 100>", color="yl", title="WARNING")
            return
        pct = rr.set_chance(int(parts[1]))
        _reply(ctx, data, threadId, type, userId, f"✅ Đã đặt tỉ lệ thả = {pct}%.")
        return
    if sub == "add":
        val = " ".join(parts[1:]).strip()
        if not val:
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} add <chữ hoặc icon>", color="yl", title="WARNING")
            return
        if rr.add_icon(val):
            _reply(ctx, data, threadId, type, userId, f"✅ Đã thêm '{val}' vào danh sách.")
        else:
            _reply(ctx, data, threadId, type, userId, f"⚠️ '{val}' đã có trong danh sách rồi.", color="yl", title="WARNING")
        return
    if sub == "del":
        val = " ".join(parts[1:]).strip()
        if not val:
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} del <chữ hoặc icon>", color="yl", title="WARNING")
            return
        if rr.del_icon(val):
            _reply(ctx, data, threadId, type, userId, f"✅ Đã xoá '{val}' khỏi danh sách.")
        else:
            _reply(ctx, data, threadId, type, userId, f"⚠️ '{val}' không có trong danh sách.", color="yl", title="WARNING")
        return
    _reply(ctx, data, threadId, type, userId, _box(p, c), color="or")
dependencies = {
    "name":        "rep",
    "permission":  2,
    "cooldown":    0,
    "description": "Bật/tắt & quản lý text tự thả khi tin nhắn bị rep",
    "main":        repCommand,
}