import os
import json
import uuid
import time
import base64
import random
import urllib.parse
import concurrent.futures
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
import requests
from app.core.index import *
from api.util.Enum import PermissionLevel, MsgStyle
from api.util.msg import Message
from app.module.commandLoader import removeMention

CacheDir = "data/assets/cache/giaykhen"
GIAYKHEN_BG_DIR = "data/assets/cache/giaykhen_bg"
GIAYKHEN_BG_META = "data/assets/cache/giaykhen_bg.json"
os.makedirs(CacheDir, exist_ok=True)

_BOLD_FONTS = [
    "assets/font/BeVietnamPro-Bold.ttf",
    "assets/font/cache/15abd4dec264fb43-BeVietnamPro-Bold.ttf",
    "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
]
_REG_FONTS = [
    "assets/font/BeVietnamPro-Regular.ttf",
    "assets/font/cache/9dbfa4a1d4860ffe-BeVietnamPro-Regular.ttf",
    "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf",
]


def get_font(size: int, bold: bool = True):
    candidates = _BOLD_FONTS if bold else _REG_FONTS
    for p in candidates:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _load_bg_meta() -> dict:
    try:
        if os.path.exists(GIAYKHEN_BG_META):
            with open(GIAYKHEN_BG_META, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _save_bg_meta(meta: dict) -> None:
    os.makedirs(os.path.dirname(GIAYKHEN_BG_META) or ".", exist_ok=True)
    with open(GIAYKHEN_BG_META, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def _get_bg_path(uid) -> str | None:
    entry = _load_bg_meta().get(str(uid))
    if isinstance(entry, dict):
        path = entry.get("path")
        if path and os.path.exists(path):
            return path
    return None


def _extract_reply_image_url(data) -> str | None:
    quote = getattr(data, "quote", None)
    if not quote:
        return None
    raw_attach = getattr(quote, "attach", None)
    if not raw_attach:
        return None
    try:
        attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
        url = (
            attach.get("hdUrl")
            or attach.get("href")
            or attach.get("normalUrl")
            or attach.get("thumbUrl")
        )
        if not url:
            return None
        url = urllib.parse.unquote(str(url).replace("\\/", "/"))
        return url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")
    except Exception:
        return None


def _download_bg(url: str, uid) -> str | None:
    try:
        os.makedirs(GIAYKHEN_BG_DIR, exist_ok=True)
        ext = ".jpg"
        low = url.lower().split("?")[0]
        for cand in (".png", ".jpeg", ".jpg", ".webp"):
            if low.endswith(cand):
                ext = cand
                break
        dst = os.path.join(GIAYKHEN_BG_DIR, f"bg_{uid}{ext}")
        resp = requests.get(url, timeout=20, stream=True)
        resp.raise_for_status()
        with open(dst, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        return dst
    except Exception:
        return None


def fetch_image(url):
    if not url:
        return None
    try:
        if str(url).startswith("data:image"):
            return Image.open(BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGBA")
    except Exception:
        return None


def draw_centered_text(draw, text, font, center_x, y, color):
    bbox = draw.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    draw.text((center_x - w / 2 - bbox[0], y), text, font=font, fill=color)


def fit_text(draw, text, max_width, initial_size, min_size=24, bold=True):
    size = initial_size
    while size >= min_size:
        font = get_font(size, bold=bold)
        bbox = draw.textbbox((0, 0), text, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            return font, text
        size -= 2
    font = get_font(min_size, bold=bold)
    s = text
    while s and (draw.textbbox((0, 0), s + "...", font=font)[2] - draw.textbbox((0, 0), s + "...", font=font)[0]) > max_width:
        s = s[:-1]
    return font, (s.rstrip() + "...") if s else "..."


def wrap_by_width(draw, text, font, max_width, max_lines=3):
    words = " ".join(str(text or "").split()).split(" ")
    if not words or words == [""]:
        return []
    lines = []
    cur = ""
    i = 0
    while i < len(words):
        cand = f"{cur} {words[i]}".strip() if cur else words[i]
        bbox = draw.textbbox((0, 0), cand, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            cur = cand
            i += 1
        else:
            if cur:
                lines.append(cur)
                cur = ""
                if len(lines) == max_lines - 1:
                    rest = " ".join(words[i:])
                    while rest and (draw.textbbox((0, 0), rest + "...", font=font)[2] - draw.textbbox((0, 0), rest + "...", font=font)[0]) > max_width:
                        rest = rest[:-1]
                    lines.append(rest.rstrip() + "..." if rest else "...")
                    return lines
            else:
                lines.append(cand)
                i += 1
                if len(lines) == max_lines:
                    return lines
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def create_certificate(user_name, avatar_url, reason, bg_path=None):
    W, H = 1200, 850
    gold = (212, 160, 23)
    crimson = (190, 32, 32)

    if bg_path and os.path.exists(bg_path):
        try:
            custom = Image.open(bg_path).convert("RGBA")
            bg = ImageOps.fit(custom, (W, H), method=Image.Resampling.LANCZOS)
            scrim = Image.new("RGBA", (W, H), (255, 252, 238, 195))
            bg = Image.alpha_composite(bg, scrim)
        except Exception:
            bg = Image.new("RGBA", (W, H), (255, 253, 240, 255))
    else:
        bg = Image.new("RGBA", (W, H), (255, 253, 240, 255))

    draw = ImageDraw.Draw(bg)
    draw.rectangle((22, 22, W - 22, H - 22), outline=gold, width=14)
    draw.rectangle((46, 46, W - 46, H - 46), outline=crimson, width=3)

    corner = 38
    for cx, cy in ((29, 29), (W - 29, 29), (29, H - 29), (W - 29, H - 29)):
        draw.ellipse((cx - corner // 2, cy - corner // 2, cx + corner // 2, cy + corner // 2), fill=gold)

    # Header
    draw_centered_text(draw, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", get_font(28, bold=True), W / 2, 68, (30, 30, 30))
    draw_centered_text(draw, "Độc lập - Tự do - Hạnh phúc", get_font(23, bold=False), W / 2, 108, (45, 45, 45))
    draw.line((W / 2 - 120, 146, W / 2 + 120, 146), fill=(60, 60, 60), width=2)
    draw_centered_text(draw, "GIẤY KHEN", get_font(86, bold=True), W / 2, 162, crimson)

    # Avatar + Recipient
    CONTENT_Y = 285
    AVA_SIZE = 160
    ava_x = 185
    raw_ava = fetch_image(avatar_url)
    if raw_ava is not None:
        raw_ava = ImageOps.fit(raw_ava, (AVA_SIZE, AVA_SIZE), method=Image.Resampling.LANCZOS)
    else:
        raw_ava = Image.new("RGBA", (AVA_SIZE, AVA_SIZE), (218, 222, 230, 255))
        ad = ImageDraw.Draw(raw_ava)
        init = (str(user_name or "U").strip()[:1] or "U").upper()
        f_init = get_font(66, bold=True)
        ib = ad.textbbox((0, 0), init, font=f_init)
        ad.text(((AVA_SIZE - (ib[2] - ib[0])) // 2 - ib[0], (AVA_SIZE - (ib[3] - ib[1])) // 2 - ib[1]), init, font=f_init, fill=(75, 85, 99))

    scale = 4
    big_mask = Image.new("L", (AVA_SIZE * scale, AVA_SIZE * scale), 0)
    ImageDraw.Draw(big_mask).ellipse((0, 0, AVA_SIZE * scale - 1, AVA_SIZE * scale - 1), fill=255)
    mask = big_mask.resize((AVA_SIZE, AVA_SIZE), Image.Resampling.LANCZOS)
    raw_ava.putalpha(mask)
    bg.alpha_composite(raw_ava, (ava_x, CONTENT_Y))
    draw.ellipse((ava_x - 3, CONTENT_Y - 3, ava_x + AVA_SIZE + 3, CONTENT_Y + AVA_SIZE + 3), outline=gold, width=6)

    text_x = ava_x + AVA_SIZE + 44
    max_name_w = W - 90 - text_x
    draw.text((text_x, CONTENT_Y + 24), "Trao tặng cho:", font=get_font(28, bold=False), fill=(90, 90, 90))
    display_name = str(user_name or "Thành viên").upper()
    name_font, fitted_name = fit_text(draw, display_name, max_name_w, 56, min_size=28, bold=True)
    draw.text((text_x, CONTENT_Y + 68), fitted_name, font=name_font, fill=(20, 20, 20))

    # Reason block
    REASON_Y = 478
    draw_centered_text(draw, "Đã có thành tích xuất sắc:", get_font(28, bold=False), W / 2, REASON_Y, (85, 85, 85))
    reason_font = get_font(38, bold=True)
    lines = wrap_by_width(draw, reason, reason_font, max_width=980, max_lines=3)
    current_y = REASON_Y + 50
    for line in lines:
        draw_centered_text(draw, line, reason_font, W / 2, current_y, (18, 52, 130))
        current_y += 50

    # Footer / Signature + non-overlapping stamp
    FOOTER_Y = 665
    SIGN_X = W - 265
    date_str = f"Ngày {time.strftime('%d')} tháng {time.strftime('%m')} năm {time.strftime('%Y')}"
    draw_centered_text(draw, date_str, get_font(22, bold=False), SIGN_X, FOOTER_Y, (40, 40, 40))
    draw_centered_text(draw, "TM. BAN QUẢN TRỊ", get_font(26, bold=True), SIGN_X, FOOTER_Y + 34, crimson)
    draw_centered_text(draw, "(Đã ký)", get_font(22, bold=False), SIGN_X, FOOTER_Y + 72, (70, 70, 70))

    # Clean rotated red approval stamp placed left of signature so it never collides
    stamp_cx, stamp_cy = 250, 725
    stamp_size = 240
    stamp = Image.new("RGBA", (stamp_size, 110), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    sd.rounded_rectangle((6, 10, stamp_size - 6, 100), radius=14, outline=(220, 38, 38, 215), width=5)
    f_stamp = get_font(34, bold=True)
    sb = sd.textbbox((0, 0), "ĐÃ DUYỆT", font=f_stamp)
    sd.text(((stamp_size - (sb[2] - sb[0])) // 2 - sb[0], (110 - (sb[3] - sb[1])) // 2 - sb[1]), "ĐÃ DUYỆT", font=f_stamp, fill=(220, 38, 38, 215))
    stamp = stamp.rotate(12, resample=Image.Resampling.BICUBIC, expand=True)
    bg.alpha_composite(stamp, (stamp_cx - stamp.width // 2, stamp_cy - stamp.height // 2))

    return bg.convert("RGB")


def GiayKhenCommand(self, message_obj, data, user_id, thread_id, thread_type):
    clean_text = removeMention(self, data) or (getattr(message_obj, "text", "") or "").strip()
    parts = clean_text.split(None, 1)
    content = parts[1].strip() if len(parts) > 1 else ""
    args = content.split()

    # Custom background setup: ,giaykhen bg (reply ảnh) | ,giaykhen bg off
    if args and args[0].lower() == "bg":
        if self.permissionLevel(user_id, thread_id) < PermissionLevel.BOT_ADMIN.value:
            return self.replyMessageStyle(
                "Chỉ Bot Admin trở lên mới được đổi nền giấy khen.",
                data, thread_id, thread_type,
                color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
            )
        bg_arg = args[1].lower() if len(args) > 1 else ""
        meta = _load_bg_meta()
        if bg_arg in ("off", "reset", "clear", "xoa", "xóa"):
            old = meta.pop(str(self.uid), None)
            _save_bg_meta(meta)
            if isinstance(old, dict) and old.get("path"):
                try:
                    os.remove(old["path"])
                except Exception:
                    pass
            return self.replyMessageStyle(
                "Đã gỡ nền tuỳ chỉnh, giấy khen quay về nền mặc định.",
                data, thread_id, thread_type,
                color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
            )
        img_url = _extract_reply_image_url(data)
        if not img_url:
            return self.replyMessageStyle(
                "Vui lòng reply vào 1 ảnh rồi gõ ,giaykhen bg để đặt nền.",
                data, thread_id, thread_type,
                color=MsgStyle.WARNING.value, title=MsgStyle.WARNING.title,
            )
        saved_path = _download_bg(img_url, self.uid)
        if not saved_path:
            return self.replyMessageStyle(
                "Tải ảnh nền thất bại, vui lòng thử lại với ảnh khác.",
                data, thread_id, thread_type,
                color=MsgStyle.ERROR.value, title=MsgStyle.ERROR.title,
            )
        meta[str(self.uid)] = {"path": saved_path, "time": time.time()}
        _save_bg_meta(meta)
        return self.replyMessageStyle(
            "Đã cập nhật nền giấy khen mới thành công!",
            data, thread_id, thread_type,
            color=MsgStyle.SUCCESS.value, title=MsgStyle.SUCCESS.title,
        )

    target_id = user_id
    mentions = getattr(data, "mentions", None) or []
    quoted = getattr(data, "quote", None)
    if mentions:
        target_id = mentions[0].get("uid", user_id)
    elif quoted:
        target_id = getattr(quoted, "ownerId", user_id)
    reason = content

    funny_reasons = [
        "Danh hiệu 'Chúa Tể Bom Hàng' năm nay",
        "Có công gánh team còng cả lưng",
        "Thức khuya dậy trễ, ngủ nướng đệ nhất",
        "Nói đạo lý hay nhất Vịnh Bắc Bộ",
        "Đã cai nghiện trà sữa thành công (1 tiếng)",
        "Thành tích: Ế bền vững 20 năm",
        "Luôn có mặt lúc ăn, vắng mặt lúc làm",
    ]
    if not reason:
        reason = random.choice(funny_reasons)
    if len(reason) > 120:
        reason = reason[:117] + "..."

    self.sendReaction(data, "🏆", thread_id, thread_type, 100000000)
    img_path = None
    try:
        user_name = self.userName(target_id) or "Thành viên"
        avatar_url = ""
        try:
            info = self.fetchUserInfo(target_id)
            profiles = getattr(info, "changed_profiles", {}) or {}
            profile = profiles.get(str(target_id)) or {}
            avatar_url = profile.get("avatar", "") if isinstance(profile, dict) else getattr(profile, "avatar", "")
        except Exception:
            pass
        bg_path = _get_bg_path(self.uid)
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(create_certificate, user_name, avatar_url, reason, bg_path)
            image = future.result()
        img_path = f"{CacheDir}/{uuid.uuid4().hex}.jpg"
        image.save(img_path, quality=95)
        self.sendLocalImage(
            img_path, thread_id, thread_type,
            width=1200, height=850,
            message=Message(text=f"📜 Giấy khen trao tặng: {user_name}"),
        )
        self.sendReaction(data, "✅", thread_id, thread_type, 100000000)
    except Exception as e:
        self.replyMessageStyle(
            f"❌ Lỗi tạo giấy khen: {e}", data, thread_id, thread_type,
            color="r", title="GIẤY KHEN", userId=user_id,
        )
    finally:
        if img_path and os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass


dependencies = {
    "name":        "giaykhen",
    "permission":  0,
    "cooldown":    5,
    "description": "Tạo giấy khen tặng thành viên (giaykhen bg [reply ảnh]: đổi nền | giaykhen bg off: gỡ nền)",
    "alias":       ["bangkhen"],
    "main":        GiayKhenCommand,
}
