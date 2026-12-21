from __future__ import annotations
import os
import math
import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W = 900
PAD = 40
OPT_COLORS = [
    ((160, 70, 120), (100, 40, 90)),
    ((40, 70, 160), (25, 45, 110)),
    ((30, 110, 80), (20, 70, 55)),
    ((120, 70, 55), (80, 45, 40)),
]
OPT_LABELS = ["A", "B", "C", "D"]
_FCACHE = {}
def _font(size, bold=False):
    key = (size, bold)
    if key in _FCACHE:
        return _FCACHE[key]
    candidates = []
    rels_b = [
        "assets/font/BeVietnamPro/BeVietnamPro-Bold.ttf",
        "assets/font/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
        "assets/font/Nunito/static/Nunito-Bold.ttf",
        "assets/font/Nunito/Nunito-Bold.ttf",
        "assets/font/Goldman/Goldman-Bold.ttf",
    ]
    rels_r = [
        "assets/font/BeVietnamPro/BeVietnamPro-Regular.ttf",
        "assets/font/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
        "assets/font/Nunito/static/Nunito-Regular.ttf",
        "assets/font/Nunito/Nunito-Regular.ttf",
    ]
    abs_b = [
        "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Bold.ttf",
        "/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    abs_r = [
        "/usr/share/fonts/SlidesCarnival/google/Be Vietnam Pro/BeVietnamPro-Regular.ttf",
        "/usr/share/fonts/SlidesCarnival/google/Nunito/static/Nunito-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in (rels_b if bold else rels_r):
        candidates.append(Path(p))
        try:
            candidates.append(Path.cwd() / p)
        except Exception:
            pass
    candidates.extend(Path(p) for p in (abs_b if bold else abs_r))
    for fp in candidates:
        try:
            if fp.is_file():
                f = ImageFont.truetype(str(fp), size)
                _FCACHE[key] = f
                return f
        except Exception:
            continue
    f = ImageFont.load_default()
    _FCACHE[key] = f
    return f
def _mw(d, text, font):
    bb = d.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]
def _wrap(d, text, font, max_w):
    words = str(text).split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for w in words[1:]:
        trial = cur + " " + w
        if _mw(d, trial, font) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines
def _make_bg(w, h):
    base = np.zeros((h, w, 3), dtype=np.float32)
    for y in range(h):
        t = y / max(h - 1, 1)
        r = 8 + 6 * t
        g = 12 + 10 * t
        b = 28 + 18 * (1 - t)
        base[y, :] = (r, g, b)
    ys = np.linspace(0, 1, h)[:, None]
    xs = np.linspace(0, 1, w)[None, :]
    glow = np.exp(-((xs - 0.5) ** 2) / 0.18 - ((ys - 0.12) ** 2) / 0.08) * 28
    base[:, :, 0] += glow * 0.3
    base[:, :, 1] += glow * 0.5
    base[:, :, 2] += glow * 0.9
    rng = np.random.default_rng(42)
    n_stars = 80
    for _ in range(n_stars):
        sx = rng.integers(0, w)
        sy = rng.integers(0, h)
        bright = rng.integers(140, 220)
        rad = rng.integers(1, 2)
        y0, y1 = max(0, sy - rad), min(h, sy + rad + 1)
        x0, x1 = max(0, sx - rad), min(w, sx + rad + 1)
        base[y0:y1, x0:x1] = np.maximum(base[y0:y1, x0:x1], bright)
    arr = np.clip(base, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")
def _round_rect(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
def draw_quiz_card(
    question: str,
    options: list,
    q_index: int = 1,
    q_total: int = 5,
    score: int = 0,
    out_path: str = "quiz.png",
    title: str = "QUIZ THÁCH THỨC TIẾN SĨ",
) -> tuple:
    f_title = _font(36, bold=True)
    f_sub = _font(20)
    f_q = _font(26, bold=True)
    f_opt = _font(22, bold=True)
    f_foot = _font(16)
    tmp = Image.new("RGB", (10, 10))
    td = ImageDraw.Draw(tmp)
    max_qw = W - PAD * 2 - 20
    q_lines = _wrap(td, question, f_q, max_qw)
    q_block_h = len(q_lines) * 34 + 16
    opt_h = 64
    opt_gap = 14
    opts = list(options)[:4]
    while len(opts) < 4:
        opts.append("—")
    header_h = 120
    foot_h = 50
    H = header_h + q_block_h + 20 + len(opts) * (opt_h + opt_gap) + foot_h + 30
    img = _make_bg(W, H)
    d = ImageDraw.Draw(img)
    tw = _mw(d, "🧠  " + title, f_title)
    title_txt = title
    tw = _mw(d, title_txt, f_title)
    d.text(((W - tw) // 2, 28), title_txt, font=f_title, fill=(80, 200, 255, 255))
    sub = f"Câu {q_index}/{q_total}  ·  Điểm: {score}"
    sw = _mw(d, sub, f_sub)
    d.text(((W - sw) // 2, 72), sub, font=f_sub, fill=(160, 170, 190, 255))
    y = header_h
    for i, line in enumerate(q_lines):
        d.text((PAD + 8, y + i * 34), line, font=f_q, fill=(245, 248, 255, 255))
    y += q_block_h + 12
    for i, opt in enumerate(opts):
        c1, c2 = OPT_COLORS[i]
        box = (PAD, y, W - PAD, y + opt_h)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.rounded_rectangle(box, radius=16, fill=(*c1, 210))
        ld.rounded_rectangle(
            (PAD + 2, y + opt_h // 2, W - PAD - 2, y + opt_h - 2),
            radius=12, fill=(*c2, 90),
        )
        img.alpha_composite(layer)
        d = ImageDraw.Draw(img)
        label = OPT_LABELS[i]
        label_txt = f"{label}  {opt}"
        max_ow = W - PAD * 2 - 36
        if _mw(d, label_txt, f_opt) > max_ow:
            while len(opt) > 3 and _mw(d, f"{label}  {opt}…", f_opt) > max_ow:
                opt = opt[:-1]
            label_txt = f"{label}  {opt}…"
        d.text((PAD + 22, y + (opt_h - 28) // 2), label_txt, font=f_opt, fill=(255, 255, 255, 255))
        y += opt_h + opt_gap
    foot = "Trả lời:  A / B / C / D    ·    Thoát:  quiz end"
    fw = _mw(d, foot, f_foot)
    d.text(((W - fw) // 2, H - 36), foot, font=f_foot, fill=(130, 140, 160, 255))
    img.convert("RGB").save(out_path, "PNG", quality=95)
    return (W, H)