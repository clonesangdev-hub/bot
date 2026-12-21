from app.core.index import *
from PIL import ImageFont, ImageFilter
import random
import time
import io
import hashlib
MONEY_PATH = "data/money/money.json"
COOLDOWN_SECONDS = 60
_user_cooldowns: dict = {}
def _load_money() -> dict:
    return load_json(MONEY_PATH, {})
def _save_money(data: dict):
    save_json(MONEY_PATH, data)
def format_money(amount) -> str:
    try:
        n = int(amount)
    except Exception:
        return f"{amount} VNĐ"
    sign = "-" if n < 0 else ""
    n = abs(n)
    for div, suf in ((1_000_000_000_000, "t"), (1_000_000_000, "b"), (1_000_000, "m"), (1_000, "k")):
        if n >= div:
            v = n / div
            s = f"{v:.2f}".rstrip("0").rstrip(".")
            return f"{sign}{s}{suf} VNĐ"
    return f"{sign}{n} VNĐ"
def _msg_box(emoji, title, body) -> str:
    DIV = "━━━━━━━━━━━━━━━━━━"
    return f"{emoji} {title}\n{DIV}\n{body}\n{DIV}"
MONEY_TIERS = [
    {"key": "dong",     "name": "Đồng",           "min": 0,             "base": (150, 105, 80),  "accent": (255, 190, 140)},
    {"key": "bac",      "name": "Bạc",            "min": 5_000_000,     "base": (150, 160, 170), "accent": (230, 240, 245)},
    {"key": "vang",     "name": "Vàng",           "min": 20_000_000,    "base": (180, 140, 20),  "accent": (255, 215, 90)},
    {"key": "bachkim",  "name": "Bạch Kim",       "min": 60_000_000,    "base": (60, 140, 150),  "accent": (170, 240, 235)},
    {"key": "kimcuong", "name": "Kim Cương",      "min": 150_000_000,   "base": (40, 110, 200),  "accent": (140, 210, 255)},
    {"key": "tinhanh",  "name": "Tinh Anh",       "min": 400_000_000,   "base": (110, 60, 190),  "accent": (210, 160, 255)},
    {"key": "caothu",   "name": "Cao Thủ",        "min": 1_000_000_000, "base": (170, 30, 120),  "accent": (255, 130, 200)},
    {"key": "chientuong","name": "Chiến Tướng",   "min": 3_000_000_000, "base": (190, 40, 40),   "accent": (255, 150, 130)},
    {"key": "thachdau",  "name": "Thách Đấu",     "min": 10_000_000_000,"base": (210, 170, 30),  "accent": (255, 245, 180)},
]
def get_money_tier(amount: int) -> dict:
    tier = MONEY_TIERS[0]
    for t in MONEY_TIERS:
        if amount >= t["min"]:
            tier = t
    return tier
def _draw_tier_badge(size: int, tier: dict) -> "Image.Image":
    base, accent = tier["base"], tier["accent"]
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = size / 2, size / 2
    w, h = size * 0.42, size * 0.48
    shield = [
        (cx, cy - h), (cx + w, cy - h * 0.62), (cx + w, cy + h * 0.1),
        (cx, cy + h), (cx - w, cy + h * 0.1), (cx - w, cy - h * 0.62),
    ]
    d.polygon(shield, fill=base + (255,), outline=accent + (255,))
    inner_scale = 0.68
    inner = [(cx + (x - cx) * inner_scale, cy + (y - cy) * inner_scale) for x, y in shield]
    inner_fill = tuple(min(255, int(c * 125 / 255) + 10) for c in base) + (140,)
    d.polygon(inner, fill=inner_fill)
    gem_r = size * 0.12
    d.polygon(
        [(cx, cy - gem_r), (cx + gem_r, cy), (cx, cy + gem_r), (cx - gem_r, cy)],
        fill=accent + (255,)
    )
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).polygon(shield, outline=accent + (160,), width=3)
    glow = glow.filter(ImageFilter.GaussianBlur(4))
    img.alpha_composite(glow)
    return img
def _fetch_avatar(self, uid: str, size: int) -> "Image.Image":
    avatar_url = None
    try:
        info = self.fetchUserInfo(uid)
        profile = info.changed_profiles.get(uid, {}) if info else {}
        avatar_url = profile.get("avatar") or profile.get("avatar_25") or profile.get("zaloAvatar")
    except Exception:
        pass
    if avatar_url:
        try:
            res = requests.get(avatar_url, timeout=6, headers={"User-Agent": "Mozilla/5.0"})
            if res.status_code == 200:
                av = Image.open(io.BytesIO(res.content)).convert("RGBA")
                av = av.resize((size, size), Image.LANCZOS)
                mask = Image.new("L", (size, size), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
                out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                out.paste(av, (0, 0), mask)
                return out
        except Exception:
            pass
    out = Image.new("RGBA", (size, size), (60, 55, 70, 255))
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size, size), fill=(60, 55, 70, 255))
    d.ellipse((size * 0.28, size * 0.16, size * 0.72, size * 0.56), fill=(140, 135, 155, 255))
    d.pieslice((size * 0.05, size * 0.55, size * 0.95, size * 1.5), 180, 360, fill=(140, 135, 155, 255))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    final = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    final.paste(out, (0, 0), mask)
    return final
def _gradient(w, h, top=(28, 14, 46), bot=(10, 6, 18)):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=(
            int(top[0] * (1 - t) + bot[0] * t),
            int(top[1] * (1 - t) + bot[1] * t),
            int(top[2] * (1 - t) + bot[2] * t),
        ))
    return img.convert("RGBA")
def _glow_text(canvas, xy, text, font, fill, glow_color=None, radius=12, alpha=180, center_x=None):
    d = ImageDraw.Draw(canvas)
    x, y = xy
    if center_x is not None:
        bbox = d.textbbox((0, 0), text, font=font)
        x = center_x - (bbox[2] - bbox[0]) // 2
    glow_color = glow_color or fill
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), text, font=font, fill=glow_color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(radius))
    canvas.alpha_composite(layer)
    d.text((x, y), text, font=font, fill=fill)
    return x
_VN_FONT_BASE = "https://raw.githubusercontent.com/bettergui/BeVietnamPro/main/fonts/ttf"
_VN_FONT_REG_URL = f"{_VN_FONT_BASE}/BeVietnamPro-Regular.ttf"
_VN_FONT_BOLD_URL = f"{_VN_FONT_BASE}/BeVietnamPro-Bold.ttf"
_FONT_CACHE_DIR = "assets/font/cache"
_FALLBACK_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_FALLBACK_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_FONT_PATH_CACHE: dict = {}
def _get_font_path(url, filename):
    os.makedirs(_FONT_CACHE_DIR, exist_ok=True)
    key = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    out = os.path.join(_FONT_CACHE_DIR, f"{key}-{filename}")
    if os.path.exists(out) and os.path.getsize(out) > 0:
        return out
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200 and r.content:
            tmp = out + ".tmp"
            with open(tmp, "wb") as f:
                f.write(r.content)
            os.replace(tmp, out)
            return out
    except Exception:
        pass
    return None
def _font(size, bold=True):
    cache_key = (size, bold)
    if cache_key in _FONT_PATH_CACHE:
        path = _FONT_PATH_CACHE[cache_key]
    else:
        if bold:
            path = _get_font_path(_VN_FONT_BOLD_URL, "BeVietnamPro-Bold.ttf") or _FALLBACK_BOLD
        else:
            path = _get_font_path(_VN_FONT_REG_URL, "BeVietnamPro-Regular.ttf") or _FALLBACK_REG
        _FONT_PATH_CACHE[cache_key] = path
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        try:
            fb = _FALLBACK_BOLD if bold else _FALLBACK_REG
            return ImageFont.truetype(fb, size)
        except Exception:
            return ImageFont.load_default()
def render_top_phu_hao(self, ranking: list, out_path: str):
    COLS, ROWS = 2, 10
    W = 1080
    row_h = 74
    header_h = 190
    pad = 30
    col_w = (W - pad * 3) // COLS
    H = header_h + ROWS * row_h + pad * 2
    img = _gradient(W, H, top=(30, 12, 46), bot=(10, 5, 16))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for _ in range(6):
        r = random.randint(220, 420)
        x = random.randint(-100, W)
        y = random.randint(-100, H)
        ld.ellipse((x, y, x + r, y + r), fill=random.choice([
            (255, 200, 60, 40), (140, 40, 180, 45), (255, 90, 130, 35),
        ]))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(110)))
    f_title = _font(52, True)
    f_sub = _font(24, False)
    f_name = _font(26, True)
    f_desc = _font(20, False)
    f_amount = _font(24, True)
    _glow_text(img, (0, 34), "TOP PHÚ HÀO", f_title, (255, 220, 120), (255, 170, 40),
               radius=14, alpha=190, center_x=W // 2)
    d = ImageDraw.Draw(img)
    sub = "Toàn Server"
    bbox = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((W - (bbox[2] - bbox[0])) // 2, 100), sub, font=f_sub, fill=(210, 190, 230))
    y0 = header_h
    for i in range(ROWS * COLS):
        col = 0 if i < ROWS else 1
        row = i % ROWS
        x1 = pad + col * (col_w + pad)
        y1 = y0 + row * row_h
        x2 = x1 + col_w
        y2 = y1 + row_h - 10
        rank = i + 1
        highlight = rank <= 3
        card_fill = (255, 215, 90, 40) if rank == 1 else (
            (200, 200, 210, 26) if rank <= 3 else (255, 255, 255, 14)
        )
        border = (255, 210, 90, 220) if rank == 1 else (
            (200, 200, 210, 160) if rank <= 3 else (255, 255, 255, 40)
        )
        panel = Image.new("RGBA", (x2 - x1, y2 - y1), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        pd.rounded_rectangle((0, 0, x2 - x1 - 1, y2 - y1 - 1), 12, fill=card_fill, outline=border, width=2)
        img.alpha_composite(panel, (x1, y1))
        if i >= len(ranking):
            continue
        uid, amount = ranking[i]
        tier = get_money_tier(amount)
        badge_size = 46
        badge = _draw_tier_badge(badge_size, tier)
        img.alpha_composite(badge, (x1 + 8, y1 + (y2 - y1 - badge_size) // 2))
        av_size = 48
        avatar = _fetch_avatar(self, uid, av_size)
        av_x = x1 + 8 + badge_size + 6
        img.alpha_composite(avatar, (av_x, y1 + (y2 - y1 - av_size) // 2))
        try:
            name = self.userName(uid)
        except Exception:
            name = "Người dùng"
        name = (name[:16] + "…") if len(name) > 17 else name
        text_x = av_x + av_size + 12
        max_text_w = x2 - text_x - 90
        name_disp = name
        while name_disp and d.textbbox((0, 0), name_disp, font=f_name)[2] > max_text_w:
            name_disp = name_disp[:-1]
        d.text((text_x, y1 + 8), name_disp, font=f_name, fill=(255, 255, 255))
        d.text((text_x, y1 + 38), tier["name"], font=f_desc, fill=tier["accent"])
        amount_str = format_money(amount)
        abbrev = _abbrev_money(amount)
        bbox = d.textbbox((0, 0), abbrev, font=f_amount)
        d.text((x2 - (bbox[2] - bbox[0]) - 14, y1 + (y2 - y1 - (bbox[3] - bbox[1])) // 2 - 6),
               abbrev, font=f_amount, fill=(255, 225, 140))
    ensure_dir(os.path.dirname(out_path))
    img.convert("RGB").save(out_path, quality=92)
    return W, H
def _abbrev_money(n: int) -> str:
    return format_money(n).replace(" VNĐ", "")
def render_money_check_card(self, uid: str, name: str, balance: int, out_path: str):
    W, H = 700, 340
    tier = get_money_tier(balance)
    img = _gradient(W, H, top=(26, 14, 40), bot=(10, 6, 16))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse((-80, -80, 260, 260), fill=tier["base"] + (60,))
    ld.ellipse((W - 260, H - 200, W + 100, H + 120), fill=tier["accent"] + (40,))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(90)))
    pad = 28
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, W - pad, H - pad), radius=20, fill=(20, 14, 28, 225), outline=tier["accent"] + (160,), width=2)
    f_label = _font(20, False)
    f_name = _font(26, True)
    f_tier = _font(20, True)
    f_balance = _font(50, True)
    f_small = _font(16, False)
    avatar_size = 96
    ax, ay = pad + 26, pad + 26
    avatar_img = _fetch_avatar(self, uid, avatar_size)
    badge_size = 46
    badge = _draw_tier_badge(badge_size, tier)
    ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((ax - 4, ay - 4, ax + avatar_size + 4, ay + avatar_size + 4),
                                  outline=tier["accent"] + (220,), width=4)
    img.alpha_composite(ring.filter(ImageFilter.GaussianBlur(2)))
    img.paste(avatar_img, (ax, ay), avatar_img)
    img.paste(badge, (ax + avatar_size - badge_size + 8, ay + avatar_size - badge_size + 8), badge)
    d = ImageDraw.Draw(img)
    tx = ax + avatar_size + 24
    d.text((tx, ay + 6), name, font=f_name, fill=(255, 255, 255))
    d.text((tx, ay + 44), f"Bậc Phú Hào: {tier['name']}", font=f_tier, fill=tier["accent"])
    body_y = ay + avatar_size + 30
    d.text((pad + 26, body_y), "SỐ DƯ HIỆN TẠI", font=f_label, fill=(190, 180, 200))
    _glow_text(img, (pad + 26, body_y + 30), format_money(balance), f_balance,
               fill=(255, 235, 150), glow_color=tier["base"], radius=10, alpha=160)
    d = ImageDraw.Draw(img)
    d.text((pad + 26, H - pad - 34), "Dùng: money pay | money top | money daily", font=f_small, fill=(150, 145, 160))
    img.convert("RGB").save(out_path, quality=92)
    return W, H
def _upload_and_send_image(self, out_path, threadId, threadType, width, height, message):
    img_url = None
    try:
        res = self._uploadImage(out_path, threadId, threadType)
        if isinstance(res, dict):
            img_url = res.get("normalUrl") or res.get("hdUrl")
        elif isinstance(res, str) and res.startswith("http"):
            img_url = res
    except Exception as e:
        logger.errorw(f"[money] _uploadImage error: {e}")
    if img_url:
        return self.sendRemoteImage(img_url, threadId, threadType, width=width, height=height, message=message)
    return self.sendLocalImage(out_path, threadId, threadType, width=width, height=height, message=message)
def moneyCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:] if len(parts) > 1 else []
    sub = args[0].lower() if args else ""
    money_data = _load_money()
    uid = str(userId)
    mentions = extractUids(data)
    user_level = self.permissionLevel(uid, threadId)
    is_admin = user_level >= PermissionLevel.HIGH_ADMIN.value
    if not sub:
        body = (
            "  • money pay <số tiền> <@tag>: chuyển tiền\n"
            "  • money check [@tag]: xem số dư\n"
            "  • money top: Top Phú Hào toàn server\n"
            "  • money daily: nhận tiền free mỗi ngày"
        )
        self.replyMessageStyle(_msg_box("💰", "HƯỚNG DẪN MONEY", body),
                                data, threadId, type, color="yl", title="MONEY", userId=userId)
        return
    if sub == "set" and is_admin:
        if len(args) < 2 or not args[1].isdigit() or not mentions:
            msg = "• Vui lòng nhập số hợp lệ và tag người nhận."
        else:
            amount = int(args[1])
            target_id = mentions[0]
            target_name = self.userName(target_id)
            money_data[target_id] = money_data.get(target_id, 0) + amount
            _save_money(money_data)
            msg = f"• Đã cộng {format_money(amount)} cho {target_name}."
        self.replyMessageStyle(msg, data, threadId, type, color="gr", title="MONEY", userId=userId)
        return
    if sub == "add" and is_admin:
        if len(args) < 2 or not args[1].isdigit():
            msg = "• Vui lòng nhập số hợp lệ."
        else:
            amount = int(args[1])
            money_data[uid] = money_data.get(uid, 0) + amount
            _save_money(money_data)
            msg = f"• Đã tự cộng thêm {format_money(amount)} cho bản thân."
        self.replyMessageStyle(msg, data, threadId, type, color="gr", title="MONEY", userId=userId)
        return
    if sub == "reset" and is_admin:
        _save_money({})
        self.replyMessageStyle("• Đã reset lại toàn bộ số dư hệ thống.",
                                data, threadId, type, color="r", title="MONEY", userId=userId)
        return
    if sub == "remove" and is_admin:
        if len(args) < 2:
            msg = "• Vui lòng chỉ định số tiền hoặc 'all'."
        else:
            target_id = mentions[0] if mentions else uid
            target_name = self.userName(target_id)
            if args[1] == "all":
                money_data[target_id] = 0
                msg = f"• Đã trừ toàn bộ tiền của {target_name}."
            elif args[1].isdigit():
                amount = int(args[1])
                money_data[target_id] = max(0, money_data.get(target_id, 0) - amount)
                msg = f"• Đã trừ {format_money(amount)} của {target_name}."
            else:
                msg = "• Vui lòng nhập số hợp lệ."
            _save_money(money_data)
        self.replyMessageStyle(msg, data, threadId, type, color="gr", title="MONEY", userId=userId)
        return
    if sub == "daily":
        now = time.time()
        last = _user_cooldowns.get(uid)
        if last and now - last < COOLDOWN_SECONDS:
            remain = int(COOLDOWN_SECONDS - (now - last))
            self.replyMessageStyle(
                f"• Bạn phải đợi {remain} giây nữa mới có thể nhận tiền free.",
                data, threadId, type, color="yl", title="MONEY", userId=userId
            )
            return
        amount = random.randint(1_000_000, 10_000_000)
        money_data[uid] = money_data.get(uid, 0) + amount
        _user_cooldowns[uid] = now
        _save_money(money_data)
        self.replyMessageStyle(
            f"• Bạn đã nhận ngẫu nhiên {format_money(amount)}!",
            data, threadId, type, color="gr", title="MONEY", userId=userId
        )
        return
    if sub == "pay":
        if len(args) < 2 or not args[1].isdigit() or not mentions:
            msg = "• Vui lòng nhập số hợp lệ và tag người nhận."
            self.replyMessageStyle(msg, data, threadId, type, color="yl", title="MONEY", userId=userId)
            return
        amount = int(args[1])
        target_id = mentions[0]
        target_name = self.userName(target_id)
        if money_data.get(uid, 0) >= amount:
            money_data[uid] = money_data.get(uid, 0) - amount
            money_data[target_id] = money_data.get(target_id, 0) + amount
            _save_money(money_data)
            msg = f"• Chuyển thành công {format_money(amount)} đến {target_name}."
            color = "gr"
        else:
            msg = "• Số dư không đủ để thực hiện giao dịch."
            color = "r"
        self.replyMessageStyle(msg, data, threadId, type, color=color, title="MONEY", userId=userId)
        return
    if sub == "check":
        target_id = mentions[0] if mentions else uid
        balance = money_data.get(target_id, 0)
        tier = get_money_tier(balance)
        target_name = self.userName(target_id)
        out_path = f"data/money/check_{target_id}_{int(time.time()*1000)}.jpg"
        try:
            w, h = render_money_check_card(self, target_id, target_name, balance, out_path)
            _upload_and_send_image(
                self, out_path, threadId, type, w, h,
                message=Message(text=f"💰 {target_name}: {format_money(balance)} • {tier['name']}"),
            )
        except Exception as e:
            logger.errorw(f"[money check] Lỗi render/gửi ảnh: {e}")
            msg = f"• {target_name} hiện có: {format_money(balance)}\n• Bậc Phú Hào: {tier['name']}"
            self.replyMessageStyle(msg, data, threadId, type, color="cyan", title="MONEY", userId=userId)
        finally:
            try:
                os.remove(out_path)
            except Exception:
                pass
        return
    if sub == "top":
        ranking = sorted(money_data.items(), key=lambda x: x[1], reverse=True)[:20]
        if not ranking:
            self.replyMessageStyle(
                _msg_box("💰", "TOP PHÚ HÀO", "  Chưa có ai sở hữu tiền trong hệ thống!"),
                data, threadId, type, color="yl", title="MONEY", userId=userId
            )
            return
        out_path = f"data/money/top_{threadId}_{int(time.time()*1000)}.jpg"
        try:
            w, h = render_top_phu_hao(self, ranking, out_path)
            name = self.userName(uid)
            mention_str = f"@{name}"
            mention = Mention(uid, length=len(mention_str), offset=0)
            _upload_and_send_image(
                self, out_path, threadId, type, w, h,
                message=Message(text=f"{mention_str}\n🏆 Top Phú Hào (Server)", mention=mention),
            )
        except Exception as e:
            logger.errorw(f"[money top] Lỗi render/gửi ảnh: {e}")
            self.replyMessageStyle(
                "• Có lỗi khi tạo ảnh Top Phú Hào, thử lại sau.",
                data, threadId, type, color="r", title="MONEY", userId=userId
            )
        finally:
            try:
                os.remove(out_path)
            except Exception:
                pass
        return
    self.replyMessageStyle(
        "• Lệnh không hợp lệ hoặc bạn không có quyền sử dụng lệnh này.",
        data, threadId, type, color="yl", title="MONEY", userId=userId
    )
dependencies = {
    "name": "money",
    "permission": PermissionLevel.USER.value,
    "cooldown": 0,
    "description": "Hệ thống tiền tệ: pay/check/top/daily - Top Phú Hào dạng ảnh",
    "alias": ["tien", "$"],
    "main": moneyCommand,
}