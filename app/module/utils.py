from ..library.packages import *
from src.services.init.admin import *
class Utilsmodule:
    def checkperm(self, level: int, userId, threadId) -> bool:
        setting = read_settings(self.uid)
        if level == 0:
            return True
        elif level == 1:
            gradmin = setting.get("groupAdmin", {})
            if isinstance(gradmin, dict):
                return userId in gradmin.get(str(threadId), [])
            return userId in gradmin
        elif level == 2:
            adminbot = setting.get("adminBot", [])
            if userId in adminbot:
                return True
        elif level == 3:
            highadmin = setting.get("highAdmin", [])
            if userId in highadmin:
                return True
        else:
            return False
class MediaCache:
    def __init__(self, path="data/config/storage-link.json"):
        self.path = path
        self.data = self._load()
    def _load(self):
        if not os.path.exists(self.path):
            return {}
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
    def get(self, platform, sid):
        return self.data.get(platform, {}).get(str(sid))
    def set(self, platform, sid, meta, fileUrl):
        self.data.setdefault(platform, {})[str(sid)] = {
            **meta,
            "fileUrl": fileUrl,
            "timestamp": int(time.time() * 1000)
        }
        self._save()
    def remove(self, platform, sid):
        try:
            self.data.get(platform, {}).pop(str(sid), None)
            self._save()
        except:
            pass
    def isAlive(self, url, timeout=5):
        try:
            r = requests.head(url, timeout=timeout, allow_redirects=True)
            return r.status_code == 200
        except:
            return False
def _get_user_avatar(self, uid: str) -> str:
    try:
        info     = self.fetchUserInfo(str(uid))
        profiles = getattr(info, "changed_profiles", {}) or {}
        profile  = profiles.get(str(uid)) or {}
        url = profile.get("avatar") or ""
        if not url:
            return ""
        import re
        url = re.sub(r'[?&]w=\d+',    '', url)
        url = re.sub(r'[?&]h=\d+',    '', url)
        url = re.sub(r'[?&]s=\d+',    '', url)
        url = re.sub(r'[?&]size=\d+', '', url)
        url = re.sub(r'/w\d+/',        '/w2048/', url)
        return url.rstrip('?&')
    except Exception:
        return ""
def _get_group_info(self, threadId: str) -> tuple:
    try:
        info  = self.fetchGroupInfo(str(threadId))
        gdata = getattr(info, "gridInfoMap", {}) or {}
        g = gdata.get(str(threadId)) or {}
        name = g.get("name") or ""
        avatar = (
            g.get("avt")    or
            g.get("avatar") or
            g.get("fullAvt") or
            g.get("avatarUrl") or
            ""
        )
        if avatar:
            import re
            avatar = re.sub(r'[?&]w=\d+',    '', avatar)
            avatar = re.sub(r'[?&]h=\d+',    '', avatar)
            avatar = re.sub(r'[?&]s=\d+',    '', avatar)
            avatar = re.sub(r'[?&]size=\d+', '', avatar)
            avatar = re.sub(r'/w\d+/',        '/w2048/', avatar)
            avatar = avatar.rstrip('?&')
        return name, avatar
    except Exception:
        return "", ""
_LAZY_OK = False
_LAZY_TARGETS = [
    ("AudiomackReply", "src.command.music.audiomack"),
    ("SoundcloudReply", "src.command.music.soundcloud"),
    ("ZingReply", "src.command.music.zingmp3"),
    ("NctReply", "src.command.music.nhaccuatui"),
    ("DownloadAutoLink", "src.command.bot_services.bot_manager.download"),
    ("CaroReply", "src.command.games.caro"),
    ("MultibotReply", "src.command.multibotManager.multibotCore"),
    ("record_message", "src.services.data.chatCounter"),
    ("MemeReply", "src.command.chat_bot.meme"),
    ("TikTokReply", "src.command.chat_bot.tiktok"),
    ("CapCutReply", "src.command.chat_bot.capcut"),
    ("ModReply", "src.command.bot_services.bot_manager.mod"),
    ("MenuReply", "src.command.bot_services.bot_manager.menu"),
    ("HelpReply", "src.command.bot_services.bot_manager.help"),
    ("AltpReply", "src.command.games.altp"),
    ("AutoJoinReply", "src.command.chat_bot.autojoin"),
]
def _lazy_imports():
    global _LAZY_OK
    import importlib
    g = globals()
    all_ok = True
    for name, mod_path in _LAZY_TARGETS:
        if g.get(name) is not None:
            continue
        try:
            mod = importlib.import_module(mod_path)
            g[name] = getattr(mod, name)
        except Exception as e:
            all_ok = False
            logger.error(f"[_lazy_imports] Không thể load {name} từ {mod_path}: {e}")
    _LAZY_OK = all_ok
AudiomackReply = SoundcloudReply = ZingReply = NctReply = None
DownloadAutoLink = CaroReply = MenuReply = MultibotReply = None
record_message = MemeReply = TikTokReply = CapCutReply = ModReply = None
AltpReply = None
AutoJoinReply = None
HelpReply = None
class Listen:
    def listenReply(self, message, data, userId, threadId, type):
        if not _LAZY_OK:
            _lazy_imports()
        for fn in (
            MenuReply, HelpReply, SoundcloudReply, ZingReply, NctReply, AudiomackReply, MemeReply,
            DownloadAutoLink, CaroReply, TikTokReply, CapCutReply, ModReply,
            AltpReply, AutoJoinReply,
        ):
            if fn is None:
                continue
            try:
                fn(self, message, data, userId, threadId, type)
            except Exception as e:
                logger.error(f"[listenReply] handler {getattr(fn, '__name__', fn)} lỗi: {e}")