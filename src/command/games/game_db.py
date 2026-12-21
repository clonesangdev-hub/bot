from app.core.index import *
import time
PLAYERS_PATH = "data/games/players.json"
DEFAULT_START_BALANCE = 100_000
DAILY_MIN = 50_000
DAILY_MAX = 500_000
def _load() -> dict:
    return load_json(PLAYERS_PATH, {})
def _save(data: dict):
    save_json(PLAYERS_PATH, data)
def fmt(amount) -> str:
    try:
        n = int(round(amount))
    except Exception:
        return str(amount)
    return f"{n:,}".replace(",", ".")
def parse_amount(text: str, balance: int = 0) -> float:
    if text is None:
        raise ValueError("Số tiền trống")
    t = str(text).strip().lower()
    if t in ("all", "allin", "tatca", "hetsach"):
        return float(balance)
    mult = 1
    suf_map = {"k": 1_000, "m": 1_000_000, "b": 1_000_000_000}
    if t and t[-1] in suf_map:
        mult = suf_map[t[-1]]
        t = t[:-1]
    if not t:
        raise ValueError("Số tiền trống")
    return float(t) * mult
def get_player(uid: str):
    players = _load()
    return players.get(str(uid))
def register(uid: str, name: str) -> dict:
    uid = str(uid)
    players = _load()
    if uid in players:
        return {"ok": False, "msg": f"Bạn đã có tài khoản rồi, {players[uid].get('name', name)}!"}
    players[uid] = {
        "name": name,
        "balance": DEFAULT_START_BALANCE,
        "games": 0,
        "total_win": 0,
        "total_lose": 0,
        "reg_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "last_daily": "",
        "banned": False,
    }
    _save(players)
    return {"ok": True, "msg": f"Đăng ký thành công! Nhận {fmt(DEFAULT_START_BALANCE)} VNĐ khởi điểm."}
def need_register(uid: str):
    if get_player(uid):
        return None
    return "❌ Bạn chưa có tài khoản!\n📝 Dùng /dangky để đăng ký trước khi chơi."
def _ensure_player(uid: str, name: str = None) -> dict:
    uid = str(uid)
    players = _load()
    if uid not in players:
        players[uid] = {
            "name": name or f"User {uid}",
            "balance": 0,
            "games": 0,
            "total_win": 0,
            "total_lose": 0,
            "reg_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "last_daily": "",
            "banned": False,
        }
        _save(players)
    return players[uid]
def get_balance(uid: str) -> int:
    p = get_player(uid)
    return int(p["balance"]) if p else 0
def update_balance(uid: str, delta, win=None) -> int:
    uid = str(uid)
    players = _load()
    if uid not in players:
        _ensure_player(uid)
        players = _load()
    new_balance = max(0, int(players[uid].get("balance", 0)) + int(round(delta)))
    players[uid]["balance"] = new_balance
    if win is not None:
        players[uid]["games"] = int(players[uid].get("games", 0)) + 1
        if win:
            players[uid]["total_win"] = int(players[uid].get("total_win", 0)) + abs(int(round(delta)))
        else:
            players[uid]["total_lose"] = int(players[uid].get("total_lose", 0)) + abs(int(round(delta)))
    _save(players)
    return new_balance
def is_banned(uid: str) -> bool:
    p = get_player(uid)
    return bool(p and p.get("banned"))
def ban(uid: str):
    uid = str(uid)
    players = _load()
    if uid not in players:
        _ensure_player(uid)
        players = _load()
    players[uid]["banned"] = True
    _save(players)
def unban(uid: str):
    uid = str(uid)
    players = _load()
    if uid in players:
        players[uid]["banned"] = False
        _save(players)
def claim_daily(uid: str, name: str) -> dict:
    import random
    uid = str(uid)
    p = get_player(uid)
    if not p:
        return {"ok": False, "msg": "Bạn chưa có tài khoản! Dùng /dangky để đăng ký."}
    if p.get("banned"):
        return {"ok": False, "msg": "Tài khoản bị khóa, không thể nhận thưởng."}
    today = time.strftime("%Y-%m-%d")
    if p.get("last_daily") == today:
        return {"ok": False, "msg": "Bạn đã nhận thưởng hôm nay rồi, quay lại vào ngày mai!"}
    amount = random.randint(DAILY_MIN, DAILY_MAX)
    players = _load()
    players[uid]["balance"] = int(players[uid].get("balance", 0)) + amount
    players[uid]["last_daily"] = today
    _save(players)
    return {"ok": True, "msg": f"Nhận thưởng hàng ngày: {fmt(amount)} VNĐ!"}
def transfer(from_uid: str, to_uid: str, amount) -> dict:
    from_uid, to_uid = str(from_uid), str(to_uid)
    amount = int(round(amount))
    if amount <= 0:
        return {"ok": False, "msg": "Số tiền không hợp lệ."}
    players = _load()
    sender = players.get(from_uid)
    if not sender:
        return {"ok": False, "msg": "Bạn chưa có tài khoản."}
    if sender.get("banned"):
        return {"ok": False, "msg": "Tài khoản của bạn đã bị khóa."}
    if int(sender.get("balance", 0)) < amount:
        return {"ok": False, "msg": f"Số dư không đủ. Hiện có: {fmt(sender.get('balance', 0))} VNĐ."}
    receiver = players.get(to_uid)
    if not receiver:
        return {"ok": False, "msg": "Người nhận chưa có tài khoản."}
    if receiver.get("banned"):
        return {"ok": False, "msg": "Tài khoản người nhận đã bị khóa."}
    players[from_uid]["balance"] = int(sender["balance"]) - amount
    players[to_uid]["balance"] = int(receiver["balance"]) + amount
    _save(players)
    return {"ok": True, "msg": f"Đã chuyển {fmt(amount)} VNĐ đến {receiver.get('name', to_uid)}."}
def buff(uid: str, amount) -> dict:
    uid = str(uid)
    amount = int(round(amount))
    p = get_player(uid)
    if not p:
        p = _ensure_player(uid)
    new_balance = update_balance(uid, amount)
    verb = "cộng" if amount >= 0 else "trừ"
    return {
        "ok": True,
        "msg": f"Đã {verb} {fmt(abs(amount))} VNĐ cho {p.get('name', uid)}. Số dư mới: {fmt(new_balance)} VNĐ.",
    }
def top_players(limit: int = 10):
    players = _load()
    ranking = sorted(players.items(), key=lambda kv: kv[1].get("balance", 0), reverse=True)
    return ranking[:limit]