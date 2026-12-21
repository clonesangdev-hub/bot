from app.core.index import *
import json, os, sys, tempfile, math, random, time
DATA_DIR = "data/tutien"
_DIR = os.path.dirname(os.path.abspath(__file__))
try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    _PIL = True
except ImportError:
    _PIL = False
class CONFIG:
    W, H = 1080, 1920
    ASSETS_DIR   = os.path.join(_DIR, "assets")
    BG_DIR       = os.path.join(ASSETS_DIR, "background")
    FONT_DIR     = os.path.join(ASSETS_DIR, "fonts")
    FRAME_DIR    = os.path.join(ASSETS_DIR, "frame")
    ICON_DIR     = os.path.join(ASSETS_DIR, "icon")
    BG_DEFAULT   = os.path.join(BG_DIR, "default.png")
    BG_TOP    = (5,  3, 12)
    BG_BOT    = (13, 6, 24)
    BG_OVERLAY_A = 140
    BORDER_GOLD   = (210, 170, 40)
    BORDER_GOLD2  = (255, 215, 80)
    BORDER_GLOW   = (180, 130, 10)
    HEADER_COLOR  = (255, 215, 0)
    HEADER_GLOW   = (200, 130, 10)
    HEADER_SIZE   = 92
    AV_R          = 125
    AV_BORDER     = (0, 200, 255)
    AV_GLOW       = (0, 160, 240)
    AV_Y          = 300
    NAME_SIZE     = 70
    NAME_COLOR    = (255, 255, 255)
    NAME_GLOW     = (200, 200, 200)
    LABEL_SIZE    = 40
    LABEL_COLOR   = (220, 190, 100)
    VAL_SIZE      = 70
    VAL_SIZE_S    = 60
    BAR_W         = 420
    BAR_H         = 28
    BAR_R         = 14
    BAR_GAP       = 40
    BAR_NGO       = (40, 120, 255)
    BAR_PHU       = (255, 140, 30)
    BAR_BG        = (20, 15, 40)
    BAR_LABEL_SZ  = 36
    POT_LABEL_SZ  = 40
    POT_VAL_SZ    = 120
    POT_COLOR     = (255, 220, 40)
    POT_GLOW      = (200, 130, 0)
    FOOT_SZ       = 34
    FOOT_COLOR    = (120, 110, 80)
    PAD           = 40
    COL_LINHCAN        = (110, 255, 150)
    COL_LINHCAN_GLOW   = (30, 200, 90)
    COL_THECHAT        = (110, 170, 255)
    COL_THECHAT_GLOW   = (30, 100, 220)
    COL_HUYETMACH       = (90, 240, 255)
    COL_HUYETMACH_GLOW  = (20, 190, 220)
    COL_MENHCACH        = (90, 240, 255)
    COL_MENHCACH_GLOW   = (20, 190, 220)
    COL_LABEL_STRONG    = (255, 225, 140)
    COL_LABEL_GLOW      = (200, 150, 40)
_FONT_CACHE = {}
_SYSTEM_FONT_FALLBACKS = {
    "bold": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/NotoSans-Bold.ttf",
        "/system/fonts/DroidSans-Bold.ttf",
    ],
    "regular": [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf",
        "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/NotoSans-Regular.ttf",
        "/system/fonts/DroidSans.ttf",
    ],
}
_ANY_TTF_SCAN_DONE = False
_ANY_TTF_FOUND = None
def _scan_any_ttf():
    global _ANY_TTF_SCAN_DONE, _ANY_TTF_FOUND
    if _ANY_TTF_SCAN_DONE:
        return _ANY_TTF_FOUND
    _ANY_TTF_SCAN_DONE = True
    import glob
    roots = [
        "/usr/share/fonts", "/data/data/com.termux/files/usr/share/fonts",
        "/system/fonts", "/usr/local/share/fonts",
    ]
    for root in roots:
        if not os.path.isdir(root):
            continue
        for ext in ("*.ttf", "*.otf", "*.ttc"):
            hits = glob.glob(f"{root}/**/{ext}", recursive=True)
            if hits:
                _ANY_TTF_FOUND = hits[0]
                return _ANY_TTF_FOUND
    return None
def _font(name, size):
    key = (name, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    want_bold = ("bold" in name.lower()) if name else True
    candidates = [
        os.path.join(CONFIG.FONT_DIR, name) if name else None,
        os.path.join(_DIR, name) if name else None,
        os.path.join(_DIR, "fonts", name) if name else None,
    ]
    candidates.extend(_SYSTEM_FONT_FALLBACKS["bold" if want_bold else "regular"])
    any_ttf = _scan_any_ttf()
    if any_ttf:
        candidates.append(any_ttf)
    f = None
    for path in candidates:
        if not path:
            continue
        try:
            if os.path.exists(path):
                f = ImageFont.truetype(path, size)
                break
        except Exception:
            continue
    if f is None:
        try:
            f = ImageFont.load_default(size=size)
        except Exception:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
class Renderer:
    def __init__(self, img):
        self.img  = img
        self.draw = ImageDraw.Draw(img, "RGBA")
    def _tw(self, font, txt):
        if font is None: return len(txt) * 14
        try:
            bb = font.getbbox(txt)
            return bb[2] - bb[0]
        except:
            return len(txt) * 14
    def _th(self, font, txt):
        if font is None: return 20
        try:
            bb = font.getbbox(txt)
            return bb[3] - bb[1]
        except:
            return 20
    def fit_font(self, font_name, txt, max_w, start_size, min_size=34, step=2):
        size = start_size
        f = _font(font_name, size)
        while size > min_size and self._tw(f, txt) > max_w:
            size -= step
            f = _font(font_name, size)
        return f, size
    def _spaced_width(self, font, txt, spacing):
        if spacing <= 0:
            return self._tw(font, txt)
        w = sum(self._tw(font, ch) for ch in txt)
        return w + spacing * max(len(txt) - 1, 0)
    def _draw_spaced(self, draw_obj, ax, ay, txt, font, fill, spacing):
        if spacing <= 0:
            draw_obj.text((ax, ay), txt, font=font, fill=fill)
            return
        x = ax
        for ch in txt:
            draw_obj.text((x, ay), ch, font=font, fill=fill)
            x += self._tw(font, ch) + spacing
    def draw_glow_text(self, x, y, txt, font, color, glow_col,
                       radii=(34,20,10,4), alphas=(90,150,200,255),
                       cx=True, cy=False, letter_spacing=0):
        if not txt or font is None: return
        tw = self._spaced_width(font, txt, letter_spacing)
        th = self._th(font, txt)
        ax = x - tw//2 if cx else x
        ay = y - th//2 if cy else y
        for rad, a in zip(radii, alphas):
            gl = Image.new("RGBA", self.img.size, (0,0,0,0))
            gd = ImageDraw.Draw(gl)
            self._draw_spaced(gd, ax, ay, txt, font, (*glow_col[:3], a), letter_spacing)
            blurred = gl.filter(ImageFilter.GaussianBlur(rad))
            self.img.paste(
                Image.alpha_composite(Image.new("RGBA", self.img.size, (0,0,0,0)), blurred),
                (0,0), blurred
            )
        self.draw = ImageDraw.Draw(self.img, "RGBA")
        self._draw_spaced(self.draw, ax, ay, txt, font, color, letter_spacing)
    def draw_shadow_text(self, x, y, txt, font, color, cx=True, letter_spacing=0):
        if not txt or font is None: return
        tw = self._spaced_width(font, txt, letter_spacing)
        ax = x - tw//2 if cx else x
        self._draw_spaced(self.draw, ax+3, y+3, txt, font, (0,0,0,160), letter_spacing)
        self._draw_spaced(self.draw, ax, y, txt, font, color, letter_spacing)
    def draw_avatar_circle(self, cx, cy, r, avatar_path=None, fallback_text="?"):
        sh_off = 14
        gl_sh = Image.new("RGBA", self.img.size, (0,0,0,0))
        ImageDraw.Draw(gl_sh).ellipse(
            [cx-r+sh_off, cy-r+sh_off, cx+r+sh_off, cy+r+sh_off],
            fill=(0,0,0,150)
        )
        blurred_sh = gl_sh.filter(ImageFilter.GaussianBlur(18))
        self.img.paste(
            Image.alpha_composite(Image.new("RGBA",self.img.size,(0,0,0,0)), blurred_sh),
            (0,0), blurred_sh
        )
        for ri, a in [(r+30,30),(r+18,55),(r+8,90)]:
            gl = Image.new("RGBA", self.img.size, (0,0,0,0))
            ImageDraw.Draw(gl).ellipse(
                [cx-ri, cy-ri, cx+ri, cy+ri],
                fill=(*CONFIG.AV_GLOW, a)
            )
            self.img.paste(
                Image.alpha_composite(
                    Image.new("RGBA",self.img.size,(0,0,0,0)),
                    gl.filter(ImageFilter.GaussianBlur(20))
                ),
                (0,0),
                gl.filter(ImageFilter.GaussianBlur(20))
            )
        self.draw = ImageDraw.Draw(self.img,"RGBA")
        self.draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(10,8,22,255))
        got_avatar = False
        if avatar_path and os.path.exists(avatar_path):
            try:
                av = Image.open(avatar_path).convert("RGBA")
                av = av.resize((r*2, r*2), Image.LANCZOS)
                msk = Image.new("L",(r*2,r*2),0)
                ImageDraw.Draw(msk).ellipse([0,0,r*2,r*2],fill=255)
                self.img.paste(av,(cx-r,cy-r),msk)
                got_avatar = True
            except Exception as e:
                print(f"[CTT] không dán được avatar: {e}")
        if not got_avatar:
            ch = (fallback_text or "?").strip()[:1].upper() or "?"
            f_fb = _font("Rajdhani-Bold.ttf", int(r*1.1))
            self.draw_glow_text(cx, cy, ch, f_fb,
                                (230,240,255,255), CONFIG.AV_GLOW,
                                cx=True, cy=True)
            self.draw = ImageDraw.Draw(self.img,"RGBA")
        for wi, col, a in [(6,(0,200,255),200),(3,(0,240,255),255)]:
            gl2 = Image.new("RGBA",self.img.size,(0,0,0,0))
            ImageDraw.Draw(gl2).ellipse(
                [cx-r-wi, cy-r-wi, cx+r+wi, cy+r+wi],
                outline=(*col,a), width=wi
            )
            self.img.paste(
                Image.alpha_composite(
                    Image.new("RGBA",self.img.size,(0,0,0,0)),
                    gl2.filter(ImageFilter.GaussianBlur(8))
                ),(0,0),
                gl2.filter(ImageFilter.GaussianBlur(8))
            )
        self.draw = ImageDraw.Draw(self.img,"RGBA")
        self.draw.ellipse([cx-r-4,cy-r-4,cx+r+4,cy+r+4],
                          outline=(0,220,255,240),width=4)
    def draw_double_border(self):
        C = CONFIG
        p1, p2 = C.PAD, C.PAD+12
        W, H   = C.W, C.H
        for bw, a in [(8,30),(5,60),(3,100)]:
            gl = Image.new("RGBA",self.img.size,(0,0,0,0))
            try:
                ImageDraw.Draw(gl).rounded_rectangle(
                    [p1,p1,W-p1,H-p1], radius=20,
                    outline=(*C.BORDER_GLOW,a), width=bw)
            except:
                ImageDraw.Draw(gl).rectangle(
                    [p1,p1,W-p1,H-p1],
                    outline=(*C.BORDER_GLOW,a), width=bw)
            self.img.paste(
                Image.alpha_composite(
                    Image.new("RGBA",self.img.size,(0,0,0,0)),
                    gl.filter(ImageFilter.GaussianBlur(12))
                ),(0,0),
                gl.filter(ImageFilter.GaussianBlur(12))
            )
        self.draw = ImageDraw.Draw(self.img,"RGBA")
        try:
            self.draw.rounded_rectangle([p1,p1,W-p1,H-p1],radius=20,
                outline=(*C.BORDER_GOLD,255),width=4)
            self.draw.rounded_rectangle([p2,p2,W-p2,H-p2],radius=14,
                outline=(*C.BORDER_GOLD2,100),width=2)
        except:
            self.draw.rectangle([p1,p1,W-p1,H-p1],outline=(*C.BORDER_GOLD,255),width=4)
            self.draw.rectangle([p2,p2,W-p2,H-p2],outline=(*C.BORDER_GOLD2,100),width=2)
        self._corner_deco(p1+2, p1+2, 50, C.BORDER_GOLD2)
        self._corner_deco(W-p1-2, p1+2, 50, C.BORDER_GOLD2, flip_x=True)
        self._corner_deco(p1+2, H-p1-2, 50, C.BORDER_GOLD2, flip_y=True)
        self._corner_deco(W-p1-2, H-p1-2, 50, C.BORDER_GOLD2, flip_x=True, flip_y=True)
    def _corner_deco(self, x, y, sz, col, flip_x=False, flip_y=False):
        dx = sz if not flip_x else -sz
        dy = sz if not flip_y else -sz
        pts = [(x,y),(x+dx,y),(x,y+dy)]
        self.draw.polygon(pts, fill=(*col,60))
        self.draw.line([(x,y),(x+dx,y)], fill=(*col,200), width=3)
        self.draw.line([(x,y),(x,y+dy)], fill=(*col,200), width=3)
    def draw_progress_bar(self, x0, y0, x1, val, mx, bar_col, label, show_num=True):
        H = CONFIG.BAR_H
        R = CONFIG.BAR_R
        fb = _font("Rajdhani-Bold.ttf", CONFIG.BAR_LABEL_SZ)
        if show_num:
            txt = f"{label}: {val}/{mx}"
            tw = self._tw(fb, txt)
            self.draw_shadow_text((x0+x1)//2, y0-36, txt, fb,
                                  (220,200,120,255), cx=True)
        gl_sh = Image.new("RGBA",self.img.size,(0,0,0,0))
        try:
            ImageDraw.Draw(gl_sh).rounded_rectangle(
                [x0,y0+4,x1,y0+H+4],radius=R,fill=(0,0,0,140))
        except:
            ImageDraw.Draw(gl_sh).rectangle([x0,y0+4,x1,y0+H+4],fill=(0,0,0,140))
        blurred_sh = gl_sh.filter(ImageFilter.GaussianBlur(8))
        self.img.paste(
            Image.alpha_composite(Image.new("RGBA",self.img.size,(0,0,0,0)), blurred_sh),
            (0,0), blurred_sh
        )
        self.draw = ImageDraw.Draw(self.img,"RGBA")
        try:
            self.draw.rounded_rectangle([x0,y0,x1,y0+H],radius=R,
                fill=(*CONFIG.BAR_BG,230))
        except:
            self.draw.rectangle([x0,y0,x1,y0+H],fill=(*CONFIG.BAR_BG,230))
        fw = max(0, int((x1-x0-2) * min(val/max(mx,1), 1)))
        if fw > R*2:
            gl = Image.new("RGBA",self.img.size,(0,0,0,0))
            try:
                ImageDraw.Draw(gl).rounded_rectangle(
                    [x0+1,y0+1,x0+fw,y0+H-1],radius=R-1,
                    fill=(*bar_col,180))
            except:
                ImageDraw.Draw(gl).rectangle(
                    [x0+1,y0+1,x0+fw,y0+H-1],
                    fill=(*bar_col,180))
            self.img.paste(
                Image.alpha_composite(
                    Image.new("RGBA",self.img.size,(0,0,0,0)),
                    gl.filter(ImageFilter.GaussianBlur(6))
                ),(0,0),gl.filter(ImageFilter.GaussianBlur(6))
            )
            self.draw = ImageDraw.Draw(self.img,"RGBA")
            try:
                self.draw.rounded_rectangle(
                    [x0+1,y0+1,x0+fw,y0+H-1],radius=R-1,
                    fill=(*bar_col,230))
            except:
                self.draw.rectangle(
                    [x0+1,y0+1,x0+fw,y0+H-1],
                    fill=(*bar_col,230))
            self.draw.rectangle([x0+2,y0+2,x0+fw,y0+H//3],
                fill=(*bar_col[:3],60))
        try:
            self.draw.rounded_rectangle([x0,y0,x1,y0+H],radius=R,
                outline=(*CONFIG.BORDER_GOLD2,160),width=2)
        except:
            self.draw.rectangle([x0,y0,x1,y0+H],outline=(*CONFIG.BORDER_GOLD2,160),width=2)
    def draw_particle(self, seed=42):
        rng = random.Random(seed)
        W, H = CONFIG.W, CONFIG.H
        for _ in range(220):
            px = rng.randint(0, W)
            py = rng.randint(0, H)
            pr = rng.randint(1, 3)
            pa = rng.randint(40, 160)
            cols = [(255,215,0),(100,200,255),(180,100,255),(255,255,255)]
            pc = rng.choice(cols)
            self.draw.ellipse([px-pr,py-pr,px+pr,py+pr],fill=(*pc,pa))
def _cover_fit(bg, W, H):
    bw, bh = bg.size
    scale = max(W / bw, H / bh)
    nw, nh = max(1, int(bw * scale) + 1), max(1, int(bh * scale) + 1)
    bg = bg.resize((nw, nh), Image.LANCZOS)
    left = (nw - W) // 2
    top  = (nh - H) // 2
    return bg.crop((left, top, left + W, top + H))
def _draw_bg(img, bg_path=None):
    W, H = CONFIG.W, CONFIG.H
    path = bg_path if (bg_path and os.path.exists(bg_path)) else None
    if path is None and os.path.exists(CONFIG.BG_DEFAULT):
        path = CONFIG.BG_DEFAULT
    if path:
        try:
            bg = Image.open(path).convert("RGBA")
            bg = _cover_fit(bg, W, H)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, CONFIG.BG_OVERLAY_A))
            img.paste(Image.alpha_composite(bg, ov), (0, 0))
            return
        except Exception as e:
            print(f"[CTT] không đọc được background: {e}")
    draw = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / H
        r = int(CONFIG.BG_TOP[0] * (1 - t) + CONFIG.BG_BOT[0] * t)
        g = int(CONFIG.BG_TOP[1] * (1 - t) + CONFIG.BG_BOT[1] * t)
        b = int(CONFIG.BG_TOP[2] * (1 - t) + CONFIG.BG_BOT[2] * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))
class Card:
    def __init__(self, card_data, avatar_path=None, bg_path=None):
        self.d   = card_data
        self.av  = avatar_path
        self.bg  = bg_path
    def render(self, out_path):
        W, H = CONFIG.W, CONFIG.H
        img = Image.new("RGBA",(W,H),(0,0,0,255))
        _draw_bg(img, self.bg)
        r = Renderer(img)
        r.draw_double_border()
        cur_y = CONFIG.PAD + 20
        header_txt = "THIÊN PHÚ GIÁM ĐỊNH"
        header_spacing = 2
        header_max_w = W - 2*(CONFIG.PAD + 70) - header_spacing*(len(header_txt)-1)
        fH, _ = r.fit_font("Orbitron-ExtraBold.ttf", header_txt,
                           header_max_w, CONFIG.HEADER_SIZE, min_size=48)
        r.draw_glow_text(W//2, cur_y, header_txt, fH,
                         CONFIG.HEADER_COLOR, CONFIG.HEADER_GLOW,
                         cx=True, letter_spacing=header_spacing)
        cur_y += r._th(fH,"X") + 30
        r.draw.line([(CONFIG.PAD+60,cur_y),(W-CONFIG.PAD-60,cur_y)],
                    fill=(*CONFIG.BORDER_GOLD,120),width=2)
        cur_y += 18
        cxm = W//2
        for dx in [-16,0,16]:
            r.draw.ellipse([cxm+dx-4,cur_y-4,cxm+dx+4,cur_y+4],
                          fill=(*CONFIG.BORDER_GOLD2,160))
        cur_y += 16
        name = (self.d.get("name") or "Đạo Hữu").upper()
        av_cy = cur_y + CONFIG.AV_R + 10
        r.draw_avatar_circle(W//2, av_cy, CONFIG.AV_R, self.av,
                             fallback_text=name)
        cur_y = av_cy + CONFIG.AV_R + 32
        name_spacing = 1
        name_max_w = W - 2*(CONFIG.PAD + 60) - name_spacing*(len(name)-1)
        fN, _ = r.fit_font("Rajdhani-Bold.ttf", name, name_max_w,
                           CONFIG.NAME_SIZE, min_size=40)
        r.draw_glow_text(W//2, cur_y, name, fN,
                         CONFIG.NAME_COLOR, CONFIG.NAME_GLOW,
                         cx=True, letter_spacing=name_spacing)
        cur_y += r._th(fN,"X") + 22
        r.draw.line([(CONFIG.PAD+80,cur_y),(W-CONFIG.PAD-80,cur_y)],
                    fill=(*CONFIG.BORDER_GOLD,60),width=1)
        cur_y += 20
        fLb  = _font("Rajdhani-Bold.ttf", CONFIG.LABEL_SIZE)
        fVal = _font("Rajdhani-Bold.ttf", CONFIG.VAL_SIZE)
        fVs  = _font("Rajdhani-Bold.ttf", CONFIG.VAL_SIZE_S)
        attrs = [
            ("LINH CĂN",   self.d.get("linh_can",""),   self.d.get("pham_cap",""),
                CONFIG.COL_LINHCAN, CONFIG.COL_LINHCAN_GLOW),
            ("THỂ CHẤT",   self.d.get("the_chat",""),    "",
                CONFIG.COL_THECHAT, CONFIG.COL_THECHAT_GLOW),
            ("HUYẾT MẠCH", self.d.get("huyet_mach",""), "",
                CONFIG.COL_HUYETMACH, CONFIG.COL_HUYETMACH_GLOW),
            ("MỆNH CÁCH",  self.d.get("menh_cach",""),  "",
                CONFIG.COL_MENHCACH, CONFIG.COL_MENHCACH_GLOW),
        ]
        for idx, (lbl, val, sub, vcol, vglow) in enumerate(attrs):
            if not val: continue
            lb_txt = f"-- {lbl} --"
            r.draw_shadow_text(W//2, cur_y, lb_txt, fLb,
                               (*CONFIG.LABEL_COLOR,220), cx=True, letter_spacing=1)
            cur_y += r._th(fLb,"X") + 22
            use_f = fVs if len(val) > 20 else fVal
            r.draw_glow_text(W//2, cur_y, val, use_f,
                             (*vcol,255), vglow, cx=True)
            cur_y += r._th(use_f,"X") + 6
            if sub:
                cur_y += 10
                r.draw_shadow_text(W//2, cur_y, "-- PHẨM CẤP --", fLb,
                                   (*CONFIG.LABEL_COLOR,220), cx=True, letter_spacing=1)
                cur_y += r._th(fLb,"X") + 20
                fSub = _font("Rajdhani-Bold.ttf", CONFIG.VAL_SIZE_S+6)
                r.draw_glow_text(W//2, cur_y, sub, fSub,
                                 (*CONFIG.COL_LABEL_STRONG,255), CONFIG.COL_LABEL_GLOW,
                                 cx=True)
                cur_y += r._th(fSub,"X") + 6
            cur_y += 60
        ngo = int(self.d.get("ngo_tinh", 0))
        phu = int(self.d.get("phuc_duyen", 0))
        bar_y    = cur_y + 60
        bw       = CONFIG.BAR_W
        bg       = CONFIG.BAR_GAP
        left_x0  = CONFIG.PAD + 60
        left_x1  = left_x0 + bw
        right_x0 = left_x1 + bg
        right_x1 = right_x0 + bw
        r.draw_progress_bar(left_x0, bar_y, left_x1, ngo, 100,
                            CONFIG.BAR_NGO, "Ngộ Tính")
        r.draw_progress_bar(right_x0, bar_y, right_x1, phu, 1000,
                            CONFIG.BAR_PHU, "Phúc Duyên")
        cur_y = bar_y + CONFIG.BAR_H + 60
        canh_gioi = self.d.get("canh_gioi","")
        if canh_gioi:
            hq_y = H - 230
            gl_hq = Image.new("RGBA",(W,H),(0,0,0,0))
            ImageDraw.Draw(gl_hq).ellipse(
                [W//2-300,hq_y-80,W//2+300,hq_y+80],
                fill=(200,130,0,30)
            )
            img.paste(
                Image.alpha_composite(Image.new("RGBA",(W,H),(0,0,0,0)),
                    gl_hq.filter(ImageFilter.GaussianBlur(50))),
                (0,0), gl_hq.filter(ImageFilter.GaussianBlur(50))
            )
            r.draw = ImageDraw.Draw(img,"RGBA")
            fPL = _font("Rajdhani-Bold.ttf", CONFIG.POT_LABEL_SZ)
            r.draw_shadow_text(W//2, H-310, "--- CẢNH GIỚI TIỀM NĂNG ---",
                               fPL, (*CONFIG.LABEL_COLOR,200), cx=True)
            cg_txt = canh_gioi.upper()
            cg_spacing = 2
            cg_max_w = W - 2*(CONFIG.PAD + 50) - cg_spacing*(len(cg_txt)-1)
            fPV, _ = r.fit_font("Orbitron-ExtraBold.ttf", cg_txt, cg_max_w,
                                CONFIG.POT_VAL_SZ, min_size=56)
            r.draw_glow_text(W//2, H-260, cg_txt, fPV,
                             CONFIG.POT_COLOR, CONFIG.POT_GLOW,
                             radii=(40,24,10), alphas=(110,170,230),
                             cx=True, letter_spacing=cg_spacing)
        fFt = _font("Rajdhani-Bold.ttf", CONFIG.FOOT_SZ)
        foot = "Thiên Đạo Thư Viện  •  Giám định bởi Bot"
        r.draw_shadow_text(W//2, H - CONFIG.PAD - 42, foot,
                           fFt, (*CONFIG.FOOT_COLOR,180), cx=True)
        img.convert("RGB").save(out_path, quality=95)
        return W, H
DATA_DIR = "data/tutien"
_REALMS = [
    (0,"Phàm Nhân"),(1,"Ngưng Huyết"),(2,"Đoạn Cốt"),(3,"Ma Đan"),
    (4,"Ma Anh"),(5,"Hóa Ma"),(6,"Luyện Hư"),(7,"Hợp Ma"),(8,"Ma Tướng"),
    (9,"Thiên Ma"),(10,"Ma Tiên"),(11,"Chân Ma"),(12,"Thiên Ma Vương"),
    (13,"Huyền Ma"),(14,"Ma Quân"),(15,"Ma Vương"),(16,"Ma Hoàng"),
    (17,"Ma Đế"),(18,"Huyết Đế"),(19,"Chuẩn Ma Thần"),
    (20,"Chân Ma Thần"),(21,"Thiên Ma Thần"),(22,"Ma Thần Vương"),
    (23,"Ma Thần Hoàng"),(24,"Ma Thần Đế"),(25,"Vĩnh Hằng Ma Thần"),
    (26,"Vĩnh Hằng Ma Chủ"),(27,"Hỗn Độn Ma"),(28,"Hỗn Độn Ma Thần"),
    (29,"Hỗn Độn Ma Chủ"),(30,"Diệt Thế Ma Thần"),(31,"Hỗn Độn Ma Đế"),
    (32,"Hư Vô Ma Cảnh"),(33,"Hư Vô Ma Thần"),(34,"Hư Vô Ma Chủ"),
    (35,"Hồng Mông Ma Cảnh"),(36,"Hồng Mông Ma Thần"),(37,"Hồng Mông Ma Chủ"),
    (38,"Bất Hủ Ma Cảnh"),(39,"Bất Hủ Ma Thần"),(40,"Bất Hủ Ma Tôn"),
    (41,"Sáng Thế Ma Tôn"),(42,"Sáng Thế Ma Tổ"),(43,"Sáng Thế Ma Chủ"),
    (44,"Hủy Diệt Chi Chủ"),(45,"Cửu U Đại Đạo Chủ"),(46,"Tiên Đế"),
]
_POTENTIAL = {
    "lc_pham":"Thiên Ma","lc_thien":"Ma Thần Vương",
    "lc_hoa":"Ma Hoàng","lc_thuy":"Ma Tiên","lc_di":"Hỗn Độn Ma Thần",
    "lc_songhe":"Vĩnh Hằng Ma Thần","lc_thanh":"Hỗn Độn Ma Chủ",
    "lc_hondon":"Tiên Đế",
}
_LC = {
    "lc_pham":("Ngũ Hành Tạp Linh Căn","Phàm Phẩm"),
    "lc_thien":("Thiên Linh Căn","Hạ Phẩm"),
    "lc_hoa":("Hỏa Linh Căn","Hạ Phẩm"),
    "lc_thuy":("Thủy Linh Căn","Hạ Phẩm"),
    "lc_di":("Dị Linh Căn","Trung Phẩm"),
    "lc_songhe":("Song Hệ Linh Căn","Trung Phẩm"),
    "lc_thanh":("Thánh Linh Căn","Thượng Phẩm"),
    "lc_hondon":("Hỗn Độn Linh Căn","Cực Phẩm"),
}
_TC = {
    "tc_pham":("Phàm Thể","Phàm Phẩm"),
    "tc_cuong":("Cường Kiện Thể","Hạ Phẩm"),
    "tc_ba":("Bá Thể","Trung Phẩm"),
    "tc_thanh":("Thánh Thể","Thượng Phẩm"),
    "tc_kim":("Kim Cang Thể","Trung Phẩm"),
    "tc_phong":("Phong Linh Thể","Trung Phẩm"),
    "tc_bathe":("Thượng Thiên Bá Thể","Cực Phẩm"),
    "tc_am_han":("Âm Hàn Thể","Thượng Phẩm"),
    "tc_hao_nhien":("Hạo Nhiên Thể","Thượng Phẩm"),
    "tc_thuongthien":("Thương Thiên Bá Thể","Thần Phẩm"),
    "tc_thaithuong":("Thái Thượng Di Thể","Thần Phẩm"),
}
_MC = {
    "lc_songhe":"Xuyên Không Giả","lc_hondon":"Hỗn Độn Thiên Mệnh",
    "lc_thanh":"Thánh Đạo Thiên Mệnh","lc_di":"Biến Dị Mệnh Cách",
    "tc_thuongthien":"Nghịch Thiên Cải Mệnh","tc_thaithuong":"Thái Thượng Di Mệnh",
    "tc_bathe":"Thượng Thiên Mệnh Cách","tc_am_han":"Băng Huyết Mệnh Cách",
    "tc_hao_nhien":"Hạo Nhiên Mệnh Cách",
}
def _load_p(uid):
    try:
        with open(f"{DATA_DIR}/player_{uid}.json",encoding="utf-8") as f:
            return json.load(f)
    except: return None
def _realm_name(rid,tang=1):
    n = next((r[1] for r in _REALMS if r[0]==rid),"Phàm Nhân")
    return n if rid==0 else f"{n} - Tầng {tang}"
def _ngo_phu(p):
    rid = p.get("realm",0)
    n   = 20 + rid*3 + len(p.get("cong_phap_hoc",[]))*2
    pd  = 5 + rid
    return min(100,n), min(1000,pd)
def _fetch_av(bot, uid):
    import urllib.request
    url = None
    for fn_name in ("getAvatarUrl", "fetchAvatarUrl", "get_avatar_url"):
        fn = getattr(bot, fn_name, None)
        if callable(fn):
            try:
                res = fn(uid)
                if isinstance(res, str) and res.startswith("http"):
                    url = res
                    break
            except Exception as e:
                print(f"[CTT] {fn_name} lỗi: {e}")
    if not url:
        for fn_name in ("fetchUserInfo", "fetchAccountInfo", "getUserInfo",
                        "fetchProfile", "getProfile"):
            fn = getattr(bot, fn_name, None)
            if callable(fn):
                try:
                    info = fn(uid)
                except Exception as e:
                    print(f"[CTT] {fn_name} lỗi: {e}")
                    continue
                candidates = [info]
                if isinstance(info, dict):
                    candidates.append(info.get("changed_profiles", {}).get(str(uid), {})
                                       if info.get("changed_profiles") else {})
                    candidates.append(info.get(str(uid), {}))
                for c in candidates:
                    if not c: continue
                    for key in ("avatar", "avatar_url", "avatarUrl", "photoUrl", "avt"):
                        try:
                            v = c.get(key) if isinstance(c, dict) else getattr(c, key, None)
                        except Exception:
                            v = None
                        if isinstance(v, str) and v.startswith("http"):
                            url = v
                            break
                    if url: break
                if url: break
    if not url:
        print(f"[CTT] không tìm được avatar cho uid={uid} (không có hàm/field phù hợp)")
        return None
    try:
        tmp = tempfile.mktemp(suffix=".jpg")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp, open(tmp, "wb") as f:
            f.write(resp.read())
        return tmp
    except Exception as e:
        print(f"[CTT] tải avatar thất bại: {e}")
        return None
def _cc(bot):
    pfx = getattr(bot,"prefix","/") or "/"
    cmd = getattr(bot,"rawCommand",None) or getattr(bot,"commandName",None) or "ctt"
    return f"{pfx}{cmd}"
def cttCommand(bot, message, data, userId, threadId, type):
    uid      = str(userId)
    mentions = getattr(data,"mentions",None) or []
    tuid     = str(mentions[0]) if mentions else uid
    p = _load_p(tuid)
    if not p:
        txt = ("  Đạo hữu đó chưa bắt đầu tu tiên!" if mentions
               else f"  Chưa bắt đầu! Dùng {_cc(bot)} start.")
        bot.replyMessageStyle(txt, data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    rid   = p.get("realm",0)
    tang  = p.get("tang",1)
    lc_id = p.get("linh_can_id","")
    tc_id = p.get("the_chat_id","")
    lc_name, lc_rar = _LC.get(lc_id,("Chưa Khai Mở",""))
    tc_name, tc_rar = _TC.get(tc_id,("Chưa Khai Mở",""))
    hm      = p.get("huyet_mach_label") or p.get("huyet_mach_name") or "Huyết Mạch Phàm Nhân"
    mc_list = []
    if lc_id in _MC: mc_list.append(_MC[lc_id])
    if tc_id in _MC: mc_list.append(_MC[tc_id])
    for ex in p.get("menh_cach_extra",[]): mc_list.append(ex)
    mc = "  ·  ".join(mc_list) if mc_list else "Vô Danh Mệnh Cách"
    ngo, phu = _ngo_phu(p)
    pot      = _POTENTIAL.get(lc_id,"Tiên Đế")
    realm_txt= _realm_name(rid,tang)
    stones_lo= p.get("stones_lo",0)
    card_data = {
        "name":      (p.get("name") or "Đạo Hữu")[:22],
        "linh_can":  lc_name,
        "pham_cap":  lc_rar,
        "the_chat":  tc_name,
        "huyet_mach":hm,
        "menh_cach": mc,
        "ngo_tinh":  ngo,
        "phuc_duyen":phu,
        "canh_gioi": pot,
        "linh_thach":stones_lo,
    }
    caption = (
        f"📜 [THIÊN ĐẠO GIÁM ĐỊNH]\n"
        f"👤 : {p.get('name','Đạo hữu')}\n"
        f"🪷 Linh căn: {lc_name}\n"
        f"⭐ Phẩm cấp: {lc_rar}\n"
        f"🩸 Huyết mạch: {hm}\n"
        f"💠 Thể chất: {tc_name}\n"
        f"🔮 Mệnh cách: {mc}\n"
        f"📖 Cảnh giới: {realm_txt}\n"
        f"💰 Linh thạch: ***** LT\n"
        f"📊 Ngộ tính: {ngo}/100\n"
        f"🍀 Phúc duyên: {phu}/1000"
    )
    if not _PIL:
        bot.replyMessageStyle(caption, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        return
    bg_path = next((os.path.join(_DIR,n) for n in
                    ["ctt_bg.jpg","ctt_bg.png","xianxia_bg.jpg","xianxia_bg.png"]
                    if os.path.exists(os.path.join(_DIR,n))), None)
    av_path = None
    try: av_path = _fetch_av(bot,tuid)
    except: pass
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    try:
        card = Card(card_data, avatar_path=av_path, bg_path=bg_path)
        W, H = card.render(tmp)
        res  = bot._uploadImage(tmp,threadId,type)
        url  = (res.get("normalUrl") or res.get("hdUrl")) if isinstance(res,dict) else\
               (res if isinstance(res,str) and res.startswith("http") else None)
        if url:
            bot.sendRemoteImage(url,threadId,type,width=W,height=H,
                                message=Message(text=caption),ttl=0)
            return
    except Exception as e:
        print(f"[CTT] render: {e}")
    finally:
        try: os.remove(tmp)
        except: pass
        if av_path:
            try: os.remove(av_path)
            except: pass
    bot.replyMessageStyle(caption, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "ctt",
    "permission":  0,
    "cooldown":    5,
    "description": "Thiên Phú Giám Định — xem thẻ thiên phú cá nhân",
    "alias":       ["giamdinh","gd"],
    "main":        cttCommand,
}