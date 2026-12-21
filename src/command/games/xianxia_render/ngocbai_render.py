from __future__ import annotations
import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
try:
    from . import config
    from . import render as R
    from .ngocbai_config import NgocBaiPlayer
except ImportError:
    import config
    import render as R
    from ngocbai_config import NgocBaiPlayer
ASSETS_DIR = R.ASSETS_DIR
C_BG_DARK = (7, 10, 18, 255)
C_PANEL_BG = (13, 17, 28, 232)
C_PANEL_BORDER = (150, 178, 214, 165)
C_PANEL_BORDER_SOFT = (150, 178, 214, 70)
C_CELL_BG = (11, 15, 24, 235)
C_CELL_BORDER = (255, 255, 255, 22)
C_WHITE = (240, 244, 250, 255)
C_GRAY = (147, 160, 182, 255)
C_GRAY_DIM = (108, 118, 138, 255)
C_GOLD = (255, 205, 92, 255)
C_GOLD_GLOW = (255, 178, 60)
C_ICY = (150, 200, 240, 255)
C_ICY_GLOW = (90, 170, 230)
C_RED = (255, 92, 108, 255)
def _resolve_model_path(player: NgocBaiPlayer) -> str | None:
    for fname in [f"player_{player.dao}.png", f"{player.dao}.png", "player_default.png", "player.png"]:
        p = os.path.join(ASSETS_DIR, "character", fname)
        if os.path.isfile(p):
            return p
    return None
def _resolve_bg_path(player: NgocBaiPlayer) -> str | None:
    for fname in [f"bg_{player.dao}.png", f"{player.dao}.png", "bg_chinh.png", "nhanvat_bg.png"]:
        p = os.path.join(ASSETS_DIR, "background", fname)
        if os.path.isfile(p):
            return p
    return None
def _rrect(draw, box, radius, **kw):
    draw.rounded_rectangle(box, radius=radius, **kw)
def _fit_text(draw, txt, kind, start_size, max_w, min_size):
    size = start_size
    f = R._font(kind, size)
    tw, _ = R._twh(draw, txt, f)
    while tw > max_w and size > min_size:
        size -= 1
        f = R._font(kind, size)
        tw, _ = R._twh(draw, txt, f)
    return f
def _icon(canvas: Image.Image, kind: str, cx: int, cy: int, r: int, color: tuple, SS: int):
    d = ImageDraw.Draw(canvas)
    if kind == "hp":
        s = r
        d.pieslice([cx - s, cy - s, cx, cy + int(s * 0.2)], 180, 360, fill=color)
        d.pieslice([cx, cy - s, cx + s, cy + int(s * 0.2)], 180, 360, fill=color)
        d.polygon([(cx - s, cy - int(s * 0.05)), (cx + s, cy - int(s * 0.05)), (cx, cy + s)], fill=color)
    elif kind == "atk":
        d.line([cx - r, cy + r, cx + r, cy - r], fill=color, width=max(2, 2 * SS))
        d.line([cx - r, cy - r, cx + r, cy + r], fill=color, width=max(2, 2 * SS))
        d.ellipse([cx - r - 2 * SS, cy - r - 2 * SS, cx - r + 2 * SS, cy - r + 2 * SS], fill=color)
        d.ellipse([cx + r - 2 * SS, cy - r - 2 * SS, cx + r + 2 * SS, cy - r + 2 * SS], fill=color)
    elif kind == "def":
        d.polygon([(cx, cy - r), (cx + r, cy - int(r * 0.4)), (cx + r, cy + int(r * 0.3)),
                    (cx, cy + r), (cx - r, cy + int(r * 0.3)), (cx - r, cy - int(r * 0.4))], outline=color, width=max(2, 2 * SS))
    elif kind == "speed":
        d.polygon([(cx + int(r * 0.3), cy - r), (cx - int(r * 0.5), cy + int(r * 0.15)), (cx, cy + int(r * 0.15)),
                    (cx - int(r * 0.3), cy + r), (cx + int(r * 0.5), cy - int(r * 0.15)), (cx, cy - int(r * 0.15))],
                   fill=color)
    elif kind == "crit":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=max(2, 2 * SS))
        d.ellipse([cx - int(r * 0.4), cy - int(r * 0.4), cx + int(r * 0.4), cy + int(r * 0.4)], fill=color)
    elif kind == "dodge":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=max(2, 2 * SS))
        d.ellipse([cx - int(r * 0.35), cy - int(r * 0.35), cx + int(r * 0.35), cy + int(r * 0.35)], fill=color)
    elif kind == "linh_thach":
        d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=color)
    elif kind == "dao_tam":
        s = r * 0.8
        d.pieslice([cx - s, cy - s, cx, cy + int(s * 0.2)], 180, 360, fill=color)
        d.pieslice([cx, cy - s, cx + s, cy + int(s * 0.2)], 180, 360, fill=color)
        d.polygon([(cx - s, cy - int(s * 0.05)), (cx + s, cy - int(s * 0.05)), (cx, cy + s)], fill=color)
    elif kind == "than_binh":
        d.line([cx, cy - r, cx, cy + r], fill=color, width=max(2, 3 * SS))
        d.line([cx - int(r * 0.5), cy - int(r * 0.5), cx + int(r * 0.5), cy - int(r * 0.5)], fill=color, width=max(2, 2 * SS))
    elif kind == "chien_giap":
        d.polygon([(cx, cy - r), (cx + r, cy - int(r * 0.4)), (cx + r, cy + int(r * 0.3)),
                    (cx, cy + r), (cx - r, cy + int(r * 0.3)), (cx - r, cy - int(r * 0.4))], fill=color)
    elif kind == "linh_gioi":
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=max(2, 2 * SS))
        d.ellipse([cx - int(r * 0.5), cy - int(r * 0.5), cx + int(r * 0.5), cy + int(r * 0.5)], outline=color, width=max(1, SS))
def _draw_stat_cell(canvas, box, stat, SS):
    x0, y0, x1, y1 = [int(v) for v in box]
    bw, bh = x1 - x0, y1 - y0
    radius = 8 * SS
    layer = R._rgba(bw, bh)
    d = ImageDraw.Draw(layer)
    _rrect(d, [0, 0, bw - 1, bh - 1], radius, fill=C_CELL_BG, outline=C_CELL_BORDER, width=1 * SS)
    canvas.alpha_composite(layer, (x0, y0))
    icon_cx = x0 + 20 * SS
    icon_cy = y0 + bh // 2
    _icon(canvas, stat.icon, icon_cx, icon_cy, 9 * SS, C_WHITE, SS)
    f_lbl = R._font("bold", 13 * SS)
    d2 = ImageDraw.Draw(canvas)
    d2.text((x0 + 38 * SS, y0 + 9 * SS), stat.label, font=f_lbl, fill=C_WHITE)
    dash_y = y0 + 9 * SS + 17 * SS
    dx = x0 + 38 * SS
    while dx < x0 + 38 * SS + 46 * SS:
        d2.line([(dx, dash_y), (dx + 4 * SS, dash_y)], fill=C_GRAY_DIM, width=1 * SS)
        dx += 7 * SS
    val_txt = stat.value
    f_val = _fit_text(d2, val_txt, "bold", 15 * SS, bw - 56 * SS, 10 * SS)
    vw, vh = R._twh(d2, val_txt, f_val)
    vx = x1 - 12 * SS - vw
    vy = y0 + bh // 2 - vh // 2 - 1 * SS
    d2.text((vx, vy), val_txt, font=f_val, fill=C_WHITE)
    if stat.plus:
        f_plus = R._font("bold", 9 * SS)
        d2.text((vx + vw + 2 * SS, vy - 1 * SS), "+", font=f_plus, fill=C_GOLD)
def _draw_equip_cell(canvas, box, eq, SS):
    x0, y0, x1, y1 = [int(v) for v in box]
    bw, bh = x1 - x0, y1 - y0
    radius = 8 * SS
    layer = R._rgba(bw, bh)
    d = ImageDraw.Draw(layer)
    _rrect(d, [0, 0, bw - 1, bh - 1], radius, fill=C_CELL_BG, outline=C_CELL_BORDER, width=1 * SS)
    canvas.alpha_composite(layer, (x0, y0))
    _icon(canvas, eq.icon, x0 + 20 * SS, y0 + bh // 2, 9 * SS, C_GRAY, SS)
    d2 = ImageDraw.Draw(canvas)
    f_lbl = R._font("bold", 10 * SS)
    d2.text((x0 + 38 * SS, y0 + 9 * SS), eq.label, font=f_lbl, fill=C_GRAY)
    f_val = _fit_text(d2, eq.value, "bold", 13 * SS, bw - 46 * SS, 9 * SS)
    d2.text((x0 + 38 * SS, y0 + 24 * SS), eq.value, font=f_val, fill=C_WHITE)
def _draw_info_cell(canvas, box, label, value, SS, center_divider=False):
    x0, y0, x1, y1 = [int(v) for v in box]
    d = ImageDraw.Draw(canvas)
    f_lbl = R._font("bold", 10.5 * SS)
    d.text((x0, y0), label, font=f_lbl, fill=C_GRAY)
    f_val = _fit_text(d, value, "bold", 14 * SS, (x1 - x0), 9 * SS)
    d.text((x0, y0 + 17 * SS), value, font=f_val, fill=C_WHITE)
C_ALIGN_CHINH = (80, 200, 255)
C_ALIGN_MA = (255, 60, 60)
def _alignment_wave_points(x0: float, x1: float, cy: float, amp: float, phase: float, n_pts: int = 72):
    pts = []
    span = x1 - x0
    for i in range(n_pts):
        t = i / (n_pts - 1)
        x = x0 + span * t
        y = cy + amp * math.sin(t * math.pi * 2.6 + phase)
        pts.append((x, y, t))
    return pts
def _draw_alignment_wave(
    canvas: Image.Image,
    x0: float, x1: float, cy: float,
    amp: float, thickness: float,
    phase: float, t_marker: float,
    SS: int,
):
    W, H = canvas.size
    pts = _alignment_wave_points(x0, x1, cy, amp, phase)
    line_layer = R._rgba(W, H)
    ld = ImageDraw.Draw(line_layer)
    core_alpha = 195
    for i in range(len(pts) - 1):
        xa, ya, ta = pts[i]
        xb, yb, tb = pts[i + 1]
        tt = (ta + tb) / 2
        col = tuple(int(C_ALIGN_CHINH[k] * (1 - tt) + C_ALIGN_MA[k] * tt) for k in range(3))
        ld.line([(xa, ya), (xb, yb)], fill=(*col, core_alpha), width=max(1, int(thickness)))
    r_cap = thickness / 2
    ld.ellipse([pts[0][0] - r_cap, pts[0][1] - r_cap, pts[0][0] + r_cap, pts[0][1] + r_cap], fill=(*C_ALIGN_CHINH, core_alpha))
    ld.ellipse([pts[-1][0] - r_cap, pts[-1][1] - r_cap, pts[-1][0] + r_cap, pts[-1][1] + r_cap], fill=(*C_ALIGN_MA, core_alpha))
    halo = R._blur(line_layer, thickness * 2.0)
    canvas.paste(R._screen(canvas, halo), (0, 0))
    mid = R._blur(line_layer, thickness * 0.7)
    canvas.paste(R._screen(canvas, mid), (0, 0))
    canvas.alpha_composite(line_layer)
    mi = min(range(len(pts)), key=lambda i: abs(pts[i][2] - t_marker))
    mx, my, mt = pts[mi]
    mcol = tuple(int(C_ALIGN_CHINH[k] * (1 - mt) + C_ALIGN_MA[k] * mt) for k in range(3))
    marker_layer = R._rgba(W, H)
    mr = thickness * 1.15
    ImageDraw.Draw(marker_layer).ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(*mcol, 255))
    marker_glow = R._blur(marker_layer, thickness * 1.6)
    canvas.paste(R._screen(canvas, marker_glow), (0, 0))
    canvas.alpha_composite(marker_layer)
    label_y = cy + amp + thickness * 1.6
    f_end = R._font("bold", int(thickness * 1.35))
    R._glow_text(canvas, (x0, label_y), "CHÍNH", f_end, fill=(*C_ALIGN_CHINH, 255),
                 glow_color=C_ALIGN_CHINH, base_blur=thickness * 0.35, center=True)
    R._glow_text(canvas, (x1, label_y), "MA", f_end, fill=(*C_ALIGN_MA, 255),
                 glow_color=C_ALIGN_MA, base_blur=thickness * 0.35, center=True)
def _build_ngocbai_canvas(player: NgocBaiPlayer, supersample: int = 2):
    SS = max(1, int(supersample))
    BASE_W, BASE_H = 1000, 950
    W, H = BASE_W * SS, BASE_H * SS
    theme = config.get_theme(player.dao)
    canvas = R._create_xianxia_background(W, H, theme)
    dark_overlay = R._rgba(W, H, (4, 5, 10, 140))
    canvas.alpha_composite(dark_overlay)
    d = ImageDraw.Draw(canvas)
    f_title = R._font("bold", 30 * SS)
    d.text((20 * SS, 12 * SS), player.title, font=f_title, fill=C_WHITE)
    f_sub = R._font("regular", 14 * SS)
    id_line = f"ID: {player.player_id} | Tông Môn: "
    d.text((20 * SS, 50 * SS), id_line, font=f_sub, fill=C_GRAY)
    iw, _ = R._twh(d, id_line, f_sub)
    f_sub_b = R._font("bold", 14 * SS)
    d.text((20 * SS + iw, 50 * SS), player.sect, font=f_sub_b, fill=C_WHITE)
    p_x0, p_y0, p_x1, p_y1 = 8 * SS, 76 * SS, W - 8 * SS, H - 8 * SS
    p_w, p_h = p_x1 - p_x0, p_y1 - p_y0
    p_layer = R._rgba(p_w, p_h)
    pd = ImageDraw.Draw(p_layer)
    _rrect(pd, [0, 0, p_w - 1, p_h - 1], 22 * SS, fill=C_PANEL_BG, outline=C_PANEL_BORDER, width=2 * SS)
    _rrect(pd, [3 * SS, 3 * SS, p_w - 4 * SS, p_h - 4 * SS], 19 * SS, outline=C_PANEL_BORDER_SOFT, width=1 * SS)
    cut = 16 * SS
    for (gx, gy, dx1, dy1) in [(0, 0, 1, 1), (p_w, 0, -1, 1), (0, p_h, 1, -1), (p_w, p_h, -1, -1)]:
        pd.line([(gx + dx1 * cut, gy), (gx, gy), (gx, gy + dy1 * cut)], fill=(*C_GOLD[:3], 190), width=2 * SS)
    canvas.alpha_composite(p_layer, (p_x0, p_y0))
    port_x0 = p_x0 + 20 * SS
    port_y0 = p_y0 + 20 * SS
    port_w = 245 * SS
    port_h = 235 * SS
    port_x1, port_y1 = port_x0 + port_w, port_y0 + port_h
    port_layer = R._rgba(port_w, port_h)
    pld = ImageDraw.Draw(port_layer)
    _rrect(pld, [0, 0, port_w - 1, port_h - 1], 14 * SS, fill=(6, 8, 14, 255))
    glow = R._rgba(port_w, port_h)
    ImageDraw.Draw(glow).ellipse([port_w * 0.12, port_h * 0.10, port_w * 0.88, port_h * 0.85], fill=(255, 195, 90, 200))
    glow = R._blur(glow, 22 * SS)
    port_layer = R._screen(port_layer, glow)
    model_path = _resolve_model_path(player)
    if model_path:
        try:
            model_img = Image.open(model_path).convert("RGBA")
            scale = min(port_w * 0.92 / model_img.width, port_h * 0.98 / model_img.height)
            nw, nh = max(1, round(model_img.width * scale)), max(1, round(model_img.height * scale))
            model_scaled = model_img.resize((nw, nh), Image.LANCZOS)
            mx = (port_w - nw) // 2
            my = port_h - nh - 4 * SS
            port_layer.alpha_composite(model_scaled, (mx, my))
        except Exception:
            pass
    mask = Image.new("L", (port_w, port_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, port_w - 1, port_h - 1], radius=14 * SS, fill=255)
    canvas.paste(port_layer, (port_x0, port_y0), mask)
    ImageDraw.Draw(canvas).rounded_rectangle(
        [port_x0, port_y0, port_x1, port_y1], radius=14 * SS, outline=C_PANEL_BORDER, width=2 * SS
    )
    lc_y0 = port_y1 + 14 * SS
    lc_y1 = lc_y0 + 40 * SS
    lc_layer = R._rgba(port_w, lc_y1 - lc_y0)
    lcd = ImageDraw.Draw(lc_layer)
    _rrect(lcd, [0, 0, port_w - 1, lc_y1 - lc_y0 - 1], 8 * SS, fill=(30, 22, 8, 255), outline=C_GOLD, width=2 * SS)
    canvas.alpha_composite(lc_layer, (port_x0, lc_y0))
    R._glow_text(
        canvas, (port_x0 + port_w // 2, lc_y0 + 11 * SS), f"LỰC CHIẾN {player.luc_chien}",
        R._font("bold", 15 * SS), fill=C_GOLD, glow_color=C_GOLD_GLOW, base_blur=3 * SS, center=True,
    )
    name_x0 = port_x1 + 22 * SS
    badge_r = 55 * SS
    badge_cx = p_x1 - 20 * SS - badge_r
    name_x1 = badge_cx - badge_r - 22 * SS
    f_name = _fit_text(d, player.name, "bold", 34 * SS, name_x1 - name_x0, 18 * SS)
    R._glow_text(canvas, (name_x0, port_y0 + 6 * SS), player.name, f_name, fill=C_WHITE, glow_color=(200, 210, 230), base_blur=2.5 * SS)
    f_realm = _fit_text(d, player.realm, "bold", 19 * SS, name_x1 - name_x0, 12 * SS)
    R._glow_text(canvas, (name_x0, port_y0 + 44 * SS), player.realm, f_realm, fill=C_GOLD, glow_color=C_GOLD_GLOW, base_blur=3 * SS)
    subline = f"Hệ: {player.he} • Thần Đỗ: {player.than_do} • PK {player.pk_text}"
    f_subline = _fit_text(d, subline, "regular", 13 * SS, name_x1 - name_x0, 9 * SS)
    d.text((name_x0, port_y0 + 74 * SS), subline, font=f_subline, fill=C_GRAY)
    align_label = f"Trạng Thái Đạo Tâm: {player.alignment_status}"
    f_align_lbl = R._font("bold", 12.5 * SS)
    d.text((name_x0, port_y0 + 96 * SS), align_label, font=f_align_lbl, fill=C_GRAY)
    align_cy = port_y0 + 128 * SS
    align_amp = 13 * SS
    align_thickness = 7 * SS
    align_x0 = name_x0 + 26 * SS
    align_x1 = name_x1 - 10 * SS
    ImageDraw.Draw(canvas).ellipse(
        [badge_cx - badge_r, port_y0 - 4 * SS, badge_cx + badge_r, port_y0 - 4 * SS + badge_r * 2],
        fill=(10, 16, 26, 200), outline=C_ICY[:3], width=2 * SS,
    )
    bcy = port_y0 - 4 * SS + badge_r
    bd = ImageDraw.Draw(canvas)
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        x2 = badge_cx + math.cos(rad) * badge_r * 0.72
        y2 = bcy + math.sin(rad) * badge_r * 0.72
        bd.line([(badge_cx, bcy), (x2, y2)], fill=(*C_ICY[:3], 90), width=1 * SS)
    bd.ellipse([badge_cx - badge_r * 0.5, bcy - badge_r * 0.5, badge_cx + badge_r * 0.5, bcy + badge_r * 0.5], outline=(*C_ICY[:3], 140), width=1 * SS)
    R._glow_text(
        canvas, (badge_cx, bcy - 7 * SS), player.thien_menh_label, R._font("bold", 11 * SS),
        fill=C_ICY, glow_color=C_ICY_GLOW, base_blur=2.5 * SS, center=True,
    )
    grid_y0 = port_y1 + 68 * SS
    cell_h = 44 * SS
    cell_gap_y = 6 * SS
    cell_gap_x = 12 * SS
    grid_x0 = p_x0 + 20 * SS
    grid_x1 = p_x1 - 20 * SS
    cell_w = (grid_x1 - grid_x0 - cell_gap_x * 2) // 3
    for i, stat in enumerate(player.stats[:6]):
        row, col = divmod(i, 3)
        cx0 = grid_x0 + col * (cell_w + cell_gap_x)
        cy0 = grid_y0 + row * (cell_h + cell_gap_y)
        _draw_stat_cell(canvas, [cx0, cy0, cx0 + cell_w, cy0 + cell_h], stat, SS)
    res_y = grid_y0 + 2 * (cell_h + cell_gap_y) + 10 * SS
    res_items = [
        ("linh_thach", f"{player.linh_thach} Linh Thạch", C_ICY),
        ("dao_tam", f"Đạo Tâm {player.dao_tam}", C_RED),
        (None, f"Ma Tính {player.ma_tinh}", C_GOLD),
        (None, f"Thể Lực {player.the_luc_cur}/{player.the_luc_max}", C_WHITE),
    ]
    res_col_w = (grid_x1 - grid_x0) // 4
    f_res = R._font("bold", 12 * SS)
    for i, (icon_kind, txt, col) in enumerate(res_items):
        rx = grid_x0 + i * res_col_w
        tx = rx
        if icon_kind:
            _icon(canvas, icon_kind, rx + 8 * SS, res_y + 8 * SS, 7 * SS, col[:3], SS)
            tx = rx + 20 * SS
        ImageDraw.Draw(canvas).text((tx, res_y), txt, font=f_res, fill=col[:3])
    eq_y0 = res_y + 30 * SS
    eq_h = 44 * SS
    eq_w = (grid_x1 - grid_x0 - cell_gap_x * 2) // 3
    for i, eq in enumerate(player.equipment[:3]):
        ex0 = grid_x0 + i * (eq_w + cell_gap_x)
        _draw_equip_cell(canvas, [ex0, eq_y0, ex0 + eq_w, eq_y0 + eq_h], eq, SS)
    div_y = eq_y0 + eq_h + 26 * SS
    div_txt = player.section_title
    f_div = R._font("bold", 15 * SS)
    dtw, dth = R._twh(ImageDraw.Draw(canvas), div_txt, f_div)
    R._glow_text(canvas, (W // 2, div_y), div_txt, f_div, fill=C_GOLD, glow_color=C_GOLD_GLOW, base_blur=3 * SS, center=True)
    dia_r = 4 * SS
    for side in (-1, 1):
        dcx = W // 2 + side * (dtw / 2 + 16 * SS)
        dcy = div_y + dth / 2
        ImageDraw.Draw(canvas).polygon(
            [(dcx, dcy - dia_r), (dcx + dia_r, dcy), (dcx, dcy + dia_r), (dcx - dia_r, dcy)], fill=C_GOLD[:3]
        )
    info_y0 = div_y + 26 * SS
    info_y1 = p_y1 - 18 * SS
    info_layer = R._rgba(grid_x1 - grid_x0, info_y1 - info_y0)
    ImageDraw.Draw(info_layer).rounded_rectangle(
        [0, 0, (grid_x1 - grid_x0) - 1, (info_y1 - info_y0) - 1], radius=12 * SS, fill=(9, 12, 20, 210), outline=C_CELL_BORDER, width=1 * SS
    )
    canvas.alpha_composite(info_layer, (grid_x0, info_y0))
    pad = 20 * SS
    row1_y = info_y0 + 16 * SS
    col_w2 = (grid_x1 - grid_x0 - pad * 2 - 24 * SS) // 2
    _draw_info_cell(canvas, [grid_x0 + pad, row1_y, grid_x0 + pad + col_w2, row1_y + 38 * SS], player.row2.label_a, player.row2.value_a, SS)
    _draw_info_cell(canvas, [grid_x0 + pad + col_w2 + 24 * SS, row1_y, grid_x1 - pad, row1_y + 38 * SS], player.row2.label_b, player.row2.value_b, SS)
    row2_y = row1_y + 52 * SS
    col_w3 = (grid_x1 - grid_x0 - pad * 2 - 24 * SS * 2) // 3
    triples = [(player.row3.label_a, player.row3.value_a), (player.row3.label_b, player.row3.value_b), (player.row3.label_c, player.row3.value_c)]
    for i, (lbl, val) in enumerate(triples):
        cx0 = grid_x0 + pad + i * (col_w3 + 24 * SS)
        _draw_info_cell(canvas, [cx0, row2_y, cx0 + col_w3, row2_y + 38 * SS], lbl, val, SS)
    line_y = row2_y + 50 * SS
    dtxt = ImageDraw.Draw(canvas)
    cp_txt = _fit_text(dtxt, player.cong_phap_line, "regular", 12.5 * SS, grid_x1 - grid_x0 - pad * 2, 9 * SS)
    dtxt.text((grid_x0 + pad, line_y), player.cong_phap_line, font=cp_txt, fill=C_GRAY)
    ht_txt = _fit_text(dtxt, player.hanh_trinh_line, "regular", 12.5 * SS, grid_x1 - grid_x0 - pad * 2, 9 * SS)
    dtxt.text((grid_x0 + pad, line_y + 18 * SS), player.hanh_trinh_line, font=ht_txt, fill=C_GRAY)
    align_ctx = dict(
        x0=align_x0, x1=align_x1, cy=align_cy, amp=align_amp,
        thickness=align_thickness, t_marker=max(0.0, min(1.0, player.alignment_percent)),
    )
    return canvas, align_ctx, BASE_W, BASE_H, SS
def render_ngocbai(
    player: NgocBaiPlayer,
    output_path: str = "output/ngocbai.png",
    supersample: int = 2,
    fmt: str = "PNG",
    wave_phase: float = 0.0,
) -> tuple[int, int]:
    canvas, ctx, BASE_W, BASE_H, SS = _build_ngocbai_canvas(player, supersample)
    _draw_alignment_wave(canvas, ctx["x0"], ctx["x1"], ctx["cy"], ctx["amp"], ctx["thickness"], wave_phase, ctx["t_marker"], SS)
    final_img = canvas.convert("RGB") if fmt.upper() in ("JPEG", "JPG") else canvas
    if SS > 1:
        final_img = final_img.resize((BASE_W, BASE_H), Image.LANCZOS)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    if fmt.upper() in ("JPEG", "JPG"):
        final_img.convert("RGB").save(output_path, format="JPEG", quality=92, optimize=True)
    elif fmt.upper() == "GIF":
        final_img.convert("RGB").save(output_path, format="GIF")
    else:
        final_img.save(output_path, format="PNG")
    return BASE_W, BASE_H
def render_ngocbai_gif(
    player: NgocBaiPlayer,
    output_path: str = "output/ngocbai.gif",
    supersample: int = 1,
    n_frames: int = 24,
    frame_duration_ms: int = 70,
) -> tuple[int, int]:
    base_canvas, ctx, BASE_W, BASE_H, SS = _build_ngocbai_canvas(player, supersample)
    frames = []
    for i in range(n_frames):
        phase = (2 * math.pi) * (i / n_frames)
        frame = base_canvas.copy()
        _draw_alignment_wave(frame, ctx["x0"], ctx["x1"], ctx["cy"], ctx["amp"], ctx["thickness"], phase, ctx["t_marker"], SS)
        frame_rgb = frame.convert("RGB")
        if SS > 1:
            frame_rgb = frame_rgb.resize((BASE_W, BASE_H), Image.LANCZOS)
        frames.append(frame_rgb)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    frames[0].save(
        output_path, format="GIF", save_all=True, append_images=frames[1:],
        duration=frame_duration_ms, loop=0, optimize=True,
    )
    return BASE_W, BASE_H