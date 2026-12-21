from PIL import Image, ImageDraw, ImageFont, ImageFilter
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np
import os
import requests
import unicodedata

EV_W, EV_H = 1200, 440
_FONT_DIR = Path("assets/font")
_VN_TZ = timezone(timedelta(hours=7))
_FONT_CACHE: dict = {}

_FONT_FILES = {
    "bold": [
        _FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Bold.ttf",
        _FONT_DIR / "Opensans" / "static" / "Opensans" / "OpenSans-Bold.ttf",
        _FONT_DIR / "Sarabun" / "Sarabun-Bold.ttf",
    ],
    "semi": [
        _FONT_DIR / "Opensans" / "static" / "Opensans" / "OpenSans-SemiBold.ttf",
        _FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Bold.ttf",
        _FONT_DIR / "Sarabun" / "Sarabun-SemiBold.ttf",
    ],
    "med": [
        _FONT_DIR / "Opensans" / "static" / "Opensans" / "OpenSans-Medium.ttf",
        _FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Regular.ttf",
        _FONT_DIR / "Sarabun" / "Sarabun-Medium.ttf",
    ],
    "reg": [
        _FONT_DIR / "BeVietnamPro" / "BeVietnamPro-Regular.ttf",
        _FONT_DIR / "Opensans" / "static" / "Opensans" / "OpenSans-Regular.ttf",
        _FONT_DIR / "Sarabun" / "Sarabun-Regular.ttf",
    ],
}

_THEMES = {
    "welcome": {
        "accent1": (16, 185, 129),
        "accent2": (56, 189, 248),
        "badge": "• CHÀO MỪNG THÀNH VIÊN MỚI",
        "phrase": "Chào mừng đến với {group}!",
        "count_fmt": "Thành viên thứ #{count}",
    },
    "leave": {
        "accent1": (245, 158, 11),
        "accent2": (251, 113, 133),
        "badge": "• TẠM BIỆT THÀNH VIÊN",
        "phrase": "Đã rời khỏi nhóm {group}",
        "count_fmt": "Còn lại: {count} thành viên",
    },
    "kick": {
        "accent1": (239, 68, 68),
        "accent2": (251, 146, 60),
        "badge": "• THÀNH VIÊN BỊ XÓA",
        "phrase": "Đã bị mời khỏi nhóm {group}",
        "count_fmt": "Còn lại: {count} thành viên",
    },
    "kick_block": {
        "accent1": (220, 38, 38),
        "accent2": (244, 63, 94),
        "badge": "• THÀNH VIÊN BỊ CHẶN",
        "phrase": "Đã bị chặn khỏi nhóm {group}",
        "count_fmt": "Còn lại: {count} thành viên",
    },
    "add_admin": {
        "accent1": (250, 204, 21),
        "accent2": (168, 85, 247),
        "badge": "• BỔ NHIỆM QUẢN TRỊ VIÊN",
        "phrase": "Đã trở thành Phó nhóm tại {group}",
        "count_fmt": "{count} thành viên",
    },
    "remove_admin": {
        "accent1": (129, 140, 248),
        "accent2": (244, 114, 182),
        "badge": "• GỠ QUYỀN QUẢN TRỊ",
        "phrase": "Đã gỡ quyền quản trị tại {group}",
        "count_fmt": "{count} thành viên",
    },
    "update": {
        "accent1": (56, 189, 248),
        "accent2": (139, 92, 246),
        "badge": "• CẬP NHẬT NHÓM",
        "phrase": "Thông tin nhóm {group} đã được cập nhật",
        "count_fmt": "{count} thành viên",
    },
    "update_setting": {
        "accent1": (56, 189, 248),
        "accent2": (139, 92, 246),
        "badge": "• THAY ĐỔI CÀI ĐẶT",
        "phrase": "Cài đặt mới tại nhóm {group}",
        "count_fmt": "{count} thành viên",
    },
    "join_request": {
        "accent1": (56, 189, 248),
        "accent2": (139, 92, 246),
        "badge": "• YÊU CẦU THAM GIA",
        "phrase": "Đang chờ duyệt vào nhóm {group}",
        "count_fmt": "{count} thành viên",
    },
    "new_link": {
        "accent1": (56, 189, 248),
        "accent2": (139, 92, 246),
        "badge": "• LINK MỜI MỚI",
        "phrase": "Đã tạo link mời mới cho nhóm {group}",
        "count_fmt": "{count} thành viên",
    },
}


def _safe_text(text: str) -> str:
    if not text:
        return ""
    return unicodedata.normalize("NFKC", str(text)).strip()


def _get_font(size: int, weight: str = "reg") -> ImageFont.FreeTypeFont:
    key = (int(size), weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    for p in _FONT_FILES.get(weight, _FONT_FILES["reg"]):
        if p.exists():
            try:
                f = ImageFont.truetype(str(p), int(size))
                _FONT_CACHE[key] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f


def _alpha_rrect(canvas: Image.Image, box, radius: int, fill=None, outline=None, width: int = 1):
    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
    bw, bh = max(1, x2 - x1), max(1, y2 - y1)
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        (0, 0, bw - 1, bh - 1), radius=radius, fill=fill, outline=outline, width=width
    )
    canvas.alpha_composite(layer, (x1, y1))


def _circle_mask(size: int, aa: int = 4) -> Image.Image:
    ms = size * aa
    m = Image.new("L", (ms, ms), 0)
    ImageDraw.Draw(m).ellipse((0, 0, ms - 1, ms - 1), fill=255)
    return m.resize((size, size), Image.LANCZOS)


def _cover_crop(img: Image.Image, w: int, h: int) -> Image.Image:
    iw, ih = img.size
    if iw <= 0 or ih <= 0:
        return img.resize((w, h), Image.LANCZOS)
    scale = max(w / iw, h / ih)
    nw, nh = max(w, int(iw * scale)), max(h, int(ih * scale))
    im = img.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - w) // 2
    y0 = (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def _load_avatar(url: str, size: int):
    if url and isinstance(url, str) and url.strip().startswith(("http://", "https://")):
        try:
            r = requests.get(url.strip(), timeout=7, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and r.content:
                im = Image.open(BytesIO(r.content)).convert("RGBA")
                return _cover_crop(im, size, size), im
        except Exception:
            pass
    return None, None


def _make_initial_avatar(name: str, size: int, accent1: tuple, accent2: tuple) -> Image.Image:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    t = np.clip((xx + yy) / max(1.0, 2.0 * (size - 1)), 0.0, 1.0)[..., None]
    c1 = np.array([accent1[0] * 0.45 + 22, accent1[1] * 0.45 + 24, accent1[2] * 0.45 + 38], dtype=np.float32)
    c2 = np.array([accent2[0] * 0.45 + 18, accent2[1] * 0.45 + 20, accent2[2] * 0.45 + 34], dtype=np.float32)
    rgb = np.clip(c1 + (c2 - c1) * t, 0, 255).astype(np.uint8)
    im = Image.fromarray(rgb, mode="RGB").convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    initial = (str(name or "?").strip()[:1] or "?").upper()
    fn = _get_font(int(size * 0.44), "bold")
    bb = d.textbbox((0, 0), initial, font=fn)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((size - tw) // 2 - bb[0], (size - th) // 2 - bb[1]), initial, font=fn, fill=(248, 250, 255, 255))
    return im


def _make_background(w: int, h: int, accent1: tuple, accent2: tuple, bg_path: str = "", raw_avatar=None) -> Image.Image:
    try:
        from src.services.pillow.globalBg import get_global_bg_path, make_global_bg_canvas
        effective_bg = bg_path if (bg_path and os.path.isfile(str(bg_path))) else get_global_bg_path()
        if effective_bg:
            gbg = make_global_bg_canvas(
                w, h, blur=4, dark_alpha=138, accent=accent1, accent_alpha=22, bg_path=effective_bg
            )
            if gbg is not None:
                return gbg
    except Exception:
        pass

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / max(1.0, w - 1)
    yn = yy / max(1.0, h - 1)
    top = np.array([10.0, 14.0, 26.0], dtype=np.float32)
    bot = np.array([14.0, 18.0, 34.0], dtype=np.float32)
    rgb = top + (bot - top) * yn[..., None]
    g1 = np.exp(-(((xn - 0.14) / 0.34) ** 2 + ((yn - 0.72) / 0.56) ** 2))[..., None]
    g2 = np.exp(-(((xn - 0.88) / 0.38) ** 2 + ((yn - 0.22) / 0.52) ** 2))[..., None]
    rgb = rgb + g1 * np.array(accent1, dtype=np.float32) * 0.28
    rgb = rgb + g2 * np.array(accent2, dtype=np.float32) * 0.24
    # Subtle diagonal ambient stripe glow
    diag = np.exp(-(((xn * 0.8 + yn * 0.45) - 0.65) / 0.35) ** 2)[..., None]
    rgb = rgb + diag * np.array([255.0, 255.0, 255.0], dtype=np.float32) * 0.025
    base = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    if bg_path and os.path.isfile(str(bg_path)):
        try:
            custom = Image.open(bg_path).convert("RGB")
            custom = _cover_crop(custom, w, h).filter(ImageFilter.GaussianBlur(radius=3))
            scrim = Image.new("RGBA", (w, h), (10, 14, 26, 140))
            composed = custom.convert("RGBA")
            composed.alpha_composite(scrim)
            tint = Image.new("RGBA", (w, h), (*accent1, 22))
            composed.alpha_composite(tint)
            return composed
        except Exception:
            pass

    if raw_avatar is not None:
        try:
            amb = _cover_crop(raw_avatar.convert("RGB"), w, h).filter(ImageFilter.GaussianBlur(radius=36))
            amb_arr = np.asarray(amb, dtype=np.float32)
            base_arr = np.asarray(base.convert("RGB"), dtype=np.float32)
            blended = np.clip(base_arr * 0.82 + amb_arr * 0.18, 0, 255).astype(np.uint8)
            base = Image.fromarray(blended, mode="RGB").convert("RGBA")
        except Exception:
            pass

    return base


def _gradient_bar(w: int, h: int, c1: tuple, c2: tuple) -> Image.Image:
    t = np.linspace(0.0, 1.0, max(1, w), dtype=np.float32)[None, :, None]
    a = np.array(c1, dtype=np.float32)
    b = np.array(c2, dtype=np.float32)
    line = np.clip(a + (b - a) * t, 0, 255).astype(np.uint8)
    arr = np.repeat(line, h, axis=0)
    alpha = np.full((h, w, 1), 220, dtype=np.uint8)
    rgba = np.concatenate([arr, alpha], axis=2)
    return Image.fromarray(rgba, mode="RGBA")


def _fit_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> str:
    text = str(text or "").strip()
    if not text:
        return ""
    if draw.textlength(text, font=font) <= max_w:
        return text
    ell = "…"
    room = max(10, max_w - draw.textlength(ell, font=font))
    out = ""
    for ch in text:
        if draw.textlength(out + ch, font=font) > room:
            break
        out += ch
    return out.rstrip() + ell


def _auto_fit_name(draw: ImageDraw.ImageDraw, text: str, max_w: int, max_sz: int = 46, min_sz: int = 32):
    for sz in range(max_sz, min_sz - 1, -2):
        f = _get_font(sz, "bold")
        if draw.textlength(text, font=f) <= max_w:
            return text, f, sz
    f = _get_font(min_sz, "bold")
    return _fit_text(draw, text, f, max_w), f, min_sz


def _wrap_2lines(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    text = str(text or "").strip()
    if not text:
        return []
    if draw.textlength(text, font=font) <= max_w:
        return [text]
    words = text.split()
    l1, idx = "", 0
    while idx < len(words):
        cand = (l1 + " " + words[idx]).strip()
        if draw.textlength(cand, font=font) <= max_w:
            l1 = cand
            idx += 1
        else:
            break
    if not l1:
        return [_fit_text(draw, text, font, max_w)]
    rem = " ".join(words[idx:]).strip()
    if not rem:
        return [l1]
    return [l1, _fit_text(draw, rem, font, max_w)]


def draw_event_card(data: dict, out_path: str, mode: str = "leave") -> str:
    data = data or {}
    theme = _THEMES.get(mode, _THEMES["update"])
    accent1 = theme["accent1"]
    accent2 = theme["accent2"]

    name_text = _safe_text(data.get("name", "")) or "Thành viên"
    group_name = _safe_text(data.get("group_name", "")) or "nhóm"
    sub_text = _safe_text(data.get("sub", "")) or theme["phrase"].format(group=group_name)
    approved_by = _safe_text(data.get("approved_by", ""))
    bg_path = str(data.get("bg_path") or "").strip()
    try:
        member_count = int(data.get("member_count") or 0)
    except Exception:
        member_count = 0

    av_size = 216
    av_img, raw_av = _load_avatar(data.get("avatar_url", ""), av_size)
    if av_img is None:
        av_img = _make_initial_avatar(name_text, av_size, accent1, accent2)

    canvas = _make_background(EV_W, EV_H, accent1, accent2, bg_path=bg_path, raw_avatar=raw_av)

    # Frosted glass card
    card_x1, card_y1, card_x2, card_y2 = 28, 26, EV_W - 28, EV_H - 26
    _alpha_rrect(
        canvas,
        (card_x1, card_y1, card_x2, card_y2),
        radius=28,
        fill=(12, 16, 28, 178),
        outline=(*accent1, 125),
        width=2,
    )

    # Top accent highlight bar
    bar_w = (card_x2 - card_x1) - 120
    bar = _gradient_bar(bar_w, 4, accent1, accent2)
    canvas.alpha_composite(bar, (card_x1 + 60, card_y1 + 1))

    # Avatar soft multi-layer glow
    av_cx, av_cy = 168, EV_H // 2
    glow_sz = av_size + 120
    glow = Image.new("RGBA", (glow_sz, glow_sz), (0, 0, 0, 0))
    gc = glow_sz // 2
    gd = ImageDraw.Draw(glow)
    gd.ellipse((gc - 128, gc - 128, gc + 128, gc + 128), fill=(*accent2, 58))
    gd.ellipse((gc - 118, gc - 118, gc + 118, gc + 118), fill=(*accent1, 95))
    glow = glow.filter(ImageFilter.GaussianBlur(20))
    canvas.alpha_composite(glow, (av_cx - gc, av_cy - gc))

    # Crisp accent ring + dark gap ring + circular avatar
    d_ring = ImageDraw.Draw(canvas, "RGBA")
    r_outer = av_size // 2 + 8
    d_ring.ellipse((av_cx - r_outer, av_cy - r_outer, av_cx + r_outer, av_cy + r_outer), fill=(*accent1, 240))
    r_gap = av_size // 2 + 4
    d_ring.ellipse((av_cx - r_gap, av_cy - r_gap, av_cx + r_gap, av_cy + r_gap), fill=(12, 16, 28, 255))
    canvas.paste(av_img, (av_cx - av_size // 2, av_cy - av_size // 2), _circle_mask(av_size))

    # Right content block — vertically centered inside card
    tx = 314
    max_w = EV_W - tx - 64
    d = ImageDraw.Draw(canvas, "RGBA")

    f_badge = _get_font(18, "bold")
    badge_txt = theme["badge"]
    bw = int(d.textlength(badge_txt, font=f_badge)) + 30
    bh = 36

    name_fit, f_name, name_sz = _auto_fit_name(d, name_text, max_w, max_sz=46, min_sz=32)

    f_sub = _get_font(24, "med")
    sub_lines = _wrap_2lines(d, sub_text, f_sub, max_w)
    sub_line_h = 33
    sub_block_h = len(sub_lines) * sub_line_h

    f_appr = _get_font(18, "reg")
    appr_h = 28 if approved_by else 0

    pill_h = 38
    gap_badge_name = 18
    gap_name_sub = 16
    gap_sub_pills = 26

    total_h = bh + gap_badge_name + name_sz + gap_name_sub + sub_block_h + appr_h + gap_sub_pills + pill_h
    cur_y = (EV_H - total_h) // 2

    # Status pill
    _alpha_rrect(canvas, (tx, cur_y, tx + bw, cur_y + bh), 18, (*accent1, 42), (*accent1, 165), 1)
    d.text((tx + 15, cur_y + 7), badge_txt, font=f_badge, fill=accent2 if mode == "welcome" else accent1)
    cur_y += bh + gap_badge_name

    # Member name with subtle drop shadow
    d.text((tx + 2, cur_y + 2), name_fit, font=f_name, fill=(0, 0, 0, 140))
    d.text((tx, cur_y), name_fit, font=f_name, fill=(250, 252, 255, 255))
    cur_y += name_sz + gap_name_sub

    # Subtitle / group line
    for ln in sub_lines:
        d.text((tx, cur_y), ln, font=f_sub, fill=(212, 222, 240, 255))
        cur_y += sub_line_h

    if approved_by:
        d.text((tx, cur_y + 2), _fit_text(d, f"Duyệt bởi: {approved_by}", f_appr, max_w), font=f_appr, fill=(158, 172, 198, 255))
        cur_y += appr_h

    cur_y += gap_sub_pills

    # Bottom info pills row
    px = tx
    if member_count > 0:
        f_cnt = _get_font(19, "bold")
        cnt_txt = theme["count_fmt"].format(count=member_count)
        cw = int(d.textlength(cnt_txt, font=f_cnt)) + 30
        _alpha_rrect(canvas, (px, cur_y, px + cw, cur_y + pill_h), 12, (*accent1, 34), (*accent1, 130), 1)
        d.text((px + 15, cur_y + 8), cnt_txt, font=f_cnt, fill=(238, 250, 255, 255))
        px += cw + 14

    f_time = _get_font(18, "med")
    now_vn = datetime.now(_VN_TZ).strftime("%H:%M  •  %d/%m/%Y")
    tw = int(d.textlength(now_vn, font=f_time)) + 28
    _alpha_rrect(canvas, (px, cur_y, px + tw, cur_y + pill_h), 12, (255, 255, 255, 18), (255, 255, 255, 58), 1)
    d.text((px + 14, cur_y + 8), now_vn, font=f_time, fill=(205, 215, 232, 255))

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    canvas.convert("RGB").save(out_path, quality=93, optimize=True)
    return out_path


def draw_join_leave_card(data: dict, out_path: str, mode: str = "welcome") -> str:
    target_mode = "welcome" if mode == "welcome" else "leave"
    return draw_event_card(data, out_path, mode=target_mode)
