from app.core.index import *
import os
import time
import threading
import requests
from PIL import Image, ImageDraw, ImageFont
CACHE_PATH = "modules/cache"
FONT_PATH = os.path.join(CACHE_PATH, "font", "BeVietnamPro-Bold.ttf")
def _font(size):
    try:
        return ImageFont.truetype(FONT_PATH, size)
    except Exception:
        try:
            return ImageFont.truetype("arial.ttf", size)
        except Exception:
            return ImageFont.load_default()
def _fetch_gold_data():
    try:
        r = requests.get(
            "https://sjc.com.vn/GoldPrice/Services/PriceService.ashx",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            timeout=10,
        )
        res = r.json()
        if res.get("success") and res.get("data"):
            latest = res.get("latestDate") or time.strftime("%H:%M - %d/%m/%Y")
            raw_list = res["data"]
            hcm = [it for it in raw_list if "hồ chí minh" in str(it.get("BranchName", "")).lower()]
            source = hcm if hcm else raw_list
            seen = set()
            items = []
            for it in source:
                tname = str(it.get("TypeName") or "Vàng SJC").strip()
                if tname in seen:
                    continue
                seen.add(tname)
                items.append({
                    "type": tname,
                    "buy": str(it.get("Buy") or "0"),
                    "sell": str(it.get("Sell") or "0"),
                })
                if len(items) >= 8:
                    break
            if items:
                return latest, items
    except Exception:
        pass
    try:
        url = "https://api.web2m.com/historygold/sjc"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=6).json()
        if res.get("status") and res.get("data"):
            return time.strftime("%H:%M - %d/%m/%Y"), res["data"][:8]
    except Exception:
        pass
    try:
        url_backup = "https://api.giavang.net/api/v1/gold-prices/sjc"
        res = requests.get(url_backup, timeout=6).json()
        if res:
            return time.strftime("%H:%M - %d/%m/%Y"), res[:8]
    except Exception:
        pass
    return None, None
def _make_square(img, bg_color=(20, 20, 20)):
    w, h = img.size
    side = max(w, h) + 60
    new_img = Image.new("RGB", (side, side), bg_color)
    new_img.paste(img, ((side - w) // 2, (side - h) // 2))
    return new_img
def _draw_gold_image(updated_time, data):
    W = 980
    row_h = 54
    H = 225 + len(data) * row_h + 64
    img = Image.new("RGB", (W, H), (18, 20, 28))
    draw = ImageDraw.Draw(img)
    f_title   = _font(40)
    f_header  = _font(23)
    f_content = _font(22)
    f_sub     = _font(19)
    draw.rectangle([0, 0, W, 102], fill=(245, 194, 42))
    draw.text((38, 28), "BẢNG GIÁ VÀNG SJC HÔM NAY", fill=(18, 20, 28), font=f_title)
    draw.text((38, 120), f"Cập nhật: {updated_time}", fill=(180, 190, 210), font=f_sub)
    y = 166
    draw.text((38, y),  "LOẠI VÀNG", fill=(250, 204, 21), font=f_header)
    draw.text((590, y), "MUA VÀO",   fill=(250, 204, 21), font=f_header)
    draw.text((785, y), "BÁN RA",    fill=(250, 204, 21), font=f_header)
    draw.line([(38, y + 38), (W - 38, y + 38)], fill=(64, 72, 92), width=2)
    y += 50
    for idx, item in enumerate(data):
        if idx % 2 == 0:
            draw.rounded_rectangle([28, y - 6, W - 28, y + row_h - 10], radius=8, fill=(28, 32, 44))
        name = str(item.get("type", "SJC")).strip()
        if len(name) > 40:
            name = name[:39] + "…"
        buy  = str(item.get("buy", "0"))
        sell = str(item.get("sell", "0"))
        draw.text((38, y + 6),  name, fill=(245, 247, 255), font=f_content)
        draw.text((590, y + 6), buy,  fill=(74, 222, 128),  font=f_content)
        draw.text((785, y + 6), sell, fill=(251, 146, 60),  font=f_content)
        y += row_h
    draw.text((38, H - 42), "Đơn vị: nghìn đồng / lượng (Nguồn: SJC)", fill=(140, 152, 175), font=f_sub)
    return img
def GiaVangCommand(self, message, data, userId, threadId, type):
    self.sendReaction(data, "💰", threadId, type, 100000000)
    self.replyMessageStyle(
        "🔍 Đang quét dữ liệu từ sàn SJC...", data, threadId, type,
        color="yl", title="GIÁ VÀNG", userId=userId,
    )
    def process():
        path = None
        try:
            updated_time, gold_data = _fetch_gold_data()
            if not gold_data:
                self.replyMessageStyle(
                    "❌ Hiện tại máy chủ SJC và các nguồn dự phòng đều đang bảo trì. "
                    "Bạn vui lòng thử lại sau 5-10 phút!",
                    data, threadId, type, color="r", title="GIÁ VÀNG", userId=userId,
                )
                return
            img = _draw_gold_image(updated_time, gold_data)
            os.makedirs(CACHE_PATH, exist_ok=True)
            path = os.path.join(CACHE_PATH, f"giavang_{int(time.time())}.png")
            img.save(path)
            self.sendLocalImage(
                path, threadId, type,
                width=img.width, height=img.height,
                message=Message(text=f"💰 Giá vàng SJC cập nhật lúc {updated_time}"),
                ttl=120000,
            )
        except Exception as e:
            logger.errorw(f"[GIAVANG] Lỗi tạo/gửi ảnh giá vàng: {e}")
            self.replyMessageStyle(
                f"❌ Có lỗi khi lấy giá vàng: {e}",
                data, threadId, type, color="r", title="GIÁ VÀNG", userId=userId,
            )
        finally:
            try:
                if path and os.path.exists(path):
                    os.remove(path)
            except Exception:
                pass
    threading.Thread(target=process, daemon=True).start()
dependencies = {
    "name":        "giavang",
    "permission":  PermissionLevel.USER.value,
    "cooldown":    8,
    "description": "Xem giá vàng SJC hôm nay (dạng ảnh)",
    "alias":       ["vang"],
    "main":        GiaVangCommand,
}