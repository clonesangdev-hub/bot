import time
from app.core.index import *
from src.command.games._account_shared import get_mentions
from src.command.games.game_db import (
    register, get_player, get_balance, update_balance,
    is_banned, ban, unban, transfer,
    top_players, buff as buff_fn,
    fmt, parse_amount,
)
_MIN_TRANSFER = 1_000
def dangkyCommand(self, message, data, userId, threadId, type):
    name = self.userName(userId)
    res  = register(str(userId), name)
    icon = "✅" if res["ok"] else "❌"
    self.replyMessageStyle(f"{icon} {res['msg']}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
def loginCommand(self, message, data, userId, threadId, type):
    p    = get_player(str(userId))
    name = self.userName(userId)
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa có tài khoản!\n📝 Dùng {getattr(self, 'prefix', '/')}dangky để đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if p.get("banned"):
        self.replyMessageStyle("❌ Tài khoản bị khóa. Liên hệ admin.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    msg = (
        f"✅ ĐĂNG NHẬP THÀNH CÔNG\n{'─'*28}\n"
        f"👤 {p['name']}\n"
        f"💰 Số dư: {fmt(p['balance'])} VNĐ\n"
        f"🎮 Số ván: {p.get('games',0)}\n"
        f"📅 Đăng ký: {p.get('reg_time','N/A')}"
    )
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def logoutCommand(self, message, data, userId, threadId, type):
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle("❌ Bạn chưa đăng ký tài khoản.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    self.replyMessageStyle(f"👋 {p['name']} đã đăng xuất!\n💰 Số dư: {fmt(p['balance'])} VNĐ", data, threadId, type, ttl=30000, color="gr", title="SUCCESS", userId=userId)
def mycardCommand(self, message, data, userId, threadId, type):
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa đăng ký!\n📝 Dùng {getattr(self, 'prefix', '/')}dangky để đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    total_w = p.get("total_win",0)
    total_l = p.get("total_lose",0)
    games   = p.get("games",0)
    wr      = f"{total_w/(total_w+total_l)*100:.1f}%" if (total_w+total_l) > 0 else "N/A"
    msg = (
        f"🪪 THÔNG TIN TÀI KHOẢN\n{'─'*28}\n"
        f"👤 Tên: {p['name']}\n"
        f"💰 Số dư: {fmt(p['balance'])} VNĐ\n"
        f"{'─'*28}\n"
        f"🎮 Ván đã chơi: {games}\n"
        f"🏆 Tổng thắng:  {fmt(total_w)} VNĐ\n"
        f"😢 Tổng thua:   {fmt(total_l)} VNĐ\n"
        f"📊 Tỉ lệ thắng: {wr}\n"
        f"{'─'*28}\n"
        f"📅 Đăng ký: {p.get('reg_time','N/A')}\n"
        f"🎁 Daily: {'Đã nhận hôm nay' if p.get('last_daily') == time.strftime('%Y-%m-%d') else 'Chưa nhận'}"
    )
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def bankCommand(self, message, data, userId, threadId, type):
    text     = (message.text or "").strip()
    args     = text.split()
    prefix   = getattr(self, "prefix","_")
    mentions = get_mentions(message, data)
    p = get_player(str(userId))
    if not p:
        self.replyMessageStyle(f"❌ Bạn chưa đăng ký!\n📝 Dùng {prefix}dangky.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if p.get("banned"):
        self.replyMessageStyle("❌ Tài khoản bị khóa.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if len(args) < 2 or not mentions:
        bal = p["balance"]
        msg = (
            f"💳 CHUYỂN TIỀN\n{'─'*28}\n"
            f"Cú pháp: {prefix}bank [số tiền] [@người nhận]\n\n"
            f"💰 Số dư của bạn: {fmt(bal)} VNĐ\n"
            f"Tối thiểu: {fmt(_MIN_TRANSFER)} VNĐ"
        )
        self.replyMessageStyle(msg, data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    to_uid = str(mentions[0])
    to_p   = get_player(to_uid)
    if not to_p:
        self.replyMessageStyle("❌ Người nhận chưa đăng ký tài khoản.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    try:
        bal = p["balance"]
        amt_idx = next((i for i,a in enumerate(args[1:],1) if a.replace('.','').replace('k','').replace('m','').replace('b','').isdigit() or a in ('all','allin')), None)
        amount  = round(parse_amount(args[amt_idx] if amt_idx else args[1], bal))
    except Exception:
        self.replyMessageStyle("❌ Số tiền không hợp lệ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    if amount < _MIN_TRANSFER:
        self.replyMessageStyle(f"❌ Tối thiểu {fmt(_MIN_TRANSFER)} VNĐ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    res = transfer(str(userId), to_uid, amount)
    icon = "✅" if res["ok"] else "❌"
    extra = f"\n💰 Số dư của bạn: {fmt(get_balance(str(userId)))} VNĐ" if res["ok"] else ""
    self.replyMessageStyle(f"{icon} {res['msg']}{extra}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
def napCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix","_")
    self.replyMessageStyle((
            f"📥 NẠP TIỀN\n{'─'*28}\n"
            f"Để nạp tiền vào tài khoản game:\n"
            f"1. Liên hệ admin nhóm\n"
            f"2. Admin sẽ dùng {prefix}buff [số] [@bạn] để cộng tiền\n\n"
            f"💰 Số dư hiện tại: {fmt(get_balance(str(userId)))} VNĐ"
        ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def rutCommand(self, message, data, userId, threadId, type):
    text = (message.text or "").strip().split()
    bal  = get_balance(str(userId))
    prefix = getattr(self, "prefix","_")
    try:
        amt = round(parse_amount(text[1], bal)) if len(text) > 1 else bal
    except Exception:
        amt = bal
    self.replyMessageStyle((
            f"📤 YÊU CẦU RÚT TIỀN\n{'─'*28}\n"
            f"💰 Số tiền muốn rút: {fmt(amt)} VNĐ\n"
            f"📊 Số dư hiện tại: {fmt(bal)} VNĐ\n\n"
            f"Vui lòng liên hệ admin nhóm để được xử lý.\n"
            f"Admin dùng: {prefix}buff [-{amt}] [@bạn]"
        ), data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def rankCommand(self, message, data, userId, threadId, type):
    players = top_players(10)
    if not players:
        self.replyMessageStyle("❌ Chưa có người chơi nào đăng ký.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    medals = ["🥇","🥈","🥉"] + ["🏅"]*7
    rows   = []
    for i,(uid,p) in enumerate(players):
        marker = " ◄ Bạn" if uid == str(userId) else ""
        rows.append(f"{medals[i]} {p['name']}: {fmt(p['balance'])} VNĐ{marker}")
    msg = f"🏆 TOP 10 GIÀU NHẤT\n{'─'*28}\n" + "\n".join(rows)
    self.replyMessageStyle(msg, data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def _check_admin(self, userId) -> bool:
    try:
        return self.isAdminRoot(userId) or self.isAdminHigh(userId)
    except Exception:
        return False
def buffCommand(self, message, data, userId, threadId, type):
    perm = int(getattr(data, "permission", 0))
    if perm < 3 and not _check_admin(self, userId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    text     = (message.text or "").strip().split()
    mentions = get_mentions(message, data)
    prefix   = getattr(self, "prefix","_")
    if len(text) < 2 or not mentions:
        self.replyMessageStyle(f"💎 BUFF TIỀN\nCú pháp: {prefix}buff [số tiền] [@người chơi]", data, threadId, type, ttl=30000, color="yl", title="WARNING", userId=userId); return
    to_uid = str(mentions[0])
    try:
        amt_raw = next((a for a in text[1:] if a.replace('.','').replace('k','').replace('m','').isdigit() or 'e' in a.lower()), text[1])
        amt = float(amt_raw.lower().replace('k','e3').replace('m','e6').replace('b','e9'))
    except Exception:
        self.replyMessageStyle("❌ Số tiền không hợp lệ.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    res = buff_fn(to_uid, amt)
    icon = "✅" if res["ok"] else "❌"
    self.replyMessageStyle(f"{icon} {res['msg']}", data, threadId, type, ttl=60000, color=("gr" if res["ok"] else "r"), title=("SUCCESS" if res["ok"] else "ERROR"), userId=userId)
def banGameCommand(self, message, data, userId, threadId, type):
    perm = int(getattr(data, "permission", 0))
    if perm < 3 and not _check_admin(self, userId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    mentions = get_mentions(message, data)
    if not mentions:
        self.replyMessageStyle(f"❌ Tag người chơi cần khóa: {getattr(self, 'prefix', '/')}ban @tên", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    target = str(mentions[0])
    ban(target)
    p = get_player(target)
    tname = p["name"] if p else target
    self.replyMessageStyle(f"🔒 Đã khóa tài khoản của {tname}.", data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
def unbanGameCommand(self, message, data, userId, threadId, type):
    perm = int(getattr(data, "permission", 0))
    if perm < 3 and not _check_admin(self, userId):
        self.replyMessageStyle("❌ Lệnh này chỉ dành cho Admin.", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    mentions = get_mentions(message, data)
    if not mentions:
        self.replyMessageStyle(f"❌ Tag người chơi cần mở khóa: {getattr(self, 'prefix', '/')}unban @tên", data, threadId, type, ttl=30000, color="r", title="ERROR", userId=userId); return
    target = str(mentions[0])
    unban(target)
    p = get_player(target)
    tname = p["name"] if p else target
    self.replyMessageStyle(f"🔓 Đã mở khóa tài khoản của {tname}.", data, threadId, type, ttl=60000, color="gr", title="SUCCESS", userId=userId)
dependencies = [
    {"name":"dangky",  "alias":["dk"],              "permission":0, "cooldown":10, "description":"Đăng ký tài khoản game",                 "main":dangkyCommand},
    {"name":"login",   "alias":["dangnhap"],        "permission":0, "cooldown":5,  "description":"Đăng nhập tài khoản game (xem thông tin)","main":loginCommand},
    {"name":"logout",  "alias":["dangxuat"],        "permission":0, "cooldown":5,  "description":"Đăng xuất tài khoản game",               "main":logoutCommand},
    {"name":"mycard",  "alias":["taikhoan","card"], "permission":0, "cooldown":5,  "description":"Xem thông tin tài khoản và số dư",       "main":mycardCommand},
    {"name":"bank",    "alias":["chuyen"],          "permission":0, "cooldown":5,  "description":"Chuyển tiền cho người chơi khác",        "main":bankCommand},
    {"name":"nap",     "alias":["deposit"],         "permission":0, "cooldown":10, "description":"Thông tin nạp tiền vào game",            "main":napCommand},
    {"name":"rut",     "alias":["withdraw"],        "permission":0, "cooldown":10, "description":"Yêu cầu rút tiền từ game",               "main":rutCommand},
    {"name":"rank",    "alias":["xephang","top"],   "permission":0, "cooldown":10, "description":"Bảng xếp hạng người giàu nhất",          "main":rankCommand},
    {"name":"buffgame","alias":["buff"],             "permission":0, "cooldown":3,  "description":"[Admin] Cộng tiền cho người chơi",       "main":buffCommand},
    {"name":"bangame", "alias":["ban"],              "permission":0, "cooldown":3,  "description":"[Admin] Khóa tài khoản người chơi",      "main":banGameCommand},
    {"name":"unbangame","alias":["unban"],           "permission":0, "cooldown":3,  "description":"[Admin] Mở khóa tài khoản người chơi",   "main":unbanGameCommand},
]