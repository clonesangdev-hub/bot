import os, tempfile, threading, time
import requests as _requests
from app.core.index import *
try:
    from functions.engine.data.data import jsonLoader, saveJson
except ImportError:
    import json
    def jsonLoader(path, default=None):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default if default is not None else []
    def saveJson(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
def _log(msg, err=False):
    try:
        if err:
            logger.error(msg)
        else:
            logger.info(msg)
    except Exception:
        print(msg)
def _list_path():
    return "assets/storage/share/bot_share.json"
def _load_items():
    try:
        items = jsonLoader(_list_path(), default=[])
        if isinstance(items, list):
            return items
        if isinstance(items, dict):
            return [{"name": k, "url": v} for k, v in items.items()]
    except Exception as e:
        _log(f"[share] Cannot read share list: {e}", err=True)
    return []
def _build_lookup(items):
    lookup = {}
    for item in items:
        name = (item.get("name") or "").strip().lower()
        if name and item.get("url"):
            lookup[name] = item
    return lookup
_last_file_msg = {}
def _auto_delete(self, threadId, thread_type, msgId, cliMsgId):
    _last_file_msg[threadId] = (msgId, cliMsgId)
    def _del():
        time.sleep(30)
        info = _last_file_msg.pop(threadId, None)
        if info and info == (msgId, cliMsgId):
            try:
                self.deleteMessage(msgId, self.uid, cliMsgId, threadId)
            except Exception:
                pass
    threading.Thread(target=_del, daemon=True).start()
def _save_global(items):
    try:
        saveJson(_list_path(), items)
    except Exception as e:
        _log(f"[share] Save error: {e}", err=True)
def _send_file(self, item, items, fileName, targetId, target_type):
    zalo_url = (item.get("zalo_url") or "").strip()
    if zalo_url:
        _log(f"[share] Using cached Zalo URL for {fileName}")
        return self.sendFile(zalo_url, targetId, target_type, fileName=fileName)
    url = (item.get("url") or "").strip()
    if not url:
        raise Exception("No URL configured for this bot")
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        r = _requests.get(url, timeout=120, stream=True)
        if r.status_code != 200:
            raise Exception(f"HTTP {r.status_code}")
        with open(tmp_path, "wb") as f:
            for chunk in r.iter_content(8192):
                if chunk:
                    f.write(chunk)
        fsize = os.path.getsize(tmp_path)
        _log(f"[share] Downloaded {fileName} ({fsize / 1024:.1f} KB)")
        try:
            up = self.uploadAttachment(tmp_path, targetId, target_type)
            fileUrl = (up or {}).get("fileUrl") or (up or {}).get("fileId")
            if fileUrl:
                item["zalo_url"] = fileUrl
                _save_global(items)
                _log(f"[share] Uploaded to Zalo CDN: {fileUrl}, sending...")
                return self.sendFile(fileUrl, targetId, target_type, fileName=fileName, local_path=tmp_path)
        except Exception as e:
            _log(f"[share] Upload to Zalo CDN failed ({e}), falling back to direct URL")
        _log(f"[share] Sending via original URL...")
        return self.sendFile(url, targetId, target_type, fileName=fileName, local_path=tmp_path)
    finally:
        try:
            os.remove(tmp_path)
        except Exception:
            pass
def _share_all(self, items, userId, threadId, thread_type):
    self.sendMSuccess("Sending all bots...", userId, threadId, thread_type)
    bot_keys = sorted(_build_lookup(items).keys())
    for key in bot_keys:
        try:
            item = next((i for i in items if (i.get("name") or "").strip().lower() == key), None)
            if not item:
                continue
            _send_file(self, item, items, f"{key}.zip", threadId, thread_type)
        except Exception:
            pass
    self.sendMSuccess("Done", userId, threadId, thread_type)
def shareBot(self, message, data, userId, threadId, thread_type):
    text = (getattr(message, "text", "") or "").strip()
    parts = text.split()
    items = _load_items()
    bots = _build_lookup(items)
    if not bots:
        self.sendMWarning("Bot list is empty", userId, threadId, thread_type)
        return
    if len(parts) < 2:
        return _send_list(self, bots, userId, threadId, thread_type)
    key = parts[1].strip().lower()
    if key == "all":
        return _share_all(self, items, userId, threadId, thread_type)
    bot_keys = sorted(bots.keys())
    if key.isdigit():
        idx = int(key) - 1
        if 0 <= idx < len(bot_keys):
            key = bot_keys[idx]
        else:
            self.sendMWarning(f"Index {idx+1} out of range (1-{len(bot_keys)})", userId, threadId, thread_type)
            return
    item = bots.get(key)
    if not item:
        self.sendMWarning(
            f"Bot \"{parts[1]}\" not found\nUse {getattr(self, 'prefix', '?')}share to see the list",
            userId, threadId, thread_type,
        )
        return
    _log(f"[share] User {userId} requested bot \"{key}\"")
    fileName = f"{key}.zip"
    try:
        _log(f"[share] Sending {key} to {threadId}...")
        sent = _send_file(self, item, items, fileName, threadId, thread_type)
        _log(f"[share] Send success {key}")
        self.sendMSuccess(f"Sent bot {key}", userId, threadId, thread_type)
        msgId = getattr(sent, "msgId", None) or getattr(sent, "globalMsgId", None)
        cliMsgId = getattr(sent, "clientId", None) or getattr(sent, "cliMsgId", None)
        if msgId and cliMsgId:
            _auto_delete(self, threadId, thread_type, msgId, cliMsgId)
    except Exception as e:
        _log(f"[share] Failed to send bot \"{key}\": {e}", err=True)
        self.sendMFailed(f"Failed to send bot \"{key}\": {e}", userId, threadId, thread_type)
def _send_list(self, bots, userId, threadId, thread_type):
    pairs = sorted((k, v.get("url", "")) for k, v in bots.items())
    names = "\n".join(f"  {i+1}. {k}" for i, (k, v) in enumerate(pairs))
    self.sendMWarning(
        f"Bot list:\n{names}\n\nUse {getattr(self, 'prefix', '?')}share <n> to download",
        userId, threadId, thread_type,
    )
dependencies = {
    "name": "share",
    "permission": 0,
    "cooldown": 5,
    "description": "Share bot file (.zip) via URL",
    "main": shareBot,
}