from __future__ import annotations
import hashlib
import logging
import os
import random
import re
import threading
import time
try:
    import requests
except ImportError:
    requests = None
from api.util.Enum import ThreadType
from api.util.msg import Message, Mention, MultiMention
logger = logging.getLogger("doggy")
CACHE_ROOT = os.path.join("data", "cache", "doggy")
CATS = {
    "straight": {"src": "doggy", "dir": "straight", "label": "nam-nữ"},
    "gay":      {"src": "gay", "dir": "gay", "label": "nam-nam"},
    "les":      {"src": "lesbian", "dir": "les", "label": "nữ-nữ"},
}
MAX_POOL = 2
MAX_BYTES = 2 * 1024 * 1024
SITE = "https://hentaigifz.com"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Referer": SITE + "/",
}
COOLDOWN_SEC = 5
_last_use: dict[str, float] = {}
_lock = threading.Lock()
def _utf16_len(s: str) -> int:
    return len(str(s).encode("utf-16-le")) // 2
def _cat_dir(cat: dict) -> str:
    d = os.path.join(CACHE_ROOT, cat["dir"])
    os.makedirs(d, exist_ok=True)
    return d
def _migrate_old_cache() -> None:
    try:
        os.makedirs(os.path.join(CACHE_ROOT, CATS["straight"]["dir"]), exist_ok=True)
        for f in os.listdir(CACHE_ROOT):
            if not f.endswith(".gif"):
                continue
            src = os.path.join(CACHE_ROOT, f)
            if not os.path.isfile(src):
                continue
            dst = os.path.join(CACHE_ROOT, CATS["straight"]["dir"], f)
            if not os.path.exists(dst):
                os.rename(src, dst)
    except Exception:
        pass
def _list_cache(cat: dict) -> list[dict]:
    out = []
    try:
        d = _cat_dir(cat)
        for f in os.listdir(d):
            if not f.endswith(".gif"):
                continue
            p = os.path.join(d, f)
            try:
                size = os.path.getsize(p)
            except Exception:
                continue
            if 1000 < size <= MAX_BYTES:
                out.append({"p": p, "size": size})
    except Exception:
        pass
    return out
def _trim_cache(cat: dict) -> None:
    files = _list_cache(cat)
    if len(files) > MAX_POOL:
        files.sort(key=lambda x: -x["size"])
        for f in files[MAX_POOL:]:
            try:
                os.remove(f["p"])
            except Exception:
                pass
def _fetch_text(url: str) -> str:
    if requests is None:
        raise RuntimeError("thiếu thư viện requests — pip install requests")
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    return r.text
def _pick_post_url(cat: dict) -> str:
    html = _fetch_text(f"{SITE}/tag/{cat['src']}/")
    links = []
    for m in re.finditer(r'href="(https://hentaigifz\.com/[^"]+)"[^>]*>', html):
        h = m.group(1)
        if h == SITE + "/" or "/tag/" in h or "/about" in h or "/dmca" in h or "/random-tag" in h:
            continue
        links.append(h.split("?")[0])
    if not links:
        raise RuntimeError(f"Không lấy được danh sách post {cat['label']}")
    return random.choice(links)
def _extract_gif_url(html: str) -> str | None:
    seen = set()
    for m in re.finditer(r"https?://cdn\.hentaigifz\.com/[^\"'\s]+\.gif", html, re.IGNORECASE):
        u = m.group(0)
        if u in seen:
            continue
        seen.add(u)
        if re.search(r"thumbnail", u, re.IGNORECASE):
            continue
        return u
    return None
def _download_new_gif(cat: dict) -> None:
    if requests is None:
        return
    for _ in range(6):
        try:
            post_url = _pick_post_url(cat)
            html = _fetch_text(post_url)
            gif_url = _extract_gif_url(html)
            if not gif_url:
                continue
            h = hashlib.md5(gif_url.encode("utf-8")).hexdigest()
            p = os.path.join(_cat_dir(cat), h + ".gif")
            if os.path.exists(p):
                continue
            r = requests.get(gif_url, headers={**UA, "Accept": "image/*,*/*"}, timeout=30)
            r.raise_for_status()
            buf = r.content
            if len(buf) < 1000 or len(buf) > MAX_BYTES:
                continue
            with open(p, "wb") as f:
                f.write(buf)
            _trim_cache(cat)
            return
        except Exception:
            continue
def _get_gif(cat: dict) -> str | None:
    pool = _list_cache(cat)
    if len(pool) < MAX_POOL:
        before = len(pool)
        _download_new_gif(cat)
        pool = _list_cache(cat)
        if len(pool) == before and len(pool) == 0:
            return None
    pool = _list_cache(cat)
    if not pool:
        return None
    return random.choice(pool)["p"]
def _clean_uid(uid) -> str:
    s = str(uid or "").strip()
    if re.match(r"^\d+_\d+$", s):
        return s.split("_")[0]
    return s
def _fetch_profile(self, uid):
    try:
        info = self.fetchUserInfo(uid)
    except Exception:
        return None
    if info is None:
        return None
    try:
        if isinstance(info, dict):
            profiles = info.get("changed_profiles") or info.get("unchanged_profiles") or {}
            if isinstance(profiles, dict) and uid in profiles:
                return profiles[uid]
            if uid in info and isinstance(info[uid], dict):
                return info[uid]
            return None
        profiles = getattr(info, "changed_profiles", {}) or {}
        if isinstance(profiles, dict) and uid in profiles:
            return profiles[uid]
    except Exception:
        pass
    return None
def _fetch_gender(self, uid) -> str | None:
    try:
        p = _fetch_profile(self, str(uid))
        g = p.get("gender") if isinstance(p, dict) else getattr(p, "gender", None)
        if g == 1 or str(g) == "1":
            return "female"
        if g == 0 or str(g) == "0":
            return "male"
    except Exception:
        pass
    return None
def _fetch_name(self, uid, fallback: str) -> str:
    try:
        uname = self.userName(uid)
        if uname and str(uname) != str(uid):
            return str(uname).strip()
    except Exception:
        pass
    try:
        p = _fetch_profile(self, str(uid))
        if isinstance(p, dict):
            name = p.get("zaloName") or p.get("displayName") or p.get("name")
        else:
            name = getattr(p, "zaloName", None) or getattr(p, "displayName", None)
        if name:
            return str(name).strip()
    except Exception as e:
        logger.error(f"[doggy] fetchName lỗi cho {uid}: {e}")
    return fallback
def _pick_category(self, uid_a, uid_b) -> dict:
    ga = _fetch_gender(self, uid_a)
    gb = _fetch_gender(self, uid_b)
    if ga == "male" and gb == "male":
        return CATS["gay"]
    if ga == "female" and gb == "female":
        return CATS["les"]
    return CATS["straight"]
def _get_group_member_uids(self, thread_id) -> list:
    try:
        ginfo = self.fetchGroupInfo(thread_id)
    except Exception as e:
        logger.error(f"[doggy] fetchGroupInfo: {e}")
        return []
    entry: dict = {}
    try:
        if isinstance(ginfo, dict):
            raw = ginfo.get("gridInfoMap") or ginfo.get("groupInfoMap") or ginfo.get("data") or {}
            if isinstance(raw, dict) and raw:
                first = next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else ginfo
            else:
                entry = ginfo
        else:
            entry = {}
    except Exception:
        entry = {}
    uids: list = []
    for key in ("currentMems", "updateMems"):
        val = entry.get(key) if isinstance(entry, dict) else None
        if isinstance(val, list):
            for m in val:
                if isinstance(m, dict):
                    uid = _clean_uid(m.get("id") or m.get("uid") or m.get("userId") or "")
                    if uid:
                        uids.append(uid)
    for key in ("memberIds", "memVerList", "members"):
        val = entry.get(key) if isinstance(entry, dict) else None
        if isinstance(val, list):
            for x in val:
                uid = _clean_uid((x.get("id") or x.get("uid") or x.get("userId")) if isinstance(x, dict) else x)
                if uid:
                    uids.append(uid)
    seen = set()
    out = []
    for u in uids:
        u = str(u).strip()
        if not u or u in seen:
            continue
        seen.add(u)
        out.append(u)
    return out
def _resolve_mentions(self, message, data):
    out = []
    seen = set()
    try:
        mentions = getattr(data, "mentions", None) or getattr(message, "mentions", None) or []
        if isinstance(mentions, str):
            import json as _json
            try:
                mentions = _json.loads(mentions)
            except Exception:
                mentions = []
        if isinstance(mentions, dict):
            mentions = list(mentions.values())
        for m in mentions or []:
            if isinstance(m, dict):
                m_uid = str(m.get("uid") or m.get("userId") or "")
                m_name = m.get("dName")
            else:
                m_uid = str(getattr(m, "uid", None) or getattr(m, "userId", "") or "")
                m_name = getattr(m, "dName", None)
            if not m_uid or m_uid == "-1" or m_uid in seen:
                continue
            seen.add(m_uid)
            out.append({"uid": m_uid, "name": m_name})
    except Exception:
        pass
    return out
def _resolve_quote(self, message, data):
    try:
        quote = getattr(data, "quote", None) or getattr(message, "quote", None)
        if quote:
            if isinstance(quote, dict):
                q_uid = quote.get("ownerId") or quote.get("uidFrom") or quote.get("uid")
                q_name = quote.get("fromD") or quote.get("dName")
            else:
                q_uid = getattr(quote, "ownerId", None) or getattr(quote, "uidFrom", None)
                q_name = getattr(quote, "fromD", None) or getattr(quote, "dName", None)
            if q_uid:
                return {"uid": str(q_uid), "name": q_name}
    except Exception:
        pass
    return None
def _send_caption(self, thread_id, thread_type, text, mentions_data=None):
    mention_obj = None
    if mentions_data and thread_type == ThreadType.GROUP:
        try:
            mention_list = [
                {"pos": int(off), "len": int(length), "uid": str(uid_item), "type": 0, "ignoreNickname": 0}
                for uid_item, off, length in mentions_data
            ]
            if len(mention_list) == 1:
                mention_obj = Mention(
                    str(mentions_data[0][0]),
                    length=int(mentions_data[0][2]),
                    offset=int(mentions_data[0][1]),
                    auto_format=True,
                )
            elif len(mention_list) > 1:
                mention_obj = MultiMention(mention_list)
        except Exception as e:
            logger.error(f"[doggy] build mention loi: {e}")
            mention_obj = None
    try:
        msg = Message(text=text, mention=mention_obj) if mention_obj else Message(text=text)
        if mention_obj and thread_type == ThreadType.GROUP:
            try:
                return self.sendMentionMessage(msg, str(thread_id), ttl=0)
            except Exception as e:
                logger.error(f"[doggy] sendMentionMessage loi, fallback send: {e}")
        return self.send(msg, str(thread_id), thread_type)
    except Exception as e:
        logger.error(f"[doggy] send text loi: {e}")
        try:
            return self.sendMessage(Message(text=text), str(thread_id), thread_type)
        except Exception:
            return None
def doggyCommand(self, message, data, userId, threadId, type):
    uid_a = str(userId)
    try:
        sender_name = getattr(data, "dName", None) or "Bạn"
    except Exception:
        sender_name = "Bạn"
    now = time.time()
    with _lock:
        last = _last_use.get(uid_a, 0)
        if now - last < COOLDOWN_SEC:
            remain = int(COOLDOWN_SEC - (now - last)) + 1
            try:
                self.replyMessageStyle(
                    f"⏳ Chờ {remain}s rồi gọi tiếp nhé~",
                    data, threadId, type, color="yl", title="WARNING", userId=userId,
                )
            except Exception:
                pass
            return
        _last_use[uid_a] = now
    text = (getattr(message, "text", None) or "")
    parts = str(text).split()
    first_arg = parts[1].lower() if len(parts) > 1 else ""
    if first_arg in ("help", "menu", "guide"):
        try:
            self.replyMessageStyle(
                "doggy: tag 2 người ngẫu nhiên.\n"
                "doggy @user1 @user2: ghép đúng 2 người được tag.\n"
                "doggy + tag/reply 1 người: ghép bạn với người đó.",
                data, threadId, type, color="yl", title="WARNING", userId=userId,
            )
        except Exception:
            pass
        return
    mentions = _resolve_mentions(self, message, data)
    quote = _resolve_quote(self, message, data)
    pair_a = uid_a
    pair_a_name = str(sender_name)
    pair_b = None
    pair_b_name = None
    if len(mentions) >= 2:
        pair_a = mentions[0]["uid"]
        pair_a_name = mentions[0].get("name")
        pair_b = mentions[1]["uid"]
        pair_b_name = mentions[1].get("name")
    elif len(mentions) == 1:
        pair_b = mentions[0]["uid"]
        pair_b_name = mentions[0].get("name")
    elif quote:
        pair_b = quote["uid"]
        pair_b_name = quote.get("name")
    else:
        if type == ThreadType.GROUP:
            try:
                others = [m for m in _get_group_member_uids(self, threadId) if m and m != uid_a]
                if len(others) >= 2:
                    pair_a, pair_b = random.sample(others, 2)
                    pair_a_name = None
                elif len(others) == 1:
                    pair_b = others[0]
            except Exception:
                pass
        if pair_b is None:
            pair_b = uid_a
    uid_a = _clean_uid(pair_a)
    uid_b = _clean_uid(pair_b)
    name_a = pair_a_name or _fetch_name(self, uid_a, f"Người dùng {str(uid_a)[-4:]}")
    name_b = pair_b_name or _fetch_name(self, uid_b, f"Người dùng {str(uid_b)[-4:]}")
    cat = _pick_category(self, uid_a, uid_b)
    gif_path = _get_gif(cat)
    caption = f"Anh @{name_a} làm sướng không bé @{name_b} :wipe"
    off_a = _utf16_len("Anh ")
    len_a = _utf16_len(f"@{name_a}")
    off_b = _utf16_len(f"Anh @{name_a} làm sướng không bé ")
    len_b = _utf16_len(f"@{name_b}")
    mentions = [(uid_a, off_a, len_a), (uid_b, off_b, len_b)]
    try:
        _send_caption(self, threadId, type, caption, mentions)
    except Exception as e:
        logger.error(f"[doggy] gửi caption lỗi: {e}")
    if gif_path:
        sent = False
        try:
            upload_res = self._uploadImage(gif_path, threadId, type)
            thumb_url = None
            if isinstance(upload_res, dict):
                thumb_url = upload_res.get("thumbUrl") or upload_res.get("normalUrl") or upload_res.get("hdUrl")
            if thumb_url:
                try:
                    from PIL import Image as _Image
                    im = _Image.open(gif_path)
                    gw, gh = im.size
                except Exception:
                    gw, gh = 500, 500
                self.sendLocalGif(gif_path, thumb_url, threadId, type, gifName="doggy.gif", width=gw, height=gh)
                sent = True
            else:
                logger.error(f"[doggy] _uploadImage không trả URL hợp lệ: {upload_res!r}")
        except Exception as e:
            logger.error(f"[doggy] sendLocalGif lỗi: {e}")
        if not sent:
            try:
                self.sendLocalImage(gif_path, threadId, type)
            except Exception as e:
                logger.error(f"[doggy] sendLocalImage lỗi: {e}")
    else:
        try:
            self.replyMessageStyle(
                f"❌ Không có gif doggy ({cat['label']}) trong cache, thử lại sau.",
                data, threadId, type, color="r", title="FAILED", userId=userId,
            )
        except Exception:
            pass
_migrate_old_cache()
for _c in CATS.values():
    try:
        os.makedirs(os.path.join(CACHE_ROOT, _c["dir"]), exist_ok=True)
    except Exception:
        pass
dependencies = {
    "name":        "doggy",
    "permission":  0,
    "cooldown":    5,
    "description": "Gif doggy theo giới tính: tay không tag 2 ngẫu nhiên, tag 2 người ghép đúng 2 người đó",
    "alias":       ["doggy"],
    "main":        doggyCommand,
}