import os
import re
import time
import uuid
import threading
import subprocess
import asyncio
import random
import httpx
import requests
import urllib3
urllib3.disable_warnings()
from app.core.index import *
from app.module.utils import MediaCache
from src.services.pillow.tiktokListCard import draw_tiktok_list
from src.services.pillow.tiktokCard import draw_tiktok_card
from src.services.tiktok_proxy import (
    get_fake_headers,
    make_http_request,
    _PROXY_MGR,
)
Platf       = "tiktok"
Timeout     = 120
TikwmBase   = "https://www.tikwm.com"
TIKTOK_CAPTIONS = [
    "Video chất lượng cao từ TikTok gửi đến bạn! 🎵",
    "Nội dung thịnh hành từ TikTok! 🎬",
    "Thưởng thức video TikTok bạn yêu cầu! 🎶",
    "Khoảnh khắc thú vị từ TikTok! ✨",
    "TikTok vibe xịn xò dành cho bạn! 🔥",
]
_cap_idx = 0
def _next_caption():
    global _cap_idx
    cap = TIKTOK_CAPTIONS[_cap_idx % len(TIKTOK_CAPTIONS)]
    _cap_idx += 1
    return cap
def _pick(d, *keys, default=None):
    cur = d
    for k in keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur
def _fmt_ms(ms):
    try:
        ms = int(ms or 0)
    except Exception:
        return "00:00"
    sec = ms if ms < 10000 else ms // 1000
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
def _fmt_num(n):
    try:
        n = int(n)
    except Exception:
        return "0"
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)
def _extract_number(text):
    cleaned = re.sub(r"@\S+", "", text or "")
    m = re.search(r"\b(\d+)\b", cleaned)
    return m.group(1) if m else None
def _is_tiktok_url(text):
    return bool(re.search(r"https?://(www\.|vm\.|vt\.|m\.)?tiktok\.com/\S+", text or ""))
def _normalize_item(x):
    if not isinstance(x, dict):
        return {}
    vid_id = str(x.get("video_id") or x.get("id") or x.get("aweme_id") or "")
    desc = x.get("title") or x.get("desc") or ""
    author = x.get("author") or {}
    if not isinstance(author, dict):
        author = {"unique_id": str(author), "nickname": str(author)}
    cov = x.get("cover") or x.get("origin_cover") or x.get("thumbnail") or ""
    if isinstance(cov, list) and cov:
        cov = cov[0]
    dur = x.get("duration") or 0
    if dur < 1000 and dur > 0:
        dur = int(dur * 1000)
    play_url = x.get("play") or x.get("video_url") or x.get("wmplay") or x.get("url") or ""
    hd_url = x.get("hdplay") or x.get("play") or x.get("video_url") or x.get("noWatermark") or play_url
    if play_url.startswith("/"):
        play_url = f"https://www.tikwm.com{play_url}"
    if hd_url.startswith("/"):
        hd_url = f"https://www.tikwm.com{hd_url}"
    stat = x.get("stat") or {}
    play_cnt = int(x.get("play_count") or stat.get("playCount") or x.get("playCount") or 0)
    digg_cnt = int(x.get("digg_count") or stat.get("diggCount") or x.get("diggCount") or 0)
    cmt_cnt = int(x.get("comment_count") or stat.get("commentCount") or x.get("commentCount") or 0)
    share_cnt = int(x.get("share_count") or stat.get("shareCount") or x.get("shareCount") or 0)
    music_data = x.get("music_info") or x.get("music") or {}
    if isinstance(music_data, dict):
        m_title = music_data.get("title") or ""
        m_author = music_data.get("author") or ""
        m_url = music_data.get("play") or music_data.get("url") or ""
        m_cov = music_data.get("cover") or ""
    else:
        m_title = str(music_data) if music_data else ""
        m_author = ""
        m_url = ""
        m_cov = ""
    return {
        "id": vid_id,
        "desc": desc,
        "stat": {
            "playCount": play_cnt,
            "diggCount": digg_cnt,
            "commentCount": cmt_cnt,
            "shareCount": share_cnt,
        },
        "video": {
            "url": play_url,
            "noWatermarkUrl": hd_url,
            "cover": cov,
            "duration": dur or 1000,
        },
        "author": author,
        "music": {
            "title": m_title,
            "author": m_author,
            "url": m_url,
            "cover": m_cov,
        },
    }
def _search_tikwm(keywords, limit=9):
    base_hosts = ["https://www.tikwm.com", "https://tikwm.com"]
    endpoints = ["/api/feed/search", "/api/challenge/search"]
    for host in base_hosts:
        for ep in endpoints:
            url = f"{host}{ep}"
            for method in ["POST", "GET"]:
                try:
                    payload = {"keywords": keywords, "count": limit, "cursor": 0, "web": 1}
                    j = make_http_request(
                        method=method,
                        url=url,
                        data=payload if method == "POST" else None,
                        params=payload if method == "GET" else None,
                        headers={"Referer": f"{host}/"},
                        timeout=12
                    )
                    if not j or j.get("code") not in (0, None):
                        continue
                    data = j.get("data") or {}
                    items = []
                    if isinstance(data, dict):
                        items = data.get("videos") or data.get("challenge_list") or data.get("list") or []
                    elif isinstance(data, list):
                        items = data
                    if not isinstance(items, list):
                        continue
                    out = []
                    for it in items:
                        v = _normalize_item(it)
                        if v.get("id"):
                            out.append(v)
                        if len(out) >= limit:
                            break
                    if out:
                        return out
                except Exception:
                    continue
    return []
def _search_tiktok_web_direct(keywords, limit=9):
    search_url = "https://www.tiktok.com/api/search/general/full/"
    try:
        j = make_http_request("GET", search_url, params={"keyword": keywords, "offset": 0, "count": limit}, headers={"Referer": "https://www.tiktok.com/"}, timeout=10)
        if j:
            data_list = j.get("data") or []
            out = []
            for entry in data_list:
                item_data = entry.get("item") or entry
                if not isinstance(item_data, dict):
                    continue
                v = _normalize_item(item_data)
                if v.get("id"):
                    out.append(v)
                if len(out) >= limit:
                    break
            if out:
                return out
    except Exception:
        pass
    return []
def _search_tiktok_ytdlp(keywords, limit=9):
    try:
        import yt_dlp
        tag_url = f"https://www.tiktok.com/tag/{keywords.replace(' ', '')}"
        proxy = _PROXY_MGR.get_proxy()
        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
            "playlist_items": f"1:{limit}",
        }
        if proxy:
            opts["proxy"] = proxy
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(tag_url, download=False)
            if info and "entries" in info:
                out = []
                for e in info.get("entries") or []:
                    if not e or not e.get("id"):
                        continue
                    v = {
                        "id": str(e.get("id")),
                        "desc": e.get("title") or e.get("description") or "",
                        "author": {"unique_id": e.get("uploader_id") or "", "nickname": e.get("uploader") or ""},
                        "music": {"title": "", "author": "", "url": "", "cover": ""},
                        "stat": {
                            "playCount": e.get("view_count", 0),
                            "diggCount": e.get("like_count", 0),
                            "commentCount": 0,
                            "shareCount": 0
                        },
                        "video": {
                            "url": e.get("url", ""),
                            "noWatermarkUrl": e.get("url", ""),
                            "cover": e.get("thumbnail", ""),
                            "duration": int((e.get("duration") or 0) * 1000)
                        },
                    }
                    out.append(v)
                    if len(out) >= limit:
                        break
                if out:
                    return out
    except Exception:
        pass
    return []
def _search_tiktok_bing(keywords, limit=9):
    from concurrent.futures import ThreadPoolExecutor
    import html as _html
    urls = []
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    }
    try:
        r = requests.get(
            "https://www.bing.com/videos/search",
            params={"q": f"site:tiktok.com {keywords}"},
            headers=headers,
            timeout=10,
        )
        if r.status_code == 200:
            raw = _html.unescape(r.text).replace("\\/", "/")
            found = re.findall(r"https://www\.tiktok\.com/@[^/\"'&<>\s\\]+/video/\d+", raw)
            seen = set()
            for u in found:
                if u not in seen:
                    seen.add(u)
                    urls.append(u)
                if len(urls) >= limit:
                    break
    except Exception:
        pass
    if not urls:
        return []
    def _extract_one(u):
        try:
            import yt_dlp
            opts = {"quiet": True, "no_warnings": True, "skip_download": True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(u, download=False)
            if not info:
                return None
            vid_id = str(info.get("id") or "")
            if not vid_id:
                return None
            uploader_id = info.get("uploader_id") or ""
            m_u = re.search(r"/@([^/]+)/video/", u)
            if m_u and not uploader_id:
                uploader_id = m_u.group(1)
            return {
                "id": vid_id,
                "webpage_url": u,
                "desc": info.get("title") or info.get("description") or "TikTok Video",
                "author": {
                    "unique_id": uploader_id,
                    "nickname": info.get("uploader") or uploader_id or "TikTok User",
                },
                "music": {
                    "title": info.get("track") or "",
                    "author": info.get("artist") or "",
                    "url": "",
                    "cover": "",
                },
                "stat": {
                    "playCount": int(info.get("view_count") or 0),
                    "diggCount": int(info.get("like_count") or 0),
                    "commentCount": int(info.get("comment_count") or 0),
                    "shareCount": int(info.get("repost_count") or 0),
                },
                "video": {
                    "url": info.get("url") or "",
                    "noWatermarkUrl": info.get("url") or "",
                    "cover": info.get("thumbnail") or "",
                    "duration": int((info.get("duration") or 0) * 1000),
                },
            }
        except Exception:
            return None
    out = []
    with ThreadPoolExecutor(max_workers=min(len(urls), 5)) as ex:
        for res in ex.map(_extract_one, urls):
            if res:
                out.append(res)
    return out
def _search_tiktok(keywords, limit=9):
    results = _search_tiktok_bing(keywords, limit)
    if not results:
        results = _search_tikwm(keywords, limit)
    if not results:
        results = _search_tiktok_web_direct(keywords, limit)
    if not results:
        results = _search_tiktok_ytdlp(keywords, limit)
    return results
def _get_video_info(tiktok_url):
    try:
        import yt_dlp
        opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(tiktok_url, download=False)
            if info:
                return {
                    "id": str(info.get("id") or ""),
                    "webpage_url": tiktok_url,
                    "desc": info.get("title") or info.get("description") or "",
                    "author": {"unique_id": info.get("uploader_id") or "", "nickname": info.get("uploader") or ""},
                    "music": {"title": info.get("track") or "", "author": info.get("artist") or "", "url": "", "cover": ""},
                    "stat": {"playCount": info.get("view_count", 0), "diggCount": info.get("like_count", 0), "commentCount": info.get("comment_count", 0), "shareCount": info.get("repost_count", 0)},
                    "video": {
                        "url": info.get("url") or "",
                        "noWatermarkUrl": info.get("url") or "",
                        "cover": info.get("thumbnail") or "",
                        "duration": int((info.get("duration") or 0) * 1000),
                    },
                }
    except Exception:
        pass
    for host in ["https://www.tikwm.com", "https://tikwm.com"]:
        try:
            j = make_http_request("POST", f"{host}/api/", data={"url": tiktok_url, "hd": 1}, timeout=15)
            if j:
                data = j.get("data") or {}
                if data and (data.get("play") or data.get("hdplay") or data.get("wmplay")):
                    return _normalize_item(data)
            j2 = make_http_request("GET", f"{host}/api/", params={"url": tiktok_url, "hd": 1}, timeout=15)
            if j2:
                data2 = j2.get("data") or {}
                if data2 and (data2.get("play") or data2.get("hdplay") or data2.get("wmplay")):
                    return _normalize_item(data2)
        except Exception:
            continue
    try:
        api_url = f"https://api.tiklydown.eu.org/api/download/v2?url={urllib.parse.quote(tiktok_url)}"
        j = make_http_request("GET", api_url, timeout=12)
        if j:
            res = j.get("result") or j.get("data") or {}
            if res:
                vid_url = res.get("video") or res.get("video_hd") or res.get("nowm") or ""
                if vid_url:
                    return {
                        "id": str(res.get("id") or ""),
                        "desc": res.get("title") or res.get("desc") or "",
                        "author": {"unique_id": res.get("author", {}).get("unique_id", ""), "nickname": res.get("author", {}).get("nickname", "")},
                        "music": {"title": res.get("music", {}).get("title", ""), "author": res.get("music", {}).get("author", ""), "url": res.get("music", {}).get("play_url", ""), "cover": ""},
                        "stat": {"playCount": 0, "diggCount": 0, "commentCount": 0, "shareCount": 0},
                        "video": {
                            "url": vid_url,
                            "noWatermarkUrl": vid_url,
                            "cover": res.get("cover") or "",
                            "duration": 1000,
                        },
                    }
    except Exception:
        pass
    try:
        import yt_dlp
        proxy = _PROXY_MGR.get_proxy()
        opts = {"quiet": True, "no_warnings": True}
        if proxy:
            opts["proxy"] = proxy
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(tiktok_url, download=False)
            if info:
                return {
                    "id": str(info.get("id") or ""),
                    "desc": info.get("title") or info.get("description") or "",
                    "author": {"unique_id": info.get("uploader_id") or "", "nickname": info.get("uploader") or ""},
                    "music": {"title": info.get("track") or "", "author": info.get("artist") or "", "url": "", "cover": ""},
                    "stat": {"playCount": info.get("view_count", 0), "diggCount": info.get("like_count", 0), "commentCount": 0, "shareCount": 0},
                    "video": {
                        "url": info.get("url") or "",
                        "noWatermarkUrl": info.get("url") or "",
                        "cover": info.get("thumbnail") or "",
                        "duration": int((info.get("duration") or 0) * 1000),
                    },
                }
    except Exception:
        pass
    return None
def _resolve_full_item(item):
    vid = item.get("video") or {}
    if vid.get("noWatermarkUrl") and not str(vid.get("noWatermarkUrl")).endswith(".wmplay"):
        return item
    vid_id = item.get("id")
    author = _pick(item, "author", "unique_id", default="") or _pick(item, "author", "nickname", default="")
    if not vid_id:
        return item
    candidate_url = f"https://www.tiktok.com/@{author or 'i'}/video/{vid_id}"
    info = _get_video_info(candidate_url) or _get_video_info(vid_id)
    if info:
        merged = dict(item)
        merged["video"] = {**item.get("video", {}), **info.get("video", {})}
        return merged
    return item
def _download_file(url, out_path):
    if url.startswith("/"):
        url = f"https://www.tikwm.com{url}"
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    headers = get_fake_headers({"Referer": "https://www.tiktok.com/"})
    try:
        with httpx.Client(timeout=120, verify=False, follow_redirects=True, headers=headers) as c:
            with c.stream("GET", url) as r:
                r.raise_for_status()
                with open(out_path, "wb") as f:
                    for chunk in r.iter_bytes(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
        if os.path.exists(out_path) and os.path.getsize(out_path) > 1024:
            return out_path
    except Exception:
        pass
    proxy = _PROXY_MGR.get_proxy()
    if proxy:
        try:
            with httpx.Client(proxies=proxy, timeout=120, verify=False, follow_redirects=True, headers=headers) as c:
                with c.stream("GET", url) as r:
                    r.raise_for_status()
                    with open(out_path, "wb") as f:
                        for chunk in r.iter_bytes(chunk_size=65536):
                            if chunk:
                                f.write(chunk)
            if os.path.exists(out_path) and os.path.getsize(out_path) > 1024:
                _PROXY_MGR.mark_working(proxy)
                return out_path
        except Exception:
            _PROXY_MGR.mark_failed(proxy)
    r = requests.get(url, headers=headers, timeout=120, stream=True, verify=False)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=65536):
            if chunk:
                f.write(chunk)
    return out_path
def _extract_audio(video_path, audio_path):
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", video_path, "-vn", "-acodec", "libmp3lame", "-q:a", "2", audio_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        return os.path.exists(audio_path)
    except Exception:
        return False
def _ensure_state(self):
    if not hasattr(self, "tiktokStates"):
        self.tiktokStates = {}
    if not hasattr(self, "MediaCache"):
        self.MediaCache = MediaCache()
def _start_timeout_loop(self, key, msg_id, cli_id, thread_id, thread_type):
    if not hasattr(self, "_tiktokCooldown"):
        self._tiktokCooldown = {}
    self._tiktokCooldown[key] = True
    def _loop():
        for i in range(Timeout, 0, -1):
            if not self._tiktokCooldown.get(key):
                break
            try:
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "🕑", thread_id, thread_type, 102229, numreact=i
                )
                time.sleep(1)
                self.sendMultiReaction(
                    MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType="webchat"),
                    "", thread_id, thread_type, -1, numreact=i
                )
            except Exception:
                break
        self._tiktokCooldown.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _stop_timeout(self, key):
    if hasattr(self, "_tiktokCooldown"):
        self._tiktokCooldown[key] = False
def _init_timeout_cleaner(self):
    def _loop():
        while True:
            now = time.time()
            for uid, state in list(self.tiktokStates.items()):
                if now - state["time"] > Timeout:
                    self.tiktokStates.pop(uid, None)
                    try:
                        self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], state["threadId"])
                    except Exception:
                        pass
                    try:
                        self.sendMentionStyle("Hết thời gian, hãy tìm kiếm lại!", uid, state["threadId"], state["typeGr"])
                    except Exception:
                        pass
            time.sleep(5)
    threading.Thread(target=_loop, daemon=True).start()
def _send_video(self, data_obj, item, thread_id, thread_type, user_id,
                is_audio=False, loading_msg_id=None, loading_cli_id=None):
    _ensure_state(self)
    def _delete_loading():
        if loading_msg_id and loading_cli_id:
            try:
                self.deleteMessage(loading_msg_id, self.uid, loading_cli_id, thread_id)
            except Exception:
                pass
    vid = item.get("video") or {}
    vid_url = vid.get("noWatermarkUrl") or vid.get("url") or ""
    page_url = item.get("webpage_url") or ""
    if not page_url and item.get("id"):
        _au = (item.get("author") or {}).get("unique_id") or "i"
        page_url = f"https://www.tiktok.com/@{_au}/video/{item['id']}"
    if not vid_url and not page_url:
        _delete_loading()
        self.sendMentionStyle("Không lấy được link video!", user_id, thread_id, thread_type)
        return
    cache_dir = "data/assets/cache/tiktok"
    os.makedirs(cache_dir, exist_ok=True)
    vid_path = f"{cache_dir}/{uuid.uuid4().hex}.mp4"
    dl_ok = False
    if vid_url:
        try:
            _download_file(vid_url, vid_path)
            if os.path.exists(vid_path) and os.path.getsize(vid_path) > 10000:
                dl_ok = True
        except Exception:
            dl_ok = False
    if not dl_ok and page_url:
        try:
            import yt_dlp
            opts = {
                "quiet": True,
                "no_warnings": True,
                "format": "mp4/best",
                "outtmpl": vid_path,
                "overwrites": True,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([page_url])
            if os.path.exists(vid_path) and os.path.getsize(vid_path) > 10000:
                dl_ok = True
        except Exception:
            dl_ok = False
    if not dl_ok:
        _delete_loading()
        self.sendMentionStyle("Tải video thất bại, hãy thử lại!", user_id, thread_id, thread_type)
        return
    try:
        card_path = f"{cache_dir}/{uuid.uuid4().hex}.jpg"
        image_url = None
        img_w, img_h = 1360, 480
        try:
            draw_tiktok_card(item, card_path)
            try:
                from PIL import Image as _PILImg
                with _PILImg.open(card_path) as _im:
                    img_w, img_h = _im.size
            except Exception:
                pass
            res = self._uploadImage(card_path, thread_id, thread_type)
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
        _delete_loading()
        name         = self.userName(user_id) or str(user_id)
        mention_text = f"@{name}"
        caption      = f"{'🎵' if is_audio else '🎬'} {mention_text} {_next_caption()}"
        if image_url:
            try:
                self.sendRemoteImage(
                    image_url, thread_id, thread_type,
                    width=img_w, height=img_h,
                    message=Message(
                        text=caption,
                        mention=Mention(user_id, length=len(mention_text), offset=3)
                    )
                )
            except Exception:
                self.sendMentionStyle(_next_caption(), user_id, thread_id, thread_type)
        else:
            self.sendMentionStyle(_next_caption(), user_id, thread_id, thread_type)
        if is_audio:
            audio_path = f"{cache_dir}/{uuid.uuid4().hex}.mp3"
            ok = _extract_audio(vid_path, audio_path)
            if ok:
                try:
                    upload = asyncio.run(self._uploadAttachmentAsync(audio_path, thread_id, thread_type))
                    file_url = (upload or {}).get("fileUrl")
                    if file_url:
                        self.sendRemoteVoice(file_url, thread_id, thread_type)
                    else:
                        self.sendMentionStyle("Upload audio thất bại!", user_id, thread_id, thread_type)
                finally:
                    if os.path.exists(audio_path):
                        try:
                            os.remove(audio_path)
                        except Exception:
                            pass
            else:
                self.sendMentionStyle("Trích xuất audio thất bại!", user_id, thread_id, thread_type)
        else:
            try:
                upload = asyncio.run(self._uploadAttachmentAsync(vid_path, thread_id, thread_type))
                file_url = (upload or {}).get("fileUrl")
                if file_url:
                    thumb_url = vid.get("cover") or ""
                    dur_ms    = int(vid.get("duration") or 1000)
                    self.sendRemoteVideo(
                        file_url, thumb_url, dur_ms,
                        thread_id, thread_type,
                        width=1080, height=1920,
                    )
                else:
                    self.sendMentionStyle("Upload video thất bại!", user_id, thread_id, thread_type)
            except Exception:
                self.sendMentionStyle("Upload video thất bại!", user_id, thread_id, thread_type)
        self.sendReaction(data_obj, "/-ok", thread_id, thread_type, 100000000)
    finally:
        if os.path.exists(vid_path):
            try:
                os.remove(vid_path)
            except Exception:
                pass
def TikTokCommand(self, message_obj, data, user_id, thread_id, thread_type):
    _ensure_state(self)
    text = (getattr(message_obj, "text", "") or "").strip()
    prefix   = getattr(self, "prefix", "/")
    cmd_name = getattr(self, "commandName", "tiktok")
    cmd_tok = f"{prefix}{cmd_name}"
    if text.lower().startswith(cmd_tok.lower()):
        arg = text[len(cmd_tok):].strip()
    else:
        parts = text.split(maxsplit=1)
        arg   = parts[1].strip() if len(parts) > 1 else ""
    if not arg:
        guide = (
            f"🎵 Tìm kiếm & tải video TikTok (HD Không Logo)!\n\n"
            f"📍 {prefix}{cmd_name} <từ khoá>   – Tìm kiếm danh sách video\n"
            f"📍 Gõ <số> (ví dụ: 1)      – Tải video HD (không cần reply)\n"
            f"📍 Gõ <số> audio           – Tải âm thanh MP3\n"
            f"📍 {prefix}{cmd_name} <url TikTok> – Tải trực tiếp từ link\n\n"
            f"Ví dụ: {prefix}{cmd_name} nhạc chill"
        )
        return self.replyMessageStyle(
            guide, data, thread_id, thread_type,
            color="or", title="TIKTOK", userId=user_id
        )
    if _is_tiktok_url(arg):
        self.sendReaction(data, "🔍", thread_id, thread_type, 100000000)
        loading = self.sendMentionStyle("⏳ Đang lấy thông tin video TikTok...", user_id, thread_id, thread_type)
        def _direct_dl():
            info = _get_video_info(arg)
            if not info:
                try:
                    self.deleteMessage(
                        getattr(loading, "msgId", None),
                        self.uid,
                        getattr(loading, "clientId", None),
                        thread_id,
                    )
                except Exception:
                    pass
                self.sendMentionStyle("Không lấy được thông tin video từ link!", user_id, thread_id, thread_type)
                return
            _send_video(
                self, data, info, thread_id, thread_type, user_id,
                is_audio=False,
                loading_msg_id=getattr(loading, "msgId", None),
                loading_cli_id=getattr(loading, "clientId", None),
            )
        threading.Thread(target=_direct_dl, daemon=True).start()
        return
    keyword = arg
    self.sendReaction(data, "🔍", thread_id, thread_type, 100000000)
    def _do_search():
        items = _search_tiktok(keyword, limit=9)
        if not items:
            self.sendReaction(data, "❌", thread_id, thread_type, 100000000)
            self.replyMessageStyle(
                f"Không tìm thấy video TikTok với từ khoá: \"{keyword}\"",
                data, thread_id, thread_type,
                color="r", title="TIKTOK", userId=user_id
            )
            return
        card_path = None
        list_url  = None
        list_w, list_h = 1600, 680
        try:
            os.makedirs("data/assets/cache/tiktok", exist_ok=True)
            card_path = f"data/assets/cache/tiktok/{uuid.uuid4().hex}.jpg"
            draw_tiktok_list(items, card_path, keyword=keyword)
            try:
                from PIL import Image as _PILImg
                with _PILImg.open(card_path) as _im:
                    list_w, list_h = _im.size
            except Exception:
                pass
            res = self._uploadImage(card_path, thread_id, thread_type)
            if isinstance(res, dict):
                list_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                list_url = res
        except Exception:
            pass
        finally:
            if card_path and os.path.exists(card_path):
                try:
                    os.remove(card_path)
                except Exception:
                    pass
        if list_url:
            msg = self.sendRemoteImage(
                list_url, thread_id, thread_type,
                width=list_w, height=list_h
            )
        else:
            lines = [f"🎵 TikTok: \"{keyword}\"\nGõ số [ 1 - {len(items)} ] để tải • 0 để huỷ\n"]
            for i, it in enumerate(items, 1):
                desc  = (it.get("desc") or "TikTok")[:40]
                auth  = (
                    it.get("author", {}).get("unique_id")
                    or it.get("author", {}).get("nickname")
                    or "TikTok"
                )
                dur   = _fmt_ms(it.get("video", {}).get("duration") or 0)
                plays = _fmt_num(it.get("stat", {}).get("playCount") or 0)
                lines.append(f"{i}. {desc}\n   @{auth} • {dur} • ▶{plays}")
            lines.append("\n0. Huỷ")
            msg = self.sendMentionStyle("\n".join(lines), user_id, thread_id, thread_type)
        self.tiktokStates[user_id] = {
            "items":    items,
            "time":     time.time(),
            "msgId":    getattr(msg, "msgId",    None),
            "cliMsgId": getattr(msg, "clientId", None),
            "threadId": thread_id,
            "typeGr":   thread_type,
        }
        _start_timeout_loop(
            self,
            key=getattr(msg, "msgId", str(user_id)),
            msg_id=getattr(msg, "msgId", None),
            cli_id=getattr(msg, "clientId", None),
            thread_id=thread_id,
            thread_type=thread_type,
        )
    threading.Thread(target=_do_search, daemon=True).start()
def TikTokIntercept(self, message, data, userId, threadId, thread_type):
    if not hasattr(self, "tiktokStates"):
        return False
    state = self.tiktokStates.get(userId)
    if not state:
        return False
    if time.time() - state["time"] > Timeout:
        self.tiktokStates.pop(userId, None)
        return False
    raw = (getattr(message, "text", None) or str(message) or "").strip()
    if not raw:
        return False
    prefix = getattr(self, "prefix", "/")
    if prefix and raw.startswith(prefix):
        return False
    if raw.lower() in ("0", "huy", "hủy", "cancel", "stop", "exit"):
        _stop_timeout(self, state.get("msgId"))
        self.tiktokStates.pop(userId, None)
        try:
            self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], threadId)
        except Exception:
            pass
        self.sendReaction(data, "❌", threadId, thread_type, 100000000)
        return True
    num_str = _extract_number(raw)
    if not num_str or not num_str.isdigit():
        return False
    num = int(num_str)
    items = state.get("items") or []
    if not (1 <= num <= len(items)):
        return False
    is_audio = any(w in raw.lower() for w in ["audio", "mp3", "nhac", "nhạc", "amthanh", "âm thanh"])
    _stop_timeout(self, state.get("msgId"))
    item = items[num - 1]
    self.tiktokStates.pop(userId, None)
    try:
        self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], threadId)
    except Exception:
        pass
    loading = self.sendMentionStyle("⏳ Đang chuẩn bị video TikTok HD...", userId, threadId, thread_type)
    self.sendReaction(data, "🕑", threadId, thread_type, 1000000023)
    def _resolve_then_send():
        full_item = _resolve_full_item(item)
        _send_video(
            self, data, full_item, threadId, thread_type, userId,
            is_audio=is_audio,
            loading_msg_id=getattr(loading, "msgId", None),
            loading_cli_id=getattr(loading, "clientId", None),
        )
    threading.Thread(target=_resolve_then_send, daemon=True).start()
    return True
def TikTokReply(self, message_obj, data, user_id, thread_id, thread_type):
    TikTokIntercept(self, message_obj, data, user_id, thread_id, thread_type)
def _on_load(self):
    _ensure_state(self)
    _init_timeout_cleaner(self)
dependencies = {
    "name":        "tiktok",
    "permission":  0,
    "cooldown":    5,
    "description": "Tìm kiếm & tải video TikTok (không watermark, Fake IP chống block)",
    "alias":       ["tik"],
    "onLoad":      _on_load,
    "main":        TikTokCommand,
    "intercept":   TikTokIntercept,
}