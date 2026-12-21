import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
W, H = 1600, 1000
FONT_BOLD = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_REG = [
    "data/assets/fonts/BeVietnamPro-Regular.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
_fc = {}
def gf(size, bold=True):
    k = (int(size), bold)
    if k in _fc: return _fc[k]
    for p in (FONT_BOLD if bold else FONT_REG):
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, int(size)); _fc[k] = f; return f
            except: pass
    f = ImageFont.load_default(); _fc[k] = f; return f
def tc(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w/2, y), text, font=font, fill=fill)
def draw_background(img):
    draw = ImageDraw.Draw(img)
    stops = [
        (0.00, (5, 14, 24)),
        (0.30, (10, 20, 27)),
        (0.50, (14, 24, 30)),
        (0.65, (21, 23, 32)),
        (0.80, (30, 21, 34)),
        (1.00, (42, 18, 37)),
    ]
    for x in range(W):
        t = x / (W - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                s = 0 if t1 == t0 else (t - t0) / (t1 - t0)
                r = int(c0[0] + (c1[0] - c0[0]) * s)
                g = int(c0[1] + (c1[1] - c0[1]) * s)
                b = int(c0[2] + (c1[2] - c0[2]) * s)
                break
        draw.line([(x, 0), (x, H)], fill=(r, g, b))
def draw_droplets(img, bounds=None):
    bx0, by0, bx1, by1 = bounds if bounds else (0, 0, W, H)
    rnd = random.Random(7)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    n = 55
    for _ in range(n):
        cx = rnd.uniform(bx0, bx1)
        cy = rnd.uniform(by0, by1)
        r = rnd.uniform(4, 15)
        body_alpha = rnd.randint(14, 34)
        pad = int(r * 2.2) + 4
        size = pad * 2
        drop = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        dd = ImageDraw.Draw(drop)
        dd.ellipse([pad-r, pad-r, pad+r, pad+r], fill=(210, 220, 235, body_alpha))
        dd.ellipse([pad-r*0.85, pad-r*0.7, pad+r*1.05, pad+r*1.1],
                    fill=(0, 0, 0, max(0, body_alpha//3)))
        drop = drop.filter(ImageFilter.GaussianBlur(r * 0.32))
        dd2 = ImageDraw.Draw(drop)
        dd2.ellipse([pad-r, pad-r, pad+r, pad+r],
                     outline=(255, 255, 255, min(70, body_alpha+28)), width=1)
        hr = max(1.2, r * 0.28)
        hx, hy = pad - r*0.38, pad - r*0.38
        dd2.ellipse([hx-hr, hy-hr, hx+hr, hy+hr],
                     fill=(255, 255, 255, min(200, body_alpha*3+60)))
        overlay.alpha_composite(drop, (int(cx-pad), int(cy-pad)))
    rgba = img.convert("RGBA")
    rgba.alpha_composite(overlay)
    img.paste(rgba.convert("RGB"))
def _ring_mask(size, radius, width):
    outer = Image.new("L", size, 0)
    ImageDraw.Draw(outer).rounded_rectangle(
        [0, 0, size[0]-1, size[1]-1], radius=radius, fill=255)
    inner = Image.new("L", size, 0)
    ir = max(0, radius - width)
    ImageDraw.Draw(inner).rounded_rectangle(
        [width, width, size[0]-1-width, size[1]-1-width], radius=ir, fill=255)
    return ImageChops.subtract(outer, inner)
def _soft_lift(img, x0, y0, cw, ch, radius):
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    t = np.clip((yy/max(ch-1,1))*0.7 + (xx/max(cw-1,1))*0.3, 0, 1)
    t = t*t*(3-2*t)
    alpha = (14 - 10*t).astype(np.uint8)
    tint = Image.new("RGBA", (cw, ch), (255, 255, 255, 0))
    tint.putalpha(Image.fromarray(alpha, mode="L"))
    mask_fill = _rounded_mask_local((cw, ch), radius)
    tint.putalpha(ImageChops.multiply(tint.split()[-1], mask_fill))
    rgba0 = img.convert("RGBA")
    layer0 = Image.new("RGBA", img.size, (0, 0, 0, 0))
    layer0.alpha_composite(tint, (x0, y0))
    rgba0.alpha_composite(layer0)
    img.paste(rgba0.convert("RGB"))
def _thin_border(img, x0, y0, x1, y1, radius, alpha=55):
    cw, ch = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=radius,
                          outline=(255, 255, 255, alpha), width=1)
    rgba = img.convert("RGBA")
    full = Image.new("RGBA", img.size, (0, 0, 0, 0))
    full.alpha_composite(layer, (x0, y0))
    rgba.alpha_composite(full)
    img.paste(rgba.convert("RGB"))
def frosted_panel(img, blurred_bg, x0, y0, x1, y1, radius=28):
    cw, ch = x1-x0, y1-y0
    _soft_lift(img, x0, y0, cw, ch, radius)
    _thin_border(img, x0, y0, x1, y1, radius, alpha=45)
def frosted_card(img, blurred_bg, x0, y0, x1, y1, radius=18, on=False):
    cw, ch = x1-x0, y1-y0
    _soft_lift(img, x0, y0, cw, ch, radius)
    _thin_border(img, x0, y0, x1, y1, radius, alpha=65)
def _rounded_mask_local(size, radius):
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,size[0]-1,size[1]-1], radius=radius, fill=255)
    return mask
def draw_ring(img, cx, cy, r, value, total):
    d = ImageDraw.Draw(img)
    d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=(55,55,80,160), width=12)
    pct = value / max(1, total)
    arc = 360 * pct
    steps = max(1, int(arc))
    for i in range(steps):
        t  = i / max(1, steps-1)
        rr = int(185 + t*50)
        gg = int(60  - t*15)
        bb = int(185 + t*20)
        d.arc([cx-r,cy-r,cx+r,cy+r], -90+i, -90+i+1.5,
              fill=(rr,gg,bb,240), width=12)
def draw_icon(draw, name, cx, cy, s=13, col=(210,215,232,200)):
    if name=="antispam":
        draw.rounded_rectangle([cx-s,cy-s//2-2,cx+s,cy+s//2+2],radius=4,outline=col,width=2)
        for dy in [-4,1,6]: draw.line([cx-s+5,cy+dy,cx+s-8,cy+dy],fill=col,width=1)
        draw.ellipse([cx+s-5,cy-5,cx+s+2,cy+2],fill=col)
    elif name=="antibot":
        draw.rounded_rectangle([cx-s+3,cy-s//2,cx+s-3,cy+s//2+3],radius=3,outline=col,width=2)
        draw.rectangle([cx-4,cy-s-2,cx+4,cy-s//2],outline=col,width=2)
        draw.line([cx-s-3,cy-2,cx-s+1,cy-2],fill=col,width=2)
        draw.line([cx+s-1,cy-2,cx+s+3,cy-2],fill=col,width=2)
        draw.ellipse([cx-3,cy+2,cx+3,cy+7],fill=col)
    elif name=="antivoice":
        draw.rounded_rectangle([cx-5,cy-s,cx+5,cy+3],radius=5,outline=col,width=2)
        draw.arc([cx-s+2,cy-6,cx+s-2,cy+s-2],0,180,fill=col,width=2)
        draw.line([cx,cy+s-2,cx,cy+s+4],fill=col,width=2)
        draw.line([cx-5,cy+s+4,cx+5,cy+s+4],fill=col,width=2)
    elif name=="verify":
        pts=[(cx,cy-s),(cx+s*.7,cy-s*.5),(cx+s,cy),(cx+s*.7,cy+s*.5),
             (cx,cy+s),(cx-s*.7,cy+s*.5),(cx-s,cy),(cx-s*.7,cy-s*.5)]
        draw.polygon(pts,outline=col,width=2)
        draw.line([cx-s//3,cy,cx-1,cy+s//3,cx+s//2,cy-s//3],fill=col,width=2)
    elif name=="autoduyet":
        draw.rounded_rectangle([cx-s,cy-s,cx+s,cy+s],radius=3,outline=col,width=2)
        draw.line([cx-s//2+1,cy,cx-1,cy+s//2,cx+s//2,cy-s//2],fill=col,width=2)
    elif name=="antilink":
        draw.arc([cx-s-2,cy-6,cx-2,cy+6],90,270,fill=col,width=3)
        draw.arc([cx+2,cy-6,cx+s+2,cy+6],270,90,fill=col,width=3)
        draw.line([cx-4,cy,cx+4,cy],fill=col,width=2)
    elif name=="antimage":
        draw.rectangle([cx-s,cy-s+2,cx+s,cy+s-2],outline=col,width=2)
        draw.ellipse([cx-3,cy-s+4,cx+3,cy-s+10],fill=col)
        draw.polygon([(cx-s+3,cy+s-4),(cx,cy-2),(cx+s-3,cy+s-4)],outline=col,width=2)
    elif name=="antistk":
        draw.ellipse([cx-s,cy-s,cx+s,cy+s],outline=col,width=2)
        draw.arc([cx-s+5,cy-4,cx+s-5,cy+s-3],10,170,fill=col,width=2)
        draw.ellipse([cx-s//2-2,cy-s//2-2,cx-s//2+3,cy-s//2+3],fill=col)
        draw.ellipse([cx+s//2-2,cy-s//2-2,cx+s//2+3,cy-s//2+3],fill=col)
    elif name=="security":
        pts=[(cx,cy-s),(cx+s,cy-s*.3),(cx+s,cy+s*.3),
             (cx,cy+s),(cx-s,cy+s*.3),(cx-s,cy-s*.3)]
        draw.polygon(pts,outline=col,width=2)
        draw.ellipse([cx-5,cy-5,cx+5,cy+5],fill=col)
    elif name=="antilag":
        draw.line([(cx-s,cy+6),(cx-s//3,cy-6),(cx+s//3,cy+4),(cx+s,cy-6)],fill=col,width=3)
        draw.polygon([(cx+s,cy-6),(cx+s-5,cy+2),(cx+s+5,cy+2)],fill=col)
def render_group_dashboard(out_path, modules_left, modules_right,
                           active, total, member_count):
    img = Image.new("RGB", (W, H), (10, 10, 22))
    draw_background(img)
    blurred_bg = img.filter(ImageFilter.GaussianBlur(28))
    MAR = 40
    FX0 = MAR; FY0 = 122; FX1 = W-MAR; FY1 = H-40
    PAD = 16
    frosted_panel(img, blurred_bg, FX0, FY0, FX1, FY1, radius=28)
    draw = ImageDraw.Draw(img)
    tc(draw, W//2, 12, "QUẢN LÝ NHÓM",        gf(72,True),  (245,246,252,255))
    tc(draw, W//2, 92, "BẢNG ĐIỀU KHIỂN BOT",  gf(27,False), (175,180,208,200))
    LEFT_W=295
    LX0=FX0+PAD; LY0=FY0+PAD; LX1=LX0+LEFT_W; LY1=FY1-PAD
    frosted_panel(img, blurred_bg, LX0, LY0, LX1, LY1, radius=20)
    draw = ImageDraw.Draw(img)
    draw.text((LX0+18,LY0+16),"TRẠNG THÁI",font=gf(24,True), fill=(245,246,252,255))
    draw.text((LX0+18,LY0+48),"HỆ THỐNG",  font=gf(16,False),fill=(155,162,192,198))
    rcx=LX0+LEFT_W//2; rcy=LY0+210; rr=85
    draw_ring(img, rcx, rcy, rr, active, total)
    draw = ImageDraw.Draw(img)
    tc(draw,rcx,rcy-30,f"{active}/{total}",gf(40,True), (245,246,252,255))
    tc(draw,rcx,rcy+12,"ACTIVE",           gf(15,False),(155,162,188,192))
    stats=[("BẢO MẠT","TỐI ƯU"),("HIỆU SUẤT","100%"),
           ("THÀNH VIÊN",str(member_count or 128)),("UPTIME","99.9%")]
    sy=rcy+rr+26
    for lab,val in stats:
        draw.text((LX0+18,sy),lab,font=gf(15,False),fill=(142,148,175,182))
        vw=draw.textlength(val,font=gf(18,True))
        draw.text((LX1-18-vw,sy),val,font=gf(18,True),fill=(228,234,252,240))
        sy+=34
    MX0=LX1+18; MX1=FX1-PAD
    MIDW=(MX1-MX0-12)//2
    CLX=MX0; CRX=MX0+MIDW+12
    HDY=FY0+PAD+2
    draw.text((CLX+2,HDY),    "TÍNH NĂNG",            font=gf(28,True), fill=(245,246,252,255))
    draw.text((CLX+2,HDY+36), "Trạng thái các module", font=gf(15,False),fill=(148,155,185,188))
    CARDS_Y=HDY+76
    AVAIL_H=FY1-PAD-CARDS_Y
    CARD_G=16
    CARD_H=(AVAIL_H-4*CARD_G)//5
    ICON_L=["antispam","antibot","antivoice","verify","autoduyet"]
    ICON_R=["antilink","antimage","antistk","security","antilag"]
    for i,(name,on,desc) in enumerate(modules_left):
        cy0=CARDS_Y+i*(CARD_H+CARD_G); cy1=cy0+CARD_H
        frosted_card(img,blurred_bg,CLX,cy0,CLX+MIDW,cy1,radius=18,on=on)
        draw=ImageDraw.Draw(img)
        icx=CLX+36; icy=cy0+CARD_H//2
        draw_icon(draw,ICON_L[i],icx,icy,s=16)
        draw.text((CLX+64,cy0+CARD_H//2-26),name,font=gf(25,True), fill=(240,242,252,255))
        draw.text((CLX+64,cy0+CARD_H//2+6),desc,font=gf(16,False),fill=(150,155,182,190))
        bw,bh=64,30; bx=CLX+MIDW-bw-12; by=cy0+(CARD_H-bh)//2
        if on:
            draw.rounded_rectangle([bx,by,bx+bw,by+bh],radius=7,fill=(26,150,72,220))
            tc(draw,bx+bw//2,by+7,"BẬT",gf(14,True),(232,255,238,255))
        else:
            draw.rounded_rectangle([bx,by,bx+bw,by+bh],radius=7,fill=(20,22,42,200))
            tc(draw,bx+bw//2,by+7,"TẮT",gf(14,True),(182,188,215,202))
    for i,(name,on,desc) in enumerate(modules_right):
        cy0=CARDS_Y+i*(CARD_H+CARD_G); cy1=cy0+CARD_H
        frosted_card(img,blurred_bg,CRX,cy0,CRX+MIDW,cy1,radius=18,on=on)
        draw=ImageDraw.Draw(img)
        icx=CRX+36; icy=cy0+CARD_H//2
        draw_icon(draw,ICON_R[i],icx,icy,s=16)
        draw.text((CRX+64,cy0+CARD_H//2-26),name,font=gf(25,True), fill=(240,242,252,255))
        draw.text((CRX+64,cy0+CARD_H//2+6),desc,font=gf(16,False),fill=(150,155,182,190))
        bw,bh=64,30; bx=CRX+MIDW-bw-12; by=cy0+(CARD_H-bh)//2
        if on:
            draw.rounded_rectangle([bx,by,bx+bw,by+bh],radius=7,fill=(26,150,72,220))
            tc(draw,bx+bw//2,by+7,"BẬT",gf(14,True),(232,255,238,255))
        else:
            draw.rounded_rectangle([bx,by,bx+bw,by+bh],radius=7,fill=(20,22,42,200))
            tc(draw,bx+bw//2,by+7,"TẮT",gf(14,True),(182,188,215,202))
    draw_droplets(img, bounds=(FX0, FY0, FX1, FY1))
    draw=ImageDraw.Draw(img)
    draw.line([FX0+10,H-38,FX1-10,H-38],fill=(255,255,255,14),width=1)
    fy=H-26; fr=4
    draw.ellipse([FX0+20-fr,fy-fr,FX0+20+fr,fy+fr],fill=(92,212,132,255))
    draw.text((FX0+32,fy-9),"SYSTEM ONLINE",font=gf(12,True),fill=(92,212,132,232))
    tc(draw,W//2,fy-9,"Tất cả module đã phản hồi",gf(11,False),(155,162,188,182))
    vw=draw.textlength("VERSION 1.2",font=gf(12,True))
    draw.text((FX1-20-vw,fy-9),"VERSION 1.2",font=gf(12,True),fill=(155,162,192,182))
    img.save(out_path)
    return out_path
if __name__ == "__main__":
    ml=[("ANTISPAM",False,"Chống spam tin nhắn"),("ANTIBOT",False,"Phát hiện bot"),
        ("ANTIVOICE",False,"Kiểm soát voice"),("VERIFY",False,"Xác minh thành viên"),
        ("AUTODUYET",False,"Tự động duyệt")]
    mr=[("ANTILINK",False,"Kiểm soát liên kết"),("ANTIMAGE",False,"Kiểm soát hình ảnh"),
        ("ANTISTK",False,"Kiểm soát sticker"),("SECURITY",True,"Bảo vệ nâng cao"),
        ("ANTILAG",False,"Giảm spam kết nối")]
    render_group_dashboard("menu.png",ml,mr,active=1,total=10,member_count=128)
    print("Done → menu.png")