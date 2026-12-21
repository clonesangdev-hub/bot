from app.core.index import *
import os
import gc
import re
import time
import shutil
try:
    import resource
    _HAS_RESOURCE = True
except Exception:
    _HAS_RESOURCE = False
des = {
    'version': "1.0.0",
    'credits': "PhamTai",
    'description': "Dọn cache ảnh/video tạm + làm trống file log, giải phóng bộ nhớ, chống lag bot.",
    'category': "Hệ thống",
}
CACHE_SCAN_DIRS = [
    "modules/cache/menu_temp",
    "modules/cache/image",
    "modules/cache/tmp",
    "assets/cache",
    "data/cache",
    "src/cache_qr",
]
PROTECTED_SUBDIR_NAMES = {
    "font", "fonts", "avatar", "avatars", "boom", "bom_cat",
    "icons", "items", "effects", "backgrounds", "heroes", "pets",
    "nongtr", "baucua",
}
TEMP_MEDIA_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov")
MIN_FILE_AGE_SEC = 300
LOG_SCAN_DIRS = ["assets/log", "logs", "data/logs"]
LOG_EXTS = (".log", ".txt")
LOG_NAME_HINTS = ("log", "error")
def _utf16_len(s: str) -> int:
    return len(s.encode("utf-16-le")) // 2
def _iter_files_safe(root):
    for cur_root, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d.lower() not in PROTECTED_SUBDIR_NAMES]
        for fn in filenames:
            yield os.path.join(cur_root, fn)
def _clean_temp_media():
    now = time.time()
    removed, freed = 0, 0
    for base in CACHE_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for path in _iter_files_safe(base):
            if not path.lower().endswith(TEMP_MEDIA_EXTS):
                continue
            try:
                st = os.stat(path)
                if now - st.st_mtime < MIN_FILE_AGE_SEC:
                    continue
                size = st.st_size
                os.remove(path)
                removed += 1
                freed += size
            except Exception:
                pass
    return removed, freed
def _clean_logs():
    cleared, freed = 0, 0
    for base in LOG_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        for path in _iter_files_safe(base):
            low = path.lower()
            if not low.endswith(LOG_EXTS):
                continue
            if low.endswith(".txt") and not any(h in os.path.basename(low) for h in LOG_NAME_HINTS):
                continue
            try:
                size = os.path.getsize(path)
                if size == 0:
                    continue
                with open(path, "w", encoding="utf-8"):
                    pass
                cleared += 1
                freed += size
            except Exception:
                pass
    return cleared, freed
def _get_memory_mb():
    if _HAS_RESOURCE:
        try:
            kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            return kb / 1024
        except Exception:
            pass
    return None
def _build_fix_message(removed_media, cleared_logs, freed_bytes, mem_mb):
    freed_mb = freed_bytes / (1024 * 1024)
    lines = [
        "",
        "SUCCESS",
        "",
        f"🖼️ Đã xoá {removed_media} file (ảnh/video)",
        f"🧹 Đã làm trống {cleared_logs} file log",
        f"💾 Giải phóng {freed_mb:.2f} MB",
    ]
    if mem_mb is not None:
        lines.append(f"⚡ Memory: {mem_mb:.2f} MB")
    text = "\n".join(lines)
    styles = [
        MessageStyle(offset=0, length=_utf16_len(text), style="color", color="#000000", auto_format=False),
        MessageStyle(offset=0, length=_utf16_len(text), style="bold", auto_format=False),
        MessageStyle(offset=0, length=_utf16_len(text), style="font", size="15", auto_format=False),
    ]
    idx_success = text.find("SUCCESS")
    if idx_success != -1:
        styles.append(MessageStyle(
            offset=_utf16_len(text[:idx_success]), length=_utf16_len("SUCCESS"),
            style="color", color="#15a85f", auto_format=False,
        ))
    for m in re.finditer(r"[\d.,]+\s*MB", text):
        offset = _utf16_len(text[:m.start()])
        length = _utf16_len(m.group())
        styles.append(MessageStyle(offset=offset, length=length, style="color", color="#db342e", auto_format=False))
        styles.append(MessageStyle(offset=offset, length=length, style="bold", auto_format=False))
    return Message(text=text, style=MultiMsgStyle(styles))
def fixCommand(self, message, data, userId, threadId, type):
    removed_media, freed_media = _clean_temp_media()
    cleared_logs, freed_logs = _clean_logs()
    gc.collect()
    mem_mb = _get_memory_mb()
    msg = _build_fix_message(removed_media, cleared_logs, freed_media + freed_logs, mem_mb)
    self.replyMessageStyle(msg, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
dependencies = {
    "name":        "fix",
    "permission":  PermissionLevel.BOT_ADMIN.value,
    "cooldown":    5,
    "description": "Dọn cache ảnh/video tạm + làm trống log, giải phóng bộ nhớ, chống lag.",
    "alias":       ["fix"],
    "main":        fixCommand,
}