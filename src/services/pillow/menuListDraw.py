from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import colorsys
W = 860
PAD = 36
LINE_H = 52
HEADER_H = 56
ITEM_H = 52
TOP_PAD = 70
BOTTOM_PAD = 60
BG_TOP    = (28, 40, 90)
BG_BOT    = (10, 10, 26)
SEC_BG    = (255,255,255,22)
SEC_BORD  = (120, 160, 255, 80)
ITEM_BG   = (255,255,255,10)
ITEM_BORD = (80, 100, 180, 40)
WHITE     = (255, 255, 255, 255)
GRAY      = (170, 170, 200, 220)
_BRIGHT = []
for _h in [60, 120, 180, 200, 280, 30]:
    r, g, b = colorsys.hls_to_rgb(_h/360, 0.82, 0.97)
    _BRIGHT.append((int(r*255), int(g*255), int(b*255)))
_FCACHE: dict = {}
_BOLD_RELS = [
    "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Bold.ttf",
    "assets/font/Opensans/static/OpenSans-Bold.ttf",
    "assets/font/Opensans/static/OpenSans_Condensed-Bold.ttf",
    "assets/font/Goldman/Goldman-Bold.ttf",
    "assets/font/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
    "assets/font/Nunito/Nunito-Bold.ttf",
    "assets/font/Nunito/static/Nunito-Bold.ttf",
]
_REG_RELS = [
    "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
    "assets/font/Opensans/static/Opensans/OpenSans-Regular.ttf",
    "assets/font/Opensans/static/OpenSans-Regular.ttf",
    "assets/font/Goldman/Goldman-Regular.ttf",
    "assets/font/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
    "assets/font/Nunito/Nunito-Regular.ttf",
    "assets/font/Nunito/static/Nunito-Regular.ttf",
]
_BOLD_ABS = [
    "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
    "/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/system/fonts/Roboto-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_REG_ABS = [
    "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
    "/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "/system/fonts/Roboto-Regular.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
def _find_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key in _FCACHE:
        return _FCACHE[key]
    candidates = []
    rels = _BOLD_RELS if bold else _REG_RELS
    abs_list = _BOLD_ABS if bold else _REG_ABS
    try:
        base = Path(__file__).resolve()
        for parent in list(base.parents)[:8]:
            for sub in rels:
                candidates.append(parent / sub)
    except Exception:
        pass
    for sub in rels:
        candidates.append(Path(sub))
        try:
            candidates.append(Path.cwd() / sub)
        except Exception:
            pass
    candidates.extend(Path(p) for p in abs_list)
    for fp in candidates:
        try:
            if fp.is_file():
                f = ImageFont.truetype(str(fp), size)
                _FCACHE[key] = f
                return f
        except Exception:
            continue
    try:
        f = ImageFont.load_default(size=size)
    except TypeError:
        f = ImageFont.load_default()
    _FCACHE[key] = f
    return f
def _gtext(img: Image.Image, xy: tuple, text: str, font, c1: tuple, c2: tuple):
    d    = ImageDraw.Draw(img)
    bbox = d.textbbox(xy, text, font=font)
    tw   = max(bbox[2] - bbox[0], 1)
    th   = bbox[3] - bbox[1]
    m = Image.new("L", (tw, th + 6), 0)
    ImageDraw.Draw(m).text((0, 0), text, font=font, fill=255)
    grad = Image.new("RGB", (tw, th + 6))
    for x in range(tw):
        t = x / max(tw - 1, 1)
        r = int(c1[0] + (c2[0] - c1[0]) * t)
        g = int(c1[1] + (c2[1] - c1[1]) * t)
        b = int(c1[2] + (c2[2] - c1[2]) * t)
        for y in range(th + 6):
            grad.putpixel((x, y), (r, g, b))
    grgba = grad.convert("RGBA")
    grgba.putalpha(m)
    img.alpha_composite(grgba, dest=(xy[0], xy[1]))
def _glass_card(canvas: Image.Image, x1, y1, x2, y2, radius=14,
                 bg_color=(255,255,255,18), border_color=(100,130,220,60)):
    w, h = x2 - x1, y2 - y1
    region = canvas.crop((x1, y1, x2, y2)).convert("RGBA")
    blur   = region.filter(ImageFilter.GaussianBlur(4))
    over   = Image.new("RGBA", (w, h), bg_color)
    merged = Image.alpha_composite(blur, over)
    mask = Image.new("L", (w * 2, h * 2), 0)
    r2 = min(radius * 2, w, h)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w*2, h*2), r2, fill=255)
    mask = mask.resize((w, h), Image.BILINEAR)
    canvas.paste(merged, (x1, y1), mask)
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle((0, 0, w, h), radius,
                                              outline=border_color, width=2)
    canvas.alpha_composite(border, (x1, y1))
def _make_bg(w: int, h: int) -> Image.Image:
    try:
        from src.services.pillow.globalBg import make_global_bg_canvas
        gbg = make_global_bg_canvas(w, h, blur=5, dark_alpha=158)
        if gbg is not None:
            return gbg
    except Exception:
        pass
    c = Image.new("RGB", (2, 2))
    c.putpixel((0, 0), BG_TOP)
    c.putpixel((1, 0), (40, 60, 120))
    c.putpixel((0, 1), (20, 20, 50))
    c.putpixel((1, 1), BG_BOT)
    return c.resize((w, h), Image.BILINEAR).convert("RGBA")
def _mw(draw, text, font):
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]
def _fit(draw, text, font, max_w):
    if _mw(draw, text, font) <= max_w:
        return text
    ell  = "..."
    room = max_w - _mw(draw, ell, font)
    out  = ""
    for ch in text:
        if _mw(draw, out + ch, font) > room:
            break
        out += ch
    return out + ell
def _calc_height(sections: list) -> int:
    h = TOP_PAD + 60
    for sec in sections:
        h += HEADER_H + 8
        items = sec.get("items", [])
        for item in items:
            cmd_txt  = item.get("cmd", "")
            desc_txt = " → " + item.get("desc", "")
            max_line = W - PAD * 2 - 30
            est = len(cmd_txt) * 14 + len(desc_txt) * 12
            if est > max_line:
                h += ITEM_H * 2 + 6
            else:
                h += ITEM_H + 6
        h += 16
    h += BOTTOM_PAD
    return max(h, 400)
def draw_command_menu_sections(
    sections: list,
    out_path: str,
    title: str = "DANH SÁCH LỆNH",
    page_num: int = 1,
    total_pages: int = 1,
    user_name: str = "",
    footer: str = "",
) -> tuple[int, int]:
    H = _calc_height(sections)
    canvas = _make_bg(W, H)
    d = ImageDraw.Draw(canvas, "RGBA")
    f_title  = _find_font(32, bold=True)
    f_sec    = _find_font(26, bold=True)
    f_cmd    = _find_font(22, bold=True)
    f_desc   = _find_font(20)
    f_footer = _find_font(18)
    color_idx = 0
    title_full = f"🎮  {title}"
    if total_pages > 1:
        title_full += f"  [{page_num}/{total_pages}]"
    tw = _mw(d, title_full, f_title)
    c1 = _BRIGHT[0]; c2 = _BRIGHT[2]
    _gtext(canvas, ((W - tw) // 2, 24), title_full, f_title, c1, c2)
    if user_name:
        uw = _mw(d, user_name, f_desc)
        d.text(((W - uw) // 2, 66), user_name, font=f_desc, fill=GRAY)
    y = TOP_PAD + 50
    for sec in sections:
        sec_name  = sec.get("name", "")
        sec_emoji = sec.get("emoji", "")
        items     = sec.get("items", [])
        _glass_card(canvas, PAD, y, W - PAD, y + HEADER_H,
                    radius=10, bg_color=(100, 130, 255, 30),
                    border_color=(120, 160, 255, 100))
        sec_txt = f"{sec_emoji}  {sec_name}"
        c1 = _BRIGHT[color_idx % len(_BRIGHT)]
        c2 = _BRIGHT[(color_idx + 2) % len(_BRIGHT)]
        color_idx += 1
        _gtext(canvas, (PAD + 12, y + (HEADER_H - 28) // 2), sec_txt, f_sec, c1, c2)
        y += HEADER_H + 8
        for item in items:
            icon_txt = item.get("icon", "")
            cmd_txt  = item.get("cmd", "")
            desc_txt = item.get("desc", "")
            full_key  = f"{icon_txt} {cmd_txt}"
            full_val  = f" → {desc_txt}"
            kw = _mw(d, full_key, f_cmd)
            vw = _mw(d, full_val, f_desc)
            wrap = (kw + vw + 20) > (W - PAD * 2 - 30)
            row_h = ITEM_H * 2 + 4 if wrap else ITEM_H
            _glass_card(canvas, PAD + 8, y, W - PAD - 8, y + row_h,
                        radius=8, bg_color=ITEM_BG, border_color=ITEM_BORD)
            c1 = _BRIGHT[color_idx % len(_BRIGHT)]
            c2 = _BRIGHT[(color_idx + 1) % len(_BRIGHT)]
            color_idx += 1
            tx = PAD + 18
            ty = y + (row_h // 2 - (ITEM_H // 2 if not wrap else 22))
            if wrap:
                _gtext(canvas, (tx, y + 8), full_key, f_cmd, c1, c2)
                max_desc = W - PAD * 2 - 50
                desc_fit = _fit(d, full_val, f_desc, max_desc)
                d.text((tx + 12, y + ITEM_H + 4), desc_fit, font=f_desc, fill=GRAY)
            else:
                _gtext(canvas, (tx, y + (row_h - 24) // 2), full_key, f_cmd, c1, c2)
                max_desc = W - PAD * 2 - kw - 50
                desc_fit = _fit(d, full_val, f_desc, max_desc)
                d.text((tx + kw, y + (row_h - 22) // 2), desc_fit, font=f_desc, fill=GRAY)
            y += row_h + 6
        y += 12
    if footer:
        fw = _mw(d, footer, f_footer)
        d.text(((W - fw) // 2, H - 36), footer, font=f_footer, fill=(*GRAY[:3], 150))
    canvas.convert("RGB").save(out_path, "JPEG", quality=90)
    return (W, H)