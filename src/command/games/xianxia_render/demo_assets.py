import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter
BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")
def make_background(path, w=1456, h=2607):
    img = Image.new("RGB", (w, h), (10, 6, 14))
    px = img.load()
    cx, cy = w / 2, h * 0.42
    max_d = math.hypot(w / 2, h * 0.6)
    top = (46, 18, 26)
    bottom = (8, 5, 10)
    for y in range(h):
        for x in range(0, w, 2):
            d = math.hypot(x - cx, y - cy) / max_d
            d = min(1.0, d)
            r = round(top[0] + (bottom[0] - top[0]) * d)
            g = round(top[1] + (bottom[1] - top[1]) * d)
            b = round(top[2] + (bottom[2] - top[2]) * d)
            px[x, y] = (r, g, b)
            if x + 1 < w:
                px[x + 1, y] = (r, g, b)
    img = img.filter(ImageFilter.GaussianBlur(2))
    d = ImageDraw.Draw(img)
    rng = random.Random(3)
    for _ in range(140):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.55)
        r = rng.uniform(0.5, 1.8)
        a = rng.randint(80, 200)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    d.ellipse([w * 0.62, h * 0.06, w * 0.62 + w * 0.16, h * 0.06 + w * 0.16],
              fill=(160, 40, 50))
    img.save(path)
def make_character_with_circle(path, w=900, h=1500):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    foot_y = h * 0.93
    cx = w / 2
    ring_w, ring_h = w * 0.62, w * 0.62 * 0.30
    for i, (rw, alpha) in enumerate([(1.0, 90), (0.72, 160), (0.5, 220)]):
        rr_w, rr_h = ring_w * rw, ring_h * rw
        d.ellipse([cx - rr_w / 2, foot_y - rr_h / 2, cx + rr_w / 2, foot_y + rr_h / 2],
                   outline=(255, 40, 60, alpha), width=4)
    body_top = h * 0.10
    d.ellipse([cx - w * 0.10, body_top, cx + w * 0.10, body_top + w * 0.20], fill=(235, 210, 200, 255))
    d.rounded_rectangle([cx - w * 0.16, body_top + w * 0.18, cx + w * 0.16, foot_y * 0.72],
                         radius=int(w * 0.05), fill=(30, 20, 40, 255))
    d.rounded_rectangle([cx - w * 0.20, foot_y * 0.70, cx + w * 0.20, foot_y * 0.78],
                         radius=int(w * 0.04), fill=(20, 14, 28, 255))
    for side in (-1, 1):
        d.rounded_rectangle([cx + side * w * 0.10 - w * 0.045, foot_y * 0.76,
                              cx + side * w * 0.10 + w * 0.045, foot_y * 0.98],
                             radius=int(w * 0.03), fill=(18, 12, 24, 255))
    glow = img.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    r, g, b, a = glow.split()
    a = a.point(lambda p: int(p * 0.5))
    out.alpha_composite(Image.merge("RGBA", (r, g, b, a)))
    out.alpha_composite(img)
    out.save(path)
if __name__ == "__main__":
    os.makedirs(os.path.join(ASSETS, "background"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "character"), exist_ok=True)
    make_background(os.path.join(ASSETS, "background", "nhanvat_bg.png"))
    make_character_with_circle(os.path.join(ASSETS, "character", "player.png"))
    print("Đã tạo asset demo (placeholder) — thay PNG thật khi sẵn sàng, không cần sửa code.")