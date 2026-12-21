from app.core.index import *
import os
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import requests
import textwrap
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
def create_breaking_news(avatar_url, headline):
    W, H = 1280, 720
    bg = fetch_image(avatar_url)
    if not bg:
        bg = Image.new("RGB", (W, H), (50, 50, 50))
    else:
        bg = bg.convert("RGB")
        img_ratio = bg.width / bg.height
        target_ratio = W / H
        if img_ratio > target_ratio:
            new_height = H
            new_width = int(img_ratio * H)
            bg = bg.resize((new_width, new_height), Image.Resampling.LANCZOS)
            left = (new_width - W) // 2
            bg = bg.crop((left, 0, left + W, H))
        else:
            new_width = W
            new_height = int(W / img_ratio)
            bg = bg.resize((new_width, new_height), Image.Resampling.LANCZOS)
            top = (new_height - H) // 2
            bg = bg.crop((0, top, W, top + H))
    draw = ImageDraw.Draw(bg)
    BAR_H = 190
    draw.rectangle((0, H - BAR_H, W, H), fill=(180, 0, 0))
    TICKER_H = 45
    draw.rectangle((0, H - TICKER_H, W, H), fill=(255, 200, 0))
    draw.rectangle((40, 40, 160, 90), fill=(200, 0, 0))
    draw_centered_text(draw, "LIVE ●", get_font(30), 100, 50, (255, 255, 255))
    current_time = time.strftime("%H:%M")
    draw.rectangle((W - 150, 40, W - 40, 90), fill=(0, 0, 0, 150))
    draw_centered_text(draw, current_time, get_font(30), W - 95, 50, (255, 255, 255))
    LABEL_W, LABEL_H = 350, 50
    label_y = H - BAR_H - LABEL_H + 10
    draw.rectangle((40, label_y, 40 + LABEL_W, label_y + LABEL_H), fill=(220, 0, 0))
    draw_centered_text(draw, "BREAKING NEWS", get_font(30), 40 + LABEL_W / 2, label_y + 8, (255, 255, 255))
    safe_zone_top = H - BAR_H
    safe_zone_bottom = H - TICKER_H
    center_y_zone = (safe_zone_top + safe_zone_bottom) / 2
    text_color = (255, 255, 255)
    headline_u = headline.upper()
    if len(headline) < 25:
        font = get_font(70)
        draw_centered_text(draw, headline_u, font, W / 2, center_y_zone - 35, text_color)
    elif len(headline) < 50:
        font = get_font(50)
        lines = textwrap.wrap(headline_u, width=35)
        line_height = 55
        total_h = len(lines) * line_height
        start_y = center_y_zone - (total_h / 2) - 10
        for line in lines:
            draw_centered_text(draw, line, font, W / 2, start_y, text_color)
            start_y += line_height
    else:
        font = get_font(42)
        lines = textwrap.wrap(headline_u, width=45)
        if len(lines) > 2:
            lines = lines[:2]
            lines[1] += "..."
        line_height = 48
        total_h = len(lines) * line_height
        start_y = center_y_zone - (total_h / 2) - 10
        for line in lines:
            draw_centered_text(draw, line, font, W / 2, start_y, text_color)
            start_y += line_height
    tickers = [
        "Não ấu dâm già trẻ lớn bé gì cũng không tha.",
        "Người yêu cũ nhắn tin xin quay lại sau khi xem bản tin này.",
        "Thích móc lồn bé lớp 6.",
        "Súc vật gay lọ,wibu,ấm dâu đéo còn gì để tả.",
        "Dự báo thời tiết: Mưa to ở trong lòng người cô đơn."
    ]
    ticker_text = f"CẬP NHẬT: {random.choice(tickers)}   ***   TIN NÓNG: {random.choice(tickers)}"
    ticker_y = H - TICKER_H + 8
    draw.text((20, ticker_y), ticker_text, font=get_font(24), fill=(0, 0, 0))
    LOGO_SIZE = 110
    logo_x = W - 150
    logo_y = H - BAR_H - 40
    draw.ellipse((logo_x, logo_y, logo_x + LOGO_SIZE, logo_y + LOGO_SIZE), fill=(255, 255, 255))
    draw.ellipse((logo_x + 5, logo_y + 5, logo_x + LOGO_SIZE - 5, logo_y + LOGO_SIZE - 5), outline=(0, 0, 150), width=4)
    draw_centered_text(draw, "TV", get_font(45), logo_x + LOGO_SIZE // 2, logo_y + 30, (0, 0, 150))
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
def _extract_headline(message, data, has_mention):
    full_text = ""
    if isinstance(message, str):
        full_text = message
    else:
        full_text = str(getattr(message, "text", "") or "")
    if not full_text:
        full_text = str(getattr(data, "text", "") or getattr(data, "content", "") or "")
    words = full_text.strip().split()
    if not words:
        return ""
    words = words[1:]
    if has_mention:
        while words and words[0].startswith("@"):
            words.pop(0)
    return " ".join(words).strip()
def NewsCommand(self, message, data, userId, threadId, thread_type):
    target_id = str(userId)
    headline = ""
    try:
        mentions = _safe_extract_uids(message, data)
        has_mention = bool(mentions)
        if mentions:
            target_id = str(mentions[0])
        elif hasattr(data, "quote") and data.quote:
            target_id = str(data.quote.ownerId)
        headline = _extract_headline(message, data, has_mention)
    except Exception as e:
        logger.error(f"[NEWS] Lỗi phân tích nội dung lệnh: {e}")
    funny_headlines = [
        "Thanh niên bị bắt vì quá đẹp trai",
        "Phát hiện đối tượng trốn trại tâm thần",
        "Người đàn ông giàu nhất xóm vừa bị mất dép",
        "Nghi vấn hack map trong game Liên Quân",
        "Súc vật gay lọ đò đút vô thằng bạn thân",
        "Truy nã đặc biệt ấm dâu bé gái lớp 7"
    ]
    if not headline:
        headline = random.choice(funny_headlines)
    try:
        self.sendReaction(data, "📺", threadId, thread_type)
    except Exception as e:
        logger.error(f"[NEWS] Lỗi gửi reaction: {e}")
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
        avatar_url = str(profile.get("avatar") or profile.get("avatarUrl") or profile.get("avt") or "")
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(create_breaking_news, avatar_url, headline)
            image = future.result()
        os.makedirs(CACHE_PATH, exist_ok=True)
        timestamp = int(time.time())
        img_path = os.path.join(CACHE_PATH, f"news_{timestamp}.jpg")
        image.save(img_path, quality=95)
        self.sendLocalImage(img_path, threadId, thread_type, width=1280, height=720, ttl=120000)
        try:
            self.sendReaction(data, "✅", threadId, thread_type)
        except Exception as e:
            logger.error(f"[NEWS] Lỗi gửi reaction: {e}")
        try:
            os.remove(img_path)
        except:
            pass
    except Exception as e:
        logger.error(f"[NEWS] Lỗi tạo ảnh: {e}")
        self.replyMessageStyle(
            f"❌ Lỗi: {str(e)}",
            data, threadId, thread_type, color="r", title="BẢN TIN", userId=userId
        )
dependencies = {
    "name":        "news",
    "permission":  0,
    "cooldown":    5,
    "description": "Chế ảnh Fake News (giải trí)",
    "alias":       ["thoisu", "fakenews"],
    "main":        NewsCommand,
}