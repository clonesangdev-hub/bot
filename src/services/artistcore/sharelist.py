import os, random
from PIL import Image, ImageDraw, ImageFilter
from functions.services.artistcore.font.fontLibs import FontLib
W = 1200
PAD = 40
BgTop = (13, 17, 28)
BgBot = (8, 10, 18)
GlassFill = (255, 255, 255, 20)
BlobColors = [
    (120, 170, 255, 60),
    (190, 120, 255, 55),
    (120, 255, 200, 50),
]
White = (246, 248, 255)
Sub = (188, 196, 220)
Dim = (130, 145, 175)
Gold = (255, 215, 0)
def gradient(w, h):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1)
        d.line((0, y, w, y), fill=(
            int(BgTop[0] * (1 - t) + BgBot[0] * t),
            int(BgTop[1] * (1 - t) + BgBot[1] * t),
            int(BgTop[2] * (1 - t) + BgBot[2] * t),
        ))
    return img.convert("RGBA")
def blobs(base):
    w, h = base.size
    layer = Image.new("RGBA", base.size)
    d = ImageDraw.Draw(layer)
    for _ in range(10):
        rad = random.randint(300, 700)
        x = random.randint(-rad // 2, w)
        y = random.randint(-rad // 2, h)
        d.ellipse((x, y, x + rad, y + rad), fill=random.choice(BlobColors))
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(140)))
def round_mask(w, h, r, aa=4):
    mw, mh = w * aa, h * aa
    rr = int(min(r, w // 2, h // 2) * aa)
    m = Image.new("L", (mw, mh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, mw, mh), rr, fill=255)
    return m.resize((w, h), Image.LANCZOS)
def glass(canvas, box, radius=30, alpha=GlassFill):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    blur = canvas.crop(box).filter(ImageFilter.GaussianBlur(60))
    layer = Image.alpha_composite(blur, Image.new("RGBA", (bw, bh), alpha))
    mask = round_mask(bw, bh, radius)
    canvas.paste(layer, box, mask)
    bp = 8
    bl = Image.new("RGBA", (bw + bp * 2, bh + bp * 2), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bl)
    bd.rounded_rectangle((bp, bp, bw + bp, bh + bp), radius, outline=(255, 255, 255, 12), width=1)
    bl = bl.filter(ImageFilter.GaussianBlur(1))
    canvas.alpha_composite(bl, (x1 - bp, y1 - bp))
def draw_sharelist(items, out_path, prefix="!"):
    items = items or []
    n = len(items)
    row_h = 64
    gap = 10
    header_h = 140
    footer_h = 50
    cols = 2
    rows_per_col = (n + cols - 1) // cols
    content_h = rows_per_col * (row_h + gap)
    H = PAD * 2 + header_h + content_h + footer_h
    img = gradient(W, H)
    blobs(img)
    d = ImageDraw.Draw(img)
    glass(img, (PAD, PAD, W - PAD, H - PAD), radius=40)
    tf = FontLib.Load("Darley-sans.otf", 48)
    tt = "SHARE BOT LIST"
    tw = d.textbbox((0, 0), tt, font=tf)[2]
    d.text(((W - tw) // 2, PAD + 24), tt, font=tf, fill=White)
    sf = FontLib.Load("Darley-sans.otf", 22)
    st = f"Use {prefix}share <name or number> to download"
    try:
        sw = d.textbbox((0, 0), st, font=sf)[2]
        d.text(((W - sw) // 2, PAD + 88), st, font=sf, fill=Sub)
    except:
        pass
    inner_x = PAD + 30
    inner_w = W - PAD * 2 - 60
    col_w = (inner_w - gap) // cols
    nf = FontLib.Load("Darley-sans.otf", 28)
    ifont = FontLib.Load("Darley-sans.otf", 22)
    for i, (name, url) in enumerate(items):
        r = i // cols
        c = i % cols
        ix = inner_x + c * (col_w + gap)
        iy = PAD + header_h + r * (row_h + gap)
        glass(img, (ix, iy, ix + col_w, iy + row_h), radius=16, alpha=(255, 255, 255, 14))
        idx_text = f"{i+1}."
        iw = d.textlength(idx_text, font=ifont)
        d.text((ix + 16, iy + (row_h - ifont.size) // 2), idx_text, font=ifont, fill=Gold)
        d.text((ix + 16 + iw + 8, iy + (row_h - nf.size) // 2), name, font=nf, fill=White)
    ff = FontLib.Load("Darley-sans.otf", 20)
    ft = f"Total: {n} bots"
    fw = d.textbbox((0, 0), ft, font=ff)[2]
    d.text(((W - fw) // 2, H - PAD - footer_h + 14), ft, font=ff, fill=Dim)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    img.save(out_path, "PNG")
    return out_path, W, H