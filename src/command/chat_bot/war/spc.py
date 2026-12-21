from app.core.index import *
import threading
import time
import re
from src.command.chat_bot.Scold import get_list_files, load_ngon
SPC_MAX_COUNT     = 999999
SPC_DEFAULT_SPEED = 0.1
SPC_MIN_DELAY     = 0
_DELAY_RE = re.compile(r"-delay\s*([0-9]*\.?[0-9]+)", re.IGNORECASE)
def _pick_qr_url(qr_result, uid, _depth=0):
    if isinstance(qr_result, str) and qr_result.startswith("http"):
        return qr_result
    if not isinstance(qr_result, dict) or _depth > 4:
        return None
    for key in (str(uid), "qrLink", "qr_link", "qrcode", "qrCode", "link", "url"):
        v = qr_result.get(key)
        found = _pick_qr_url(v, uid, _depth + 1)
        if found:
            return found
    for v in qr_result.values():
        found = _pick_qr_url(v, uid, _depth + 1)
        if found:
            return found
    return None
def _resolve_target_uid(self, data, userId):
    uids = extractUids(data) or []
    if uids:
        return str(uids[0])
    quote = getattr(data, "quote", None)
    owner_id = getattr(quote, "ownerId", None) if quote else None
    if owner_id:
        return str(owner_id)
    return str(userId)
def _load_spc_texts(file_idx):
    files = get_list_files()
    if not files:
        return None, "Kho modules/scold/ chưa có file nào. Dùng {prefix}scold create <tên> để tạo."
    idx = file_idx - 1
    if idx < 0 or idx >= len(files):
        return None, f"Số file không hợp lệ (kho hiện có {len(files)} file). Gõ {{prefix}}scold list để xem."
    file_name = files[idx]
    lines = [l for l in load_ngon(file_name) if (l or "").strip()]
    if not lines:
        return None, f"File '{file_name}' không có dòng nội dung nào."
    return lines, file_name
def _parse_args(args):
    joined = " ".join(args)
    speed = SPC_DEFAULT_SPEED
    dm = _DELAY_RE.search(joined)
    if dm:
        try:
            speed = max(SPC_MIN_DELAY, float(dm.group(1)))
        except ValueError:
            pass
        joined = _DELAY_RE.sub("", joined)
    cleaned = [t for t in joined.split() if not t.strip().startswith("@")]
    count = 1
    if cleaned:
        try:
            count = int(float(cleaned[0].strip().replace(",", ".")))
        except ValueError:
            count = 1
    count = max(1, min(count, SPC_MAX_COUNT))
    return count, speed
def _spc_send_loop(self, data, threadId, type, userId, target_uid, qr_url, count, speed, texts):
    sent = 0
    for i in range(count):
        phone_text = texts[i % len(texts)] if texts else None
        ok = False
        for attempt in range(2):
            try:
                self.sendBusinessCard(target_uid, qr_url, threadId, type, phone=phone_text)
                ok = True
                break
            except Exception as e:
                print(f"[SPC] sendBusinessCard({target_uid}) lần {i + 1} (thử {attempt + 1}) lỗi: {e}")
                if attempt == 0:
                    time.sleep(1.2)
        if ok:
            sent += 1
        if speed > 0 and i < count - 1:
            time.sleep(speed)
    if sent < count:
        self.replyMessageStyle(
            f"Chỉ gửi được {sent}/{count} danh thiếp (xem console để rõ nguyên nhân từng lần lỗi).",
            data, threadId, type, color="r", title="ERROR", userId=userId,
        )
def spcCommand(self, message, data, userId, threadId, type):
    text  = (getattr(message, "text", "") or "").strip()
    parts = text.split()
    args  = parts[1:] if len(parts) > 1 else []
    if not args or not args[0].strip().isdigit():
        self.replyMessageStyle(
            "⚠️ Thiếu số file! Cú pháp: spc <số file> [@ai_đó] [số lần] -delay <giây>\n"
            "Số file lấy từ kho modules/scold/ (gõ {prefix}scold list để xem danh sách).",
            data, threadId, type, color="r", title="SPC", userId=userId,
        )
        return
    file_idx = int(args[0].strip())
    texts, err_or_name = _load_spc_texts(file_idx)
    if texts is None:
        self.replyMessageStyle(
            f"⚠️ {err_or_name}", data, threadId, type, color="r", title="SPC", userId=userId,
        )
        return
    target_uid = _resolve_target_uid(self, data, userId)
    count, speed = _parse_args(args[1:])
    qr_url = None
    try:
        qr_result = self.getQRLink(target_uid)
        qr_url = _pick_qr_url(qr_result, target_uid)
    except Exception as e:
        print(f"[SPC] getQRLink({target_uid}) error: {e}")
    if not qr_url:
        qr_url = f"https://zalo.me/qr/p/{target_uid}"
    if count <= 1:
        phone_text = texts[0]
        try:
            self.sendBusinessCard(target_uid, qr_url, threadId, type, phone=phone_text)
        except Exception as e:
            print(f"[SPC] sendBusinessCard({target_uid}) error: {e}")
            self.replyMessageStyle(
                "Không gửi được danh thiếp lúc này (Zalo từ chối yêu cầu)!",
                data, threadId, type, color="r", title="ERROR", userId=userId,
            )
        return
    threading.Thread(
        target=_spc_send_loop,
        args=(self, data, threadId, type, userId, target_uid, qr_url, count, speed, texts),
        daemon=True,
    ).start()
dependencies = {
    "name":        "spc",
    "permission":  4,
    "cooldown":    3,
    "description": "Gửi danh thiếp kết bạn, text đọc từ file trong kho scold. Cú pháp: spc <số file> [@ai_đó] [số lần] -delay <giây>",
    "alias":       ["Spc", "danhthiep"],
    "main":        spcCommand,
}