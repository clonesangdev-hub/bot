from app.core.index import *
from src.services.pillow.stickerCore import (
    MaxStickerSize, GetMediaWh,
    CreateStickerUrl,
    CreateStickerLegoUrl,
)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, json, math, uuid
import urllib.request
import urllib.parse

_MEDIA_URL_KEYS = (
    "hdUrl",
    "href",
    "oriUrl",
    "normalUrl",
    "rawUrl",
    "staticImgUrl",
    "animationImgUrl",
    "url",
    "thumbUrl",
    "thumb",
)

def _url_from_mapping(obj):
    if obj is None:
        return ""
    if isinstance(obj, str):
        s = obj.strip()
        if not s or s[0] not in ("{", "["):
            return ""
        try:
            obj = json.loads(s)
        except Exception:
            return ""
    if isinstance(obj, list):
        for item in obj:
            u = _url_from_mapping(item)
            if u:
                return u
        return ""
    mapping = None
    if isinstance(obj, dict):
        mapping = obj
    else:
        extracted = {}
        for k in _MEDIA_URL_KEYS + ("params",):
            v = getattr(obj, k, None)
            if v is not None:
                extracted[k] = v
        if extracted:
            mapping = extracted
    if not mapping:
        return ""
    for k in _MEDIA_URL_KEYS:
        val = mapping.get(k)
        if isinstance(val, str):
            val_s = val.strip()
            if val_s.startswith(("http://", "https://")):
                return val_s
    params = mapping.get("params")
    if params:
        if isinstance(params, str):
            ps = params.strip()
            if ps and ps[0] in ("{", "["):
                try:
                    params = json.loads(ps)
                except Exception:
                    params = None
            else:
                params = None
        if isinstance(params, (dict, list)):
            u = _url_from_mapping(params)
            if u:
                return u
    return ""

def _extract_media_url(data):
    url = ""
    msg_type = (getattr(data, "msgType", "") or "").lower()
    if msg_type != "chat.recommended":
        url = _url_from_mapping(getattr(data, "content", None))
    if not url:
        url = _url_from_mapping(getattr(data, "attach", None))
    if not url:
        quote = getattr(data, "quote", None)
        if quote:
            url = _url_from_mapping(getattr(quote, "attach", None))
            if not url:
                url = _url_from_mapping(getattr(quote, "content", None))
    if not url:
        return ""
    url = urllib.parse.unquote(str(url).replace("\\/", "/"))
    url = url.replace("/jxl", "/jpg").replace(".jxl", ".jpg")
    return url
STK_LIST_DIR = "data/assets/sticker_lists"
os.makedirs(STK_LIST_DIR, exist_ok=True)
def _list_path(threadId):
    return os.path.join(STK_LIST_DIR, f"{threadId}.json")
def _load_list(threadId):
    p = _list_path(threadId)
    if os.path.exists(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []
def _save_list(threadId, lst):
    with open(_list_path(threadId), "w", encoding="utf-8") as f:
        json.dump(lst, f, ensure_ascii=False)
COLS        = 5
THUMB_SIZE  = 180
GAP         = 12
HEADER_H    = 90
BG_COLOR    = (0, 0, 0)
NUM_COLOR   = (255, 215, 60)
def _make_list_image(items, title="STICKER LIST"):
    rows = math.ceil(len(items) / COLS) if items else 1
    W = COLS * (THUMB_SIZE + GAP) + GAP
    H = HEADER_H + rows * (THUMB_SIZE + GAP) + GAP
    img = Image.new("RGBA", (W, H), BG_COLOR + (255,))
    draw = ImageDraw.Draw(img)
    font_title = _pick_font(48)
    tw = draw.textlength(title, font=font_title)
    draw.text(((W - tw) // 2, (HEADER_H - 48) // 2), title, fill=(255, 255, 255), font=font_title)
    font_num = _pick_font(20)
    for i, item in enumerate(items):
        row = i // COLS
        col = i % COLS
        x = GAP + col * (THUMB_SIZE + GAP)
        y = HEADER_H + GAP + row * (THUMB_SIZE + GAP)
        thumb = None
        url = item.get("url", "")
        if url:
            try:
                import io
                with urllib.request.urlopen(url, timeout=6) as resp:
                    data_bytes = resp.read()
                thumb_raw = Image.open(io.BytesIO(data_bytes)).convert("RGBA")
                thumb_raw.thumbnail((THUMB_SIZE, THUMB_SIZE), Image.LANCZOS)
                thumb = thumb_raw
            except Exception:
                thumb = None
        if thumb:
            tx = x + (THUMB_SIZE - thumb.width)  // 2
            ty = y + (THUMB_SIZE - thumb.height) // 2
            img.paste(thumb, (tx, ty), thumb)
        num_txt = str(i + 1)
        draw.rectangle([x+4, y+4, x+4+24, y+4+22], fill=(0, 0, 0, 190))
        draw.text((x+7, y+5), num_txt, fill=NUM_COLOR, font=font_num)
    return img
STK_W, STK_H = 512, 512
MARGIN_X = 30
TEXT_SPEED = 14
FPS_TEXT = 30
DURATION_S = 6
_TEXT_PRESETS = [
    ((180, 100, 255), (80, 0, 160)),
    ((80,  200, 255), (0,  80, 180)),
    ((255, 80,  80),  (160, 0,  0)),
    ((80,  255, 150), (0,  160, 60)),
    ((255, 200, 50),  (180, 100, 0)),
]
def _draw_glowing_text(draw, text, x, y, font, text_color, shadow_color, glow_radius=8):
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            if dx == 0 and dy == 0: continue
            draw.text((x + dx, y + dy), text, font=font, fill=shadow_color + (120,))
    draw.text((x, y), text, font=font, fill=text_color + (255,))
def _pick_font(size):
    candidates = [
        "assets/font/OpenSans-Bold.ttf",
        "assets/font/OpenSans-Regular.ttf",
        "assets/font/BeVietnamPro-Bold.ttf",
        "/system/fonts/NotoSansCJK-Bold.ttc",
        "/system/fonts/DroidSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/data/fonts/DroidSans-Bold.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()
def CreateTextSticker(text, outputPath, preset_idx=0):
    txt_color, shd_color = _TEXT_PRESETS[preset_idx % len(_TEXT_PRESETS)]
    total_frames = FPS_TEXT * DURATION_S
    size = (STK_W, STK_H)
    lines = text.split("\n") or [""]
    max_len = max((len(ln) for ln in lines), default=0)
    if max_len <= 8:
        font_size = 96
    elif max_len <= 16:
        font_size = 72
    elif max_len <= 32:
        font_size = 52
    else:
        font_size = 38
    font = _pick_font(font_size)
    dummy = Image.new("RGBA", size)
    dd = ImageDraw.Draw(dummy)
    line_heights = []
    line_widths  = []
    for ln in lines:
        bbox = dd.textbbox((0, 0), ln, font=font)
        line_widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])
    total_text_h = sum(line_heights) + (len(lines) - 1) * 10
    line_y_start = (STK_H - total_text_h) // 2
    visible_w = STK_W - MARGIN_X * 2
    frames = []
    for f in range(total_frames):
        frame = Image.new("RGBA", size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(frame)
        cur_y = line_y_start
        for li, ln in enumerate(lines):
            lw = line_widths[li]
            lh = line_heights[li]
            travel = lw - visible_w
            if travel > 0:
                cycle_frames = max(2, int(travel / TEXT_SPEED))
                offset = int((f % cycle_frames) / cycle_frames * travel)
                text_x = MARGIN_X - offset
            else:
                text_x = (STK_W - lw) // 2
            _draw_glowing_text(
                draw, ln,
                text_x, cur_y,
                font, txt_color, shd_color,
            )
            cur_y += lh + 10
        frames.append(frame)
    frames[0].save(
        outputPath,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=int(1000 / FPS_TEXT),
        loop=0,
        quality=85,
        minimize_size=False,
        lossless=False,
    )
def StickerCommand(self, message, data, userId, threadId, type):
    p   = self.prefix
    c   = self.commandName
    cmd = f"{p}{c}"
    Help = (
        f"📌 Tạo sticker từ ảnh, GIF, video\n"
        f"Cách dùng: Gửi ảnh/GIF/video kèm mô tả {cmd} HOẶC reply ảnh/GIF/video rồi gõ {cmd}\n\n"
        f"Hỗ trợ định dạng:\n"
        f"• Ảnh: JPG, PNG, GIF, WEBP, BMP, SVG, HEIC...\n"
        f"• Video: MP4, WEBM, AVI, MOV, MKV, FLV, 3GP...\n"
        f"• TikTok (tự động nhận diện)\n\n"
        f"Tùy chọn:\n"
        f"  {cmd} nbg/nobg/xp  - Xóa phông nền\n"
        f"  {cmd} cat/crop/full - Crop to fill\n"
        f"  {cmd} sqr          - Sticker vuông\n"
        f"  {cmd} spin         - Sticker xoay\n"
        f"  {cmd} pixel [4-32] - Hiệu ứng Lego 3D\n"
        f"  {cmd} [1-100]      - Bo góc\n"
        f"  {cmd} -scale=0.5   - Thu nhỏ ảnh (0.5–1.0)\n\n"
        f"Danh sách sticker:\n"
        f"  {cmd} list [threadId] - Xem danh sách\n"
        f"  {cmd} add [tên]       - Thêm sticker vào list (quote sticker)\n"
        f"  {cmd} [số]            - Gửi sticker trong list\n\n"
        f"Sticker chữ:\n"
        f"  {cmd} text <nội dung> - Tạo sticker chữ chạy\n"
        f"  {cmd} vd <nội dung>   - (Bí danh của text)\n"
        f"  {cmd} text <nội dung> -c[0-4] - Đổi màu"
    )
    raw_text = (message.text or "").strip()
    tokens   = raw_text.split()
    args = tokens[1:]
    if args and args[0].lower() in ("text", "vd", "txt"):
        color_idx = 0
        remaining = []
        for a in args[1:]:
            if a.lower().startswith("-c") and a[2:].isdigit():
                color_idx = int(a[2:])
            else:
                remaining.append(a)
        sticker_text = " ".join(remaining).strip()
        if not sticker_text:
            return self.replyMessageStyle(
                f"Thiếu nội dung!\nDùng: {cmd} text <nội dung>",
                data, threadId, type,
                color="yl", title="STICKER TEXT", userId=userId,
            )
        outpath = f"data/assets/cache/sticker/text_stk_{uuid.uuid4().hex[:10]}.webp"
        os.makedirs(os.path.dirname(outpath), exist_ok=True)
        try:
            CreateTextSticker(sticker_text, outpath, preset_idx=color_idx)
            uploadId = self._state.user_id
            r   = self._uploadAttachment(outpath, uploadId, ThreadType.USER)
            url = r["fileUrl"] + f"?kefl=stk_{uuid.uuid4().hex[:8]}.webp"
            w, h = GetMediaWh(outpath)
            self.sendCustomSticker(
                staticImgUrl=url, animationImgUrl=url,
                threadId=threadId, threadType=type,
                width=w, height=h, ttl=3600000, ai=True,
            )
        except Exception as e:
            logger.errorw(f"sticker text error: {e}")
            self.replyMessageStyle(
                f"Tạo sticker chữ thất bại: {e}",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        finally:
            try: os.remove(outpath)
            except Exception: pass
        return
    if args and args[0].lower() == "list":
        target_thread = args[1] if len(args) > 1 else threadId
        lst = _load_list(target_thread)
        if not lst:
            return self.replyMessageStyle(
                f"Danh sách sticker của nhóm này đang trống.\n"
                f"Dùng {cmd} add [tên] (quote sticker) để thêm vào!",
                data, threadId, type,
                color="yl", title="STICKER LIST", userId=userId,
            )
        out_img = f"data/assets/cache/sticker/list_preview_{uuid.uuid4().hex[:10]}.jpg"
        os.makedirs(os.path.dirname(out_img), exist_ok=True)
        try:
            grid = _make_list_image(lst, title="STICKER LIST")
            grid.convert("RGB").save(out_img, "JPEG", quality=92)
            self.sendLocalImage(
                out_img,
                threadId=threadId, threadType=type,
                message=Message(
                    text=f"📋 Danh sách {len(lst)} sticker — dùng {cmd} [số] để gửi"
                ),
            )
        except Exception as e:
            logger.errorw(f"sticker list error: {e}")
            self.replyMessageStyle(
                f"Lỗi tạo preview: {e}",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        finally:
            try: os.remove(out_img)
            except Exception: pass
        return
    if args and args[0].lower() == "add":
        quote = getattr(data, "quote", None)
        raw_attach = getattr(quote, "attach", None) if quote else None
        if not raw_attach:
            return self.replyMessageStyle(
                f"Quote một sticker để thêm vào danh sách!",
                data, threadId, type,
                color="yl", title="STICKER ADD", userId=userId,
            )
        try:
            q_attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
            if isinstance(q_attach, list):
                q_attach = q_attach[0] if q_attach else {}
            if not isinstance(q_attach, dict):
                q_attach = {}
        except Exception as e:
            logger.errorw(f"sticker add parse error: {e}")
            q_attach = {}
        stk_url = (
            q_attach.get("staticImgUrl")
            or q_attach.get("animationImgUrl")
            or q_attach.get("hdUrl")
            or q_attach.get("href")
            or q_attach.get("url")
            or q_attach.get("thumb")
            or ""
        )
        if not stk_url:
            return self.replyMessageStyle(
                "Không lấy được URL sticker. Hãy quote đúng một sticker!",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        try:
            stk_url = urllib.parse.unquote(str(stk_url).replace("\\/", "/"))
            label   = " ".join(args[1:]).strip() or f"sticker {len(_load_list(threadId)) + 1}"
            lst = _load_list(threadId)
            if any(item.get("url") == stk_url for item in lst):
                return self.replyMessageStyle(
                    "Sticker này đã có trong danh sách rồi!",
                    data, threadId, type,
                    color="yl", title="STICKER ADD", userId=userId,
                )
            lst.append({"url": stk_url, "label": label})
            _save_list(threadId, lst)
            self.replyMessageStyle(
                f"✅ Đã thêm sticker #{len(lst)} vào danh sách!\n"
                f"Tên: {label}\n"
                f"Dùng {cmd} {len(lst)} để gửi · {cmd} list để xem tất cả",
                data, threadId, type,
                color="g", title="STICKER ADD", userId=userId,
            )
        except Exception as e:
            logger.errorw(f"sticker add error: {e}")
            self.replyMessageStyle(
                f"Thêm sticker thất bại: {e}",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        return
    imageUrl = _extract_media_url(data)
    if args and args[0].isdigit() and not imageUrl:
        idx = int(args[0]) - 1
        lst = _load_list(threadId)
        if not lst:
            return self.replyMessageStyle(
                f"Danh sách trống! Dùng {cmd} add để thêm sticker.",
                data, threadId, type,
                color="yl", title="STICKER LIST", userId=userId,
            )
        if idx < 0 or idx >= len(lst):
            return self.replyMessageStyle(
                f"Số thứ tự không hợp lệ. Danh sách có {len(lst)} sticker (1–{len(lst)}).",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        item = lst[idx]
        stk_url = item.get("url", "")
        outpath = f"data/assets/cache/sticker/resend_{idx}_{uuid.uuid4().hex[:10]}.webp"
        try:
            os.makedirs(os.path.dirname(outpath), exist_ok=True)
            urllib.request.urlretrieve(stk_url, outpath)
            uploadId = self._state.user_id
            r   = self._uploadAttachment(outpath, uploadId, ThreadType.USER)
            url = r["fileUrl"] + f"?kefl=stk_{uuid.uuid4().hex[:8]}.webp"
            w, h = GetMediaWh(outpath)
            self.sendCustomSticker(
                staticImgUrl=url, animationImgUrl=url,
                threadId=threadId, threadType=type,
                width=w, height=h, ttl=3600000,
            )
        except Exception as e:
            logger.errorw(f"sticker resend error: {e}")
            self.replyMessageStyle(
                f"Gửi sticker #{idx+1} thất bại: {e}",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        finally:
            try: os.remove(outpath)
            except Exception: pass
        return
    spin          = False
    sqr           = False
    pixel         = False
    blockSize     = 14
    radiusPercent = 0
    scaleFactor   = 1.0
    sqrDefaultR   = 20
    fps           = 30
    scale         = MaxStickerSize
    seconds       = 30
    q             = 95
    spinFps       = 60
    spinSeconds   = 6
    prev_pixel = False
    for part in args:
        pl = part.lower()
        if pl == "spin":
            spin = True
            radiusPercent = 100
            prev_pixel = False
            continue
        if pl in ("sqr", "cat", "crop", "full"):
            sqr = True
            prev_pixel = False
            continue
        if pl in ("pixel", "lego", "pxl"):
            pixel = True
            prev_pixel = True
            continue
        if pl.startswith("-scale=") or pl.startswith("scale="):
            try:
                v = float(pl.split("=", 1)[1])
                if v > 1.0: v = v / 100.0
                if 0.5 <= v <= 1.0: scaleFactor = v
            except Exception:
                pass
            prev_pixel = False
            continue
        if pl.isdigit():
            v = int(pl)
            if prev_pixel and 4 <= v <= 32:
                blockSize = v
            elif 1 <= v <= 100:
                radiusPercent = v
            prev_pixel = False
            continue
        prev_pixel = False
    if sqr:
        if radiusPercent == 100: radiusPercent = 0
        if radiusPercent == 0:   radiusPercent = sqrDefaultR
    if not imageUrl:
        if getattr(data, "quote", None):
            return self.replyMessageStyle(
                "Không lấy được link ảnh/GIF/video từ tin nhắn được reply.",
                data, threadId, type,
                color="r", title="ERROR", userId=userId,
            )
        return self.replyMessageStyle(
            Help, data, threadId, type,
            color="yl", title="STICKER", userId=userId,
        )
    outputPath = f"data/assets/cache/sticker/sticker_{uuid.uuid4().hex[:10]}.webp"
    os.makedirs("data/assets/cache/sticker", exist_ok=True)
    try:
        if pixel:
            CreateStickerLegoUrl(
                imageUrl, outputPath,
                blockSize=blockSize,
                maxSize=MaxStickerSize,
                radiusPercent=radiusPercent,
                fps=fps, scale=scale, seconds=seconds, q=q,
            )
        else:
            CreateStickerUrl(
                imageUrl, outputPath,
                maxSize=MaxStickerSize,
                radiusPercent=radiusPercent,
                spin=spin,
                fps=fps, scale=scale, seconds=seconds, q=q,
                spinFps=spinFps, spinSeconds=spinSeconds,
                sqr=sqr, scaleFactor=scaleFactor,
            )
        uploadId = self._state.user_id
        r   = self._uploadAttachment(outputPath, uploadId, ThreadType.USER)
        url = r["fileUrl"] + f"?kefl=stk_{uuid.uuid4().hex[:8]}.webp"
        w, h = GetMediaWh(outputPath)
        self.sendCustomSticker(
            staticImgUrl=url, animationImgUrl=url,
            threadId=threadId, threadType=type,
            width=w, height=h, ttl=3600000, ai=True,
        )
    except Exception as e:
        logger.errorw(f"sticker error: {e}")
        self.replyMessageStyle(
            f"Tạo sticker thất bại: {e}",
            data, threadId, type,
            color="r", title="ERROR", userId=userId,
        )
    finally:
        try: os.remove(outputPath)
        except Exception: pass
dependencies = {
    "name":        "stk",
    "alias":       ["stk", "sticker"],
    "permission":  0,
    "cooldown":    3,
    "description": "Tạo sticker | Danh sách | Sticker chữ animation",
    "main":        StickerCommand,
}