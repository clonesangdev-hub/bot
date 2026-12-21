import os
import math
import tempfile
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
COLOR_TEXT_MAIN       = (255, 255, 255)
COLOR_TEXT_MUTED      = (203, 213, 225)
COLOR_GRID_LINE       = (255, 255, 255, 45)
COLOR_GRID_AXIS       = (226, 232, 240, 180)
COLOR_CELL_NUM        = (255, 255, 255, 90)
COLOR_X_PIECE         = (255, 59, 48)
COLOR_O_PIECE         = (56, 189, 248)
COLOR_LAST_MOVE_FILL  = (234, 179, 8, 90)
COLOR_LAST_MOVE_RING  = (253, 224, 71, 230)
COLOR_WIN_LINE        = (250, 204, 21)
COLOR_WIN_HALO        = (251, 191, 36, 140)
DEFAULT_BG_URLS = [
    "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?q=80&w=1280&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1534447677768-be436bb09401?q=80&w=1280&auto=format&fit=crop",
    "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?q=80&w=1280&auto=format&fit=crop"
]
def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_candidates = [
        "arial.ttf", "Arial.ttf", "arialbd.ttf",
        "SegoeUI.ttf", "segoeui.ttf", "segoeuib.ttf",
        "DejaVuSans.ttf", "DejaVuSans-Bold.ttf",
        "Roboto-Regular.ttf", "Roboto-Bold.ttf",
        "FreeSans.ttf", "FreeSansBold.ttf"
    ]
    if bold:
        font_candidates = [f for f in font_candidates if "bd" in f.lower() or "bold" in f.lower()] + font_candidates
    for font_name in font_candidates:
        try:
            return ImageFont.truetype(font_name, size)
        except IOError:
            continue
    return ImageFont.load_default()
def _get_text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]
def _get_background_image(width: int, height: int) -> Image.Image:
    temp_dir = tempfile.gettempdir()
    bg_cache_path = os.path.join(temp_dir, "caro_bg_backdrop.jpg")
    if os.path.exists(bg_cache_path):
        try:
            bg_img = Image.open(bg_cache_path).convert("RGB")
            return ImageOps.fit(bg_img, (width, height), method=Image.Resampling.LANCZOS)
        except Exception:
            pass
    for url in DEFAULT_BG_URLS:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=2.5) as response:
                if response.status == 200:
                    data = response.read()
                    with open(bg_cache_path, "wb") as f:
                        f.write(data)
                    bg_img = Image.open(bg_cache_path).convert("RGB")
                    return ImageOps.fit(bg_img, (width, height), method=Image.Resampling.LANCZOS)
        except Exception:
            continue
    bg = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(bg)
    for y in range(height):
        r = int(14 + (y / height) * 25)
        g = int(30 + (y / height) * 45)
        b = int(60 + (y / height) * 70)
        draw.line([(0, y), (width, y)], fill=(r, g, b))
    return bg
def _rounded_mask(size: tuple, radius: int, aa: int = 4) -> Image.Image:
    w, h = size
    big = Image.new("L", (max(1, w * aa), max(1, h * aa)), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * aa - 1, h * aa - 1), radius=radius * aa, fill=255)
    return big.resize((w, h), Image.LANCZOS)
def _smooth_rounded_border(size: tuple, radius: int, outline_color: tuple, width: int, aa: int = 4) -> Image.Image:
    w, h = size
    bw, bh = max(1, w * aa), max(1, h * aa)
    big = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    big_width = max(1, int(round(width * aa)))
    ImageDraw.Draw(big).rounded_rectangle(
        (big_width / 2, big_width / 2, bw - 1 - big_width / 2, bh - 1 - big_width / 2),
        radius=max(0, radius * aa - big_width // 2), outline=outline_color, width=big_width,
    )
    return big.resize((w, h), Image.LANCZOS)
def _apply_dark_glass_panel(bg: Image.Image, box: tuple, radius: int = 24, alpha: int = 150,
                              border_alpha: int = 60, shadow_alpha: int = 70, shadow_blur: int = 24) -> None:
    x1, y1, x2, y2 = box
    w, h = max(1, x2 - x1), max(1, y2 - y1)
    shadow_mask = _rounded_mask((w, h), radius)
    shadow_card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow_card.paste((0, 0, 0, shadow_alpha), (0, 0), shadow_mask)
    shadow_layer = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    shadow_layer.paste(shadow_card, (x1, y1 + max(3, int(h * 0.02))))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(shadow_blur))
    bg.alpha_composite(shadow_layer)
    crop = bg.crop(box)
    blurred_crop = crop.filter(ImageFilter.GaussianBlur(radius=18))
    glass_overlay = Image.new("RGBA", (w, h), (12, 18, 30, alpha))
    glass_card = Image.alpha_composite(blurred_crop.convert("RGBA"), glass_overlay)
    mask = _rounded_mask((w, h), radius)
    bg.paste(glass_card, (x1, y1), mask)
    border = _smooth_rounded_border((w, h), radius, (255, 255, 255, border_alpha), width=2)
    bg.alpha_composite(border, (x1, y1))
def make_board_image(
    board_cells,
    last_r: int = -1,
    last_c: int = -1,
    move_num: int = 0,
    difficulty: int = 3,
    extra: str = "",
    difficulty_names: dict = None,
    win_line: list = None,
    last_player: int = 0,
    **kwargs
) -> str:
    if not difficulty_names:
        difficulty_names = {1: "Dễ", 2: "Trung Bình", 3: "Khó", 4: "Ác Mộng"}
    win_line = win_line or []
    rows = len(board_cells)
    cols = len(board_cells[0]) if rows > 0 else 0
    tile_size = 72
    axis_margin = 36
    pad_x = 32
    header_h = 115
    footer_h = 52 if extra else 24
    board_w = cols * tile_size
    board_h = rows * tile_size
    glass_margin = 18
    img_w = board_w + axis_margin + (pad_x * 2) + (glass_margin * 2)
    img_h = header_h + board_h + axis_margin + footer_h + (glass_margin * 2)
    img = _get_background_image(img_w, img_h).convert("RGBA")
    glass_box = (glass_margin, glass_margin, img_w - glass_margin, img_h - glass_margin)
    _apply_dark_glass_panel(img, glass_box, radius=22, alpha=165, border_alpha=75)
    header_box = (glass_margin + 14, glass_margin + 14, img_w - glass_margin - 14, glass_margin + header_h - 10)
    _apply_dark_glass_panel(img, header_box, radius=14, alpha=110, border_alpha=40)
    draw = ImageDraw.Draw(img)
    font_title = _load_font(24, bold=True)
    font_badge = _load_font(16, bold=True)
    font_sub   = _load_font(15, bold=False)
    font_axis  = _load_font(15, bold=True)
    font_cell_num = _load_font(16, bold=False)
    hx1, hy1, hx2, hy2 = header_box
    draw.text((hx1 + 18, hy1 + 16), "🎮 CỜ CARO", font=font_title, fill=COLOR_TEXT_MAIN)
    move_text = f"Nước #{move_num}"
    mw, mh = _get_text_size(draw, move_text, font_badge)
    badge_x2 = hx2 - 18
    badge_x1 = badge_x2 - mw - 22
    badge_y1 = hy1 + 16
    badge_y2 = badge_y1 + mh + 10
    badge_w, badge_h = badge_x2 - badge_x1, badge_y2 - badge_y1
    badge_radius = badge_h // 2
    badge_crop = img.crop((badge_x1, badge_y1, badge_x2, badge_y2)).filter(ImageFilter.GaussianBlur(radius=10))
    badge_tint = Image.new("RGBA", (badge_w, badge_h), (30, 41, 59, 150))
    badge_glass = Image.alpha_composite(badge_crop.convert("RGBA"), badge_tint)
    badge_mask = _rounded_mask((badge_w, badge_h), badge_radius)
    img.paste(badge_glass, (badge_x1, badge_y1), badge_mask)
    badge_border = _smooth_rounded_border((badge_w, badge_h), badge_radius, (255, 255, 255, 90), width=1)
    img.alpha_composite(badge_border, (badge_x1, badge_y1))
    draw = ImageDraw.Draw(img)
    draw.text((badge_x1 + 11, badge_y1 + 4), move_text, font=font_badge, fill=COLOR_TEXT_MAIN)
    diff_label = difficulty_names.get(difficulty, f"Mức {difficulty}")
    diff_text = f"Độ khó: {diff_label}  |  ✕ = Bạn (Đỏ)  ◉ = Bot (Xanh)"
    draw.text((hx1 + 18, hy1 + 56), diff_text, font=font_sub, fill=COLOR_TEXT_MUTED)
    board_top_x = glass_margin + pad_x + axis_margin
    board_top_y = glass_margin + header_h
    for r in range(rows):
        lbl = str(r + 1)
        lw, lh = _get_text_size(draw, lbl, font_axis)
        lx = board_top_x - axis_margin + (axis_margin - lw) / 2
        ly = board_top_y + r * tile_size + (tile_size - lh) / 2
        draw.text((lx, ly), lbl, font=font_axis, fill=COLOR_GRID_AXIS)
    for c in range(cols):
        lbl = str(c + 1)
        lw, lh = _get_text_size(draw, lbl, font_axis)
        lx = board_top_x + c * tile_size + (tile_size - lw) / 2
        ly = board_top_y + board_h + (axis_margin - lh) / 2
        draw.text((lx, ly), lbl, font=font_axis, fill=COLOR_GRID_AXIS)
    for r in range(rows):
        for c in range(cols):
            val = board_cells[r][c]
            x1 = board_top_x + c * tile_size
            y1 = board_top_y + r * tile_size
            x2 = x1 + tile_size
            y2 = y1 + tile_size
            draw.rectangle([x1, y1, x2, y2], outline=COLOR_GRID_LINE, width=1)
            cell_num = r * cols + c + 1
            if val == 0:
                num_str = str(cell_num)
                nw, nh = _get_text_size(draw, num_str, font_cell_num)
                draw.text((x1 + (tile_size - nw) / 2, y1 + (tile_size - nh) / 2), num_str, font=font_cell_num, fill=COLOR_CELL_NUM)
            elif val == 1:
                offset = 20
                draw.line([(x1 + offset, y1 + offset), (x2 - offset, y2 - offset)], fill=COLOR_X_PIECE, width=7)
                draw.line([(x1 + offset, y2 - offset), (x2 - offset, y1 + offset)], fill=COLOR_X_PIECE, width=7)
            elif val == 2:
                offset = 16
                draw.ellipse([x1 + offset, y1 + offset, x2 - offset, y2 - offset], outline=COLOR_O_PIECE, width=7)
    if 0 <= last_r < rows and 0 <= last_c < cols:
        lx1 = board_top_x + last_c * tile_size
        ly1 = board_top_y + last_r * tile_size
        lx2 = lx1 + tile_size
        ly2 = ly1 + tile_size
        last_cell_box = [lx1 + 2, ly1 + 2, lx2 - 2, ly2 - 2]
        gold_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gold_draw = ImageDraw.Draw(gold_layer)
        gold_draw.rectangle(last_cell_box, fill=COLOR_LAST_MOVE_FILL, outline=COLOR_LAST_MOVE_RING, width=3)
        gold_draw.ellipse([lx2 - 14, ly1 + 5, lx2 - 5, ly1 + 14], fill=(253, 224, 71, 255))
        img = Image.alpha_composite(img, gold_layer)
        draw = ImageDraw.Draw(img)
    if win_line and len(win_line) >= 2:
        centers = []
        win_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        win_draw = ImageDraw.Draw(win_layer)
        for (wr, wc) in win_line:
            cx = board_top_x + wc * tile_size + tile_size // 2
            cy = board_top_y + wr * tile_size + tile_size // 2
            centers.append((cx, cy))
            win_draw.ellipse([cx - 28, cy - 28, cx + 28, cy + 28], fill=COLOR_WIN_HALO, outline=COLOR_WIN_LINE, width=3)
        win_draw.line(centers, fill=COLOR_WIN_LINE, width=8)
        img = Image.alpha_composite(img, win_layer)
        draw = ImageDraw.Draw(img)
    if extra:
        font_caption = _load_font(15, bold=False)
        first_line = extra.strip().split("\n")[0]
        footer_y = board_top_y + board_h + axis_margin + 12
        draw.text((glass_margin + pad_x, footer_y), first_line, font=font_caption, fill=COLOR_TEXT_MUTED)
    final_img = img.convert("RGB")
    temp_dir = tempfile.gettempdir()
    output_path = os.path.join(temp_dir, f"caro_board_{move_num}_{difficulty}.png")
    final_img.save(output_path, "PNG", quality=95)
    return output_path
if __name__ == "__main__":
    SIZE = 13
    test_cells = [[0] * SIZE for _ in range(SIZE)]
    test_cells[6][6] = 1
    test_cells[6][7] = 2
    test_cells[7][6] = 1
    test_cells[5][7] = 2
    test_cells[8][6] = 1
    file_result = make_board_image(
        board_cells=test_cells,
        last_r=8,
        last_c=6,
        move_num=5,
        difficulty=3,
        extra="🎮 Ván mới! Lượt của bạn.",
        difficulty_names={1: "Dễ", 2: "Trung bình", 3: "Khó", 4: "Ác mộng"},
        win_line=[]
    )
    print(f"Generated test board image at: {file_result}")