from app.core.index import *
SETTING_KEY = "originalMark"
_HELP = """📍{p}{c} on | off | test   — Bật/tắt mác Original cho ảnh (nhóm này) | Gửi thử ảnh độ phân giải cao để kiểm chứng"""
_LARGE_TEST_IMAGE_URL = "https://picsum.photos/2560/1440"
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
def is_original_enabled(self, threadId) -> bool:
    disabled_list = read_settings(self.uid).get("disabledOriginalMark", [])
    return threadId not in disabled_list and str(threadId) not in disabled_list
def send_image_smart(self, image_url, threadId, type, width=2560, height=2560, message=None, ttl=0):
    return self.sendOriginalImage(image_url, threadId, type, width=width, height=height, message=message, ttl=ttl)
def originalCommand(self, message, data, userId, threadId, type):
    p        = self.prefix
    c        = self.rawCommand
    parts    = message.text.strip().split()
    if len(parts) >= 2 and parts[1].lower() == "test":
        import tempfile, os, requests
        tmp_path = None
        try:
            resp = requests.get(_LARGE_TEST_IMAGE_URL, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            tmp_fd, tmp_path = tempfile.mkstemp(suffix=".jpg")
            os.close(tmp_fd)
            with open(tmp_path, "wb") as f:
                f.write(resp.content)
            self.replyMessageStyle(
                "Đang gửi test ảnh mác Original chất lượng cao...",
                data, threadId, type,
                color="gr", title="ĐANG TEST", userId=userId,
            )
            self.sendLocalImage(tmp_path, threadId, type)
            self.replyMessageStyle(
                "Đã gửi ảnh test mác Original thành công! Vui lòng kiểm tra mác trên tin nhắn ảnh.",
                data, threadId, type,
                color="gr", title="XONG", userId=userId,
            )
        except Exception as e:
            return self.replyMessageStyle(
                f"Gửi ảnh test thất bại: {e}",
                data, threadId, type,
                color="r", title="LỖI", userId=userId,
            )
        finally:
            if tmp_path:
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
        return
    settings = read_settings(self.uid)
    disabled_list = settings.setdefault("disabledOriginalMark", [])
    is_currently_disabled = threadId in disabled_list or str(threadId) in disabled_list
    if len(parts) < 2:
        target_enable = is_currently_disabled
    elif parts[1].lower() == "on":
        target_enable = True
    elif parts[1].lower() == "off":
        target_enable = False
    else:
        return self.replyMessageStyle(
            _HELP.format(p=p, c=c),
            data, threadId, type,
            color="yl", title="WARNING", userId=userId,
        )
    if target_enable:
        if threadId in disabled_list:
            disabled_list.remove(threadId)
        if str(threadId) in disabled_list:
            disabled_list.remove(str(threadId))
    else:
        if threadId not in disabled_list:
            disabled_list.append(threadId)
    write_settings(self.uid, settings)
    self.replyMessageStyle(
        f"Mác Original cho ảnh bot gửi đã được {'bật (mặc định)' if target_enable else 'tắt'} cho nhóm này.",
        data, threadId, type,
        color="gr", title="OK RỒI ĐẤY", userId=userId,
    )
dependencies = {
    "name":        "original",
    "permission":  2,
    "description": "Bật/tắt mác Original cho ảnh bot gửi (theo nhóm)",
    "cooldown":    5,
    "alias":       ["ori"],
    "main":        originalCommand,
}