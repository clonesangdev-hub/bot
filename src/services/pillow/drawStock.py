from __future__ import annotations
import os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H = 900, 560
PAD_L, PAD_R, PAD_T, PAD_B = 70, 30, 70, 80
_FCACHE = {}
def _font(size, bold=False):
    key = (size, bold)
    if key in _FCACHE:
        return _FCACHE[key]
    rels = [
        "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf" if bold else "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
        "assets/font/Be Vietnam Pro/BeVietnamPro-Bold.ttf" if bold else "assets/font/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
        "assets/font/Nunito/static/Nunito-Bold.ttf" if bold else "assets/font/Nunito/static/Nunito-Regular.ttf",
    ]
    abs_ = [
        "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Bold.ttf" if bold
        else "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in list(Path(r) for r in rels) + [Path.cwd() / r for r in rels] + [Path(a) for a in abs_]:
        try:
            if p.is_file():
                f = ImageFont.truetype(str(p), size)
                _FCACHE[key] = f
                return f
        except Exception:
            continue
    f = ImageFont.load_default()
    _FCACHE[key] = f
    return f
def _mw(d, t, f):
    b = d.textbbox((0, 0), t, font=f)
    return b[2] - b[0]
def draw_stock_chart(
    symbol: str,
    name: str,
    candles: list,
    out_path: str,
    change_pct: float = 0.0,
    price: float = 0.0,
) -> tuple:
    if not candles:
        candles = [{"o": 100, "h": 105, "l": 98, "c": 102, "v": 1000}]
    img = Image.new("RGB", (W, H), (12, 14, 22))
    d = ImageDraw.Draw(img)
    f_title = _font(28, True)
    f_sub = _font(18, True)
    f_axis = _font(14)
    f_small = _font(12)
    up = change_pct >= 0
    col = (0, 200, 120) if up else (230, 60, 70)
    sign = "+" if up else ""
    title = f"{symbol}  ·  {name}"
    d.text((PAD_L, 16), title, font=f_title, fill=(230, 235, 245))
    price_txt = f"{price:,.0f}  ({sign}{change_pct:.2f}%)".replace(",", ".")
    d.text((PAD_L, 48), price_txt, font=f_sub, fill=col)
    chart_top = PAD_T + 10
    chart_bot = H - PAD_B - 50
    vol_top = chart_bot + 8
    vol_bot = H - 28
    chart_left = PAD_L
    chart_right = W - PAD_R
    cw = chart_right - chart_left
    ch = chart_bot - chart_top
    highs = [c["h"] for c in candles]
    lows = [c["l"] for c in candles]
    vols = [c.get("v", 0) for c in candles]
    y_max = max(highs) * 1.02
    y_min = min(lows) * 0.98
    if y_max <= y_min:
        y_max = y_min + 1
    v_max = max(vols) if vols else 1
    if v_max <= 0:
        v_max = 1
    n = len(candles)
    slot = cw / max(n, 1)
    body_w = max(3, int(slot * 0.55))
    def y_price(p):
        return chart_bot - (p - y_min) / (y_max - y_min) * ch
    for i in range(5):
        yy = chart_top + i * ch / 4
        d.line([(chart_left, yy), (chart_right, yy)], fill=(35, 40, 55), width=1)
        val = y_max - (y_max - y_min) * i / 4
        t = f"{val:,.0f}".replace(",", ".")
        d.text((8, yy - 8), t, font=f_axis, fill=(120, 130, 150))
    for i, c in enumerate(candles):
        x = int(chart_left + i * slot + slot / 2)
        o, h, l, cl = c["o"], c["h"], c["l"], c["c"]
        bull = cl >= o
        ccol = (0, 190, 110) if bull else (220, 55, 65)
        d.line([(x, y_price(h)), (x, y_price(l))], fill=ccol, width=2)
        y1, y2 = y_price(max(o, cl)), y_price(min(o, cl))
        if abs(y2 - y1) < 2:
            y2 = y1 + 2
        d.rectangle([x - body_w // 2, y1, x + body_w // 2, y2], fill=ccol)
        vh = int((c.get("v", 0) / v_max) * (vol_bot - vol_top - 4))
        d.rectangle(
            [x - body_w // 2, vol_bot - vh, x + body_w // 2, vol_bot],
            fill=(*ccol[:3],) if True else ccol,
        )
    d.rectangle([chart_left, chart_top, chart_right, chart_bot], outline=(50, 55, 70), width=1)
    d.text((chart_left, vol_bot + 4), "Volume", font=f_small, fill=(100, 110, 130))
    img.save(out_path, "PNG", quality=95)
    return (W, H)