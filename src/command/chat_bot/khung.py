import os
import random
import time
import requests
import textwrap
import colorsys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from app.core.index import *
from app.core.compat import *
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_FONT_CACHE = {}
def _find_font(filename, max_up=6):
    candidates = [os.path.join('data', 'assets', 'fonts', filename), os.path.join('fonts', filename), os.path.join('assets', 'fonts', filename), os.path.join('assets', 'font', 'Sarabun', filename)]
    for c in candidates:
        if os.path.exists(c):
            return c
    d = _BASE_DIR
    for _ in range(max_up):
        for c in ('data/assets/fonts', 'fonts', 'assets/fonts', 'assets/font/Sarabun'):
            p = os.path.join(d, c, filename)
            if os.path.exists(p):
                return p
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/data/data/com.termux/files/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p):
            return p
    return None
def _get_font_cached(filename, size):
    key = (filename, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    path = _find_font(filename)
    if not path and 'Sarabun' in filename:
        old = os.path.join('assets', 'font', 'Sarabun', os.path.basename(filename))
        if os.path.exists(old):
            path = old
    try:
        if path:
            f = ImageFont.truetype(path, size)
        else:
            try:
                f = ImageFont.load_default(size=size)
            except TypeError:
                f = ImageFont.load_default()
    except Exception:
        try:
            f = ImageFont.load_default(size=size)
        except TypeError:
            f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f
def download_avatar(url, path):
    try:
        r = requests.get(url, timeout=10)
        with open(path, 'wb') as f:
            f.write(r.content)
        return True
    except Exception:
        return False
def get_uid(this, data, userId):
    uids = extractUids(data) or []
    if uids:
        return uids[0]
    quote = getattr(data, 'quote', None)
    if quote:
        ownerId = getattr(quote, 'ownerId', None)
        if ownerId:
            return str(ownerId)
    return userId
def random_color_pastel():
    h = random.random()
    s = random.uniform(0.2, 0.4)
    v = random.uniform(0.95, 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))
def random_color_bright():
    h = random.random()
    s = random.uniform(0.6, 0.9)
    v = random.uniform(0.9, 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))
def generate_background(w, h):
    c1 = random_color_pastel()
    c2 = random_color_pastel()
    img = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=(int(c1[0] * (1 - t) + c2[0] * t), int(c1[1] * (1 - t) + c2[1] * t), int(c1[2] * (1 - t) + c2[2] * t)))
    img = img.convert('RGBA')
    layer = Image.new('RGBA', (w, h))
    dl = ImageDraw.Draw(layer)
    for _ in range(8):
        rad = random.randint(150, 400)
        x = random.randint(-rad // 2, w)
        y = random.randint(-rad // 2, h)
        c = random_color_bright() + (random.randint(40, 90),)
        dl.ellipse((x, y, x + rad, y + rad), fill=c)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(80)))
    return img
def generate_percent_and_caption_khung(this):
    percent = random.randint(1, 150)
    if percent <= 20:
        caption = this.t('Bình thường, không có gì đáng lo')
    elif percent <= 50:
        caption = this.t('Hơi ngáo một chút')
    elif percent <= 80:
        caption = this.t('Có gì đó không ổn với cái đầu bạn!')
    elif percent <= 100:
        caption = this.t('{percent}% cái này ngu thật đấy!').format(percent=percent)
    else:
        caption = this.t('Ngu không thuốc chữa!')
    return (percent, caption)
def _get_font(name, size):
    for cand in (name, 'BeVietnamPro-Bold.ttf', 'BeVietnamPro-ExtraBold.ttf'):
        f = _get_font_cached(cand, size)
        if f is not None:
            if _find_font(cand) or 'Sarabun' in name:
                return f
    return _get_font_cached(name, size)
def handle_khung(this, message, data, userId, threadId, type):
    try:
        target_uid = get_uid(this, data, userId)
        profile = {}
        try:
            info = this.fetchUserInfo(target_uid)
            if info is not None:
                if hasattr(info, 'changed_profiles'):
                    cp = getattr(info, 'changed_profiles', {}) or {}
                    profile = cp.get(str(target_uid), {}) or {}
                    if not isinstance(profile, dict):
                        try:
                            profile = {'displayName': getattr(profile, 'displayName', None), 'zaloName': getattr(profile, 'zaloName', None), 'avatar': getattr(profile, 'avatar', None)}
                        except Exception:
                            profile = {}
                elif isinstance(info, dict):
                    profile = info.get(str(target_uid), {}) or {}
        except Exception:
            profile = {}
        if not isinstance(profile, dict):
            profile = {}
        name = profile.get('displayName') or profile.get('zaloName') or profile.get('name') or 'Người dùng'
        avatar_info = this.getAvatar(target_uid)
        avatar_url = None
        if isinstance(avatar_info, dict):
            avatar_url = avatar_info.get('bk_full_avatar') or avatar_info.get('avatar') or avatar_info.get('thumbSrc') or (profile.get('avatar') if isinstance(profile, dict) else None)
        timestamp = int(time.time() * 1000)
        cache_dir = os.path.join(os.getcwd(), 'assets', 'cache')
        os.makedirs(cache_dir, exist_ok=True)
        avt_path = os.path.join(cache_dir, f'avt_khung_{timestamp}.jpg')
        if avatar_url:
            download_avatar(avatar_url, avt_path)
        percent, caption = generate_percent_and_caption_khung(this)
        canvas_w, canvas_h = (512, 512)
        canvas = generate_background(canvas_w, canvas_h)
        glass = Image.new('RGBA', (canvas_w, canvas_h), (255, 255, 255, 0))
        glass_draw = ImageDraw.Draw(glass)
        box_margin = 20
        glass_draw.rounded_rectangle((box_margin, box_margin, canvas_w - box_margin, canvas_h - box_margin), 35, fill=(255, 255, 255, 140), outline=(255, 255, 255, 200), width=3)
        canvas.alpha_composite(glass)
        draw = ImageDraw.Draw(canvas)
        font_title = _get_font('Sarabun-Bold.ttf', 34)
        font_percent = _get_font('Sarabun-ExtraBold.ttf', 65)
        font_caption = _get_font('Sarabun-Regular.ttf', 26)
        if os.path.exists(avt_path):
            try:
                avt = Image.open(avt_path).convert('RGBA')
                avt = avt.resize((180, 180))
                mask = Image.new('L', (180, 180), 0)
                mask_draw = ImageDraw.Draw(mask)
                mask_draw.ellipse((0, 0, 180, 180), fill=255)
                avt.putalpha(mask)
                border_size = 190
                border_img = Image.new('RGBA', (border_size, border_size), (0, 0, 0, 0))
                b_draw = ImageDraw.Draw(border_img)
                b_draw.ellipse((0, 0, border_size, border_size), fill=(255, 255, 255, 200))
                canvas.paste(border_img, (161, 25), border_img)
                canvas.paste(avt, (166, 30), avt)
            except Exception:
                pass
        def draw_text_centered(y, text, font_obj, fill_color):
            bbox = draw.textbbox((0, 0), text, font=font_obj)
            w = bbox[2] - bbox[0]
            x = (canvas_w - w) / 2
            draw.text((x, y), text, fill=fill_color, font=font_obj)
        display_name = name if len(name) < 18 else name[:15] + '...'
        draw_text_centered(220, f'{display_name}', font_title, (40, 45, 55))
        if percent <= 50:
            percent_color = (40, 180, 80)
        elif percent <= 80:
            percent_color = (255, 165, 0)
        else:
            percent_color = (230, 60, 60)
        draw_text_centered(265, f'{percent}%', font_percent, percent_color)
        wrapped_caption = textwrap.wrap(caption, width=28)
        y_text = 350
        for line in wrapped_caption:
            draw_text_centered(y_text, line, font_caption, (60, 65, 75))
            y_text += 35
        corner_radius = 45
        mask = Image.new('L', (canvas_w, canvas_h), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, canvas_w, canvas_h), corner_radius, fill=255)
        canvas.putalpha(mask)
        out_path = os.path.join(cache_dir, f'out_khung_{timestamp}.webp')
        canvas.save(out_path, 'WEBP', quality=90)
        sticker_url = None
        try:
            upload_res = this._uploadImage(out_path, threadId, type)
            if isinstance(upload_res, dict):
                sticker_url = upload_res.get('normalUrl') or upload_res.get('hdUrl')
            elif isinstance(upload_res, str) and upload_res.startswith('http'):
                sticker_url = upload_res
        except Exception:
            sticker_url = None
        if sticker_url:
            this.sendCustomSticker(staticImgUrl=sticker_url, animationImgUrl=sticker_url, threadId=threadId, threadType=type, width=512, height=512)
        else:
            this.sendLocalImage(out_path, threadId, type, width=512, height=512, message=None, ttl=0)
        for p in [avt_path, out_path]:
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass
    except Exception as e:
        this.sendMFailed(this.t('Đã xảy ra lỗi: {err}').format(err=e), userId, threadId, type)
dependencies = {'name': 'ngu', 'permission': 0, 'description': 'Đo % ngu của người dùng', 'cooldown': 5, 'main': handle_khung}