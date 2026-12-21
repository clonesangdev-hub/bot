from datetime import datetime
from io import BytesIO
import os, hashlib, random, re, requests
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import emoji as emoji_lib
from functions.services.artistcore.font.fontLibs import *
from functions.services.artistcore.font.fontLibs import ColorEmoji, next_emoji_unit, is_emoji_char
cachedir = "assets/cache"
white = (245, 248, 255)
lightgray = (180, 190, 215)
dimgray = (150, 160, 190)
bgTop = (13, 17, 28)
bgBot = (8, 10, 18)
glassFill = (255, 255, 255, 28)
def Gradient(w, h):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line(
            (0, y, w, y),
            fill=(
                int(bgTop[0] * (1 - t) + bgBot[0] * t),
                int(bgTop[1] * (1 - t) + bgBot[1] * t),
                int(bgTop[2] * (1 - t) + bgBot[2] * t),
            ),
        )
    return img.convert("RGBA")
BlobColorList = [
    (120, 170, 255, 60),
    (190, 120, 255, 55),
    (100, 140, 220, 55),
]
def Blobs(img):
    w, h = img.size
    layer = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(layer)
    for _ in range(12):
        rad = random.randint(400, 900)
        x = random.randint(-rad // 2, w)
        y = random.randint(-rad // 2, h)
        d.ellipse((x, y, x + rad, y + rad), fill=random.choice(BlobColorList))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(180)))
def _GetColorEmojiFont(size=64):
    return ColorEmoji.GetFont(size)
def _DrawColorEmoji(img, draw, ch, x, y, font_size):
    return ColorEmoji.Draw(img, draw, ch, x, y, font_size)
def IsEmoji(ch):
    return ch in emoji_lib.EMOJI_DATA
def DrawText(draw, text, font, efont, x, y, color):
    img = draw._image
    esize = efont.size if efont else font.size
    i = 0
    while i < len(text):
        unit, ni = next_emoji_unit(text, i)
        if is_emoji_char(unit[0]):
            w = ColorEmoji.Draw(img, draw, unit, x, y, esize)
            if w > 0:
                x += w
                i = ni
                continue
        f = efont if is_emoji_char(unit[0]) else font
        draw.text((x, y), unit, fill=color, font=f)
        bb = draw.textbbox((x, y), unit, font=f)
        x += bb[2] - bb[0]
        i = ni
    return x
def GetTextWidthEmoji(draw, text, font, efont):
    text = str(text or "").replace("\n", "  ")
    w = 0
    i = 0
    while i < len(text):
        unit, ni = next_emoji_unit(text, i)
        if is_emoji_char(unit[0]):
            cef = ColorEmoji.GetFont(efont.size if efont else font.size)
            if cef:
                try:
                    result = cef.getmask2(unit, mode="RGBA")
                    if result:
                        core, _ = result
                        w += core.size[0]
                        i = ni
                        continue
                except:
                    pass
        f = efont if is_emoji_char(unit[0]) else font
        w += draw.textlength(unit, font=f)
        i = ni
    return w
def FitText(draw, text, font, efont, maxw):
    text = str(text or "").replace("\n", "  ")
    if GetTextWidthEmoji(draw, text, font, efont) <= maxw:
        return text
    ell = "..."
    lim = maxw - GetTextWidthEmoji(draw, ell, font, efont)
    out = ""
    i = 0
    while i < len(text):
        unit, ni = next_emoji_unit(text, i)
        if GetTextWidthEmoji(draw, out + unit, font, efont) > lim:
            break
        out += unit
        i = ni
    return out + ell
def WrapText(draw, text, font, efont, maxw):
    text = str(text or "")
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for w in words:
            trial = w if not cur else cur + " " + w
            if GetTextWidthEmoji(draw, trial, font, efont) <= maxw:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines if lines else [text]
def LoadNetImage(url, size, timeout=15):
    w, h = size
    def blank():
        return Image.new("RGBA", (w, h), (25, 25, 25, 255))
    if not url or not isinstance(url, str):
        return blank()
    url = url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return blank()
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200 or not r.content:
            return blank()
        im = Image.open(BytesIO(r.content)).convert("RGBA")
        return im.resize((w, h), Image.LANCZOS)
    except:
        return blank()
def FitCover(img, size):
    tw, th = size
    iw, ih = img.size
    if iw <= 0 or ih <= 0:
        return img.resize((tw, th), Image.LANCZOS)
    s = max(tw / iw, th / ih)
    nw, nh = int(iw * s), int(ih * s)
    img = img.resize((nw, nh), Image.LANCZOS)
    x = (nw - tw) // 2
    y = (nh - th) // 2
    return img.crop((x, y, x + tw, y + th))
def CropSquare(img):
    w, h = img.size
    s = min(w, h)
    return img.crop(((w - s) // 2, (h - s) // 2, (w + s) // 2, (h + s) // 2))
def RoundedMask(bw, bh, radius, aa=4):
    mw, mh = bw * aa, bh * aa
    rr = int(min(radius, bw // 2, bh // 2) * aa)
    m = Image.new("L", (mw, mh), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, mw, mh), rr, fill=255)
    return m.resize((bw, bh), Image.LANCZOS)
def Glass(canvas, box, radius=36, alpha=glassFill, blur=26, aa=4):
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    blurimg = canvas.crop(box).filter(ImageFilter.GaussianBlur(blur))
    layer = Image.alpha_composite(blurimg, Image.new("RGBA", (bw, bh), alpha))
    mask = RoundedMask(bw, bh, radius, aa=aa)
    canvas.paste(layer, box, mask)
    border_pad = 12
    border_layer = Image.new(
        "RGBA", (bw + border_pad * 2, bh + border_pad * 2), (0, 0, 0, 0)
    )
    bd = ImageDraw.Draw(border_layer)
    bd.rounded_rectangle(
        (border_pad, border_pad, bw + border_pad, bh + border_pad),
        radius,
        outline=(255, 255, 255, 13),
        width=2,
    )
    border_layer = border_layer.filter(ImageFilter.GaussianBlur(1.2))
    canvas.alpha_composite(border_layer, (x1 - border_pad, y1 - border_pad))
def DrawIconLabel(draw, icon_name, text, fa_font, text_font, x, y, icon_color, text_color):
    icon = FaLib.Glyph(icon_name)
    draw.text((x, y), icon, font=fa_font, fill=icon_color)
    iw = draw.textlength(icon, font=fa_font)
    draw.text((x + iw + 10, y + 4), text, font=text_font, fill=text_color)
def Noise(img):
    w, h = img.size
    n = Image.new("L", (w, h))
    px = n.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = random.randint(120, 140)
    img.alpha_composite(Image.merge("RGBA", (n, n, n, Image.new("L", (w, h), 18))))
def ToDate(d):
    if not d:
        return "An"
    if isinstance(d, int):
        try:
            return datetime.fromtimestamp(d).strftime("%d/%m/%Y")
        except:
            return str(d)
    return str(d)
def ToDateMs(ts):
    if not ts:
        return "N/A"
    if isinstance(ts, int):
        try:
            v = ts / 1000 if ts > 10_000_000_000 else ts
            return datetime.fromtimestamp(v).strftime("%d/%m/%Y")
        except:
            return str(ts)
    return "N/A"
def SaveCard(img, outpath):
    os.makedirs(os.path.dirname(outpath) or ".", exist_ok=True)
    ext = (os.path.splitext(outpath)[1] or "").lower()
    if ext in (".jpg", ".jpeg"):
        img = img.convert("RGB") if img.mode == "RGBA" else img
        img.save(outpath, quality=85, optimize=True)
    else:
        img.save(outpath)
    return outpath
def PasteRoundedImage(dst, src, pos, size, radius, shadow=True):
    x, y = pos
    w, h = size
    im = CropSquare(src).resize((w, h), Image.LANCZOS)
    mask = RoundedMask(w, h, radius, aa=6)
    if shadow:
        sh = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle(
            (30, 30, 30 + w, 30 + h), radius=radius, fill=(0, 0, 0, 160)
        )
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        dst.alpha_composite(sh, (x - 30, y - 24))
    dst.paste(im, (x, y), mask)
def DrawIconBadge(img, cx, cy, r, icon, iconFont):
    d = ImageDraw.Draw(img)
    d.ellipse(
        (cx - r, cy - r, cx + r, cy + r),
        fill=(255, 255, 255, 22),
        outline=(255, 255, 255, 35),
        width=2,
    )
    bb = d.textbbox((0, 0), icon, font=iconFont)
    tw = bb[2] - bb[0]
    th = bb[3] - bb[1]
    x = cx - tw // 2 - bb[0]
    y = cy - th // 2 - bb[1] - 1
    for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        d.text((x + ox, y + oy), icon, font=iconFont, fill=(0, 0, 0, 180))
    d.text((x, y), icon, font=iconFont, fill=(245, 248, 255, 255))
def FlattenRGBA(img, bg=(12, 12, 12)):
    if img.mode != "RGBA":
        return img.convert("RGB")
    base = Image.new("RGB", img.size, bg)
    base.paste(img, mask=img.split()[-1])
    return base
def CreateUserInfoCard(outpath, usinfo, req_avatar_url=None, req_name=None):
    W = 1600
    coverurl = getattr(usinfo, "cover", None)
    avatarurl = getattr(usinfo, "avatar", None)
    name = getattr(usinfo, "zaloName", None) or getattr(usinfo, "displayName", None) or "Undefined"
    g0 = getattr(usinfo, "gender", None)
    gender = "Male" if g0 == 0 else "Female" if g0 == 1 else "Hiden by usr"
    phone = getattr(usinfo, "phoneNumber", None)
    if phone and str(phone).strip():
        p = str(phone).strip()
        half = max(len(p) // 2, 2)
        phone_hidden = p[:half] + "*" * (len(p) - half)
    else:
        phone_hidden = "Hiden by usr"
    dob = getattr(usinfo, "dob", None) or getattr(usinfo, "sdob", None)
    dob_str = ToDate(dob) if dob else "Hiden by usr"
    created = ToDateMs(getattr(usinfo, "createdTs", None))
    lastact = ToDateMs(getattr(usinfo, "lastActionTime", None))
    status = getattr(usinfo, "status", None) or getattr(usinfo, "bio", None) or ""
    is_mobile = getattr(usinfo, "isActive", 0) in (1, "1", True)
    is_pc = getattr(usinfo, "isActivePC", 0) in (1, "1", True)
    is_web = getattr(usinfo, "isActiveWeb", 0) in (1, "1", True)
    devices = []
    if is_mobile:
        devices.append("Mobile")
    if is_pc:
        devices.append("PC")
    if is_web:
        devices.append("Web")
    device_str = ", ".join(devices) if devices else "Hiden by usr"
    req_name = req_name or ""
    req_avatar_url = req_avatar_url or ""
    namefont = FontLib.Load("Darley-sans.otf", 80)
    labelfont = FontLib.Load("Darley-sans.otf", 36)
    valfont = FontLib.Load("Darley-sans.otf", 46)
    smallfont = FontLib.Load("Darley-sans.otf", 28)
    has_bio = bool(status and str(status).strip())
    bio_text = str(status).strip() if has_bio else "Hiden by usr"
    max_bio_w = 1000
    temp_img = Image.new("RGB", (W, 100))
    temp_d = ImageDraw.Draw(temp_img)
    if has_bio:
        bio_lines = WrapText(temp_d, bio_text, smallfont, None, max_bio_w)
        bio_line_count = len(bio_lines)
    else:
        bio_line_count = 1
    bio_h = labelfont.size + 16 + bio_line_count * (smallfont.size + 8) + 10
    H = min(max(1050, 100 + 340 + 24 + 100 + 3 * 105 + 16 + 28 + bio_h + 60), 2000)
    H = int(H)
    if coverurl:
        cov = LoadNetImage(str(coverurl), (W, H), timeout=10)
        bg = FitCover(cov, (W, H))
    else:
        av_for_bg = LoadNetImage(str(avatarurl or ""), (W, H), timeout=10)
        bg = FitCover(av_for_bg, (W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(48))
    tint = Image.new("RGBA", (W, H), (0, 0, 0, 160))
    bg.alpha_composite(tint)
    d = ImageDraw.Draw(bg)
    white = (255, 255, 255)
    label_c = (160, 160, 160)
    value_c = (235, 235, 235)
    muted_c = (120, 120, 120)
    av_size = 340
    av_radius = 34
    av_x = (W - av_size) // 2
    av_y = 80
    av = LoadNetImage(str(avatarurl or ""), (600, 600), timeout=10)
    PasteRoundedImage(bg, av, (av_x, av_y), (av_size, av_size), radius=av_radius, shadow=True)
    if d.textlength(name, font=namefont) > W - 200:
        namefont = FontLib.Load("Darley-sans.otf", 56)
    nw = d.textlength(name, font=namefont)
    nx = (W - nw) // 2
    ny = av_y + av_size + 24
    d.text((nx, ny), name, font=namefont, fill=white)
    col_w = 520
    col_gap = 120
    line_h = 105
    total_w = col_w * 2 + col_gap
    col_start_x = (W - total_w) // 2
    col_top = ny + 100
    left_pairs = [
        ("PHONE", phone_hidden),
        ("BIRTHDAY", dob_str),
        ("GENDER", gender),
    ]
    right_pairs = [
        ("CREATED", created),
        ("LAST ACTIVE", lastact),
        ("DEVICES", device_str),
    ]
    for i, (lbl, val) in enumerate(left_pairs):
        y = col_top + i * line_h
        cx = col_start_x + col_w // 2
        lw = d.textlength(lbl, font=labelfont)
        vw = d.textlength(val, font=valfont)
        d.text((cx - lw // 2, y), lbl, font=labelfont, fill=label_c)
        d.text((cx - vw // 2, y + labelfont.size + 4), val, font=valfont, fill=value_c)
    right_x = col_start_x + col_w + col_gap
    for i, (lbl, val) in enumerate(right_pairs):
        y = col_top + i * line_h
        cx = right_x + col_w // 2
        lw = d.textlength(lbl, font=labelfont)
        vw = d.textlength(val, font=valfont)
        d.text((cx - lw // 2, y), lbl, font=labelfont, fill=label_c)
        d.text((cx - vw // 2, y + labelfont.size + 4), val, font=valfont, fill=value_c)
    bio_top = col_top + len(left_pairs) * line_h + 16
    bw = d.textlength("BIO", font=labelfont)
    d.text(((W - bw) // 2, bio_top), "BIO", font=labelfont, fill=label_c)
    efont = FontLib.Load("emoji.ttf", smallfont.size)
    if has_bio:
        bio_start = bio_top + labelfont.size + 12
        for li, line in enumerate(bio_lines):
            lw = GetTextWidthEmoji(d, line, smallfont, efont)
            DrawText(d, line, smallfont, efont, (W - lw) // 2, bio_start + li * (smallfont.size + 8), value_c)
    else:
        lw = d.textlength(bio_text, font=smallfont)
        d.text(((W - lw) // 2, bio_top + labelfont.size + 12), bio_text, font=smallfont, fill=muted_c)
    if req_avatar_url or req_name:
        req_av_size = 44
        req_x = W - 28 - req_av_size
        req_y = 28
        if req_avatar_url:
            req_av = LoadNetImage(str(req_avatar_url), (200, 200), timeout=8)
            req_av = CropSquare(req_av).resize((req_av_size, req_av_size), Image.LANCZOS)
            req_mask = RoundedMask(req_av_size, req_av_size, req_av_size // 2, aa=4)
            bg.paste(req_av, (req_x, req_y), req_mask)
        req_label = f"Requested by {req_name}" if req_name else "Requested"
        rlw = d.textlength(req_label, font=smallfont)
        d.text((req_x - 16 - rlw, req_y + req_av_size // 2 - smallfont.size // 2),
               req_label, font=smallfont, fill=muted_c)
    outExt = (os.path.splitext(outpath)[1] or "").lower()
    if outExt in (".png", ".webp"):
        rgbPath = os.path.splitext(outpath)[0] + ".jpg"
    else:
        rgbPath = outpath
    rgb = FlattenRGBA(bg, (12, 12, 12))
    return SaveCard(rgb, rgbPath)
def _enhance_cover_url(url):
    url = str(url or "").strip()
    if not url.startswith("http"):
        return url
    base = url.split("?")[0]
    return re.sub(r"/w\d+/", "/w0/", base)
def CreateIfvCard(outpath, usinfo, width=1200, height=None):
    coverurl = getattr(usinfo, "cover", None)
    avatarurl = getattr(usinfo, "avatar", None)
    w = width
    if coverurl:
        coverurl = _enhance_cover_url(coverurl)
        try:
            r = requests.get(coverurl, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and r.content:
                rawCover = Image.open(BytesIO(r.content)).convert("RGBA")
                cw, ch = rawCover.size
            else:
                rawCover = None
                cw = ch = 0
        except:
            rawCover = None
            cw = ch = 0
        if cw > 0 and ch > 0 and cw >= ch:
            h = int(width * ch / cw)
        else:
            rawCover = None
            h = height or 628
    else:
        rawCover = None
        h = height or 628
    if rawCover:
        bg = rawCover.resize((w, h), Image.LANCZOS).convert("RGBA")
    else:
        bg = Image.new("RGBA", (w, h), (18, 20, 26, 255))
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    grad_h = int(h * 0.55)
    for y in range(grad_h):
        alpha = int(120 * (y / grad_h))
        od.line([(0, h - grad_h + y), (w, h - grad_h + y)], fill=(0, 0, 0, alpha))
    bg.alpha_composite(overlay)
    d = ImageDraw.Draw(bg)
    avatarSize = int(h * 0.34)
    padX = int(w * 0.06)
    padBetween = int(w * 0.045)
    maxTextW = w - padX * 2 - avatarSize - padBetween
    name = (
        getattr(usinfo, "zaloName", None)
        or getattr(usinfo, "displayName", None)
        or "Undefined"
    )
    baseNameSize = int(h * 0.10)
    minNameSize = int(h * 0.045)
    namefont = FontLib.Load("Dela-gothic-one.ttf", baseNameSize)
    efont = FontLib.Load("emoji.ttf", int(baseNameSize * 0.7))
    for sz in range(baseNameSize, minNameSize - 1, -2):
        tmp_font = FontLib.Load("Dela-gothic-one.ttf", sz)
        tmp_efont = FontLib.Load("emoji.ttf", int(sz * 0.7))
        if GetTextWidthEmoji(d, name, tmp_font, tmp_efont) <= maxTextW:
            namefont = tmp_font
            efont = tmp_efont
            break
        if sz == minNameSize:
            namefont = tmp_font
            efont = tmp_efont
    av = LoadNetImage(str(avatarurl or ""), (600, 600), timeout=10)
    avX = padX
    avY = (h - avatarSize) // 2
    iw, ih = av.size
    if iw <= 0 or ih <= 0:
        iw, ih = 1, 1
    scale = min(avatarSize / iw, avatarSize / ih)
    newW, newH = int(iw * scale), int(ih * scale)
    avResized = av.resize((newW, newH), Image.LANCZOS)
    avCanvas = Image.new("RGBA", (avatarSize, avatarSize), (0, 0, 0, 0))
    offsetX = (avatarSize - newW) // 2
    offsetY = (avatarSize - newH) // 2
    avCanvas.paste(avResized, (offsetX, offsetY))
    shad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shad)
    shadowPad = 6
    sd.rounded_rectangle([
        avX - shadowPad, avY - shadowPad,
        avX + avatarSize + shadowPad, avY + avatarSize + shadowPad,
    ], radius=int(avatarSize * 0.1), fill=(0, 0, 0, 60))
    bg.alpha_composite(shad.filter(ImageFilter.GaussianBlur(10)))
    avMask = RoundedMask(avatarSize, avatarSize, int(avatarSize * 0.08), aa=6)
    bg.paste(avCanvas, (avX, avY), avMask)
    textX = avX + avatarSize + padBetween
    nameBox = d.textbbox((0, 0), "Ay", font=namefont)
    nameH = nameBox[3] - nameBox[1]
    textY = avY + (avatarSize - nameH) // 2 - nameBox[1]
    nfit = FitText(d, name, namefont, efont, maxTextW)
    for ox, oy in ((-2, 2), (2, -2), (-2, -2), (2, 2)):
        DrawText(d, nfit, namefont, efont, textX + ox, textY + oy, (0, 0, 0, 180))
    DrawText(d, nfit, namefont, efont, textX, textY, (255, 255, 255, 255))
    rgb = FlattenRGBA(bg, (12, 12, 12))
    return SaveCard(rgb, outpath)
def CreateSmartThumbnail(outpath, imageUrl):
    w, h = 1600, 842
    raw = LoadNetImage(imageUrl, (2000, 2000), timeout=10)
    bg = FitCover(raw, (w, h))
    Noise(bg)
    rgb = FlattenRGBA(bg, (18, 18, 18))
    return SaveCard(rgb, outpath)
if __name__ == "__main__":
    userinfo = type(
        "UserInfo",
        (object,),
        {
            "avatar": "https://zpsocial2-f8-org.zadn.vn/faf210ccd29530cb6984.jpg",
            "cover": "https://cover-talk.zadn.vn/2/8/d/b/16/83068eb61a79b0d8d430adeee5da5975.jpg",
            "zaloName": "Phi Long",
            "userId": 123456789,
            "gender": 0,
            "dob": 631152000,
            "lastActionTime": 1625097600000,
            "createdTs": 1577836800000,
            "isActiveWeb": 1,
            "isActivePC": 0,
            "isActive": 1,
            "bizPkg": {"pkgId": 0},
        },
    )
    out = "test_info_card.jpg"
    print(CreateUserInfoCard(out, userinfo))