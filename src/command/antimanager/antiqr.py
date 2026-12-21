from app.core.index import *
from .antist import get_kick_threshold, add_violation, clear_violation, is_burst_spam, warn_text
import io
import json
import urllib.request
_QR_REASON = "hien nhom nay khong cho phep gui tin nhan chua (qr/link)"
def _decode_qr(img_bytes):
    try:
        import cv2
        import numpy as np
        arr = np.frombuffer(img_bytes, dtype=np.uint8)
        cv_img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if cv_img is None:
            raise ValueError("cannot decode image")
        detector = cv2.QRCodeDetector()
        def _has_qr(img):
            try:
                ok, points = detector.detectMulti(img)
                if ok and points is not None and len(points) > 0:
                    return True
            except Exception:
                pass
            try:
                _, points = detector.detect(img)
                if points is not None and len(points) > 0:
                    return True
            except Exception:
                pass
            return False
        if _has_qr(cv_img):
            return True
        gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
        if _has_qr(gray):
            return True
        h, w = gray.shape[:2]
        if max(h, w) < 1000:
            scale = 1000 / max(h, w)
            resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            if _has_qr(resized):
                return True
            gray_for_next = resized
        else:
            gray_for_next = gray
        blur = cv2.GaussianBlur(gray_for_next, (0, 0), 3)
        sharp = cv2.addWeighted(gray_for_next, 1.5, blur, -0.5, 0)
        if _has_qr(sharp):
            return True
        _, th = cv2.threshold(gray_for_next, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if _has_qr(th):
            return True
    except Exception:
        pass
    try:
        from pyzbar.pyzbar import decode as zbar_decode
        from PIL import Image
        im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        if zbar_decode(im):
            return True
    except Exception:
        pass
    return False
def _get(o, key):
    if o is None:
        return None
    if isinstance(o, dict):
        return o.get(key)
    return getattr(o, key, None)
def _from_dict(d):
    if d is None:
        return ""
    url = (
        _get(d, "hdUrl")
        or _get(d, "rawUrl")
        or _get(d, "href")
        or _get(d, "oriUrl")
        or _get(d, "normalUrl")
        or _get(d, "thumbUrl")
        or _get(d, "thumb")
        or ""
    )
    if url:
        return url
    params_raw = _get(d, "params")
    if params_raw:
        try:
            params = json.loads(params_raw) if isinstance(params_raw, str) else params_raw
        except Exception:
            params = params_raw
        if params is not None:
            for key in ("qrImage", "qrUrl", "hdUrl", "rawUrl", "thumbUrl", "thumb", "img", "imageUrl", "href"):
                val = _get(params, key)
                if val:
                    return val
    return ""
def _extract_image_url(data):
    raw_attach = getattr(data, "attach", None)
    if raw_attach:
        try:
            attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
        except Exception:
            attach = raw_attach
        if isinstance(attach, list):
            attach = attach[0] if attach else {}
        url = _from_dict(attach)
        if url:
            return url
    raw_content = getattr(data, "content", None)
    if raw_content:
        if isinstance(raw_content, str):
            try:
                content = json.loads(raw_content)
            except Exception:
                content = raw_content
        else:
            content = raw_content
        url = _from_dict(content)
        if url:
            return url
        desc_raw = _get(content, "description")
        if desc_raw:
            if isinstance(desc_raw, str):
                try:
                    desc = json.loads(desc_raw)
                except Exception:
                    desc = desc_raw
            else:
                desc = desc_raw
            url = _from_dict(desc)
            if url:
                return url
    return ""
def _try_delete_message(self, message, data, threadId, type):
    try:
        self.deleteMessage(data.msgId, data.uidFrom, data.cliMsgId, threadId)
        return True
    except Exception as e:
        print(f"[antiqr] Lỗi khi xoá tin nhắn QR: {e}")
        return False
def antiQRMessage(self, message, data, userId, threadId, type):
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiQR", []):
        return
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    try:
        img_url = _extract_image_url(data)
    except Exception as e:
        import traceback
        print(f"[antiqr] Lỗi khi trích URL ảnh: {e}\n{traceback.format_exc()}")
        return
    if not img_url:
        return
    try:
        grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
        adminIds  = grInfo.get("adminIds", [])
        creatorId = grInfo.get("creatorId")
    except Exception:
        adminIds  = []
        creatorId = None
    if userId == creatorId or userId in adminIds:
        return
    if admin_of_bot(self, threadId, userId):
        return
    try:
        img_url = img_url.replace("\\/", "/")
        with urllib.request.urlopen(img_url, timeout=8) as resp:
            img_bytes = resp.read()
    except Exception:
        return
    if not _decode_qr(img_bytes):
        return
    _try_delete_message(self, message, data, threadId, type)
    threshold = get_kick_threshold(self.uid, module="qr")
    count     = add_violation(self.uid, threadId, userId, module="qr")
    if count < threshold:
        if not is_burst_spam(self, threadId, userId, "qr"):
            try:
                self.sendMessageStyle(
                    warn_text(_QR_REASON, count, threshold),
                    threadId, type,
                    color="yl", title="WARRING", userId=userId,
                )
            except Exception:
                pass
        return
    try:
        self.sendMessageStyle(
            f"Spam qr qua {threshold} lan, da bi chan khoi nhom!",
            threadId, type,
            color="r", title="WARRING", userId=userId,
        )
    except Exception:
        pass
    try:
        self.blockUsers(userId, threadId)
    except Exception:
        pass
    clear_violation(self.uid, threadId, userId, module="qr")
def antiQRCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    settings = read_settings(self.uid)
    antiqr   = settings.setdefault("antiQR", [])
    enabled  = threadId in antiqr
    if len(parts) < 2:
        enabled = not enabled
    else:
        action = parts[1].lower()
        if action == "on":
            enabled = True
        elif action == "off":
            enabled = False
        else:
            self.sendMessageStyle(
                f"📍Use: {p}{c} on | off",
                threadId, type,
                color="yl", title="WARNING", userId=userId,
            )
            return
    if enabled and threadId not in antiqr:
        antiqr.append(threadId)
    if not enabled and threadId in antiqr:
        antiqr.remove(threadId)
    write_settings(self.uid, settings)
    self.sendMessageStyle(
        f"AntiQR đã được {'bật' if enabled else 'tắt'}.",
        threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "antiqr",
    "permission":  2,
    "description": "Tự động xoá & cảnh báo khi có người gửi ảnh chứa mã QR trong nhóm",
    "cooldown":    5,
    "main":        antiQRCommand,
}