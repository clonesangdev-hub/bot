import threading
from concurrent.futures import ThreadPoolExecutor
from app.core.index import *
from app.core.compat import *
from app.core.compat_forward import sendMessageForward
MAX_WORKERS = 30
MAX_SPAM_COUNT = 5000
def _get_bot_avatar_url(self):
    info = self.fetchAccountInfo()
    profile = getattr(info, "profile", None) or info
    if isinstance(profile, dict):
        url = profile.get("avatar") or ""
    else:
        url = getattr(profile, "avatar", "") or ""
    if url.startswith("//"):
        url = "https:" + url
    return url
def _forward_n_times(this, threadId, type, content, count):
    seed = this.sendMessage(Message(text=content), threadId, type)
    if seed is None:
        return False
    forward_count = count - 1
    if forward_count <= 0:
        return True
    msg = Message(text=content)
    def _do_forward(_):
        sendMessageForward(this, msg, threadId, type)
    workers = min(forward_count, MAX_WORKERS)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(_do_forward, range(forward_count)))
    return True
def _spam_text(this, data, userId, threadId, type, content, count):
    try:
        ok = _forward_n_times(this, threadId, type, content, count)
        if not ok:
            this.sendMFailed("Spam failed: seed send returned None.", userId, threadId, type)
    except Exception as e:
        this.sendMFailed(f"Spam failed (forward): {e}", userId, threadId, type)
def _spam_lk(this, data, userId, threadId, type, caption, count):
    try:
        avatar_url = _get_bot_avatar_url(this)
        if not avatar_url:
            return this.sendMFailed("Không lấy được avatar của bot.", userId, threadId, type)
        seed_msg = Message(text=caption)
        seed_msg.link = avatar_url
        seed_msg.thumb = avatar_url
        seed_msg.title = ""
        seed_msg.desc = ""
        seed_msg.msg = caption
        sendMessageForward(this, seed_msg, threadId, type)
        forward_count = count - 1
        if forward_count <= 0:
            return
        def _do_forward(_):
            sendMessageForward(this, seed_msg, threadId, type)
        workers = min(forward_count, MAX_WORKERS)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(_do_forward, range(forward_count)))
    except Exception as e:
        this.sendMFailed(f"Spam failed (lk): {e}", userId, threadId, type)
def _spam_img(this, data, userId, threadId, type, caption, count):
    try:
        avatar_url = _get_bot_avatar_url(this)
        if not avatar_url:
            return this.sendMFailed("Không lấy được avatar của bot.", userId, threadId, type)
        this.sendRemoteImage(
            avatar_url, threadId, type,
            message=Message(text=caption) if caption else None,
        )
        if caption:
            _forward_n_times(this, threadId, type, caption, count)
    except Exception as e:
        this.sendMFailed(f"Spam failed (img): {e}", userId, threadId, type)
def _parse_count_and_caption(rest):
    try:
        count = int(rest[-1])
    except ValueError:
        return None, None
    caption = " ".join(rest[:-1])
    return caption, count
def spam_command(this, message, data, userId, threadId, type):
    text = (message.text or "").strip()
    parts = text.split()
    prefix = getattr(this, "prefix", "!")
    cmd = getattr(this, "rawCommand", "spam")
    mode = parts[1].lower() if len(parts) >= 2 else ""
    def usage():
        return this.sendMWarning(
            f"Cú pháp: {prefix}{cmd} <nội dung> <số lần>\n"
            f"Cú pháp: {prefix}{cmd} lk [nội dung] <số lần>\n"
            f"Cú pháp: {prefix}{cmd} img [nội dung] <số lần>",
            userId, threadId, type,
        )
    if mode == "lk":
        rest = parts[2:]
        if not rest:
            return usage()
        caption, count = _parse_count_and_caption(rest)
        if count is None:
            return this.sendMFailed("The last argument must be a number (spam count).", userId, threadId, type)
        if count < 1:
            return this.sendMFailed("Count must be at least 1.", userId, threadId, type)
        if count > MAX_SPAM_COUNT:
            return this.sendMFailed(f"Count exceeds maximum ({MAX_SPAM_COUNT}).", userId, threadId, type)
        threading.Thread(
            target=_spam_lk, args=(this, data, userId, threadId, type, caption, count), daemon=True,
        ).start()
        return
    if mode == "img":
        rest = parts[2:]
        if not rest:
            return usage()
        caption, count = _parse_count_and_caption(rest)
        if count is None:
            return this.sendMFailed("The last argument must be a number (spam count).", userId, threadId, type)
        if count < 1:
            return this.sendMFailed("Count must be at least 1.", userId, threadId, type)
        if count > MAX_SPAM_COUNT:
            return this.sendMFailed(f"Count exceeds maximum ({MAX_SPAM_COUNT}).", userId, threadId, type)
        threading.Thread(
            target=_spam_img, args=(this, data, userId, threadId, type, caption, count), daemon=True,
        ).start()
        return
    if len(parts) < 3:
        return usage()
    try:
        count = int(parts[-1])
    except ValueError:
        return this.sendMFailed("The last argument must be a number (spam count).", userId, threadId, type)
    content = " ".join(parts[1:-1])
    if not content:
        return this.sendMFailed("Missing message content.", userId, threadId, type)
    if count < 1:
        return this.sendMFailed("Count must be at least 1.", userId, threadId, type)
    if count > MAX_SPAM_COUNT:
        return this.sendMFailed(f"Count exceeds maximum ({MAX_SPAM_COUNT}).", userId, threadId, type)
    threading.Thread(
        target=_spam_text, args=(this, data, userId, threadId, type, content, count), daemon=True,
    ).start()
dependencies = {
    "name": "spam",
    "permission": 4,
    "cooldown": 10,
    "description": "Spam",
    "main": spam_command,
    "alias": ["sp"],
}