from __future__ import annotations
import os
import re
import time
import hashlib
import logging
import random
import threading
import json
try:
    import requests
except ImportError:
    requests = None
from api.util.Enum import ThreadType
from api.util.msg import Message, Mention, MultiMention
from PIL import Image
logger = logging.getLogger("kiss")
CACHE_DIR = os.path.join("data", "cache", "kiss")
os.makedirs(CACHE_DIR, exist_ok=True)
GIF_APIS = [
    ("purrbot", "https://api.purrbot.site/v2/img/sfw/kiss/gif"),
    ("otakugifs", "https://otakugifs.xyz/gif?reaction=kiss"),
    ("nekosbest", "https://nekos.best/api/v2/kiss"),
]
GIF_FALLBACK = []
GIF_LINKS = list(GIF_FALLBACK)
COOLDOWN_SEC = 3
_last_use: dict[str, float] = {}
_lock = threading.Lock()
def _utf16_len(s: str) -> int:
    return len(str(s).encode("utf-16-le")) // 2
def _fetch_name(self, uid, data=None, is_sender=False) -> str:
    uid = str(uid)
    if is_sender and data is not None:
        dname = getattr(data, "dName", None)
        if dname:
            return str(dname).strip()
    try:
        uname = self.userName(uid)
        if uname and uname != uid:
            return str(uname).strip()
    except Exception:
        pass
    try:
        info = self.fetchUserInfo(uid)
        if info is not None:
            profiles = getattr(info, "changed_profiles", {}) or {}
            profile = profiles.get(uid, {}) if isinstance(profiles, dict) else {}
            if not profile and isinstance(info, dict):
                profile = info.get(uid, {}) or info.get("changed_profiles", {}).get(uid, {}) or {}
            if isinstance(profile, dict):
                name = profile.get("displayName") or profile.get("zaloName") or profile.get("name")
                if name:
                    return str(name).strip()
    except Exception as e:
        logger.error(f"[kiss] fetchUserInfo lỗi cho {uid}: {e}")
    return uid
def _get_group_member_ids(self, threadId) -> list:
    uids = []
    try:
        ginfo = self.fetchGroupInfo(threadId)
    except Exception as e:
        logger.error(f"[kiss] fetchGroupInfo: {e}")
        return []
    entry = {}
    try:
        if isinstance(ginfo, dict):
            raw = ginfo.get("gridInfoMap") or ginfo.get("groupInfoMap") or ginfo.get("data") or {}
            if isinstance(raw, dict) and raw:
                first = next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else ginfo
            else:
                entry = ginfo
        else:
            raw = getattr(ginfo, "gridInfoMap", None) or getattr(ginfo, "groupInfoMap", None) or {}
            if isinstance(raw, dict) and raw:
                first = next(iter(raw.values()), None)
                entry = first if isinstance(first, dict) else {}
            else:
                entry = {}
                for attr in (
                    "memVerList", "memberIds", "members", "topMemberIds",
                    "currentMems", "memList", "participantIds",
                ):
                    if hasattr(ginfo, attr):
                        entry[attr] = getattr(ginfo, attr)
    except Exception as e:
        logger.error(f"[kiss] parse ginfo: {e}")
    candidates = []
    for key in (
        "memVerList", "memberIds", "members", "topMemberIds",
        "currentMems", "memList", "participantIds", "userIds",
    ):
        val = entry.get(key) if isinstance(entry, dict) else None
        if val:
            candidates.append(val)
    for val in candidates:
        if isinstance(val, dict):
            for k, v in val.items():
                if str(k).isdigit() or len(str(k)) > 8:
                    uids.append(str(k))
                elif isinstance(v, dict):
                    uid = v.get("id") or v.get("uid") or v.get("userId")
                    if uid:
                        uids.append(str(uid))
                elif v is not None and (str(v).isdigit() or len(str(v)) > 8):
                    uids.append(str(v))
        elif isinstance(val, (list, tuple, set)):
            for item in val:
                if isinstance(item, dict):
                    uid = item.get("id") or item.get("uid") or item.get("userId")
                    if uid:
                        uids.append(str(uid))
                else:
                    s = str(item)
                    if "_" in s:
                        s = s.split("_")[0]
                    if s and s != "-1":
                        uids.append(s)
    seen = set()
    out = []
    bot_uid = str(getattr(self, "uid", "") or getattr(self, "userId", "") or "")
    for u in uids:
        u = str(u).strip()
        if not u or u == "-1" or u in seen:
            continue
        if bot_uid and u == bot_uid:
            continue
        seen.add(u)
        out.append(u)
    return out
def _extract_targets(self, message, data, userId, threadId) -> tuple[str, str]:
    uid = str(userId)
    mentions = []
    raw_mentions = getattr(data, "mentions", None) or getattr(message, "mentions", None)
    if raw_mentions:
        if isinstance(raw_mentions, str):
            try:
                raw_mentions = json.loads(raw_mentions)
            except Exception:
                raw_mentions = []
        if isinstance(raw_mentions, dict):
            raw_mentions = list(raw_mentions.values())
        for m in raw_mentions or []:
            if isinstance(m, dict):
                m_uid = str(m.get("uid") or m.get("userId") or "")
            else:
                m_uid = str(getattr(m, "uid", None) or getattr(m, "userId", "") or "")
            if m_uid and m_uid != "-1" and m_uid not in mentions:
                mentions.append(m_uid)
    text = getattr(message, "text", None) or str(message)
    parts = str(text).split()
    args = parts[1:] if len(parts) > 1 else []
    for a in args:
        a_clean = str(a).strip().lstrip("@")
        if a_clean.isdigit() and len(a_clean) >= 8 and a_clean not in mentions:
            mentions.append(a_clean)
    if len(mentions) >= 2:
        return mentions[0], mentions[1]
    if len(mentions) == 1:
        target = mentions[0]
        if target != uid:
            return uid, target
        mems = _get_group_member_ids(self, threadId)
        other_mems = [m for m in mems if m != uid]
        if other_mems:
            return uid, random.choice(other_mems)
        return uid, uid
    quote = getattr(data, "quote", None) or getattr(message, "quote", None)
    if quote:
        owner = getattr(quote, "ownerId", None) or getattr(quote, "uidFrom", None)
        if owner:
            owner_str = str(owner)
            if owner_str != uid:
                return uid, owner_str
    mems = _get_group_member_ids(self, threadId)
    if len(mems) >= 2:
        sampled = random.sample(mems, 2)
        return sampled[0], sampled[1]
    elif len(mems) == 1:
        if mems[0] != uid:
            return uid, mems[0]
        return uid, mems[0]
    return uid, uid
def _cache_path(url: str) -> str:
    h = hashlib.md5(url.encode("utf-8")).hexdigest()
    ext = ".gif"
    if ".png" in url.lower():
        ext = ".png"
    elif ".jpg" in url.lower() or ".jpeg" in url.lower():
        ext = ".jpg"
    elif ".webp" in url.lower():
        ext = ".webp"
    return os.path.join(CACHE_DIR, f"{h}{ext}")
def _ensure_cached(url: str) -> str | None:
    path = _cache_path(url)
    if os.path.isfile(path) and os.path.getsize(path) > 5000:
        try:
            with open(path, "rb") as f:
                head = f.read(6)
            if head[:3] in (b"GIF", b"\x89PN", b"\xff\xd8"):
                return path
            os.remove(path)
        except Exception:
            pass
    if requests is None:
        logger.error("[kiss] thiếu thư viện requests — pip install requests")
        return None
    try:
        r = requests.get(
            url,
            timeout=25,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "image/gif,image/*,*/*",
            },
        )
        r.raise_for_status()
        ct = (r.headers.get("Content-Type") or "").lower()
        data = r.content
        if "text/html" in ct or "application/json" in ct:
            return None
        if len(data) < 5000:
            return None
        if not (data[:3] == b"GIF" or data[:4] == b"\x89PNG" or data[:2] == b"\xff\xd8"):
            return None
        with open(path, "wb") as f:
            f.write(data)
        return path
    except Exception as e:
        logger.error(f"[kiss] tải GIF lỗi ({url}): {e}")
        try:
            if os.path.isfile(path):
                os.remove(path)
        except Exception:
            pass
        return None
def _parse_gif_response(source_name, data):
    if not isinstance(data, dict):
        return None
    if source_name == "purrbot":
        url = data.get("link")
    elif source_name == "otakugifs":
        url = data.get("url")
    elif source_name == "nekosbest":
        results = data.get("results")
        url = results[0].get("url") if results and isinstance(results, list) else None
    else:
        url = None
    if url and isinstance(url, str) and url.startswith("http"):
        return url
    return None
def _fetch_api_url() -> str | None:
    if requests is None:
        return None
    for source_name, api_url in GIF_APIS:
        try:
            r = requests.get(api_url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            data = r.json()
            url = _parse_gif_response(source_name, data)
            if url:
                return url
            logger.error(f"[kiss] {source_name} trả JSON không đúng format: {data}")
        except Exception as e:
            logger.error(f"[kiss] API {source_name} lỗi: {e}")
    return None
def _pick_gif() -> str | None:
    try:
        for name in os.listdir(CACHE_DIR):
            fp = os.path.join(CACHE_DIR, name)
            try:
                if os.path.isfile(fp) and os.path.getsize(fp) < 5000:
                    os.remove(fp)
            except Exception:
                pass
    except Exception:
        pass
    api_url = _fetch_api_url()
    if api_url:
        p = _ensure_cached(api_url)
        if p:
            return p
    links = list(GIF_FALLBACK)
    random.shuffle(links)
    for url in links:
        p = _ensure_cached(url)
        if p:
            return p
    logger.error("[kiss] Không lấy được GIF từ mọi nguồn API lẫn fallback")
    return None
def _send_text_with_mentions(self, threadId, type, text, mentions_data=None):
    mention_obj = None
    if mentions_data and type == ThreadType.GROUP:
        try:
            mention_list = []
            for uid_item, off, length in mentions_data:
                mention_list.append({
                    "pos": int(off),
                    "len": int(length),
                    "uid": str(uid_item),
                    "type": 0,
                    "ignoreNickname": 0,
                })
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
            logger.error(f"[kiss] build mention loi: {e}")
            mention_obj = None
    try:
        msg = Message(text=text, mention=mention_obj) if mention_obj else Message(text=text)
        if mention_obj and type == ThreadType.GROUP:
            try:
                return self.sendMentionMessage(msg, str(threadId), ttl=0)
            except Exception as e:
                logger.error(f"[kiss] sendMentionMessage loi, fallback send: {e}")
        return self.send(msg, str(threadId), type)
    except Exception as e:
        logger.error(f"[kiss] send text loi: {e}")
        try:
            return self.sendMessage(Message(text=text), str(threadId), type)
        except Exception:
            return None
def kissCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    now = time.time()
    with _lock:
        last = _last_use.get(uid, 0)
        if now - last < COOLDOWN_SEC:
            remain = int(COOLDOWN_SEC - (now - last)) + 1
            try:
                self.replyMessageStyle(
                    f"Chờ {remain}s rồi hôn tiếp nhé~",
                    data, threadId, type, color="yl", title="WARNING", userId=userId,
                )
            except Exception:
                pass
            return
        _last_use[uid] = now
    target_a, target_b = _extract_targets(self, message, data, userId, threadId)
    name_a = _fetch_name(self, target_a, data=data if target_a == uid else None, is_sender=(target_a == uid)) or "Ai đó"
    name_b = _fetch_name(self, target_b, data=data if target_b == uid else None, is_sender=(target_b == uid)) or "Ai đó"
    if len(name_a) > 24:
        name_a = name_a[:22] + "…"
    if len(name_b) > 24:
        name_b = name_b[:22] + "…"
    tag_a = f"@{name_a}"
    tag_b = f"@{name_b}"
    if target_a == target_b:
        pre_text = "🥰 "
        mid_text = " tự ôm hôn chính mình ủm chụt!"
        body = f"{pre_text}{tag_a}{mid_text}"
        off_a = _utf16_len(pre_text)
        len_a = _utf16_len(tag_a)
        mentions = [(target_a, off_a, len_a)]
    else:
        pre_text = "🥰 "
        mid_text = " hôn "
        suf_text = " ủm chụt!"
        body = f"{pre_text}{tag_a}{mid_text}{tag_b}{suf_text}"
        off_a = _utf16_len(pre_text)
        len_a = _utf16_len(tag_a)
        off_b = off_a + len_a + _utf16_len(mid_text)
        len_b = _utf16_len(tag_b)
        mentions = [
            (target_a, off_a, len_a),
            (target_b, off_b, len_b),
        ]
    gif_path = _pick_gif()
    if not gif_path:
        _send_text_with_mentions(self, threadId, type, body, mentions)
        return
    sent = False
    try:
        upload_res = self._uploadImage(gif_path, threadId, type)
        thumb_url = None
        if isinstance(upload_res, dict):
            thumb_url = upload_res.get("thumbUrl") or upload_res.get("normalUrl") or upload_res.get("hdUrl")
        if not thumb_url:
            logger.error(f"[kiss] _uploadImage không trả URL hợp lệ cho thumbnail: {upload_res!r}")
        else:
            try:
                im = Image.open(gif_path)
                gw, gh = im.size
            except Exception:
                gw, gh = 500, 500
            self.sendLocalGif(
                gif_path, thumb_url, threadId, type,
                gifName="kiss.gif", width=gw, height=gh,
            )
            sent = True
    except Exception as e:
        logger.error(f"[kiss] sendLocalGif lỗi: {e}")
    if not sent:
        try:
            self.sendLocalImage(gif_path, threadId, type)
            sent = True
        except Exception as e:
            logger.error(f"[kiss] sendLocalImage lỗi: {e}")
    _send_text_with_mentions(self, threadId, type, body, mentions)
dependencies = {
    "name":        "kiss",
    "permission":  0,
    "cooldown":    0,
    "description": "Hôn ai đó bằng GIF dễ thương",
    "alias":       ["hon", "hôn", "kiss"],
    "main":        kissCommand,
}