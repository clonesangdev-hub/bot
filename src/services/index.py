from app.login.client import *
from app.core.index import *
def restart_single_bot(bot):
    new_prefix = bot.get("prefix", ",")
    author_id = str(bot.get("author_id"))
    is_main   = bot.get("is_main_bot", False)
    target = None
    try:
        if is_main and 'mainclient' in globals():
            target = mainclient
        elif author_id in clientlist:
            target = clientlist[author_id]
    except Exception:
        target = None
    if target is not None:
        try:
            if hasattr(target, "set_prefix_live"):
                target.set_prefix_live(new_prefix)
            else:
                target.prefix = new_prefix
                target.group_prefix = new_prefix
                target.private_prefix = new_prefix
            return True
        except Exception:
            pass
    username  = bot.get("username")
    imei      = bot.get("imei")
    cookies   = bot.get("session_cookies")
    prefix    = new_prefix
    group_prefix   = new_prefix
    private_prefix = new_prefix
    status    = bot.get("status", False)
    run_bot(imei, cookies, prefix, is_main, username, author_id, status, group_prefix, private_prefix)
    return True
def shutdown_single_bot(bot):
    username = bot.get("username")
    author_id = str(bot.get("author_id"))
    is_main = bot.get("is_main_bot", False)
    target = None
    if is_main and 'mainclient' in globals():
        target = mainclient
    elif author_id in clientlist:
        target = clientlist[author_id]
    if target and hasattr(target, "stop_listening"):
        try:
            target.stop_listening()
            time.sleep(0.8)
        except Exception as e:
            logger.warning(f"Lỗi stop bot {username}: {e}")
def resolve_bot(self, bots, parts, data):
    uids = extractUids(data)
    if uids:
        for uid in uids:
            uid_str = str(uid)
            for bot in bots:
                if str(bot.get("botId") or bot.get("author_id") or bot.get("uid") or "") == uid_str:
                    return bot
            try:
                mention_name = self.userName(uid_str).strip().lower()
                for bot in bots:
                    b_name = str(bot.get("username") or "").strip().lower()
                    if b_name and (b_name == mention_name or b_name in mention_name or mention_name in b_name):
                        return bot
            except Exception:
                pass
    if len(parts) >= 3 and parts[2].isdigit():
        idx = int(parts[2]) - 1
        bot_list = [b for b in bots if not b.get("is_main_bot")]
        if 0 <= idx < len(bot_list):
            return bot_list[idx]
    if len(parts) >= 3:
        key = parts[2].lower()
        for bot in bots:
            if bot.get("username", "").lower() == key:
                return bot
    return None
def findBotId(bots, uid):
    for bot in bots:
        if str(bot.get("botId") or bot.get("author_id") or bot.get("uid") or "") == str(uid):
            return bot
    return None
def findBot(self, bots, parts, data):
    uids = extractUids(data)
    if uids:
        uid = str(uids[0])
        return findBotId(bots, uid)
    if len(parts) >= 3 and parts[2].isdigit():
        idx = int(parts[2]) - 1
        if 0 <= idx < len(bots):
            return bots[idx]
    return None
def getTargetBots(self, bots, parts, data):
    targets = []
    uids = extractUids(data)
    if uids:
        for uid in uids:
            bot = findBotId(bots, uid)
            if bot and bot not in targets:
                targets.append(bot)
        return targets
    if len(parts) >= 3 and parts[2].isdigit():
        bot = findBotId(bots, parts[2])
        if bot:
            return [bot]
    bot = findBot(self, bots, parts, data)
    if bot:
        return [bot]
    return []