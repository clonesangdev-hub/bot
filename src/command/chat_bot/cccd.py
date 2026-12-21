from app.core.index import *
import os
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests
import random
import time
import base64
import concurrent.futures
CACHE_PATH = "modules/cache"
FONT_DIR = os.path.join(CACHE_PATH, "font")
FONT_PATH = os.path.join(FONT_DIR, "BeVietnamPro-Bold.ttf")
if not os.path.exists(FONT_DIR):
    os.makedirs(FONT_DIR)
def get_font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except:
        try:
            return ImageFont.truetype("arial.ttf", size)
        except:
            return ImageFont.load_default()
def fetch_image(url):
    if not url:
        return None
    try:
        if url.startswith('data:image'):
            return Image.open(BytesIO(base64.b64decode(url.split(',', 1)[1]))).convert("RGBA")
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, stream=True, timeout=10)
        response.raise_for_status()
        return Image.open(BytesIO(response.content)).convert("RGBA")
    except:
        return None
def draw_centered_text(draw, text, font, center_x, y, color):
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        w = bbox[2] - bbox[0]
    except:
        w = font.getlength(text)
    draw.text((center_x - w / 2, y), text, font=font, fill=color)
def create_fake_cccd(user_name, avatar_url, gender_input):
    W, H = 1000, 630
    bg_color = (210, 235, 245)
    bg = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(bg)
    for i in range(0, W, 25):
        draw.line((i, 160, i + 150, H), fill=(190, 220, 235), width=2)
    draw.ellipse((40, 20, 140, 120), fill=(200, 160, 50))
    draw_centered_text(draw, "★", get_font(60), 90, 30, (255, 0, 0))
    draw_centered_text(draw, "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", get_font(28), 500, 30, (0, 0, 0))
    draw_centered_text(draw, "Độc lập - Tự do - Hạnh phúc", get_font(24), 500, 65, (0, 0, 0))
    draw.line((400, 95, 600, 95), fill=(0, 0, 0), width=2)
    draw_centered_text(draw, "CĂN CƯỚC CÔNG DÂN", get_font(55), 500, 115, (200, 30, 30))
    id_num = f"0{random.randint(10,99)}0{random.randint(10,99)}{random.randint(100000,999999)}"
    draw_centered_text(draw, f"Số: {id_num}", get_font(32), 500, 180, (0, 0, 0))
    QR_SIZE = 100
    QR_X = 860
    QR_Y = 25
    qr_noise = Image.effect_noise((QR_SIZE, QR_SIZE), 50).convert("RGB")
    bg.paste(qr_noise, (QR_X, QR_Y))
    raw_ava = fetch_image(avatar_url)
    if not raw_ava:
        raw_ava = Image.new("RGBA", (300, 400), (128, 128, 128))
    AVA_W, AVA_H = 250, 330
    raw_ava = raw_ava.resize((AVA_W, AVA_H), Image.Resampling.LANCZOS)
    AVA_X, AVA_Y = 50, 230
    bg.paste(raw_ava, (AVA_X, AVA_Y))
    draw.rectangle((AVA_X, AVA_Y, AVA_X + AVA_W, AVA_Y + AVA_H), outline=(150, 150, 150), width=1)
    INFO_X = 330
    START_Y = 240
    LINE_GAP = 55
    label_font = get_font(26)
    value_font = get_font(28)
    name_font = get_font(38)
    places = ["Trại cải tạo", "Biệt Thự 0 Đồng", "Sao Hỏa", "Viện Tâm Thần", "Chủ tịch bải rác", "Nhà Tù Côn Đảo"]
    origins = ["Vũ Trụ", "Sao Kim", "Thùng Rác", "Wakanda", "Làng Lá"]
    place = random.choice(places)
    origin = random.choice(origins)
    dob = f"{random.randint(1,28)}/{random.randint(1,12)}/{random.randint(1995, 2005)}"
    sex = "Nam" if gender_input == 1 else "Nữ"
    if gender_input == 0:
        sex = random.choice(["Nam", "Nữ", "Khác", "Bê Đê"])
    draw.text((INFO_X, START_Y), "Họ và tên:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X + 140, START_Y - 5), user_name.upper(), font=name_font, fill=(200, 30, 30))
    draw.text((INFO_X, START_Y + LINE_GAP), "Ngày sinh:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X + 140, START_Y + LINE_GAP), dob, font=value_font, fill=(0, 0, 0))
    draw.text((INFO_X, START_Y + LINE_GAP * 2), "Giới tính:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X + 130, START_Y + LINE_GAP * 2), sex, font=value_font, fill=(0, 0, 0))
    draw.text((INFO_X + 250, START_Y + LINE_GAP * 2), "Quốc tịch:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X + 400, START_Y + LINE_GAP * 2), "Việt Nam", font=value_font, fill=(0, 0, 0))
    draw.text((INFO_X, START_Y + LINE_GAP * 3), "Quê quán:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X + 140, START_Y + LINE_GAP * 3), origin, font=value_font, fill=(0, 0, 0))
    draw.text((INFO_X, START_Y + LINE_GAP * 4), "Nơi thường trú:", font=label_font, fill=(80, 80, 80))
    draw.text((INFO_X, START_Y + LINE_GAP * 4 + 35), place, font=value_font, fill=(0, 0, 0))
    draw.text((50, 580), "Có giá trị đến: Vô Thời Hạn", font=get_font(22), fill=(0, 0, 0))
    draw.text((W - 300, 580), "CỤC TRƯỞNG CỤC CHÉM GIÓ", font=get_font(20), fill=(0, 0, 0))
    return bg
def _safe_extract_uids(message, data):
    for candidate in (message, data):
        try:
            result = extractUids(candidate)
            if result:
                return result
        except Exception:
            continue
    return []
def CccdCommand(self, message, data, userId, threadId, thread_type):
    target_id = str(userId)
    try:
        mentions = _safe_extract_uids(message, data)
        if mentions:
            target_id = str(mentions[0])
        if hasattr(data, "quote") and data.quote:
            target_id = str(data.quote.ownerId)
    except Exception as e:
        logger.error(f"[CCCD] Lỗi xác định người được tag/quote (bỏ qua, dùng chính người gõ lệnh): {e}")
    try:
        self.sendReaction(data, "💳", threadId, thread_type)
    except Exception as e:
        logger.error(f"[CCCD] Lỗi gửi reaction: {e}")
    try:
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
            owner = getattr(data.quote, "ownerName", None)
            if owner:
                owner_name = str(owner)
        user_name = owner_name or str(
            profile.get("zaloName") or profile.get("displayName") or profile.get("name") or "Công Dân Gương Mẫu"
        )
        avatar_url = str(profile.get("avatar") or profile.get("avatarUrl") or profile.get("avt") or "")
        try:
            gender = int(profile.get("gender", 0))
        except (TypeError, ValueError):
            gender = 0
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(create_fake_cccd, user_name, avatar_url, gender)
            image = future.result()
        os.makedirs(CACHE_PATH, exist_ok=True)
        timestamp = int(time.time())
        img_path = os.path.join(CACHE_PATH, f"cccd_{timestamp}.jpg")
        image.save(img_path, quality=95)
        self.sendLocalImage(img_path, threadId, thread_type, width=1000, height=630, ttl=120000)
        try:
            self.sendReaction(data, "✅", threadId, thread_type)
        except Exception as e:
            logger.error(f"[CCCD] Lỗi gửi reaction: {e}")
        try:
            os.remove(img_path)
        except:
            pass
    except Exception as e:
        logger.error(f"[CCCD] Lỗi tạo ảnh: {e}")
        self.replyMessageStyle(
            f"❌ Lỗi: {str(e)}",
            data, threadId, thread_type, color="r", title="CCCD", userId=userId
        )
dependencies = {
    "name":        "cccd",
    "permission":  0,
    "cooldown":    5,
    "description": "Chế ảnh CCCD (giải trí)",
    "alias":       ["cmnd"],
    "main":        CccdCommand,
}