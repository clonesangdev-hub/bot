import os, json, math, random, re, time
from datetime import datetime as _dt
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops
from app.core.index import *
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
def _project_root():
    cur = BASE_DIR
    for _ in range(8):
        if os.path.isfile(os.path.join(cur, "main.py")) or os.path.isfile(os.path.join(cur, "start.sh")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return BASE_DIR
PROJECT_ROOT = _project_root()
DATA_DIR   = os.path.join("data", "yoyo")
DATA_FILE  = os.path.join(DATA_DIR, "players.json")
TMP_DIR    = os.path.join(DATA_DIR, "tmp")
CARDS_DIR  = os.path.join(BASE_DIR, "YoYoCards")
def _resolve_cards_dir():
    try:
        for entry in os.listdir(BASE_DIR):
            full = os.path.join(BASE_DIR, entry)
            if not os.path.isdir(full):
                continue
            norm = re.sub(r"[\s_\-]+", "", entry).lower()
            if norm in ("yoyocard", "yoyocards"):
                return full
    except Exception:
        pass
    return CARDS_DIR
GEM_COST_X1   = 10
GEM_COST_X10  = 100
GEM_COST_X20  = 180
DEFAULT_GACHA = 20
FREE_GEMS     = 150
TOWER_FLOORS  = 200
RARITY_ORDER = ["C","B","A","S","SSR","MYTHIC"]
RARITY_META  = {
    "C":      {"stars":1,"rate":45,"top":(176,180,190),"bot":(108,112,124),"glow":(200,205,215),"label":"Thường"},
    "B":      {"stars":2,"rate":26,"top":(120,210,140),"bot":(46,120,70),  "glow":(150,235,170),"label":"Hiếm"},
    "A":      {"stars":3,"rate":16,"top":(120,175,245),"bot":(40,80,170),  "glow":(160,205,255),"label":"Siêu Hiếm"},
    "S":      {"stars":4,"rate":9, "top":(205,140,245),"bot":(110,40,165), "glow":(225,175,255),"label":"Truyền Kỳ"},
    "SSR":    {"stars":5,"rate":3, "top":(255,208,90), "bot":(200,120,20), "glow":(255,230,150),"label":"Thần Thoại"},
    "MYTHIC": {"stars":6,"rate":1, "top":(255,120,230),"bot":(90,40,200),  "glow":(255,160,255),"label":"Tối Thượng"},
}
ATTR_META = {
    "LIGHT":  {"color":(255,224,130),"label":"Ánh Sáng"},
    "DARK":   {"color":(150,110,220),"label":"Bóng Tối"},
    "FIRE":   {"color":(255,120,80), "label":"Hoả"},
    "WATER":  {"color":(90,170,235), "label":"Thuỷ"},
    "EARTH":  {"color":(150,130,90), "label":"Thổ"},
    "WIND":   {"color":(110,210,170),"label":"Phong"},
    "DIVINE": {"color":(255,245,210),"label":"Thần"},
}
_font_cache = {}
_font_fail_warned = set()
_BOLD_PATHS = [
    os.path.join(PROJECT_ROOT, "data", "assets", "fonts", "BeVietnamPro-Bold.ttf"),
    os.path.join(PROJECT_ROOT, "modules", "cache", "font", "BeVietnamPro-Bold.ttf"),
    os.path.join(PROJECT_ROOT, "src", "command", "chat_bot", "cache", "font", "BeVietnamPro-Bold.ttf"),
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]
_REG_PATHS = [
    os.path.join(PROJECT_ROOT, "data", "assets", "fonts", "BeVietnamPro-Regular.ttf"),
    os.path.join(PROJECT_ROOT, "data", "assets", "fonts", "BeVietnamPro-Medium.ttf"),
    os.path.join(PROJECT_ROOT, "modules", "cache", "font", "BeVietnamPro-Regular.ttf"),
    os.path.join(PROJECT_ROOT, "modules", "cache", "font", "BeVietnamPro-Medium.ttf"),
    os.path.join(PROJECT_ROOT, "src", "command", "chat_bot", "cache", "font", "BeVietnamPro-Regular.ttf"),
    "data/assets/fonts/BeVietnamPro-Regular.ttf",
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_glyph_checked = False
_RISKY_CHARS = ["Đ","đ","ắ","ệ","ữ","ộ"]
def _check_vn_glyphs(font, path):
    global _glyph_checked
    if _glyph_checked: return
    _glyph_checked = True
    missing = []
    for ch in _RISKY_CHARS:
        try:
            bbox = font.getmask(ch).getbbox()
            if bbox is None:
                missing.append(ch)
        except Exception:
            missing.append(ch)
    if missing:
        print(f"[yoyo][font][CẢNH BÁO] Font '{path}' có thể KHÔNG vẽ được các ký tự: "
              f"{missing} (đây là nguồn gốc lỗi hiện dấu '?' trong ảnh). "
              f"Nên đổi sang font khác có đủ bộ chữ tiếng Việt, ví dụ BeVietnamPro "
              f"hoặc Noto Sans full, đặt đúng đường dẫn trong _BOLD_PATHS/_REG_PATHS.")
def _gf(size, bold=True):
    k=(int(size),bool(bold))
    if k in _font_cache: return _font_cache[k]
    for p in (_BOLD_PATHS if bold else _REG_PATHS):
        if os.path.exists(p):
            try:
                f=ImageFont.truetype(p,int(size)); _font_cache[k]=f
                _check_vn_glyphs(f, p)
                return f
            except: pass
    if k not in _font_fail_warned:
        _font_fail_warned.add(k)
        print(f"[yoyo][font] Không tìm thấy font thật cho size={size} bold={bold}, "
              f"đang dùng font mặc định (sẽ vỡ dấu tiếng Việt). Đã thử: "
              f"{_BOLD_PATHS if bold else _REG_PATHS}")
    return ImageFont.load_default()
def _tc(draw,cx,y,text,font,fill):
    w=draw.textlength(text,font=font); draw.text((cx-w/2,y),text,font=font,fill=fill); return w
def _vlerp(top, bot, t):
    return tuple(int(top[i] + (bot[i]-top[i])*t) for i in range(len(top)))
def _vgrad_fill(img, box, top_col, bot_col, radius=0):
    x0,y0,x1,y1 = box
    w,h = int(x1-x0), int(y1-y0)
    if w<=0 or h<=0: return
    grad = Image.new("RGBA",(w,h),(0,0,0,0))
    gd = ImageDraw.Draw(grad)
    for row in range(h):
        t = row/max(1,h-1)
        gd.line([(0,row),(w,row)], fill=_vlerp(top_col,bot_col,t))
    if radius>0:
        mask = Image.new("L",(w,h),0)
        ImageDraw.Draw(mask).rounded_rectangle([0,0,w-1,h-1], radius=radius, fill=255)
        grad.putalpha(ImageChops.multiply(grad.split()[3], mask))
    img.alpha_composite(grad,(int(x0),int(y0)))
def _soft_hline(img, x0, x1, y, color, thickness=2, blur=3, fade=0.3):
    w = int(x1-x0)
    if w<=0: return
    pad = blur*3
    strip = Image.new("RGBA",(w,thickness+pad*2),(0,0,0,0))
    sd = ImageDraw.Draw(strip)
    fw = max(1,int(w*fade))
    for col in range(w):
        if col<fw: a=int(color[3]*(col/fw))
        elif col>w-fw: a=int(color[3]*((w-col)/fw))
        else: a=color[3]
        sd.line([(col,pad),(col,pad+thickness)], fill=(*color[:3],a))
    strip = strip.filter(ImageFilter.GaussianBlur(blur*0.6))
    img.alpha_composite(strip,(int(x0),int(y-pad)))
def _soft_frame(img, box, radius, color, width=2, glow_alpha=90, blur=5):
    x0,y0,x1,y1 = [int(v) for v in box]
    w,h = x1-x0, y1-y0
    pad = blur*2
    glow = Image.new("RGBA",(w+pad*2,h+pad*2),(0,0,0,0))
    ImageDraw.Draw(glow).rounded_rectangle([pad,pad,pad+w,pad+h], radius=radius,
        outline=(*color,glow_alpha), width=width+3)
    glow = glow.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(glow,(x0-pad,y0-pad))
    ImageDraw.Draw(img).rounded_rectangle([x0,y0,x1,y1], radius=radius,
        outline=(*color,215), width=width)
def _glow_text(draw,img,x,y,text,font,fill,glow_color=None,glow_alpha=130,blur=5):
    glow_color = glow_color or fill[:3]
    glow_layer = Image.new("RGBA", img.size, (0,0,0,0))
    ImageDraw.Draw(glow_layer).text((x,y), text, font=font, fill=(*glow_color, glow_alpha))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(blur))
    img.alpha_composite(glow_layer)
    draw.text((x,y), text, font=font, fill=fill)
def _tc_glow(draw,img,cx,y,text,font,fill,**kw):
    w=draw.textlength(text,font=font)
    _glow_text(draw,img,cx-w/2,y,text,font,fill,**kw)
    return w
def _fit(draw,text,max_w,sz=22,mn=11,bold=True):
    f=_gf(sz,bold)
    while sz>mn and draw.textlength(text,font=f)>max_w:
        sz-=1; f=_gf(sz,bold)
    return f
def ensure_dir(p): os.makedirs(p,exist_ok=True)
def _bg_gradient(W, H, top=(34,20,58), bottom=(9,8,18)):
    img = Image.new("RGBA", (W, H), (0,0,0,255))
    d = ImageDraw.Draw(img)
    for row in range(H):
        t = row/max(1,H-1)
        r = int(top[0]+(bottom[0]-top[0])*t)
        g = int(top[1]+(bottom[1]-top[1])*t)
        b = int(top[2]+(bottom[2]-top[2])*t)
        d.line([(0,row),(W,row)], fill=(r,g,b,255))
    vign = Image.new("RGBA",(W,H),(0,0,0,0))
    vd = ImageDraw.Draw(vign)
    vd.rectangle([0,0,W,H], fill=(0,0,0,70))
    vd.ellipse([W*0.12,-H*0.25,W*0.88,H*0.85], fill=(0,0,0,0))
    vign = vign.filter(ImageFilter.GaussianBlur(int(min(W,H)*0.12)))
    img = Image.alpha_composite(img, vign)
    return img
def _scatter_mill_icons(img, W, H, count=7, alpha=26, seed=None, top_exclude=0):
    rnd = random.Random(seed) if seed is not None else random
    keys = ["mill_ring","mill_eye","mill_puzzle","mill_key"]
    y_min = top_exclude
    for _ in range(count):
        k = rnd.choice(keys)
        sz = rnd.randint(int(min(W,H)*0.09), int(min(W,H)*0.16))
        x = rnd.randint(-sz//3, W-sz+sz//3)
        y = rnd.randint(y_min, max(y_min, H-sz+sz//3))
        _icon(img, k, x, y, sz, alpha=alpha)
def _bg_with_icons(W, H, count=7, top=(34,20,58), bottom=(9,8,18), top_exclude=0):
    return _bg_gradient(W, H, top, bottom)
def _bg_gacha_glow(W, H):
    import numpy as np
    base_top = np.array([30, 24, 48], dtype=np.float32)
    base_bot = np.array([9, 8, 16], dtype=np.float32)
    glow_col = np.array([150, 120, 210], dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = yy / max(1, H - 1)
    base = base_top[None, None, :] * (1 - t[..., None]) + base_bot[None, None, :] * t[..., None]
    cx, cy = W * 0.5, H * 0.34
    dx = (xx - cx) / (W * 0.60)
    dy = (yy - cy) / (H * 0.50)
    dist2 = dx * dx + dy * dy
    intensity = np.exp(-dist2 * 1.1)
    intensity = intensity[..., None]
    out = base + glow_col[None, None, :] * intensity * 0.55
    out = np.clip(out, 0, 255).astype(np.uint8)
    img = Image.fromarray(out, mode="RGB").convert("RGBA")
    return img
def _icon(img, key, x, y, size, alpha=255):
    d = ImageDraw.Draw(img)
    s = float(size); cx = x+s/2; cy = y+s/2
    def C(c): return (int(c[0]),int(c[1]),int(c[2]),alpha)
    if key=="stardust":
        pts=[]
        for i in range(8):
            ang = math.pi/4*i
            rad = s*0.50 if i%2==0 else s*0.20
            pts.append((cx+rad*math.sin(ang), cy-rad*math.cos(ang)))
        d.polygon(pts, fill=C((255,214,90)))
        d.ellipse([cx-s*0.09,cy-s*0.09,cx+s*0.09,cy+s*0.09], fill=C((255,255,255)))
    elif key=="gem":
        top=cy-s*0.42; bot=cy+s*0.42; l=cx-s*0.46; r=cx+s*0.46
        d.polygon([(l,top+s*0.18),(cx-s*0.2,top),(cx+s*0.2,top),(r,top+s*0.18),(cx,bot)], fill=C((110,180,255)))
        d.polygon([(l,top+s*0.18),(cx,top+s*0.34),(r,top+s*0.18)], fill=C((195,225,255)))
    elif key=="shield":
        d.polygon([(cx,cy-s*0.48),(cx+s*0.4,cy-s*0.30),(cx+s*0.4,cy+s*0.08),
                    (cx,cy+s*0.48),(cx-s*0.4,cy+s*0.08),(cx-s*0.4,cy-s*0.30)], fill=C((110,180,255)))
        w1=max(2,int(s*0.09))
        d.line([(cx,cy-s*0.26),(cx,cy+s*0.18)], fill=C((255,255,255)), width=w1)
        d.line([(cx-s*0.16,cy-s*0.04),(cx+s*0.16,cy-s*0.04)], fill=C((255,255,255)), width=w1)
    elif key=="crystal":
        d.ellipse([cx-s*0.42,cy-s*0.5,cx+s*0.42,cy+s*0.18], fill=C((165,115,235)))
        d.ellipse([cx-s*0.20,cy-s*0.32,cx-s*0.02,cy-s*0.14], fill=C((228,208,255)))
        d.rectangle([cx-s*0.30,cy+s*0.20,cx+s*0.30,cy+s*0.32], fill=C((95,74,124)))
    elif key=="cart":
        w1=max(2,int(s*0.08))
        d.line([(cx-s*0.42,cy-s*0.34),(cx-s*0.30,cy-s*0.34)], fill=C((255,160,90)), width=w1)
        d.polygon([(cx-s*0.30,cy-s*0.34),(cx+s*0.44,cy-s*0.34),(cx+s*0.34,cy+s*0.10),(cx-s*0.16,cy+s*0.10)],
                   outline=C((255,160,90)), width=w1)
        d.ellipse([cx-s*0.14,cy+s*0.20,cx+s*0.02,cy+s*0.36], fill=C((255,160,90)))
        d.ellipse([cx+s*0.16,cy+s*0.20,cx+s*0.32,cy+s*0.36], fill=C((255,160,90)))
    elif key=="bag":
        d.rounded_rectangle([cx-s*0.36,cy-s*0.08,cx+s*0.36,cy+s*0.44], radius=s*0.08, fill=C((255,190,80)))
        d.arc([cx-s*0.20,cy-s*0.42,cx+s*0.20,cy-s*0.02], start=180, end=360, fill=C((205,145,45)), width=max(2,int(s*0.07)))
    elif key=="tower":
        d.rectangle([cx-s*0.32,cy-s*0.08,cx+s*0.32,cy+s*0.44], fill=C((150,190,255)))
        for i in range(3):
            xx = cx-s*0.24 + i*s*0.24
            d.rectangle([xx,cy-s*0.32,xx+s*0.10,cy-s*0.08], fill=C((90,130,220)))
        d.polygon([(cx-s*0.38,cy-s*0.08),(cx,cy-s*0.46),(cx+s*0.38,cy-s*0.08)], fill=C((115,155,238)))
    elif key=="sword":
        w1=max(2,int(s*0.10))
        d.line([(cx-s*0.38,cy-s*0.38),(cx+s*0.38,cy+s*0.38)], fill=C((228,206,140)), width=w1)
        d.line([(cx+s*0.38,cy-s*0.38),(cx-s*0.38,cy+s*0.38)], fill=C((228,206,140)), width=w1)
        d.ellipse([cx-s*0.08,cy-s*0.08,cx+s*0.08,cy+s*0.08], fill=C((255,230,160)))
    elif key=="scroll":
        d.rounded_rectangle([cx-s*0.38,cy-s*0.30,cx+s*0.38,cy+s*0.30], radius=s*0.14, fill=C((225,200,150)))
        for i in range(3):
            yy=cy-s*0.14+i*s*0.14
            d.line([(cx-s*0.22,yy),(cx+s*0.22,yy)], fill=C((140,110,60)), width=max(1,int(s*0.04)))
    elif key=="trophy":
        d.ellipse([cx-s*0.26,cy-s*0.42,cx+s*0.26,cy+s*0.06], fill=C((255,208,90)))
        d.arc([cx-s*0.46,cy-s*0.40,cx-s*0.10,cy-s*0.02], start=250,end=110, fill=C((255,208,90)), width=max(2,int(s*0.06)))
        d.arc([cx+s*0.10,cy-s*0.40,cx+s*0.46,cy-s*0.02], start=70,end=290, fill=C((255,208,90)), width=max(2,int(s*0.06)))
        d.rectangle([cx-s*0.07,cy+s*0.04,cx+s*0.07,cy+s*0.20], fill=C((255,208,90)))
        d.rectangle([cx-s*0.22,cy+s*0.20,cx+s*0.22,cy+s*0.30], fill=C((255,208,90)))
    elif key=="lock":
        d.arc([cx-s*0.22,cy-s*0.42,cx+s*0.22,cy-s*0.02], start=180,end=360, fill=C((195,204,224)), width=max(2,int(s*0.09)))
        d.rounded_rectangle([cx-s*0.32,cy-s*0.06,cx+s*0.32,cy+s*0.42], radius=s*0.08, fill=C((195,204,224)))
        d.ellipse([cx-s*0.06,cy+s*0.10,cx+s*0.06,cy+s*0.22], fill=C((92,102,132)))
    elif key=="skull":
        d.ellipse([cx-s*0.34,cy-s*0.4,cx+s*0.34,cy+s*0.18], fill=C((235,235,240)))
        d.ellipse([cx-s*0.18,cy-s*0.10,cx-s*0.04,cy+s*0.06], fill=C((40,30,40)))
        d.ellipse([cx+s*0.04,cy-s*0.10,cx+s*0.18,cy+s*0.06], fill=C((40,30,40)))
        d.rectangle([cx-s*0.18,cy+s*0.14,cx+s*0.18,cy+s*0.30], fill=C((235,235,240)))
    elif key=="party":
        for dx,dy,c in [(-0.3,-0.3,(255,120,150)),(0.28,-0.34,(140,200,255)),(-0.1,0.32,(255,208,90)),(0.32,0.22,(150,220,140))]:
            d.ellipse([cx+dx*s-4,cy+dy*s-4,cx+dx*s+4,cy+dy*s+4], fill=C(c))
    elif key=="burst":
        pts=[]
        for i in range(10):
            ang=math.pi/5*i
            rad = s*0.48 if i%2==0 else s*0.20
            pts.append((cx+rad*math.sin(ang), cy-rad*math.cos(ang)))
        d.polygon(pts, fill=C((255,224,120)))
    elif key=="magnifier":
        w1=max(2,int(s*0.09))
        d.ellipse([cx-s*0.30,cy-s*0.42,cx+s*0.22,cy+s*0.10], outline=C((150,200,255)), width=w1)
        d.line([(cx+s*0.14,cy+s*0.02),(cx+s*0.40,cy+s*0.34)], fill=C((150,200,255)), width=max(2,int(s*0.10)))
    elif key=="potion":
        d.rectangle([cx-s*0.10,cy-s*0.44,cx+s*0.10,cy-s*0.24], fill=C((205,220,255)))
        d.polygon([(cx-s*0.10,cy-s*0.24),(cx+s*0.10,cy-s*0.24),(cx+s*0.30,cy+s*0.40),(cx-s*0.30,cy+s*0.40)], fill=C((255,120,130)))
        d.rectangle([cx-s*0.14,cy-s*0.5,cx+s*0.14,cy-s*0.42], fill=C((150,120,90)))
    elif key=="chart":
        bw=s*0.16
        for i,h in enumerate([0.30,0.55,0.42,0.70]):
            xx=cx-s*0.4+i*(bw+s*0.06)
            d.rectangle([xx,cy+s*0.4-s*h,xx+bw,cy+s*0.4], fill=C((110,220,170)))
    elif key=="crown":
        d.polygon([(cx-s*0.4,cy+s*0.2),(cx-s*0.4,cy-s*0.12),(cx-s*0.2,cy+s*0.06),
                    (cx,cy-s*0.3),(cx+s*0.2,cy+s*0.06),(cx+s*0.4,cy-s*0.12),(cx+s*0.4,cy+s*0.2)],
                   fill=C((255,208,90)))
        d.rectangle([cx-s*0.4,cy+s*0.2,cx+s*0.4,cy+s*0.3], fill=C((255,208,90)))
    elif key=="gift":
        d.rectangle([cx-s*0.34,cy-s*0.06,cx+s*0.34,cy+s*0.4], fill=C((255,140,170)))
        d.rectangle([cx-s*0.34,cy-s*0.18,cx+s*0.34,cy-s*0.02], fill=C((255,190,210)))
        d.rectangle([cx-s*0.06,cy-s*0.18,cx+s*0.06,cy+s*0.4], fill=C((255,210,120)))
    elif key=="check":
        w1=max(2,int(s*0.12))
        d.line([(cx-s*0.3,cy),(cx-s*0.06,cy+s*0.28)], fill=C((120,220,140)), width=w1)
        d.line([(cx-s*0.06,cy+s*0.28),(cx+s*0.36,cy-s*0.26)], fill=C((120,220,140)), width=w1)
    elif key=="cross":
        w1=max(2,int(s*0.12))
        d.line([(cx-s*0.28,cy-s*0.28),(cx+s*0.28,cy+s*0.28)], fill=C((235,90,90)), width=w1)
        d.line([(cx+s*0.28,cy-s*0.28),(cx-s*0.28,cy+s*0.28)], fill=C((235,90,90)), width=w1)
    elif key=="fire":
        d.polygon([(cx,cy-s*0.44),(cx+s*0.26,cy),(cx+s*0.14,cy+s*0.06),(cx+s*0.30,cy+s*0.42),
                    (cx,cy+s*0.24),(cx-s*0.30,cy+s*0.42),(cx-s*0.14,cy+s*0.06),(cx-s*0.26,cy)],
                   fill=C((255,140,70)))
    elif key=="arrow":
        d.polygon([(cx-s*0.3,cy-s*0.34),(cx+s*0.34,cy),(cx-s*0.3,cy+s*0.34)], fill=C((150,200,255)))
    elif key in ("star_fill","star_empty"):
        pts=[]
        for i in range(10):
            ang = math.pi/5*i - math.pi/2
            rad = s*0.5 if i%2==0 else s*0.20
            pts.append((cx+rad*math.cos(ang), cy+rad*math.sin(ang)))
        if key=="star_fill":
            d.polygon(pts, fill=C((255,208,90)))
        else:
            d.polygon(pts, outline=C((120,125,145)), width=max(1,int(s*0.07)))
    elif key=="dot":
        r=max(1.5,s*0.14)
        d.ellipse([cx-r,cy-r,cx+r,cy+r], fill=C((150,165,205)))
    elif key=="mill_eye":
        d.ellipse([cx-s*0.30,cy-s*0.15,cx+s*0.30,cy+s*0.15], fill=C((20,18,14)))
        d.ellipse([cx-s*0.11,cy-s*0.11,cx+s*0.11,cy+s*0.11], fill=C((255,214,110)))
        d.line([(cx-s*0.30,cy),(cx-s*0.44,cy+s*0.16)], fill=C((20,18,14)), width=max(1,int(s*0.05)))
        d.line([(cx,cy+s*0.15),(cx,cy+s*0.30)], fill=C((20,18,14)), width=max(1,int(s*0.05)))
    elif key=="mill_puzzle":
        d.polygon([(cx,cy-s*0.46),(cx+s*0.42,cy+s*0.32),(cx-s*0.42,cy+s*0.32)], fill=C((255,208,90)))
        d.polygon([(cx,cy-s*0.28),(cx+s*0.26,cy+s*0.24),(cx-s*0.26,cy+s*0.24)],
                  outline=C((150,108,26)), width=max(1,int(s*0.045)))
        _icon(img,"mill_eye",int(cx-s*0.16),int(cy-s*0.02),s*0.32,alpha=alpha)
    elif key=="mill_rod":
        w1=max(2,int(s*0.09))
        d.line([(cx,cy-s*0.08),(cx,cy+s*0.46)], fill=C((222,192,96)), width=w1)
        d.line([(cx-s*0.20,cy+s*0.10),(cx+s*0.20,cy+s*0.10)], fill=C((222,192,96)), width=w1)
        d.ellipse([cx-s*0.20,cy-s*0.46,cx+s*0.20,cy-s*0.06], fill=C((255,208,90)))
        _icon(img,"mill_eye",int(cx-s*0.12),int(cy-s*0.32),s*0.24,alpha=alpha)
    elif key=="mill_key":
        d.ellipse([cx-s*0.22,cy-s*0.46,cx+s*0.22,cy-s*0.02], outline=C((255,208,90)), width=max(2,int(s*0.09)))
        _icon(img,"mill_eye",int(cx-s*0.15),int(cy-s*0.36),s*0.30,alpha=alpha)
        d.line([(cx,cy-s*0.02),(cx,cy+s*0.42)], fill=C((255,208,90)), width=max(2,int(s*0.09)))
        d.line([(cx,cy+s*0.22),(cx+s*0.14,cy+s*0.22)], fill=C((255,208,90)), width=max(2,int(s*0.07)))
        d.line([(cx,cy+s*0.36),(cx+s*0.18,cy+s*0.36)], fill=C((255,208,90)), width=max(2,int(s*0.07)))
    elif key=="mill_ring":
        d.ellipse([cx-s*0.42,cy-s*0.42,cx+s*0.42,cy+s*0.42], outline=C((255,208,90)), width=max(3,int(s*0.11)))
        for ang in (0.6,2.5,4.3,5.6):
            px=cx+math.cos(ang)*s*0.42; py=cy+math.sin(ang)*s*0.42
            d.line([(cx,cy),(px,py)], fill=C((255,208,90)), width=max(1,int(s*0.05)))
        _icon(img,"mill_eye",int(cx-s*0.19),int(cy-s*0.13),s*0.38,alpha=alpha)
    else:
        d.ellipse([cx-s*0.4,cy-s*0.4,cx+s*0.4,cy+s*0.4], fill=C((200,200,220)))
def _icon_label(img, cx, y, icon_key, text, font, color, icon_size=None, gap=8):
    draw = ImageDraw.Draw(img)
    icon_size = icon_size or int(getattr(font,"size",16)*1.15)
    tw = draw.textlength(text, font=font)
    total = icon_size+gap+tw
    x0 = cx-total/2
    fsz = getattr(font,"size",16)
    _icon(img, icon_key, int(x0), int(y+(fsz-icon_size)/2), icon_size)
    draw.text((x0+icon_size+gap, y), text, font=font, fill=color)
    return total
_SHAPE_ICON = {
    "dragon":"fire","spellcaster":"crystal","warrior":"sword","fiend":"skull",
    "machine":"chart","beast":"burst","god":"crown","seal":"lock",
}
def _draw_header(img, W, icon_key, title, id_tag, stardust, gems, y=0, h=56):
    draw = ImageDraw.Draw(img)
    draw.rectangle([0,y,W,y+h], fill=(18,20,38,255))
    draw.line([(0,y+h),(W,y+h)], fill=(58,64,98,255), width=2)
    idf = _gf(12,bold=False)
    isz = 26
    ix, iy = 16, y+h//2-isz//2
    _icon(img, icon_key, ix, iy, isz)
    tx = ix+isz+8
    pf = _gf(13,bold=True)
    def pill_w(label):
        return int(draw.textlength(label, font=pf)+40)
    gems_lbl = f"Kim Bài: {gems}"; stardust_lbl = f"Stardust: {stardust}"
    right_reserved = pill_w(gems_lbl)+8+pill_w(stardust_lbl)+16
    avail = max(60, W-tx-right_reserved-10)
    tf = _fit(draw, title, avail, sz=20, mn=11, bold=False)
    _glow_text(draw, img, tx, y+h//2-tf.size//2-2, title, tf, (255,232,175,255),
               glow_color=(255,195,70), glow_alpha=175, blur=6)
    tw = draw.textlength(title, font=tf)
    if id_tag and (tx+tw+8+draw.textlength(f"[{id_tag}]",font=idf)) < W-right_reserved:
        draw.text((tx+tw+8, y+h//2+tf.size//2-10), f"[{id_tag}]", font=idf, fill=(150,165,205,255))
    def pill(x_right, ikey, label, col):
        bw = pill_w(label)
        bx0 = x_right-bw
        draw.rounded_rectangle([bx0,y+h//2-14,x_right,y+h//2+14], radius=14,
            outline=(*col,200), width=1, fill=(26,28,50,255))
        _icon(img, ikey, bx0+7, y+h//2-10, 20)
        draw.text((bx0+7+20+5, y+h//2-9), label, font=pf, fill=(*col,255))
        return bw
    gw = pill(W-14, "gem", gems_lbl, (150,200,255))
    pill(W-14-gw-8, "stardust", stardust_lbl, (255,214,110))
    return h
_CARD_DB_CACHE = None
_CARD_DB_MTIME = 0
_IMG_EXTS = (".jpg",".jpeg",".png",".webp")
_BOARD_STEMS = {
    "board","banpk","pkboard","bandau","bandaupk","sandau","sandaupk",
    "truongdau","matdau","duelfield","duelmat","field","banco","mat",
}
def _strip_diacritics(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")
def _is_board_filename(fn: str) -> bool:
    stem = os.path.splitext(fn)[0]
    norm = re.sub(r"[\s_\-]+", "", _strip_diacritics(stem)).lower()
    return norm in _BOARD_STEMS
def _find_board_image():
    d = _resolve_cards_dir()
    if not os.path.isdir(d): return None
    for fn in sorted(os.listdir(d)):
        if os.path.splitext(fn)[1].lower() in _IMG_EXTS and _is_board_filename(fn):
            return os.path.join(d, fn)
    return None
def _name_to_id(name: str) -> str:
    name = re.sub(r"^\d+[_\s]*", "", name)
    name = re.sub(r"[^a-zA-Z0-9\s]", "", name)
    name = re.sub(r"\s+", "_", name.strip()).lower()
    return name or "card"
def _parse_card_file(fn: str):
    stem = re.sub(r"\.\w+$", "", fn)
    num_m = re.match(r"^(\d+)[_\s]*(.*)", stem)
    if num_m:
        num = int(num_m.group(1))
        raw_name = num_m.group(2).strip()
    else:
        num = 0
        raw_name = stem.strip()
    cid = _name_to_id(raw_name)
    display = raw_name if raw_name else stem
    return cid, display, num
def _auto_rarity(num: int) -> str:
    if num == 0: return "C"
    if num % 50 == 0: return "MYTHIC"
    if num % 20 == 0: return "SSR"
    if num % 10 == 0: return "S"
    if num % 5  == 0: return "A"
    if num % 3  == 0: return "B"
    return "C"
def _auto_attr(name: str) -> str:
    n = name.lower()
    if any(w in n for w in ["fire","flame","blaze","volcano","inferno"]): return "FIRE"
    if any(w in n for w in ["water","aqua","ocean","sea","wave","abyss"]): return "WATER"
    if any(w in n for w in ["earth","stone","rock","ground","terra"]): return "EARTH"
    if any(w in n for w in ["wind","air","storm","gale","sky"]): return "WIND"
    if any(w in n for w in ["dark","shadow","black","night","chaos","doom","death","evil","fiend"]): return "DARK"
    if any(w in n for w in ["light","shine","holy","angel","divine","sacred","white"]): return "LIGHT"
    if any(w in n for w in ["god","obelisk","slifer","ra","divine","titan"]): return "DIVINE"
    attrs = list(ATTR_META.keys()); return attrs[hash(name) % len(attrs)]
def _auto_shape(name: str) -> str:
    n = name.lower()
    if any(w in n for w in ["dragon","wyrm","drake","serpent"]): return "dragon"
    if any(w in n for w in ["magician","wizard","mage","sorcerer","spellcaster","witch","warlock"]): return "spellcaster"
    if any(w in n for w in ["warrior","knight","soldier","swordsman","guardian","blader","gaia"]): return "warrior"
    if any(w in n for w in ["fiend","demon","devil","skull","necro","dark lord"]): return "fiend"
    if any(w in n for w in ["machine","gear","cyber","robot","cannon","mech"]): return "machine"
    if any(w in n for w in ["beast","animal","tiger","wolf","lion","bear","monkey","shark","eagle"]): return "beast"
    if any(w in n for w in ["god","slifer","obelisk","ra","divine"]): return "god"
    shapes = ["dragon","spellcaster","warrior","fiend","machine","beast"]
    return shapes[hash(name) % len(shapes)]
def _auto_stats(rarity: str, num: int) -> tuple:
    base = {"C":800,"B":1200,"A":1800,"S":2400,"SSR":3000,"MYTHIC":9999}
    b = base.get(rarity, 800)
    seed = (num * 137 + hash(rarity)) % 1000
    atk = b + (seed % 600) - 300
    def_ = b + ((seed * 7) % 600) - 300
    return max(100,atk), max(100,def_)
_RARITY_OVERRIDE_BY_NUM = {
    1: "B",
    2: "C",
    3: "C",
    4: "B",
    5: "B",
    6: "S",
    7: "S",
    8: "A",
    9: "A",
    10: "B",
    11: "C",
    12: "B",
    13: "A",
    14: "B",
    15: "B",
    16: "B",
    17: "B",
    18: "S",
    19: "A",
    20: "A",
    21: "A",
    22: "B",
    23: "B",
    24: "S",
    25: "S",
    26: "B",
    27: "B",
    28: "A",
    29: "B",
    30: "B",
    31: "A",
    32: "S",
    33: "B",
    34: "A",
    35: "SSR",
    36: "B",
    37: "B",
    38: "A",
    39: "A",
    40: "B",
    41: "B",
    42: "B",
    43: "B",
    44: "A",
    45: "B",
    46: "B",
    47: "C",
    48: "B",
    49: "SSR",
    50: "B",
    51: "A",
    52: "S",
    53: "A",
    54: "S",
    55: "B",
    56: "A",
    57: "A",
    58: "A",
    59: "B",
    60: "S",
    61: "B",
    62: "B",
    63: "S",
    64: "B",
    65: "A",
    66: "S",
    67: "B",
    68: "A",
    69: "S",
    70: "A",
    71: "A",
    72: "S",
    73: "B",
    74: "S",
    75: "S",
    76: "B",
    77: "B",
    78: "S",
    79: "A",
    80: "S",
    81: "B",
    82: "S",
    83: "C",
    84: "A",
    85: "A",
    86: "A",
    87: "B",
    88: "B",
    89: "A",
    90: "B",
    91: "A",
    92: "A",
    93: "S",
    94: "B",
    95: "A",
    96: "A",
    97: "B",
    98: "A",
    99: "B",
    100: "B",
    101: "B",
    102: "B",
    103: "A",
    104: "A",
    105: "B",
    106: "S",
    107: "B",
    108: "B",
    109: "A",
    110: "A",
    111: "A",
    112: "SSR",
    113: "S",
    114: "B",
    115: "SSR",
    116: "A",
    117: "B",
    118: "C",
    119: "B",
    120: "A",
    121: "B",
    122: "B",
    123: "A",
    124: "B",
    125: "C",
    126: "B",
    127: "A",
    128: "B",
    129: "B",
    130: "S",
    131: "SSR",
    132: "SSR",
    133: "S",
    134: "SSR",
    135: "MYTHIC",
    136: "SSR",
    137: "SSR",
    138: "SSR",
    139: "SSR",
    140: "S",
    141: "S",
    142: "A",
    143: "S",
    144: "S",
    145: "A",
    146: "S",
    147: "A",
    148: "SSR",
    149: "SSR",
    150: "SSR",
    151: "SSR",
    152: "A",
    153: "S",
    154: "S",
    155: "S",
    156: "MYTHIC",
    157: "SSR",
    158: "SSR",
    159: "MYTHIC",
    160: "MYTHIC",
    161: "SSR",
    162: "SSR",
    163: "S",
    164: "A",
    165: "A",
    166: "A",
    167: "MYTHIC",
    168: "MYTHIC",
    169: "MYTHIC",
    170: "SSR",
    171: "MYTHIC",
    172: "SSR",
    173: "S",
    174: "S",
    175: "S",
    176: "SSR",
    177: "SSR",
    178: "S",
    179: "S",
    180: "S",
    181: "S",
    182: "A",
    183: "SSR",
    184: "S",
    185: "S",
    186: "SSR",
    187: "SSR",
    188: "SSR",
    189: "SSR",
    190: "S",
    191: "SSR",
    192: "SSR",
    193: "SSR",
    194: "SSR",
    195: "S",
    196: "S",
    197: "S",
    198: "S",
    199: "S",
    200: "S",
    201: "S",
    202: "B",
    203: "A",
    204: "A",
    205: "B",
    206: "B",
    207: "S",
    208: "A",
    209: "A",
    210: "B",
    211: "A",
    212: "S",
    213: "A",
    214: "SSR",
    215: "S",
    216: "B",
    217: "B",
    218: "A",
    219: "B",
    220: "B",
    221: "B",
    222: "A",
    223: "A",
    224: "S",
    225: "A",
    226: "S",
    227: "S",
    228: "SSR",
    229: "SSR",
    230: "S",
    231: "A",
    232: "A",
    233: "B",
    234: "SSR",
    235: "S",
    236: "A",
    237: "B",
    238: "B",
    239: "B",
    240: "A",
    241: "C",
    242: "B",
    243: "A",
    244: "S",
    245: "A",
    246: "A",
    247: "SSR",
    248: "S",
    249: "S",
    250: "MYTHIC",
    251: "SSR",
    252: "SSR",
    253: "SSR",
    254: "MYTHIC",
    255: "SSR",
    256: "SSR",
    257: "MYTHIC",
    258: "SSR",
    259: "SSR",
    260: "S",
    261: "SSR",
    262: "S",
    263: "SSR",
    264: "SSR",
    265: "MYTHIC",
    266: "MYTHIC",
    267: "SSR",
    268: "SSR",
    269: "S",
    270: "MYTHIC",
    271: "B",
    272: "MYTHIC",
    273: "S",
    274: "S",
    275: "S",
    276: "S",
    277: "S",
    278: "A",
    279: "S",
    280: "MYTHIC",
}
_DISPLAY_NAME_OVERRIDE_BY_NUM = {
    1: "A Case for K9",
    2: "A Cell Breeding Device",
    3: "A Cell Incubator",
    4: "A Cell Recombination Device",
    5: "A Cell Scatter Burst",
    6: "Infernoble Arms - Almace",
    7: "Infernoble Arms - Durendal",
    8: "Infernoble Arms - Hauteclere",
    9: "Infernoble Arms - Joyeuse",
    33: "A-Team: Trap Disposal Unit",
    46: "A/D Changer",
    117: "Ace★Spades Speculation",
}
def _load_card_db():
    global _CARD_DB_CACHE, _CARD_DB_MTIME
    CARDS_DIR = _resolve_cards_dir()
    ensure_dir(CARDS_DIR)
    try:
        files = [f for f in os.listdir(CARDS_DIR)
                 if os.path.splitext(f)[1].lower() in _IMG_EXTS or f.endswith(".json")]
        mtime = max((os.path.getmtime(os.path.join(CARDS_DIR,f)) for f in files), default=0)
    except Exception: mtime = 0
    if _CARD_DB_CACHE is not None and mtime == _CARD_DB_MTIME:
        return _CARD_DB_CACHE
    db = {}
    if os.path.isdir(CARDS_DIR):
        cid_count = {}
        for fn in sorted(os.listdir(CARDS_DIR)):
            ext = os.path.splitext(fn)[1].lower()
            if ext not in _IMG_EXTS and ext != ".json":
                continue
            if ext in _IMG_EXTS and _is_board_filename(fn):
                continue
            if ext == ".json":
                cid = os.path.splitext(fn)[0]
                try:
                    with open(os.path.join(CARDS_DIR,fn),encoding="utf-8") as f:
                        data = json.load(f)
                    data["_img"] = None
                    db[cid] = data
                except: pass
                continue
            cid, display, num = _parse_card_file(fn)
            if num in _DISPLAY_NAME_OVERRIDE_BY_NUM:
                display = _DISPLAY_NAME_OVERRIDE_BY_NUM[num]
                cid = _name_to_id(display)
            if cid in cid_count:
                cid_count[cid] += 1
                cid = f"{cid}_{cid_count[cid]}"
            else:
                cid_count[cid] = 0
            rarity = _RARITY_OVERRIDE_BY_NUM.get(num) or _auto_rarity(num)
            attr   = _auto_attr(display)
            shape  = _auto_shape(display)
            atk, def_ = _auto_stats(rarity, num)
            db[cid] = {
                "name":   display,
                "attr":   attr,
                "shape":  shape,
                "rarity": rarity,
                "atk":    atk,
                "def":    def_,
                "_img":   os.path.join(CARDS_DIR, fn),
                "_num":   num,
            }
    if not db:
        db = _DEFAULT_CARD_DB()
    _CARD_DB_CACHE = db
    _CARD_DB_MTIME = mtime
    return db
def _DEFAULT_CARD_DB():
    return {
        "blue_eyes":      {"name":"Rồng Trắng Mắt Xanh", "attr":"LIGHT","shape":"dragon",     "rarity":"SSR","atk":3000,"def":2500},
        "dark_magician":  {"name":"Pháp Sư Bóng Tối",    "attr":"DARK", "shape":"spellcaster","rarity":"SSR","atk":2500,"def":2100},
        "red_eyes":       {"name":"Hắc Long Mắt Đỏ",     "attr":"FIRE", "shape":"dragon",     "rarity":"S",  "atk":2400,"def":2000},
        "exodia":         {"name":"Cấm Vật Exodia",       "attr":"DARK", "shape":"seal",       "rarity":"MYTHIC","atk":9999,"def":9999},
        "slifer":         {"name":"Thiên Long Slifer",    "attr":"DIVINE","shape":"god",       "rarity":"SSR","atk":9999,"def":9999},
        "obelisk":        {"name":"Thần Trừng Phạt",      "attr":"DIVINE","shape":"god",       "rarity":"SSR","atk":4000,"def":4000},
        "celtic_guardian":{"name":"Vệ Binh Celtic",       "attr":"EARTH","shape":"warrior",    "rarity":"B",  "atk":1400,"def":1200},
        "baby_dragon":    {"name":"Long Ấu Sủng",          "attr":"WIND", "shape":"dragon",    "rarity":"B",  "atk":1200,"def":700},
        "summoned_skull": {"name":"Đầu Lâu Triệu Hồi",    "attr":"DARK", "shape":"fiend",     "rarity":"A",  "atk":2500,"def":1200},
        "kuriboh":        {"name":"Kuriboh",               "attr":"DARK", "shape":"beast",     "rarity":"C",  "atk":300, "def":200},
        "jinzo":          {"name":"Cơ Giới Nhân Jinzo",   "attr":"DARK", "shape":"machine",   "rarity":"A",  "atk":2400,"def":1500},
        "harpie_lady":    {"name":"Nữ Yêu Harpie",         "attr":"WIND", "shape":"beast",    "rarity":"A",  "atk":1300,"def":1400},
    }
def _card_order(db):
    return list(db.keys())
def _roll_card():
    db=_load_card_db()
    roll=random.uniform(0,100); acc=0
    for r in RARITY_ORDER[::-1]:
        acc+=RARITY_META[r]["rate"]
        if roll<=acc:
            pool=[cid for cid,c in db.items() if c["rarity"]==r]
            if pool: return random.choice(pool)
    pool=list(db.keys()); return random.choice(pool) if pool else None
def _resolve_ref(ref, db):
    if ref is None: return None
    t = ref.strip()
    if t.startswith("#"): t = t[1:]
    order = _card_order(db)
    if t.isdigit():
        idx = int(t)
        if 1 <= idx <= len(order): return order[idx-1]
        return None
    key = t.lower()
    if key in db: return key
    def norm(s):
        s = s.lower(); return re.sub(r"[^a-z0-9]+","",s)
    nk = norm(key)
    if not nk: return None
    for cid,c in db.items():
        if norm(c["name"]).startswith(nk): return cid
    for cid,c in db.items():
        if nk in norm(c["name"]): return cid
    return None
def _load_all():
    ensure_dir(DATA_DIR)
    if not os.path.isfile(DATA_FILE): return {}
    try:
        with open(DATA_FILE,"r",encoding="utf-8") as f: return json.load(f)
    except: return {}
def _save_all(data):
    ensure_dir(DATA_DIR)
    with open(DATA_FILE,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)
def get_player(uid,name="Đấu Sĩ"):
    all_=_load_all(); p=all_.get(uid)
    if p is None:
        p={"name":name,"gems":FREE_GEMS,"stardust":0,"cards":{},"team":[None]*6}
    p.setdefault("name",name)
    p.setdefault("gems",FREE_GEMS)
    p.setdefault("stardust",0)
    p.setdefault("cards",{})
    p.setdefault("team",[None]*6)
    p.setdefault("tower_floor",1)
    p.setdefault("tower_cleared",0)
    p.setdefault("shop_buys",{})
    p.setdefault("frag_bank",{})
    p.setdefault("exp_bank",0)
    p.setdefault("last_sweep",None)
    return p
def save_player(uid,p):
    all_=_load_all(); all_[uid]=p; _save_all(all_)
def add_card(p,cid):
    if cid not in p["cards"]:
        p["cards"][cid]={"level":1,"count":1,"skill_lv":1,"tier":0,"cmenh":0}
    else:
        p["cards"][cid]["count"]+=1
def _effective_stats(card, entry):
    lvl  = entry.get("level",1)
    tier = entry.get("tier",0)
    skl  = entry.get("skill_lv",1)
    cm   = entry.get("cmenh",0)
    mult = 1 + (lvl-1)*0.03 + tier*0.15 + (skl-1)*0.02 + cm*0.25
    return int(card["atk"]*mult), int(card["def"]*mult)
def render_card_art(img, x, y, w, h, card, is_owned=True):
    if w<=0 or h<=0: return
    rm = RARITY_META.get(card["rarity"], RARITY_META["C"])
    top, bot, glow_col = rm["top"], rm["bot"], rm["glow"]
    img_path = card.get("_img")
    art_img = None
    if img_path and os.path.exists(img_path):
        try:
            src = Image.open(img_path).convert("RGBA")
            sw,sh = src.size
            scale = min(w/sw, h/sh)
            nw,nh = max(1,round(sw*scale)), max(1,round(sh*scale))
            src = src.resize((nw,nh), Image.LANCZOS)
            canvas = Image.new("RGBA",(w,h),(0,0,0,0))
            cd = ImageDraw.Draw(canvas)
            for row in range(h):
                t=row/max(1,h-1)
                r=int(top[0]+(bot[0]-top[0])*t); g_=int(top[1]+(bot[1]-top[1])*t); b=int(top[2]+(bot[2]-top[2])*t)
                cd.line([(0,row),(w,row)], fill=(r,g_,b,255))
            ox,oy = (w-nw)//2, (h-nh)//2
            canvas.alpha_composite(src,(ox,oy))
            art_img = canvas
        except Exception:
            art_img = None
    if art_img is None:
        art_img = Image.new("RGBA",(w,h),(0,0,0,255))
        d2 = ImageDraw.Draw(art_img)
        for row in range(h):
            t=row/max(1,h-1)
            r=int(top[0]+(bot[0]-top[0])*t); g_=int(top[1]+(bot[1]-top[1])*t); b=int(top[2]+(bot[2]-top[2])*t)
            d2.line([(0,row),(w,row)], fill=(r,g_,b,255))
        cx2,cy2 = w//2, h//2
        for ri in [h//3,h//5,h//8]:
            if ri>2: d2.ellipse([cx2-ri,cy2-ri,cx2+ri,cy2+ri], outline=(*glow_col,90), width=1)
        ikey = _SHAPE_ICON.get(card.get("shape","beast"),"burst")
        isz = max(16,min(h,w)//2)
        _icon(art_img, ikey, cx2-isz//2, cy2-isz//2, isz)
    if not is_owned:
        gray = ImageOps.grayscale(art_img.convert("RGB")).convert("RGBA")
        gray.putalpha(art_img.getchannel("A"))
        art_img = Image.blend(art_img, gray, 0.82)
        dark = Image.new("RGBA", art_img.size, (8,9,18,150))
        art_img = Image.alpha_composite(art_img, dark)
    img.alpha_composite(art_img,(x,y))
def _dashed_rounded_rect(draw, x0, y0, x1, y1, radius=10, color=(110,100,150,200), width=2, dash=7, gap=6):
    import math as _m
    w = x1-x0; h = y1-y0
    r = max(0, min(radius, w//2, h//2))
    segs = []
    segs.append(((x0+r,y0),(x1-r,y0)))
    segs.append(((x1,y0+r),(x1,y1-r)))
    segs.append(((x1-r,y1),(x0+r,y1)))
    segs.append(((x0,y1-r),(x0,y0+r)))
    for (sx,sy),(ex,ey) in segs:
        length = _m.hypot(ex-sx, ey-sy)
        if length <= 0: continue
        steps = max(1, int(length/(dash+gap)))
        for i in range(steps+1):
            t0 = i*(dash+gap)/length
            t1 = min(1.0, t0 + dash/length)
            if t0 >= 1.0: break
            px0, py0 = sx+(ex-sx)*t0, sy+(ey-sy)*t0
            px1, py1 = sx+(ex-sx)*t1, sy+(ey-sy)*t1
            draw.line([(px0,py0),(px1,py1)], fill=color, width=width)
    if r > 0:
        for cx,cy,a0,a1 in [(x0+r,y0+r,180,270),(x1-r,y0+r,270,360),(x1-r,y1-r,0,90),(x0+r,y1-r,90,180)]:
            draw.arc([cx-r,cy-r,cx+r,cy+r], a0, a1, fill=color, width=width)
def _empty_slot(img, x, y, w, h, label="Chưa Trang Bị", index_label=None):
    draw = ImageDraw.Draw(img)
    radius = max(6,min(14,w//12))
    _dashed_rounded_rect(draw, x, y, x+w, y+h, radius=radius, color=(120,110,165,190), width=2)
    plus_sz = max(14, min(30, int(h*0.107)))
    lbl_sz  = max(8,  min(12, int(h*0.043)))
    cy = y+h//2
    _tc(draw, x+w//2, cy-plus_sz-2, "+", _gf(plus_sz,bold=False), (150,145,190,200))
    _tc(draw, x+w//2, cy+plus_sz//2+2, label, _gf(lbl_sz,bold=False), (150,155,180,190))
    if index_label:
        bs=min(24,int(w*0.20)+11)
        draw.ellipse([x+3,y+3,x+3+bs,y+3+bs], fill=(24,27,48,220))
        _tc(draw, x+3+bs//2, y+3+bs//2-6, index_label, _gf(max(9,bs//2),bold=True), (90,105,150,220))
def _star_row(draw, cx, cy_center, count, total, size, gap, fill_color, empty_color=(90,95,120,180)):
    total_w = total*size + (total-1)*gap
    x0 = cx - total_w/2
    for i in range(total):
        scx = x0 + i*(size+gap) + size/2
        pts=[]
        for k in range(10):
            ang = math.pi/5*k - math.pi/2
            rad = size*0.5 if k%2==0 else size*0.20
            pts.append((scx+rad*math.cos(ang), cy_center+rad*math.sin(ang)))
        if i < count:
            draw.polygon(pts, fill=fill_color)
        else:
            draw.polygon(pts, outline=empty_color, width=1)
    return total_w
def _render_card_cell(img, x, y, w, h, card, *, owned=True, level=None, tier=None, index_label=None,
                       new_tag=False, rarity_tag=True, show_name=True):
    draw = ImageDraw.Draw(img)
    rm = RARITY_META.get(card["rarity"], RARITY_META["C"])
    name_block_h = 58 if show_name else 0
    gap = 8 if show_name else 0
    art_h = h - name_block_h - gap
    if art_h < 20:
        art_h = h
        name_block_h = 0
        gap = 0
    art = Image.new("RGBA",(w,art_h),(19,22,40,255))
    render_card_art(art,0,0,w,art_h,card,is_owned=owned)
    mask = Image.new("L",(w,art_h),0)
    ImageDraw.Draw(mask).rounded_rectangle([0,0,w-1,art_h-1], radius=9, fill=255)
    img.paste(art,(x,y),mask)
    border_col = (*rm["glow"],230) if owned else (70,75,100,200)
    draw.rounded_rectangle([x,y,x+w,y+art_h], radius=9, outline=border_col, width=2)
    if show_name:
        plate_y = y+art_h+gap
        draw.rounded_rectangle([x,plate_y,x+w,y+h], radius=7,
            outline=(*rm["glow"],180) if owned else (70,75,100,160), width=1,
            fill=(14,13,24,215))
        nf=_fit(draw,card["name"],w-10,sz=12 if w>110 else 10,mn=8,bold=True)
        nw=draw.textlength(card["name"],font=nf)
        ncolor=(240,240,255,255) if owned else (112,120,150,220)
        cy = plate_y + 5
        draw.text((x+(w-nw)//2, cy), card["name"], font=nf, fill=ncolor)
        cy += nf.size + 3
        if rarity_tag:
            max_stars = max(v["stars"] for v in RARITY_META.values())
            ssz, sgap = (7,2) if w<=160 else (9,3)
            star_fill_col = (*rm["glow"],255) if owned else (95,100,130,200)
            _star_row(draw, x+w//2, cy+ssz//2, rm["stars"] if owned else 0,
                      max_stars, ssz, sgap, star_fill_col)
            cy += ssz + 4
        if level is not None and owned:
            lvl_txt=f"Lv.{level}"+(f" | C{tier}" if tier else "")
            _tc(draw, x+w//2, cy, lvl_txt, _gf(10,bold=True), (255,220,100,255))
    if index_label:
        bs=min(24,int(w*0.20)+11)
        draw.ellipse([x+3,y+3,x+3+bs,y+3+bs], fill=(18,20,38,235), outline=(*rm["glow"],220), width=1)
        _tc(draw, x+3+bs//2, y+3+bs//2-6, index_label, _gf(max(9,bs//2),bold=True), (222,227,246,255))
    if new_tag:
        tg_w=min(38,max(28,w//3))
        draw.rounded_rectangle([x+2,y+2,x+2+tg_w,y+18], radius=5, fill=(70,210,120,255))
        _tc(draw, x+2+tg_w//2, y+3, "MỚI", _gf(9,bold=True), (10,20,10,255))
    if not owned:
        cy_lock = y+(art_h if show_name else h)//2
        _icon(img,"lock", x+w//2-11, cy_lock-11, 22)
def render_team(player,uid,out_path):
    db=_load_card_db()
    HEADER_H=56
    W,H=860,840
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"shield","ĐỘI HÌNH BẢO HỘ (6 SLOT)", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    SLOT_W,SLOT_H=220,280; GAP=20
    total_w=3*SLOT_W+2*GAP; start_x=(W-total_w)//2
    rows=[("HÀNG TIẾN PHONG","sword",[0,1,2],HEADER_H+58),
          ("HÀNG HẬU PHƯƠNG","shield",[3,4,5],HEADER_H+58+SLOT_H+66)]
    for label,icon_key,slots,ry in rows:
        rf=_gf(15,bold=True)
        _icon_label(img, W//2, ry-30, icon_key, label, rf, (150,170,215,255))
        for ci,si in enumerate(slots):
            sx=start_x+ci*(SLOT_W+GAP); sy=ry
            cid=player["team"][si]
            if cid and cid in db:
                card=db[cid]; entry=player["cards"].get(cid,{"level":1,"tier":0})
                _render_card_cell(img, sx, sy, SLOT_W, SLOT_H, card, owned=True,
                                   level=entry.get("level",1), tier=entry.get("tier",0) or None,
                                   index_label=str(si+1))
            else:
                _empty_slot(img, sx, sy, SLOT_W, SLOT_H, "Chưa Trang Bị", index_label=str(si+1))
    total=len(db); owned=len(player["cards"]); pct=int(owned/max(1,total)*100)
    fy=H-52
    draw.rounded_rectangle([30,fy,W-30,fy+18], radius=9, fill=(24,27,46,255))
    bw=int((W-60)*pct/100)
    if bw>2: draw.rounded_rectangle([30,fy,30+bw,fy+18], radius=9, fill=(120,190,255,255))
    _tc(draw, W//2, fy-20, f"Bộ Sưu Tầm: {owned} / {total} Thẻ ({pct}%)", _gf(13,bold=True), (210,220,245,255))
    _tc(draw, W//2, H-24, "/card gacha 10  |  /card bag  |  /card equip <slot> #id  |  /card tower",
        _gf(11,bold=False), (130,150,195,220))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def render_gacha(player,uid,pulled,new_cids,out_path):
    db=_load_card_db(); n=len(pulled)
    cols=5 if n>=5 else max(1,n); rows=math.ceil(n/cols) if n else 1
    CW,CH=(236,350) if n<=1 else (188,278)
    GAP=18; PAD=34; HEADER_H=56
    grid_w=PAD*2+cols*CW+(cols-1)*GAP
    W=max(640, grid_w)
    H=HEADER_H+PAD+40+rows*CH+(rows-1)*GAP+PAD
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"mill_puzzle","VUA TRÒ CHƠI - GACHA", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    title_font=_fit(draw,f"KẾT QUẢ TRIỆU HOÁN X{n}",W-60,sz=26,mn=16,bold=False)
    _tc_glow(draw,img,W//2,HEADER_H+14,f"KẾT QUẢ TRIỆU HOÁN X{n}",title_font,
             (255,228,150,255), glow_color=(255,190,70), glow_alpha=150, blur=7)
    y0=HEADER_H+14+40
    total_w = cols*CW+(cols-1)*GAP
    x0 = (W-total_w)//2
    for i,cid in enumerate(pulled):
        card=db.get(cid)
        if not card: continue
        c_=i%cols; r_=i//cols
        sx=x0+c_*(CW+GAP); sy=y0+r_*(CH+GAP)
        _render_card_cell(img, sx, sy, CW, CH, card, owned=True, new_tag=(cid in new_cids))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def render_banner(player,uid,out_path):
    db=_load_card_db()
    HEADER_H=56
    W,H=760,660
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"mill_puzzle","VUA TRÒ CHƠI - GACHA", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    order=_card_order(db)
    if order:
        pool_sorted = sorted(order, key=lambda c: RARITY_ORDER.index(db[c]["rarity"]), reverse=True)
    else:
        pool_sorted = []
    center_cid = pool_sorted[0] if pool_sorted else None
    side_cids  = pool_sorted[1:5] if len(pool_sorted)>1 else []
    top_y = HEADER_H+20
    cx = W//2
    SW,SH=132,184
    k=len(side_cids)
    for i,cid in enumerate(side_cids):
        card=db.get(cid)
        if not card: continue
        dx_idx = i-(k-1)/2
        art=Image.new("RGBA",(SW,SH),(20,23,42,255))
        render_card_art(art,0,0,SW,SH,card,is_owned=True)
        rm=RARITY_META.get(card["rarity"],RARITY_META["C"])
        frame=Image.new("RGBA",(SW+6,SH+6),(0,0,0,0))
        ImageDraw.Draw(frame).rounded_rectangle([0,0,SW+5,SH+5], radius=8, outline=(*rm["glow"],230), width=3)
        frame.alpha_composite(art,(3,3))
        angle=dx_idx*13
        rot=frame.rotate(-angle, expand=True, resample=Image.BICUBIC)
        px=int(cx+dx_idx*98-rot.width/2)
        py=int(top_y+56+abs(dx_idx)*10-rot.height/2+SH/2)
        img.alpha_composite(rot,(px,py))
    if center_cid:
        card=db[center_cid]
        CW,CH=198,276
        rm=RARITY_META.get(card["rarity"],RARITY_META["C"])
        glow=Image.new("RGBA",(CW+50,CH+50),(0,0,0,0))
        ImageDraw.Draw(glow).rounded_rectangle([25,25,25+CW,25+CH], radius=14, fill=(*rm["glow"],150))
        glow=glow.filter(ImageFilter.GaussianBlur(15))
        img.alpha_composite(glow,(cx-CW//2-25, top_y+40-25+38))
        art=Image.new("RGBA",(CW,CH),(20,23,42,255))
        render_card_art(art,0,0,CW,CH,card,is_owned=True)
        frame=Image.new("RGBA",(CW+8,CH+8),(0,0,0,0))
        ImageDraw.Draw(frame).rounded_rectangle([0,0,CW+7,CH+7], radius=12, outline=(255,214,110,255), width=4)
        frame.alpha_composite(art,(4,4))
        card_top = top_y+40
        card_bottom = card_top+CH+8
        img.alpha_composite(frame,(cx-CW//2-4, card_top))
        nf=_fit(draw,card["name"],240,sz=15,mn=10,bold=True)
        name_y = card_bottom+12
        _tc(draw, cx, name_y, card["name"], nf, (255,240,210,255))
    else:
        name_y = top_y+40+280
    ty=name_y+36
    _tc_glow(draw, img, cx, ty, "CẦU NGUYỆN THƯỢNG THỪA", _gf(25,bold=False), (255,224,150,255),
             glow_color=(255,190,70), glow_alpha=130, blur=5)
    _tc(draw, cx, ty+32, "Tỷ lệ sở hữu Anh Hùng SS+, S và A TĂNG CỰC ĐẠI trong đợt này!",
        _gf(12,bold=False), (190,200,230,255))
    by=ty+66; bw,bh=220,52; gap=20
    bx1=cx-bw-gap//2; bx2=cx+gap//2
    draw.rounded_rectangle([bx1,by,bx1+bw,by+bh], radius=10, outline=(120,170,255,255), width=2, fill=(22,26,48,255))
    _tc(draw, bx1+bw//2, by+9, "TRIỆU HOÁN X1", _gf(15,bold=True), (170,205,255,255))
    _tc(draw, bx1+bw//2, by+30, f"{GEM_COST_X1} Kim Bài", _gf(12,bold=False), (150,170,210,255))
    draw.rounded_rectangle([bx2,by,bx2+bw,by+bh], radius=10, fill=(255,196,60,255))
    _tc(draw, bx2+bw//2, by+9, "TRIỆU HOÁN X10", _gf(15,bold=True), (45,32,10,255))
    _tc(draw, bx2+bw//2, by+30, f"{GEM_COST_X10} Kim Bài", _gf(12,bold=False), (65,48,15,255))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def render_bag(player,uid,page,out_path):
    db=_load_card_db(); order=_card_order(db)
    cat_idx = {cid:i+1 for i,cid in enumerate(order)}
    owned_set = player["cards"]
    display_order = sorted(order, key=lambda c: (0 if c in owned_set else 1, cat_idx[c]))
    PAGE_SIZE=12
    total_pages=max(1,math.ceil(len(display_order)/PAGE_SIZE))
    page=max(1,min(page,total_pages))
    cids=display_order[(page-1)*PAGE_SIZE:page*PAGE_SIZE]
    cols=6; rows=max(1,math.ceil(len(cids)/cols))
    CW,CH=148,210; GAP=12; PAD=20; HEADER_H=56
    W=PAD*2+cols*CW+(cols-1)*GAP
    H=HEADER_H+PAD+rows*CH+(rows-1)*GAP+62
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"bag","TÚI ĐỒ & BỘ SƯU TẬP", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    y0=HEADER_H+PAD
    for i,cid in enumerate(cids):
        card=db.get(cid)
        if not card: continue
        idx_global=cat_idx[cid]
        c_=i%cols; r_=i//cols
        sx=PAD+c_*(CW+GAP); sy=y0+r_*(CH+GAP)
        owned = cid in player["cards"]
        entry = player["cards"].get(cid) if owned else None
        lvl  = entry.get("level",1) if entry else None
        tier = (entry.get("tier",0) or None) if entry else None
        _render_card_cell(img, sx, sy, CW, CH, card, owned=owned, level=lvl, tier=tier,
                           index_label=f"#{idx_global}")
    owned_n=len(player["cards"]); total_n=len(order)
    pct=int(owned_n/max(1,total_n)*100)
    fy=H-46
    draw.rounded_rectangle([PAD,fy,W-PAD,fy+16], radius=8, fill=(24,27,46,255))
    barw=int((W-PAD*2)*pct/100)
    if barw>2: draw.rounded_rectangle([PAD,fy,PAD+barw,fy+16], radius=8, fill=(120,190,255,255))
    _tc(draw, W//2, fy-18, f"Tiến Độ: {owned_n}/{total_n} Thẻ ({pct}%)", _gf(11,bold=True), (210,220,245,255))
    hint=_gf(10,bold=False)
    draw.text((PAD, H-22), "Dùng ID số: /card info #1 | /card equip 1 #1 | /card up #1", font=hint, fill=(120,140,190,220))
    nav=f"Trang {page}/{total_pages}"
    if page<total_pages: nav += f"  |  /card bag {page+1} >"
    nw=draw.textlength(nav,font=hint)
    draw.text((W-PAD-nw, H-22), nav, font=hint, fill=(150,170,210,230))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def render_card_info(player,uid,cid,out_path):
    db=_load_card_db(); card=db.get(cid)
    if not card:
        img=Image.new("RGB",(420,200),(20,20,40))
        ImageDraw.Draw(img).text((20,80),f"Không tìm thấy thẻ: {cid}",fill=(255,100,100))
        img.save(out_path,quality=90); return 420,200
    HEADER_H=56
    W,H=520,700
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"magnifier","CHI TIẾT THẺ BÀI", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    rm=RARITY_META.get(card["rarity"],RARITY_META["C"])
    owned = cid in player.get("cards",{})
    glow_rgb = rm["glow"]
    _soft_frame(img, (10,HEADER_H+6,W-10,H-10), radius=18, color=glow_rgb,
                width=2, glow_alpha=70, blur=7)
    art=Image.new("RGBA",(W-24,246),(13,15,28,255))
    render_card_art(art,0,0,W-24,246,card,is_owned=owned)
    art_mask=Image.new("L",(W-24,246),0)
    ImageDraw.Draw(art_mask).rounded_rectangle([0,0,W-25,245], radius=14, fill=255)
    img.paste(art,(12,HEADER_H+14),art_mask)
    art_bottom = HEADER_H+14+246
    if owned:
        _vgrad_fill(img, (12,art_bottom,W-12,art_bottom+26), (*glow_rgb,190), (*glow_rgb,0))
    y=art_bottom+26+20
    nf=_fit(draw,card["name"],W-24,sz=24,mn=14,bold=False)
    _tc_glow(draw,img,W//2,y,card["name"],nf,(255,240,200,255),glow_color=(255,214,110),glow_alpha=110,blur=4); y+=34
    am=ATTR_META.get(card["attr"],{"color":(200,200,200),"label":card["attr"]})
    _tc(draw,W//2,y,f"{am['label']}  |  {card.get('shape','?').upper()}",_gf(13,bold=False),(*am["color"],255)); y+=24
    _tc(draw,W//2,y,rm["label"],_gf(13,bold=True),(*glow_rgb,255)); y+=26
    star_n, star_total, ssz, sgap = rm["stars"], 6, 18, 4
    sx0 = W//2 - (star_total*ssz+(star_total-1)*sgap)//2
    for si_ in range(star_total):
        _icon(img, "star_fill" if si_<star_n else "star_empty", sx0+si_*(ssz+sgap), y, ssz)
    y+=ssz+14
    _soft_hline(img, 24, W-24, y, (*glow_rgb,150), thickness=2, blur=3); y+=14
    stat_h=76
    _vgrad_fill(img, (24,y-14,W-24,y-14+stat_h), (*glow_rgb,26), (*glow_rgb,10), radius=12)
    stf=_gf(18,bold=True)
    _tc(draw,W//4,y,"ATK",_gf(12,bold=False),(180,200,230,255))
    _tc(draw,W*3//4,y,"DEF",_gf(12,bold=False),(180,200,230,255)); y+=20
    if owned:
        atk,def_=_effective_stats(card,player["cards"][cid])
    else:
        atk,def_=card["atk"],card["def"]
    _tc(draw,W//4,y,f"{atk:,}",stf,(*glow_rgb,255))
    _tc(draw,W*3//4,y,f"{def_:,}",stf,(*glow_rgb,255)); y+=34
    _soft_hline(img, 24, W-24, y, (*glow_rgb,150), thickness=2, blur=3); y+=14
    if owned:
        entry=player["cards"][cid]
        _tc(draw,W//2,y,
            f"Lv.{entry.get('level',1)}  |  Tier {entry.get('tier',0)}  |  KN Lv.{entry.get('skill_lv',1)}  |  C{entry.get('cmenh',0)}",
            _gf(12,bold=True),(255,220,100,255)); y+=22
        bank=player.get("frag_bank",{}).get(card["rarity"],0)
        _tc(draw,W//2,y,f"x{entry.get('count',1)} bản  |  Mảnh hạng {card['rarity']}: {bank}",
            _gf(11,bold=False),(160,180,220,220)); y+=22
        _tc(draw,W//2,y,"/card up #id  |  /card breakcap #id  |  /card upskill #id  |  /card break #id",
            _gf(9,bold=False),(120,140,190,200))
    else:
        _tc(draw,W//2,y,"Chưa sở hữu - hãy /card gacha để chiêu mộ!",_gf(13,bold=False),(140,150,180,220))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
SHOP_ITEMS = [
    {"id":1,"name":"Mảnh Đột Phá Hạng SSR (I)","desc":"Dùng để đột phá Cung Mệnh các thẻ hạng SSR đang sở hữu.","cost":800,"limit":2,"period":"week","reward":("dup",5),"rarity":"SSR","icon":"mill_rod"},
    {"id":2,"name":"Mảnh Đột Phá Hạng SSR (II)","desc":"Dùng để đột phá Cung Mệnh các thẻ hạng SSR đang sở hữu.","cost":800,"limit":2,"period":"week","reward":("dup",5),"rarity":"SSR","icon":"mill_rod"},
    {"id":3,"name":"Mảnh Đột Phá Hạng S","desc":"Dùng để đột phá Cung Mệnh các thẻ hạng S đang sở hữu.","cost":800,"limit":2,"period":"week","reward":("dup",5),"rarity":"S","icon":"mill_key"},
    {"id":4,"name":"Mảnh Đột Phá Ngẫu Nhiên","desc":"Dùng để đột phá Cung Mệnh 1 hạng bất kỳ (ngẫu nhiên).","cost":800,"limit":2,"period":"week","reward":("dup_random",5),"rarity":None,"icon":"mill_ring"},
    {"id":5,"name":"Mảnh Đột Phá Hạng A","desc":"Dùng để đột phá Cung Mệnh các thẻ hạng A đang sở hữu.","cost":800,"limit":2,"period":"week","reward":("dup",5),"rarity":"A","icon":"mill_key"},
    {"id":6,"name":"Mảnh Đột Phá Hạng B/C","desc":"Dùng để đột phá Cung Mệnh các thẻ hạng B hoặc C đang sở hữu.","cost":400,"limit":5,"period":"week","reward":("dup",5),"rarity":"B","icon":"mill_key"},
    {"id":7,"name":"Cuộn Cầu Nguyện Thượng Thừa","desc":"Cộng ngay +100 Kim Bài để quay x10 Banner Gacha.","cost":1200,"limit":1,"period":"month","reward":("gems",100),"rarity":None,"icon":"mill_puzzle"},
    {"id":8,"name":"Linh Hồn Đan Cực Phẩm","desc":"Cộng 250,000 EXP để thăng cấp thẻ bài thần tốc.","cost":200,"limit":None,"period":None,"reward":("exp",250000),"rarity":None,"icon":"mill_eye"},
    {"id":9,"name":"Thẻ Khiêu Chiến Vận Mệnh","desc":"Rút thử vận may ngay tại quầy: 1% cơ hội trúng thẳng 1 thẻ SSR/MYTHIC ngẫu nhiên (trùng thì hoá Mảnh), trượt vẫn nhận an ủi.","cost":150,"limit":None,"period":None,"reward":("challenge",0.01),"rarity":None,"icon":"mill_puzzle"},
    {"id":10,"name":"Vòng Cổ Ngàn Năm","desc":"Trang sức Bảo Vật Ngàn Năm, đeo để khoe trên Thẻ Cá Nhân. Sưu tầm càng nhiều càng oách.","cost":600,"limit":3,"period":"month","reward":("accessory",1),"rarity":None,"icon":"mill_ring"},
]
def _period_key(item, now):
    if item["period"]=="week": return now.strftime("%Y-W%W")
    if item["period"]=="month": return now.strftime("%Y-%m")
    return "once"
def render_shop(player,uid,out_path):
    HEADER_H=56
    cols=3; PAD=20; GAP=14
    W=920
    CW=int((W-PAD*2-(cols-1)*GAP)/cols)
    CH=178
    rows=math.ceil(len(SHOP_ITEMS)/cols)
    H=HEADER_H+34+PAD+rows*(CH+GAP)+30
    img=_bg_with_icons(W,H)
    _draw_header(img,W,"cart","VUA TRÒ CHƠI - CỬA HÀNG STARDUST", f"TT_{str(uid)[-6:]}",
                 player.get("stardust",0), player.get("gems",0))
    draw=ImageDraw.Draw(img)
    _tc(draw, W//2, HEADER_H+8, "Dùng Stardust đổi Bảo Vật, Mảnh Đột Phá & Thẻ Khiêu Chiến:",
        _gf(12,bold=False), (170,180,215,220))
    now=_dt.now()
    buys=player.get("shop_buys",{})
    db=None
    TW,TH=64,88
    for i,item in enumerate(SHOP_ITEMS):
        c_=i%cols; r_=i//cols
        sx=PAD+c_*(CW+GAP); sy=HEADER_H+34+PAD+r_*(CH+GAP)
        rm = RARITY_META.get(item.get("rarity"), None)
        border_col = rm["glow"] if rm else (90,100,140)
        draw.rounded_rectangle([sx,sy,sx+CW,sy+CH], radius=10, outline=(70,80,120,220), width=1, fill=(19,22,40,255))
        card_id = item.get("card_id")
        tx0,ty0 = sx+10, sy+10
        draw.rounded_rectangle([tx0,ty0,tx0+TW,ty0+TH], radius=8, outline=(*border_col,230), width=2, fill=(14,16,30,255))
        if card_id:
            if db is None: db=_load_card_db()
            c_card=db.get(card_id)
            if c_card:
                th=Image.new("RGBA",(TW-6,TH-6),(14,16,30,255))
                render_card_art(th,0,0,TW-6,TH-6,c_card,is_owned=True)
                img.alpha_composite(th,(tx0+3,ty0+3))
        else:
            _icon(img, item.get("icon","mill_eye"), tx0+TW//2-15, ty0+TH//2-15, 30)
        if card_id and card_id in player.get("cards",{}):
            tag_w=52
            draw.rounded_rectangle([tx0+2,ty0+2,tx0+2+tag_w,ty0+18], radius=5, fill=(40,150,90,255))
            _tc(draw, tx0+2+tag_w//2, ty0+3, "ĐÃ CÓ", _gf(8,bold=True), (235,255,240,255))
        infox = tx0+TW+12
        info_w = sx+CW-10-infox
        nf=_fit(draw,item["name"],info_w,sz=13,mn=10,bold=True)
        draw.text((infox,sy+10), item["name"], font=nf, fill=(255,225,150,255))
        pk=_period_key(item, now)
        used=buys.get(f"{item['id']}:{pk}",0)
        if item["limit"]:
            per = "Tuần" if item["period"]=="week" else "Tháng"
            lim_txt=f"Còn: {max(0,item['limit']-used)}/{item['limit']} lượt ({per})"
            lc=(255,150,150,255) if used>=item['limit'] else (130,220,150,255)
        else:
            lim_txt="Không giới hạn"; lc=(130,220,150,255)
        draw.text((infox,sy+32), lim_txt, font=_gf(11,bold=False), fill=lc)
        df=_gf(10,bold=False)
        desc_w = CW-20
        words=item["desc"].split(); line=""; lines=[]
        for wd in words:
            test=(line+" "+wd).strip()
            if draw.textlength(test,font=df)>desc_w and line:
                lines.append(line); line=wd
            else: line=test
        if line: lines.append(line)
        dy=ty0+TH+8
        for li,ln in enumerate(lines[:3]):
            draw.text((sx+10,dy+li*13), ln, font=df, fill=(160,175,210,220))
        by=sy+CH-30
        draw.rounded_rectangle([sx+8,by,sx+CW-8,by+22], radius=11, fill=(255,196,60,255))
        _icon(img,"stardust", sx+18, by+2, 18)
        btxt=f"{item['cost']} Stardust • /card buy #{item['id']}"
        bf=_fit(draw,btxt,CW-56,sz=10,mn=8,bold=True)
        draw.text((sx+40,by+4), btxt, font=bf, fill=(45,32,10,255))
    hint_y=H-24
    _tc(draw, W//2, hint_y, "Cú pháp mua nhanh: /card buy #1 (hoặc /card buy 1)", _gf(10,bold=False), (255,214,110,220))
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def _tower_enemy_team(floor, db):
    order=_card_order(db)
    if not order: return []
    rnd=random.Random(20260810+floor*97)
    count = 1 if floor<=50 else (2 if floor<=120 else 3)
    scale = 1 + floor*0.09
    team=[]
    for i in range(count):
        cid = order[rnd.randrange(len(order))]
        c=db[cid]
        lvl = min(100, 1+floor//4)
        atk=int(c["atk"]*scale); def_=int(c["def"]*scale)
        hp=def_*6+atk*2
        team.append({"cid":cid,"name":c["name"],"level":lvl,"atk":atk,"def":def_,"hp":hp,"maxhp":hp})
    return team
def _player_battle_team(player, db):
    team=[]
    for cid in player.get("team",[None]*6):
        if not cid or cid not in db: continue
        entry=player["cards"].get(cid)
        if not entry: continue
        atk,def_=_effective_stats(db[cid],entry)
        hp=def_*6+atk*2
        team.append({"cid":cid,"name":db[cid]["name"],"level":entry.get("level",1),
                     "atk":atk,"def":def_,"hp":hp,"maxhp":hp})
    return team
def _simulate_battle(player_units, enemy_units, max_rounds=8):
    p_dmg={i:0 for i in range(len(player_units))}
    e_dmg={i:0 for i in range(len(enemy_units))}
    rounds=0
    while (rounds<max_rounds and
           any(u["hp"]>0 for u in player_units) and
           any(u["hp"]>0 for u in enemy_units)):
        rounds+=1
        for i,u in enumerate(player_units):
            if u["hp"]<=0: continue
            targets=[e for e in enemy_units if e["hp"]>0]
            if not targets: break
            t=random.choice(targets)
            dmg=max(1,int(u["atk"]*random.uniform(0.85,1.15)))
            t["hp"]=max(0,t["hp"]-dmg); p_dmg[i]+=dmg
        for i,u in enumerate(enemy_units):
            if u["hp"]<=0: continue
            targets=[p for p in player_units if p["hp"]>0]
            if not targets: break
            t=random.choice(targets)
            dmg=max(1,int(u["atk"]*random.uniform(0.85,1.15)))
            t["hp"]=max(0,t["hp"]-dmg); e_dmg[i]+=dmg
    player_alive=any(u["hp"]>0 for u in player_units)
    enemy_alive=any(u["hp"]>0 for u in enemy_units)
    if enemy_alive and not player_alive:
        win=False
    elif player_alive and not enemy_alive:
        win=True
    else:
        win = sum(p_dmg.values()) >= sum(e_dmg.values())
    return win, rounds, p_dmg, e_dmg
def render_tower_main(player, uid, out_path):
    db = _load_card_db()
    W, H = 1100, 860
    PAD = 20
    HEADER_H = 58
    TEAM_H = 200
    BTN_H  = 44
    GAP    = 14
    img = Image.new("RGBA", (W, H), (10, 11, 22, 255))
    _draw_header(img, W, "tower", "THÔNG THIÊN THÁP - 200 TẦNG THỬ THÁCH",
                 f"TT_{str(uid)[-6:]}", player.get("stardust", 0), player.get("gems", 0))
    draw = ImageDraw.Draw(img)
    floor   = min(player.get("tower_floor", 1), TOWER_FLOORS)
    cleared = player.get("tower_cleared", 0)
    vuc_idx = min(3, (floor - 1) // 70)
    vuc_names = ["PHÀM CẢNH SƠ KHỞI", "LINH KHÍ NGƯNG TỤ",
                 "THÁNH VỰC UY NGHIÊM", "THẦN VỰC TỐI THƯỢNG"]
    vuc_col  = [(70,200,140),(120,160,255),(255,180,100),(255,130,230)]
    BTN_Y  = H - PAD - BTN_H
    TEAM_Y = BTN_Y - GAP - TEAM_H
    LX, LY, LW = PAD, HEADER_H + PAD, 420
    LH = TEAM_Y - GAP - LY
    glow_l = Image.new("RGBA", (LW+30, LH+30), (0,0,0,0))
    ImageDraw.Draw(glow_l).rounded_rectangle([15,15,15+LW,15+LH], radius=16,
        fill=(*vuc_col[vuc_idx], 18))
    glow_l = glow_l.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(glow_l, (LX-15, LY-15))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([LX, LY, LX+LW, LY+LH], radius=14,
        outline=(*vuc_col[vuc_idx], 200), width=2, fill=(14, 20, 16, 245))
    badge_txt = f"VỰC {vuc_idx+1}: {vuc_names[vuc_idx]}"
    bx0 = LX+14; by0 = LY+14; bx1 = LX+LW-14
    draw.rounded_rectangle([bx0, by0, bx1, by0+28], radius=8,
        fill=(*vuc_col[vuc_idx], 40), outline=(*vuc_col[vuc_idx], 160), width=1)
    _tc(draw, LX+LW//2, by0+5, badge_txt, _gf(12, bold=True), (*vuc_col[vuc_idx], 255))
    _tc_glow(draw, img, LX+LW//2, LY+56, f"TẦNG {floor} / {TOWER_FLOORS}",
        _gf(36, bold=False), (255, 235, 170, 255), glow_color=(255,190,70), glow_alpha=140, blur=6)
    cap_lv = ["Phàm Nhân","Luyện Khí","Trúc Cơ","Kim Đan","Nguyên Anh","Hóa Thần"][min(5,floor//35)]
    _tc(draw, LX+LW//2, LY+100, f"[ {cap_lv} · {cleared}/{TOWER_FLOORS} Tầng Đã Chinh Phục ]",
        _gf(12, bold=False), (160, 200, 180, 220))
    pbx, pby, pbw, pbh = LX+20, LY+126, LW-40, 18
    draw.rounded_rectangle([pbx, pby, pbx+pbw, pby+pbh], radius=9, fill=(18, 26, 22, 255))
    pct = cleared / TOWER_FLOORS
    fillw = int(pbw * pct)
    if fillw > 2:
        for xi in range(fillw):
            t = xi / max(1, fillw-1)
            rc = (int(60+t*80), int(200+t*20), int(120+t*30))
            draw.line([(pbx+xi, pby+2), (pbx+xi, pby+pbh-2)], fill=(*rc, 240))
    draw.rounded_rectangle([pbx, pby, pbx+pbw, pby+pbh], radius=9, outline=(*vuc_col[vuc_idx],180), width=1)
    pct_txt = f"Tiến Độ Đã Chinh Phục   {cleared} / {TOWER_FLOORS} Tầng ({int(pct*100)}%)"
    _tc(draw, LX+LW//2, pby+22, pct_txt, _gf(11, bold=True), (200, 230, 215, 255))
    _tc(draw, LX+LW//2, pby+38, f"Còn {TOWER_FLOORS-cleared} tầng nữa để đạt Đỉnh Phong",
        _gf(10, bold=False), (130, 160, 145, 200))
    my = pby + 62
    draw.text((LX+20, my), "MỐC THƯỞNG ĐẠI QUANG:", font=_gf(12, bold=True), fill=(255,220,100,255)); my+=24
    milestones = [
        (50,  "+50 Kim Bài  + Rương S"),
        (100, "+100 Kim Bài + Rương SS+"),
        (150, "+150 Kim Bài + Mảnh SS+"),
        (200, "+300 Kim Bài + Danh Hiệu Chí Tôn"),
    ]
    for mf, rw in milestones:
        done = cleared >= mf
        bg = (30,60,35,220) if done else (18,20,32,180)
        draw.rounded_rectangle([LX+16, my-2, LX+LW-16, my+20], radius=6, fill=bg)
        col = (130, 230, 160, 255) if done else (160, 170, 195, 220)
        tf_f = _gf(11, bold=True); rw_f = _gf(10, bold=False)
        draw.text((LX+28, my), f"Tầng {mf}", font=tf_f, fill=col)
        draw.text((LX+110, my), rw, font=rw_f, fill=col)
        if done: _icon(img, "check", LX+LW-36, my, 16)
        my += 26
    RX = LX + LW + PAD; RW = W - RX - PAD; RH = LH
    glow_r = Image.new("RGBA", (RW+30, RH+30), (0,0,0,0))
    ImageDraw.Draw(glow_r).rounded_rectangle([15,15,15+RW,15+RH], radius=16,
        fill=(120,80,200,18))
    glow_r = glow_r.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(glow_r, (RX-15, LY-15))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([RX, LY, RX+RW, LY+RH], radius=14,
        outline=(120,90,200,200), width=2, fill=(16,13,26,245))
    draw.text((RX+16, LY+12), "QUÂN ĐOÀN TRẤN THỦ TẦNG",
              font=_gf(14, bold=True), fill=(220,190,255,255))
    boss_team = _tower_enemy_team(floor, db)
    boss_card_w, boss_card_h = 136, 192
    bcard_x = RX + 14; bcard_y = LY + 40
    if boss_team:
        boss  = boss_team[0]; bcard = db.get(boss["cid"])
        if bcard:
            rm = RARITY_META.get(bcard["rarity"], RARITY_META["C"])
            glow_b = Image.new("RGBA", (boss_card_w+40, boss_card_h+40), (0,0,0,0))
            ImageDraw.Draw(glow_b).rounded_rectangle([20,20,20+boss_card_w,20+boss_card_h],
                radius=12, fill=(*rm["glow"],80))
            glow_b = glow_b.filter(ImageFilter.GaussianBlur(12))
            img.alpha_composite(glow_b, (bcard_x-20, bcard_y-20))
            draw = ImageDraw.Draw(img)
            _render_card_cell(img, bcard_x, bcard_y, boss_card_w, boss_card_h,
                              bcard, owned=True, level=boss["level"], show_name=True)
        tx = bcard_x + boss_card_w + 16; ty = bcard_y
        txt_maxw = (RX+RW-14) - tx
        if bcard:
            nf_boss = _fit(draw, bcard["name"], txt_maxw, sz=17, mn=12, bold=True)
            draw.text((tx, ty), bcard["name"], font=nf_boss, fill=(245,238,255,255))
            rm = RARITY_META.get(bcard["rarity"], RARITY_META["C"])
            hlabel = ATTR_META.get(bcard["attr"],{}).get("label", bcard["attr"])
            sub_txt = f"Phẩm: {bcard['rarity']} | Hệ: {hlabel} | Lv.{boss['level']} (Cung Mệnh 0)"
            sf_boss = _fit(draw, sub_txt, txt_maxw, sz=11, mn=9, bold=False)
            draw.text((tx, ty+26), sub_txt, font=sf_boss, fill=(*rm["glow"],230))
            draw.text((tx, ty+46), "Danh hiệu: Không", font=_gf(10, bold=False), fill=(160,170,200,200))
        skill_box = [tx, ty+70, RX+RW-14, ty+120]
        draw.rounded_rectangle(skill_box, radius=8, fill=(24,20,40,255),
                               outline=(90,80,150,180), width=1)
        draw.text((tx+8, ty+76), "Tuyệt Kỹ: Lôi Đế Pháp", font=_gf(12, bold=True), fill=(255,214,100,255))
        draw.text((tx+8, ty+97), "Tạo khiên chặn 50% sát thương nhận vào.",
                  font=_gf(10, bold=False), fill=(180,190,220,210))
        reward = 30 + floor // 2
        draw.text((tx, ty+132), f"Thưởng Vượt Tầng: +{reward} Stardust",
                  font=_gf(12, bold=True), fill=(100,230,150,255))
    hv_y = bcard_y + boss_card_h + 18
    draw.text((RX+14, hv_y), "ĐỘI QUÂN HỘ VỆ ĐI CÙNG:",
              font=_gf(11, bold=True), fill=(190,200,230,220)); hv_y += 22
    hv_cw, hv_ch = 90, 120
    hv_gap = 12
    for i in range(5):
        hx = RX + 14 + i*(hv_cw+hv_gap)
        if i+1 < len(boss_team):
            ec = db.get(boss_team[i+1]["cid"])
            if ec:
                _render_card_cell(img, hx, hv_y, hv_cw, hv_ch, ec,
                                  owned=True, level=boss_team[i+1]["level"],
                                  show_name=True, rarity_tag=False)
                continue
        _empty_slot(img, hx, hv_y, hv_cw, hv_ch, "Trống")
    team_y = TEAM_Y
    draw.rounded_rectangle([PAD, team_y, W-PAD, team_y+TEAM_H], radius=12,
        outline=(80,110,80,180), width=1, fill=(13,20,13,240))
    label = "ĐỘI HÌNH NGHÊNH CHIẾN CỦA NGƯỜI CHƠI (6 TƯỚNG TRẬN PHÁP):"
    draw.text((PAD+16, team_y+10), label, font=_gf(13, bold=True), fill=(160,230,160,255))
    SW, SH = 140, 162; gap = 12
    total_w = 6*SW + 5*gap; sx0 = (W-total_w)//2
    for i in range(6):
        sx = sx0 + i*(SW+gap); sy = team_y + 32
        cid = player["team"][i] if i < len(player.get("team",[])) else None
        if cid and cid in db:
            entry = player["cards"].get(cid, {"level":1})
            _render_card_cell(img, sx, sy, SW, SH, db[cid], owned=True,
                              level=entry.get("level",1), index_label=str(i+1))
        else:
            _empty_slot(img, sx, sy, SW, SH, "Trống", index_label=str(i+1))
    by2 = BTN_Y; bh2 = BTN_H
    for xi in range(W//2-PAD-PAD):
        t = xi/(W//2-PAD*2)
        rc = (int(255-t*30), int(196+t*20), int(40+t*30))
        draw.line([(PAD+xi, by2), (PAD+xi, by2+bh2)], fill=(*rc, 255))
    draw.rounded_rectangle([PAD, by2, W//2-PAD, by2+bh2], radius=11,
        outline=(255,220,100,255), width=2)
    _tc(draw, (PAD + W//2-PAD)//2, by2+12,
        f"/card climb : KHIÊU CHIẾN TẦNG {floor}", _gf(14, bold=True), (30,20,5,255))
    draw.rounded_rectangle([W//2+PAD, by2, W-PAD, by2+bh2], radius=11,
        outline=(100,160,255,255), width=2, fill=(16,24,48,255))
    _tc(draw, (W//2+PAD + W-PAD)//2, by2+12,
        "/card sweep : CÀN QUÉT HÀNG NGÀY", _gf(14, bold=True), (160,205,255,255))
    img.convert("RGB").save(out_path, quality=93)
    return W, H
def render_battle_result(player,uid,floor,p_units,e_units,p_dmg,e_dmg,rounds,win,out_path):
    db=_load_card_db()
    W,H=1100,760
    img=_bg_with_icons(W,H, top=(40,26,14) if win else (46,14,16), bottom=(9,8,18), top_exclude=210)
    glow_col = (255,196,60) if win else (235,60,60)
    edge = Image.new("RGBA",(W,H),(0,0,0,0))
    ed = ImageDraw.Draw(edge)
    ed.rounded_rectangle([6,6,W-6,H-6], radius=18, outline=(*glow_col,255), width=8)
    edge = edge.filter(ImageFilter.GaussianBlur(10))
    img = Image.alpha_composite(img, edge)
    edge2 = Image.new("RGBA",(W,H),(0,0,0,0))
    ImageDraw.Draw(edge2).rounded_rectangle([3,3,W-3,H-3], radius=16, outline=(*glow_col,220), width=3)
    img = Image.alpha_composite(img, edge2)
    draw=ImageDraw.Draw(img)
    title="CHIẾN THẮNG VANG DỘI!" if win else "THẤT BẠI TRẦN THẾ!"
    tcol=(255,214,110,255) if win else (235,110,110,255)
    _tc_glow(draw, img, W//2, 24, title, _gf(32,bold=False), tcol, glow_color=tcol[:3], glow_alpha=140, blur=6)
    _tc(draw, W//2, 62, f"Trận đại chiến khép lại sau {rounds} hiệp đấu kịch tính", _gf(13,bold=False), (190,200,225,255))
    all_dmg=[("p",i,d) for i,d in p_dmg.items()]+[("e",i,d) for i,d in e_dmg.items()]
    all_dmg.sort(key=lambda t:-t[2])
    my=98
    if all_dmg and all_dmg[0][2]>0:
        mvp_side,mvp_idx,mvp_val=all_dmg[0]
        mvp_unit=(p_units if mvp_side=="p" else e_units)[mvp_idx]
        draw.rounded_rectangle([40,my,W-40,my+96], radius=10, outline=(255,214,110,220), width=2, fill=(30,26,16,255))
        mcard=db.get(mvp_unit["cid"])
        if mcard: _render_card_cell(img, 52, my+8, 62, 80, mcard, owned=True, show_name=False)
        total_all=sum(p_dmg.values())+sum(e_dmg.values())
        pctdmg=int(mvp_val/max(1,total_all)*100)
        draw.text((128,my+10), f"MVP TRẬN ĐẤU: {mvp_unit['name']}", font=_gf(16,bold=True), fill=(255,214,110,255))
        draw.text((128,my+36), f"| Sát Thương Gây Ra: {mvp_val:,} DMG ({pctdmg}% tổng lực phe)", font=_gf(11,bold=False), fill=(210,215,235,230))
        draw.text((128,my+54), f"| Sát Thương Gánh Chịu: {mvp_unit['maxhp']-mvp_unit['hp']:,} DMG", font=_gf(11,bold=False), fill=(210,215,235,230))
        draw.text((128,my+72), "| Lượng Máu Hồi Phục: +0 HP", font=_gf(11,bold=False), fill=(210,215,235,230))
    cy=my+120
    colw=(W-100)//2
    p_total=sum(u["atk"]+u["def"] for u in p_units)
    e_total=sum(u["atk"]+u["def"] for u in e_units)
    draw.text((40,cy), f"PHE NGƯỜI CHƠI (TỔNG ST: {p_total:,})", font=_gf(14,bold=True), fill=(140,220,255,255))
    draw.text((60+colw,cy), f"TRẤN THÁP TẦNG {floor} (TỔNG ST: {e_total:,})", font=_gf(14,bold=True), fill=(255,150,150,255))
    def draw_col(x0, units, dmg_map):
        yy=cy+30
        maxd=max(dmg_map.values()) if dmg_map and max(dmg_map.values())>0 else 1
        for i,u in enumerate(units):
            card=db.get(u["cid"])
            row_h=64
            draw.rounded_rectangle([x0,yy,x0+colw-10,yy+row_h], radius=8, outline=(60,66,96,200), width=1, fill=(18,20,36,220))
            if card: _render_card_cell(img, x0+6, yy+6, 46, 52, card, owned=True, show_name=False)
            draw.text((x0+60,yy+6), f"{u['name']} (Lv.{u['level']})", font=_gf(12,bold=True), fill=(230,232,245,255))
            hp_pct=max(0,u["hp"])/max(1,u["maxhp"])
            bx,by,bw,bh = x0+60, yy+26, colw-140, 10
            draw.rounded_rectangle([bx,by,bx+bw,by+bh], radius=5, fill=(30,20,20,255))
            if hp_pct>0:
                hc=(90,210,120,255) if hp_pct>0.3 else (230,110,90,255)
                draw.rounded_rectangle([bx,by,bx+int(bw*hp_pct),by+bh], radius=5, fill=hc)
            draw.text((bx,by+12), f"HP: {u['hp']:,} / {u['maxhp']:,}", font=_gf(9,bold=False), fill=(190,200,220,220))
            dby=by+26
            draw.rounded_rectangle([bx,dby,bx+bw,dby+8], radius=4, fill=(35,28,15,255))
            dv=dmg_map.get(i,0); dpct=dv/maxd
            if dpct>0: draw.rounded_rectangle([bx,dby,bx+int(bw*dpct),dby+8], radius=4, fill=(255,196,60,255))
            draw.text((bx,dby+10), f"DMG: {dv:,}", font=_gf(9,bold=True), fill=(255,214,110,240))
            yy+=row_h+8
    draw_col(40, p_units, p_dmg)
    draw_col(60+colw, e_units, e_dmg)
    fy=H-46
    hint = ("Chúc mừng vượt tầng! Dùng /card climb để chinh phục tầng tiếp theo!" if win
            else "Đối phương quá áp đảo! Hãy /card up, /card breakcap hoặc điều chỉnh lại đội hình!")
    draw.rounded_rectangle([40,fy,W-40,fy+30], radius=10, fill=(24,20,34,255))
    _tc(draw, W//2, fy+7, hint, _gf(13,bold=True), tcol)
    img.convert("RGB").save(out_path,quality=92)
    return W,H
def render_pk(p1_name, p1_units, p2_name, p2_units, rounds, win, out_path):
    db = _load_card_db()
    W, H = 1000, 800
    board_path = _find_board_image()
    img = Image.new("RGBA",(W,H),(10,14,22,255))
    ok_board=False
    if board_path and os.path.exists(board_path):
        try:
            src = Image.open(board_path).convert("RGBA")
            sw,sh = src.size
            scale = max(W/sw, H/sh)
            nw,nh = max(1,round(sw*scale)), max(1,round(sh*scale))
            src = src.resize((nw,nh), Image.LANCZOS)
            left=(nw-W)//2; top_=(nh-H)//2
            bg = src.crop((left,top_,left+W,top_+H))
            img.alpha_composite(bg,(0,0))
            dark = Image.new("RGBA",(W,H),(6,8,14,125))
            img.alpha_composite(dark,(0,0))
            ok_board=True
        except Exception:
            ok_board=False
    if not ok_board:
        d0=ImageDraw.Draw(img)
        for row in range(H):
            t=row/H
            r=int(10+(20-10)*t); g_=int(36+(58-36)*t); b=int(26+(44-26)*t)
            d0.line([(0,row),(W,row)], fill=(r,g_,b,255))
        for gx in range(0,W,42): d0.line([(gx,0),(gx,H)], fill=(255,255,255,10))
        for gy in range(0,H,42): d0.line([(0,gy),(W,gy)], fill=(255,255,255,10))
    draw=ImageDraw.Draw(img)
    def name_panel(cy, label, total_st):
        pf=_gf(16,bold=True); stf=_gf(11,bold=False)
        stxt=f"Tổng ST: {total_st:,}"
        pw=max(draw.textlength(label,font=pf),draw.textlength(stxt,font=stf))+40
        px0=W//2-pw//2
        draw.rounded_rectangle([px0,cy,px0+pw,cy+46], radius=10, fill=(10,12,22,175))
        _tc(draw,W//2,cy+6,label,pf,(255,225,150,255))
        _tc(draw,W//2,cy+27,stxt,stf,(200,210,235,230))
    row_h=140; row_gap=10; CWZ=190; col_gap=16
    total_w=3*CWZ+2*col_gap; sx0=(W-total_w)//2
    opp_name_y=16
    opp_back_top=opp_name_y+56
    opp_front_top=opp_back_top+row_h+row_gap
    center_top=opp_front_top+row_h+16
    center_h=54
    player_front_top=center_top+center_h+16
    player_back_top=player_front_top+row_h+row_gap
    player_name_y=player_back_top+row_h+12
    p2_total=sum(u["atk"]+u["def"] for u in p2_units) if p2_units else 0
    p1_total=sum(u["atk"]+u["def"] for u in p1_units) if p1_units else 0
    name_panel(opp_name_y, p2_name, p2_total)
    name_panel(player_name_y, p1_name, p1_total)
    def draw_zone_row(top_y, units_slice):
        for slot_i in range(3):
            sx=sx0+slot_i*(CWZ+col_gap)
            if slot_i < len(units_slice):
                u = units_slice[slot_i]
                card = db.get(u["cid"])
                if not card: continue
                _render_card_cell(img, sx, top_y, CWZ, row_h, card, owned=True, level=u.get("level",1))
                dead = u.get("hp",1) <= 0
                if dead:
                    overlay=Image.new("RGBA",(CWZ,row_h),(10,10,14,150))
                    img.alpha_composite(overlay,(sx,top_y))
                    _icon(img,"cross", sx+CWZ//2-14, top_y+row_h//2-14, 28)
                else:
                    hp_pct=max(0,u.get("hp",0))/max(1,u.get("maxhp",1))
                    bx,by,bw,bh = sx+8, top_y+row_h-14, CWZ-16, 6
                    draw.rounded_rectangle([bx,by,bx+bw,by+bh], radius=3, fill=(20,14,14,220))
                    if hp_pct>0:
                        hc=(90,210,120,255) if hp_pct>0.3 else (230,110,90,255)
                        draw.rounded_rectangle([bx,by,bx+int(bw*hp_pct),by+bh], radius=3, fill=hc)
            else:
                draw.rounded_rectangle([sx,top_y,sx+CWZ,top_y+row_h], radius=8, fill=(255,255,255,12))
                _tc(draw, sx+CWZ//2, top_y+row_h//2-8, f"[Slot {slot_i+1}]", _gf(11,bold=False), (205,210,228,190))
    draw_zone_row(opp_back_top, p2_units[3:6])
    draw_zone_row(opp_front_top, p2_units[0:3])
    draw_zone_row(player_front_top, p1_units[0:3])
    draw_zone_row(player_back_top, p1_units[3:6])
    draw.line([(60,center_top+center_h//2),(W-60,center_top+center_h//2)], fill=(255,214,110,140), width=2)
    title = "CHIẾN THẮNG!" if win else "THẤT BẠI!"
    tcol=(150,235,170,255) if win else (240,120,120,255)
    bw2=260
    draw.rounded_rectangle([W//2-bw2//2,center_top,W//2+bw2//2,center_top+center_h], radius=12,
        fill=(16,14,26,230))
    _tc(draw, W//2, center_top+6, title, _gf(18,bold=True), tcol)
    _tc(draw, W//2, center_top+30, f"{rounds} hiệp đấu", _gf(11,bold=False), (210,215,235,220))
    img.convert("RGB").save(out_path, quality=92)
    return W,H
def cardCommand(self,message,data,userId,threadId,type):
    db=_load_card_db()
    prefix=getattr(self,"prefix",".")
    text=(getattr(message,"text","") or "").strip()
    cmd_token=f"{prefix}card"
    if not text.lower().startswith(cmd_token.lower()) and not text.lower().startswith("/card"):
        return
    for tok in [cmd_token,"/card"]:
        if text.lower().startswith(tok.lower()):
            args_raw=text[len(tok):].strip(); break
    parts=args_raw.split(); sub=parts[0].lower() if parts else ""; rest=parts[1:]
    try: name=self.fetchUserInfo(userId).changed_profiles.get(userId,{}).get("zaloName","Người Chơi")
    except: name="Người Chơi"
    player=get_player(userId,name)
    ensure_dir(TMP_DIR)
    ts=int(_dt.now().timestamp()*1000)
    out=os.path.join(TMP_DIR,f"card_{ts}.jpg")
    def si(w,h,txt=""):
        self.sendLocalImage(imagePath=out,message=Message(text=txt),threadId=threadId,type=type,width=w,height=h)
        try: os.remove(out)
        except: pass
    def err(msg): self.replyMessageStyle(msg,data,threadId,type,color=MsgStyle.ERROR.value,title="LỖI")
    def ok(msg):  self.replyMessageStyle(msg,data,threadId,type,color=MsgStyle.SUCCESS.value,title="SUCCESS")
    if sub in ("","home"):
        w,h=render_team(player,userId,out)
        txt=(f"🏛 VUA TRÒ CHƠI - TRANG CHỦ\n"
             f"| 🧑 Người Chơi: {name} [TT_{str(userId)[-6:]}]\n"
             f"| 💎 Kim Bài: {player['gems']} | ✨ Stardust: {player.get('stardust',0)}\n"
             f"|{'—'*34}|\n"
             f"| 📜 Gõ /card help để xem TOÀN BỘ cẩm nang lệnh!")
        si(w,h,txt); return
    if sub=="bag":
        ptok = rest[0] if rest else "1"
        ptok = ptok[1:] if ptok.startswith("#") else ptok
        page = int(ptok) if ptok.isdigit() else 1
        w,h=render_bag(player,userId,page,out)
        owned=len(player["cards"]); total=len(db); pct=int(owned/max(1,total)*100)
        txt=(f"🎒 BỘ SƯU TẬP & TÚI THẺ\n"
             f"| 🧑 Người Chơi: {name} ({str(userId)[-6:]})\n"
             f"| 📊 Tiến độ: {owned} / {total} Thẻ ({pct}%)\n"
             f"|{'—'*34}|\n"
             f"| 👉 /card equip <slot 1-6> #ID : Trang bị thẻ vào trận\n"
             f"| 👉 /card up #ID [exp] : Thăng cấp Level thẻ\n"
             f"| 👉 /card break #ID : Đột phá Cung Mệnh (C1-C6)\n"
             f"| 👉 /card info #ID : Xem chi tiết thẻ bài\n"
             f"| 💡 Hỗ trợ: gõ số (#1, 1), tên thẻ hoặc ID dài")
        si(w,h,txt); return
    if sub=="banner":
        w,h=render_banner(player,userId,out)
        total=len(db); owned=len(player["cards"]); pct=int(owned/max(1,total)*100)
        msg=(f"🔮 VUA TRÒ CHƠI - CẦU NGUYỆN\n"
             f"| 🧑 Người Chơi: {name} [TT_{str(userId)[-6:]}]\n"
             f"| 💎 Kim Bài: {player['gems']} | ✨ Stardust: {player.get('stardust',0)}\n"
             f"|{'—'*34}|\n"
             f"| ♦ Tỷ lệ SS+, S và A TĂNG CỰC ĐẠI!\n"
             f"| ♦ /card gacha 1 (Tốn {GEM_COST_X1} Kim Bài)\n"
             f"| ♦ /card gacha 10 (Tốn {GEM_COST_X10} Kim Bài)\n"
             f"| 📊 Bộ sưu tập: {owned}/{total} Thẻ ({pct}%)")
        si(w,h,msg); return
    if sub=="gacha":
        r0 = rest[0] if rest else ""
        if r0 == "10": n, cost = 10, GEM_COST_X10
        elif r0 == "1": n, cost = 1, GEM_COST_X1
        else: n, cost = 20, GEM_COST_X20
        if player["gems"]<cost:
            err(f"Không đủ Kim Bài! Cần {cost}, hiện có {player['gems']}."); return
        player["gems"]-=cost
        pulled=[_roll_card() for _ in range(n)]
        pulled=[p for p in pulled if p]
        if not pulled: err("Không có thẻ trong pool! Hãy thêm ảnh vào thư mục YoYoCards."); return
        new_cards=[]; dups=0
        for cid in pulled:
            was=cid in player["cards"]
            add_card(player,cid)
            if was: dups+=1
            else: new_cards.append(cid)
        stardust_gained=dups*5; player["stardust"]=player.get("stardust",0)+stardust_gained
        save_player(userId,player)
        w,h=render_gacha(player,userId,pulled,set(new_cards),out)
        new_names=[db[c]["name"] for c in new_cards[:3] if c in db]
        new_str=", ".join(new_names)+("..." if len(new_cards)>3 else "") if new_names else "Không có thẻ mới"
        txt=(f"🎉 KẾT QUẢ TRIỆU HOÁN X{n}\n"
             f"| 🧑 Người Chơi: {name} (TT_{str(userId)[-6:]})\n"
             f"| 🆕 Thẻ mới: {new_str}\n"
             f"| ✨ Trùng thẻ nhận: +{stardust_gained} Stardust\n"
             f"| 💎 Còn lại: {player['gems']} Kim Bài")
        si(w,h,txt); return
    if sub=="equip":
        if len(rest)<2 or not rest[0].isdigit():
            err("Cú pháp: /card equip <slot 1-6> #<id>\nVí dụ: /card equip 1 #3"); return
        slot=int(rest[0])
        if slot<1 or slot>6: err("Slot phải từ 1 đến 6."); return
        cid=_resolve_ref(rest[1], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[1]}". Xem /card bag để tra mã số.'); return
        if cid not in player["cards"]: err(f'Bạn chưa sở hữu "{db[cid]["name"]}".'); return
        player["team"][slot-1]=cid; save_player(userId,player)
        w,h=render_team(player,userId,out); si(w,h,f"✅ Trang bị {db[cid]['name']} vào Slot {slot}!"); return
    if sub=="unequip":
        if not rest or not rest[0].isdigit(): err("Cú pháp: /card unequip <slot 1-6>"); return
        slot=int(rest[0])
        if 1<=slot<=6: player["team"][slot-1]=None; save_player(userId,player)
        w,h=render_team(player,userId,out); si(w,h); return
    if sub=="up":
        if not rest: err("Cú pháp: /card up #<id> [số lần]"); return
        cid=_resolve_ref(rest[0], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[0]}".'); return
        entry=player["cards"].get(cid)
        if not entry: err(f'Bạn chưa sở hữu "{db[cid]["name"]}".'); return
        times=1
        if len(rest)>1 and rest[1].isdigit(): times=max(1,min(50,int(rest[1])))
        tier=entry.get("tier",0); cap=min(100,20+tier*20)
        done=0
        for _ in range(times):
            if entry.get("level",1)>=cap: break
            cost=40*entry.get("level",1)
            if player.get("exp_bank",0)>=cost: player["exp_bank"]-=cost
            elif player.get("stardust",0)>=cost: player["stardust"]-=cost
            else: break
            entry["level"]=entry.get("level",1)+1; done+=1
        save_player(userId,player)
        w,h=render_card_info(player,userId,cid,out)
        if done==0:
            si(w,h,f"⚠ Không thể thăng cấp (Lv trần hiện tại: {cap}, hoặc không đủ EXP/Stardust)."); return
        si(w,h,f"📈 {db[cid]['name']} thăng {done} cấp, lên Lv.{entry['level']} / trần {cap}!"); return
    if sub=="breakcap":
        if not rest: err("Cú pháp: /card breakcap #<id>"); return
        cid=_resolve_ref(rest[0], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[0]}".'); return
        entry=player["cards"].get(cid)
        if not entry: err(f'Bạn chưa sở hữu "{db[cid]["name"]}".'); return
        tier=entry.get("tier",0)
        if tier>=6: err(f'{db[cid]["name"]} đã đột phá Cảnh Giới tối đa (Tier 6)!'); return
        cap=min(100,20+tier*20)
        if entry.get("level",1)<cap: err(f'Cần đạt Lv.{cap} trước khi đột phá Cảnh Giới tiếp theo.'); return
        cost=500*(tier+1)
        if player.get("stardust",0)<cost: err(f"Cần {cost} Stardust (hiện có {player.get('stardust',0)})."); return
        player["stardust"]-=cost; entry["tier"]=tier+1; save_player(userId,player)
        w,h=render_card_info(player,userId,cid,out)
        si(w,h,f"🌟 Đột phá Cảnh Giới! {db[cid]['name']} lên Tier {entry['tier']} (trần Lv.{min(100,20+entry['tier']*20)})!"); return
    if sub=="upskill":
        if not rest: err("Cú pháp: /card upskill #<id>"); return
        cid=_resolve_ref(rest[0], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[0]}".'); return
        entry=player["cards"].get(cid)
        if not entry: err(f'Bạn chưa sở hữu "{db[cid]["name"]}".'); return
        skl=entry.get("skill_lv",1)
        if skl>=10: err(f'{db[cid]["name"]} đã nâng Kỹ Năng tối đa (Lv.10)!'); return
        cost=150*skl
        if player.get("stardust",0)<cost: err(f"Cần {cost} Stardust (hiện có {player.get('stardust',0)})."); return
        player["stardust"]-=cost; entry["skill_lv"]=skl+1; save_player(userId,player)
        w,h=render_card_info(player,userId,cid,out)
        si(w,h,f"✨ Kỹ Năng của {db[cid]['name']} lên Lv.{entry['skill_lv']}!"); return
    if sub=="break":
        if not rest: err("Cú pháp: /card break #<id>"); return
        cid=_resolve_ref(rest[0], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[0]}".'); return
        card=db[cid]; entry=player["cards"].get(cid)
        if not entry: err(f'Bạn chưa sở hữu "{card["name"]}".'); return
        cmenh=entry.get("cmenh",0)
        if cmenh>=6: err(f'{card["name"]} đã đột phá Cung Mệnh tối đa (C6)!'); return
        cost=25*(cmenh+1)
        bank=player.setdefault("frag_bank",{})
        have=bank.get(card["rarity"],0)
        if have<cost: err(f'Cần {cost} Mảnh hạng {card["rarity"]} (hiện có {have}). Mua ở /card shop.'); return
        bank[card["rarity"]]=have-cost; entry["cmenh"]=cmenh+1; save_player(userId,player)
        w,h=render_card_info(player,userId,cid,out)
        si(w,h,f"💥 Đột phá Cung Mệnh! {card['name']} lên C{entry['cmenh']}!"); return
    if sub=="info":
        if not rest: err("Cú pháp: /card info #<id>"); return
        cid=_resolve_ref(rest[0], db)
        if not cid or cid not in db: err(f'Không tìm thấy thẻ "{rest[0]}". Thẻ có thể chưa có ảnh trong thư mục YoYoCards.'); return
        card=db[cid]
        w,h=render_card_info(player,userId,cid,out)
        entry=player["cards"].get(cid)
        txt=(f"🔍 CHI TIẾT THẺ BÀI: {card['name']}\n"
             f"| ♦ Mã ID: {cid}\n"
             f"| ♦ Phẩm chất: {card['rarity']} | Hệ: {card['attr']}\n"
             f"| ♦ Trạng thái: {'Đã sở hữu (Lv.'+str(entry['level'])+')' if entry else 'Chưa sở hữu'}")
        si(w,h,txt); return
    if sub=="tower":
        w,h=render_tower_main(player,userId,out)
        floor=min(player.get("tower_floor",1),TOWER_FLOORS)
        cleared=player.get("tower_cleared",0)
        txt=(f"🗼 THÔNG THIÊN THÁP - 200 TẦNG THỬ THÁCH\n"
             f"| 🧑 Người Chơi: {name} ({str(userId)[-6:]})\n"
             f"| 📊 Đang ở Tầng {floor} | Đã chinh phục {cleared}/{TOWER_FLOORS} tầng\n"
             f"|{'—'*34}|\n"
             f"| 👉 /card climb : Khiêu chiến tầng hiện tại\n"
             f"| 👉 /card sweep : Càn quét nhận thưởng nhanh (1 lần/ngày)")
        si(w,h,txt); return
    if sub=="climb":
        floor=player.get("tower_floor",1)
        if floor>TOWER_FLOORS:
            ok("🏆 Bạn đã chinh phục toàn bộ 200 tầng Thông Thiên Tháp! Vinh danh Chí Tôn!"); return
        p_units=_player_battle_team(player, db)
        if not p_units:
            err("Bạn chưa trang bị Đội Hình Nghênh Chiến! Dùng /card equip <slot> #<id> trước."); return
        e_units=_tower_enemy_team(floor, db)
        if not e_units:
            err("Chưa có dữ liệu quái tầng tháp (thư mục YoYoCards trống)."); return
        win,rounds,p_dmg,e_dmg=_simulate_battle(p_units,e_units)
        reward=0
        if win:
            reward=30+floor//2
            player["stardust"]=player.get("stardust",0)+reward
            player["tower_cleared"]=max(player.get("tower_cleared",0),floor)
            player["tower_floor"]=min(TOWER_FLOORS+1,floor+1)
        save_player(userId,player)
        w,h=render_battle_result(player,userId,floor,p_units,e_units,p_dmg,e_dmg,rounds,win,out)
        txt = f"🎉 Vượt Tầng {floor} thành công! +{reward} Stardust." if win else f"💀 Thất bại tại Tầng {floor}."
        si(w,h,txt); return
    if sub=="pk":
        target_uid = rest[0] if rest else None
        if not target_uid:
            try:
                mentions = data.get("mentions") or data.get("mention") if isinstance(data,dict) else None
                if mentions:
                    m0 = mentions[0] if isinstance(mentions,list) else mentions
                    target_uid = str(m0.get("uid") or m0.get("id") or m0.get("userId")) if isinstance(m0,dict) else str(m0)
            except Exception:
                target_uid = None
        if not target_uid:
            err("Cú pháp: /card pk <ID đối thủ>\nVí dụ: /card pk 781871\n(hoặc tag/trả lời tin nhắn đối thủ nếu khung chat hỗ trợ)"); return
        if target_uid == userId:
            err("Bạn không thể PK với chính mình!"); return
        all_players = _load_all()
        opp = all_players.get(target_uid)
        if not opp:
            err(f'Không tìm thấy người chơi ID "{target_uid}". Đối thủ cần dùng lệnh /card ít nhất 1 lần trước.'); return
        p_units = _player_battle_team(player, db)
        if not p_units:
            err("Bạn chưa trang bị Đội Hình Nghênh Chiến! Dùng /card equip <slot> #<id> trước."); return
        o_units = _player_battle_team(opp, db)
        if not o_units:
            err(f'Đối thủ "{opp.get("name","?")}" chưa trang bị đội hình, không thể PK.'); return
        win, rounds, p_dmg, o_dmg = _simulate_battle(p_units, o_units)
        reward = 20 if win else 5
        player["stardust"] = player.get("stardust",0)+reward
        save_player(userId, player)
        w,h = render_pk(name, p_units, opp.get("name","Đối Thủ"), o_units, rounds, win, out)
        txt = (f"⚔ PK thắng {opp.get('name','đối thủ')}! +{reward} Stardust." if win
               else f"⚔ PK thua trước {opp.get('name','đối thủ')}. +{reward} Stardust an ủi.")
        si(w,h,txt); return
    if sub=="sweep":
        cleared=player.get("tower_cleared",0)
        if cleared<=0:
            err("Bạn chưa vượt qua tầng nào để càn quét! Hãy /card climb trước."); return
        today=_dt.now().strftime("%Y-%m-%d")
        if player.get("last_sweep")==today:
            err("Bạn đã càn quét hôm nay rồi, quay lại vào ngày mai nhé!"); return
        reward=cleared*3
        player["stardust"]=player.get("stardust",0)+reward
        player["last_sweep"]=today
        save_player(userId,player)
        w,h=render_tower_main(player,userId,out)
        si(w,h,f"🧹 Càn quét thành công {cleared} tầng đã chinh phục! Nhận +{reward} Stardust."); return
    if sub=="shop":
        w,h=render_shop(player,userId,out); si(w,h); return
    if sub=="buy":
        if not rest: err("Cú pháp: /card buy #<mã> (Vd: /card buy #1)"); return
        tok=rest[0][1:] if rest[0].startswith("#") else rest[0]
        item=None
        if tok.isdigit():
            item=next((it for it in SHOP_ITEMS if it["id"]==int(tok)), None)
        if not item:
            item=next((it for it in SHOP_ITEMS if _name_to_id(it["name"])==_name_to_id(tok)), None)
        if not item: err("Không tìm thấy vật phẩm trong Cửa Hàng."); return
        now=_dt.now(); pk=_period_key(item, now)
        buys=player.setdefault("shop_buys",{})
        key=f"{item['id']}:{pk}"; used=buys.get(key,0)
        if item["limit"] and used>=item["limit"]:
            err(f"Đã đạt giới hạn mua vật phẩm này trong kỳ ({item['limit']} lượt)."); return
        if player.get("stardust",0)<item["cost"]:
            err(f"Không đủ Stardust! Cần {item['cost']}, hiện có {player.get('stardust',0)}."); return
        player["stardust"]-=item["cost"]; buys[key]=used+1
        kind,val=item["reward"]
        if kind=="dup":
            rarity=item.get("rarity")
            bank=player.setdefault("frag_bank",{}); bank[rarity]=bank.get(rarity,0)+val
            gained=f"+{val} Mảnh hạng {rarity}"
        elif kind=="dup_random":
            bank=player.setdefault("frag_bank",{}); r=random.choice(RARITY_ORDER)
            bank[r]=bank.get(r,0)+val
            gained=f"+{val} Mảnh hạng {r} (ngẫu nhiên)"
        elif kind=="gems":
            player["gems"]=player.get("gems",0)+val; gained=f"+{val} Kim Bài"
        elif kind=="exp":
            player["exp_bank"]=player.get("exp_bank",0)+val; gained=f"+{val} EXP"
        elif kind=="accessory":
            player["accessories"]=player.get("accessories",0)+val
            gained=f"+{val} Vòng Cổ Ngàn Năm (Tổng: {player['accessories']})"
        elif kind=="challenge":
            cdb=_load_card_db()
            premium_pool=[cid for cid,c in cdb.items() if c.get("rarity") in ("SSR","MYTHIC")]
            if premium_pool and random.random()<val:
                pick=random.choice(premium_pool); pc=cdb[pick]
                if pick in player["cards"]:
                    bank=player.setdefault("frag_bank",{})
                    bank[pc["rarity"]]=bank.get(pc["rarity"],0)+3
                    gained=f"🎉 Trúng {pc['name']} ({pc['rarity']}) nhưng đã có sẵn → hoá +3 Mảnh hạng {pc['rarity']}!"
                else:
                    player["cards"][pick]={"level":1,"tier":0,"skill_lv":1,"cmenh":0,"count":1}
                    gained=f"🎉🎉🎉 CHÚC MỪNG! Trúng thẳng {pc['name']} ({pc['rarity']})! Đã thêm vào Túi Đồ!"
            else:
                consolation=max(20, item["cost"]//3)
                player["stardust"]=player.get("stardust",0)+consolation
                gained=f"Trượt vận may lần này, nhận an ủi +{consolation} Stardust."
        else:
            gained="?"
        save_player(userId,player)
        w,h=render_shop(player,userId,out)
        si(w,h,f"🛍 Mua thành công {item['name']}! Nhận {gained}."); return
    if sub == "daily":
        today = _dt.now().strftime("%Y-%m-%d")
        last = player.get("last_daily", "")
        if last == today:
            from datetime import timedelta
            tomorrow = (_dt.now() + timedelta(days=1)).replace(hour=0,minute=0,second=0)
            diff = tomorrow - _dt.now()
            h, m = divmod(int(diff.total_seconds())//60, 60)
            err(f"Bạn đã nhận thưởng hôm nay rồi! Quay lại sau {h}h{m:02d}m."); return
        job = player.get("job", "thuong_nhan")
        JOB_BONUS = {
            "thuong_nhan":  {"gems": 30, "stardust": 50,  "label": "Thương Nhân"},
            "chien_binh":   {"gems": 20, "stardust": 80,  "label": "Chiến Binh"},
            "phap_su":      {"gems": 40, "stardust": 30,  "label": "Pháp Sư"},
            "hiep_si":      {"gems": 25, "stardust": 60,  "label": "Hiệp Sĩ"},
            "dau_su":       {"gems": 50, "stardust": 20,  "label": "Đấu Sĩ"},
        }
        bonus = JOB_BONUS.get(job, JOB_BONUS["thuong_nhan"])
        player["gems"] = player.get("gems", 0) + bonus["gems"]
        player["stardust"] = player.get("stardust", 0) + bonus["stardust"]
        player["last_daily"] = today
        player.setdefault("daily_streak", 0)
        if last == (_dt.now().replace(hour=0,minute=0,second=0,microsecond=0)
                    .__class__.fromordinal(_dt.now().toordinal()-1)).strftime("%Y-%m-%d"):
            player["daily_streak"] += 1
        else:
            player["daily_streak"] = 1
        streak = player["daily_streak"]
        save_player(userId, player)
        streak_bonus = f" (Streak x{streak}🔥 — giữ chuỗi hàng ngày!)" if streak > 1 else ""
        ok(f"🎁 NHẬN THƯỞNG HÀNG NGÀY{streak_bonus}\n"
           f"| 👤 Người chơi: {name}\n"
           f"| 💼 Nghề: {bonus['label']}\n"
           f"| 💎 +{bonus['gems']} Kim Bài\n"
           f"| ✨ +{bonus['stardust']} Stardust\n"
           f"| 💎 Tổng Kim Bài: {player['gems']}  |  ✨ Stardust: {player['stardust']}"); return
    if sub in ("kiemtien","kiem_tien","work","lamviec"):
        WORK_COOLDOWN_MIN = 20
        from datetime import timedelta
        last_iso = player.get("last_work")
        if last_iso:
            last_dt = _dt.fromisoformat(last_iso)
            elapsed = (_dt.now()-last_dt).total_seconds()/60
            if elapsed < WORK_COOLDOWN_MIN:
                remain = WORK_COOLDOWN_MIN - elapsed
                err(f"Bạn vừa kiếm tiền xong! Nghỉ tay {int(remain)+1} phút nữa hãy quay lại."); return
        job = player.get("job", "thuong_nhan")
        WORK_BONUS = {
            "thuong_nhan": (18,32), "chien_binh": (14,26), "phap_su": (10,20),
            "hiep_si": (15,28), "dau_su": (12,22),
        }
        lo,hi = WORK_BONUS.get(job, (12,25))
        earned = random.randint(lo,hi)
        player["stardust"] = player.get("stardust",0)+earned
        player["last_work"] = _dt.now().isoformat()
        save_player(userId, player)
        ok(f"💪 KIẾM TIỀN THÀNH CÔNG\n"
           f"| 👤 Người chơi: {name}\n"
           f"| ✨ +{earned} Stardust\n"
           f"| ✨ Tổng Stardust: {player['stardust']}\n"
           f"| ⏳ Có thể kiếm tiền lại sau {WORK_COOLDOWN_MIN} phút."); return
    if sub == "job":
        JOBS = {
            "1": ("thuong_nhan", "Thương Nhân", "+30 Kim Bài, +50 Stardust/ngày"),
            "2": ("chien_binh",  "Chiến Binh",  "+20 Kim Bài, +80 Stardust/ngày"),
            "3": ("phap_su",     "Pháp Sư",     "+40 Kim Bài, +30 Stardust/ngày"),
            "4": ("hiep_si",     "Hiệp Sĩ",     "+25 Kim Bài, +60 Stardust/ngày"),
            "5": ("dau_su",      "Đấu Sĩ",      "+50 Kim Bài, +20 Stardust/ngày"),
        }
        if not rest:
            lines = ["💼 CHỌN NGHỀ NGHIỆP (ảnh hưởng thưởng daily):"]
            for k, (jid, jname, jdesc) in JOBS.items():
                cur = " ◀ (hiện tại)" if player.get("job") == jid else ""
                lines.append(f"| {k}. {jname} — {jdesc}{cur}")
            lines.append("| Gõ: /card job <1-5> để chọn nghề")
            ok("\n".join(lines)); return
        choice = rest[0].strip()
        if choice not in JOBS: err("Chọn từ 1-5. Gõ /card job để xem danh sách."); return
        jid, jname, jdesc = JOBS[choice]
        player["job"] = jid; save_player(userId, player)
        ok(f"💼 Đã chọn nghề: {jname}\n| {jdesc}\n| Nhận thưởng mỗi ngày bằng /card daily"); return
    if sub in ("help","trogiup","?"):
        msg=(f"📜 VUA TRÒ CHƠI - CẨM NANG TOÀN TẬP\n"
             f"| 🧑 Người Chơi: {name} [TT_{str(userId)[-6:]}]\n"
             f"|{'—'*34}|\n"
             f"| 🔮 [1. CẦU NGUYỆN & GACHA]\n"
             f"| • /card banner : Xem Banner Gacha\n"
             f"| • /card gacha 1/10 : Triệu hồi x1/x10\n"
             f"|{'—'*34}|\n"
             f"| 🎒 [2. BỘ SƯU TẬP & TRẬN PHÁP 6 Ô]\n"
             f"| • /card bag [trang] : Túi thẻ & bộ sưu tập\n"
             f"| • /card info #id : Chi tiết thẻ\n"
             f"| • /card equip <slot 1-6> #id : Trang bị\n"
             f"| • /card unequip <slot 1-6> : Gỡ thẻ\n"
             f"|{'—'*34}|\n"
             f"| 📈 [3. BỒI DƯỠNG & ĐỘT PHÁ]\n"
             f"| • /card up #id [n] : Thăng Level (Max Lv.100)\n"
             f"| • /card breakcap #id : Đột phá Cảnh Giới (Tier 1-6)\n"
             f"| • /card upskill #id : Nâng Kỹ Năng (Lv.1-10)\n"
             f"| • /card break #id : Đột phá Cung Mệnh (C1-C6)\n"
             f"|{'—'*34}|\n"
             f"| ⚔ [4. CHIẾN ĐẤU & LEO THÁP PVE]\n"
             f"| • /card tower : Xem 200 tầng Thông Thiên Tháp\n"
             f"| • /card climb : Khiêu chiến tầng hiện tại\n"
             f"| • /card sweep : Càn quét nhận quà hàng ngày\n"
             f"| • /card pk <ID đối thủ> : Đấu PK người thật trên bàn đấu\n"
             f"|{'—'*34}|\n"
             f"| 🛒 [5. CỬA HÀNG STARDUST]\n"
             f"| • /card shop : Xem cửa hàng\n"
             f"| • /card buy #id : Mua vật phẩm\n"
             f"|{'—'*34}|\n"
             f"| 💡 Mẹo: dùng #1, #2... hoặc 1, 2... thay vì gõ tên dài!\n"
             f"| Hệ thống vẫn hỗ trợ 100% ID dài và tên nhân vật.\n"
             f"|{'—'*34}|\n"
             f"| 🎁 [6. DAILY & NGHỀ NGHIỆP]\n| • /card daily : Nhận thưởng hàng ngày (theo nghề)\n| • /card kiemtien : Kiếm tiền Stardust (hồi sau 20 phút)\n| • /card job : Xem & chọn nghề nghiệp\n|——————————————————————————————————|\n| 📁 Thêm thẻ: bỏ ảnh (.jpg/.png/.webp) vào thư mục card\n"
             f"| nằm cùng chỗ với yoyo.py (tự nhận diện tên thư mục).")
        self.replyMessageStyle(msg,data,threadId,type,color=MsgStyle.SUCCESS.value,title="CẨM NANG"); return
    if sub=="duel":
        action = rest[0].lower() if rest else ""
        if action in ("","help"):
            err("Cú pháp:\n"
                "/card duel start <ID đối thủ>\n"
                "/card duel draw\n"
                "/card duel set up <#tay bài>   (đặt ngửa - thế công)\n"
                "/card duel set down <#tay bài> (đặt úp - thế thủ)\n"
                "/card duel flip <zone 1-5>     (kích hoạt bài úp)\n"
                "/card duel tribute <zone 1-5>  (hiến tế)\n"
                "/card duel fusion <tên/#kết quả> <zone1> <zone2> [...]\n"
                "/card duel hand   (xem lại tay bài)\n"
                "/card duel show   (xem lại bàn đấu)"); return
        if action=="start":
            if not rest[1:]:
                err("Cú pháp: /card duel start <ID đối thủ>"); return
            opp_uid = rest[1]
            if opp_uid==str(userId):
                err("Bạn không thể tự đấu với chính mình!"); return
            all_players=_load_all()
            opp = all_players.get(opp_uid)
            if not opp:
                err(f'Không tìm thấy người chơi ID "{opp_uid}". Đối thủ cần dùng lệnh /card ít nhất 1 lần trước.'); return
            if len(player.get("cards",{})) < 2:
                err("Bạn cần sở hữu ít nhất 2 thẻ bài (qua /card gacha) mới đủ bài lập deck!"); return
            if len(opp.get("cards",{})) < 2:
                err(f'Đối thủ "{opp.get("name","?")}" chưa đủ thẻ bài để đấu.'); return
            duel = get_duel(userId, name, opp_uid, opp.get("name","Đối Thủ"), db)
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            si(w,h, f"⚔ BÀN ĐẤU ĐÃ SẴN SÀNG giữa {name} và {opp.get('name','Đối Thủ')}!\n"
                    f"Dùng /card duel draw để rút bài mở màn.")
            return
        duels = _load_duels()
        duel = None
        for d in duels.values():
            if d["p1"]["uid"]==str(userId) or d["p2"]["uid"]==str(userId):
                duel = d; break
        if duel is None:
            err("Bạn chưa có trận đấu nào. Dùng /card duel start <ID đối thủ> trước."); return
        if action=="draw":
            cid, error = duel_draw_card(duel, userId)
            if error: err(error); return
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            cname = db.get(cid,{}).get("name",cid)
            si(w,h, f"🎴 Bạn đã rút: {cname}"); return
        if action=="set":
            if len(rest)<3:
                err("Cú pháp: /card duel set up|down <#tay bài>"); return
            mode = rest[1].lower()
            if mode not in ("up","down"):
                err("Chỉ chấp nhận 'up' (ngửa) hoặc 'down' (úp)."); return
            token = " ".join(rest[2:])
            success, error = duel_set_card(duel, userId, token, mode)
            if not success: err(error); return
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            si(w,h, f"🃏 Đã đặt bài {'ngửa (thế công)' if mode=='up' else 'úp (thế thủ)'}."); return
        if action=="flip":
            if len(rest)<2 or not rest[1].isdigit():
                err("Cú pháp: /card duel flip <zone 1-5>"); return
            success, error = duel_activate_facedown(duel, userId, int(rest[1]))
            if not success: err(error); return
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            si(w,h, "✨ Đã kích hoạt (lật ngửa) bài úp!"); return
        if action=="tribute":
            if len(rest)<2 or not rest[1].isdigit():
                err("Cú pháp: /card duel tribute <zone 1-5>"); return
            success, error = duel_tribute_card(duel, userId, int(rest[1]))
            if not success: err(error); return
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            si(w,h, "💀 Đã hiến tế lá bài lên Graveyard."); return
        if action=="fusion":
            if len(rest)<3:
                err("Cú pháp: /card duel fusion <tên lá kết quả> <zone1> <zone2> [...]"); return
            result_token = rest[1]
            mat_tokens = rest[2:]
            success, error = duel_fusion(duel, userId, result_token, mat_tokens)
            if not success: err(error); return
            save_duel(duel)
            w,h = render_duel_field(duel, userId, out)
            si(w,h, "🌀 DUNG HỢP THÀNH CÔNG!"); return
        if action=="hand":
            key,_ = _duel_side_of(duel, userId)
            if key is None: err("Bạn không tham gia trận này."); return
            side = duel[key]
            if not side["hand"]:
                err("Tay bài của bạn đang trống."); return
            lines = [f"#{i+1}. {db.get(cid,{}).get('name',cid)} ({db.get(cid,{}).get('rarity','?')})"
                     for i,cid in enumerate(side["hand"])]
            ok("🖐 TAY BÀI CỦA BẠN:\n" + "\n".join(lines)); return
        if action=="show":
            w,h = render_duel_field(duel, userId, out)
            si(w,h, ""); return
        err(f'Không rõ hành động "{action}". Gõ /card duel help để xem cú pháp.'); return
    err(f'Không rõ lệnh "{sub}". Gõ /card help để xem hướng dẫn.')
DUEL_DATA_FILE = os.path.join(DATA_DIR, "duels.json")
DUEL_START_LP  = 4000
DUEL_MONSTER_SLOTS = 5
DUEL_SPELL_SLOTS   = 5
DUEL_ZONES_NORM = {
    "p1_deck": (0.08301, 0.75521, 0.19531, 0.85612),
    "p1_extra": (0.08301, 0.62826, 0.19531, 0.72917),
    "p1_grave": (0.80566, 0.62826, 0.91797, 0.72917),
    "p1_monster_1": (0.2002, 0.65104, 0.30762, 0.75846),
    "p1_monster_2": (0.3125, 0.65104, 0.41992, 0.75846),
    "p1_monster_3": (0.4248, 0.65104, 0.53223, 0.75846),
    "p1_monster_4": (0.53711, 0.65104, 0.64453, 0.75846),
    "p1_monster_5": (0.64941, 0.65104, 0.75684, 0.75846),
    "p1_spell_1": (0.2002, 0.51107, 0.30762, 0.61849),
    "p1_spell_2": (0.3125, 0.51107, 0.41992, 0.61849),
    "p1_spell_3": (0.4248, 0.51107, 0.53223, 0.61849),
    "p1_spell_4": (0.53711, 0.51107, 0.64453, 0.61849),
    "p1_spell_5": (0.64941, 0.51107, 0.75684, 0.61849),
    "p2_deck": (0.08301, 0.12695, 0.19531, 0.25065),
    "p2_extra": (0.08301, 0.28971, 0.19531, 0.41341),
    "p2_grave": (0.80566, 0.28971, 0.91797, 0.41341),
    "p2_monster_1": (0.2002, 0.12695, 0.30762, 0.25065),
    "p2_monster_2": (0.3125, 0.12695, 0.41992, 0.25065),
    "p2_monster_3": (0.4248, 0.12695, 0.53223, 0.25065),
    "p2_monster_4": (0.53711, 0.12695, 0.64453, 0.25065),
    "p2_monster_5": (0.64941, 0.12695, 0.75684, 0.25065),
    "p2_spell_1": (0.2002, 0.28971, 0.30762, 0.41341),
    "p2_spell_2": (0.3125, 0.28971, 0.41992, 0.41341),
    "p2_spell_3": (0.4248, 0.28971, 0.53223, 0.41341),
    "p2_spell_4": (0.53711, 0.28971, 0.64453, 0.41341),
    "p2_spell_5": (0.64941, 0.28971, 0.75684, 0.41341),
}
def _duel_bg_path():
    for p in (os.path.join("data","assets","duel_field_bg.png"),
              os.path.join(BASE_DIR,"data","assets","duel_field_bg.png")):
        if os.path.exists(p): return p
    return None
def _load_duels():
    ensure_dir(DATA_DIR)
    if not os.path.isfile(DUEL_DATA_FILE): return {}
    try:
        with open(DUEL_DATA_FILE,"r",encoding="utf-8") as f: return json.load(f)
    except Exception: return {}
def _save_duels(data):
    ensure_dir(DATA_DIR)
    with open(DUEL_DATA_FILE,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=2)
def _duel_id_for(uid1, uid2):
    a,b = sorted([str(uid1),str(uid2)])
    return f"{a}_vs_{b}"
def _new_duel_side(uid, name):
    return {
        "uid": uid, "name": name, "lp": DUEL_START_LP,
        "deck_pool": [],
        "hand": [],
        "monsters": [None]*DUEL_MONSTER_SLOTS,
        "spells":   [None]*DUEL_SPELL_SLOTS,
        "grave": [], "extra_used": [],
    }
def get_duel(uid1, name1, uid2, name2, db):
    duels = _load_duels()
    did = _duel_id_for(uid1, uid2)
    duel = duels.get(did)
    if duel is None:
        p1_all = get_player(uid1, name1)
        p2_all = get_player(uid2, name2)
        pool1 = list(p1_all.get("cards",{}).keys())
        pool2 = list(p2_all.get("cards",{}).keys())
        random.shuffle(pool1); random.shuffle(pool2)
        duel = {
            "id": did, "p1": _new_duel_side(uid1,name1), "p2": _new_duel_side(uid2,name2),
            "log": [],
        }
        duel["p1"]["deck_pool"] = pool1
        duel["p2"]["deck_pool"] = pool2
        duels[did] = duel
        _save_duels(duels)
    return duel
def save_duel(duel):
    duels = _load_duels()
    duels[duel["id"]] = duel
    _save_duels(duels)
def _duel_side_of(duel, uid):
    if duel["p1"]["uid"] == str(uid): return "p1","p2"
    if duel["p2"]["uid"] == str(uid): return "p2","p1"
    return None, None
def _duel_log(duel, text):
    duel["log"].append(text)
    duel["log"] = duel["log"][-20:]
def render_duel_field(duel, viewer_uid, out_path):
    bg_path = _duel_bg_path()
    if not bg_path:
        raise RuntimeError("Thiếu ảnh nền bàn đấu: data/assets/duel_field_bg.png")
    field = Image.open(bg_path).convert("RGBA")
    W,H = field.size
    db = _load_card_db()
    my_key, opp_key = _duel_side_of(duel, viewer_uid)
    if my_key is None:
        my_key, opp_key = "p1","p2"
    bottom = duel[my_key]
    top    = duel[opp_key]
    def zone_box(name):
        x0,y0,x1,y1 = DUEL_ZONES_NORM[name]
        return (int(x0*W), int(y0*H), int(x1*W), int(y1*H))
    def draw_card_in_zone(zone_name, cid, face_down=False, hide_completely=False):
        x0,y0,x1,y1 = zone_box(zone_name)
        w,h = x1-x0, y1-y0
        pad = max(2,int(w*0.06))
        cw,ch = w-pad*2, h-pad*2
        if cw<=0 or ch<=0: return
        if hide_completely:
            return
        card = db.get(cid)
        if not card:
            return
        cell = Image.new("RGBA",(cw,ch),(0,0,0,0))
        if face_down:
            cd = ImageDraw.Draw(cell)
            for row in range(ch):
                t=row/max(1,ch-1)
                rgb=_vlerp((40,30,70),(15,12,30),t)
                cd.line([(0,row),(cw,row)], fill=rgb)
            cd.rounded_rectangle([2,2,cw-3,ch-3], radius=6, outline=(140,110,200,200), width=2)
            _tc(cd, cw//2, ch//2-8, "YU-GI-OH!", _gf(max(8,cw//12),bold=True), (180,160,230,200))
        else:
            render_card_art(cell,0,0,cw,ch,card,is_owned=True)
            rm = RARITY_META.get(card["rarity"],RARITY_META["C"])
            ImageDraw.Draw(cell).rounded_rectangle([1,1,cw-2,ch-2], radius=6,
                outline=(*rm["glow"],220), width=2)
        field.alpha_composite(cell,(x0+pad,y0+pad))
    def draw_deck_count(zone_name, count):
        x0,y0,x1,y1 = zone_box(zone_name)
        d = ImageDraw.Draw(field)
        txt = str(count)
        f = _gf(max(14,int((x1-x0)*0.22)),bold=True)
        _tc_glow(d, field, (x0+x1)//2, y0+int((y1-y0)*0.72), txt, f,
                 (255,230,160,255), glow_color=(255,180,60), glow_alpha=150, blur=3)
    for i in range(DUEL_MONSTER_SLOTS):
        slot = bottom["monsters"][i]
        zn = f"p1_monster_{i+1}"
        if slot is None:
            draw_card_in_zone(zn, None, hide_completely=True)
        else:
            draw_card_in_zone(zn, slot["cid"], face_down=(slot["pos"]=="down_def" or slot["pos"]=="down_atk"))
    for i in range(DUEL_SPELL_SLOTS):
        slot = bottom["spells"][i]
        zn = f"p1_spell_{i+1}"
        if slot is None:
            draw_card_in_zone(zn, None, hide_completely=True)
        else:
            draw_card_in_zone(zn, slot["cid"], face_down=(slot["pos"]=="down"))
    for i in range(DUEL_MONSTER_SLOTS):
        slot = top["monsters"][i]
        zn = f"p2_monster_{i+1}"
        if slot is None:
            draw_card_in_zone(zn, None, hide_completely=True)
        else:
            draw_card_in_zone(zn, slot["cid"], face_down=(slot["pos"] in ("down_def","down_atk")))
    for i in range(DUEL_SPELL_SLOTS):
        slot = top["spells"][i]
        zn = f"p2_spell_{i+1}"
        if slot is None:
            draw_card_in_zone(zn, None, hide_completely=True)
        else:
            draw_card_in_zone(zn, slot["cid"], face_down=(slot["pos"]=="down"))
    draw_deck_count("p1_deck", len(bottom["deck_pool"]))
    draw_deck_count("p2_deck", len(top["deck_pool"]))
    draw_deck_count("p1_grave", len(bottom["grave"]))
    draw_deck_count("p2_grave", len(top["grave"]))
    draw_deck_count("p1_extra", len(bottom["extra_used"]))
    draw_deck_count("p2_extra", len(top["extra_used"]))
    d = ImageDraw.Draw(field)
    lp_f = _gf(int(W*0.045), bold=True)
    name_f = _gf(int(W*0.022), bold=False)
    _tc(d, W//2, int(H*0.005), f"{top['name']}", name_f, (230,210,255,255))
    _tc_glow(d, field, W//2, int(H*0.03), f"LP {top['lp']}", lp_f,
             (255,120,120,255) if top['lp']<=1000 else (255,235,180,255),
             glow_color=(255,80,80) if top['lp']<=1000 else (255,190,70), glow_alpha=160, blur=5)
    _tc(d, W//2, int(H*0.935), f"{bottom['name']}", name_f, (230,210,255,255))
    _tc_glow(d, field, W//2, int(H*0.955), f"LP {bottom['lp']}", lp_f,
             (255,120,120,255) if bottom['lp']<=1000 else (255,235,180,255),
             glow_color=(255,80,80) if bottom['lp']<=1000 else (255,190,70), glow_alpha=160, blur=5)
    hand_h = int(H*0.11)
    hand_y0 = H
    out_h = H+hand_h
    canvas = Image.new("RGBA",(W,out_h),(8,7,16,255))
    canvas.alpha_composite(field,(0,0))
    hd = ImageDraw.Draw(canvas)
    hd.rectangle([0,H,W,out_h], fill=(14,12,26,255))
    hd.line([(0,H),(W,H)], fill=(120,95,180,200), width=2)
    my_hand = bottom["hand"]
    hf = _gf(max(10,int(W*0.016)),bold=False)
    hd.text((14,H+6), f"TAY BÀI CỦA BẠN ({len(my_hand)} lá)", font=hf, fill=(200,190,230,230))
    if my_hand:
        card_w = min(int(W*0.09), (W-28)//max(1,len(my_hand)))
        card_h = int(card_w*1.4)
        cx = 14
        cy = H+30
        for idx, cid in enumerate(my_hand):
            card = db.get(cid)
            if not card: continue
            cell = Image.new("RGBA",(card_w,card_h),(0,0,0,0))
            render_card_art(cell,0,0,card_w,card_h,card,is_owned=True)
            rm = RARITY_META.get(card["rarity"],RARITY_META["C"])
            ImageDraw.Draw(cell).rounded_rectangle([1,1,card_w-2,card_h-2], radius=5,
                outline=(*rm["glow"],230), width=2)
            canvas.alpha_composite(cell,(cx,cy))
            idxf=_gf(max(8,int(card_w*0.16)),bold=True)
            _tc(hd, cx+card_w//2, cy-14, f"#{idx+1}", idxf, (255,220,120,255))
            cx += card_w+6
            if cx > W-card_w: break
    canvas.convert("RGB").save(out_path, quality=92)
    return W, out_h
def _find_in_hand(hand, token, db):
    token = token.strip()
    if token.startswith("#"): token = token[1:]
    if token.isdigit():
        idx = int(token)-1
        if 0<=idx<len(hand): return hand[idx]
        return None
    tl = token.lower()
    for cid in hand:
        card = db.get(cid)
        if card and (tl in card["name"].lower() or tl==cid.lower()):
            return cid
    return None
def duel_draw_card(duel, uid):
    key, _ = _duel_side_of(duel, uid)
    if key is None: return None, "Bạn không tham gia trận này."
    side = duel[key]
    if not side["deck_pool"]:
        return None, "Deck của bạn đã hết bài, không thể rút thêm!"
    cid = side["deck_pool"].pop(0)
    side["hand"].append(cid)
    db = _load_card_db()
    name = db.get(cid,{}).get("name",cid)
    _duel_log(duel, f"{side['name']} rút bài: {name}")
    return cid, None
def duel_set_card(duel, uid, token, mode):
    key, _ = _duel_side_of(duel, uid)
    if key is None: return False, "Bạn không tham gia trận này."
    side = duel[key]
    db = _load_card_db()
    cid = _find_in_hand(side["hand"], token, db)
    if not cid:
        return False, f'Không tìm thấy "{token}" trong tay bài của bạn. Dùng /duel hand để xem tay bài.'
    card = db[cid]
    is_monster = card.get("shape") not in (None,"spell","trap")
    zones = side["monsters"] if True else side["spells"]
    empty_idx = next((i for i,s in enumerate(side["monsters"]) if s is None), None)
    if empty_idx is None:
        return False, "Hàng Monster Zone của bạn đã đầy (5/5)!"
    pos = "up" if mode=="up" else "down_def"
    side["monsters"][empty_idx] = {"cid": cid, "pos": pos}
    side["hand"].remove(cid)
    _duel_log(duel, f"{side['name']} đặt {card['name']} ({'ngửa' if mode=='up' else 'úp'}) vào Monster Zone {empty_idx+1}")
    return True, None
def duel_activate_facedown(duel, uid, zone_idx):
    key, _ = _duel_side_of(duel, uid)
    if key is None: return False, "Bạn không tham gia trận này."
    side = duel[key]
    i = zone_idx-1
    if not (0<=i<DUEL_MONSTER_SLOTS):
        return False, f"Ô không hợp lệ, chọn từ 1-{DUEL_MONSTER_SLOTS}."
    slot = side["monsters"][i]
    if slot is None:
        return False, f"Ô {zone_idx} đang trống, không có gì để kích hoạt."
    if slot["pos"]=="up":
        return False, f"Ô {zone_idx} đã ngửa sẵn rồi."
    slot["pos"] = "up"
    db = _load_card_db()
    name = db.get(slot["cid"],{}).get("name", slot["cid"])
    _duel_log(duel, f"{side['name']} kích hoạt (lật ngửa) {name} tại Monster Zone {zone_idx}")
    return True, None
def duel_tribute_card(duel, uid, zone_idx):
    key, _ = _duel_side_of(duel, uid)
    if key is None: return False, "Bạn không tham gia trận này."
    side = duel[key]
    i = zone_idx-1
    if not (0<=i<DUEL_MONSTER_SLOTS):
        return False, f"Ô không hợp lệ, chọn từ 1-{DUEL_MONSTER_SLOTS}."
    slot = side["monsters"][i]
    if slot is None:
        return False, f"Ô {zone_idx} đang trống, không có gì để hiến tế."
    db = _load_card_db()
    name = db.get(slot["cid"],{}).get("name", slot["cid"])
    side["grave"].append(slot["cid"])
    side["monsters"][i] = None
    _duel_log(duel, f"{side['name']} hiến tế {name} (Monster Zone {zone_idx} → Graveyard)")
    return True, None
def duel_fusion(duel, uid, result_token, mat_tokens):
    key, _ = _duel_side_of(duel, uid)
    if key is None: return False, "Bạn không tham gia trận này."
    side = duel[key]
    db = _load_card_db()
    result_cid = _find_in_hand(side["hand"], result_token, db) or\
                 next((cid for cid in db if db[cid]["name"].lower()==result_token.lower()), None)
    if not result_cid or result_cid not in db:
        return False, f'Không tìm thấy lá dung hợp kết quả "{result_token}".'
    mat_slots = []
    for tok in mat_tokens:
        idx = None
        if tok.isdigit():
            idx = int(tok)-1
        if idx is None or not (0<=idx<DUEL_MONSTER_SLOTS) or side["monsters"][idx] is None:
            return False, f'Nguyên liệu "{tok}" phải là số ô Monster Zone (1-5) đang có bài trên field.'
        mat_slots.append(idx)
    if len(mat_slots) < 2:
        return False, "Dung hợp cần ít nhất 2 nguyên liệu trên field."
    empty_idx = next((i for i in range(DUEL_MONSTER_SLOTS) if side["monsters"][i] is None or i in mat_slots), None)
    mat_names = []
    for i in mat_slots:
        cid = side["monsters"][i]["cid"]
        mat_names.append(db.get(cid,{}).get("name",cid))
        side["grave"].append(cid)
        side["monsters"][i] = None
    target_idx = mat_slots[0]
    side["monsters"][target_idx] = {"cid": result_cid, "pos":"up"}
    side["extra_used"].append(result_cid)
    if result_cid in side["hand"]:
        side["hand"].remove(result_cid)
    rname = db[result_cid]["name"]
    _duel_log(duel, f"{side['name']} DUNG HỢP {' + '.join(mat_names)} → {rname}!")
    return True, None
dependencies = {
    "name":        "card",
    "permission":  0,
    "cooldown":    3,
    "description": "Game thẻ bài Vua Trò Chơi — gacha, sưu tầm, đội hình 6 slot, đột phá, leo tháp, cửa hàng.",
    "alias":       ["yoyo","the","duel"],
    "main":        cardCommand,
}