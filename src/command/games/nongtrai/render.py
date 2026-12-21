import os
import time
import importlib.util
from PIL import Image, ImageDraw, ImageFont
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(_MODULE_DIR, "res")
def _load_sibling(name):
    path = os.path.join(_MODULE_DIR, f"{name}.py")
    spec = importlib.util.spec_from_file_location(f"_nongtrai_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
data = _load_sibling("data")
CROPS = data.CROPS
SHOP_ITEMS = data.SHOP_ITEMS
SOIL_STATUS = data.SOIL_STATUS
_FONT_CANDIDATES = [
    os.path.join(_MODULE_DIR, "..", "..", "..", "..", "modules", "cache", "font", "BeVietnamPro-Bold.ttf"),
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "modules/cache/font/Roboto-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_font_path_cache = None
def _find_font_path():
    global _font_path_cache
    if _font_path_cache is not None:
        return _font_path_cache
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            _font_path_cache = path
            return path
    _font_path_cache = ""
    return ""
_font_cache = {}
def get_font(size):
    if size in _font_cache:
        return _font_cache[size]
    path = _find_font_path()
    try:
        font = ImageFont.truetype(path, size) if path else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()
    _font_cache[size] = font
    return font
_image_cache = {}
def _load_res_image(*parts):
    key = os.path.join(*parts)
    if key in _image_cache:
        return _image_cache[key]
    path = os.path.join(RES_DIR, *parts)
    img = None
    if os.path.exists(path):
        try:
            img = Image.open(path).convert("RGBA")
        except Exception:
            img = None
    _image_cache[key] = img
    return img
def _crop_stage_image(crop_key, stage):
    image_code = CROPS[crop_key]["cropImageCode"]
    filename = {
        "seed": "gieohat.png",
        "young": f"{image_code}.png",
        "growing": f"{image_code}-uong.png",
        "ripe": f"{image_code}-chin.png",
    }[stage]
    return _load_res_image("caytrong", filename)
def _soil_image():
    return _load_res_image("dat", "dat_tot.png")
def _shop_icon_image(product_code):
    return _load_res_image("shop", f"{product_code}.png")
PLOT_SIZE = 100
GRASS_MARGIN = 24
MAX_PLOTS_PER_ROW = 8
def _plot_stage(plot, now):
    if not plot["crop"]:
        return None, 0
    crop_info = CROPS[plot["crop"]]
    progress = (now - plot["plantedAt"]) / crop_info["growthTime"]
    if progress >= 1:
        return "ripe", progress
    if progress >= 0.66:
        return "growing", progress
    if progress >= 0.33:
        return "young", progress
    return "seed", progress
def _paste_pixelart(img, source, x, y, size):
    scale = min(size / source.width, size / source.height)
    w, h = max(1, round(source.width * scale)), max(1, round(source.height * scale))
    resized = source.resize((w, h), Image.NEAREST)
    img.paste(resized, (x + (size - w) // 2, y + (size - h) // 2), resized)
def _draw_plot(img, draw, x, y, plot, plot_index, now):
    BAR_W = int(PLOT_SIZE * 0.8)
    BAR_H = 6
    BAR_MARGIN = 6
    if not plot["crop"]:
        soil = _soil_image()
        if soil:
            _paste_pixelart(img, soil, x, y, PLOT_SIZE)
        else:
            draw.rectangle([x, y, x + PLOT_SIZE, y + PLOT_SIZE], fill=(139, 101, 59), outline=(80, 50, 20), width=2)
    else:
        stage, progress = _plot_stage(plot, now)
        bar_x = x + (PLOT_SIZE - BAR_W) // 2
        bar_y = y + BAR_MARGIN
        draw.rectangle([bar_x, bar_y, bar_x + BAR_W, bar_y + BAR_H], fill=(0, 0, 0))
        fill_w = int(BAR_W * min(progress, 1))
        color = (0, 200, 0) if progress >= 1 else ((255, 220, 0) if progress >= 0.5 else (220, 40, 40))
        if fill_w > 0:
            draw.rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + BAR_H], fill=color)
        crop_img = _crop_stage_image(plot["crop"], stage)
        if crop_img:
            _paste_pixelart(img, crop_img, x, y, PLOT_SIZE)
        else:
            draw.rectangle([x, y, x + PLOT_SIZE, y + PLOT_SIZE], fill=(139, 101, 59))
    water_bar_x = x + (PLOT_SIZE - BAR_W) // 2
    water_bar_y = y + PLOT_SIZE - BAR_H - BAR_MARGIN
    draw.rectangle([water_bar_x, water_bar_y, water_bar_x + BAR_W, water_bar_y + BAR_H], fill=(0, 0, 0))
    water_fill = int(BAR_W * (plot["waterLevel"] / 100))
    if water_fill > 0:
        draw.rectangle([water_bar_x, water_bar_y, water_bar_x + water_fill, water_bar_y + BAR_H], fill=(30, 144, 255))
    font_small = get_font(16)
    draw.text((x + PLOT_SIZE // 2, y + PLOT_SIZE + 14), f"#{plot_index + 1}", font=font_small, fill=(20, 20, 20), anchor="mm")
def draw_farm(farm, out_path):
    plots = farm["plots"]
    count = len(plots)
    cols = min(count, MAX_PLOTS_PER_ROW)
    rows = -(-count // MAX_PLOTS_PER_ROW)
    label_h = 26
    width = cols * PLOT_SIZE + 2 * GRASS_MARGIN
    height = rows * (PLOT_SIZE + label_h) + 2 * GRASS_MARGIN
    img = Image.new("RGBA", (width, height), (144, 238, 144, 255))
    draw = ImageDraw.Draw(img)
    now = time.time()
    for i, plot in enumerate(plots):
        row = i // MAX_PLOTS_PER_ROW
        col = i % MAX_PLOTS_PER_ROW
        x = GRASS_MARGIN + col * PLOT_SIZE
        y = GRASS_MARGIN + row * (PLOT_SIZE + label_h)
        _draw_plot(img, draw, x, y, plot, i, now)
    img.convert("RGB").save(out_path, "PNG")
    return out_path, width, height
_ZONE_FILES = ["nhakho.png", "farm.png", "bxh.png", "cuahangfarm.png", "atm.png"]
def draw_background(out_path):
    images = [_load_res_image("zone", f) for f in _ZONE_FILES]
    images = [im for im in images if im]
    if not images:
        return None, 0, 0
    spacing = 20
    padding = 40
    total_w = sum(im.width for im in images) + spacing * (len(images) - 1)
    width = total_w + padding * 2
    max_h = max(im.height for im in images)
    height = max_h * 2
    img = Image.new("RGB", (width, height), (135, 206, 235))
    draw = ImageDraw.Draw(img)
    sky_h = int(height * 0.6)
    for yy in range(sky_h):
        t = yy / max(sky_h - 1, 1)
        r = int(135 + (176 - 135) * t)
        g = int(206 + (224 - 206) * t)
        b = int(235 + (230 - 235) * t)
        draw.line([(0, yy), (width, yy)], fill=(r, g, b))
    grass_h = height - sky_h
    for yy in range(grass_h):
        t = yy / max(grass_h - 1, 1)
        r = int(144 + (50 - 144) * t)
        g = int(238 + (205 - 238) * t)
        b = int(144 + (50 - 144) * t)
        draw.line([(0, sky_h + yy), (width, sky_h + yy)], fill=(r, g, b))
    road_h = int(grass_h * 0.3)
    road_y = sky_h + (grass_h - road_h) // 2
    draw.rectangle([0, road_y, width, road_y + road_h], fill=(222, 184, 135))
    draw.line([(0, road_y), (width, road_y)], fill=(139, 69, 19), width=2)
    draw.line([(0, road_y + road_h), (width, road_y + road_h)], fill=(139, 69, 19), width=2)
    current_x = padding
    building_y = sky_h - 10
    for im in images:
        y = building_y - im.height + 16
        img.paste(im, (current_x, y), im)
        current_x += im.width + spacing
    img.save(out_path, "PNG")
    return out_path, width, height
ITEMS_PER_ROW = 4
ITEM_W = 280
ITEM_H = 300
PADDING = 20
IMAGE_SIZE = 100
SECTION_GAP = 24
HEADER_H = 50
def _draw_header(draw, text, x, y, width):
    draw.rounded_rectangle([x, y, x + width, y + HEADER_H], radius=10, fill=(74, 144, 226))
    font = get_font(24)
    draw.text((x + width // 2, y + HEADER_H // 2), text, font=font, fill=(255, 255, 255), anchor="mm")
def _draw_shop_item(img, draw, x, y, code, item, land_price, is_seed):
    draw.rounded_rectangle([x, y, x + ITEM_W, y + ITEM_H], radius=15, fill=(255, 255, 255), outline=(225, 228, 232), width=1)
    product_code = item.get("cropImageCode") or item["code"]
    icon_img = _shop_icon_image(product_code)
    text_top = y + 40
    if icon_img:
        scale = min(IMAGE_SIZE / icon_img.width, IMAGE_SIZE / icon_img.height)
        w, h = int(icon_img.width * scale), int(icon_img.height * scale)
        resized = icon_img.resize((w, h), Image.NEAREST)
        img.paste(resized, (x + (ITEM_W - w) // 2, y + 20), resized)
        text_top = y + 20 + h + 16
    font_name = get_font(20)
    font_code = get_font(18)
    font_price = get_font(17)
    font_small = get_font(15)
    draw.text((x + ITEM_W // 2, text_top), item["name"], font=font_name, fill=(44, 62, 80), anchor="mm")
    draw.text((x + ITEM_W // 2, text_top + 28), f"Mã: {item['code']}", font=font_code, fill=(44, 62, 80), anchor="mm")
    if is_seed:
        draw.text((x + ITEM_W // 2, text_top + 58), f"💰 {item['seedPrice']:,}đ", font=font_price, fill=(231, 76, 60), anchor="mm")
        draw.text((x + ITEM_W // 2, text_top + 86), f"⏱️ {item['growthTime'] // 60} phút", font=font_price, fill=(52, 152, 219), anchor="mm")
        draw.text((x + ITEM_W // 2, text_top + 114), f"💎 {item['harvestValue']:,}đ", font=font_price, fill=(39, 174, 96), anchor="mm")
    else:
        price = land_price if code == "LAND" else item["price"]
        draw.text((x + ITEM_W // 2, text_top + 58), f"💰 {price:,} VNĐ", font=font_price, fill=(231, 76, 60), anchor="mm")
        words = item["description"].split(" ")
        line, y_pos, lines = "", text_top + 88, []
        for w in words:
            test = f"{line}{w} "
            if font_small.getlength(test) > ITEM_W - 40:
                lines.append(line)
                line = f"{w} "
            else:
                line = test
        lines.append(line)
        for ln in lines[:3]:
            draw.text((x + ITEM_W // 2, y_pos), ln.strip(), font=font_small, fill=(127, 140, 141), anchor="mm")
            y_pos += 22
def draw_shop(land_price, out_path):
    tools = list(SHOP_ITEMS.items())
    seeds = list(CROPS.items())
    tool_rows = -(-len(tools) // ITEMS_PER_ROW)
    seed_rows = -(-len(seeds) // ITEMS_PER_ROW)
    width = (ITEM_W + PADDING) * ITEMS_PER_ROW + PADDING
    height = (ITEM_H + PADDING) * (tool_rows + seed_rows) + PADDING * 3 + HEADER_H * 2 + SECTION_GAP
    img = Image.new("RGB", (width, height), (246, 247, 249))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, "🛠️ KHU VỰC DỤNG CỤ 🛠️", PADDING, PADDING, width - PADDING * 2)
    cur_y = PADDING + HEADER_H + PADDING
    for i, (key, item) in enumerate(tools):
        row, col = divmod(i, ITEMS_PER_ROW)
        x = col * (ITEM_W + PADDING) + PADDING
        y = cur_y + row * (ITEM_H + PADDING)
        _draw_shop_item(img, draw, x, y, key, item, land_price, is_seed=False)
    cur_y += tool_rows * (ITEM_H + PADDING) + SECTION_GAP
    _draw_header(draw, "🌱 KHU VỰC HẠT GIỐNG 🌱", PADDING, cur_y, width - PADDING * 2)
    cur_y += HEADER_H + PADDING
    for i, (key, crop) in enumerate(seeds):
        row, col = divmod(i, ITEMS_PER_ROW)
        x = col * (ITEM_W + PADDING) + PADDING
        y = cur_y + row * (ITEM_H + PADDING)
        _draw_shop_item(img, draw, x, y, key, crop, land_price, is_seed=True)
    img.save(out_path, "PNG")
    return out_path, width, height