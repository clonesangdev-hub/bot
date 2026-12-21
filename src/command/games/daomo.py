from app.core.index import *
import os
import random
import time
from PIL import Image, ImageDraw, ImageFont
des = {
    'version': "2.0.0",
    'credits': "PhamTai",
    'description': "Game Đào Mỏ - đào 8 ô an toàn tránh 2 quả bom, đụng bom thì cắt dây gỡ bom.",
    'category': "Game",
}
TOTAL_TILES = 81
TOTAL_BOMBS = 14
SAFE_TILES = TOTAL_TILES - TOTAL_BOMBS
def _gen_step_rewards(n, base=5_000, growth=1.09, final_multiplier=3):
    steps = []
    val = base
    for _ in range(n - 1):
        steps.append(round(val / 1000) * 1000)
        val *= growth
    steps.append(steps[-1] * final_multiplier if steps else base)
    return steps
STEP_REWARDS = _gen_step_rewards(SAFE_TILES)
WIRE_COLORS = ["đỏ", "trắng", "xanh"]
WIRE_HEX = {"đỏ": (219, 52, 46), "trắng": (235, 235, 235), "xanh": (60, 140, 230)}
CACHE_DIR = "data/cache/daomo"
MONEY_FILE = "data/money/money.json"
_FONT_BOLD_CANDIDATES = [
    "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "modules/cache/font/BeVietnamPro-Bold.ttf",
    "assets/fonts/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf",
]
_FONT_SEMI_CANDIDATES = [
    "data/assets/fonts/BeVietnamPro-SemiBold.ttf",
    "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "modules/cache/font/BeVietnamPro-Regular.ttf",
    "assets/fonts/BeVietnamPro-SemiBold.ttf",
    "fonts/BeVietnamPro-Regular.ttf",
]
EMOJI_FONT_PATH = "modules/cache/font/NotoEmoji-Bold.ttf"
def _find_font_path(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    return None
_FONT_BOLD_PATH = _find_font_path(_FONT_BOLD_CANDIDATES)
_FONT_SEMI_PATH = _find_font_path(_FONT_SEMI_CANDIDATES)
def _bg_gradient(w, h, top, bot):
    img = Image.new("RGB", (w, h), top)
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        row = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = row
    return img
def _add_glow(img, center, radius, color, alpha=70):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(alpha * (1 - i / steps) ** 2)
        od.ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                   fill=color + (a,))
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"), (0, 0))
def _add_sparkles(img, rng, n, color=(255, 255, 255)):
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    for _ in range(n):
        x, y = rng.randint(0, w), rng.randint(0, h)
        r = rng.choice([1, 1, 1, 2])
        a = rng.randint(40, 150)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=color + (a,))
active_games = {}
def get_balance(author_id):
    data = load_json(MONEY_FILE, {})
    return data.get(str(author_id), 0)
def add_balance(author_id, amount):
    data = load_json(MONEY_FILE, {})
    key = str(author_id)
    data[key] = data.get(key, 0) + amount
    save_json(MONEY_FILE, data)
    return data[key]
def format_money(amount):
    return f"{amount:,.0f}".replace(",", ".")
def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def _build_mention(text, author_id, author_name):
    marker = f"@{author_name}"
    idx = text.find(marker)
    if idx == -1:
        return None
    offset = _utf16_len(text[:idx])
    length = _utf16_len(marker)
    return Mention(author_id, offset=offset, length=length, auto_format=False)
def get_user_name(self, user_id):
    try:
        return self.userName(user_id) or "Không xác định"
    except Exception:
        return 'Không xác định'
_FONT_SCAN_DIRS = [
    "/system/fonts/",
    "/usr/share/fonts/",
    "/data/data/com.termux/files/usr/share/fonts/",
]
def _scan_system_font(bold=True):
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        found_any = None
        try:
            for root, _dirs, files in os.walk(base):
                for fn in files:
                    if not fn.lower().endswith((".ttf", ".otf")):
                        continue
                    full = os.path.join(root, fn)
                    if bold and "bold" in fn.lower():
                        return full
                    if found_any is None:
                        found_any = full
        except Exception:
            continue
        if found_any:
            return found_any
    return None
def get_font(path, size):
    try:
        if path and os.path.exists(path):
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    sys_path = _scan_system_font(bold=True)
    if sys_path:
        try:
            return ImageFont.truetype(sys_path, size)
        except Exception:
            pass
    return ImageFont.load_default()
def get_emoji_font(size):
    return get_font(EMOJI_FONT_PATH, size)
def _char_font(ch, font, emoji_font):
    return emoji_font if ord(ch) > 10000 else font
def _measure_mixed(text, font, emoji_font):
    return sum(_char_font(ch, font, emoji_font).getlength(ch) for ch in text)
def draw_mixed_text(draw, xy, text, font, emoji_font, fill, anchor="mm"):
    total_w = _measure_mixed(text, font, emoji_font)
    ascent, descent = font.getmetrics()
    line_h = ascent + descent
    x, y = xy
    if anchor[0] == 'm':
        x -= total_w / 2
    elif anchor[0] == 'r':
        x -= total_w
    if len(anchor) > 1 and anchor[1] == 'm':
        y -= line_h / 2
    cx = x
    for ch in text:
        f = _char_font(ch, font, emoji_font)
        draw.text((cx, y), ch, font=f, fill=fill)
        cx += f.getlength(ch)
def _draw_dirt_texture(draw, x1, y1, x2, y2, seed):
    rnd = random.Random(seed)
    n_dots = rnd.randint(4, 7)
    for _ in range(n_dots):
        dx = rnd.randint(x1 + 10, x2 - 10)
        dy = rnd.randint(y1 + 10, y2 - 10)
        r = rnd.randint(3, 8)
        shade = rnd.randint(-25, 15)
        base = (139 + shade, 94 + shade, 60 + shade)
        base = tuple(max(0, min(255, c)) for c in base)
        draw.ellipse([dx - r, dy - r, dx + r, dy + r], fill=base)
def draw_board(game, output_path):
    cols = 9
    rows = 9
    cell = 62
    gap = 7
    header_h = 130
    pad_x = 40
    board_w = cell * cols + gap * (cols - 1)
    width = board_w + pad_x * 2
    board_h = cell * rows + gap * (rows - 1)
    height = header_h + board_h + 36
    img = _bg_gradient(width, height, (28, 20, 14), (14, 11, 9))
    rng = random.Random(7)
    _add_sparkles(img, rng, 70, color=(255, 220, 150))
    _add_glow(img, (width // 2, 50), 260, (255, 205, 40), alpha=45)
    draw = ImageDraw.Draw(img)
    font_title = get_font(_FONT_BOLD_PATH, 32)
    font_sub = get_font(_FONT_SEMI_PATH, 20)
    font_num = get_font(_FONT_BOLD_PATH, 20)
    font_icon = get_emoji_font(26)
    emoji_title = get_emoji_font(32)
    emoji_sub = get_emoji_font(20)
    draw_mixed_text(draw, (width // 2, 40), "⛏️ ĐÀO MỎ ⛏️", font_title, emoji_title, (255, 205, 40), anchor="mm")
    draw_mixed_text(
        draw, (width // 2, 82),
        f"💎 Phần thưởng: {format_money(game['reward_total'])} VNĐ",
        font_sub, emoji_sub, (225, 220, 210), anchor="mm"
    )
    revealed_safe = game["revealed_safe"]
    defused = game["defused_bombs"]
    exploded = game.get("exploded_tile")
    bomb_positions = game["bomb_positions"]
    game_over = game.get("status") in ("win", "lose", "stopped")
    for i in range(TOTAL_TILES):
        tile_num = i + 1
        r = i // cols
        c = i % cols
        x1 = pad_x + c * (cell + gap)
        y1 = header_h + r * (cell + gap)
        x2 = x1 + cell
        y2 = y1 + cell
        if tile_num == exploded:
            fill = (168, 32, 32)
            glow_c = (255, 90, 60)
        elif tile_num in defused:
            fill = (210, 168, 44)
            glow_c = (255, 220, 120)
        elif tile_num in revealed_safe:
            fill = (32, 150, 84)
            glow_c = (90, 235, 150)
        elif game_over and tile_num in bomb_positions:
            fill = (96, 42, 42)
            glow_c = None
        else:
            fill = (146, 98, 58)
            glow_c = None
        if glow_c:
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            _add_glow(img, (cx, cy), cell * 0.85, glow_c, alpha=55)
            draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([x1, y1, x2, y2], radius=10, fill=fill,
                                outline=(255, 255, 255, 40), width=1)
        if tile_num not in revealed_safe and tile_num not in defused and tile_num != exploded\
                and not (game_over and tile_num in bomb_positions):
            _draw_dirt_texture(draw, x1, y1, x2, y2, seed=tile_num * 7 + 1)
        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
        if tile_num == exploded:
            draw.text((cx, cy), "💥", font=font_icon, fill=(255, 255, 255), anchor="mm")
        elif tile_num in defused:
            draw.text((cx, cy), "🛡", font=font_icon, fill=(255, 255, 255), anchor="mm")
        elif tile_num in revealed_safe:
            draw.text((cx, cy), "✅", font=font_icon, fill=(255, 255, 255), anchor="mm")
        elif game_over and tile_num in bomb_positions:
            draw.text((cx, cy), "💣", font=font_icon, fill=(255, 255, 255), anchor="mm")
        else:
            draw.text((cx, cy), str(tile_num), fill=(255, 255, 255), font=font_num, anchor="mm")
    out_dir = os.path.dirname(output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    img.save(output_path, quality=95)
    return width, height
BOOM_IMAGE_DIR = "src/command/games/daomo/boom"
CAT_IMAGE_DIR = "src/command/games/daomo/bom_cat"
BOOM_IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
def _pick_image(folder):
    try:
        if not os.path.isdir(folder):
            return None
        files = [f for f in os.listdir(folder) if f.lower().endswith(BOOM_IMAGE_EXTS)]
        if not files:
            return None
        return os.path.join(folder, random.choice(files))
    except Exception:
        return None
def _game_key(thread_id, author_id):
    return f"{thread_id}:{author_id}"
def _new_game():
    positions = list(range(1, TOTAL_TILES + 1))
    random.shuffle(positions)
    bomb_positions = set(positions[:TOTAL_BOMBS])
    return {
        "bomb_positions": bomb_positions,
        "revealed_safe": set(),
        "defused_bombs": set(),
        "exploded_tile": None,
        "reward_total": 0,
        "status": "playing",
        "pending_bomb_tile": None,
        "safe_wire": None,
        "created_at": time.time(),
    }
def _send_board(self, game, threadId, type, author_id, author_name, caption_text):
    out_path = os.path.join(CACHE_DIR, f"board_{threadId}_{author_id}_{int(time.time()*1000)}.jpg")
    w, h = draw_board(game, out_path)
    mention = _build_mention(caption_text, author_id, author_name)
    msg = Message(text=f"{caption_text}", mention=mention)
    try:
        self.sendLocalImage(out_path, threadId, type, width=w, height=h, message=msg)
    finally:
        try:
            os.remove(out_path)
        except Exception:
            pass
def _send_defuse_image(self, data, threadId, type, author_id, author_name):
    text = (
        f"💣@{author_name} đã đụng bom!\n\n"
        f"Chọn 1 sợi để gỡ:\n"
        f".daomo cat [đỏ | trắng | xanh]\n"
        f"⚠️ Chỉ có 1 sợi an toàn (tỉ lệ 1/3)"
    )
    mention = _build_mention(text, author_id, author_name)
    msg = Message(text=text, mention=mention)
    img_path = _pick_image(CAT_IMAGE_DIR)
    if not img_path:
        print(f"[daomo] Chưa có ảnh cắt dây nào trong {CAT_IMAGE_DIR}/ — gửi tạm bằng chữ.")
        self.replyMessage(msg, data, threadId, type)
        return
    try:
        with Image.open(img_path) as im:
            w, h = im.size
        self.sendLocalImage(img_path, threadId, type, width=w, height=h, message=msg)
    except Exception as e:
        print(f"[daomo] Lỗi đọc/gửi ảnh cắt dây ({img_path}): {e}")
        self.replyMessage(msg, data, threadId, type)
def _send_explosion(self, data, threadId, type, author_id, author_name, tile_num, caption_text):
    img_path = _pick_image(BOOM_IMAGE_DIR)
    mention = _build_mention(caption_text, author_id, author_name)
    lucky_line = "🍀 CHÚC ÔNG CHỦ MAY MẮN NHÉ 🍀"
    style = None
    idx = caption_text.find(lucky_line)
    if idx >= 0:
        bold = MessageStyle(idx, len(lucky_line), style="bold", auto_format=False)
        color = MessageStyle(idx, len(lucky_line), style="color", color="ffcc00", auto_format=False)
        style = MultiMsgStyle([bold, color])
    msg = Message(text=caption_text, mention=mention, style=style)
    if not img_path:
        print(f"[daomo] Chưa có ảnh nổ bom nào trong {BOOM_IMAGE_DIR}/ — gửi tạm bằng chữ.")
        self.replyMessage(msg, data, threadId, type)
        return
    try:
        with Image.open(img_path) as im:
            w, h = im.size
        self.sendLocalImage(img_path, threadId, type, width=w, height=h, message=msg)
    except Exception as e:
        print(f"[daomo] Lỗi đọc/gửi ảnh nổ bom ({img_path}): {e}")
        self.replyMessage(msg, data, threadId, type)
def handle_daomo_command(self, message, data, userId, threadId, type):
    raw = getattr(message, "text", "") or ""
    parts = raw.strip().split()
    threadId = str(threadId)
    author_id = str(userId)
    key = _game_key(threadId, author_id)
    author_name = get_user_name(self, author_id)
    sub = parts[1].lower() if len(parts) > 1 else ""
    if sub == "stop":
        game = active_games.get(key)
        if not game or game.get("status") in ("win", "lose", "stopped"):
            self.replyMessageStyle("ℹ️ Bạn không có ván đào mỏ nào đang chơi.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        game["status"] = "stopped"
        active_games.pop(key, None)
        self.replyMessageStyle((
                f"🛑 Đã hủy ván đào mỏ.\n"
                f"💰 Thưởng đã giữ lại: {format_money(game['reward_total'])} VNĐ"
            ), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "cat":
        game = active_games.get(key)
        if not game or game.get("status") != "awaiting_defuse":
            self.replyMessageStyle("⚠️ Bạn không có bom nào cần gỡ lúc này.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if len(parts) < 3:
            self.replyMessageStyle(f"⚠️ Cú pháp: {getattr(self, 'prefix', '.')}daomo cat [đỏ/trắng/xanh]", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        choice = parts[2].lower()
        if choice not in WIRE_COLORS:
            self.replyMessageStyle("⚠️ Chỉ chọn 1 trong 3: đỏ, trắng, xanh.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        bomb_tile = game["pending_bomb_tile"]
        if choice == game["safe_wire"]:
            game["defused_bombs"].add(bomb_tile)
            game["status"] = "playing"
            game["pending_bomb_tile"] = None
            game["safe_wire"] = None
            remaining_safe = SAFE_TILES - len(game["revealed_safe"])
            caption = (
                f"✅@{author_name} Gỡ bom thành công! 🛡️\n"
                f"Còn {remaining_safe} ô an toàn nữa là thắng.\n"
                f"💰 Phần thưởng hiện tại: {format_money(game['reward_total'])} VNĐ"
            )
            _send_board(self, game, threadId, type, author_id, author_name, caption)
        else:
            game["status"] = "lose"
            game["exploded_tile"] = bomb_tile
            active_games.pop(key, None)
            caption = (
                f"@{author_name}\n"
                f"Ván đào mỏ kết thúc.\n"
                f"💰 Thưởng đã giữ lại: {format_money(game['reward_total'])} VNĐ\n"
                f"🍀 CHÚC ÔNG CHỦ MAY MẮN NHÉ 🍀"
            )
            _send_explosion(self, data, threadId, type, author_id, author_name, bomb_tile, caption)
        return
    if sub.isdigit():
        game = active_games.get(key)
        if not game or game.get("status") not in ("playing",):
            self.replyMessageStyle(f"⚠️ Bạn chưa có ván đào mỏ nào đang chơi. Gõ '{getattr(self, 'prefix', '.')}daomo' để tạo bàn mới.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        tile_num = int(sub)
        if tile_num < 1 or tile_num > TOTAL_TILES:
            self.replyMessageStyle(f"⚠️ Ô không hợp lệ. Chọn từ 1 đến {TOTAL_TILES}.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if tile_num in game["revealed_safe"] or tile_num in game["defused_bombs"]:
            self.replyMessageStyle("⚠️ Ô này đã được đào rồi, chọn ô khác.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if tile_num in game["bomb_positions"]:
            game["status"] = "awaiting_defuse"
            game["pending_bomb_tile"] = tile_num
            game["safe_wire"] = random.choice(WIRE_COLORS)
            _send_defuse_image(self, data, threadId, type, author_id, author_name)
            return
        game["revealed_safe"].add(tile_num)
        step_index = len(game["revealed_safe"]) - 1
        reward = STEP_REWARDS[min(step_index, len(STEP_REWARDS) - 1)]
        game["reward_total"] += reward
        new_balance = add_balance(author_id, reward)
        if len(game["revealed_safe"]) >= SAFE_TILES:
            game["status"] = "win"
            active_games.pop(key, None)
            caption = (
                f"🎉@{author_name} ĐÀO ĐỦ {SAFE_TILES} Ô AN TOÀN — THẮNG TUYỆT ĐỐI! 🎉\n"
                f"💰 Phần thưởng: +{format_money(reward)} VNĐ\n"
                f"💳 Tổng thưởng ván này: {format_money(game['reward_total'])} VNĐ\n"
                f"💵 Số dư: {format_money(new_balance)} VNĐ"
            )
        else:
            remaining_safe = SAFE_TILES - len(game["revealed_safe"])
            caption = (
                f"✅@{author_name} {remaining_safe} ô an toàn nữa là thắng\n"
                f"💰 Phần thưởng: +{format_money(reward)} VNĐ\n"
                f"💳 Số dư: {format_money(new_balance)} VNĐ"
            )
        _send_board(self, game, threadId, type, author_id, author_name, caption)
        return
    existing = active_games.get(key)
    if existing and existing.get("status") in ("playing", "awaiting_defuse"):
        if existing.get("status") == "awaiting_defuse":
            self.replyMessageStyle((
                    "⚠️ Bạn đang đụng bom, phải cắt dây trước!\n"
                    f"Cú pháp: {getattr(self, 'prefix', '.')}daomo cat [đỏ/trắng/xanh]"
                ), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        remaining_safe = SAFE_TILES - len(existing["revealed_safe"])
        caption = (
            f"ℹ️@{author_name} Bạn đang có ván đào mỏ dở dang.\n"
            f"Còn {remaining_safe} ô an toàn nữa là thắng.\n"
            f"💰 Phần thưởng hiện tại: {format_money(existing['reward_total'])} VNĐ\n\n"
            f".daomo <ô 1-10> để đào\n"
            f".daomo stop để hủy ván"
        )
        _send_board(self, existing, threadId, type, author_id, author_name, caption)
        return
    game = _new_game()
    active_games[key] = game
    caption = (
        f"⛏️@{author_name}\n"
        f"⛏️ Bàn đào mỏ đã được tạo!\n\n"
        f"💣 Có {TOTAL_BOMBS} quả bom trong {TOTAL_TILES} ô đất.\n"
        f"🔓 Tìm đủ {SAFE_TILES} ô an toàn để thắng.\n\n"
        f".daomo <ô 1-10> để đào\n"
        f".daomo cat <đỏ/trắng/xanh> nếu gặp bom\n"
        f".daomo stop để hủy ván"
    )
    _send_board(self, game, threadId, type, author_id, author_name, caption)
dependencies = {
    "name": "daomo",
    "permission": PermissionLevel.USER.value,
    "cooldown": 0,
    "description": "Game Đào Mỏ - đào 8 ô an toàn tránh 2 quả bom, đụng bom thì cắt dây gỡ bom.",
    "alias": ["daomo"],
    "main": handle_daomo_command,
}