import math
import os
import random
from collections import OrderedDict
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops, ImageOps
from src.services.pillow.menuDraw import _font, FONT_ASCII_BOLD, FONT_REG

_TREE_BG_CACHE: "OrderedDict[tuple[int, int], Image.Image]" = OrderedDict()
_TREE_BG_CACHE_MAX = 4


def _new_rgba(w, h, color=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), color)


def _blur(layer, radius):
    if radius <= 0.1:
        return layer
    if radius >= 8:
        scale = min(4, max(2, int(radius // 6)))
        w, h = layer.size
        sw, sh = max(1, w // scale), max(1, h // scale)
        small = layer.resize((sw, sh), Image.BILINEAR)
        small = small.filter(ImageFilter.GaussianBlur(radius=max(0.5, radius / scale)))
        return small.resize((w, h), Image.BILINEAR)
    return layer.filter(ImageFilter.GaussianBlur(radius))


def _screen(base, layer):
    base_rgb = base.convert("RGB")
    layer_rgb = Image.new("RGB", base.size, (0, 0, 0))
    layer_rgb.paste(layer.convert("RGB"), (0, 0), layer.split()[3])
    out = ImageChops.screen(base_rgb, layer_rgb)
    return out.convert("RGBA")


def _screen_region(base_img, layer, x, y):
    bw, bh = base_img.size
    lw, lh = layer.size
    x0 = max(0, int(x))
    y0 = max(0, int(y))
    x1 = min(bw, int(x) + lw)
    y1 = min(bh, int(y) + lh)
    if x1 <= x0 or y1 <= y0:
        return
    src_x0 = x0 - int(x)
    src_y0 = y0 - int(y)
    sub_layer = layer.crop((src_x0, src_y0, src_x0 + (x1 - x0), src_y0 + (y1 - y0)))
    sub_base = base_img.crop((x0, y0, x1, y1))
    comp = _screen(sub_base, sub_layer)
    if base_img.mode == "RGB":
        base_img.paste(comp.convert("RGB"), (x0, y0))
    else:
        base_img.paste(comp, (x0, y0))


def _text_wh(draw, txt, f):
    b = draw.textbbox((0, 0), txt, font=f)
    return b[2] - b[0], b[3] - b[1], b[1]


def _glow_text_align(base_img, xy, txt, f, fill, glow_color, blur=10, glow_alpha=235, align="center"):
    d0 = ImageDraw.Draw(base_img)
    x, y = xy
    w, h, _ = _text_wh(d0, txt, f)
    if align == "center":
        x = x - w / 2
    elif align == "right":
        x = x - w
    bb = d0.textbbox((x, y), txt, font=f)
    pad = int(math.ceil(blur * 2.3 * 2.2)) + 6
    rx0 = max(0, int(math.floor(bb[0])) - pad)
    ry0 = max(0, int(math.floor(bb[1])) - pad)
    rx1 = min(base_img.width, int(math.ceil(bb[2])) + pad)
    ry1 = min(base_img.height, int(math.ceil(bb[3])) + pad)
    rw, rh = rx1 - rx0, ry1 - ry0
    if rw > 0 and rh > 0:
        lx, ly = x - rx0, y - ry0
        outer = _new_rgba(rw, rh)
        ImageDraw.Draw(outer).text((lx, ly), txt, font=f, fill=(*glow_color, min(255, int(glow_alpha * 0.8))))
        outer = _blur(outer, blur * 2.3)
        _screen_region(base_img, outer, rx0, ry0)
        mid = _new_rgba(rw, rh)
        ImageDraw.Draw(mid).text((lx, ly), txt, font=f, fill=(*glow_color, min(255, glow_alpha)))
        mid = _blur(mid, max(1.0, blur * 0.5))
        _screen_region(base_img, mid, rx0, ry0)
    core = tuple(min(255, int(c * 1.1)) for c in fill[:3]) + (fill[3] if len(fill) > 3 else 255,)
    ImageDraw.Draw(base_img).text((x, y), txt, font=f, fill=core)
    return w, h


def _create_textured_bg(w, h):
    key = (int(w), int(h))
    cached = _TREE_BG_CACHE.get(key)
    if cached is not None:
        _TREE_BG_CACHE.move_to_end(key)
        return cached.copy()
    sw, sh = max(64, w // 4), max(64, h // 4)
    img_s = Image.new("RGB", (sw, sh), (18, 18, 20))
    radial_layer = _new_rgba(sw, sh)
    draw_radial = ImageDraw.Draw(radial_layer)
    cx, cy = sw / 2.0, sh * 0.35
    max_radius = max(sw, sh) * 0.85
    steps = 20
    for i in range(steps, 0, -1):
        r = max_radius * (i / steps)
        alpha = int(18 * (1 - i / steps))
        draw_radial.ellipse(
            [cx - r, cy - r, cx + r, cy + r],
            fill=(45, 48, 55, alpha)
        )
    radial_layer = _blur(radial_layer, max(2.0, sw * 0.15))
    img_s = _screen(img_s, radial_layer).convert("RGB")
    img = img_s.resize((w, h), Image.BILINEAR)
    try:
        import numpy as np
        rng = np.random.default_rng(42)
        arr = np.asarray(img, dtype=np.int16)
        nw, nh = max(64, w // 2), max(64, h // 2)
        noise_s = rng.integers(-2, 3, size=(nh, nw, 1), dtype=np.int16)
        noise_img = Image.fromarray(np.clip(noise_s[:, :, 0] + 128, 0, 255).astype(np.uint8), mode="L").resize((w, h), Image.BILINEAR)
        delta = np.asarray(noise_img, dtype=np.int16)[:, :, None] - 128
        arr = np.clip(arr + delta, 0, 255).astype(np.uint8)
        img = Image.fromarray(arr, mode="RGB")
    except Exception:
        pass
    img_rgba = img.convert("RGBA")
    _TREE_BG_CACHE[key] = img_rgba
    while len(_TREE_BG_CACHE) > _TREE_BG_CACHE_MAX:
        _TREE_BG_CACHE.popitem(last=False)
    return img_rgba.copy()


def draw_menu(out_path, W=1000, H=1100, supersample=None, bot_name="DANH MỤC LỆNH"):
    if supersample is None:
        SS = 1
    else:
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
    draw = ImageDraw.Draw(img)
    draw.line([(center_x - 90 * SS, line_y), (center_x + 90 * SS, line_y)], fill=(120, 120, 120, 180), width=3 * SS)
    draw.text((center_x, 180 * SS), "PAGE 1 / 1", font=font_page, fill=(150, 150, 150, 255), anchor="mt")
    line_start_y = 230 * SS
    line_end_y = 950 * SS
    tpad = 24 * SS
    tl_w = tpad * 2 + 6 * SS
    tl_h = (line_end_y - line_start_y) + tpad * 2
    timeline_glow = _new_rgba(tl_w, tl_h)
    ImageDraw.Draw(timeline_glow).line([(tl_w // 2, tpad), (tl_w // 2, tl_h - tpad)], fill=(220, 225, 240, 90), width=5 * SS)
    timeline_glow = _blur(timeline_glow, 6 * SS)
    _screen_region(img, timeline_glow, center_x - tl_w // 2, line_start_y - tpad)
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
    npad = 28 * SS
    n_sz = (circle_radius + npad) * 2
    node_glow_base = _new_rgba(n_sz, n_sz)
    nc = n_sz // 2
    ImageDraw.Draw(node_glow_base).ellipse(
        [(nc - circle_radius, nc - circle_radius), (nc + circle_radius, nc + circle_radius)],
        outline=(255, 255, 255, 230), width=7 * SS
    )
    node_glow_blurred = _blur(node_glow_base, 8 * SS)
    for item in menu_items:
        is_left = item["side"] == "left"
        x_end = center_x - branch_len if is_left else center_x + branch_len
        draw = ImageDraw.Draw(img)
        draw.line([(center_x, y_offset), (x_end, y_offset)], fill=(160, 165, 180, 210), width=2 * SS)
        _screen_region(img, node_glow_blurred, center_x - nc, y_offset - nc)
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
        draw = ImageDraw.Draw(img)
        desc_w, desc_h, _ = _text_wh(draw, item["desc"], font_desc)
        desc_x = text_x - desc_w if is_left else text_x
        draw.text((desc_x, y_offset + 10 * SS), item["desc"], font=font_desc, fill=(200, 200, 205, 255))
        y_offset += y_spacing
    final = img.convert("RGB")
    if final.size != (W, H):
        final = final.resize((W, H), Image.BILINEAR)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    ext = os.path.splitext(out_path)[1].lower()
    if ext in (".jpg", ".jpeg"):
        final.save(out_path, quality=90)
    else:
        final.save(out_path)
    return W, H
if __name__ == "__main__":
    draw_menu("/home/workdir/artifacts/menu_cay_glow.png")