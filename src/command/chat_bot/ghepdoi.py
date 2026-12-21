import os
import io
import math
import random
import time
import threading
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from app.core.index import *
from app.module.commandLoader import removeMention
_avatar_cache: dict[str, tuple[Image.Image, float]] = {}
_cache_lock   = threading.Lock()
CACHE_TTL     = 600
def _get_cached_avatar(uid: str, url: str, size: int) -> Image.Image:
    now = time.time()
    with _cache_lock:
        entry = _avatar_cache.get(uid)
        if entry:
            img, ts = entry
            if now - ts < CACHE_TTL:
                return img.copy().resize((size, size), Image.LANCZOS)
        try:
            r = requests.get(url, timeout=8)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content)).convert("RGBA")
            _avatar_cache[uid] = (img, now)
            return img.copy().resize((size, size), Image.LANCZOS)
        except Exception:
            return _default_avatar(size)
def _default_avatar(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (60, 60, 80, 255))
    d   = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    r_head = size // 5
    r_body = size // 3
    d.ellipse([cx - r_head, cy - r_head - size//8,
               cx + r_head, cy + r_head - size//8], fill=(150, 150, 180))
    d.ellipse([cx - r_body, cy + size//10,
               cx + r_body, cy + size//10 + r_body * 2], fill=(150, 150, 180))
    return img
def _circle_avatar(raw: Image.Image, size: int) -> Image.Image:
    w, h = raw.size
    s    = min(w, h)
    left = (w - s) // 2
    top  = (h - s) // 2
    raw  = raw.crop((left, top, left + s, top + s)).resize((size, size), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    circle = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    circle.paste(raw, mask=mask)
    glow_size  = size + 40
    glow_layer = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    glow_mask  = Image.new("L", (glow_size, glow_size), 0)
    gd = ImageDraw.Draw(glow_mask)
    for i in range(12, 0, -1):
        alpha = int(180 * (i / 12) ** 1.5)
        gd.ellipse([20 - i, 20 - i, glow_size - 20 + i, glow_size - 20 + i], fill=alpha)
    glow_color = Image.new("RGBA", (glow_size, glow_size), (255, 80, 120, 255))
    glow_layer.paste(glow_color, mask=glow_mask)
    canvas = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    canvas.alpha_composite(glow_layer)
    canvas.alpha_composite(circle, dest=(20, 20))
    border_draw = ImageDraw.Draw(canvas)
    bw = 4
    border_draw.ellipse([20 - bw, 20 - bw, 20 + size + bw, 20 + size + bw],
                        outline=(255, 100, 140), width=bw)
    return canvas
def _draw_heart(size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    for i in range(14, 0, -1):
        alpha = int(120 * (i / 14) ** 2)
        _fill_heart(d, size, i * 2, (255, 80, 140, alpha))
    _fill_heart(d, size, 0, (255, 105, 155, 255))
    hs = size // 6
    hx = size // 3
    hy = size // 5
    hi = Image.new("RGBA", (hs, hs // 2), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    hd.ellipse([0, 0, hs - 1, hs // 2 - 1], fill=(255, 200, 215, 90))
    canvas.alpha_composite(hi, dest=(hx, hy))
    return canvas
def _fill_heart(d: ImageDraw.ImageDraw, size: int, expand: int, color):
    s = size - expand * 2
    ox, oy = expand, expand
    pts = []
    steps = 120
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
        pts.append(x)
        pts.append(y)
    xs = pts[0::2]; ys = pts[1::2]
    mn_x, mx_x = min(xs), max(xs)
    mn_y, mx_y = min(ys), max(ys)
    rng_x = mx_x - mn_x; rng_y = mx_y - mn_y
    scale = s / max(rng_x, rng_y)
    pad_x = (s - rng_x * scale) / 2
    pad_y = (s - rng_y * scale) / 2
    poly = []
    for i in range(0, len(pts), 2):
        px = (pts[i]   - mn_x) * scale + pad_x + ox
        py = (pts[i+1] - mn_y) * scale + pad_y + oy
        poly.append((px, py))
    d.polygon(poly, fill=color)
def _font(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "data/assets/fonts/BeVietnamPro-Bold.ttf",
        "modules/cache/font/BeVietnamPro-Bold.ttf",
        "src/command/chat_bot/cache/font/BeVietnamPro-Bold.ttf",
        "assets/font/cache/15abd4dec264fb43-BeVietnamPro-Bold.ttf",
        "fonts/BeVietnamPro-Bold.ttf",
        "fonts/Montserrat-Bold.ttf",
        "fonts/Roboto-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/system/fonts/NotoSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    scanned = _scan_system_font(bold=True)
    if scanned:
        try:
            return ImageFont.truetype(scanned, size)
        except Exception:
            pass
    return ImageFont.load_default()
def _font_regular(size: int) -> ImageFont.FreeTypeFont:
    candidates = [
        "data/assets/fonts/BeVietnamPro-Medium.ttf",
        "modules/cache/font/BeVietnamPro-Regular.ttf",
        "assets/font/cache/9dbfa4a1d4860ffe-BeVietnamPro-Regular.ttf",
        "fonts/BeVietnamPro-Regular.ttf",
        "fonts/Montserrat-Regular.ttf",
        "fonts/Roboto-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/system/fonts/NotoSans-Regular.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    scanned = _scan_system_font(bold=False)
    if scanned:
        try:
            return ImageFont.truetype(scanned, size)
        except Exception:
            pass
    return ImageFont.load_default()
_FONT_SCAN_DIRS = [
    "/system/fonts/",
    "/usr/share/fonts/",
    "/data/data/com.termux/files/usr/share/fonts/",
]
def _scan_system_font(bold=True):
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        found_any = None
        try:
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if not fn.lower().endswith((".ttf", ".otf")):
                        continue
                    full = os.path.join(root, fn)
                    if bold and "bold" in fn.lower():
                        return full
                    if found_any is None:
                        found_any = full
        except Exception:
            continue
        if found_any:
            return found_any
    return None
def _draw_name(draw: ImageDraw.ImageDraw, text: str, cx: int, y: int,
               max_w: int, color=(255, 255, 255, 255)):
    font_size = 32
    while font_size >= 16:
        f = _font(font_size)
        bb = draw.textbbox((0, 0), text, font=f)
        w  = bb[2] - bb[0]
        if w <= max_w:
            break
        font_size -= 2
    else:
        f = _font(16)
        while len(text) > 3:
            bb = draw.textbbox((0, 0), text + "…", font=f)
            if bb[2] - bb[0] <= max_w:
                break
            text = text[:-1]
        text += "…"
    bb = draw.textbbox((0, 0), text, font=f)
    w  = bb[2] - bb[0]
    tx = cx - w // 2
    draw.text((tx + 2, y + 2), text, font=f, fill=(0, 0, 0, 120))
    draw.text((tx, y), text, font=f, fill=color)
COMMENTS = [
    "Có một sự thu hút không hề nhẹ giữa hai bạn. 💫",
    "Biết đâu đây là định mệnh của cả hai. 🌙",
    "Hai bạn rất hợp để làm bạn thân tri kỷ. 🤝",
    "Có vẻ đây là cặp đôi khá thú vị đấy nhỉ. ✨",
    "Làm bạn thôi cũng đủ vui rồi mà! 🌻",
    "Tụi bạn hợp nhau hơn mình nghĩ đó. 🎯",
    "Một cặp đôi tiềm năng đang chờ được khám phá. 🔮",
    "Vũ trụ đã sắp xếp để hai bạn gặp nhau. 🌌",
    "Chemistry không thể giả tạo được đâu nha! 🧪",
    "Hai con người, một câu chuyện chưa kể. 📖",
    "Hợp nhau từ cái nhìn đầu tiên không chừng. 👀",
    "Tụi bạn mà đi chơi chung chắc vui lắm đây. 🎉",
    "Số phận đã se duyên hai bạn rồi đấy. 🎋",
    "Ai dè hai người này lại hợp thế không? 😲",
    "Một cặp đôi mà trời xanh đã chọn. 🌈",
    "Friendship hay romance? Chỉ thời gian mới biết. ⏳",
    "Tụi bạn có điểm chung nhiều hơn tưởng đó! 🎭",
    "Cứ từ từ, chuyện đẹp không vội được đâu. 🌸",
    "Nhìn tụi bạn là thấy duyên rồi! 🍀",
    "Hai tính cách bù trừ nhau hoàn hảo. ⚖️",
    "Tụi bạn cùng nhau sẽ làm được nhiều điều lắm. 💪",
    "Đừng để cơ hội này vuột mất nhé! 🏹",
    "Một tia sáng nhỏ có thể thắp sáng cả bầu trời. 🕯️",
    "Tụi bạn giống nhau ở những điều quan trọng nhất. 💎",
    "Hãy cứ để mọi thứ tự nhiên diễn ra. 🌊",
    "Đây có thể là khởi đầu của điều gì đó tuyệt vời. 🚀",
    "Hai ngôi sao sáng trên bầu trời đêm. ⭐",
    "Tụi bạn nhìn nhau là đủ hiểu rồi đó! 🫶",
    "Một mối quan hệ đáng trân trọng đang chờ phía trước. 🌷",
    "Ai mà ngờ được số phận lại thế này. 🎲",
    "Tụi bạn hợp nhau như trà với bánh vậy. 🍵",
    "Cả hai đều đặc biệt theo cách riêng của mình. 🦋",
    "Khi hai người gặp nhau thì mọi thứ thay đổi. 🔄",
    "Tình bạn hay tình yêu, đều quý giá như nhau. 💝",
    "Đôi khi những điều bất ngờ lại là điều tốt nhất. 🎁",
    "Tụi bạn cùng nhau sẽ vượt qua được mọi thứ. 🛡️",
    "Hai trái tim, một nhịp đập. 💗",
    "Hãy cho nhau cơ hội, biết đâu nên duyên. 🌠",
    "Không phải ngẫu nhiên mà hai bạn gặp nhau đâu. 🧭",
    "Cặp đôi này mà ra ngoài đường chắc ai cũng nhìn. 😍",
    "Tụi bạn có thứ gì đó rất khó giải thích. 🌀",
    "Cùng nhau thì mọi thứ đều dễ hơn nhiều. 🤗",
    "Hai bạn là bằng chứng rằng định mệnh có thật. 🗝️",
    "Một cặp đôi mà nhìn là thấy happy vibe ngay. 😄",
    "Tụi bạn bên nhau thì không ai cản được rồi. 🔥",
    "Đây chắc chắn không phải sự trùng hợp ngẫu nhiên. 🌟",
    "Hai bạn hợp nhau ở cả lý trí lẫn cảm xúc. 🧩",
    "Nhìn tụi bạn là muốn ship ngay và luôn! 💌",
    "Một câu chuyện tình đẹp đang chờ được viết tiếp. 🖊️",
    "Tụi bạn mà thành đôi thì cute lắm đó nha! 🐣",
]
def _comment(pct: int) -> str:
    return random.choice(COMMENTS)
W, H      = 1280, 640
AV_RADIUS = 140
def _render_card(name1: str, av1: Image.Image,
                 name2: str, av2: Image.Image,
                 pct: int, comment: str) -> Image.Image:
    bg = Image.new("RGBA", (W, H), (18, 18, 28, 255))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y in range(H):
        alpha = int(60 * (y / H))
        grad.paste((30, 15, 40, alpha), (0, y, W, y + 1))
    bg.alpha_composite(grad)
    vign = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dv   = ImageDraw.Draw(vign)
    for i in range(8):
        a = int(80 * (i / 8) ** 2)
        pad = i * 16
        dv.rounded_rectangle([pad, pad, W - pad, H - pad],
                              radius=60, outline=(0, 0, 0, a), width=12)
    bg.alpha_composite(vign)
    draw = ImageDraw.Draw(bg)
    glow_sz  = AV_RADIUS * 2 + 40
    av_y     = H // 2 - glow_sz // 2 - 30
    left_cx  = W // 4
    right_cx = W * 3 // 4
    mid_cx   = W // 2
    av1_circ = _circle_avatar(av1, AV_RADIUS * 2)
    bg.alpha_composite(av1_circ, dest=(left_cx - glow_sz // 2, av_y))
    av2_circ = _circle_avatar(av2, AV_RADIUS * 2)
    bg.alpha_composite(av2_circ, dest=(right_cx - glow_sz // 2, av_y))
    heart_sz = 200
    heart    = _draw_heart(heart_sz)
    hx       = mid_cx - heart_sz // 2
    hy       = H // 2 - heart_sz // 2 - 20
    bg.alpha_composite(heart, dest=(hx, hy))
    pct_str  = f"{pct}%"
    f_pct    = _font(44)
    bb       = draw.textbbox((0, 0), pct_str, font=f_pct)
    pw       = bb[2] - bb[0]
    ph       = bb[3] - bb[1]
    px       = mid_cx - pw // 2
    py       = hy + heart_sz // 2 - ph // 2 - 8
    draw.text((px + 2, py + 2), pct_str, font=f_pct, fill=(0, 0, 0, 100))
    draw.text((px, py), pct_str, font=f_pct, fill=(255, 255, 255, 255))
    name_y = av_y + glow_sz + 12
    _draw_name(draw, name1, left_cx,  name_y, W // 3 - 20)
    _draw_name(draw, name2, right_cx, name_y, W // 3 - 20)
    sep_y = name_y + 60
    draw.line([(W // 6, sep_y), (W * 5 // 6, sep_y)],
              fill=(255, 80, 120, 50), width=1)
    f_cmt = _font_regular(28)
    bb    = draw.textbbox((0, 0), comment, font=f_cmt)
    cw    = bb[2] - bb[0]
    if cw > W - 160:
        words  = comment.split()
        line1  = ""
        line2  = ""
        mid_i  = len(words) // 2
        line1  = " ".join(words[:mid_i])
        line2  = " ".join(words[mid_i:])
        for line, offset in [(line1, 0), (line2, 38)]:
            bb  = draw.textbbox((0, 0), line, font=f_cmt)
            lw  = bb[2] - bb[0]
            lx  = (W - lw) // 2
            ly  = sep_y + 20 + offset
            draw.text((lx + 1, ly + 1), line, font=f_cmt, fill=(0, 0, 0, 80))
            draw.text((lx, ly), line, font=f_cmt, fill=(200, 200, 220, 220))
    else:
        cx_cmt = (W - cw) // 2
        cy_cmt = sep_y + 24
        draw.text((cx_cmt + 1, cy_cmt + 1), comment, font=f_cmt,
                  fill=(0, 0, 0, 80))
        draw.text((cx_cmt, cy_cmt), comment, font=f_cmt,
                  fill=(200, 200, 220, 220))
    rgb  = bg.convert("RGB")
    rgba = bg.split()[3]
    soft = rgb.filter(ImageFilter.GaussianBlur(0.4))
    soft.putalpha(rgba)
    return soft
def _clean_mem_ver_list(memVerList):
    uids = []
    for x in (memVerList or []):
        try:
            u = str(x).split("_")[0]
            if u and u not in uids:
                uids.append(u)
        except Exception:
            pass
    return uids
def _get_members(ctx, thread_id, thread_type) -> list[dict]:
    try:
        info = ctx.fetchGroupInfo(thread_id)
        grid_map = getattr(info, "gridInfoMap", None) or {}
        g_info = grid_map.get(str(thread_id)) or grid_map.get(thread_id) or {}
        if not isinstance(g_info, dict):
            g_info = dict(g_info) if g_info else {}
        uids = _clean_mem_ver_list(g_info.get("memVerList"))
        if not uids:
            return []
        name_map, avatar_map = {}, {}
        BATCH = 50
        for i in range(0, len(uids), BATCH):
            batch = uids[i:i + BATCH]
            try:
                u_info = ctx.fetchUserInfo(batch)
                profiles = dict(getattr(u_info, "changed_profiles", {}) or {})
                for u, p in profiles.items():
                    if not isinstance(p, dict):
                        continue
                    name = p.get("zaloName") or p.get("displayName") or p.get("name")
                    if name:
                        name_map[str(u)] = str(name)
                    av = p.get("avatar") or p.get("avatarUrl")
                    if av:
                        avatar_map[str(u)] = ("https:" + av) if av.startswith("//") else av
            except Exception:
                continue
        mems = []
        for u in uids:
            mems.append({
                "uid":    u,
                "name":   name_map.get(u, u),
                "avatar": avatar_map.get(u, ""),
            })
        return mems
    except Exception:
        return []
def _get_avatar_url(ctx, uid: str) -> str:
    try:
        avatar_info = ctx.getAvatar(uid)
        if isinstance(avatar_info, dict):
            url = (
                avatar_info.get("bk_full_avatar")
                or avatar_info.get("avatar")
                or avatar_info.get("thumbSrc")
                or ""
            )
            if url:
                if url.startswith("//"):
                    url = "https:" + url
                return url
    except Exception:
        pass
    try:
        info = ctx.fetchUserInfo(uid)
        profile = {}
        if info is not None:
            if hasattr(info, "changed_profiles"):
                profile = info.changed_profiles.get(str(uid), {}) or {}
            elif isinstance(info, dict):
                profile = info.get(str(uid), {}) or info.get("changed_profiles", {}).get(str(uid), {}) or {}
        if isinstance(profile, dict):
            url = profile.get("avatar") or profile.get("avatarUrl") or ""
            if url.startswith("//"):
                url = "https:" + url
            return url
    except Exception:
        pass
    return ""
def GhepDoiCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    uid = str(UserId)
    def _reply_err(text: str):
        self.replyMessageStyle(
            text, Data, ThreadId, ThreadType,
            color="r", title="ERROR", userId=uid,
        )
    mentions = getattr(Data, "mentions", []) or []
    mention_ids = []
    for m in mentions:
        mid = getattr(m, "uid", None)
        if mid is None and isinstance(m, dict):
            mid = m.get("uid")
        mid = str(mid) if mid else ""
        if mid and mid not in mention_ids:
            mention_ids.append(mid)
    p = getattr(self, "prefix", ".")
    c = getattr(self, "rawCommand", "ghepdoi")
    usage = f"Bạn cần tag ít nhất 1 người\nVí dụ: {p}{c} @tag hoặc {p}{c} @tag @tag"
    if not mention_ids:
        return _reply_err(usage)
    if len(mention_ids) == 1:
        target_id = mention_ids[0]
        if target_id == uid:
            return _reply_err("Không thể ghép bạn với chính mình!")
        uid1, uid2 = uid, target_id
    else:
        uid1, uid2 = mention_ids[0], mention_ids[1]
        if uid1 == uid2:
            return _reply_err("Cần tag 2 người khác nhau để ghép đôi.")
    def _name_of(u_id: str) -> str:
        try:
            name = self.userName(u_id)
            if name and name not in ("Null", "Người dùng không xác định"):
                return name
        except Exception:
            pass
        try:
            info = self.fetchUserInfo(u_id)
            profile = {}
            if info is not None:
                if hasattr(info, "changed_profiles"):
                    profile = info.changed_profiles.get(str(u_id), {}) or {}
                elif isinstance(info, dict):
                    profile = info.get(str(u_id), {}) or info.get("changed_profiles", {}).get(str(u_id), {}) or {}
            if isinstance(profile, dict):
                name = profile.get("displayName") or profile.get("zaloName") or profile.get("name")
                if name:
                    return str(name)
        except Exception:
            pass
        return u_id
    def _av_of(u_id: str) -> Image.Image:
        url = _get_avatar_url(self, u_id)
        if not url:
            return _default_avatar(AV_RADIUS * 2)
        return _get_cached_avatar(u_id, url, AV_RADIUS * 2)
    name1 = _name_of(uid1)
    name2 = _name_of(uid2)
    av1   = _av_of(uid1)
    av2   = _av_of(uid2)
    pct     = random.randint(1, 100)
    comment = _comment(pct)
    try:
        card = _render_card(name1, av1, name2, av2, pct, comment)
    except Exception as e:
        return _reply_err(f"Lỗi render ảnh: {e}")
    os.makedirs("data/assets/cache/cards", exist_ok=True)
    path = f"data/assets/cache/cards/ghepdoi_{uid}.png"
    try:
        card.save(path, "PNG")
        self.sendLocalImage(
            path, ThreadId, ThreadType,
            message=Message(text="❤️ Ghép đôi thành công!"),
        )
    except Exception as e:
        _reply_err(f"Lỗi gửi ảnh: {e}")
    finally:
        try:
            os.remove(path)
        except Exception:
            pass
dependencies = {
    "name":        "ghepdoi",
    "permission":  0,
    "cooldown":    5,
    "description": "!ghepdoi @tag (ghép bạn với người đó) | !ghepdoi @tag @tag (ghép 2 người đó với nhau)",
    "main":        GhepDoiCommand,
}