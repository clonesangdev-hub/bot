from app.core.index import *
import re
import json
_GROUP_LINK_RE = re.compile(r"(?:https?://)?(?:www\.)?zalo\.me/(?:g|s)/[^\s\"'<>\\]+", re.IGNORECASE)
def _get_quoted_message(message, data=None):
    if data is not None:
        q = getattr(data, "quote", None)
        if q:
            return q
    for attr in ("quote", "quoteMsg", "qmsg", "replyMessage", "reply"):
        q = getattr(message, attr, None)
        if q:
            return q
    return None
def _collect_strings(obj, depth=0, out=None):
    if out is None:
        out = []
    if depth > 4 or obj is None:
        return out
    if isinstance(obj, str):
        out.append(obj)
        s = obj.strip()
        if s.startswith("{") or s.startswith("["):
            try:
                nested = json.loads(s)
                _collect_strings(nested, depth + 1, out)
            except Exception:
                pass
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_strings(v, depth + 1, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _collect_strings(v, depth + 1, out)
    else:
        attr_names = set()
        d = getattr(obj, "__dict__", None)
        if isinstance(d, dict):
            attr_names.update(d.keys())
        try:
            attr_names.update(n for n in dir(obj) if not n.startswith("_"))
        except Exception:
            pass
        for n in attr_names:
            try:
                v = getattr(obj, n)
            except Exception:
                continue
            if callable(v):
                continue
            _collect_strings(v, depth + 1, out)
    return out
def _extract_quote_text(quote):
    if quote is None:
        return ""
    return "\n".join(_collect_strings(quote))
def _join_group_by_link(this, group_link):
    for fn_name in ("joinGroupByLink", "joinGroup", "acceptGroupInvite", "joinGroupLink"):
        fn = getattr(this, fn_name, None)
        if not callable(fn):
            continue
        try:
            result = fn(group_link)
        except Exception:
            continue
        title = None
        status_raw = None
        if isinstance(result, dict):
            title = result.get("title") or result.get("name") or result.get("groupName")
            status_raw = result.get("status") or result.get("errorCode") or result.get("code")
        else:
            title = (
                getattr(result, "title", None)
                or getattr(result, "name", None)
                or getattr(result, "groupName", None)
            )
            status_raw = (
                getattr(result, "status", None)
                or getattr(result, "errorCode", None)
                or getattr(result, "code", None)
            )
        if status_raw in (0, "0", None):
            return "success", title
        return "pending", title
    return None, None
def joinCommand(this, message, data, userId, threadId, type):
    text = (getattr(message, "text", None) or "").strip()
    parts = text.split(None, 1)
    raw_args = parts[1].strip() if len(parts) > 1 else ""
    group_link = None
    link_match = _GROUP_LINK_RE.search(raw_args)
    if link_match:
        group_link = link_match.group(0)
    if not group_link:
        quote = _get_quoted_message(message, data)
        if quote:
            quote_text = _extract_quote_text(quote)
            quote_link_match = _GROUP_LINK_RE.search(quote_text or "")
            if quote_link_match:
                group_link = quote_link_match.group(0)
    if not group_link:
        return this.sendMWarning(
            "Nhập link nhóm cần join (📍join <link nhóm>) hoặc reply vào tin nhắn chứa link!",
            userId, threadId, type,
        )
    status, group_title = _join_group_by_link(this, group_link)
    if status is None:
        return this.replyMessageStyle(
            "Không join được nhóm từ link! (framework thiếu hàm join-by-link, báo lại tên hàm đúng để mình sửa)",
            data, threadId, type,
            color="r", title="FAILED", userId=userId,
        )
    group_part = f' "{group_title}"' if group_title else ""
    if status == "success":
        body = f"Bot đã vào thẳng nhóm{group_part}."
        return this.replyMessageStyle(
            body, data, threadId, type,
            color="gr", title="SUCCESS", userId=userId,
        )
    else:
        body = f"Đã gửi yêu cầu vào nhóm{group_part}, chờ admin duyệt."
        return this.replyMessageStyle(
            body, data, threadId, type,
            color="yl", title="PENDING", userId=userId,
        )
dependencies = {
    "name": "join",
    "permission": 3,
    "description": "Join nhóm từ link (📍join <link>) hoặc reply vào tin nhắn chứa link mời nhóm rồi gõ join.",
    "cooldown": 10,
    "main": joinCommand,
}