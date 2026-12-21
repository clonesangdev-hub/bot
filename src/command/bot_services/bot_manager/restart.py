from app.core.index import *
from src.services.index import *
from api.util.Enum import MsgStyle
import time as _time
def botm(self, bots, data):
    uids = extractUids(data)
    if not uids:
        return None
    for uid in uids:
        uid_str = str(uid)
        for b in bots:
            if str(b.get("author_id") or b.get("botId") or b.get("uid") or "") == uid_str:
                return b
        try:
            mention_name = self.userName(uid_str).strip().lower()
        except Exception:
            mention_name = ""
        if mention_name:
            for b in bots:
                b_name = (b.get("username") or "").strip().lower()
                if b_name and (b_name == mention_name or b_name in mention_name or mention_name in b_name):
                    return b
    return None
def _rs_send(self, text, color, title, data, userId, threadId, type):
    try:
        self.sendMessageStyle(text, threadId, type,
                              color=color, title=title, userId=userId)
    except Exception as e:
        logger.error(f"rs gui loi: {e}")
def restartCommand(self, message, data, userId, threadId, type):
    try:
        text  = message.text or ""
        parts = text.strip().split()
        data_config = load_json(logindb)
        bots        = data_config.get("data", [])
        uids        = extractUids(data)
        def ok(msg):
            _rs_send(self, msg, MsgStyle.SUCCESS.value, MsgStyle.SUCCESS.name,
                     data, userId, threadId, type)
        def warn(msg):
            _rs_send(self, msg, MsgStyle.WARNING.value, MsgStyle.WARNING.name,
                     data, userId, threadId, type)
        def err(msg):
            _rs_send(self, msg, MsgStyle.ERROR.value, MsgStyle.ERROR.name,
                     data, userId, threadId, type)
        def _do_rs(bot, label):
            warn(f"Dang restart {label}...")
            t0 = _time.time()
            restart_single_bot(bot)
            dt = _time.time() - t0
            ok(f"Da restart {label} xong trong {dt:.1f} giay.")
        if len(parts) > 1 and parts[-1].lower() == "os":
            if not self.is_main_bot:
                return
            save_restart_thread(threadId)
            warn("Dang restart toan bo he thong...")
            os.execv(sys.executable, [sys.executable] + sys.argv)
        if uids:
            if not self.is_main_bot:
                return
            bot = botm(self, bots, data)
            if not bot or bot.get("is_main"):
                return err("I dont see ur mention id")
            return _do_rs(bot, f"bot {bot.get('username')}")
        if len(parts) > 1 and parts[-1].isdigit():
            if not self.is_main_bot:
                return
            idx        = int(parts[-1]) - 1
            valid_bots = [b for b in bots if not b.get("is_main")]
            if idx < 0 or idx >= len(valid_bots):
                return err("Invalid bot index")
            bot = valid_bots[idx]
            return _do_rs(bot, f"bot {idx+1}: {bot.get('username')}")
        if not self.checkPermission(str(userId), threadId, PermissionLevel.OWNER.value):
            return self._sendNoPermission(data, str(userId), threadId, type, PermissionLevel.OWNER.value)
        mybot = next(
            (b for b in bots if str(b.get("author_id")) == str(userId)),
            None
        )
        if not mybot:
            try:
                lvl = self.permissionLevel(str(userId), threadId)
            except Exception:
                lvl = 0
            if lvl >= PermissionLevel.OWNER.value:
                mybot = next(
                    (b for b in bots if str(b.get("author_id") or b.get("botId") or b.get("uid") or "") == str(self.uid)),
                    None,
                )
                if not mybot and getattr(self, "imei", None):
                    mybot = next((b for b in bots if b.get("imei") == self.imei), None)
                if not mybot and getattr(self, "is_main_bot", False) and bots:
                    mybot = bots[0]
                elif not mybot and len(bots) == 1:
                    mybot = bots[0]
        if not mybot:
            return err("I dont know ur bot")
        return _do_rs(mybot, "bot cua ban")
    except Exception as e:
        logger.error(f"Restart error: {e}")
        try:
            _rs_send(self, "Da xay ra loi",
                     MsgStyle.ERROR.value, MsgStyle.ERROR.name,
                     data, userId, threadId, type)
        except Exception:
            pass
dependencies = {
    "name":        "restart",
    "alias":       ["rs", "resart"],
    "permission":  5,
    "description": "Restart bot (rs/resart), program",
    "cooldown":    5,
    "main":        restartCommand
}