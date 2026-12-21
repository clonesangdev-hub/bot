import os
import io
import time
import re
import requests
import hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from datetime import datetime
_FONT_CACHE_DIR = "assets/font/cache"
_VN_FONT_BASE = "https://raw.githubusercontent.com/bettergui/BeVietnamPro/main/fonts/ttf"
_VN_FONT_REG_URL = f"{_VN_FONT_BASE}/BeVietnamPro-Regular.ttf"
_VN_FONT_BOLD_URL = f"{_VN_FONT_BASE}/BeVietnamPro-Bold.ttf"
_FALLBACK_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_FALLBACK_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_FONT_PATH_CACHE = {}
ADMIN_UIDS = [
    "647719623320781871",
    "759990227105301421",
    "2927875191826571661",
]
HIGH_ADMIN_UIDS = [
    "647719623320781871",
]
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
def _fetch_avatar(client, uid: str, size: int):
    avatar_url = None
    try:
        info = client.getUserInfo(uid)
        if info:
            avatar_url = info.get('avatar') or info.get('avatar_25') or info.get('zaloAvatar')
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
    return out
def render_user_card(client, uid: str, name: str, username: str, dob: str, gender: str, phone: str, created: str, last_active: str, out_path: str, is_admin: bool = False, is_high_admin: bool = False):
    W, H = 700, 460
    img = _gradient(W, H, top=(26, 14, 40), bot=(10, 6, 16))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse((-80, -80, 260, 260), fill=(150, 105, 80, 60))
    ld.ellipse((W - 260, H - 200, W + 100, H + 120), fill=(255, 190, 140, 40))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(90)))
    pad = 28
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((pad, pad, W - pad, H - pad), radius=20, fill=(20, 14, 28, 225), outline=(255, 190, 140, 160), width=2)
    f_title = _font(32, True)
    f_label = _font(18, False)
    f_value = _font(20, True)
    f_small = _font(16, False)
    f_admin = _font(22, True)
    if is_high_admin:
        _glow_text(img, (0, 30), "🔥 HIGH ADMIN BOT", f_title, (255, 80, 80), (255, 0, 0), radius=14, alpha=190, center_x=W//2)
    elif is_admin:
        _glow_text(img, (0, 30), "⚡ ADMIN BOT", f_title, (255, 200, 80), (255, 150, 0), radius=14, alpha=190, center_x=W//2)
    else:
        _glow_text(img, (0, 30), "USER PROFILE", f_title, (255, 220, 120), (255, 170, 40), radius=14, alpha=190, center_x=W//2)
    avatar_size = 80
    avatar_img = _fetch_avatar(client, uid, avatar_size)
    ax, ay = pad + 20, pad + 80
    ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
    if is_high_admin:
        ring_color = (255, 50, 50, 220)
    elif is_admin:
        ring_color = (255, 200, 80, 220)
    else:
        ring_color = (255, 190, 140, 220)
    ImageDraw.Draw(ring).ellipse((ax - 3, ay - 3, ax + avatar_size + 3, ay + avatar_size + 3), outline=ring_color, width=3)
    img.alpha_composite(ring.filter(ImageFilter.GaussianBlur(2)))
    img.paste(avatar_img, (ax, ay), avatar_img)
    tx = ax + avatar_size + 20
    d.text((tx, ay + 6), name, font=_font(24, True), fill=(255, 255, 255))
    if is_high_admin:
        d.text((tx, ay + 40), "👑 HIGH ADMIN", font=f_admin, fill=(255, 80, 80))
    elif is_admin:
        d.text((tx, ay + 40), "⚡ ADMIN", font=f_admin, fill=(255, 200, 80))
    info_y = ay + avatar_size + 24
    labels = ["Username:", "Ngày sinh:", "Giới tính:", "Số điện thoại:", "Ngày tạo TK:", "Hoạt động cuối:"]
    values = [username, dob, gender, phone, created, last_active]
    if is_admin or is_high_admin:
        values[3] = "🔒 Ẩn"
    for i, (label, value) in enumerate(zip(labels, values)):
        y = info_y + i * 38
        d.text((pad + 20, y), label, font=f_label, fill=(190, 180, 200))
        if i == 3 and (is_admin or is_high_admin):
            d.text((pad + 200, y), value, font=f_value, fill=(255, 100, 100))
        else:
            d.text((pad + 200, y), value, font=f_value, fill=(255, 255, 255))
    d.text((pad + 20, H - pad - 30), "💎 Bot Taip | i4 v1.0", font=f_small, fill=(150, 145, 160))
    img.convert("RGB").save(out_path, quality=92)
    return W, H
def send_image(client, out_path, thread_id, thread_type, width, height, message_text):
    try:
        img_url = None
        try:
            if hasattr(client, 'uploadImage'):
                res = client.uploadImage(out_path, thread_id, thread_type)
                if isinstance(res, dict):
                    img_url = res.get("normalUrl") or res.get("hdUrl")
                elif isinstance(res, str) and res.startswith("http"):
                    img_url = res
        except:
            pass
        if img_url:
            if hasattr(client, 'sendRemoteImage'):
                return client.sendRemoteImage(img_url, thread_id, thread_type, width=width, height=height, message=message_text)
        else:
            if hasattr(client, 'sendLocalImage'):
                return client.sendLocalImage(out_path, thread_id, thread_type, width=width, height=height, message=message_text)
        client.sendMessage(message_text or "Đã tạo ảnh", thread_id, thread_type)
    except Exception as e:
        client.sendMessage(f"❌ Lỗi gửi ảnh: {str(e)}", thread_id, thread_type)
def format_date(timestamp):
    try:
        if isinstance(timestamp, (int, float)):
            dt = datetime.fromtimestamp(timestamp)
            return dt.strftime("%d-%m-%y/%H:%M")
        return str(timestamp)
    except:
        return str(timestamp)
def get_mitaizl():
    return {
        "i4": {
            "func": run,
            "description": "Tra thông tin người dùng",
            "usage": "{prefix}i4 @tag hoặc {prefix}i4"
        },
        "info4": {
            "func": run,
            "description": "Tra thông tin người dùng",
            "usage": "{prefix}info4 @tag hoặc {prefix}info4"
        }
    }
def run(client, message, data):
    text = message.text or ""
    parts = text.split()
    thread_id = message.thread_id
    thread_type = message.thread_type
    author_id = message.author_id
    try:
        from config import PREFIX
        prefix = PREFIX
    except:
        prefix = "."
    if len(parts) > 1:
        uid_match = re.search(r'@(\d+)', text)
        if uid_match:
            target_uid = uid_match.group(1)
        else:
            client.sendMessage(f"⚠️ Vui lòng tag người cần tra\nVí dụ: {prefix}i4 @tag", thread_id, thread_type)
            return
    else:
        target_uid = author_id
    if target_uid in ADMIN_UIDS or target_uid in HIGH_ADMIN_UIDS:
        client.sendMessage("❌ Không thể tra thông tin admin bot", thread_id, thread_type)
        return
    if target_uid == author_id and (author_id in ADMIN_UIDS or author_id in HIGH_ADMIN_UIDS):
        client.sendMessage("❌ Admin không thể tra thông tin của chính mình", thread_id, thread_type)
        return
    try:
        user_info = client.getUserInfo(target_uid)
        if not user_info:
            client.sendMessage("❌ Không tìm thấy thông tin người dùng", thread_id, thread_type)
            return
        username = user_info.get('username', 'Không có')
        if len(username) > 15:
            username = username[:15] + '...'
        display_name = user_info.get('displayName', 'Không có')
        dob = user_info.get('birthday', 'Không có')
        if dob and isinstance(dob, (int, float)):
            dob = datetime.fromtimestamp(dob).strftime("%d-%m-%Y")
        gender = user_info.get('gender', 'Không có')
        if gender == 0:
            gender = 'Nam'
        elif gender == 1:
            gender = 'Nữ'
        else:
            gender = 'Không xác định'
        created = format_date(user_info.get('createdAt', 'Không có'))
        last_active = format_date(user_info.get('lastActive', 'Không có'))
        phone = user_info.get('phone', 'Không có')
        is_admin = target_uid in ADMIN_UIDS
        is_high_admin = target_uid in HIGH_ADMIN_UIDS
        os.makedirs("data/userinfo", exist_ok=True)
        out_path = f"data/userinfo/{target_uid}_{int(time.time()*1000)}.jpg"
        try:
            w, h = render_user_card(
                client, target_uid, display_name, username, dob, gender,
                phone, created, last_active, out_path, is_admin, is_high_admin
            )
            send_image(client, out_path, thread_id, thread_type, w, h, f"👤 {display_name}")
        except Exception as e:
            client.sendMessage(f"❌ Lỗi tạo ảnh: {str(e)}", thread_id, thread_type)
        finally:
            try:
                if os.path.exists(out_path):
                    os.remove(out_path)
            except:
                pass
    except Exception as e:
        client.sendMessage(f"❌ Lỗi: {str(e)}", thread_id, thread_type)