from __future__ import annotations
import hashlib
import logging
import os
import random
import re
import threading
import time
import uuid
try:
    import requests
except ImportError:
    requests = None
from api.util.Enum import ThreadType
logger = logging.getLogger("xnhau")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
HEADERS_HTML = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
}
XNHAU_CANDIDATES = [
    "https://xnhau.limo/",
    "https://xnhau.network/",
    "https://xnhau.observer/",
    "https://xnhau.properties/",
    "https://xnhau.tech/",
    "https://xnhau.com/",
    "https://xnhau.cab/",
]
HOST_CACHE = os.path.join("data", "cache", "xnhau_host.json")
HOST_TTL = 6 * 60 * 60
_xnhau_base_mem = None
_xnhau_base_exp = 0.0
TMP_DIR = os.path.join("data", "cache", "xnhau_tmp")
MAX_ITEMS = 16
PENDING_TTL = 5 * 60
_PENDING: dict = {}
_PENDING_LOCK = threading.Lock()
_cleaner_started = False
def _decode_entities(s: str) -> str:
    import html as _html
    s = _html.unescape(str(s or ""))
    return re.sub(r"\s+", " ", s).strip()
def _strip_tags(s: str) -> str:
    return _decode_entities(re.sub(r"<[^>]*>", " ", str(s or "")))
def _fetch_text(url: str, referer: str = "", timeout: int = 25) -> str:
    if requests is None:
        raise RuntimeError("thieu thu vien requests - pip install requests")
    headers = dict(HEADERS_HTML)
    if referer:
        headers["Referer"] = referer
    r = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
    r.raise_for_status()
    return r.text
def _normalize_base(u: str) -> str:
    s = str(u or "").strip()
    if not s.endswith("/"):
        s += "/"
    return s
def _is_xnhau_html_valid(html: str) -> bool:
    if not html:
        return False
    low = html.lower()
    return ("xnhau" in low) and ("video_url" in low or "kt_player" in low or "list-videos" in low or "/video/" in low)
def _probe_host(base: str, timeout: int = 8) -> bool:
    try:
        html = _fetch_text(base, timeout=timeout)
        return _is_xnhau_html_valid(html)
    except Exception:
        return False
def resolve_xnhau_base(force: bool = False) -> str:
    global _xnhau_base_mem, _xnhau_base_exp
    now = time.time()
    if not force and _xnhau_base_mem and now < _xnhau_base_exp:
        return _xnhau_base_mem
    if not force:
        try:
            if os.path.isfile(HOST_CACHE):
                import json as _json
                with open(HOST_CACHE, "r", encoding="utf-8") as f:
                    j = _json.load(f)
                if j.get("base") and j.get("exp", 0) > now and _probe_host(j["base"], 5):
                    _xnhau_base_mem = j["base"]
                    _xnhau_base_exp = j["exp"]
                    return j["base"]
        except Exception:
            pass
    for cand in XNHAU_CANDIDATES:
        base = _normalize_base(cand)
        if _probe_host(base, 8):
            _xnhau_base_mem = base
            _xnhau_base_exp = now + HOST_TTL
            try:
                os.makedirs(os.path.dirname(HOST_CACHE), exist_ok=True)
                import json as _json
                with open(HOST_CACHE, "w", encoding="utf-8") as f:
                    _json.dump({"base": base, "exp": _xnhau_base_exp, "updated": now}, f)
            except Exception:
                pass
            logger.error(f"[xnhau] auto host -> {base}")
            return base
    try:
        if requests is not None:
            r = requests.get("https://xnhau.com/", headers={"User-Agent": UA}, timeout=8, allow_redirects=True)
            final = str(getattr(r, "url", "") or "")
            if "xnhau." in final:
                from urllib.parse import urlparse
                u = urlparse(final)
                base = _normalize_base(u.scheme + "://" + u.netloc + "/")
                if _probe_host(base, 5):
                    _xnhau_base_mem = base
                    _xnhau_base_exp = now + HOST_TTL
                    return base
    except Exception:
        pass
    fallback = _normalize_base(XNHAU_CANDIDATES[0])
    _xnhau_base_mem = fallback
    _xnhau_base_exp = now + 30 * 60
    return fallback
def _absolutize_xnhau_url(u: str, base: str) -> str:
    s = _decode_entities(u)
    if re.match(r"^https?://", s, re.IGNORECASE):
        return s
    if s.startswith("//"):
        return "https:" + s
    if s.startswith("/"):
        return base.rstrip("/") + s
    return base + s
def xnhau_list(kw: str = "", limit: int = MAX_ITEMS) -> list:
    base = resolve_xnhau_base()
    url = base + "search/" + kw.replace(" ", "-") + "/" if kw else base
    try:
        html = _fetch_text(url, base)
    except Exception:
        base = resolve_xnhau_base(force=True)
        url = base + "search/" + kw.replace(" ", "-") + "/" if kw else base
        html = _fetch_text(url, base)
    items = []
    for m in re.finditer(r'<a href="([^"]*\/video\/[^"]+)"\s+title="([^"]*)"(?:\s+[^>]*)?>', html):
        if len(items) >= limit:
            break
        href = _decode_entities(m.group(1))
        if not href:
            continue
        win = html[m.end():m.end() + 2200]
        mo = re.search(r'data-original="([^"]+)"', win)
        md = re.search(r'class="duration"[^>]*>\s*([0-9:]+)', win)
        mv = re.search(r'class="views"[^>]*>([\s\S]{0,200}?)<\/div>', win)
        items.append({
            "site": "xnhau",
            "title": _decode_entities(m.group(2)),
            "url": href,
            "thumb": _decode_entities(mo.group(1)) if mo else None,
            "duration": md.group(1) if md else "",
            "views": _strip_tags(mv.group(1)) if mv else "",
        })
    base2 = resolve_xnhau_base()
    for it in items:
        it["url"] = _absolutize_xnhau_url(it["url"], base2)
    return items
def resolve_xnhau_video(page_url: str) -> dict:
    base = resolve_xnhau_base()
    html = _fetch_text(page_url, base)
    def _clean(u: str) -> str:
        u = _decode_entities(u)
        if re.match(r"^https?:", u, re.IGNORECASE):
            return u
        if u.startswith("//"):
            return "https:" + u
        return u
    urls = [_clean(x) for x in re.findall(r'video_url\s*[:=]\s*["\']([^"\']+)["\']', html)]
    mp = [u for u in urls if re.search(r"\.mp4(?:\/|\?|$)", u)]
    pick = next((u for u in mp if "_720p.mp4" in u), mp[0] if mp else None)
    if not pick:
        alt = [_clean(x) for x in re.findall(r'video_alt_url\s*[:=]\s*["\']([^"\']+)["\']', html)]
        mp2 = [u for u in alt if ".mp4" in u]
        pick = mp2[0] if mp2 else None
    if not pick:
        raise RuntimeError("Khong tim thay link video trong trang chi tiet xnhau.")
    ma = re.search(r'class="name">\s*([^<]+)', html)
    return {"url": pick, "author": _decode_entities(ma.group(1)) if ma else "xNhau"}
def download_media(url: str, dest_path: str, referer: str = "") -> str:
    if requests is None:
        raise RuntimeError("thieu thu vien requests")
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    if not referer or "xnhau." in referer:
        try:
            referer = resolve_xnhau_base()
        except Exception:
            pass
    err = None
    for attempt in range(3):
        if attempt > 0:
            time.sleep(1.5)
        try:
            with requests.get(url, headers={"User-Agent": UA, "Accept": "*/*", "Referer": referer or url},
                               timeout=300, allow_redirects=True, stream=True) as r:
                r.raise_for_status()
                with open(dest_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
            return dest_path
        except Exception as e:
            err = e
    raise err or RuntimeError("Tai media that bai.")
def _ensure_cleaner():
    global _cleaner_started
    if _cleaner_started:
        return
    _cleaner_started = True
    def _loop():
        while True:
            try:
                now = time.time()
                with _PENDING_LOCK:
                    for tid, st in list(_PENDING.items()):
                        if now - st.get("time", 0) > PENDING_TTL:
                            _PENDING.pop(tid, None)
            except Exception:
                pass
            time.sleep(30)
    threading.Thread(target=_loop, daemon=True).start()
def _parse_duration_ms(dur: str) -> int:
    try:
        parts = [int(x) for x in str(dur or "").strip().split(":")]
        s = 0
        for p in parts:
            s = s * 60 + p
        return s * 1000 if s > 0 else 60000
    except Exception:
        return 60000
def _deliver(self, item: dict, thread_id, thread_type, user_id):
    resolved = resolve_xnhau_video(item["url"])
    os.makedirs(TMP_DIR, exist_ok=True)
    mp4_path = os.path.join(TMP_DIR, f"xn_{uuid.uuid4().hex}.mp4")
    download_media(resolved["url"], mp4_path, item["url"])
    title = str(item.get("title") or "Clip")[:200]
    author = str(resolved.get("author") or "xNhau")[:60]
    dur = item.get("duration") or ""
    try:
        size = os.path.getsize(mp4_path)
        size_txt = f"{size / 1048576:.2f} MB" if size >= 1048576 else f"{size} B"
    except Exception:
        size_txt = "?"
    try:
        nm = self.userName(user_id) or str(user_id)
    except Exception:
        nm = str(user_id)
    caption = (
        f"@{nm}\n"
        f"- Noi dung: {title}\n"
        f"- Tac gia: {author}\n"
        f"- Thoi luong: {dur}\n"
        f"- Dung luong: {size_txt}"
    )
    try:
        self.sendMentionStyle(caption, user_id, thread_id, thread_type)
    except Exception as e:
        logger.error(f"[xnhau] caption loi: {e}")
    try:
        import asyncio
        upload = asyncio.run(self._uploadAttachmentAsync(mp4_path, thread_id, thread_type))
        file_url = (upload or {}).get("fileUrl")
        if not file_url:
            raise RuntimeError("Upload video that bai (khong co fileUrl)")
        self.sendRemoteVideo(
            file_url, item.get("thumb") or "", _parse_duration_ms(dur),
            thread_id, thread_type, width=1280, height=720,
        )
    finally:
        try:
            if os.path.exists(mp4_path):
                os.remove(mp4_path)
        except Exception:
            pass
def _send_list(self, items: list, keyword: str, thread_id, thread_type, user_id):
    lines = [f"xNhau - {keyword or 'hot'} ({len(items)} clip):"]
    for i, it in enumerate(items, 1):
        title = str(it.get("title") or "Clip")[:60]
        dur = f" [{it['duration']}]" if it.get("duration") else ""
        lines.append(f"{i}. {title}{dur}")
    lines.append("")
    lines.append("0. Huy")
    lines.append("Go so de chon (VD: 3)")
    try:
        msg = self.sendMentionStyle("\n".join(lines), user_id, thread_id, thread_type)
    except Exception as e:
        logger.error(f"[xnhau] send list loi: {e}")
        return
    with _PENDING_LOCK:
        _PENDING[str(thread_id)] = {
            "items": items,
            "uid": str(user_id),
            "time": time.time(),
            "msgId": getattr(msg, "msgId", None),
            "cliMsgId": getattr(msg, "clientId", None),
            "threadId": thread_id,
            "typeGr": thread_type,
        }
def _help_text() -> str:
    return (
        "Xnhauuu deyy\n"
        "\n"
        "xnhau <hoc sinh,....>\n"
        "xnhau khong go gi = xem hot ngay\n"
        "\n"
        "VI DU\n"
        "\n"
        "xnhau hoc sinh"
    )
def xnhauCommand(self, message, data, userId, threadId, type):
    _ensure_cleaner()
    text = (getattr(message, "text", None) or "").strip()
    parts = str(text).split(None, 1)
    arg = parts[1].strip() if len(parts) > 1 else ""
    kw = re.sub(r"[\s,]+", " ", arg).strip()
    if not kw:
        try:
            self.replyMessageStyle(_help_text(), data, threadId, type,
                                   color="yl", title="WARNING", userId=userId)
        except Exception:
            pass
        return
    is_hot = kw.lower() in ("hot", "moi", "new", "latest", "top")
    eff_kw = "" if is_hot else kw
    with _PENDING_LOCK:
        _PENDING.pop(str(threadId), None)
    try:
        loading = self.sendMentionStyle("dang tai...", userId, threadId, type)
        loading_id = getattr(loading, "msgId", None)
        loading_cli = getattr(loading, "clientId", None)
    except Exception:
        loading_id = loading_cli = None
    try:
        items = xnhau_list(eff_kw, MAX_ITEMS)
    except Exception as e:
        logger.error(f"[xnhau] list loi: {e}")
        try:
            if loading_id:
                self.deleteMessage(loading_id, self.uid, loading_cli, threadId)
        except Exception:
            pass
        try:
            self.replyMessageStyle(f"Loi: {e}", data, threadId, type,
                                   color="r", title="FAILED", userId=userId)
        except Exception:
            pass
        return
    try:
        if loading_id:
            self.deleteMessage(loading_id, self.uid, loading_cli, threadId)
    except Exception:
        pass
    if not items:
        try:
            self.replyMessageStyle(f'Khong tim thay clip "{eff_kw or "hot"}" tren xNhau.',
                                   data, threadId, type, color="yl", title="WARNING", userId=userId)
        except Exception:
            pass
        return
    _send_list(self, items, eff_kw or "hot", threadId, type, userId)
def xnhauIntercept(self, message, data, userId, threadId, thread_type):
    with _PENDING_LOCK:
        state = _PENDING.get(str(threadId))
    if not state:
        return False
    if time.time() - state.get("time", 0) > PENDING_TTL:
        with _PENDING_LOCK:
            _PENDING.pop(str(threadId), None)
        return False
    raw = (getattr(message, "text", None) or str(message) or "").strip()
    if not raw:
        return False
    prefix = getattr(self, "prefix", "/")
    if prefix and raw.startswith(prefix):
        return False
    if raw.lower() in ("0", "huy", "cancel", "stop", "exit"):
        with _PENDING_LOCK:
            _PENDING.pop(str(threadId), None)
        try:
            self.deleteMessage(state.get("msgId"), self.uid, state.get("cliMsgId"), threadId)
        except Exception:
            pass
        return True
    if not re.match(r"^[\d\s,]+$", raw):
        return False
    if str(userId) != str(state.get("uid")):
        return False
    nums = [int(x) for x in re.split(r"[\s,]+", raw) if x.strip().isdigit()]
    if len(nums) == 1 and nums[0] == 0:
        with _PENDING_LOCK:
            _PENDING.pop(str(threadId), None)
        try:
            self.deleteMessage(state.get("msgId"), self.uid, state.get("cliMsgId"), threadId)
        except Exception:
            pass
        return True
    items = state.get("items") or []
    idx = sorted({n for n in nums if 1 <= n <= len(items)})
    if not idx:
        return False
    with _PENDING_LOCK:
        _PENDING.pop(str(threadId), None)
    try:
        self.deleteMessage(state.get("msgId"), self.uid, state.get("cliMsgId"), threadId)
    except Exception:
        pass
    ok = 0
    for n in idx:
        try:
            _deliver(self, items[n - 1], threadId, thread_type, userId)
            ok += 1
        except Exception as e:
            logger.error(f"[xnhau] delivery loi: {e}")
    if not ok:
        try:
            self.replyMessageStyle("Khong tai duoc clip da chon (site go hoac chan bot) - thu lai.",
                                   data, threadId, thread_type, color="r", title="FAILED", userId=userId)
        except Exception:
            pass
    return True
dependencies = {
    "name":        "xnhau",
    "permission":  0,
    "cooldown":    5,
    "description": "Clip 18+ xnhau: hot/tim kiem, go so de chon tai ve",
    "alias":       ["xnhau"],
    "main":        xnhauCommand,
    "intercept":   xnhauIntercept,
}