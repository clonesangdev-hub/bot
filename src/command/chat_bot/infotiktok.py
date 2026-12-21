import os
import re
import json
import uuid
import threading
import urllib.parse
import httpx
import requests
import urllib3
urllib3.disable_warnings()
from app.core.index import *
from app.module.utils import MediaCache
from src.services.pillow.tiktokProfileCard import draw_tiktok_profile_card
from src.services.tiktok_proxy import (
    get_fake_headers,
    make_http_request,
    _PROXY_MGR,
)
TikwmBase = "https://www.tikwm.com"
INFO_CAPTIONS = [
    "Hồ sơ TikTok chất lượng cao đã sẵn sàng! ✨",
    "Thông tin tài khoản TikTok bạn yêu cầu! 📊",
    "Chi tiết hồ sơ TikTok chuẩn xác! 🔎",
    "Báo cáo người dùng TikTok gửi đến bạn! 📡",
]
_cap_idx = 0
def _next_caption():
    global _cap_idx
    cap = INFO_CAPTIONS[_cap_idx % len(INFO_CAPTIONS)]
    _cap_idx += 1
    return cap
def _fetch_tikwm_user_info(unique_id):
    hosts = ["https://www.tikwm.com", "https://tikwm.com"]
    for host in hosts:
        url = f"{host}/api/user/info"
        try:
            j = make_http_request("GET", url, params={"unique_id": unique_id}, headers={"Referer": f"{host}/"}, timeout=12)
            if j and j.get("code") in (0, None) and j.get("data"):
                d = j["data"]
                user = d.get("user") or {}
                stats = d.get("stats") or {}
                if user:
                    return {"user": user, "stats": stats}, f"{host} user/info GET OK"
            j2 = make_http_request("POST", url, data={"unique_id": unique_id}, headers={"Referer": f"{host}/"}, timeout=12)
            if j2 and j2.get("code") in (0, None) and j2.get("data"):
                d = j2["data"]
                user = d.get("user") or {}
                stats = d.get("stats") or {}
                if user:
                    return {"user": user, "stats": stats}, f"{host} user/info POST OK"
        except Exception:
            continue
    return None, "tikwm user/info failed"
def _fetch_tikwm_posts(unique_id):
    hosts = ["https://www.tikwm.com", "https://tikwm.com"]
    for host in hosts:
        url = f"{host}/api/user/posts"
        try:
            j = make_http_request("GET", url, params={"unique_id": unique_id, "count": 1, "cursor": 0}, headers={"Referer": f"{host}/"}, timeout=12)
            if j and j.get("code") in (0, None) and j.get("data"):
                d = j["data"]
                author = d.get("author") or {}
                videos = d.get("videos") or []
                if not author and videos:
                    author = (videos[0] or {}).get("author") or {}
                if author:
                    stats = {
                        "followerCount": author.get("followerCount", author.get("fans", 0)),
                        "followingCount": author.get("followingCount", author.get("following", 0)),
                        "heartCount": author.get("heartCount", author.get("heart", 0)),
                        "videoCount": author.get("videoCount", d.get("total", 0)),
                        "friendCount": author.get("friendCount", 0),
                    }
                    user = {
                        "id": author.get("id", ""),
                        "uniqueId": author.get("unique_id", unique_id),
                        "nickname": author.get("nickname", ""),
                        "avatarLarger": author.get("avatar", ""),
                        "signature": author.get("signature", ""),
                        "verified": author.get("verified", False),
                    }
                    return {"user": user, "stats": stats}, f"{host} user/posts OK"
        except Exception:
            continue
    return None, "tikwm user/posts failed"
def _fetch_tiklydown_user(unique_id):
    try:
        url = f"https://api.tiklydown.eu.org/api/user?username={urllib.parse.quote(unique_id)}"
        j = make_http_request("GET", url, timeout=12)
        if j:
            data = j.get("result") or j.get("data") or {}
            if data:
                user_raw = data.get("user") or data
                stats_raw = data.get("stats") or {}
                user = {
                    "id": str(user_raw.get("id") or ""),
                    "uniqueId": user_raw.get("unique_id") or user_raw.get("uniqueId") or unique_id,
                    "nickname": user_raw.get("nickname") or user_raw.get("name") or "",
                    "avatarLarger": user_raw.get("avatar_larger") or user_raw.get("avatar") or "",
                    "signature": user_raw.get("signature") or user_raw.get("bio") or "",
                    "verified": bool(user_raw.get("verified")),
                    "privateAccount": bool(user_raw.get("is_private") or user_raw.get("privateAccount")),
                }
                stats = {
                    "followerCount": stats_raw.get("follower_count") or stats_raw.get("followers") or 0,
                    "followingCount": stats_raw.get("following_count") or stats_raw.get("following") or 0,
                    "heartCount": stats_raw.get("heart_count") or stats_raw.get("likes") or 0,
                    "videoCount": stats_raw.get("video_count") or stats_raw.get("videos") or 0,
                    "friendCount": stats_raw.get("friend_count") or 0,
                }
                return {"user": user, "stats": stats}, "tiklydown user OK"
    except Exception:
        pass
    return None, "tiklydown failed"
def _fetch_tiktok_html_scrape(unique_id):
    url = f"https://www.tiktok.com/@{unique_id}"
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
            "Referer": "https://www.tiktok.com/",
        }
        with httpx.Client(timeout=12, verify=False, follow_redirects=True, headers=headers) as c:
            r = c.get(url)
            if r.status_code == 200:
                m_univ = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', r.text, re.S)
                if m_univ:
                    try:
                        state = json.loads(m_univ.group(1))
                        scope = state.get("__DEFAULT_SCOPE__") or {}
                        user_detail = scope.get("webapp.user-detail") or {}
                        status_code = user_detail.get("statusCode")
                        if status_code in (10221, 10202):
                            return {"_not_found": True}, f"tiktok user not found ({status_code})"
                        user_info = user_detail.get("userInfo") or {}
                        if user_info.get("user"):
                            merged_stats = dict(user_info.get("stats") or {})
                            stats_v2 = user_info.get("statsV2") or {}
                            for k in ("followerCount", "followingCount", "heartCount", "heart", "videoCount", "friendCount"):
                                v = stats_v2.get(k)
                                if v is not None and str(v).isdigit():
                                    merged_stats[k] = int(v)
                            return {"user": user_info["user"], "stats": merged_stats}, "tiktok html UNIVERSAL_DATA OK"
                    except Exception:
                        pass
                m_next = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', r.text, re.S)
                if m_next:
                    try:
                        state = json.loads(m_next.group(1))
                        page_props = state.get("props", {}).get("pageProps", {})
                        user_info = page_props.get("userInfo") or {}
                        if user_info.get("user"):
                            return user_info, "tiktok html NEXT_DATA OK"
                    except Exception:
                        pass
                m_sigi = re.search(r'<script id="SIGI_STATE"[^>]*>(.*?)</script>', r.text, re.S)
                if m_sigi:
                    try:
                        state = json.loads(m_sigi.group(1))
                        user_module = state.get("UserModule") or {}
                        users = user_module.get("users") or {}
                        stats_map = user_module.get("stats") or {}
                        if users:
                            user = list(users.values())[0]
                            uid = user.get("id")
                            stats = stats_map.get(uid) or stats_map.get(unique_id) or {}
                            return {"user": user, "stats": stats}, "tiktok html SIGI_STATE OK"
                    except Exception:
                        pass
    except Exception as e:
        return None, f"tiktok html error {e}"
    return None, "tiktok html scrape failed"
def _fetch_profile(unique_id):
    fetchers = [
        _fetch_tiktok_html_scrape,
        _fetch_tiklydown_user,
        _fetch_tikwm_user_info,
        _fetch_tikwm_posts,
    ]
    logs = []
    for fn in fetchers:
        data, log = fn(unique_id)
        logs.append(log)
        if data and data.get("_not_found"):
            return None, logs
        if data and (data.get("user") or data.get("stats")):
            return data, logs
    try:
        import yt_dlp
        proxy = _PROXY_MGR.get_proxy()
        opts = {"quiet": True, "extract_flat": True, "no_warnings": True}
        if proxy:
            opts["proxy"] = proxy
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"https://www.tiktok.com/@{unique_id}", download=False)
            if info:
                user = {
                    "id": str(info.get("id") or ""),
                    "uniqueId": info.get("uploader_id") or unique_id,
                    "nickname": info.get("uploader") or info.get("title") or unique_id,
                    "avatarLarger": info.get("thumbnail") or "",
                    "signature": info.get("description") or "",
                    "verified": False,
                }
                stats = {
                    "followerCount": info.get("channel_follower_count") or 0,
                    "followingCount": 0,
                    "heartCount": 0,
                    "videoCount": info.get("playlist_count") or 0,
                    "friendCount": 0,
                }
                return {"user": user, "stats": stats}, logs + ["yt-dlp OK"]
    except Exception:
        pass
    return None, logs
def _ensure_state(self):
    if not hasattr(self, "MediaCache"):
        self.MediaCache = MediaCache()
def InfoTiktokCommand(self, message, data, userId, threadId, thread_type):
    _ensure_state(self)
    raw = (getattr(message, "text", None) or str(message) or "").strip()
    prefix = getattr(self, "prefix", "") or ""
    body = raw[len(prefix):].strip() if prefix and raw.startswith(prefix) else raw
    parts = body.split(None, 1)
    cmd = parts[0].lower() if parts else ""
    if cmd not in ("infotiktok", "infott", "tiktokinfo"):
        return
    arg = parts[1].strip() if len(parts) > 1 else ""
    arg = re.sub(r"^https?://(www\.|m\.)?tiktok\.com/@", "", arg)
    arg = arg.split("?")[0].split("/")[0]
    arg = arg.lstrip("@").strip()
    if not arg:
        return self.sendMentionStyle(
            f"⚠️ Cú pháp: {prefix}infott @unique_id (hoặc dán link tiktok.com/@username)",
            userId, threadId, thread_type,
        )
    self.sendReaction(data, "🔍", threadId, thread_type, 100000000)
    def _do_fetch():
        profile, logs = _fetch_profile(arg)
        if not profile:
            self.sendReaction(data, "❌", threadId, thread_type, 100000000)
            return self.sendMentionStyle(
                f"⚠️ Không tìm thấy thông tin tài khoản TikTok @{arg}!\nHãy kiểm tra lại ID chính xác.",
                userId, threadId, thread_type,
            )
        cache_dir = "data/assets/cache/tiktok"
        os.makedirs(cache_dir, exist_ok=True)
        card_path = f"{cache_dir}/{uuid.uuid4().hex}.jpg"
        image_url = None
        try:
            draw_tiktok_profile_card(profile, card_path)
            res = self._uploadImage(card_path, threadId, thread_type)
            if isinstance(res, dict):
                image_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                image_url = res
        except Exception:
            pass
        finally:
            if card_path and os.path.exists(card_path):
                try:
                    os.remove(card_path)
                except Exception:
                    pass
        name = self.userName(userId) or str(userId)
        mention_text = f"@{name}"
        caption = f"📊 {mention_text} {_next_caption()}"
        if image_url:
            try:
                self.sendRemoteImage(
                    image_url, threadId, thread_type,
                    width=1200, height=1500,
                    message=Message(
                        text=caption,
                        mention=Mention(userId, length=len(mention_text), offset=3),
                    ),
                )
                self.sendReaction(data, "/-ok", threadId, thread_type, 100000000)
                return
            except Exception:
                pass
        u = profile.get("user") or {}
        st = profile.get("stats") or {}
        nick = u.get("nickname") or arg
        f_cnt = st.get("followerCount") or 0
        v_cnt = st.get("videoCount") or 0
        h_cnt = st.get("heartCount") or 0
        self.sendMentionStyle(
            f"👤 TikTok @{arg} ({nick})\n"
            f"• Người theo dõi: {f_cnt:,}\n"
            f"• Lượt thích: {h_cnt:,}\n"
            f"• Số video: {v_cnt:,}",
            userId, threadId, thread_type,
        )
        self.sendReaction(data, "/-ok", threadId, thread_type, 100000000)
    threading.Thread(target=_do_fetch, daemon=True).start()
dependencies = {
    "name": "infotiktok",
    "permission": 0,
    "cooldown": 5,
    "description": "infotiktok @unique_id - Xem thông tin profile TikTok chuẩn điện ảnh (Fake IP chống block)",
    "alias": ["infotiktok", "infott", "tiktokinfo"],
    "main": InfoTiktokCommand,
}