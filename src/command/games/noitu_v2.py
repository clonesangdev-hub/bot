import os
import re
import json
import time
import random
import threading
import urllib.request
from app.core.index import *
from app.module.commandLoader import _reply_rich, removeMention
DICT_URL     = "https://vietnamese-wordlist.duyet.net/Viet74K.txt"
DICT_FILE    = "data/assets/noitu_dict.txt"
SAVE_FILE    = "data/game_noitu_rooms.json"
TURN_SEC     = 60
REWARD_MON   = 10
REWARD_LIF   = 1
BET_AMOUNT   = 100
WARN_MAX     = 3
MAX_PLAYERS  = None
BOT_DELAY_MIN = 2.0
BOT_DELAY_MAX = 4.0
_DICT: set = set()
_dict_lock = threading.Lock()
def _norm(w: str) -> str:
    return w.strip().lower()
def _sylls(w: str) -> list:
    return _norm(w).split()
def _load_dict() -> set:
    global _DICT
    with _dict_lock:
        if _DICT:
            return _DICT
        if os.path.exists(DICT_FILE):
            try:
                with open(DICT_FILE, encoding="utf-8") as f:
                    ws = {_norm(l) for l in f if l.strip()}
                if len(ws) > 1000:
                    _DICT = ws
                    return _DICT
            except Exception as e:
                logger.errorw(f"[noitu] read dict: {e}")
        try:
            os.makedirs(os.path.dirname(DICT_FILE), exist_ok=True)
            req = urllib.request.Request(
                DICT_URL,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
            with open(DICT_FILE, "w", encoding="utf-8") as f:
                f.write(raw)
            _DICT = {_norm(l) for l in raw.splitlines() if l.strip()}
            logger.errorw(f"[noitu] dict loaded: {len(_DICT)}")
        except Exception as e:
            logger.errorw(f"[noitu] dict download fail: {e}")
            _DICT = _builtin()
        return _DICT
def _builtin() -> set:
    words = [
        "bầu trời","trời xanh","xanh lá","lá cây","cây xanh","xanh mát",
        "mát mẻ","mẻ lạnh","lạnh buốt","buốt giá","giá rét","rét mướt",
        "mướt mát","mát lành","lành mạnh","mạnh khỏe","khỏe mạnh","mạnh mẽ",
        "mang lại","lại đây","đây rồi","rồi sao","sao vậy","vậy thôi",
        "thôi nào","nào bạn","bạn bè","bè phái","phái đẹp","đẹp trai",
        "trai trẻ","trẻ trung","trung thành","thành công","công việc","việc làm",
        "làm việc","việc nhà","nhà cửa","cửa sổ","sổ sách","sách vở",
        "vở kịch","kịch bản","bản nhạc","nhạc vui","vui vẻ","vẻ đẹp",
        "đẹp lòng","lòng tốt","tốt bụng","bụng đói","đói khát","khát vọng",
        "tưởng nhớ","nhớ mãi","mãi mãi","rồi đời","đời người","người tốt",
        "tốt lành","lành nghề","nghề nghiệp","nghiệp vụ","vụ việc","tốt đẹp",
        "đẹp mắt","mắt xanh","xanh biếc","xanh tươi","tươi sáng","sáng láng",
        "láng giềng","quan hệ","hệ thống","thống nhất","nhất định","định hướng",
        "hướng dẫn","dẫn đường","đường đời","đời sống","sống động","động lực",
        "lực lượng","lượng giá","giá trị","trị bệnh","bệnh viện","nghiên cứu",
        "cứu trợ","trợ giúp","giúp đỡ","địa điểm","điểm đến","đến nơi",
        "nơi đây","đi học","học hành","hành động","động đất","đất nước",
        "nước nhà","nhà trường","trường học","học sinh","sinh viên","viên chức",
        "chức vụ","vụ án","án mạng","mạng sống","sống chết","lên cao",
        "cao xa","xa xôi","xôi thịt","thịt cá","cá vàng","vàng son",
        "son phấn","phấn đấu","đấu tranh","tranh giành","chiến thắng","thắng lợi",
        "lợi ích","hại người","người dân","dân tộc","tộc người","thành phố",
        "phố phường","phường xã","xã hội","hội đồng","đồng lòng","lòng người",
    ]
    return {_norm(w) for w in words}
_rooms: dict = {}
_user_room: dict = {}
_glock = threading.Lock()
_room_data: dict = {}
def _urkey(tid: str, uid: str) -> str:
    return f"{tid}:{uid}"
def _get_user_room(tid: str, uid: str):
    key = _urkey(tid, uid)
    rid = _user_room.get(key)
    if not rid:
        return None, None
    room = _rooms.get(rid)
    if not room or room.get("thread_id") != tid:
        _user_room.pop(key, None)
        return None, None
    return rid, room
def _load_state():
    global _rooms, _user_room
    try:
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE, encoding="utf-8") as f:
                d = json.load(f)
            _rooms     = d.get("rooms", {})
            _user_room = d.get("user_room", {})
    except Exception as e:
        logger.errorw(f"[noitu] load state: {e}")
        _rooms, _user_room = {}, {}
def _save_state():
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"rooms": _rooms, "user_room": _user_room}, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.errorw(f"[noitu] save state: {e}")
_load_state()
def _gen_room_id() -> str:
    for _ in range(50):
        rid = str(random.randint(1000, 9999))
        if rid not in _rooms:
            return rid
    return str(random.randint(10000, 99999))
def _uname(ctx, uid) -> str:
    if uid is None:
        return "?"
    if uid == "bot":
        return "Bot"
    try:
        name = ctx.userName(uid)
        if name:
            return str(name)
    except Exception:
        pass
    return str(uid)
_timers: dict = {}
def _cancel(rid: str):
    t = _timers.pop(rid, None)
    if t:
        try: t.cancel()
        except Exception: pass
def _start_timer(rid, ctx, thread_id, thread_type):
    _cancel(rid)
    t = threading.Timer(TURN_SEC, _on_timeout, args=(rid, ctx, thread_id, thread_type))
    t.daemon = True
    _timers[rid] = t
    t.start()
_own_msg_ids: dict = {}
_own_msg_lock = threading.Lock()
_OWN_MSG_TTL = 180
_OWN_MSG_SIGNATURES = (
    "Lượt của:", "Thời gian trả lời:", "Từ không hợp lệ:", "cơ hội trả lời lại",
    "chiến thắng!", "chịu thua", "Game Nối Từ bắt đầu", "SUCCESS", "WARNING",
)
def _msg_key(obj):
    mobj = _msgobj_from(obj)
    if not mobj:
        return None
    return f"{getattr(mobj, 'msgId', None)}:{getattr(mobj, 'cliMsgId', None)}"
def _mark_own_message(result):
    key = _msg_key(result)
    if not key:
        return
    with _own_msg_lock:
        _own_msg_ids[key] = time.time()
        if len(_own_msg_ids) > 500:
            now = time.time()
            for k in list(_own_msg_ids):
                if now - _own_msg_ids[k] > _OWN_MSG_TTL:
                    _own_msg_ids.pop(k, None)
def _is_own_message(obj) -> bool:
    key = _msg_key(obj)
    if not key:
        return False
    with _own_msg_lock:
        ts = _own_msg_ids.get(key)
    return ts is not None and (time.time() - ts) <= _OWN_MSG_TTL
def _looks_like_own_broadcast(text: str) -> bool:
    if not text:
        return False
    if "\n" in text or len(text) > 40:
        return True
    return any(sig in text for sig in _OWN_MSG_SIGNATURES)
COLOR_GREEN  = "c_15a85f"
COLOR_ORANGE = "c_f27806"
def _styled_reply(ctx, data, tid, tt, uid, title, title_color, msg):
    parts = []
    try:
        name = ctx.userName(uid)
    except Exception:
        name = None
    if name:
        parts.append((f"@{name}\n", "b"))
    parts.append((f"{title}\n", f"{title_color}+b"))
    parts.append((msg, "b"))
    result = _reply_rich(ctx, data, tid, tt, parts)
    _mark_own_message(result)
    return result
def _ok(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "SUCCESS", COLOR_GREEN, msg)
def _warn(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "WARNING", COLOR_GREEN, msg)
def _err(ctx, msg, data, tid, tt, uid):
    return _styled_reply(ctx, data, tid, tt, uid, "WARNING", COLOR_ORANGE, msg)
def _bold(ctx, data, tid, tt, msg):
    result = None
    if data is not None:
        try:
            result = _reply_rich(ctx, data, tid, tt, [(msg, "b")])
        except Exception as e:
            logger.errorw(f"[noitu] _bold reply lỗi: {e}")
    if result is None:
        try:
            result = ctx.sendMessage(msg, tid, tt)
        except Exception:
            result = None
    _mark_own_message(result)
    return result
def _msgobj_from(obj):
    try:
        if obj is None:
            return None
        msg_id = getattr(obj, "msgId", None)
        cli_id = getattr(obj, "cliMsgId", None) or getattr(obj, "clientId", None)
        if isinstance(obj, dict):
            msg_id = msg_id or obj.get("msgId")
            cli_id = cli_id or obj.get("cliMsgId") or obj.get("clientId")
        msg_type = getattr(obj, "msgType", None) or "webchat"
        if not (msg_id and cli_id):
            return None
        return MessageObject(msgId=msg_id, cliMsgId=cli_id, msgType=msg_type)
    except Exception:
        return None
_REACT_TIMER_FLAGS: dict = {}
def _react(ctx, data, tid, tt, emoji="🌚"):
    mobj = _msgobj_from(data)
    if not mobj:
        return
    try:
        ctx.sendMultiReaction(mobj, emoji, tid, tt, 102229, numreact=1)
    except Exception:
        pass
def _react_wait(ctx, data, tid, tt):
    _react(ctx, data, tid, tt, "⏳")
def _start_countdown_react(ctx, key, sent_msg, thread_id, thread_type, seconds, icon="⏰"):
    mobj = _msgobj_from(sent_msg)
    if not mobj:
        return
    _stop_countdown_react(ctx, key)
    _REACT_TIMER_FLAGS[key] = True
    def _loop():
        for i in range(seconds, 0, -1):
            if not _REACT_TIMER_FLAGS.get(key):
                break
            try:
                ctx.sendMultiReaction(mobj, icon, thread_id, thread_type, 102229, numreact=i)
                time.sleep(1)
                ctx.sendMultiReaction(mobj, "", thread_id, thread_type, -1, numreact=i)
            except Exception as e:
                logger.errorw(f"[noitu-react] sendMultiReaction lỗi: {e}")
                break
        _REACT_TIMER_FLAGS.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _stop_countdown_react(ctx, key):
    _REACT_TIMER_FLAGS[key] = False
def _reward(uid: str, n: int):
    mon = n * REWARD_MON
    lif = n * REWARD_LIF
    try:
        import sys
        tt = sys.modules.get("chat_bot.tutien")
        if tt and hasattr(tt, "_load_user") and hasattr(tt, "_save_user"):
            u = tt._load_user(uid)
            u["money"] = u.get("money", 0) + mon
            u["life"]  = u.get("life",  0) + lif
            tt._save_user(uid, u)
            return mon, lif
    except Exception as e:
        logger.errorw(f"[noitu] reward tutien: {e}")
    try:
        path = f"data/players/{uid}.json"
        os.makedirs("data/players", exist_ok=True)
        d = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        d["money"] = d.get("money", 0) + mon
        d["life"]  = d.get("life",  0) + lif
        with open(path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception as e:
        logger.errorw(f"[noitu] reward fallback: {e}")
    return mon, lif
def _validate(word: str, last: str, used: list):
    word = _norm(word)
    if not word:
        return False, "Từ rỗng."
    if len(word.split()) < 2:
        return False, "Từ nối phải có ít nhất 2 âm tiết (từ ghép), không được gõ lại đúng 1 âm."
    if len(word.split()) > 3:
        return False, "Từ quá dài."
    if word in used:
        return False, "Từ đã sử dụng."
    last_syll = last.split()[-1] if last else ""
    first_syll = word.split()[0]
    if first_syll != last_syll:
        return False, f"Phải nối bằng: {last_syll}"
    dct = _load_dict()
    if dct and word not in dct:
        return False, "Từ không có trong từ điển."
    return True, ""
def _bot_pick_word(tail: str, used: list):
    dct = _load_dict()
    used_set = set(used)
    candidates = [w for w in dct
                  if len(_sylls(w)) >= 2 and _sylls(w)[0] == tail and w not in used_set]
    if not candidates:
        return None
    two = [w for w in candidates if len(_sylls(w)) == 2]
    return random.choice(two or candidates)
def _schedule_bot_turn(rid, ctx, thread_id, thread_type):
    delay = random.uniform(BOT_DELAY_MIN, BOT_DELAY_MAX)
    t = threading.Timer(delay, _bot_play, args=(rid, ctx, thread_id, thread_type))
    t.daemon = True
    t.start()
def _bot_play(rid, ctx, thread_id, thread_type):
    try:
        with _glock:
            room = _rooms.get(rid)
            if not room or room.get("status") != "playing" or room.get("current_uid") != "bot":
                return
            last = room.get("last_word", "")
            used = list(room.get("used", []))
            tid  = room.get("thread_id")
            players = room.get("players", [])
        data_ref = _room_data.get(rid)
        tail = last.split()[-1] if last else ""
        word = _bot_pick_word(tail, used)
        if not word:
            def _msg(winner):
                tail = f"🏆 {_uname(ctx, winner)} chiến thắng!" if winner else "🏁 Ván đấu kết thúc."
                return f"🤖 Bot hết từ để nối → Bot bị loại khỏi ván!\n{tail}"
            _eliminate_and_continue(ctx, rid, tid, thread_id, thread_type, "bot", _msg)
            return
        tail_new = _sylls(word)[-1]
        with _glock:
            room = _rooms.get(rid)
            if not room:
                return
            room["used"].append(_norm(word))
            room["last_word"] = _norm(word)
            room["word_count"] = room.get("word_count", 0) + 1
            players = room.get("players", [])
            other = _next_turn_uid(players, "bot")
            _rooms[rid] = room
            _save_state()
        _announce_turn(ctx, data_ref, rid, thread_id, thread_type, other,
                        extra_msg=f"🤖 Bot nối: {word}\nTừ tiếp theo bắt đầu bằng: {tail_new}\n\n")
    except Exception as e:
        logger.errorw(f"[noitu] _bot_play lỗi: {e}")
def _parse_mentions(Data):
    mentions = getattr(Data, "mentions", None) or []
    if isinstance(mentions, str):
        try:
            mentions = json.loads(mentions)
        except Exception:
            mentions = []
    if not isinstance(mentions, list):
        mentions = []
    return mentions
def _extract_text(obj) -> str:
    if obj is None:
        return ""
    txt = getattr(obj, "text", None)
    if txt:
        return str(txt)
    if isinstance(obj, dict):
        c = obj.get("text") or obj.get("content")
        if isinstance(c, dict):
            c = c.get("title") or c.get("text")
        if c:
            return str(c)
    content = getattr(obj, "content", None)
    if isinstance(content, dict):
        content = content.get("title") or content.get("text")
    if content:
        return str(content)
    return ""
def _get_raw_text(*objs) -> str:
    for o in objs:
        t = _extract_text(o)
        if t and t.strip():
            return t.strip()
    return ""
def _get_play_text(self, MessageObj, Data) -> str:
    try:
        t = removeMention(self, Data)
        if t and t.strip():
            return t.strip()
    except Exception:
        pass
    return _get_raw_text(MessageObj, Data)
def _room_status_text(ctx, room, uid):
    last = room.get("last_word", "")
    tail = last.split()[-1] if last else ""
    cur  = room.get("current_uid", "")
    cur_name = _uname(ctx, cur)
    luot = "🎯 Lượt của bạn, gõ từ tiếp theo." if cur == uid else f"⏳ Đang chờ lượt của {cur_name}."
    n = len(room.get("players", []))
    return (f"Phòng: {room.get('id')} ({n} người chơi)\n"
            f"Từ hiện tại: {last}\n"
            f"Phải nối bằng: {tail}\n"
            f"{luot}")
def _next_turn_uid(players: list, current: str):
    if not players:
        return None
    if current not in players:
        return players[0]
    idx = players.index(current)
    return players[(idx + 1) % len(players)]
def _eliminate_and_continue(ctx, rid, tid, thread_id, thread_type, loser, loser_msg_fn):
    game_over = False
    winner = None
    next_p = None
    data_use = None
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return
        players = list(room.get("players", []))
        next_p = _next_turn_uid(players, loser)
        remaining = [p for p in players if p != loser]
        _user_room.pop(_urkey(tid, loser), None)
        data_use = _room_data.get(rid)
        if len(remaining) <= 1:
            game_over = True
            winner = remaining[0] if remaining else None
            _cancel(rid)
            _stop_countdown_react(ctx, rid)
            for p in remaining:
                _user_room.pop(_urkey(tid, p), None)
            _rooms.pop(rid, None)
            _room_data.pop(rid, None)
        else:
            room["players"] = remaining
            _rooms[rid] = room
        _save_state()
    _bold(ctx, data_use, thread_id, thread_type, loser_msg_fn(winner if game_over else None))
    if not game_over:
        _announce_turn(ctx, data_use, rid, thread_id, thread_type, next_p)
def _announce_turn(ctx, data, rid, thread_id, thread_type, uid, extra_msg=""):
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return None
        room["current_uid"] = uid
        room["fail_count"]  = 0
        _rooms[rid] = room
        _save_state()
        if data is not None:
            _room_data[rid] = data
        data_use = data if data is not None else _room_data.get(rid)
    deadline = time.strftime("%H:%M:%S", time.localtime(time.time() + TURN_SEC))
    name = _uname(ctx, uid)
    msg = (f"{extra_msg}"
           f"🎯 Lượt của: {name}\n"
           f"⏰ Thời gian trả lời: {TURN_SEC}s (trước {deadline})")
    sent = _bold(ctx, data_use, thread_id, thread_type, msg)
    if uid == "bot":
        _schedule_bot_turn(rid, ctx, thread_id, thread_type)
        return sent
    _start_timer(rid, ctx, thread_id, thread_type)
    if sent:
        _start_countdown_react(ctx, rid, sent, thread_id, thread_type, TURN_SEC)
    return sent
def _on_timeout(rid: str, ctx, thread_id, thread_type):
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return
        current = room.get("current_uid")
        tid = room.get("thread_id")
        last = room.get("last_word", "")
        used = list(room.get("used", []))
    _cancel(rid)
    _stop_countdown_react(ctx, rid)
    tail_check = last.split()[-1] if last else ""
    if _bot_pick_word(tail_check, used) is None:
        with _glock:
            room = _rooms.get(rid)
            if not room:
                return
            players = room.get("players", [])
            data_use = _room_data.get(rid)
            _rooms.pop(rid, None)
            for p in players:
                _user_room.pop(_urkey(tid, p), None)
            _room_data.pop(rid, None)
            _save_state()
        _bold(ctx, data_use, thread_id, thread_type,
              f"🧩 Từ điển không còn từ nào bắt đầu bằng: {tail_check} — ngõ cụt!\n"
              f"🏆 {_uname(ctx, current)} thắng mặc định vì không thể trả lời được!")
        return
    def _msg(winner):
        tail = f"🏆 {_uname(ctx, winner)} chiến thắng!" if winner else "🏁 Ván đấu kết thúc."
        return (f"⏰ {_uname(ctx, current)} hết {TURN_SEC}s không trả lời → Bị loại khỏi ván!\n"
                f"{tail}")
    _eliminate_and_continue(ctx, rid, tid, thread_id, thread_type, current, _msg)
def _do_turn(ctx, data, uid, rid, thread_id, thread_type, word):
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return
        _room_data[rid] = data
    last = room.get("last_word", "")
    used = room.get("used", [])
    ok, reason = _validate(word, last, used)
    if not ok:
        _react(ctx, data, thread_id, thread_type, "🌚")
        with _glock:
            room = _rooms.get(rid)
            if not room:
                return
            room["fail_count"] = room.get("fail_count", 0) + 1
            cnt = room["fail_count"]
            _rooms[rid] = room
            _save_state()
        tail = last.split()[-1] if last else ""
        if cnt >= WARN_MAX:
            room_tid = room.get("thread_id")
            used_now = room.get("used", [])
            if _bot_pick_word(tail, used_now) is None:
                with _glock:
                    room = _rooms.get(rid)
                    if not room:
                        return None
                    players = room.get("players", [])
                    tid3 = room.get("thread_id")
                    _cancel(rid)
                    _stop_countdown_react(ctx, rid)
                    for p in players:
                        _user_room.pop(_urkey(tid3, p), None)
                    _rooms.pop(rid, None)
                    _room_data.pop(rid, None)
                    _save_state()
                return _bold(ctx, data, thread_id, thread_type,
                    f"🧩 Từ điển không còn từ nào bắt đầu bằng: {tail} — ngõ cụt!\n"
                    f"🏆 {_uname(ctx, uid)} thắng mặc định vì không thể trả lời được!")
            def _msg(winner):
                tail_msg = f"🏆 {_uname(ctx, winner)} chiến thắng!" if winner else "🏁 Ván đấu kết thúc."
                return (f"❌ {_uname(ctx, uid)} trả lời sai {WARN_MAX} lần → Bị loại khỏi ván!\n"
                        f"{tail_msg}")
            _cancel(rid)
            _stop_countdown_react(ctx, rid)
            _eliminate_and_continue(ctx, rid, room_tid, thread_id, thread_type, uid, _msg)
            return None
        remain = WARN_MAX - cnt
        deadline = time.strftime("%H:%M:%S", time.localtime(time.time() + TURN_SEC))
        _cancel(rid)
        _stop_countdown_react(ctx, rid)
        result = _err(ctx,
            f"Từ không hợp lệ: {reason}\n"
            f"Từ hiện tại: {last}\n"
            f"Phải nối bằng: {tail}\n"
            f"⚠️ Còn {remain}/{WARN_MAX} cơ hội trả lời lại.\n"
            f"⏰ Trả lời trước {deadline} ({TURN_SEC}s)",
            data, thread_id, thread_type, uid)
        _start_timer(rid, ctx, thread_id, thread_type)
        if result:
            _start_countdown_react(ctx, rid, result, thread_id, thread_type, TURN_SEC)
        return result
    _cancel(rid)
    _stop_countdown_react(ctx, rid)
    tail = _sylls(word)[-1]
    m_now, l_now = _reward(uid, 1)
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return
        room["used"].append(_norm(word))
        room["last_word"] = _norm(word)
        room["word_count"] = room.get("word_count", 0) + 1
        players = room.get("players", [])
        other = _next_turn_uid(players, uid)
        _rooms[rid] = room
        _save_state()
    _ok(ctx,
        f'✅ Bạn nối: {word} (+{m_now} VNS, +{l_now} life)\n'
        f'Từ tiếp theo bắt đầu bằng: {tail}',
        data, thread_id, thread_type, uid)
    _announce_turn(ctx, data, rid, thread_id, thread_type, other)
def _do_start_game(ctx, data, rid, thread_id, thread_type):
    dct    = _load_dict()
    starts = [w for w in dct if len(_sylls(w)) == 2] or ["bầu trời", "xanh lá", "mát mẻ"]
    first  = random.choice(starts)
    with _glock:
        room = _rooms.get(rid)
        if not room:
            return
        room["status"]      = "playing"
        room["last_word"]   = first
        room["used"]        = [first]
        room["warn"]        = {}
        room["fail_count"]  = 0
        players = list(room.get("players", []))
        host = room.get("host")
        if host in players:
            players = [host] + [p for p in players if p != host]
            room["players"] = players
        room["current_uid"] = players[0] if players else host
        _rooms[rid] = room
        _save_state()
        _room_data[rid] = data
    tail = _sylls(first)[-1]
    order = " → ".join(_uname(ctx, p) for p in players)
    intro = (f"🎮 Game Nối Từ bắt đầu! Phòng {rid} ({len(players)} người chơi)\n"
             f"Thứ tự lượt: {order}\n"
             f"Từ đầu: {first}\n"
             f"Phải nối bằng: {tail}\n\n")
    _announce_turn(ctx, data, rid, thread_id, thread_type, players[0], extra_msg=intro)
def _cmd_help(ctx, data, tid, thread_id, thread_type, uid):
    prefix = getattr(ctx, "prefix", ">")
    msg = (
        "📖 MENU NỐI TỪ\n"
        f"{prefix}noitu            – Chơi nhanh 1 mình với Bot\n"
        f"{prefix}noitu crt         – Tạo phòng mới, nhận mã phòng\n"
        f"{prefix}noitu join <mã>   – Vào phòng theo mã (không giới hạn số người)\n"
        f"{prefix}noitu start       – Chủ phòng bắt đầu ván\n"
        f"{prefix}noitu stop        – Chịu thua / rời ván / hủy phòng\n"
        f"{prefix}noitu <từ>        – Nối từ (hoặc gõ trơn khi tới lượt)\n\n"
        f"⏰ Mỗi lượt {TURN_SEC} giây, hết giờ không trả lời → bị loại khỏi ván ngay.\n"
        f"⚠️ Trả lời sai (nối sai âm/từ đã dùng/không có trong từ điển...) được thử lại "
        f"tối đa {WARN_MAX} lần/lượt.\n"
        f"🧩 Sai lần thứ {WARN_MAX}: nếu từ điển THỰC SỰ không còn từ nào để nối tiếp "
        f"(ngõ cụt) → thắng mặc định! Nếu từ điển vẫn còn từ đúng mà không tìm ra → bị loại.\n"
        f"👥 Phòng không giới hạn số người, ai bị loại thì ván tiếp tục với người còn lại; "
        f"chỉ còn 1 người là thắng.\n"
        f"🏳️ Gõ «stop» bất kỳ lúc nào để chịu thua / rời ván / hủy phòng."
    )
    return _ok(ctx, msg, data, thread_id, thread_type, uid)
def _cmd_create(ctx, data, uid, tid, thread_id, thread_type):
    with _glock:
        old_rid, old_room = _get_user_room(tid, uid)
        if old_room:
            return _warn(ctx,
                f"Bạn đang ở phòng {old_rid} rồi. Gõ «>noitu stop» để rời trước.",
                data, thread_id, thread_type, uid)
        rid = _gen_room_id()
        _rooms[rid] = {
            "id": rid, "thread_id": tid, "host": uid,
            "players": [uid], "status": "waiting",
            "used": [], "last_word": "", "current_uid": uid,
            "warn": {}, "fail_count": 0, "word_count": 0, "ts": time.time(),
        }
        _user_room[_urkey(tid, uid)] = rid
        _save_state()
    return _ok(ctx,
        f"🏠 Đã tạo phòng: {rid}\n"
        f"Người khác gõ «>noitu join {rid}» để vào.\n"
        f"Khi sẵn sàng, gõ «>noitu start» để bắt đầu.",
        data, thread_id, thread_type, uid)
def _cmd_join(ctx, data, uid, tid, thread_id, thread_type, rid):
    if not rid:
        return _err(ctx, "Cú pháp: >noitu join <mã phòng>", data, thread_id, thread_type, uid)
    with _glock:
        old_rid, old_room = _get_user_room(tid, uid)
        if old_room:
            return _warn(ctx,
                f"Bạn đang ở phòng {old_rid} rồi. "
                f"Gõ «>noitu stop» để rời trước.",
                data, thread_id, thread_type, uid)
        room = _rooms.get(rid)
        if not room or room.get("thread_id") != tid:
            return _err(ctx, f"Không tìm thấy phòng {rid} trong nhóm này.", data, thread_id, thread_type, uid)
        if room.get("status") != "waiting":
            return _err(ctx, f"Phòng {rid} đã bắt đầu chơi hoặc đã đóng.", data, thread_id, thread_type, uid)
        if uid in room.get("players", []):
            return _warn(ctx, f"Bạn đã ở trong phòng {rid} rồi.", data, thread_id, thread_type, uid)
        room["players"].append(uid)
        _rooms[rid] = room
        _user_room[_urkey(tid, uid)] = rid
        _save_state()
    return _bold(ctx, data, thread_id, thread_type,
        f"✅ {_uname(ctx, uid)} đã vào phòng {rid} ({len(room['players'])} người chơi). "
        f"Chủ phòng gõ «>noitu start» để bắt đầu.")
def _cmd_start(ctx, data, uid, tid, thread_id, thread_type):
    with _glock:
        rid, room = _get_user_room(tid, uid)
    if not room:
        return _err(ctx, "Bạn chưa ở trong phòng nào. Gõ «>noitu crt» để tạo phòng.",
                     data, thread_id, thread_type, uid)
    if room.get("host") != uid:
        return _err(ctx, "Chỉ chủ phòng mới được bắt đầu ván.", data, thread_id, thread_type, uid)
    if room.get("status") != "waiting":
        return _warn(ctx, f"Phòng {room.get('id')} đã bắt đầu rồi.", data, thread_id, thread_type, uid)
    if len(room.get("players", [])) < 2:
        with _glock:
            room = _rooms.get(rid)
            if room and "bot" not in room.get("players", []):
                room["players"].append("bot")
                _rooms[rid] = room
                _save_state()
    _do_start_game(ctx, data, rid, thread_id, thread_type)
def _cmd_stop(ctx, data, uid, tid, thread_id, thread_type):
    with _glock:
        rid, room = _get_user_room(tid, uid)
        if not room:
            return _err(ctx, "Bạn không ở trong phòng/ván nào.", data, thread_id, thread_type, uid)
        is_player = uid in room.get("players", [])
        if not is_player and uid != room.get("host") and not getattr(data, "isAdmin", False):
            return _err(ctx, "Bạn không phải người chơi trong phòng này.", data, thread_id, thread_type, uid)
        status  = room.get("status")
        room_id = room.get("id")
        players = list(room.get("players", []))
        is_waiting = (status != "playing")
        if is_waiting:
            _cancel(rid)
            _stop_countdown_react(ctx, rid)
            for p in players:
                _user_room.pop(_urkey(tid, p), None)
            _rooms.pop(rid, None)
            _room_data.pop(rid, None)
            _save_state()
    if is_waiting:
        return _ok(ctx, f"🛑 Đã hủy phòng {room_id}.", data, thread_id, thread_type, uid)
    def _msg(winner):
        tail = f"🏆 {_uname(ctx, winner)} chiến thắng!" if winner else "🏁 Ván đấu kết thúc."
        return f"🏳️ {_uname(ctx, uid)} đã chịu thua / rời ván!\n{tail}"
    _eliminate_and_continue(ctx, rid, tid, thread_id, thread_type, uid, _msg)
    return None
def _noitu_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    uid = str(UserId)
    tid = str(ThreadId)
    if _is_own_message(Data) or _is_own_message(MessageObj):
        return
    raw = _get_play_text(self, MessageObj, Data)
    parts   = raw.split(None, 1)
    arg     = re.sub(r"@\S+", "", parts[1]).strip() if len(parts) > 1 else ""
    a_parts = arg.split()
    sub     = a_parts[0].lower() if a_parts else ""
    if sub in ("help", "hd", "huongdan", "hướng", "?"):
        return _cmd_help(self, Data, tid, ThreadId, ThreadType, uid)
    if sub in ("stop", "dừng", "dung", "end", "thua", "surrender"):
        return _cmd_stop(self, Data, uid, tid, ThreadId, ThreadType)
    if sub in ("crt", "create", "tao", "tạo"):
        return _cmd_create(self, Data, uid, tid, ThreadId, ThreadType)
    if sub == "join":
        rid = a_parts[1].strip() if len(a_parts) > 1 else ""
        return _cmd_join(self, Data, uid, tid, ThreadId, ThreadType, rid)
    if sub in ("start", "bd", "batdau"):
        return _cmd_start(self, Data, uid, tid, ThreadId, ThreadType)
    with _glock:
        rid, room = _get_user_room(tid, uid)
    if not arg:
        if room and room.get("status") == "playing":
            return _warn(self, _room_status_text(self, room, uid), Data, ThreadId, ThreadType, uid)
        if room and room.get("status") == "waiting":
            return _warn(self,
                f"Bạn đang chờ ở phòng {room.get('id')}. Gõ «>noitu start» để bắt đầu.",
                Data, ThreadId, ThreadType, uid)
        with _glock:
            new_rid = _gen_room_id()
            _rooms[new_rid] = {
                "id": new_rid, "thread_id": tid, "host": uid,
                "players": [uid, "bot"], "status": "waiting",
                "used": [], "last_word": "", "current_uid": uid,
                "warn": {}, "fail_count": 0, "word_count": 0, "ts": time.time(),
            }
            _user_room[_urkey(tid, uid)] = new_rid
            _save_state()
        return _do_start_game(self, Data, new_rid, ThreadId, ThreadType)
    if room and room.get("status") == "playing":
        return _do_turn(self, Data, uid, rid, ThreadId, ThreadType, arg)
    if room and room.get("status") == "waiting":
        return _warn(self,
            f"Phòng {room.get('id')} chưa bắt đầu. Gõ «>noitu start» để bắt đầu.",
            Data, ThreadId, ThreadType, uid)
    return _err(self,
        "Bạn chưa ở trong ván nào. Gõ «>noitu» để chơi nhanh với Bot, "
        "hoặc «>noitu crt» để tạo phòng.",
        Data, ThreadId, ThreadType, uid)
def NoiTuCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    try:
        return _noitu_command_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType)
    except Exception as e:
        logger.errorw(f"[noitu] NoiTuCommand lỗi: {e}")
        try:
            _err(self, f"Lệnh nối từ gặp lỗi: {e}", Data, ThreadId, ThreadType, str(UserId))
        except Exception:
            pass
def _noitu_intercept_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    tid = str(ThreadId)
    uid = str(UserId)
    with _glock:
        rid, room = _get_user_room(tid, uid)
    if not room or room.get("status") != "playing":
        return False
    if room.get("current_uid") != uid:
        return False
    if _is_own_message(Data) or _is_own_message(MessageObj):
        return False
    raw = _get_play_text(self, MessageObj, Data)
    if not raw:
        return False
    if re.match(r'^[>!./\\]', raw):
        return False
    if _looks_like_own_broadcast(raw):
        return False
    _do_turn(self, Data, uid, rid, ThreadId, ThreadType, raw)
    return True
def NoiTuIntercept(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    tid = str(ThreadId)
    uid = str(UserId)
    try:
        return _noitu_intercept_impl(self, MessageObj, Data, UserId, ThreadId, ThreadType)
    except Exception as e:
        logger.errorw(f"[noitu] NoiTuIntercept lỗi: {e}")
        try:
            with _glock:
                rid, room = _get_user_room(tid, uid)
            if room and room.get("current_uid") == uid:
                _err(self, f"Lượt đi gặp lỗi: {e}", Data, ThreadId, ThreadType, uid)
        except Exception:
            pass
        return False
dependencies = {
    "name":        "noitu",
    "permission":  0,
    "cooldown":    2,
    "description": "Game nối từ tiếng Việt — có phòng (crt/join), gõ >noitu help để xem chi tiết",
    "main":        NoiTuCommand,
    "intercept":   NoiTuIntercept,
}