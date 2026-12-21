from app.core.index import *
import json
import os
import io
import random
import time
import requests
from PIL import Image, ImageDraw, ImageFont
from app.module.utils import _get_user_avatar
CHAR_ASSET_DIR = "modules/assets/htht_chars"
CARD_CACHE_DIR = "modules/cache"
RARITY_COLOR = {"F": (176, 176, 176), "B": (80, 200, 120), "A": (242, 120, 6), "SR": (247, 181, 3), "SSR": (219, 52, 46)}
RARITY_STARS = {"F": 1, "B": 2, "A": 3, "SR": 4, "SSR": 5}
RARITY_SHORT = {"F": "F", "B": "B", "A": "A", "SR": "SR", "SSR": "SSR"}
RARITY_TEXT_COLOR = RARITY_COLOR
COLOR_RED    = "c_db342e"
COLOR_GREEN  = "c_15a85f"
COLOR_YELLOW = "c_f7b503"
COLOR_ORANGE = "c_f27806"
RARITY_TXT_STYLE = {"F": None, "B": COLOR_GREEN, "A": COLOR_ORANGE, "SR": COLOR_YELLOW, "SSR": COLOR_RED}
def dem_utf16(s):
    return len(s.encode("utf-16-le")) // 2
def render_styled(segments):
    out, styles, cursor = [], [], 0
    for text, color in segments:
        if color:
            styles.append({"start": cursor, "len": dem_utf16(text), "st": color})
        out.append(text)
        cursor += dem_utf16(text)
    full_text = "".join(out)
    style_json = json.dumps({"styles": styles, "ver": 0}) if styles else None
    return full_text, style_json
def _htht_font(size, bold=False):
    fname = "OpenSans-ExtraBold.ttf" if bold else "OpenSans-Regular.ttf"
    path = f"assets/font/Opensans/static/Opensans/{fname}"
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()
def _find_char_image(char_key):
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = os.path.join(CHAR_ASSET_DIR, char_key + ext)
        if os.path.exists(p):
            return p
    return None
def combat_power(atk, defe, hp):
    return int(atk * 3.5 + defe * 2.5 + hp * 0.8)
def render_char_card(char_key, inst, out_path):
    c = CHARACTERS[char_key]
    stt = char_power(char_key, inst)
    power = combat_power(stt["atk"], stt["def"], stt["hp"])
    W, H = 640, 420
    img = Image.new("RGB", (W, H), (135, 206, 235))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(135 + 90 * t), int(206 + 40 * t), 235))
    box = (30, 24, W - 30, H - 130)
    img_path = _find_char_image(char_key)
    if img_path:
        try:
            portrait = Image.open(img_path).convert("RGBA").resize((box[2] - box[0], box[3] - box[1]))
            img.paste(portrait, (box[0], box[1]), portrait)
        except Exception:
            img_path = None
    if not img_path:
        d.rounded_rectangle(box, radius=18, fill=(8, 8, 8))
        d.text(((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), "(chưa có ảnh)",
                font=_htht_font(24, True), fill=(230, 230, 230), anchor="mm")
    color = RARITY_TEXT_COLOR[c["rarity"]]
    badge_cx, badge_cy, badge_r = W - 60, 46, 34
    d.ellipse((badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r),
              fill=(255, 255, 255), outline=color, width=5)
    bshort = RARITY_SHORT[c["rarity"]]
    bfont = _htht_font(20 if len(bshort) > 2 else 24, True)
    bw = d.textlength(bshort, font=bfont)
    d.text((badge_cx - bw / 2, badge_cy - 14), bshort, font=bfont, fill=color)
    d.text((24, 20), f"🔥 {fmt_num(power)}", font=_htht_font(30, True), fill=(255, 140, 20))
    d.rounded_rectangle((20, H - 130, W - 20, H - 16), radius=16, fill=(18, 18, 28))
    rank_txt = f" +{inst['rank']}" if inst.get("rank") else ""
    d.text((38, H - 122), f"{c['name']}{rank_txt}", font=_htht_font(26, True), fill=(255, 255, 255))
    stars = "★" * RARITY_STARS[c["rarity"]] + "☆" * (5 - RARITY_STARS[c["rarity"]])
    d.text((38, H - 86), bshort, font=_htht_font(20, True), fill=color)
    rarity_w = d.textlength(bshort, font=_htht_font(20, True))
    d.text((44 + rarity_w, H - 86), f"Lv.{inst['level']}/{MAX_CHAR_LEVEL}  {stars}",
            font=_htht_font(19), fill=(255, 255, 255))
    d.text((38, H - 54), f"⚔ {fmt_num(stt['atk'])}   🛡 {fmt_num(stt['def'])}   ❤ {fmt_num(stt['hp'])}",
            font=_htht_font(19), fill=(255, 224, 150))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return W, H
def _download_avatar_circle(self, uid, size=160):
    try:
        url = _get_user_avatar(self, str(uid))
        if not url:
            return None
        resp = requests.get(url, timeout=8)
        if resp.status_code != 200:
            return None
        img = Image.open(io.BytesIO(resp.content)).convert("RGBA").resize((size, size), Image.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img, (0, 0), mask)
        return out
    except Exception:
        return None
def _avatar_placeholder(name, size=160):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((0, 0, size, size), fill=(90, 100, 120))
    letter = (name or "?").strip()[:1].upper()
    font = _htht_font(int(size * 0.45), True)
    bbox = d.textbbox((0, 0), letter, font=font)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size - w) / 2 - bbox[0], (size - h) / 2 - bbox[1]), letter, font=font, fill=(255, 255, 255))
    return img
def render_profile_card(self, userId, u, out_path):
    W, H = 900, 560
    img = Image.new("RGB", (W, H), (24, 26, 34))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, H - 1), outline=(60, 62, 75), width=4)
    avatar = _download_avatar_circle(self, userId, size=150) or _avatar_placeholder(u["username"], size=150)
    img.paste(avatar, (40, 40), avatar)
    d.ellipse((40, 40, 190, 190), outline=(247, 181, 3), width=5)
    d.text((215, 45), u["username"] or "???", font=_htht_font(38, True), fill=(255, 255, 255))
    d.text((215, 95), f"UID: {userId}", font=_htht_font(20), fill=(160, 160, 170))
    total_atk = total_def = total_hp = 0
    for slot_key in u["team"]:
        if slot_key and slot_key in u["chars"]:
            p = char_power(slot_key, u["chars"][slot_key])
            total_atk += p["atk"]; total_def += p["def"]; total_hp += p["hp"]
    power = combat_power(total_atk, total_def, total_hp)
    LV_STEP = 1500
    acc_level = 1 + power // LV_STEP
    progress = power % LV_STEP
    d.text((215, 135), f"⭐ Cấp độ: {acc_level}", font=_htht_font(24, True), fill=(247, 181, 3))
    bar_x, bar_y, bar_w, bar_h = 215, 172, 420, 16
    d.rounded_rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + bar_h), radius=8, fill=(50, 52, 62))
    fill_w = int(bar_w * progress / LV_STEP)
    if fill_w > 0:
        d.rounded_rectangle((bar_x, bar_y, bar_x + fill_w, bar_y + bar_h), radius=8, fill=(247, 181, 3))
    d.text((bar_x + bar_w + 12, bar_y - 3), f"{progress}/{LV_STEP}", font=_htht_font(16), fill=(160, 160, 170))
    d.text((215, 205), f"👥 Sở hữu tướng: {len(u['chars'])}", font=_htht_font(22), fill=(220, 220, 225))
    d.text((215, 240), f"💰 Beli: {fmt_num(u['beli'])}", font=_htht_font(22), fill=(220, 220, 225))
    d.line((40, 300, W - 40, 300), fill=(60, 62, 75), width=2)
    d.text((40, 315), "⚓ ĐỘI HÌNH", font=_htht_font(24, True), fill=(255, 255, 255))
    d.text((40 + 200, 313), f"🔥 Lực Chiến: {fmt_num(power)}", font=_htht_font(24, True), fill=(255, 140, 20))
    slot_size = 130
    x = 40
    y = 360
    for slot_key in u["team"]:
        rarity = CHARACTERS[slot_key]["rarity"] if slot_key else None
        border = RARITY_COLOR.get(rarity, (70, 72, 85))
        if slot_key:
            img_path = _find_char_image(slot_key)
            if img_path:
                try:
                    portrait = Image.open(img_path).convert("RGBA").resize((slot_size, slot_size))
                    img.paste(portrait, (x, y), portrait)
                except Exception:
                    d.rounded_rectangle((x, y, x + slot_size, y + slot_size), radius=12, fill=(10, 10, 12))
            else:
                d.rounded_rectangle((x, y, x + slot_size, y + slot_size), radius=12, fill=(10, 10, 12))
                d.text((x + slot_size / 2, y + slot_size / 2), "?", font=_htht_font(40, True),
                       fill=(120, 122, 128), anchor="mm")
            lv = u["chars"][slot_key]["level"]
            d.rectangle((x, y + slot_size - 24, x + slot_size, y + slot_size), fill=(0, 0, 0))
            d.text((x + 6, y + slot_size - 22), f"Lv.{lv}", font=_htht_font(16, True), fill=(255, 255, 255))
        else:
            d.rounded_rectangle((x, y, x + slot_size, y + slot_size), radius=12, fill=(35, 36, 44))
            d.text((x + slot_size / 2, y + slot_size / 2), "+", font=_htht_font(40, True),
                   fill=(80, 82, 90), anchor="mm")
        d.rounded_rectangle((x, y, x + slot_size, y + slot_size), radius=12, outline=border, width=4)
        x += slot_size + 16
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path)
    return W, H
def send_char_card(self, char_key, inst, uid, threadId, type):
    fn = os.path.abspath(f"{CARD_CACHE_DIR}/htht_card_{uid}_{int(time.time() * 1000)}.png")
    try:
        w, h = render_char_card(char_key, inst, fn)
        self.sendLocalImage(fn, threadId, type, message=Message(text=""), width=w, height=h)
    except Exception:
        pass
    finally:
        try:
            os.remove(fn)
        except Exception:
            pass
def send_profile_card(self, userId, u, uid, threadId, type):
    fn = os.path.abspath(f"{CARD_CACHE_DIR}/htht_profile_{uid}_{int(time.time() * 1000)}.png")
    try:
        w, h = render_profile_card(self, userId, u, fn)
        self.sendLocalImage(fn, threadId, type, message=Message(text=""), width=w, height=h)
    except Exception:
        pass
    finally:
        try:
            os.remove(fn)
        except Exception:
            pass
des = {
    'version': "1.0.0",
    'credits': "taipham",
    'description': "HUYỀN THOẠI HẢI TẶC - gacha thu thập thuyền viên, chiêu mộ, tăng cấp đội hình",
    'category': "Game",
}
DATA_PATH = "modules/cache/htht.json"
MAX_CHAR_LEVEL = 80
TEAM_SIZE = 5
SUMMON_THUONG_COST = 300
SUMMON_DACBIET_COST = 3000
START_BELI = 10_000
RARITY_LABEL = {"F": "⚪ F", "B": "🟢 B", "A": "🟠 A", "SR": "🟡 SR", "SSR": "🔴 SSR"}
RARITY_MULT = {"F": 1.0, "B": 1.6, "A": 2.0, "SR": 2.4, "SSR": 4.0}
CHARACTERS = {
    "n_jin":   {"name": "Thủy Thủ Jin",   "rarity": "F", "atk": 30, "def": 20, "hp": 200, "role": "Đấu Sĩ", "skill": "Không có kỹ năng đặc biệt."},
    "n_rocco": {"name": "Xạ Thủ Rocco",   "rarity": "F", "atk": 35, "def": 15, "hp": 160, "role": "Xạ Thủ", "skill": "5% bắn trúng chí mạng."},
    "n_tobi":  {"name": "Kiếm Sĩ Tobi",   "rarity": "F", "atk": 32, "def": 22, "hp": 190, "role": "Kiếm Sĩ", "skill": "3% né đòn."},
    "n_sana":  {"name": "Đầu Bếp Sana",   "rarity": "F", "atk": 25, "def": 25, "hp": 220, "role": "Hỗ Trợ", "skill": "Hồi nhẹ HP đội mỗi trận."},
    "n_kobu":  {"name": "Thợ Máy Kobu",   "rarity": "F", "atk": 28, "def": 24, "hp": 210, "role": "Hỗ Trợ", "skill": "Tăng nhẹ DEF đồng đội."},
    "n_mira":  {"name": "Thủy Thủ Mira",  "rarity": "F", "atk": 33, "def": 18, "hp": 180, "role": "Đấu Sĩ", "skill": "Không có kỹ năng đặc biệt."},
    "r_ken":   {"name": "Đao Vương Ken",     "rarity": "B", "atk": 60, "def": 35, "hp": 380, "role": "Đấu Sĩ", "skill": "8% chí mạng gây x1.5 dame."},
    "r_miri":  {"name": "Băng Xạ Thủ Miri",  "rarity": "B", "atk": 68, "def": 28, "hp": 320, "role": "Xạ Thủ", "skill": "10% làm chậm mục tiêu."},
    "r_garu":  {"name": "Thương Vương Garu", "rarity": "B", "atk": 62, "def": 40, "hp": 400, "role": "Đấu Sĩ", "skill": "Giảm 5% dame nhận vào."},
    "r_lyla":  {"name": "Hoa Tiêu Lyla",     "rarity": "B", "atk": 50, "def": 45, "hp": 420, "role": "Hỗ Trợ", "skill": "Hồi máu đội 3%/trận."},
    "r_domo":  {"name": "Đô Vật Domo",       "rarity": "B", "atk": 58, "def": 48, "hp": 440, "role": "Đấu Sĩ", "skill": "10% choáng mục tiêu."},
    "r_cutay": {"name": "Cụt Tay Kaiba",     "rarity": "B", "atk": 72, "def": 25, "hp": 350, "role": "Kiếm Sĩ", "skill": "Càng ít máu càng mạnh, tối đa +20% ATK."},
    "r_nire":  {"name": "Pháp Sư Nire",      "rarity": "B", "atk": 65, "def": 22, "hp": 300, "role": "Pháp Sư", "skill": "7% gây độc theo thời gian."},
    "r_boru":  {"name": "Cung Thủ Boru",     "rarity": "B", "atk": 63, "def": 30, "hp": 330, "role": "Xạ Thủ", "skill": "6% bắn xuyên 2 mục tiêu."},
    "sr_ryu":      {"name": "Long Kiếm Sĩ Ryu",           "rarity": "SR", "atk": 110, "def": 65, "hp": 700, "role": "Kiếm Sĩ", "skill": "12% chí mạng x2 dame."},
    "sr_vex":      {"name": "Ma Đạo Sư Vex",              "rarity": "SR", "atk": 125, "def": 55, "hp": 620, "role": "Pháp Sư", "skill": "15% gây nổ diện rộng."},
    "sr_scarlett": {"name": "Nữ Hoàng Cướp Biển Scarlett","rarity": "SR", "atk": 118, "def": 70, "hp": 720, "role": "Thuyền Trưởng", "skill": "Tăng 10% ATK toàn đội."},
    "sr_lu":       {"name": "Lù Dây Cao Su",              "rarity": "SR", "atk": 130, "def": 50, "hp": 680, "role": "Đấu Sĩ", "skill": "20% ra đòn liên hoàn 2 lần."},
    "sr_hiryu":    {"name": "Song Đao Hiryu",             "rarity": "SR", "atk": 122, "def": 60, "hp": 660, "role": "Kiếm Sĩ", "skill": "15% né hoàn toàn 1 đòn."},
    "sr_ombra":    {"name": "Bóng Ma Ombra",               "rarity": "SR", "atk": 128, "def": 45, "hp": 600, "role": "Sát Thủ", "skill": "18% đánh lén gây x1.8 dame."},
    "ssr_zeus":      {"name": "Tứ Hoàng Kraken Zeus",              "rarity": "SSR", "atk": 220, "def": 120, "hp": 1400, "role": "Tứ Hoàng", "skill": "20% choáng toàn bộ đối thủ 1 lượt."},
    "ssr_vermilion": {"name": "Thuyền Trưởng Huyền Thoại Vermilion","rarity": "SSR", "atk": 240, "def": 100, "hp": 1300, "role": "Thuyền Trưởng", "skill": "Tăng 15% ATK+DEF toàn đội."},
    "ssr_raijin":    {"name": "Thần Sấm Đại Dương Raijin",         "rarity": "SSR", "atk": 235, "def": 110, "hp": 1350, "role": "Tứ Hoàng", "skill": "25% sét đánh gây x2.5 dame."},
    "ssr_lugia":     {"name": "Lù Gia Chi Vương",                  "rarity": "SSR", "atk": 250, "def": 95,  "hp": 1250, "role": "Thuyền Trưởng", "skill": "30% thức tỉnh, x3 dame đòn cuối."},
    "ssr_phoenix":   {"name": "Phượng Hoàng Tái Sinh Ignis",       "rarity": "SSR", "atk": 210, "def": 130, "hp": 1500, "role": "Hồi Sinh", "skill": "Hồi sinh 1 lần với 30% HP khi gục."},
    "ssr_dami":   {"name": "Đại Mẫu Vạn Tiệc",          "rarity": "SSR", "atk": 225, "def": 140, "hp": 1600, "role": "Tứ Hoàng", "skill": "Hút 20% sinh lực đối thủ mỗi đòn."},
    "ssr_lugear": {"name": "Lù Thức Tỉnh Thái Dương",   "rarity": "SSR", "atk": 260, "def": 90,  "hp": 1200, "role": "Thức Tỉnh", "skill": "35% biến hình, toàn bộ chỉ số +40% trong 3 lượt."},
    "ssr_baithu":{"name": "Bách Thú Long Đế",           "rarity": "SSR", "atk": 245, "def": 150, "hp": 1450, "role": "Tứ Hoàng", "skill": "Hóa rồng, 20% gây sát thương xuyên giáp toàn phần."},
    "ssr_hoakiem": {"name": "Tam Đao Lưu Hoa Kiếm",     "rarity": "SSR", "atk": 255, "def": 105, "hp": 1300, "role": "Kiếm Sĩ", "skill": "30% chém 3 nhát liên hoàn cùng lúc."},
    "ssr_yeuho":   {"name": "Yêu Hồ Cửu Vĩ",             "rarity": "SSR", "atk": 230, "def": 115, "hp": 1350, "role": "Pháp Sư", "skill": "25% hóa hồ ly, tăng tốc toàn đội 15%."},
    "ssr_thienly": {"name": "Thiên Lý Nhãn Tiên Tri",    "rarity": "SSR", "atk": 200, "def": 125, "hp": 1400, "role": "Hỗ Trợ", "skill": "20% thấy trước đòn đánh, né hoàn toàn."},
    "ssr_bangde":  {"name": "Băng Đế Vĩnh Cửu",          "rarity": "SSR", "atk": 215, "def": 160, "hp": 1550, "role": "Tứ Hoàng", "skill": "30% đóng băng chiến trường, giảm 20% ATK địch."},
    "ssr_thienxa": {"name": "Thiện Xạ Thần Sầu",         "rarity": "SSR", "atk": 265, "def": 85,  "hp": 1150, "role": "Xạ Thủ", "skill": "22% bắn 1 phát chí mạng xuyên toàn đội địch."},
    "ssr_amdao":   {"name": "Ám Đảo Chi Chủ",            "rarity": "SSR", "atk": 240, "def": 118, "hp": 1320, "role": "Sát Thủ", "skill": "28% tàng hình 1 lượt, đòn kế tiếp x2 dame."},
}
POOL_THUONG = {"F": 60, "B": 30, "SR": 10}
POOL_DACBIET = {"F": 40, "B": 35, "SR": 24.5, "SSR": 0.5}
MATERIALS = {
    "the-exp-so-cap":  {"label": "📗 Thẻ EXP Sơ Cấp",  "exp": 50},
    "the-exp-trung-cap": {"label": "📘 Thẻ EXP Trung Cấp", "exp": 200},
    "the-exp-cao-cap": {"label": "📙 Thẻ EXP Cao Cấp",  "exp": 1000},
    "manh-vo-rankup":  {"label": "💎 Mảnh Vỡ Đột Phá", "rankup": True},
    "coc-bia":         {"label": "🍺 Cốc Bia",   "summon": "th", "times": 1},
    "thung-bia":       {"label": "🛢️ Thùng Bia", "summon": "th", "times": 10},
}
BEER_CUP_COST = SUMMON_THUONG_COST
BEER_BARREL_COST = int(SUMMON_THUONG_COST * 10 * 0.9)
RANKUP_MAX = 5
RANKUP_MATERIAL_NEED = 3
START_BAG = {"the-exp-so-cap": 10, "the-exp-trung-cap": 3}
def load_data():
    if not os.path.exists(DATA_PATH):
        return {"users": {}}
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as f:
            d = json.load(f)
            d.setdefault("users", {})
            return d
    except Exception:
        return {"users": {}}
def save_data(data):
    os.makedirs(os.path.dirname(DATA_PATH), exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
def fmt_num(n):
    return f"{n:,}".replace(",", ".")
def ensure_user_fields(u):
    u.setdefault("username", None)
    u.setdefault("password", None)
    u.setdefault("registered", False)
    u.setdefault("beli", 0)
    u.setdefault("chars", {})
    u.setdefault("team", [None] * TEAM_SIZE)
    u.setdefault("teams", {})
    u.setdefault("bag", {})
    return u
def char_exp_needed(level):
    return 40 + level * 12
def char_power(char_key, inst):
    c = CHARACTERS[char_key]
    rank_mult = 1 + inst.get("rank", 0) * 0.25
    mult = RARITY_MULT[c["rarity"]] * (1 + (inst["level"] - 1) * 0.06) * rank_mult
    return {
        "atk": int(c["atk"] * mult),
        "def": int(c["def"] * mult),
        "hp": int(c["hp"] * mult),
    }
def char_line(char_key, inst, idx=None):
    c = CHARACTERS[char_key]
    stt = char_power(char_key, inst)
    prefix_num = f"{idx}. " if idx is not None else ""
    dup = f" (x{inst['count']})" if inst.get("count", 1) > 1 else ""
    rank = f" +{inst['rank']}" if inst.get("rank") else ""
    return (f"{prefix_num}{RARITY_LABEL[c['rarity']]}{rank} {c['name']}{dup} - Lv.{inst['level']}/{MAX_CHAR_LEVEL}\n"
            f"   ⚔️{fmt_num(stt['atk'])} 🛡️{fmt_num(stt['def'])} ❤️{fmt_num(stt['hp'])} | {c['role']}\n"
            f"   ⚡ {c['skill']}")
def weighted_roll(pool):
    keys = list(pool.keys())
    weights = list(pool.values())
    return random.choices(keys, weights=weights, k=1)[0]
def do_summon(u, pool):
    rarity = weighted_roll(pool)
    candidates = [k for k, v in CHARACTERS.items() if v["rarity"] == rarity]
    char_key = random.choice(candidates)
    inst = u["chars"].get(char_key)
    if inst:
        inst["count"] = inst.get("count", 1) + 1
        refund = 100 if rarity in ("F", "B") else 500
        u["beli"] += refund
        u["bag"]["the-exp-so-cap"] = u["bag"].get("the-exp-so-cap", 0) + 2
        dup_note = f" (TRÙNG! +{refund} beli, +2 📗 Thẻ EXP Sơ Cấp đền bù)"
    else:
        u["chars"][char_key] = {"level": 1, "exp": 0, "count": 1}
        dup_note = " (MỚI!)"
    return char_key, rarity, dup_note
def resolve_char_ref(u, ref):
    ref = ref.lower()
    if ref in u["chars"]:
        return ref
    keys = sorted(u["chars"].keys(), key=lambda k: (-RARITY_MULT[CHARACTERS[k]["rarity"]], CHARACTERS[k]["name"]))
    if ref.isdigit():
        i = int(ref) - 1
        if 0 <= i < len(keys):
            return keys[i]
    return None
def build_help_text(prefix):
    return (
        "🏴‍☠️ HUYỀN THOẠI HẢI TẶC 🏴‍☠️\n"
        "━━━━━━━━━━━━━━\n"
        f"• {prefix}htht dangky <tài khoản> <mật khẩu> - Đăng ký (chỉ nhắn RIÊNG với bot)\n"
        f"• {prefix}htht login <tài khoản> <mật khẩu> - Đăng nhập\n"
        f"• {prefix}htht cm th - Chiêu mộ thường ({fmt_num(SUMMON_THUONG_COST)} beli, không có SSR)\n"
        f"• {prefix}htht cm db - Chiêu mộ đặc biệt ({fmt_num(SUMMON_DACBIET_COST)} beli, SSR tỉ lệ 0.5%)\n"
        f"• {prefix}htht cm coc / cm thung - Chiêu mộ bằng 🍺 Cốc Bia (x1) / 🛢️ Thùng Bia (x10)\n"
        f"• {prefix}htht mua coc|thung [sl] - Mua vé chiêu mộ bằng beli\n"
        f"• {prefix}htht i - Xem hồ sơ tài khoản (ảnh thẻ)\n"
        f"• {prefix}htht bag - Xem đồ/nguyên liệu\n"
        f"• {prefix}htht kho [trang] - Danh sách TẤT CẢ nhân vật sở hữu (có màu theo độ hiếm)\n"
        f"• {prefix}htht info <tên/mã> - Xem thẻ chi tiết 1 nhân vật (ảnh, xem được cả tướng chưa có)\n"
        f"• {prefix}htht team - Xem đội hình đang dùng\n"
        f"• {prefix}htht team set <slot 1-{TEAM_SIZE}> <mã/số nhân vật> - Xếp vào đội hình (gửi ảnh thẻ)\n"
        f"• {prefix}htht lv up <mã/số nhân vật> x1|x10 - Tăng cấp nhân vật (gửi ảnh thẻ)\n"
        f"• {prefix}htht rank <mã/số> - Đột phá bậc (+1..+{RANKUP_MAX}, cần Lv.{MAX_CHAR_LEVEL} + Mảnh Vỡ Đột Phá)\n"
        f"• {prefix}htht teams [save|load|del] <tên> - Quản lý NHIỀU đội hình lưu sẵn (khác team)\n"
        f"• {prefix}htht giftcode <code> - Nhập giftcode nhận quà\n"
        "━━━━━━━━━━━━━━\n"
        "📦 Nguyên liệu tăng cấp: beli (chi phí) + Thẻ EXP (Sơ/Trung/Cao Cấp)."
    )
def hthtCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", ".")
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    args = parts[1:]
    sub = args[0].lower() if args else ""
    store = load_data()
    store.setdefault("users", {})
    uid = str(userId)
    u = store["users"].get(uid)
    if not sub:
        self.replyMessageStyle(build_help_text(prefix), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "lv" and len(args) > 1 and args[1].lower() == "up":
        sub, args = "team", ["team", "len"] + args[2:]
    if sub == "dangky":
        is_bot_owner = str(userId) == str(getattr(self, "uid", ""))
        is_private = str(threadId) == str(userId)
        if not is_private and not is_bot_owner:
            self.sendError("⚠️ Vui lòng nhắn RIÊNG với bot để đăng ký (không đăng ký trong nhóm vì lộ mật khẩu).", threadId, type, data)
            return
        if len(args) < 3:
            self.sendError(f"Cú pháp: {prefix}htht dangky <tài khoản> <mật khẩu>", threadId, type, data)
            return
        if u and u.get("registered"):
            self.sendError("Bạn đã đăng ký tài khoản rồi! Dùng login nếu cần xác thực lại.", threadId, type, data)
            return
        username, password = args[1], args[2]
        u = ensure_user_fields({})
        u["username"] = username
        u["password"] = password
        u["registered"] = True
        u["beli"] = START_BELI
        u["bag"] = dict(START_BAG)
        store["users"][uid] = u
        save_data(store)
        owner_note = " (tự đăng ký vì đây là tài khoản chính chủ bot)" if is_bot_owner else ""
        self.sendSuccess(
            f"🏴‍☠️ Chào mừng thuyền trưởng {username}!{owner_note}\n"
            f"💰 Nhận {fmt_num(START_BELI)} beli khởi điểm.\n"
            f"👉 Dùng {prefix}htht cm th hoặc {prefix}htht cm db để chiêu mộ thuyền viên!",
            threadId, type, data
        )
        return
    if sub == "login":
        is_bot_owner = str(userId) == str(getattr(self, "uid", ""))
        if is_bot_owner and u and u.get("registered") and len(args) < 3:
            self.sendSuccess(f"✅ Tự động đăng nhập (chính chủ bot)! Chào mừng trở lại, {u['username']}.", threadId, type, data)
            return
        if len(args) < 3:
            self.sendError(f"Cú pháp: {prefix}htht login <tài khoản> <mật khẩu>", threadId, type, data)
            return
        if not u or not u.get("registered"):
            self.sendError(f"Bạn chưa đăng ký. Dùng {prefix}htht dangky <tài khoản> <mật khẩu> (nhắn riêng).", threadId, type, data)
            return
        username, password = args[1], args[2]
        if u["username"] != username or u["password"] != password:
            self.sendError("❌ Sai tài khoản hoặc mật khẩu.", threadId, type, data)
            return
        self.sendSuccess(f"✅ Đăng nhập thành công! Chào mừng trở lại, {username}.", threadId, type, data)
        return
    if sub in ("cm", "i", "bag", "kho", "team", "teams", "mua", "rank", "giftcode") and (not u or not u.get("registered")):
        self.sendError(f"Bạn chưa đăng ký. Dùng {prefix}htht dangky <tài khoản> <mật khẩu> (nhắn riêng với bot).", threadId, type, data)
        return
    if u:
        u = ensure_user_fields(u)
    if sub == "mua":
        item_key = args[1].lower() if len(args) > 1 else ""
        qty = int(args[2]) if len(args) > 2 and args[2].isdigit() else 1
        price_map = {"coc": ("coc-bia", BEER_CUP_COST), "thung": ("thung-bia", BEER_BARREL_COST)}
        if item_key not in price_map:
            self.sendError(f"Cú pháp: {prefix}htht mua coc|thung [số lượng]", threadId, type, data)
            return
        mkey, unit_price = price_map[item_key]
        total = unit_price * qty
        if u["beli"] < total:
            self.sendError(f"Không đủ beli! Cần {fmt_num(total)}, bạn có {fmt_num(u['beli'])}.", threadId, type, data)
            return
        u["beli"] -= total
        u["bag"][mkey] = u["bag"].get(mkey, 0) + qty
        store["users"][uid] = u
        save_data(store)
        self.sendSuccess(f"Đã mua {qty} {MATERIALS[mkey]['label']}! (-{fmt_num(total)} beli)", threadId, type, data)
        return
    if sub == "cm":
        mode = args[1].lower() if len(args) > 1 else ""
        if mode in ("coc", "thung"):
            mkey = "coc-bia" if mode == "coc" else "thung-bia"
            if u["bag"].get(mkey, 0) < 1:
                self.sendError(f"Bạn không có {MATERIALS[mkey]['label']}. Mua bằng {prefix}htht mua {mode}.", threadId, type, data)
                return
            u["bag"][mkey] -= 1
            if u["bag"][mkey] <= 0:
                del u["bag"][mkey]
            times = MATERIALS[mkey]["times"]
            results = [do_summon(u, POOL_THUONG) for _ in range(times)]
            store["users"][uid] = u
            save_data(store)
            lines = [f"🍺 CHIÊU MỘ BẰNG {MATERIALS[mkey]['label'].upper()} (x{times}) 🍺", "━━━━━━━━━━━━━━"]
            for char_key, rarity, dup_note in results:
                c = CHARACTERS[char_key]
                lines.append(f"{RARITY_LABEL[rarity]} {c['name']}{dup_note}")
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"💰 Còn lại: {fmt_num(u['beli'])} beli")
            self.sendSuccess("\n".join(lines), threadId, type, data)
            return
        if mode not in ("th", "db"):
            self.sendError(f"Cú pháp: {prefix}htht cm th|db|coc|thung", threadId, type, data)
            return
        cost = SUMMON_THUONG_COST if mode == "th" else SUMMON_DACBIET_COST
        pool = POOL_THUONG if mode == "th" else POOL_DACBIET
        if u["beli"] < cost:
            self.sendError(f"Không đủ beli! Cần {fmt_num(cost)}, bạn có {fmt_num(u['beli'])}.", threadId, type, data)
            return
        u["beli"] -= cost
        char_key, rarity, dup_note = do_summon(u, pool)
        c = CHARACTERS[char_key]
        store["users"][uid] = u
        save_data(store)
        title = "✨ CHIÊU MỘ THƯỜNG ✨" if mode == "th" else "🌟 CHIÊU MỘ ĐẶC BIỆT 🌟"
        ssr_tag = "\n🎊🎊 SSR HUYỀN THOẠI!! CỰC HIẾM (0.5%)!! 🎊🎊" if rarity == "SSR" else ""
        self.sendSuccess(
            f"{title}\n━━━━━━━━━━━━━━\n"
            f"{RARITY_LABEL[rarity]} {c['name']}{dup_note}{ssr_tag}\n"
            f"━━━━━━━━━━━━━━\n💰 Còn lại: {fmt_num(u['beli'])} beli",
            threadId, type, data
        )
        return
    if sub == "i":
        send_profile_card(self, userId, u, uid, threadId, type)
        return
    if sub == "info":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}htht info <tên hoặc mã nhân vật>", threadId, type, data)
            return
        token = " ".join(args[1:]).strip().lower()
        char_key = None
        if u and token in u.get("chars", {}):
            char_key = token
        elif u:
            char_key = resolve_char_ref(u, token)
        if not char_key:
            if token in CHARACTERS:
                char_key = token
            else:
                for k, c in CHARACTERS.items():
                    if c["name"].lower() == token or token in c["name"].lower():
                        char_key = k
                        break
        if not char_key:
            self.sendError(f"Không tìm thấy nhân vật '{token}'.", threadId, type, data)
            return
        owned = bool(u and char_key in u.get("chars", {}))
        inst = u["chars"][char_key] if owned else {"level": 1, "exp": 0, "count": 0, "rank": 0}
        send_char_card(self, char_key, inst, uid, threadId, type)
        return
    if sub == "bag":
        lines = ["🎒 KHO ĐỒ CỦA BẠN", "━━━━━━━━━━━━━━", f"💰 Beli: {fmt_num(u['beli'])}", "── Nguyên liệu ──"]
        if u["bag"]:
            for k, qty in u["bag"].items():
                lab = MATERIALS.get(k, {}).get("label", k)
                lines.append(f"  {lab} x{qty}")
        else:
            lines.append("  (trống)")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"📌 Xem danh sách nhân vật: {prefix}htht kho")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "kho":
        PAGE_SIZE = 15
        page = int(args[1]) if len(args) > 1 and args[1].isdigit() else 1
        keys = sorted(u["chars"].keys(), key=lambda k: (-RARITY_MULT[CHARACTERS[k]["rarity"]], CHARACTERS[k]["name"]))
        total = len(keys)
        total_pages = max(1, -(-total // PAGE_SIZE))
        page = min(max(1, page), total_pages)
        page_keys = keys[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]
        segs = [(f"📚 KHO NHÂN VẬT ({total} tướng) - Trang {page}/{total_pages}\n", None), ("━━━━━━━━━━━━━━\n", None)]
        if page_keys:
            for i, k in enumerate(page_keys, start=(page - 1) * PAGE_SIZE + 1):
                c = CHARACTERS[k]
                inst = u["chars"][k]
                dup = f" (x{inst['count']})" if inst.get("count", 1) > 1 else ""
                rank = f" +{inst['rank']}" if inst.get("rank") else ""
                line = f"{i}. {RARITY_LABEL[c['rarity']]}{rank} {c['name']}{dup} - Lv.{inst['level']}/{MAX_CHAR_LEVEL}"
                segs.append((line + "\n", RARITY_TXT_STYLE.get(c["rarity"])))
        else:
            segs.append(("  (chưa có nhân vật nào - dùng cm th/cm db để chiêu mộ)\n", None))
        segs.append(("━━━━━━━━━━━━━━\n", None))
        if total_pages > 1:
            segs.append((f"📌 {prefix}htht kho <trang> - Xem trang khác (1-{total_pages})\n", None))
        segs.append((f"📌 {prefix}htht info <tên/mã> - Xem chi tiết 1 nhân vật\n", None))
        text, style_json = render_styled(segs)
        msg = Message(text=text)
        if style_json:
            msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
        return
    if sub == "team":
        action = args[1].lower() if len(args) > 1 else ""
        if action == "set":
            if len(args) < 4 or not args[2].isdigit() or not (1 <= int(args[2]) <= TEAM_SIZE):
                self.sendError(f"Cú pháp: {prefix}htht team set <slot 1-{TEAM_SIZE}> <mã/số nhân vật>", threadId, type, data)
                return
            slot = int(args[2]) - 1
            char_key = resolve_char_ref(u, args[3])
            if not char_key:
                self.sendError("Không tìm thấy nhân vật đó. Dùng .htht bag để xem mã/số thứ tự.", threadId, type, data)
                return
            u["team"][slot] = char_key
            store["users"][uid] = u
            save_data(store)
            send_char_card(self, char_key, u["chars"][char_key], uid, threadId, type)
            return
        if action == "len":
            if len(args) < 4 or args[3].lower() not in ("x1", "x10"):
                self.sendError(f"Cú pháp: {prefix}htht team len <mã/số nhân vật> x1|x10", threadId, type, data)
                return
            char_key = resolve_char_ref(u, args[2])
            if not char_key:
                self.sendError("Không tìm thấy nhân vật đó. Dùng .htht bag để xem mã/số thứ tự.", threadId, type, data)
                return
            times = 1 if args[3].lower() == "x1" else 10
            inst = u["chars"][char_key]
            done = 0
            spent_beli = 0
            spent_cards = {}
            for _ in range(times):
                if inst["level"] >= MAX_CHAR_LEVEL:
                    break
                need_exp = char_exp_needed(inst["level"])
                need_beli = inst["level"] * 30
                if u["beli"] < need_beli:
                    break
                got_exp = 0
                for mk in ("the-exp-cao-cap", "the-exp-trung-cap", "the-exp-so-cap"):
                    while got_exp < need_exp and u["bag"].get(mk, 0) > 0:
                        u["bag"][mk] -= 1
                        spent_cards[mk] = spent_cards.get(mk, 0) + 1
                        got_exp += MATERIALS[mk]["exp"]
                    if u["bag"].get(mk, 0) <= 0:
                        u["bag"].pop(mk, None)
                if got_exp < need_exp:
                    for mk, q in spent_cards.items():
                        u["bag"][mk] = u["bag"].get(mk, 0) + q
                    break
                u["beli"] -= need_beli
                spent_beli += need_beli
                inst["level"] += 1
                inst["exp"] = 0
                done += 1
                spent_cards = {}
            store["users"][uid] = u
            save_data(store)
            if done == 0:
                self.sendError("Không đủ beli hoặc Thẻ EXP để tăng cấp (hoặc đã Max cấp).", threadId, type, data)
                return
            send_char_card(self, char_key, inst, uid, threadId, type)
            return
        lines = ["⚓ ĐỘI HÌNH CỦA BẠN", "━━━━━━━━━━━━━━"]
        for i, slot_key in enumerate(u["team"], start=1):
            if slot_key and slot_key in u["chars"]:
                lines.append(f"[{i}] " + char_line(slot_key, u["chars"][slot_key]))
            else:
                lines.append(f"[{i}] (trống)")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}htht team set <slot> <mã/số> - xếp đội hình")
        lines.append(f"👉 {prefix}htht team len <mã/số> x1|x10 - tăng cấp nhân vật")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "rank":
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}htht rank <mã/số nhân vật> (cần Lv.{MAX_CHAR_LEVEL} + {RANKUP_MATERIAL_NEED} 💎 Mảnh Vỡ Đột Phá)", threadId, type, data)
            return
        char_key = resolve_char_ref(u, args[1])
        if not char_key:
            self.sendError("Không tìm thấy nhân vật đó.", threadId, type, data)
            return
        inst = u["chars"][char_key]
        if inst["level"] < MAX_CHAR_LEVEL:
            self.sendError(f"Nhân vật phải đạt Lv.{MAX_CHAR_LEVEL} mới đột phá được (hiện Lv.{inst['level']}).", threadId, type, data)
            return
        if inst.get("rank", 0) >= RANKUP_MAX:
            self.sendWarning(f"{CHARACTERS[char_key]['name']} đã đột phá tối đa (+{RANKUP_MAX})!", threadId, type, data)
            return
        if u["bag"].get("manh-vo-rankup", 0) < RANKUP_MATERIAL_NEED:
            self.sendError(f"Cần {RANKUP_MATERIAL_NEED} 💎 Mảnh Vỡ Đột Phá (hiện có {u['bag'].get('manh-vo-rankup', 0)}).", threadId, type, data)
            return
        u["bag"]["manh-vo-rankup"] -= RANKUP_MATERIAL_NEED
        if u["bag"]["manh-vo-rankup"] <= 0:
            del u["bag"]["manh-vo-rankup"]
        inst["rank"] = inst.get("rank", 0) + 1
        store["users"][uid] = u
        save_data(store)
        self.sendSuccess(f"💎 {CHARACTERS[char_key]['name']} đã đột phá lên +{inst['rank']}! Chỉ số tăng vĩnh viễn.", threadId, type, data)
        return
    if sub == "teams":
        action = args[1].lower() if len(args) > 1 else ""
        if action == "save":
            name = " ".join(args[2:]).strip()
            if not name:
                self.sendError(f"Cú pháp: {prefix}htht teams save <tên preset>", threadId, type, data)
                return
            u["teams"][name] = list(u["team"])
            store["users"][uid] = u
            save_data(store)
            self.sendSuccess(f"💾 Đã lưu đội hình hiện tại thành preset '{name}'.", threadId, type, data)
            return
        if action == "load":
            name = " ".join(args[2:]).strip()
            if name not in u["teams"]:
                self.sendError(f"Không tìm thấy preset '{name}'. Dùng {prefix}htht teams để xem danh sách.", threadId, type, data)
                return
            u["team"] = list(u["teams"][name])
            store["users"][uid] = u
            save_data(store)
            self.sendSuccess(f"⚓ Đã chuyển sang đội hình preset '{name}'!", threadId, type, data)
            return
        if action == "del":
            name = " ".join(args[2:]).strip()
            if name not in u["teams"]:
                self.sendError(f"Không tìm thấy preset '{name}'.", threadId, type, data)
                return
            del u["teams"][name]
            store["users"][uid] = u
            save_data(store)
            self.sendSuccess(f"🗑️ Đã xoá preset '{name}'.", threadId, type, data)
            return
        lines = ["📚 CÁC ĐỘI HÌNH ĐÃ LƯU", "━━━━━━━━━━━━━━"]
        if u["teams"]:
            for name, team in u["teams"].items():
                filled = sum(1 for s in team if s)
                lines.append(f"• {name} ({filled}/{TEAM_SIZE})")
        else:
            lines.append("(chưa có preset nào)")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 {prefix}htht teams save <tên> | {prefix}htht teams load <tên> | {prefix}htht teams del <tên>")
        self.replyMessage(Message(text="\n".join(lines)), data, threadId, type)
        return
    if sub == "giftcode":
        if len(args) > 1 and args[1].lower() == "create":
            if self.permissionLevel(userId, threadId) < PermissionLevel.HIGH_ADMIN.value:
                self.sendError("Bạn không có quyền tạo giftcode.", threadId, type, data)
                return
            if len(args) < 4:
                self.sendError(f"Cú pháp: {prefix}htht giftcode create <code> beli=<n> char=<mã> item=<mã>:<sl>", threadId, type, data)
                return
            code = args[2]
            reward = {"beli": 0, "char": None, "items": {}}
            for tok in args[3:]:
                if tok.startswith("beli="):
                    reward["beli"] = int(tok.split("=", 1)[1])
                elif tok.startswith("char="):
                    reward["char"] = tok.split("=", 1)[1]
                elif tok.startswith("item="):
                    ik, iq = tok.split("=", 1)[1].split(":")
                    reward["items"][ik] = int(iq)
            store.setdefault("giftcodes", {})
            store["giftcodes"][code] = {"reward": reward, "usedBy": []}
            save_data(store)
            self.sendSuccess(f"🎁 Đã tạo giftcode '{code}'.", threadId, type, data)
            return
        if len(args) < 2:
            self.sendError(f"Cú pháp: {prefix}htht giftcode <code>", threadId, type, data)
            return
        code = args[1]
        gc = store.get("giftcodes", {}).get(code)
        if not gc:
            self.sendError("Giftcode không tồn tại.", threadId, type, data)
            return
        if uid in gc["usedBy"]:
            self.sendError("Bạn đã dùng giftcode này rồi.", threadId, type, data)
            return
        rw = gc["reward"]
        gained = []
        if rw.get("beli"):
            u["beli"] += rw["beli"]
            gained.append(f"💰 {fmt_num(rw['beli'])} beli")
        if rw.get("char") and rw["char"] in CHARACTERS:
            ck = rw["char"]
            if ck in u["chars"]:
                u["chars"][ck]["count"] += 1
            else:
                u["chars"][ck] = {"level": 1, "exp": 0, "count": 1, "rank": 0}
            gained.append(f"👤 {CHARACTERS[ck]['name']}")
        for ik, iq in rw.get("items", {}).items():
            u["bag"][ik] = u["bag"].get(ik, 0) + iq
            gained.append(f"📦 {MATERIALS.get(ik, {}).get('label', ik)} x{iq}")
        gc["usedBy"].append(uid)
        store["users"][uid] = u
        save_data(store)
        self.sendSuccess("🎁 GIFTCODE THÀNH CÔNG!\n" + "\n".join(gained), threadId, type, data)
        return
    self.replyMessageStyle(build_help_text(prefix), data, threadId, type, color="yl", title="WARNING", userId=userId)
dependencies = {
    "name":        "htht",
    "permission":  0,
    "cooldown":    2,
    "description": "HUYỀN THOẠI HẢI TẶC - gacha thuyền viên, chiêu mộ, tăng cấp đội hình",
    "alias":       [],
    "main":        hthtCommand,
}