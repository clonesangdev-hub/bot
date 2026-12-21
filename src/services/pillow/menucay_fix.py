import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps
from src.services.pillow.menuDraw import _font, FONT_ASCII_BOLD, FONT_REG
def _new_rgba(w, h, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), color)
def _blur(layer, radius):
    return layer.filter(ImageFilter.GaussianBlur(radius))
def _screen(base, layer):
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")
def _text_wh(draw, txt, f):
    b = draw.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1], b[1]
def _glow_text_align(base_img, xy, txt, f, fill, glow_color, blur=10, glow_alpha=235, align="center"):
    d0 = ImageDraw.Draw(base_img)
    x, y = xy
    w, h, top = _text_wh(d0, txt, f)
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    outer = _new_rgba(*base_img.size)
    ImageDraw.Draw(outer).text((x, y), txt, font=f, fill=(*glow_color, min(255, int(glow_alpha * 0.8))))
    outer = _blur(outer, blur * 2.3)
    comp = _screen(base_img, outer)
    base_img.paste(comp, (0, 0))
    mid = _new_rgba(*base_img.size)
    ImageDraw.Draw(mid).text((x, y), txt, font=f, fill=(*glow_color, min(255, glow_alpha)))
    mid = _blur(mid, max(1.0, blur * 0.5))
    comp = _screen(base_img, mid)
    base_img.paste(comp, (0, 0))
    core = tuple(min(255, int(c * 1.1)) for c in fill[:3]) + (fill[3] if len(fill) > 3 else 255,)
    d0.text((x, y), txt, font=f, fill=core)
    return w, h
def _create_textured_bg(w, h):
    img = Image.new("RGB", (w, h), (18, 18, 20))
    radial_layer = _new_rgba(w, h)
    draw_radial = ImageDraw.Draw(radial_layer)
    cx, cy = w / 2, h * 0.35
    max_radius = max(w, h) * 0.85
    steps = 40
    for i in range(steps, 0, -1):
        r = max_radius * (i / steps)
        alpha = int(18 * (1 - i / steps))
        draw_radial.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(45, 48, 55, alpha)
        )
    radial_layer = _blur(radial_layer, int(w * 0.15))
    img = _screen(img, radial_layer).convert("RGB")
    noise_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    noise_pixels = noise_layer.load()
    rng = random.Random(42)
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            val = rng.randint(0, 3)
            if rng.random() > 0.5:
                noise_pixels[x, y] = (255, 255, 255, val)
            else:
                noise_pixels[x, y] = (0, 0, 0, val)
    noise_layer = _blur(noise_layer, 0.6)
    img = img.convert("RGBA")
    img.alpha_composite(noise_layer)
    return img.convert("RGB")
def draw_menu(out_path, W=1000, H=1100, supersample=2, bot_name="DANH MỤC LỆNH"):
    SS = max(1, int(supersample))
    w, h = W * SS, H * SS
    center_x = w // 2
    img = _create_textured_bg(w, h)
    draw = ImageDraw.Draw(img)
    font_main = _font(FONT_ASCII_BOLD, 65 * SS)
    font_page = _font(FONT_ASCII_BOLD, 20 * SS)
    font_title = _font(FONT_ASCII_BOLD, 45 * SS)
    font_desc = _font(FONT_REG, 26 * SS)
    _glow_text_align(img, (center_x, 80 * SS), bot_name, font_main,
                     fill=(255, 255, 255, 255), glow_color=(220, 230, 255),
                     blur=18 * SS, glow_alpha=200, align="center")
    line_y = 165 * SS
    draw.line([(center_x - 90 * SS, line_y), (center_x + 90 * SS, line_y)], fill=(120, 120, 120, 180), width=3 * SS)
    draw.text((center_x, 180 * SS), "PAGE 1 / 1", font=font_page, fill=(150, 150, 150, 255), anchor="mt")
    line_start_y = 230 * SS
    line_end_y = 950 * SS
    timeline_glow = _new_rgba(w, h)
    ImageDraw.Draw(timeline_glow).line([(center_x, line_start_y), (center_x, line_end_y)], fill=(220, 225, 240, 90), width=5 * SS)
    timeline_glow = _blur(timeline_glow, 6 * SS)
    img = _screen(img, timeline_glow)
    draw = ImageDraw.Draw(img)
    draw.line([(center_x, line_start_y), (center_x, line_end_y)], fill=(160, 165, 180, 220), width=2 * SS)
    menu_items = [
        {"title": "MANAGER", "desc": "Quản lý bot và quản lý nhóm", "side": "left"},
        {"title": "GAME", "desc": "Công cụ, phương thức tiện ích", "side": "right"},
        {"title": "SYSTEM", "desc": "Hệ thống, độ trễ, cấu hình", "side": "left"},
        {"title": "MEDIA", "desc": "Tải ảnh, video, âm thanh", "side": "right"},
        {"title": "WAR", "desc": "Các lệnh gây war, chửi nhau", "side": "left"},
        {"title": "OR", "desc": "Các lệnh chức năng linh tinh khác", "side": "right"},
    ]
    y_offset = 290 * SS
    y_spacing = 130 * SS
    circle_radius = 8 * SS
    branch_len = 50 * SS
    for item in menu_items:
        is_left = item["side"] == "left"
        x_end = center_x - branch_len if is_left else center_x + branch_len
        draw.line([(center_x, y_offset), (x_end, y_offset)], fill=(160, 165, 180, 210), width=2 * SS)
        node_glow = _new_rgba(w, h)
        ImageDraw.Draw(node_glow).ellipse(
            [(center_x - circle_radius, y_offset - circle_radius), (center_x + circle_radius, y_offset + circle_radius)],
            outline=(255, 255, 255, 230), width=7 * SS
        )
        img = _screen(img, _blur(node_glow, 8 * SS))
        draw = ImageDraw.Draw(img)
        draw.ellipse(
            [(center_x - circle_radius, y_offset - circle_radius), (center_x + circle_radius, y_offset + circle_radius)],
            outline="white", fill=(18, 18, 22, 255), width=4 * SS
        )
        text_x = center_x - (branch_len + 20 * SS) if is_left else center_x + (branch_len + 20 * SS)
        align_type = "right" if is_left else "left"
        _glow_text_align(img, (text_x, y_offset - 45 * SS), item["title"], font_title,
                         fill=(255, 255, 255, 255), glow_color=(255, 255, 255),
                         blur=14 * SS, glow_alpha=180, align=align_type)
        desc_w, desc_h, _ = _text_wh(draw, item["desc"], font_desc)
        desc_x = text_x - desc_w if is_left else text_x
        draw.text((desc_x, y_offset + 10 * SS), item["desc"], font=font_desc, fill=(200, 200, 205, 255))
        y_offset += y_spacing
    final = img.convert("RGB").resize((W, H), Image.LANCZOS)
    final.save(out_path, quality=100)
    print(f"Đã vẽ xong canvas! Hãy kiểm tra tệp '{out_path}'.")
    return W, H
if __name__ == "__main__":
    draw_menu("/home/workdir/artifacts/menu_cay_glow.png")