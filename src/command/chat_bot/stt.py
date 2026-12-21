import os
import random
import time
import threading
from io import BytesIO
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from app.core.index import *
CACHE_DIR = "assets/cache"
STATUS_CHAR_MAX = 600
BG_TOP = (13, 17, 28)
BG_BOT = (8, 10, 18)
BLOB_COLORS = [
    (120, 170, 255, 60),
    (190, 120, 255, 55),
    (120, 255, 200, 50),
]
BLOB_BLUR = 180
TEXT_SHADOW_COLOR = (0, 0, 20)
TEXT_SHADOW_ALPHA = 200
TEXT_SHADOW_BLUR = 14
TEXT_SHADOW_OFFSET = (-4, -8)
_BOLD_CANDIDATES = [
    "assets/font/cache/15abd4dec264fb43-BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "src/command/chat_bot/cache/font/BeVietnamPro-Bold.ttf",
]
_REGULAR_CANDIDATES = [
    "assets/font/cache/9dbfa4a1d4860ffe-BeVietnamPro-Regular.ttf",
    "modules/cache/font/Roboto-Regular.ttf",
]
_SYS_FALLBACKS = [
    "/system/fonts/Roboto-Regular.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
def _load_font(size, bold=True):
    candidates = (_BOLD_CANDIDATES if bold else _REGULAR_CANDIDATES) + _SYS_FALLBACKS
    for path in candidates:
        try:
            if path and os.path.exists(path):
                return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()
def _text_width(text, draw, font):
    return draw.textlength(text, font=font)
def _pick_canvas_size(char_count):
    if char_count <= 80:
        return 2400, 1600
    elif char_count <= 200:
        return 2800, 2000
    else:
        return 3200, 2400
def _build_bg(w, h):
    img = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=(
            int(BG_TOP[0] * (1 - t) + BG_BOT[0] * t),
            int(BG_TOP[1] * (1 - t) + BG_BOT[1] * t),
            int(BG_TOP[2] * (1 - t) + BG_BOT[2] * t),
            255,
        ))
    blob_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob_layer)
    for _ in range(12):
        c = random.choice(BLOB_COLORS)
        rad = random.randint(400, 900)
        x = random.randint(-rad // 2, w)
        y = random.randint(-rad // 2, h)
        bd.ellipse((x, y, x + rad, y + rad), fill=c)
    img.alpha_composite(blob_layer.filter(ImageFilter.GaussianBlur(BLOB_BLUR)))
    return img
def _circle_mask(size):
    s4 = size * 4
    mask = Image.new("L", (s4, s4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, s4, s4), fill=255)
    return mask.resize((size, size), Image.LANCZOS)
def _load_avatar(url, size, timeout=10):
    blank = Image.new("RGBA", (size, size), (50, 70, 150, 255))
    if not url or not isinstance(url, str):
        return blank
    if not (url.startswith("http://") or url.startswith("https://")):
        return blank
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or not r.content:
            return blank
        im = Image.open(BytesIO(r.content)).convert("RGBA")
        return im.resize((size, size), Image.LANCZOS)
    except Exception:
        return blank
def _wrap_text(text, draw, font, max_w):
    if not text:
        return []
    lines = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        words = paragraph.split(" ")
        current = ""
        for w in words:
            test = w if not current else current + " " + w
            if _text_width(test, draw, font) <= max_w:
                current = test
                continue
            if current:
                lines.append(current)
                current = ""
            if _text_width(w, draw, font) > max_w:
                chunk = ""
                for ch in w:
                    if _text_width(chunk + ch, draw, font) > max_w:
                        if chunk:
                            lines.append(chunk)
                        chunk = ch
                    else:
                        chunk += ch
                if chunk:
                    current = chunk
            else:
                current = w
        if current:
            lines.append(current)
    return lines
def _fit_font(text, safe_w, safe_h):
    for size in range(140, 28, -6):
        font = _load_font(size, bold=True)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        lines = _wrap_text(text, d, font, safe_w)
        if not lines:
            continue
        line_h = int(size * 1.4)
        if len(lines) * line_h <= safe_h:
            return font, lines, line_h
    font = _load_font(30, bold=True)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lines = _wrap_text(text, d, font, safe_w)
    return font, lines, int(30 * 1.4)
def _pil_baseline(font_size):
    return int(font_size * 0.78)
def _draw_text_with_shadow(img, text, x, y_baseline, font, text_color=(255, 255, 255)):
    w, h = img.size
    ascent = _pil_baseline(font.size)
    y_top = y_baseline - ascent
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.text((x, y_top), text, font=font, fill=(*TEXT_SHADOW_COLOR, TEXT_SHADOW_ALPHA))
    img.alpha_composite(
        shadow.filter(ImageFilter.GaussianBlur(TEXT_SHADOW_BLUR)),
        TEXT_SHADOW_OFFSET,
    )
    draw = ImageDraw.Draw(img)
    draw.text((x, y_top), text, font=font, fill=text_color)
def run_stt_task(this, message, data, userId, threadId, type):
    try:
        raw_text = str(getattr(message, "text", "") or "").strip()
        cmd_token = raw_text.split()[0] if raw_text else "stt"
        if not raw_text:
            return this.sendMWarning(f"Cú pháp: {cmd_token} nội dung status", userId, threadId, type)
        author_name = ""
        author_avatar = ""
        status_text = raw_text
        uids = extractUids(data) or []
        if uids:
            target_uid = uids[0]
            mentions = data.get("mentions") if isinstance(data, dict) else (getattr(data, "mentions", None) or [])
            if mentions:
                for m in mentions:
                    pos = m.get("pos", 0)
                    length = m.get("len", 0)
                    if pos >= 0 and length > 0:
                        status_text = status_text[:pos] + status_text[pos + length:]
                status_text = "\n".join(" ".join(line.split()) for line in status_text.split("\n"))
        else:
            target_uid = userId
        profile = {}
        try:
            info = this.fetchUserInfo(target_uid)
            if info is not None:
                if hasattr(info, "changed_profiles"):
                    profile = info.changed_profiles.get(str(target_uid), {}) or {}
                elif isinstance(info, dict):
                    profile = info.get(str(target_uid), {}) or {}
        except Exception:
            profile = {}
        if not isinstance(profile, dict):
            profile = {}
        author_name = profile.get("displayName") or profile.get("zaloName") or ""
        try:
            av_info = this.getAvatar(target_uid)
            if isinstance(av_info, dict):
                author_avatar = av_info.get("bk_full_avatar") or av_info.get("avatar") or av_info.get("thumbSrc") or ""
        except Exception:
            author_avatar = ""
        if not author_name:
            author_name = str(target_uid)
        status_text = status_text.strip()
        tokens = status_text.split(maxsplit=1)
        if tokens and tokens[0].lower().endswith("stt"):
            status_text = tokens[1].strip() if len(tokens) > 1 else ""
        if not status_text:
            return this.sendMWarning(f"Cú pháp: {cmd_token} nội dung status", userId, threadId, type)
        char_count = len(status_text)
        if char_count > STATUS_CHAR_MAX:
            status_text = status_text[:STATUS_CHAR_MAX]
            char_count = STATUS_CHAR_MAX
        w, h = _pick_canvas_size(char_count)
        img = _build_bg(w, h)
        safe_w = int(w * 0.85)
        safe_h = int(h * 0.78)
        font, lines, line_h = _fit_font(status_text, safe_w, safe_h)
        total_h = len(lines) * line_h
        start_y = (h - total_h) // 2 + line_h // 2
        draw = ImageDraw.Draw(img)
        cur_y = start_y
        for ln in lines:
            ln_w = _text_width(ln, draw, font)
            x = (w - ln_w) // 2
            _draw_text_with_shadow(img, ln, x, cur_y, font)
            cur_y += line_h
        av_size = 100
        margin = 70
        av_x = margin
        av_y = h - margin - av_size
        av_img = _load_avatar(author_avatar, av_size)
        av_mask = _circle_mask(av_size)
        av_shadow = Image.new("RGBA", (av_size + 40, av_size + 40), (0, 0, 0, 0))
        ImageDraw.Draw(av_shadow).ellipse(
            (20, 20, 20 + av_size, 20 + av_size),
            fill=(0, 0, 20, 200),
        )
        av_shadow = av_shadow.filter(ImageFilter.GaussianBlur(12))
        img.alpha_composite(av_shadow, (av_x - 20, av_y - 20 + 8))
        img.paste(av_img, (av_x, av_y), av_mask)
        ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(ring)
        cx = av_x + av_size // 2
        cy = av_y + av_size // 2
        r = av_size // 2
        rd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 255, 255, 180), width=3)
        img.alpha_composite(ring.filter(ImageFilter.GaussianBlur(1.5)))
        name_y_baseline = av_y + av_size // 2 + 18
        name_font = _load_font(56, bold=True)
        text_x = av_x + av_size + 30
        max_name_w = w - text_x - margin
        clipped = author_name
        if draw.textlength(clipped, font=name_font) > max_name_w:
            avail = max_name_w - draw.textlength("...", font=name_font)
            for i in range(len(clipped)):
                if draw.textlength(clipped[:i + 1], font=name_font) > avail:
                    clipped = clipped[:i] + "..."
                    break
        _draw_text_with_shadow(img, clipped, text_x, name_y_baseline, name_font)
        final = Image.new("RGB", (w, h), (12, 12, 12))
        final.paste(img, mask=img.split()[-1])
        os.makedirs(CACHE_DIR, exist_ok=True)
        timestamp = int(time.time() * 1000)
        out_path = os.path.join(CACHE_DIR, f"stt_{timestamp}.jpg")
        final.save(out_path, "JPEG", quality=92)
        upload_res = this._uploadImage(out_path, threadId, type)
        img_url = None
        if isinstance(upload_res, dict):
            img_url = upload_res.get("hdUrl") or upload_res.get("normalUrl")
        if img_url:
            this.sendRemoteImage(
                img_url, threadId, type,
                width=w, height=h,
                message=Message(text=""), ttl=0,
            )
        else:
            this.sendLocalImage(out_path, threadId, type, width=w, height=h, message=None, ttl=0)
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
    except Exception as e:
        this.sendMFailed(f"Lỗi: {e}", userId, threadId, type)
def handle_stt(this, message, data, userId, threadId, type):
    threading.Thread(target=run_stt_task, args=(this, message, data, userId, threadId, type), daemon=True).start()
    return
dependencies = {
    "name": "stt",
    "permission": 0,
    "description": "Tạo ảnh status/story",
    "cooldown": 5,
    "main": handle_stt,
}