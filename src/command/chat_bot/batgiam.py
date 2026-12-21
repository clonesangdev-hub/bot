from app.core.index import *
import os
import time
import random
import datetime as dt
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
FONT_PATH = "modules/cache/font/BeVietnamPro-Bold.ttf"
CRIMES = [
    "Học bài quá nhiều",
    "Spam nhóm quá nhiều",
    "Thức khuya dậy sớm",
    "Ăn cơm không rửa bát",
    "Seen tin nhắn không rep",
    "Hay dỗi người yêu",
    "Cướp trái tim admin",
    "Thở quá to làm ồn",
    "Hack game quá lộ liễu"
]
def fetch_image(url):
    try:
        if not url:
            return None
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        img = Image.open(BytesIO(r.content)).convert("RGB")
        return img
    except:
        return None
def create_prison_image(avatar_url, name, uid):
    W, H = 600, 750
    img = Image.new("RGB", (W, H), (10, 10, 10))
    draw = ImageDraw.Draw(img)
    try:
        f_police = ImageFont.truetype(FONT_PATH, 20)
        f_name   = ImageFont.truetype(FONT_PATH, 55)
        f_date   = ImageFont.truetype(FONT_PATH, 25)
        f_stamp  = ImageFont.truetype(FONT_PATH, 80)
    except:
        f_police = f_name = f_date = f_stamp = ImageFont.load_default()
    avatar = fetch_image(avatar_url)
    if not avatar:
        avatar = Image.new("RGB", (600, 600), (100, 100, 100))
    avatar = avatar.resize((600, 600))
    avatar = ImageEnhance.Brightness(avatar).enhance(0.8)
    img.paste(avatar, (0, 0))
    bar_width = 15
    bar_spacing = 90
    for x in range(bar_spacing // 2, W, bar_spacing):
        draw.rectangle([x, 0, x + bar_width, 600], fill=(50, 50, 50))
        draw.rectangle([x + 2, 0, x + 5, 600], fill=(90, 90, 90))
    draw.rectangle([0, 600, W, H], fill=(20, 20, 20))
    draw.rectangle([0, 600, W, 604], fill=(150, 0, 0))
    txt_police = "POLICE DEPARTMENT"
    tw_police = draw.textlength(txt_police, font=f_police)
    draw.text(((W - tw_police) // 2, 620), txt_police, fill=(150, 150, 150), font=f_police)
    name = name.upper()
    if len(name) > 15:
        name = name[:12] + "..."
    tw_name = draw.textlength(name, font=f_name)
    draw.text(((W - tw_name) // 2, 650), name, fill=(255, 255, 255), font=f_name)
    date_str = dt.datetime.now().strftime("DATE: %d/%m/%Y")
    tw_date = draw.textlength(date_str, font=f_date)
    draw.text(((W - tw_date) // 2, 710), date_str, fill=(200, 50, 50), font=f_date)
    stamp_layer = Image.new('RGBA', (500, 250), (0, 0, 0, 0))
    stamp_draw = ImageDraw.Draw(stamp_layer)
    stamp_text = "BẮT GIỮ"
    color_stamp = (220, 50, 50, 200)
    stamp_w = draw.textlength(stamp_text, font=f_stamp) + 60
    stamp_h = 130
    cx, cy = 250, 125
    left, top, right, bottom = cx - stamp_w/2, cy - stamp_h/2, cx + stamp_w/2, cy + stamp_h/2
    stamp_draw.rectangle([left, top, right, bottom], outline=color_stamp, width=8)
    stamp_draw.rectangle([left+5, top+5, right-5, bottom-5], outline=color_stamp, width=3)
    sw = stamp_draw.textlength(stamp_text, font=f_stamp)
    stamp_draw.text((cx - sw/2, cy - 50), stamp_text, fill=color_stamp, font=f_stamp)
    rotated_stamp = stamp_layer.rotate(25, expand=1, resample=Image.BICUBIC)
    sx, sy = rotated_stamp.size
    img.paste(rotated_stamp, ((W - sx) // 2, (600 - sy) // 2), rotated_stamp)
    return img
def _safe_extract_uids(message, data):
    for candidate in (message, data):
        try:
            result = extractUids(candidate)
            if result:
                return result
        except Exception:
            continue
    return []
def _safe_send_local_image(self, data, path, threadId, thread_type, userId, caption, **kwargs):
    for build_caption in (lambda: Message(text=caption), lambda: caption):
        try:
            self.sendLocalImage(path, threadId, thread_type, message=build_caption(), **kwargs)
            return True
        except Exception as e:
            logger.error(f"[BATGIAM] sendLocalImage với caption kiểu {type(build_caption()).__name__} lỗi: {e}")
    try:
        self.sendLocalImage(path, threadId, thread_type, **kwargs)
        self.replyMessageStyle(caption, data, threadId, thread_type, color="gr", title="BẮT GIAM", userId=userId)
        return True
    except Exception as e:
        logger.error(f"[BATGIAM] Gửi ảnh (không caption) cũng lỗi: {e}")
        return False
def BatgiamCommand(self, message, data, userId, threadId, thread_type):
    try:
        text = message if isinstance(message, str) else (getattr(message, "text", "") or "")
        parts = text.split()
        target_id = str(userId)
        try:
            mentions = _safe_extract_uids(message, data)
            if mentions:
                target_id = str(mentions[0])
            elif hasattr(data, "quote") and data.quote:
                target_id = str(data.quote.ownerId)
        except Exception as e:
            logger.error(f"[BATGIAM] Lỗi xác định người được tag/quote (bỏ qua, dùng chính người gõ lệnh): {e}")
        user_info = None
        try:
            user_info = self.fetchUserInfo(target_id)
        except Exception:
            pass
        profile = {}
        if user_info:
            if hasattr(user_info, "changed_profiles"):
                profile = user_info.changed_profiles.get(str(target_id), {})
            elif isinstance(user_info, dict):
                profile = (
                    user_info.get(str(target_id)) or
                    user_info.get(int(target_id) if str(target_id).isdigit() else target_id) or
                    next(iter(user_info.values()), {})
                )
                if not isinstance(profile, dict):
                    profile = {}
        owner_name = None
        if hasattr(data, "quote") and data.quote:
            owner_name = getattr(data.quote, "ownerName", None)
        name = str(owner_name or profile.get('zaloName') or profile.get('displayName') or profile.get('name') or 'UNKNOWN')
        avatar = str(profile.get('avatar') or profile.get('avatarUrl') or profile.get('avt') or '')
        if len(parts) > 1 and not mentions:
            crime = " ".join(parts[1:])
        elif len(parts) > 2 and mentions:
            crime = random.choice(CRIMES)
        else:
            crime = random.choice(CRIMES)
        img = create_prison_image(avatar, name, target_id)
        os.makedirs("modules/cache", exist_ok=True)
        path = f"modules/cache/batgiam_{int(time.time())}.jpg"
        img.save(path, quality=95)
        msg_content = f"👮 Cảnh sát đã bắt giữ đối tượng: {name}!\n⚖️ Tội danh: {crime}"
        _safe_send_local_image(self, data, path, threadId, thread_type, userId, msg_content)
        try:
            os.remove(path)
        except:
            pass
    except Exception as e:
        logger.error(f"[BATGIAM] Lỗi: {e}")
        self.replyMessageStyle(
            f"❌ Lỗi khi tạo ảnh bắt giam: {str(e)[:100]}",
            data, threadId, thread_type, color="r", title="BẮT GIAM", userId=userId
        )
dependencies = {
    "name":        "batgiam",
    "permission":  0,
    "cooldown":    5,
    "description": "Lệnh bắt giam vào tù (troll)",
    "alias":       ["batgiu", "prison"],
    "main":        BatgiamCommand,
}