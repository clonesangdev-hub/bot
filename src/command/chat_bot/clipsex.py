import os
import re
import time
import uuid
import json
import threading
import subprocess
from urllib.parse import unquote, urlparse
import httpx
from bs4 import BeautifulSoup
from app.core.index import *
Platf               = "clipsex"
Timeout             = 60
URL_CLIPPHOT        = "https://clipphot.org/"
URL_MOBIBLOG        = "https://mobiblogtv.skin/"
HOST_UPLOAD_STREAM  = "https://xfast.sbs"
MAX_RESULTS         = 15
CACHE_DIR           = "data/assets/cache/clipsex"
os.makedirs(CACHE_DIR, exist_ok=True)
def _client(timeout=25):
    return httpx.Client(
        timeout=timeout,
        follow_redirects=True,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 13) "
                "AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36"
            ),
            "Accept-Language": "vi-VN,vi;q=0.9",
        },
    )
def _extract_number(text):
    cleaned = re.sub(r"@\S+", "", text or "")
    m = re.search(r"\b(\d+)\b", cleaned)
    return m.group(1) if m else None
def _ensure_state(self):
    if not hasattr(self, "clipsexStates"):
        self.clipsexStates = {}
def _scrape_clipphot_page(page=1, limit=MAX_RESULTS):
    try:
        url = f"{URL_CLIPPHOT}page/{page}" if page > 1 else URL_CLIPPHOT
        with _client() as c:
            r = c.get(url)
        soup = BeautifulSoup(r.text, "html.parser")
        videos = []
        for el in soup.select("#recent-content > div[id^='post-']"):
            a = el.select_one("a.thumbnail-link")
            img = a.select_one("img") if a else None
            title_el = el.select_one("h2.entry-title a") or el.select_one(".entry-title a")
            date_el = el.select_one(".entry-date")
            videos.append({
                "id": el.get("id", ""),
                "title": (title_el.get_text(strip=True) if title_el else "")[:80],
                "link": a.get("href", "") if a else "",
                "thumbnail": (img.get("src") or img.get("data-src") or "") if img else "",
                "date": date_el.get_text(strip=True) if date_el else "",
            })
            if len(videos) >= limit:
                break
        return videos
    except Exception as e:
        logger.errorw(f"[Clipsex] scrape page: {e}")
        return []
def _scrape_clipphot_search(keyword, limit=MAX_RESULTS):
    try:
        with _client() as c:
            r = c.get(f"{URL_CLIPPHOT}?s={keyword}")
        soup = BeautifulSoup(r.text, "html.parser")
        videos = []
        for el in soup.select("#recent-content > div[id^='post-']"):
            a = el.select_one("a.thumbnail-link")
            img = a.select_one("img") if a else None
            title_el = el.select_one("h2.entry-title a") or el.select_one(".entry-title a")
            date_el = el.select_one(".entry-date")
            videos.append({
                "id": el.get("id", ""),
                "title": (title_el.get_text(strip=True) if title_el else "")[:80],
                "link": a.get("href", "") if a else "",
                "thumbnail": (img.get("src") or img.get("data-src") or "") if img else "",
                "date": date_el.get_text(strip=True) if date_el else "",
            })
        return videos[:limit]
    except Exception as e:
        logger.errorw(f"[Clipsex] search: {e}")
        return []
def _scrape_mobiblog_page(page=1, limit=MAX_RESULTS):
    try:
        url = f"{URL_MOBIBLOG}page/{page}" if page > 1 else URL_MOBIBLOG
        with _client() as c:
            r = c.get(url)
        soup = BeautifulSoup(r.text, "html.parser")
        videos = []
        for el in soup.select(".videos-list article, article"):
            a = el.select_one("a")
            img = el.select_one("img")
            post_id = el.get("data-post-id") or el.get("id") or str(len(videos))
            videos.append({
                "id": f"{post_id}-mobiblob",
                "title": ((a.get("title") or a.get_text(strip=True) or "") if a else "")[:80],
                "link": a.get("href", "") if a else "",
                "thumbnail": (img.get("data-src") or img.get("src") or "") if img else "",
                "date": "",
            })
            if len(videos) >= limit:
                break
        return videos
    except Exception as e:
        logger.errorw(f"[Clipsex] mobiblog page: {e}")
        return []
def _scrape_mobiblog_search(keyword, limit=MAX_RESULTS):
    try:
        with _client() as c:
            r = c.get(f"{URL_MOBIBLOG}?s={keyword}")
        soup = BeautifulSoup(r.text, "html.parser")
        videos = []
        for el in soup.select("article"):
            a = el.select_one("a")
            img = el.select_one("img")
            post_id = el.get("data-post-id") or str(len(videos))
            videos.append({
                "id": f"{post_id}-mobiblob",
                "title": ((a.get("title") or a.get_text(strip=True) or "") if a else "")[:80],
                "link": a.get("href", "") if a else "",
                "thumbnail": (img.get("data-src") or img.get("src") or "") if img else "",
                "date": "",
            })
        return videos[:limit]
    except Exception as e:
        logger.errorw(f"[Clipsex] mobiblog search: {e}")
        return []
def _get_m3u8_clipphot(clip):
    try:
        mv_id = clip["id"].replace("post-", "")
        with _client() as c:
            r = c.post(
                f"{URL_CLIPPHOT}wp-admin/admin-ajax.php",
                data={"mv_id": mv_id, "action": "imdb_source", "cache": "true"},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                    "X-Requested-With": "XMLHttpRequest",
                    "Origin": URL_CLIPPHOT,
                    "Referer": URL_CLIPPHOT,
                },
            )
            resp = r.json()
            if not resp or "data" not in resp:
                return None
            r2 = c.get(resp["data"])
        soup = BeautifulSoup(r2.text, "html.parser")
        for script in soup.find_all("script"):
            content = script.string or ""
            if "file_play" in content or ".m3u8" in content:
                m = re.search(r'["\'](/media/[^"\']+\.m3u8)["\']', content)
                if m:
                    return HOST_UPLOAD_STREAM + m.group(1)
                m2 = re.search(r'["\'](https?://[^"\']+\.m3u8)["\']', content)
                if m2:
                    return m2.group(1)
        return None
    except Exception as e:
        logger.errorw(f"[Clipsex] m3u8 clipphot: {e}")
        return None
def _get_m3u8_mobiblog(clip):
    try:
        with _client() as c:
            r = c.get(clip["link"])
        soup = BeautifulSoup(r.text, "html.parser")
        script = soup.select_one("script#play-script-js-extra")
        if script and script.string:
            m = re.search(r'var iframeUrls = \["(.*?)"\]', script.string)
            if m:
                src = m.group(1).replace("\\/", "/")
                if "/play/?link=" in src:
                    encoded = src.split("/play/?link=")[1]
                    decoded = unquote(encoded)
                    parsed = urlparse(decoded)
                    video_id = decoded.rstrip("/").split("/")[-1]
                    return f"https://{parsed.hostname}/storage/video/{video_id}/hls/tt.m3u8"
        for s in soup.find_all("script"):
            content = s.string or ""
            m = re.search(r'["\'](https?://[^"\']+\.m3u8)["\']', content)
            if m:
                return m.group(1)
        return None
    except Exception as e:
        logger.errorw(f"[Clipsex] m3u8 mobiblog: {e}")
        return None
def _download_m3u8(m3u8_url, out_path):
    try:
        cmd = [
            "ffmpeg", "-y",
            "-i", m3u8_url,
            "-c", "copy",
            "-bsf:a", "aac_adtstoasc",
            "-movflags", "+faststart",
            out_path,
        ]
        result = subprocess.run(cmd, capture_output=True, timeout=180)
        if result.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 50000:
            return True
        logger.errorw(f"[Clipsex] ffmpeg: {result.stderr.decode(errors='ignore')[:300]}")
        return False
    except Exception as e:
        logger.errorw(f"[Clipsex] download_m3u8: {e}")
        return False
def _init_timeout_cleaner(self):
    def _loop():
        while True:
            now = time.time()
            for uid, state in list(getattr(self, "clipsexStates", {}).items()):
                if now - state["time"] > Timeout:
                    self.clipsexStates.pop(uid, None)
                    try:
                        self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], state["threadId"])
                    except Exception:
                        pass
                    try:
                        self.sendMentionStyle("Hết thời gian chọn clip, hãy tìm lại!", uid,
                                              state["threadId"], state["typeGr"])
                    except Exception:
                        pass
            time.sleep(5)
    threading.Thread(target=_loop, daemon=True).start()
def _send_clip(self, data_obj, clip, source, thread_id, thread_type, user_id,
               loading_msg_id=None, loading_cli_id=None):
    def _del_loading():
        if loading_msg_id and loading_cli_id:
            try:
                self.deleteMessage(loading_msg_id, self.uid, loading_cli_id, thread_id)
            except Exception:
                pass
    unique_id = clip["id"]
    m3u8 = _get_m3u8_clipphot(clip) if source == "clipphot" else _get_m3u8_mobiblog(clip)
    if not m3u8:
        _del_loading()
        self.sendMentionStyle("Không lấy được link phát của clip này!", user_id, thread_id, thread_type)
        return
    vid_path = f"{CACHE_DIR}/{uuid.uuid4().hex}.mp4"
    ok = _download_m3u8(m3u8, vid_path)
    if not ok:
        _del_loading()
        self.sendMentionStyle("Tải clip thất bại (ffmpeg)!", user_id, thread_id, thread_type)
        return
    try:
        _del_loading()
        name = self.userName(user_id) or str(user_id)
        mention_text = f"@{name}"
        caption = f"🎬 {mention_text} {clip.get('title') or 'Clip'}\n🚨 Xem nhớ nhìn ngó xung quanh cẩn thận...!"
        import asyncio
        upload = asyncio.run(self._uploadAttachmentAsync(vid_path, thread_id, thread_type))
        file_url = (upload or {}).get("fileUrl")
        if not file_url:
            self.sendMentionStyle("Upload video thất bại!", user_id, thread_id, thread_type)
            return
        thumb = clip.get("thumbnail") or ""
        self.sendRemoteVideo(
            file_url, thumb, 60000,
            thread_id, thread_type,
            width=1080, height=1920,
        )
        try:
            self.sendMentionStyle(caption, user_id, thread_id, thread_type)
        except Exception:
            pass
        self.sendReaction(data_obj, "/-ok", thread_id, thread_type, 100000000)
    except Exception as e:
        logger.errorw(f"[Clipsex] send error: {e}")
        self.sendMentionStyle("Lỗi khi gửi video!", user_id, thread_id, thread_type)
    finally:
        if os.path.exists(vid_path):
            try:
                os.remove(vid_path)
            except Exception:
                pass
def ClipsexCommand(self, message_obj, data, user_id, thread_id, thread_type):
    _ensure_state(self)
    text = (getattr(message_obj, "text", "") or "").strip()
    prefix = getattr(self, "prefix", "/")
    cmd_name = getattr(self, "commandName", "clipsex")
    cmd_tok = f"{prefix}{cmd_name}"
    if text.lower().startswith(cmd_tok.lower()):
        arg = text[len(cmd_tok):].strip()
    else:
        parts = text.split(maxsplit=1)
        arg = parts[1].strip() if len(parts) > 1 else ""
    if not arg:
        guide = (
            f"🎬 Tìm & tải clip (clipphot / mobiblog)\n\n"
            f"📍 {prefix}{cmd_name} clipphot page [số]\n"
            f"📍 {prefix}{cmd_name} clipphot find <từ khóa>\n"
            f"📍 {prefix}{cmd_name} mobiblog page [số]\n"
            f"📍 {prefix}{cmd_name} mobiblog find <từ khóa>\n\n"
            f"Sau khi hiện danh sách → Reply số để tải\n"
            f"Reply 0 để huỷ"
        )
        return self.replyMessageStyle(
            guide, data, thread_id, thread_type,
            color="or", title="CLIPSEX", userId=user_id
        )
    state = self.clipsexStates.get(user_id)
    num_str = _extract_number(arg)
    if num_str and state:
        if time.time() - state["time"] > Timeout:
            self.clipsexStates.pop(user_id, None)
            return self.sendMentionStyle("Hết thời gian, hãy tìm lại!", user_id, thread_id, thread_type)
        num = int(num_str)
        if num == 0:
            self.clipsexStates.pop(user_id, None)
            try:
                self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], thread_id)
            except Exception:
                pass
            return
        items = state["items"]
        if num < 1 or num > len(items):
            return self.sendMentionStyle(
                f"Số không hợp lệ! Nhập từ 1 đến {len(items)}",
                user_id, thread_id, thread_type
            )
        clip = items[num - 1]
        source = state["source"]
        self.clipsexStates.pop(user_id, None)
        try:
            self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], thread_id)
        except Exception:
            pass
        loading = self.sendMentionStyle("⏳ Đang tải clip, chờ xíu...", user_id, thread_id, thread_type)
        self.sendReaction(data, "🕑", thread_id, thread_type, 1000000023)
        threading.Thread(
            target=_send_clip,
            args=(self, data, clip, source, thread_id, thread_type, user_id),
            kwargs={
                "loading_msg_id": getattr(loading, "msgId", None),
                "loading_cli_id": getattr(loading, "clientId", None),
            },
            daemon=True,
        ).start()
        return
    parts = arg.split()
    source = parts[0].lower() if parts else ""
    if source not in ("clipphot", "mobiblog"):
        return self.sendMentionStyle(
            "Nguồn chỉ hỗ trợ: clipphot | mobiblog\nGõ lệnh không tham số để xem hướng dẫn.",
            user_id, thread_id, thread_type
        )
    sub = parts[1].lower() if len(parts) >= 2 else "page"
    self.sendReaction(data, "🔍", thread_id, thread_type, 100000000)
    def _do_search():
        items = []
        caption = ""
        if source == "clipphot":
            if sub == "page":
                page = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 1
                page = min(max(page, 1), 10)
                items = _scrape_clipphot_page(page)
                caption = f"Clipphot – Trang {page}"
            else:
                keyword = " ".join(parts[2:] if sub == "find" else parts[1:])
                if not keyword.strip():
                    self.sendMentionStyle("Nhập từ khóa cần tìm!", user_id, thread_id, thread_type)
                    return
                items = _scrape_clipphot_search(keyword)
                caption = f"Clipphot – Tìm: {keyword}"
        else:
            if sub == "page":
                page = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 1
                page = min(max(page, 1), 5)
                items = _scrape_mobiblog_page(page)
                caption = f"Mobiblog – Trang {page}"
            else:
                keyword = " ".join(parts[2:] if sub == "find" else parts[1:])
                if not keyword.strip():
                    self.sendMentionStyle("Nhập từ khóa cần tìm!", user_id, thread_id, thread_type)
                    return
                items = _scrape_mobiblog_search(keyword)
                caption = f"Mobiblog – Tìm: {keyword}"
        if not items:
            self.sendReaction(data, "❌", thread_id, thread_type, 100000000)
            self.replyMessageStyle(
                f"Không tìm thấy clip nào.\n{caption}",
                data, thread_id, thread_type,
                color="r", title="CLIPSEX", userId=user_id
            )
            return
        name = self.userName(user_id) or str(user_id)
        lines = [f"🎬 {caption}\nChọn số để tải • reply 0 để huỷ\n"]
        for i, it in enumerate(items, 1):
            title = it.get("title") or "Không tiêu đề"
            date = it.get("date") or ""
            extra = f" • {date}" if date else ""
            lines.append(f"{i}. {title}{extra}")
        lines.append("\n0. Huỷ")
        msg = self.sendMentionStyle("\n".join(lines), user_id, thread_id, thread_type)
        self.clipsexStates[user_id] = {
            "items":    items,
            "source":   source,
            "time":     time.time(),
            "msgId":    getattr(msg, "msgId", None),
            "cliMsgId": getattr(msg, "clientId", None),
            "threadId": thread_id,
            "typeGr":   thread_type,
        }
    threading.Thread(target=_do_search, daemon=True).start()
def ClipsexReply(self, message_obj, data, user_id, thread_id, thread_type):
    if not hasattr(self, "clipsexStates"):
        return
    state = self.clipsexStates.get(user_id)
    if not state:
        return
    raw = getattr(message_obj, "text", "") or ""
    quoted = getattr(data, "quote", None)
    if not quoted:
        return
    num_str = _extract_number(raw)
    if not num_str:
        return
    fake_msg = Message(text=f"{getattr(self, 'prefix', '/')}{getattr(self, 'commandName', 'clipsex')} {num_str}")
    old_cmd = getattr(self, "commandName", "clipsex")
    self.commandName = "clipsex"
    ClipsexCommand(self, fake_msg, data, user_id, thread_id, thread_type)
    self.commandName = old_cmd
    try:
        self.deleteMessage(state["msgId"], self.uid, state["cliMsgId"], thread_id)
    except Exception:
        pass
def _on_load(self):
    _ensure_state(self)
    _init_timeout_cleaner(self)
dependencies = {
    "name":        "clipsex",
    "permission":  0,
    "cooldown":    5,
    "description": "Tìm & tải clip từ clipphot / mobiblog",
    "alias":       ["clip", "clipsex", "cliphot"],
    "onLoad":      _on_load,
    "main":        ClipsexCommand,
}