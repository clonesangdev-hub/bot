from app.module.commandLoader import removeMention
from src.services.utils import reactor_burst as rb
def _reply(ctx, data, threadId, type, userId, msg, color="gr", title="RC"):
    ctx.replyMessageStyle(msg, data, threadId, type, color=color, title=title, userId=userId)
def _guide(p, c):
    return (
        f"🎯 Auto Reaction\n\n"
        f"  📍 {p}{c} on            : Bật thả reaction tự động\n"
        f"  📍 {p}{c} off           : Tắt\n"
        f"  📍 {p}{c} status        : Xem trạng thái + cấu hình\n"
        f"  📍 {p}{c} add <text>    : Thêm text/icon vào danh sách\n"
        f"  📍 {p}{c} del <text>    : Xoá text/icon đã tự thêm\n"
        f"  📍 {p}{c} list         : Xem danh sách đang dùng\n"
        f"  📍 {p}{c} count <n>    : Số reaction thả liên tiếp (không giới hạn)\n"
        f"  📍 {p}{c} d <ms>       : Tốc độ thả, vd: {p}{c} d 100 = 100ms"
    )
def rcCommand(ctx, message, data, userId, threadId, type):
    p = getattr(ctx, "prefix", "/")
    c = getattr(ctx, "rawCommand", None) or getattr(ctx, "commandName", "rc")
    text = removeMention(ctx, data).strip() or (getattr(message, "text", "") or "").strip()
    if text.startswith(p):
        text = text[len(p):].strip()
    parts = text.split()
    if parts and parts[0].lower() == c.lower():
        parts = parts[1:]
    sub = parts[0].lower() if parts else ""
    if sub == "on":
        rb.set_enabled(True)
        _reply(ctx, data, threadId, type, userId, "✅ Đã BẬT thả reaction tự động cho mọi lệnh.")
        return
    if sub == "off":
        rb.set_enabled(False)
        _reply(ctx, data, threadId, type, userId, "⛔ Đã TẮT thả reaction tự động cho mọi lệnh.", color="r")
        return
    if sub == "status":
        cfg = rb.get_config()
        state = "BẬT ✅" if cfg.get("enabled", True) else "TẮT ⛔"
        msg = (
            f"Trạng thái: {state}\n"
            f"Số reaction thả liên tiếp: {cfg.get('burst_count', 6)}\n"
            f"Tốc độ thả: {cfg.get('delay_ms', 150)}ms / lần\n"
            f"Text tự thêm: {len(cfg.get('custom_icons', []))}"
        )
        _reply(ctx, data, threadId, type, userId, msg)
        return
    if sub == "add":
        val = " ".join(parts[1:]).strip()
        if not val:
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} add <chữ hoặc icon>", color="yl", title="WARNING")
            return
        if rb.add_icon(val):
            _reply(ctx, data, threadId, type, userId, f"✅ Đã thêm '{val}' vào danh sách reaction ngẫu nhiên.")
        else:
            _reply(ctx, data, threadId, type, userId, f"⚠️ '{val}' đã có trong danh sách rồi.", color="yl", title="WARNING")
        return
    if sub == "del":
        val = " ".join(parts[1:]).strip()
        if not val:
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} del <chữ hoặc icon>", color="yl", title="WARNING")
            return
        if rb.del_icon(val):
            _reply(ctx, data, threadId, type, userId, f"✅ Đã xoá '{val}' khỏi danh sách.")
        else:
            _reply(ctx, data, threadId, type, userId, f"⚠️ '{val}' không nằm trong danh sách tự thêm.", color="yl", title="WARNING")
        return
    if sub == "list":
        cfg = rb.get_config()
        pool = rb._active_pool(cfg)
        _reply(ctx, data, threadId, type, userId,
               "📋 Danh sách text/icon đang thả ngẫu nhiên:\n" + ", ".join(pool) +
               f"\n\n➜ Thêm: {p}{c} add <chữ/icon>\n➜ Xoá: {p}{c} del <chữ/icon>")
        return
    if sub == "count":
        if len(parts) < 2 or not parts[1].isdigit():
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} count <số bất kỳ>", color="yl", title="WARNING")
            return
        n = rb.set_count(int(parts[1]))
        _reply(ctx, data, threadId, type, userId, f"✅ Đã đặt số reaction thả liên tiếp = {n}.")
        return
    if sub == "d":
        if len(parts) < 2 or not parts[1].isdigit():
            _reply(ctx, data, threadId, type, userId, f"Dùng đúng cú pháp: {p}{c} d <số ms, vd: {p}{c} d 100>", color="yl", title="WARNING")
            return
        ms = rb.set_delay_ms(int(parts[1]))
        _reply(ctx, data, threadId, type, userId, f"✅ Đã đặt tốc độ thả = {ms}ms / lần.")
        return
    _reply(ctx, data, threadId, type, userId, _guide(p, c), color="or", title="RC")
dependencies = {
    "name":        "rc",
    "permission":  2,
    "cooldown":    0,
    "description": "Bật/tắt & chỉnh tốc độ thả reaction text tự động cho mọi lệnh",
    "alias":       ["react"],
    "main":        rcCommand,
}