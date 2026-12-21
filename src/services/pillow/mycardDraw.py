from PIL import Image, ImageDraw, ImageFont
import math
import random
GRADIENT_START = (140, 20, 200)
GRADIENT_MID = (60, 130, 220)
GRADIENT_END = (30, 180, 200)
COLOR_TITLE = (100, 220, 255)
COLOR_LABEL = (200, 200, 255)
COLOR_VALUE = (150, 255, 150)
COLOR_VALUE_YELLOW = (255, 255, 100)
COLOR_WHITE = (255, 255, 255)
AVATAR_BORDER_COLORS = [
    (50, 100, 255),
    (255, 50, 100),
    (255, 200, 50),
    (100, 255, 100),
]
COLOR_PROGRESS_BAR = (100, 255, 100)
COLOR_DIVIDER = (200, 200, 255)
PADDING = 40
AVATAR_SIZE = 220
FONT_SIZE_TITLE = 42
FONT_SIZE_LABEL = 20
FONT_SIZE_VALUE = 22
FONT_SIZE_FOOTER = 18
def get_font(size, font_path=None):
    import os
    if font_path and os.path.exists(font_path):
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            pass
    font_paths = [
        "/system/fonts/NotoSansCJK-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "/System/Library/Fonts/Arial.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default()
    except Exception:
        return None
def create_gradient_background(width, height):
    img = Image.new('RGB', (width, height))
    pixels = img.load()
    for y in range(height):
        ratio = y / height
        r = int(GRADIENT_START[0] * (1 - ratio) + GRADIENT_END[0] * ratio)
        g = int(GRADIENT_START[1] * (1 - ratio) + GRADIENT_END[1] * ratio)
        b = int(GRADIENT_START[2] * (1 - ratio) + GRADIENT_END[2] * ratio)
        for x in range(width):
            pixels[x, y] = (r, g, b)
    return img
def add_particles(img, particle_count=30):
    width, height = img.size
    draw = ImageDraw.Draw(img)
    random.seed(42)
    for _ in range(particle_count):
        x = random.randint(0, width)
        y = random.randint(0, height)
        size = random.randint(3, 12)
        for i in range(size, 0, -2):
            alpha = int(255 * (1 - i / size) * 0.6)
            draw.ellipse([x - i, y - i, x + i, y + i], fill=(255, 255, 255), width=0)
    return img
def draw_circular_avatar(avatar_path, size, border_colors):
    try:
        avatar = Image.open(avatar_path).convert('RGBA')
    except Exception:
        avatar = Image.new('RGBA', (size, size), (100, 100, 100))
    avatar = avatar.resize((size - 20, size - 20), Image.Resampling.LANCZOS)
    mask = Image.new('L', (size - 20, size - 20), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.ellipse([0, 0, size - 21, size - 21], fill=255)
    avatar.putalpha(mask)
    base = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    border_img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    border_draw = ImageDraw.Draw(border_img)
    segment_angle = 360 // len(border_colors)
    for i, color in enumerate(border_colors):
        angle_start = i * segment_angle
        angle_end = (i + 1) * segment_angle
        r, g, b = color
        border_draw.arc([0, 0, size - 1, size - 1], angle_start, angle_end,
                       fill=color, width=12)
    base.paste(border_img, (0, 0), border_img)
    offset = 10
    base.paste(avatar, (offset, offset), avatar)
    return base
def draw_mycard(user_data, output_path, avatar_path=None):
    width = 1200
    height = 700
    img = create_gradient_background(width, height)
    add_particles(img, particle_count=40)
    draw = ImageDraw.Draw(img)
    font_title = get_font(FONT_SIZE_TITLE)
    font_label = get_font(FONT_SIZE_LABEL)
    font_value = get_font(FONT_SIZE_VALUE)
    font_footer = get_font(FONT_SIZE_FOOTER)
    avatar_x = PADDING + 50
    avatar_y = height // 2 - AVATAR_SIZE // 2
    if avatar_path and os.path.exists(avatar_path):
        avatar_img = draw_circular_avatar(avatar_path, AVATAR_SIZE, AVATAR_BORDER_COLORS)
        img.paste(avatar_img, (avatar_x, avatar_y), avatar_img)
    else:
        placeholder = Image.new('RGBA', (AVATAR_SIZE, AVATAR_SIZE), (0, 0, 0, 0))
        placeholder_draw = ImageDraw.Draw(placeholder)
        placeholder_draw.ellipse([10, 10, AVATAR_SIZE - 10, AVATAR_SIZE - 10],
                                fill=(100, 100, 100))
        for i, color in enumerate(AVATAR_BORDER_COLORS):
            segment_angle = 90
            angle_start = i * segment_angle
            placeholder_draw.arc([0, 0, AVATAR_SIZE - 1, AVATAR_SIZE - 1],
                               angle_start, angle_start + segment_angle,
                               fill=color, width=12)
        img.paste(placeholder, (avatar_x, avatar_y), placeholder)
    username = user_data.get('username', 'Player')
    draw.text((avatar_x + AVATAR_SIZE // 2 - 80, avatar_y + AVATAR_SIZE + 20),
             username, fill=COLOR_WHITE, font=get_font(FONT_SIZE_LABEL))
    right_x = avatar_x + AVATAR_SIZE + 100
    title_y = 30
    draw.text((right_x, title_y), "Thông Tin Người Chơi",
             fill=COLOR_TITLE, font=font_title)
    info_y = title_y + 80
    line_height = 45
    info_items = [
        ("🆔 Tên Đăng Nhập:", user_data.get('username', 'N/A')),
        ("💰 Số Dư Hiện Tại:", f"{user_data.get('balance', 0):,.0f} VND"),
        ("🏆 Tổng Thắng:", f"{user_data.get('total_win', 0):,.0f} VND"),
        ("📉 Tổng Thua:", f"{user_data.get('total_lose', 0):,.0f} VND"),
        ("💎 Lợi Nhuận Ròng:", f"{user_data.get('net_profit', 0):,.0f} VND"),
        ("🎮 Số Lượt Chơi:", f"{user_data.get('games_played', 0):,.0f} Games ({user_data.get('win_count', 0):,.0f}W/{user_data.get('lose_count', 0):,.0f}L)"),
    ]
    for label, value in info_items:
        draw.text((right_x, info_y), label, fill=COLOR_LABEL, font=font_label)
        draw.text((right_x + 450, info_y), value, fill=COLOR_VALUE_YELLOW, font=font_value)
        info_y += line_height
    win_rate = user_data.get('win_rate', 0)
    draw.text((right_x, info_y), "📊 Tỷ Lệ Thắng:", fill=COLOR_LABEL, font=font_label)
    bar_x = right_x + 450
    bar_y = info_y + 8
    bar_width = 200
    bar_height = 20
    draw.rectangle([bar_x, bar_y, bar_x + bar_width, bar_y + bar_height],
                  fill=(50, 50, 50), outline=COLOR_PROGRESS_BAR, width=2)
    filled_width = int(bar_width * (win_rate / 100))
    if filled_width > 0:
        draw.rectangle([bar_x, bar_y, bar_x + filled_width, bar_y + bar_height],
                      fill=COLOR_PROGRESS_BAR)
    draw.text((bar_x + bar_width + 10, bar_y - 5), f"{win_rate:.0f}%",
             fill=COLOR_VALUE, font=font_label)
    info_y += line_height
    draw.text((right_x, info_y), "📅 Created Time:", fill=COLOR_LABEL, font=font_label)
    draw.text((right_x + 450, info_y), str(user_data.get('created_at', 'N/A')),
             fill=COLOR_VALUE_YELLOW, font=font_value)
    info_y += line_height
    daily_status = "✅ Đã nhận" if user_data.get('daily_claimed') else "❌ Chưa nhận quà"
    draw.text((right_x, info_y), "🎁 Nhân Quà Daily:", fill=COLOR_LABEL, font=font_label)
    draw.text((right_x + 450, info_y), daily_status,
             fill=COLOR_VALUE, font=font_value)
    divider_y = height - 100
    draw.line([(PADDING, divider_y), (width - PADDING, divider_y)],
             fill=COLOR_DIVIDER, width=2)
    footer_y = height - 70
    user_id = user_data.get('id', 0)
    footer_text = f"Chúc Bạn {user_id:04d} | Mãi Đỉnh Mại Đỉnh"
    draw.text((width // 2 - 200, footer_y), footer_text, fill=COLOR_TITLE, font=font_footer)
    img.save(output_path, quality=95)
    return width, height
import os
if __name__ == "__main__":
    sample_data = {
        'id': 8386,
        'username': 'taipham',
        'balance': 100001721900,
        'total_win': 1900,
        'total_lose': 0,
        'net_profit': 1900,
        'games_played': 1.00,
        'win_count': 1.00,
        'lose_count': 0,
        'win_rate': 100,
        'created_at': '2026-07-10 15:58:14',
        'daily_claimed': False,
    }
    draw_mycard(sample_data, 'mycard_test.jpg')
    print("Test image created: mycard_test.jpg")