from app.core.index import *
import io
import json
import urllib.request
_QR_WARN_MSG = [
    "⚠️ Không được gửi ảnh mã QR trong nhóm này!",
    "⚠️ Cảnh báo lần cuối: gửi thêm QR sẽ bị chặn khỏi nhóm!",
]
def _ensure_qr_state(self):
    if not hasattr(self, "_antiQRWarn"):
        self._antiQRWarn = {}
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
def _extract_image_url(data):
    raw_attach = getattr(data, "attach", None)
    if not raw_attach:
        return ""
    try:
        attach = json.loads(raw_attach) if isinstance(raw_attach, str) else raw_attach
    except Exception:
        attach = raw_attach
    if isinstance(attach, list):
        attach = attach[0] if attach else {}
    if not isinstance(attach, dict):
        return ""
    url = (
        attach.get("hdUrl")
        or attach.get("rawUrl")
        or attach.get("href")
        or attach.get("oriUrl")
        or attach.get("thumbUrl")
        or attach.get("thumb")
        or ""
    )
    if url:
        return url
    params_raw = attach.get("params")
    if params_raw:
        try:
            params = json.loads(params_raw) if isinstance(params_raw, str) else params_raw
            if isinstance(params, dict):
                for key in ("qrImage", "qrUrl", "hdUrl", "rawUrl", "thumbUrl", "thumb", "img", "imageUrl"):
                    if params.get(key):
                        return params[key]
        except Exception:
            pass
    return ""
def antiQRMessage(self, message, data, userId, threadId, type):
    _ensure_qr_state(self)
    settings = read_settings(self.uid)
    if threadId not in settings.get("antiQR", []):
        return
    mt = getattr(data, "msgType", "") or getattr(message, "msgType", "") or ""
    img_url = _extract_image_url(data)
    if not img_url:
        raw_attach = getattr(data, "attach", None)
        print(f"[antiqr] Bỏ qua tin nhắn (không tìm được URL ảnh) — msgType={mt!r} attach={raw_attach!r}")
        return
    grInfo    = self.fetchGroupInfo(threadId).gridInfoMap.get(threadId, {})
    adminIds  = grInfo.get("adminIds", [])
    creatorId = grInfo.get("creatorId")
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
    try:
        self.deleteMessage(data, threadId, type, onlyMe=False)
    except Exception:
        pass
    key = (threadId, userId)
    warn_level = self._antiQRWarn.get(key, 0)
    if warn_level == 0:
        self._antiQRWarn[key] = 1
        try:
            self.replyMessageStyle(
                _QR_WARN_MSG[0],
                data, threadId, type,
                color="yl", title="ANTIQR", userId=userId,
            )
        except Exception:
            pass
        return
    if warn_level == 1:
        self._antiQRWarn[key] = 2
        try:
            self.replyMessageStyle(
                _QR_WARN_MSG[1],
                data, threadId, type,
                color="yl", title="ANTIQR", userId=userId,
            )
        except Exception:
            pass
        return
    self._antiQRWarn.pop(key, None)
    try:
        self.replyMessageStyle(
            "Spam QR nhiều lần, đã bị chặn khỏi nhóm!",
            data, threadId, type,
            color="r", title="ANTIQR", userId=userId,
        )
    except Exception:
        pass
    try:
        self.blockUsers(userId, threadId)
    except Exception:
        pass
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
            self.replyMessageStyle(
                f"📍Use: {p}{c} on | off",
                data, threadId, type,
                color="yl", title="WARNING", userId=userId,
            )
            return
    if enabled and threadId not in antiqr:
        antiqr.append(threadId)
    if not enabled and threadId in antiqr:
        antiqr.remove(threadId)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"AntiQR đã được {'bật' if enabled else 'tắt'}.",
        data, threadId, type,
        color="gr", title="SUCCESS", userId=userId,
    )
dependencies = {
    "name":        "antiqr",
    "permission":  2,
    "description": "Tự động xoá & cảnh báo khi có người gửi ảnh chứa mã QR trong nhóm",
    "cooldown":    5,
    "main":        antiQRCommand,
}