from app.core.index import *
import base64
import hashlib
import urllib.parse
USAGE_TEXT = (
    "encode base64 <text> - Mã hoá Base64\n"
    "encode decode64 <text> - Giải mã Base64\n"
    "encode md5 <text> - Hash MD5\n"
    "encode sha1 <text> - Hash SHA1\n"
    "encode sha256 <text> - Hash SHA256\n"
    "encode url <text> - URL Encode\n"
    "encode urldecode <text> - URL Decode\n\n"
    "Ví dụ: encode base64 hello"
)
def _do_encode(encode_type: str, text: str):
    if encode_type == "base64":
        return True, "Base64", base64.b64encode(text.encode("utf-8")).decode("utf-8")
    if encode_type == "decode64":
        try:
            return True, "Base64 Decode", base64.b64decode(text.encode("utf-8")).decode("utf-8")
        except Exception:
            return False, "Lỗi", "❌ Decode thất bại! Vui lòng kiểm tra lại text."
    if encode_type == "md5":
        return True, "MD5", hashlib.md5(text.encode("utf-8")).hexdigest()
    if encode_type == "sha1":
        return True, "SHA1", hashlib.sha1(text.encode("utf-8")).hexdigest()
    if encode_type == "sha256":
        return True, "SHA256", hashlib.sha256(text.encode("utf-8")).hexdigest()
    if encode_type == "url":
        return True, "URL Encode", urllib.parse.quote(text, safe="")
    if encode_type == "urldecode":
        try:
            return True, "URL Decode", urllib.parse.unquote(text)
        except Exception:
            return False, "Lỗi", "❌ Decode thất bại! Vui lòng kiểm tra lại text."
    return None, None, None
def EncodeCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split(maxsplit=2)
    if len(parts) < 3:
        self.replyMessageStyle(
            USAGE_TEXT, data, threadId, type,
            color="yl", title="ENCODE TOOLS", userId=userId,
        )
        return
    encode_type = parts[1].lower().strip()
    text = parts[2].strip()
    if not text:
        self.replyMessageStyle(
            "Vui lòng nhập text cần encode.", data, threadId, type,
            color="r", title="ENCODE", userId=userId,
        )
        return
    ok, name, result = _do_encode(encode_type, text)
    if ok is None:
        self.replyMessageStyle(
            f"Không hỗ trợ loại encode: {encode_type}\nGõ \"encode\" (không kèm gì) để xem danh sách.",
            data, threadId, type, color="r", title="ENCODE", userId=userId,
        )
        return
    if not ok:
        self.replyMessageStyle(
            result, data, threadId, type, color="r", title=name, userId=userId,
        )
        return
    body = f"📝 Input: {text}\n🔐 Output: {result}"
    self.replyMessageStyle(
        body, data, threadId, type, color="gr", title=name, userId=userId,
    )
dependencies = {
    "name":        "encode",
    "permission":  PermissionLevel.USER.value,
    "cooldown":    5,
    "description": "Mã hoá/giải mã text (base64, md5, sha1, sha256, url encode)",
    "alias":       [],
    "main":        EncodeCommand,
}