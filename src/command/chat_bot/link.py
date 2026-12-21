import re
from typing import Optional
try:
    from zlapi.models import Message, ThreadType
except ImportError:
    try:
        from fbchat import Message
    except ImportError:
        Message = None
    ThreadType = None
config = {
    "name": "link",
    "aliases": ["glink", "gid"],
    "version": "1.0.0",
    "role": 0,
    "author": "",
    "description": "Lấy UID nhóm Zalo từ link mời",
    "category": "manager",
    "usage": "link <link nhóm Zalo>",
    "cooldowns": 2,
}
LINK_PATTERNS = [
    re.compile(r"zalo\.me/g/([A-Za-z0-9_-]+)"),
    re.compile(r"g\.zalo\.me/g/([A-Za-z0-9_-]+)"),
    re.compile(r"chat\.zalo\.me/g/([A-Za-z0-9_-]+)"),
]
def extract_link_code(text: str) -> Optional[str]:
    text = text.strip()
    for pat in LINK_PATTERNS:
        m = pat.search(text)
        if m:
            return m.group(1)
    return None
CANDIDATE_METHODS = [
    "fetchGroupInfoByLink",
    "getGroupInfoFromLink",
    "fetchGroupLinkInfo",
    "groupInfoByLink",
    "fetchGroupInfoWithLink",
]
GID_KEYS = ("groupId", "group_id", "gid", "id", "groupID")
def _extract_gid_from_result(result) -> Optional[str]:
    if isinstance(result, str) and result.strip():
        return result.strip()
    if isinstance(result, dict):
        for key in GID_KEYS:
            if key in result and result[key]:
                return str(result[key])
        for wrapper_key in ("data", "group", "info"):
            inner = result.get(wrapper_key)
            if isinstance(inner, dict):
                found = _extract_gid_from_result(inner)
                if found:
                    return found
    return None
def get_group_uid_from_link(client, link: str) -> Optional[str]:
    code = extract_link_code(link)
    if not code:
        return None
    for method_name in CANDIDATE_METHODS:
        fn = getattr(client, method_name, None)
        if fn is None:
            continue
        result = None
        for arg in (link, code):
            try:
                result = fn(arg)
                break
            except TypeError:
                continue
            except Exception:
                result = None
                continue
        gid = _extract_gid_from_result(result)
        if gid:
            return gid
    return None
def run(client, args, mid, author_id, message, message_object, thread_id, thread_type):
    try:
        if not args:
            client.send(
                Message(f"📝 Cách dùng: {config['usage']}\n💡 Ví dụ: link https://zalo.me/g/abcxyz"),
                thread_id=thread_id, thread_type=thread_type,
            )
            return
        link = args[0]
        code = extract_link_code(link)
        if not code:
            client.send(
                Message("❌ Link không hợp lệ. Ví dụ: link https://zalo.me/g/abcxyz"),
                thread_id=thread_id, thread_type=thread_type,
            )
            return
        gid = get_group_uid_from_link(client, link)
        if gid:
            client.send(Message(f"✅ UID nhóm: {gid}"), thread_id=thread_id, thread_type=thread_type)
        else:
            client.send(
                Message(
                    "❌ Không lấy được UID từ link này.\n"
                    "Kiểm tra: link còn hiệu lực không, hoặc framework chưa hỗ trợ resolve "
                    "link mời (xem ghi chú CANDIDATE_METHODS ở đầu file link.py)."
                ),
                thread_id=thread_id, thread_type=thread_type,
            )
    except Exception as e:
        print(f"[link] Error: {e}")
        client.send(Message(f"❌ Lỗi: {e}"), thread_id=thread_id, thread_type=thread_type)
if __name__ == "__main__":
    tests = ["https://zalo.me/g/abcxy9", "zalo.me/g/hello-world_123", "không phải link"]
    for t in tests:
        print(f"{t!r:40} -> code={extract_link_code(t)!r}")
    class _MockMessage:
        def __init__(self, text):
            self.text = text
        def __repr__(self):
            return f"Message({self.text!r})"
    class _MockClient:
        def send(self, msg, thread_id=None, thread_type=None):
            print(f"[send -> {thread_id}] {msg}")
        def fetchGroupInfoByLink(self, link_or_code):
            if "abcxy9" in link_or_code:
                return {"groupId": "111222333444555"}
            raise Exception("not found")
    if Message is None:
        Message = _MockMessage
    client = _MockClient()
    print()
    run(client, ["https://zalo.me/g/abcxy9"], None, "u1", None, None, "grp1", "GROUP")
    run(client, ["https://zalo.me/g/notfound"], None, "u1", None, None, "grp1", "GROUP")
    run(client, [], None, "u1", None, None, "grp1", "GROUP")