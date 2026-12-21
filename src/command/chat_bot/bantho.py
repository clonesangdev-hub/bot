from app.core.index import *
import os
import random
import re
import math
import time
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
import requests
import base64
FONT_DIR = "modules/cache/font/"
FONT_TITLE = os.path.join(FONT_DIR, "BeVietnamPro-Bold.ttf")
FONT_NAME = os.path.join(FONT_DIR, "BeVietnamPro-Bold.ttf")
FONT_NORMAL = os.path.join(FONT_DIR, "BeVietnamPro-Regular.ttf")
FONT_DECOR = os.path.join(FONT_DIR, "BeVietnamPro-Italic.ttf")
def get_safe_font(font_path, size, fallback="arial.ttf"):
    try:
        if os.path.exists(font_path):
            return ImageFont.truetype(font_path, size)
        return ImageFont.truetype(fallback, size)
    except:
        return ImageFont.load_default()
def fetch_image(url):
    if not url:
        return None
    try:
        if url.startswith('data:image'):
            header, encoded_data = url.split(',', 1)
            decoded_data = base64.b64decode(encoded_data)
            return Image.open(BytesIO(decoded_data)).convert("RGBA")
        r = requests.get(url, timeout=10)
        return Image.open(BytesIO(r.content)).convert("RGBA")
    except:
        return None
def create_gray_background_altar():
    width, height = 800, 600
    img = Image.new('RGB', (width, height), (230, 230, 230))
    draw = ImageDraw.Draw(img, 'RGBA')
    for y in range(height):
        shade = int(15 * (y / height))
        r = 230 - shade
        g = 230 - shade
        b = 230 - shade
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    for _ in range(300):
        x = random.randint(0, width-1)
        y = random.randint(0, height-1)
        alpha = random.randint(5, 15)
        size = random.randint(1, 2)
        draw.ellipse([x, y, x+size, y+size],
                    fill=(220, 220, 220, alpha))
    shadow_layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    altar_area = (150, 80, 650, 450)
    shadow_blur = 15
    for i in range(shadow_blur):
        alpha = int(10 * (1 - i/shadow_blur))
        current_rect = (
            altar_area[0] - i,
            altar_area[1] - i,
            altar_area[2] + i,
            altar_area[3] + i
        )
        shadow_draw.rounded_rectangle(current_rect, radius=20,
                                    fill=(0, 0, 0, alpha))
    img = Image.alpha_composite(img.convert('RGBA'), shadow_layer)
    draw = ImageDraw.Draw(img, 'RGBA')
    altar_bg_color = (245, 240, 235, 255)
    draw.rounded_rectangle(altar_area, radius=20, fill=altar_bg_color)
    border_color = (180, 160, 140, 255)
    border_width = 2
    draw.rounded_rectangle(altar_area, radius=20,
                          outline=border_color, width=border_width)
    return img, altar_area
def create_small_incense_burner():
    width, height = 120, 100
    burner = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(burner)
    bronze_dark = (120, 70, 30, 255)
    bronze_medium = (150, 90, 40, 255)
    bronze_light = (180, 110, 50, 255)
    draw.ellipse([40, 70, 80, 85], fill=bronze_dark)
    draw.ellipse([35, 50, 85, 75], fill=bronze_medium)
    draw.ellipse([30, 40, 90, 65], fill=bronze_light)
    pattern_color = (200, 150, 80, 180)
    for i in range(6):
        angle = math.radians(i * 60)
        x = 60 + int(20 * math.cos(angle))
        y = 57 + int(10 * math.sin(angle))
        draw.ellipse([x-2, y-2, x+2, y+2], fill=pattern_color)
    return burner
def draw_small_burning_incense(draw, burner_pos, altar_area):
    burner_center_x = burner_pos[0] + 60
    burner_top_y = burner_pos[1] + 40
    incense_sticks = []
    for i in range(3):
        if i == 0:
            angle = math.radians(-10)
        elif i == 1:
            angle = math.radians(0)
        else:
            angle = math.radians(10)
        base_x = burner_center_x + (i-1) * 15
        base_y = burner_top_y
        incense_sticks.append({
            'base_x': base_x,
            'base_y': base_y,
            'angle': angle,
            'height': 70
        })
    for stick in incense_sticks:
        base_x = stick['base_x']
        base_y = stick['base_y']
        angle = stick['angle']
        height = stick['height']
        tip_x = base_x + int(height * math.sin(angle))
        tip_y = base_y - int(height * math.cos(angle))
        stick_width = 2
        for i in range(stick_width):
            offset = i - stick_width//2
            draw.line([(base_x + int(offset * math.cos(angle)), base_y + int(offset * math.sin(angle))),
                      (tip_x + int(offset * math.cos(angle)), tip_y + int(offset * math.sin(angle)))],
                     fill=(255, 140, 0, 220), width=1)
        burn_length = 12
        burn_tip_x = tip_x + int(burn_length * math.sin(angle))
        burn_tip_y = tip_y - int(burn_length * math.cos(angle))
        for i in range(3, 0, -1):
            current_length = burn_length * i // 3
            current_x = tip_x + int(current_length * math.sin(angle))
            current_y = tip_y - int(current_length * math.cos(angle))
            alpha = 150 + i * 35
            if i == 3:
                color = (255, 50, 0, alpha)
            elif i == 2:
                color = (255, 100, 0, alpha)
            else:
                color = (255, 180, 0, alpha)
            draw.line([(tip_x, tip_y), (current_x, current_y)],
                     fill=color, width=2)
        flame_size = 6
        flame_x = burn_tip_x
        flame_y = burn_tip_y
        draw.ellipse([flame_x-1, flame_y-2, flame_x+1, flame_y],
                    fill=(255, 255, 200, 220))
        for i in range(flame_size, 0, -2):
            alpha = int(180 * (i/flame_size))
            if i > flame_size * 0.7:
                color = (255, 255, 100, alpha)
            elif i > flame_size * 0.4:
                color = (255, 150, 50, alpha)
            else:
                color = (255, 80, 0, alpha)
            draw.ellipse([flame_x-i, flame_y-i*1.5,
                         flame_x+i, flame_y+i//2],
                        fill=color)
        smoke_height = 15
        smoke_start_y = flame_y - flame_size//2
        for i in range(smoke_height):
            smoke_y = smoke_start_y - i
            smoke_radius = 2 + i//4
            smoke_alpha = int(80 * (1 - i/smoke_height) ** 0.5)
            offset_x = random.randint(-i//3, i//3)
            draw.ellipse([flame_x + offset_x - smoke_radius,
                         smoke_y - smoke_radius//2,
                         flame_x + offset_x + smoke_radius,
                         smoke_y + smoke_radius//2],
                        fill=(200, 200, 200, smoke_alpha))
    return burner_center_x, burner_top_y
def create_photo_frame(avatar_image):
    frame_width, frame_height = 220, 280
    avatar = avatar_image.copy()
    avatar.thumbnail((frame_width - 20, frame_height - 20), Image.LANCZOS)
    frame = Image.new('RGBA', (frame_width, frame_height), (0, 0, 0, 0))
    frame_draw = ImageDraw.Draw(frame)
    frame_color = (101, 67, 33, 255)
    frame_inner_color = (139, 90, 43, 255)
    frame_draw.rounded_rectangle([0, 0, frame_width, frame_height],
                                radius=10, fill=frame_color)
    frame_draw.rounded_rectangle([5, 5, frame_width-5, frame_height-5],
                                radius=8, fill=frame_inner_color)
    frame_draw.rounded_rectangle([2, 2, frame_width-2, frame_height-2],
                                radius=9, outline=(255, 215, 0, 200), width=2)
    avatar_x = (frame_width - avatar.width) // 2
    avatar_y = (frame_height - avatar.height) // 2
    avatar_sepia = avatar.convert('RGB')
    width, height = avatar_sepia.size
    pixels = avatar_sepia.load()
    for py in range(height):
        for px in range(width):
            r, g, b = pixels[px, py]
            tr = int(0.393 * r + 0.769 * g + 0.189 * b)
            tg = int(0.349 * r + 0.686 * g + 0.168 * b)
            tb = int(0.272 * r + 0.534 * g + 0.131 * b)
            pixels[px, py] = (
                min(255, tr),
                min(255, tg),
                min(255, tb)
            )
    avatar_sepia = avatar_sepia.convert('RGBA')
    avatar_mask = Image.new('L', avatar_sepia.size, 0)
    mask_draw = ImageDraw.Draw(avatar_mask)
    mask_draw.rounded_rectangle([0, 0, avatar_sepia.width, avatar_sepia.height],
                               radius=5, fill=255)
    avatar_sepia.putalpha(avatar_mask)
    frame.paste(avatar_sepia, (avatar_x, avatar_y), avatar_sepia)
    shadow = Image.new('RGBA', (frame_width, frame_height), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    for i in range(3):
        alpha = int(40 * (1 - i/3))
        shadow_draw.rounded_rectangle([i, i, frame_width-i, frame_height-i],
                                     radius=10, outline=(0, 0, 0, alpha), width=1)
    frame = Image.alpha_composite(frame, shadow)
    return frame
def generate_random_death_date():
    year = random.randint(2024, 2100)
    month = random.randint(1, 12)
    if month == 2:
        day = random.randint(1, 29) if (year % 4 == 0) else random.randint(1, 28)
    elif month in [4, 6, 9, 11]:
        day = random.randint(1, 30)
    else:
        day = random.randint(1, 31)
    month_names = ["01", "02", "03", "04", "05", "06",
                   "07", "08", "09", "10", "11", "12"]
    return f"{day:02d}/{month_names[month-1]}/{year}"
def get_random_death_reason():
    reasons = [
        "Ra đi trong giấc ngủ ngàn thu",
        "Quá đẹp trai nên bị thiên đình triệu hồi",
        "Tự sướng quá liều với gương",
        "Cười vỡ bụng khi xem hài",
        "Ăn mì tôm 30 ngày liên tục",
        "Đá bóng vào cột điện",
        "Thử làm phù thủy tập sự",
        "Nuốt bàn chải đánh răng thông minh",
        "Đu trend TikTok nhảy cầu",
        "Cố chứng minh mình có siêu năng lực",
        "Tập bay từ tầng 2",
        "Uống nước hoa thay nước lọc",
        "Đấm gương vì không đẹp bằng ảnh filter",
        "Ăn thử cục pin để xem có sạc được không",
        "Đi xe đạp xuống cầu thang"
    ]
    return random.choice(reasons)
def draw_text_with_shadow(draw, text, position, font, color, shadow_color=(0,0,0,150),
                         shadow_offset=(2,2), align="center", stroke_width=0, stroke_color=None):
    x, y = position
    if align == "center":
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        shadow_x = x - text_width//2 + shadow_offset[0]
        shadow_y = y + shadow_offset[1]
        draw.text((shadow_x, shadow_y), text, fill=shadow_color, font=font)
        if stroke_width > 0 and stroke_color:
            for dx in [-stroke_width, 0, stroke_width]:
                for dy in [-stroke_width, 0, stroke_width]:
                    if dx == 0 and dy == 0:
                        continue
                    draw.text((x - text_width//2 + dx, y + dy), text,
                             fill=stroke_color, font=font)
        draw.text((x - text_width//2, y), text, fill=color, font=font)
        return text_height
    else:
        draw.text((x + shadow_offset[0], y + shadow_offset[1]), text,
                 fill=shadow_color, font=font, align=align)
        if stroke_width > 0 and stroke_color:
            for dx in [-stroke_width, 0, stroke_width]:
                for dy in [-stroke_width, 0, stroke_width]:
                    if dx == 0 and dy == 0:
                        continue
                    draw.text((x + dx, y + dy), text, fill=stroke_color, font=font, align=align)
        draw.text((x, y), text, fill=color, font=font, align=align)
        bbox = draw.textbbox((x, y), text, font=font, align=align)
        return bbox[3] - bbox[1]
def wrap_text_to_fit(text, font, max_width):
    words = text.split()
    lines = []
    current_line = []
    for word in words:
        test_line = ' '.join(current_line + [word])
        bbox = ImageDraw.Draw(Image.new('RGB', (1,1))).textbbox((0, 0), test_line, font=font)
        test_width = bbox[2] - bbox[0]
        if test_width <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
    if current_line:
        lines.append(' '.join(current_line))
    return lines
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
            logger.error(f"[BANTHO] sendLocalImage với caption kiểu {type(build_caption()).__name__} lỗi: {e}")
    try:
        self.sendLocalImage(path, threadId, thread_type, **kwargs)
        self.replyMessageStyle(caption, data, threadId, thread_type, color="gr", title="BÀN THỜ", userId=userId)
        return True
    except Exception as e:
        logger.error(f"[BANTHO] Gửi ảnh (không caption) cũng lỗi: {e}")
        return False
def BanthoCommand(self, message, data, userId, threadId, thread_type):
    try:
        text = message if isinstance(message, str) else (getattr(message, "text", "") or "")
        target_id = str(userId)
        try:
            mentions = _safe_extract_uids(message, data)
            if mentions:
                target_id = str(mentions[0])
            elif hasattr(data, "quote") and data.quote:
                target_id = str(data.quote.ownerId)
        except Exception as e:
            logger.error(f"[BANTHO] Lỗi xác định người được tag/quote (bỏ qua, dùng chính người gõ lệnh): {e}")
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
        if not profile:
            return self.replyMessageStyle(
                "❌ Không thể lấy thông tin người dùng này.",
                data, threadId, thread_type, color="r", title="BÀN THỜ", userId=userId
            )
        owner_name = None
        if hasattr(data, "quote") and data.quote:
            owner_name = getattr(data.quote, "ownerName", None)
        display_name = str(owner_name or profile.get('zaloName') or profile.get('displayName') or profile.get('name') or 'Người dùng')
        avatar_url = str(profile.get('avatar') or profile.get('avatarUrl') or profile.get('avt') or '')
        avatar_image = fetch_image(avatar_url)
        if not avatar_image:
            avatar_image = Image.new('RGBA', (500, 500), (80, 80, 80, 255))
            draw_temp = ImageDraw.Draw(avatar_image)
            try:
                font_temp = ImageFont.truetype("arial.ttf", 200)
            except:
                font_temp = ImageFont.load_default()
            initial = display_name[0].upper() if display_name else "?"
            bbox = draw_temp.textbbox((250, 250), initial, font=font_temp)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            draw_temp.text((250 - text_width//2, 250 - text_height//2), initial,
                          fill=(180, 180, 180), font=font_temp)
        death_reason = None
        message_lower = text.lower()
        if "điền lí do chết" in message_lower or "điền lý do chết" in message_lower:
            start_patterns = ["điền lí do chết", "điền lý do chết"]
            start_pos = -1
            for pattern in start_patterns:
                pos = message_lower.find(pattern)
                if pos != -1:
                    start_pos = pos + len(pattern)
                    break
            if start_pos != -1:
                death_reason = text[start_pos:].strip()
                death_reason = re.sub(r'@\S+', '', death_reason).strip()
                death_reason = re.sub(r'^[^\w\s]+', '', death_reason)
        if not death_reason or death_reason.strip() == "":
            death_reason = get_random_death_reason()
        else:
            if len(death_reason) > 120:
                death_reason = death_reason[:117] + "..."
        death_date = generate_random_death_date()
        altar_img, altar_area = create_gray_background_altar()
        draw = ImageDraw.Draw(altar_img, 'RGBA')
        photo_frame = create_photo_frame(avatar_image)
        frame_width, frame_height = photo_frame.size
        frame_x = altar_area[0] + (altar_area[2] - altar_area[0] - frame_width) // 2
        frame_y = altar_area[1] + 50
        altar_img.paste(photo_frame, (frame_x, frame_y), photo_frame)
        incense_burner = create_small_incense_burner()
        burner_width, burner_height = incense_burner.size
        burner_x = frame_x + (frame_width - burner_width) // 2
        burner_y = frame_y + frame_height - 40
        altar_img.paste(incense_burner, (burner_x, burner_y), incense_burner)
        burner_center_x, burner_top_y = draw_small_burning_incense(draw, (burner_x, burner_y), altar_area)
        font_title = get_safe_font(FONT_TITLE, 32)
        font_name = get_safe_font(FONT_NAME, 28)
        font_date = get_safe_font(FONT_NORMAL, 22)
        font_reason = get_safe_font(FONT_NORMAL, 18)
        font_decor = get_safe_font(FONT_DECOR, 16)
        title_color = (160, 40, 40, 255)
        name_color = (50, 50, 50, 255)
        date_color = (100, 60, 30, 255)
        reason_color = (70, 70, 70, 255)
        decor_color = (120, 120, 120, 200)
        shadow_color = (0, 0, 0, 100)
        text_area_y = altar_area[3] + 20
        center_x = (altar_area[0] + altar_area[2]) // 2
        title = "BÀN THỜ TƯỞNG NIỆM"
        title_y = text_area_y
        text_height = draw_text_with_shadow(
            draw, title, (center_x, title_y), font_title, title_color,
            shadow_color=shadow_color, shadow_offset=(2, 2),
            stroke_width=1, stroke_color=(0, 0, 0, 150)
        )
        name_text = display_name.upper()
        name_y = title_y + text_height + 15
        name_height = draw_text_with_shadow(
            draw, name_text, (center_x, name_y),
            font_name, name_color, shadow_color,
            shadow_offset=(2, 2), stroke_width=1,
            stroke_color=(255, 255, 255, 100)
        )
        date_text = f"✟ {death_date} ✟"
        date_y = name_y + name_height + 10
        date_height = draw_text_with_shadow(
            draw, date_text, (center_x, date_y),
            font_date, date_color, shadow_color,
            shadow_offset=(1, 1)
        )
        reason_start_y = date_y + date_height + 10
        max_reason_width = altar_area[2] - altar_area[0] - 80
        reason_lines = wrap_text_to_fit(death_reason, font_reason, max_reason_width)
        for i, line in enumerate(reason_lines):
            line_y = reason_start_y + i * 24
            bullet_text = f"» {line}"
            draw_text_with_shadow(
                draw, bullet_text, (center_x, line_y),
                font_reason, reason_color, shadow_color,
                shadow_offset=(1, 1), align="center"
            )
        bottom_decor = "─═══ ◈ Vĩnh Biệt ◈ ═══─"
        bottom_y = 570
        draw_text_with_shadow(
            draw, bottom_decor, (center_x, bottom_y),
            font_decor, decor_color, shadow_color=(0, 0, 0, 80),
            shadow_offset=(1, 1), align="center"
        )
        smoke_layer = Image.new('RGBA', altar_img.size, (0, 0, 0, 0))
        smoke_draw = ImageDraw.Draw(smoke_layer)
        burner_center_x = burner_x + 60
        burner_top_y = burner_y + 40
        smoke_height = 40
        smoke_width = 30
        for i in range(smoke_height):
            current_y = burner_top_y - i
            current_width = int(smoke_width * (1 - i/smoke_height))
            current_alpha = int(30 * (1 - i/smoke_height) ** 0.7)
            offset_x = random.randint(-5, 5)
            smoke_draw.ellipse([
                burner_center_x + offset_x - current_width//2,
                current_y - 3,
                burner_center_x + offset_x + current_width//2,
                current_y + 3
            ], fill=(200, 200, 200, current_alpha))
        altar_img = Image.alpha_composite(altar_img, smoke_layer)
        output_path = f"modules/cache/bantho_{int(time.time())}.png"
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        altar_img.save(output_path, "PNG", quality=95)
        user_display = display_name
        message_text = f"""🕯️ BÀN THỜ TƯỞNG NIỆM 🕯️
📌 Người được tưởng niệm: {user_display}
📅 Ngày mất: {death_date}
📖 Lý do: {death_reason}
✨ Ảnh đã được tạo với bát hương nhỏ và 3 cây nhang cháy"""
        _safe_send_local_image(self, data, output_path, threadId, thread_type, userId, message_text)
        logger.info(f"[BANTHO] Đã tạo ảnh bàn thờ cho {user_display}")
    except Exception as e:
        logger.error(f"[BANTHO] Lỗi trong lệnh bantho: {e}")
        self.replyMessageStyle(
            f"❌ Đã xảy ra lỗi khi tạo ảnh:\n{str(e)[:100]}",
            data, threadId, thread_type, color="r", title="BÀN THỜ", userId=userId
        )
    finally:
        if 'output_path' in locals() and os.path.exists(output_path):
            try:
                os.remove(output_path)
            except:
                pass
dependencies = {
    "name":        "bantho",
    "permission":  0,
    "cooldown":    5,
    "description": "Tạo ảnh bàn thờ với nền xám và nhang cháy",
    "alias":       [],
    "main":        BanthoCommand,
}