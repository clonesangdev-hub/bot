import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from app.core.index import *
from src.command.bot_services.download_core import (
    process_single_link,
    get_platform_info,
    MAX_WORKERS,
)
URL_RE = re.compile(r"https?://\S+", re.I)
def _read_dl_auto(self, thread_id: str) -> bool:
    from src.services.utils.jsonio import read_settings
    data = read_settings(self.uid) or {}
    return str(thread_id) in data.get("dlAuto", [])
def _write_dl_auto(self, thread_id: str, enabled: bool) -> bool:
    from src.services.utils.jsonio import update_settings
    tid = str(thread_id)
    def _mut(data):
        arr = data.setdefault("dlAuto", [])
        if enabled and tid not in arr:
            arr.append(tid)
        if not enabled and tid in arr:
            arr.remove(tid)
        return data
    update_settings(self.uid, _mut)
    return enabled
def _toggle_dl_auto(self, thread_id: str) -> bool:
    return _write_dl_auto(self, thread_id, not _read_dl_auto(self, thread_id))
def _start_parallel(self, data, user_id, thread_id, type, links, is_audio):
    links = (links or [])[:10]
    if not links:
        return
    def _run():
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
            fts = [
                ex.submit(process_single_link, i, u, is_audio, thread_id, type, self, data, user_id)
                for i, u in enumerate(links)
            ]
            for ft in as_completed(fts):
                try:
                    ft.result()
                except Exception as e:
                    print(f"[Download] parallel error: {e}")
    threading.Thread(target=_run, daemon=True).start()
def handleDownload(self, message, data, userId, threadId, type):
    text = (getattr(message, "text", None) or "").strip()
    args = text.split()
    if len(args) < 2:
        self.replyMessageStyle(
            "Vui lòng cung cấp URL.\n"
            f"Ví dụ: {self.prefix}{self.rawCommand} https://...\n"
            f"Tùy chọn: thêm -a để tải âm thanh\n"
            f"         --auto on/off để bật/tắt tự động",
            data, threadId, type,
            color="or", title="CAUTION", userId=userId,
        )
        return
    if "--auto" in args:
        action = None
        for a in args[2:]:
            if a.lower() in ("on", "off"):
                action = a.lower()
                break
        if action == "on":
            enabled = _write_dl_auto(self, threadId, True)
        elif action == "off":
            enabled = _write_dl_auto(self, threadId, False)
        else:
            enabled = _toggle_dl_auto(self, threadId)
        status = "bật ✅" if enabled else "tắt ❌"
        self.replyMessageStyle(
            f"Tự động tải video đã được {status}.",
            data, threadId, type,
            color="gr" if enabled else "r",
            title="AUTO DOWNLOAD",
            userId=userId,
        )
        return
    is_audio = "-a" in args
    if is_audio:
        args = [x for x in args if x != "-a"]
    links = [x for x in args[1:] if x.startswith("http")]
    if not links:
        self.replyMessageStyle(
            "URL không hợp lệ.",
            data, threadId, type,
            color="r", title="ERROR", userId=userId,
        )
        return
    _start_parallel(self, data, userId, threadId, type, links, is_audio)
_SKIP_MSG_TYPES = frozenset({
    "chat.photo",
    "chat.photo.msg",
    "chat.video.msg",
    "chat.sticker",
    "chat.gif",
    "chat.voice",
    "chat.doodle",
    "chat.location.new",
    "share.file",
    "chat.reaction",
    "chat.delete",
    "chat.revoke",
})
_ZALO_DOMAINS = (
    "zalo.me",
    "zadn.vn",
    "zaloapp.com",
    "chat.zalo.me",
    "tt-files.chat.zalo.me",
    "covers.zalo.me",
    "hdcover.zadn.vn",
    "image.zadn.vn",
    "zalo-api.zadn.vn",
    "stc-zmp.zdn.vn",
    "stc-znews.zdn.vn",
)
_SUPPORTED_DOMAINS = (
    "tiktok.com",
    "vt.tiktok.com",
    "vm.tiktok.com",
    "facebook.com",
    "fb.watch",
    "fb.com",
    "youtube.com",
    "youtu.be",
    "instagram.com",
    "threads.net",
    "threads.com",
    "soundcloud.com",
    "spotify.com",
    "open.spotify.com",
    "capcut.com",
)
def _is_supported_link(url: str) -> bool:
    u = url.lower()
    return any(d in u for d in _SUPPORTED_DOMAINS)
def DownloadAutoLink(self, message, data, userId, threadId, type):
    if not _read_dl_auto(self, threadId):
        return
    msg_type_str = getattr(data, "msgType", None) or ""
    if msg_type_str in _SKIP_MSG_TYPES:
        return
    txt = ""
    try:
        if msg_type_str == "chat.recommended":
            content = getattr(data, "content", None)
            if content:
                for attr in ("href", "url", "link", "redirectLink"):
                    v = (
                        getattr(content, attr, None)
                        or (content.get(attr) if isinstance(content, dict) else None)
                    )
                    if v and str(v).strip().startswith("http"):
                        candidate = str(v).strip()
                        if _is_supported_link(candidate):
                            txt = candidate
                            break
        else:
            txt = (getattr(message, "text", None) or "").strip()
    except Exception:
        pass
    if not txt:
        return
    pfx = getattr(self, "prefix", "") or ""
    if pfx and txt.startswith(pfx):
        return
    raw_links = URL_RE.findall(txt)
    links = [u for u in raw_links if _is_supported_link(u)]
    if not links:
        return
    if not hasattr(self, "_DlAutoCooldown"):
        self._DlAutoCooldown = {}
    k    = (str(threadId), str(userId))
    now  = int(time.time() * 1000)
    last = self._DlAutoCooldown.get(k, 0)
    if now - last < 5000:
        return
    self._DlAutoCooldown[k] = now
    try:
        self.sendReaction(data, "/-ok", threadId, type, 10000000)
    except Exception:
        pass
    _start_parallel(self, data, userId, threadId, type, links, False)
dependencies = {
    "name":        "download",
    "alias":       ["dl", "tải"],
    "permission":  0,
    "description": "Tải video/audio từ TikTok, YouTube, Facebook, Instagram, ...",
    "cooldown":    5,
    "main":        handleDownload,
}