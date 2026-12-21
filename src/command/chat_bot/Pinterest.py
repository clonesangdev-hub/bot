from app.core.index import *
import requests
import json
import time
from urllib.parse import quote
_PINTEREST_LIMIT = 50
_DEFAULT_COUNT   = 3
_MAX_COUNT       = 20
def _bing_image_search(q: str, limit: int) -> list:
    import html as _html, re as _re
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    }
    resp = requests.get(
        "https://www.bing.com/images/search",
        params={"q": q, "form": "HDRSC2"},
        headers=headers,
        timeout=12,
    )
    if resp.status_code != 200:
        return []
    raw_urls = _re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', resp.text)
    pinimg, others = [], []
    seen = set()
    for u in raw_urls:
        u = _html.unescape(u).strip()
        if not u or u in seen:
            continue
        seen.add(u)
        if "i.pinimg.com" in u:
            pinimg.append(u)
        else:
            others.append(u)
    return (pinimg + others)[:limit]
def _search_pinterest(query: str, limit: int = _PINTEREST_LIMIT) -> list:
    try:
        urls = _bing_image_search(f"site:pinterest.com {query}", limit)
        if len(urls) < min(limit, 6):
            extra = _bing_image_search(f"pinterest {query}", limit)
            seen = set(urls)
            for u in extra:
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
                    if len(urls) >= limit:
                        break
        return urls[:limit]
    except Exception as err:
        logger.errorw(f"[Pinterest] Lỗi crawl: {err}")
        return []
def pinterestCommand(self, message, data, userId, threadId, type):
    prefix   = getattr(self, "prefix",      "/")
    cmd_name = getattr(self, "commandName", "pin")
    text_raw = (getattr(message, "text", "") or "").strip()
    cmd_tok  = f"{prefix}{cmd_name}"
    if text_raw.lower().startswith(cmd_tok.lower()):
        args_raw = text_raw[len(cmd_tok):].strip()
    else:
        parts    = text_raw.split(maxsplit=1)
        args_raw = parts[1].strip() if len(parts) > 1 else ""
    if not args_raw:
        guide = (
            f"Thêm từ khoá để tìm kiếm ảnh từ Pinterest!\n\n"
            f"Ví dụ:\n"
            f"📍{prefix}{cmd_name} [Từ_Khoá] - Tìm kiếm ảnh theo từ khoá.\n"
            f"📍{prefix}{cmd_name} [Từ_Khoá] [Số_Lượng] - Tìm kiếm ảnh theo từ khoá và số lượng được yêu cầu."
        )
        return self.replyMessageStyle(
            guide,
            data, threadId, type,
            color="or", title="CAUTION", userId=userId,
        )
    tokens = args_raw.rsplit(maxsplit=1)
    count = _DEFAULT_COUNT
    query = args_raw
    if len(tokens) == 2:
        last = tokens[1]
        if last.isdigit():
            count = max(1, min(int(last), _MAX_COUNT))
            query = tokens[0].strip()
    if not query:
        return self.replyMessageStyle(
            f"Vui lòng nhập từ khoá để tìm kiếm!",
            data, threadId, type,
            color="yl", title="WARNING", userId=userId,
        )
    self.sendReaction(data, "🔍", threadId, type, 100000000)
    pool = _search_pinterest(query, limit=max(_PINTEREST_LIMIT, count * 3))
    if not pool:
        self.sendReaction(data, "❌", threadId, type, 100000000)
        return self.replyMessageStyle(
            f"Không tìm thấy ảnh nào với từ khoá: \"{query}\"",
            data, threadId, type,
            color="r", title="ERROR", userId=userId,
        )
    selected = pool[:count]
    self.replyMessageStyle(
        f"🖼️ Pinterest: \"{query}\"\nĐang gửi {len(selected)} ảnh...",
        data, threadId, type,
        color="gr", title="PINTEREST", userId=userId,
    )
    try:
        self.sendMultiRemoteImage(
            selected, threadId, type,
            width=2560, height=2560,
        )
        self.sendReaction(data, "✅", threadId, type, 100000000)
    except Exception as e:
        logger.errorw(f"[Pinterest] sendMultiRemoteImage thất bại: {e}")
        self.sendReaction(data, "❌", threadId, type, 100000000)
        self.replyMessageStyle(
            "Tìm được ảnh nhưng không thể gửi, vui lòng thử lại sau!",
            data, threadId, type,
            color="r", title="ERROR", userId=userId,
        )
dependencies = {
    "name": "pinterest",
    "permission": 0,
    "cooldown": 5,
    "description": "Tìm kiếm ảnh từ Pinterest theo từ khoá",
    "alias": ["pin"],
    "main": pinterestCommand,
}