from app.core.index import *
import json
def _serialize(obj, depth=0, max_depth=5):
    if depth > max_depth:
        return "…(quá sâu, đã cắt)"
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, dict):
        return {str(k): _serialize(v, depth + 1, max_depth) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_serialize(v, depth + 1, max_depth) for v in obj]
    try:
        d = vars(obj)
        if d:
            return {str(k): _serialize(v, depth + 1, max_depth) for k, v in d.items()}
    except TypeError:
        pass
    return str(obj)
def _try_parse_json(s):
    if not isinstance(s, str):
        return None
    try:
        return json.loads(s)
    except Exception:
        return None
def DebugQuoteCommand(self, message, data, userId, threadId, thread_type):
    quote = getattr(data, "quote", None)
    if quote is None and isinstance(data, dict):
        quote = data.get("quote")
    if not quote:
        self.replyMessageStyle(
            "❌ Cần reply (trả lời) vào 1 tin nhắn FILE / ẢNH / STICKER thật "
            "rồi gõ lệnh này để debug.\nVD: reply 1 file .zip -> gõ &dbgq",
            data, threadId, thread_type, color="r", title="DEBUG QUOTE", userId=userId
        )
        return
    dump = _serialize(quote)
    if isinstance(dump, dict):
        if isinstance(dump.get("attach"), str):
            parsed = _try_parse_json(dump["attach"])
            if parsed is not None:
                dump["attach_parsed"] = parsed
        if isinstance(dump.get("content"), str):
            parsed = _try_parse_json(dump["content"])
            if parsed is not None:
                dump["content_parsed"] = parsed
    pretty = json.dumps(dump, ensure_ascii=False, indent=2, default=str)
    logger.info(f"[DBGQUOTE] data.quote đầy đủ (uid={userId}):\n{pretty}")
    CHUNK = 3200
    chunks = [pretty[i:i + CHUNK] for i in range(0, len(pretty), CHUNK)] or ["(rỗng)"]
    for idx, chunk in enumerate(chunks, 1):
        header = f"🐞 DEBUG data.quote ({idx}/{len(chunks)})\n" if len(chunks) > 1 else "🐞 DEBUG data.quote\n"
        self.replyMessageStyle(
            header + f"```\n{chunk}\n```",
            data, threadId, thread_type, color="bl", title="", userId=userId
        )
dependencies = {
    "name":        "dbgquote",
    "permission":  2,
    "cooldown":    3,
    "description": "[DEBUG TẠM] Reply file/ảnh/sticker thật rồi gõ lệnh này để in ra toàn bộ cấu trúc data.quote thật, dùng đối chiếu fix fakequote (fq)",
    "alias":       ["dbgq", "debugquote"],
    "main":        DebugQuoteCommand,
}