import json
import os
def load_json(path):
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Khong tim thay file du lieu bat buoc: {path}")
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"File JSON hong cu phap: {path} - {e}")
def hex_to_rgb(hex_color):
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Ma mau hex khong hop le: {hex_color}")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def hex_to_rgba(hex_color, alpha=255):
    r, g, b = hex_to_rgb(hex_color)
    return (r, g, b, alpha)
def lerp(a, b, t):
    return a + (b - a) * t
def lerp_color(c1, c2, t):
    return tuple(int(lerp(c1[i], c2[i], t)) for i in range(3))
_NUM_SUFFIXES = [
    (1_000_000_000_000_000_000, "Qi"),
    (1_000_000_000_000_000, "Qa"),
    (1_000_000_000_000, "T"),
    (1_000_000_000, "B"),
    (1_000_000, "M"),
    (1_000, "K"),
]
def format_number(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    neg = n < 0
    n = abs(n)
    for threshold, suffix in _NUM_SUFFIXES:
        if n >= threshold:
            val = n / threshold
            s = f"{val:.2f}".rstrip("0").rstrip(".")
            return f"{'-' if neg else ''}{s}{suffix}"
    if n == int(n):
        return f"{'-' if neg else ''}{int(n)}"
    return f"{'-' if neg else ''}{n:.2f}"
def clamp(value, lo, hi):
    return max(lo, min(hi, value))