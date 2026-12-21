from __future__ import annotations
from PIL import Image, ImageDraw
def with_alpha(color, alpha=255):
\
    if color is None:
        return (0, 0, 0, int(alpha))
    r, g, b = color[0], color[1], color[2]
    return (int(r), int(g), int(b), int(alpha))
def load_image_safe(path):
    try:
        return Image.open(path).convert("RGBA")
    except Exception:
        return None
def rounded_rect_mask(size, radius):
\
    w, h = int(size[0]), int(size[1])
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(radius), fill=255)
    return mask
def linear_gradient(size, color_from, color_to, vertical=True):
    w, h = int(size[0]), int(size[1])
    grad_mask = Image.linear_gradient("L")                                       
    if not vertical:
        grad_mask = grad_mask.rotate(-90, expand=True)
    grad_mask = grad_mask.resize((w, h))
    base = Image.new("RGBA", (w, h), with_alpha(color_from, 255))
    top = Image.new("RGBA", (w, h), with_alpha(color_to, 255))
    base.paste(top, (0, 0), grad_mask)
    return base
def paste_center(canvas, img, cx, cy):
    if img is None:
        return
    w, h = img.size
    x = int(cx - w / 2)
    y = int(cy - h / 2)
    if img.mode == "RGBA":
        canvas.paste(img, (x, y), img)
    else:
        canvas.paste(img, (x, y))
def format_number_short(n) -> str:
    try:
        n = float(n)
    except (TypeError, ValueError):
        return str(n)
    sign = "-" if n < 0 else ""
    n = abs(n)
    if n < 1000:
        if n == int(n):
            return f"{sign}{int(n)}"
        return f"{sign}{n:.1f}"
    units = [(1_000_000_000_000, "T"), (1_000_000_000, "B"), (1_000_000, "M"), (1_000, "K")]
    for threshold, suffix in units:
        if n >= threshold:
            val = n / threshold
            if val >= 100:
                return f"{sign}{val:.0f}{suffix}"
            elif val >= 10:
                return f"{sign}{val:.1f}{suffix}"
            else:
                return f"{sign}{val:.2f}{suffix}"
    return f"{sign}{int(n)}"