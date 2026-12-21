from __future__ import annotations
import os
import re
import json
import time
import math
import random
import logging
import threading
from api.util.msg import Message
logger = logging.getLogger("stock")
try:
    from src.services.pillow.drawStock import draw_stock_chart
except Exception:
    try:
        from drawStock import draw_stock_chart
    except Exception as e:
        logger.error(f"[stock] drawStock: {e}")
        draw_stock_chart = None
MONEY_FILE = "data/money/money.json"
STOCK_DIR = "data/stock"
STOCK_STATE = os.path.join(STOCK_DIR, "market.json")
PORTFOLIO_FILE = os.path.join(STOCK_DIR, "portfolios.json")
CACHE_DIR = os.path.join("data", "cache", "stock")
os.makedirs(STOCK_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
_money_lock = threading.Lock()
_state_lock = threading.Lock()
STOCKS_META = {
    "VCB":  {"name": "Vietcombank Ảo",     "base": 92000,  "vol": 0.012},
    "FPT":  {"name": "FPT Software Ảo",    "base": 125000, "vol": 0.018},
    "VNM":  {"name": "Vinamilk Ảo",        "base": 68000,  "vol": 0.010},
    "HPG":  {"name": "Hòa Phát Ảo",        "base": 28000,  "vol": 0.022},
    "MWG":  {"name": "Thế Giới Di Động",   "base": 52000,  "vol": 0.020},
    "VIC":  {"name": "Vingroup Ảo",            "base": 45000,  "vol": 0.025},
    "GAS":  {"name": "PV Gas Ảo",          "base": 78000,  "vol": 0.015},
    "MSN":  {"name": "Masan Ảo",           "base": 72000,  "vol": 0.016},
    "BTC":  {"name": "Bitcoin Mini",       "base": 150000, "vol": 0.040},
    "ETH":  {"name": "Ethereum Mini",      "base": 95000,  "vol": 0.038},
    "GOLD": {"name": "Vàng SJC Ảo",        "base": 78000,  "vol": 0.008},
    "OIL":  {"name": "Dầu WTI Ảo",         "base": 35000,  "vol": 0.028},
}
FEE_RATE = 0.001
TICK_INTERVAL = 60
HISTORY_LEN = 40
def _load_money():
    with _money_lock:
        try:
            if os.path.exists(MONEY_FILE):
                with open(MONEY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception as e:
            logger.error(f"[stock] money read: {e}")
        return {}
def _save_money(data):
    with _money_lock:
        try:
            os.makedirs(os.path.dirname(MONEY_FILE) or ".", exist_ok=True)
            with open(MONEY_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[stock] money write: {e}")
def get_balance(uid) -> int:
    return int(_load_money().get(str(uid), 0))
def add_balance(uid, amount) -> int:
    data = _load_money()
    data[str(uid)] = int(data.get(str(uid), 0)) + int(amount)
    _save_money(data)
    return data[str(uid)]
def _fmt(n) -> str:
    return f"{int(n):,}".replace(",", ".")
def _default_market():
    m = {}
    for sym, meta in STOCKS_META.items():
        price = float(meta["base"])
        hist = []
        p = price * 0.95
        for _ in range(HISTORY_LEN):
            o = p
            ch = random.gauss(0, meta["vol"]) * p
            c = max(1, o + ch)
            h = max(o, c) * (1 + abs(random.gauss(0, 0.003)))
            l = min(o, c) * (1 - abs(random.gauss(0, 0.003)))
            v = int(random.uniform(500, 5000) * (1 + abs(ch) / max(p, 1) * 20))
            hist.append({"o": round(o, 2), "h": round(h, 2), "l": round(l, 2), "c": round(c, 2), "v": v})
            p = c
        m[sym] = {
            "price": round(p, 2),
            "history": hist,
            "last_tick": 0,
        }
    return m
def _load_market():
    with _state_lock:
        if not os.path.exists(STOCK_STATE):
            m = _default_market()
            _save_market_unlocked(m)
            return m
        try:
            with open(STOCK_STATE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            m = _default_market()
            _save_market_unlocked(m)
            return m
def _save_market_unlocked(data):
    try:
        with open(STOCK_STATE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception as e:
        logger.error(f"[stock] market save: {e}")
def _save_market(data):
    with _state_lock:
        _save_market_unlocked(data)
def _tick_symbol(sym, state, force=False):
    meta = STOCKS_META.get(sym)
    if not meta:
        return
    s = state.setdefault(sym, {"price": meta["base"], "history": [], "last_tick": 0})
    now = time.time()
    if not force and now - s.get("last_tick", 0) < TICK_INTERVAL:
        return
    p = float(s.get("price") or meta["base"])
    drift = (meta["base"] - p) / meta["base"] * 0.02
    ch = (random.gauss(0, meta["vol"]) + drift) * p
    o = p
    c = max(1.0, o + ch)
    h = max(o, c) * (1 + abs(random.gauss(0, 0.004)))
    l = min(o, c) * (1 - abs(random.gauss(0, 0.004)))
    v = int(random.uniform(800, 8000) * (1 + abs(ch) / max(p, 1) * 25))
    candle = {"o": round(o, 2), "h": round(h, 2), "l": round(l, 2), "c": round(c, 2), "v": v}
    hist = list(s.get("history") or [])
    hist.append(candle)
    if len(hist) > HISTORY_LEN:
        hist = hist[-HISTORY_LEN:]
    s["price"] = round(c, 2)
    s["history"] = hist
    s["last_tick"] = now
    state[sym] = s
def _tick_all(force=False):
    state = _load_market()
    for sym in STOCKS_META:
        _tick_symbol(sym, state, force=force)
    _save_market(state)
    return state
def _load_pf():
    try:
        if os.path.exists(PORTFOLIO_FILE):
            with open(PORTFOLIO_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}
def _save_pf(data):
    try:
        with open(PORTFOLIO_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f"[stock] pf save: {e}")
def _get_pf(uid):
    all_pf = _load_pf()
    return all_pf.get(str(uid), {})
def _set_pf(uid, pf):
    all_pf = _load_pf()
    all_pf[str(uid)] = pf
    _save_pf(all_pf)
def _notify_classify(text):
    t = (text or "").strip()
    if t.startswith("✅") or t.startswith("MUA ") or t.startswith("BÁN ") or t.startswith("🔄"):
        return "gr", "SUCCESS"
    if t.startswith("❌"):
        return "r", "ERROR"
    if t.startswith("VD:") or t.startswith("Gõ ") or "Cú pháp:" in t or t.startswith("CHỨNG KHOÁN"):
        return "yl", "WARNING"
    return None, None
def _send(self, threadId, type, text, data=None, userId=None):
    color, title = _notify_classify(text)
    if color and hasattr(self, "replyMessageStyle"):
        try:
            if data is not None:
                return self.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
            return self.sendMessageStyle(text, threadId, type, color=color, title=title, userId=userId)
        except Exception:
            pass
    try:
        if data is not None and hasattr(self, "replyMessage"):
            return self.replyMessage(Message(text=text), data, threadId, type)
    except Exception:
        pass
    try:
        return self.sendMessage(Message(text=text), threadId, type)
    except Exception as e:
        logger.error(f"[stock] send: {e}")
def _send_img(self, path, threadId, type, w=900, h=560):
    try:
        self.sendLocalImage(path, threadId, type, width=w, height=h)
        return True
    except TypeError:
        try:
            self.sendLocalImage(imagePath=path, threadId=threadId, type=type)
            return True
        except Exception as e:
            logger.error(f"[stock] img: {e}")
    except Exception as e:
        logger.error(f"[stock] img: {e}")
    return False
def _resolve_sym(raw: str) -> str | None:
    r = raw.strip().upper()
    if r in STOCKS_META:
        return r
    for k, m in STOCKS_META.items():
        if r in m["name"].upper() or m["name"].upper().startswith(r):
            return k
    return None
def _cmd_list(self, threadId, type, data):
    state = _tick_all(force=False)
    lines = ["📈 SÀN CHỨNG KHOÁN ẢO", ""]
    for sym, meta in STOCKS_META.items():
        s = state.get(sym, {})
        price = float(s.get("price") or meta["base"])
        hist = s.get("history") or []
        prev = float(hist[-2]["c"]) if len(hist) >= 2 else price
        pct = (price - prev) / prev * 100 if prev else 0
        arrow = "🟢" if pct >= 0 else "🔴"
        lines.append(f"{arrow} {sym}  {_fmt(price)}  ({pct:+.2f}%)  · {meta['name']}")
    lines.append("")
    lines.append("Mua: _ck buy VCB 10  |  Biểu đồ: _ck chart VCB")
    _send(self, threadId, type, "\n".join(lines), data)
def _cmd_chart(self, threadId, type, data, sym):
    state = _tick_all(force=False)
    _tick_symbol(sym, state, force=True)
    _save_market(state)
    s = state[sym]
    meta = STOCKS_META[sym]
    hist = s.get("history") or []
    price = float(s["price"])
    prev = float(hist[-2]["c"]) if len(hist) >= 2 else price
    pct = (price - prev) / prev * 100 if prev else 0
    if draw_stock_chart is None:
        _send(self, threadId, type, f"{sym}: {_fmt(price)} ({pct:+.2f}%)", data)
        return
    out = os.path.join(CACHE_DIR, f"{sym}_{int(time.time())}.png")
    try:
        w, h = draw_stock_chart(sym, meta["name"], hist, out, change_pct=pct, price=price)
        _send_img(self, out, threadId, type, w, h)
        _send(self, threadId, type, f"📊 {sym} · {_fmt(price)} · {pct:+.2f}%", data)
    except Exception as e:
        logger.error(f"[stock] chart: {e}")
        _send(self, threadId, type, f"Lỗi vẽ chart: {e}", data)
    finally:
        try:
            os.remove(out)
        except Exception:
            pass
def _cmd_buy(self, threadId, type, data, uid, sym, qty):
    if qty < 1:
        _send(self, threadId, type, "Số lượng >= 1", data, uid)
        return
    state = _tick_all(force=False)
    price = float(state[sym]["price"])
    cost = int(price * qty)
    fee = int(cost * FEE_RATE)
    total = cost + fee
    bal = get_balance(uid)
    if bal < total:
        _send(self, threadId, type, f"Không đủ tiền. Cần {_fmt(total)} (có {_fmt(bal)})", data, uid)
        return
    add_balance(uid, -total)
    pf = _get_pf(uid)
    pf[sym] = int(pf.get(sym, 0)) + qty
    _set_pf(uid, pf)
    _send(
        self, threadId, type,
        f"MUA {qty} {sym} @ {_fmt(price)}\n"
        f"Hết {_fmt(total)} (phí {_fmt(fee)})\n"
        f"Số dư: {_fmt(get_balance(uid))}",
        data, uid,
    )
def _cmd_sell(self, threadId, type, data, uid, sym, qty):
    if qty < 1:
        _send(self, threadId, type, "Số lượng >= 1", data, uid)
        return
    pf = _get_pf(uid)
    have = int(pf.get(sym, 0))
    if have < qty:
        _send(self, threadId, type, f"Chỉ có {have} {sym}", data, uid)
        return
    state = _tick_all(force=False)
    price = float(state[sym]["price"])
    gross = int(price * qty)
    fee = int(gross * FEE_RATE)
    net = gross - fee
    pf[sym] = have - qty
    if pf[sym] <= 0:
        pf.pop(sym, None)
    _set_pf(uid, pf)
    add_balance(uid, net)
    _send(
        self, threadId, type,
        f"BÁN {qty} {sym} @ {_fmt(price)}\n"
        f"Nhận {_fmt(net)} (phí {_fmt(fee)})\n"
        f"Số dư: {_fmt(get_balance(uid))}",
        data, uid,
    )
def _cmd_portfolio(self, threadId, type, data, uid):
    pf = _get_pf(uid)
    bal = get_balance(uid)
    state = _tick_all(force=False)
    lines = [f"📂 DANH MỤC  ·  Tiền mặt: {_fmt(bal)}", ""]
    total = bal
    if not pf:
        lines.append("(Chưa có cổ phiếu nào)")
    else:
        for sym, qty in sorted(pf.items()):
            price = float(state.get(sym, {}).get("price") or STOCKS_META.get(sym, {}).get("base", 0))
            val = int(price * qty)
            total += val
            lines.append(f"  {sym}  ×{qty}  @ {_fmt(price)}  = {_fmt(val)}")
    lines.append("")
    lines.append(f"💎 Tổng tài sản: {_fmt(total)}")
    _send(self, threadId, type, "\n".join(lines), data)
def _cmd_rank(self, threadId, type, data):
    state = _tick_all(force=False)
    all_pf = _load_pf()
    money = _load_money()
    scores = []
    uids = set(list(all_pf.keys()) + list(money.keys()))
    for uid in uids:
        bal = int(money.get(str(uid), 0))
        pf = all_pf.get(str(uid), {})
        equity = bal
        for sym, qty in pf.items():
            price = float(state.get(sym, {}).get("price") or 0)
            equity += int(price * int(qty))
        if equity > 0:
            scores.append((str(uid), equity))
    scores.sort(key=lambda x: -x[1])
    lines = ["🏆 TOP NHÀ ĐẦU TƯ"]
    for i, (uid, eq) in enumerate(scores[:10], 1):
        name = uid
        try:
            if hasattr(self, "userName"):
                name = self.userName(uid) or uid
        except Exception:
            pass
        lines.append(f"  {i}. {name} — {_fmt(eq)}")
    if len(lines) == 1:
        lines.append("  (Chưa có ai)")
    _send(self, threadId, type, "\n".join(lines), data)
def stockCommand(self, message, data, userId, threadId, type):
    uid = str(userId)
    text = (getattr(message, "text", None) or str(message) or "").strip()
    parts = text.split()
    if not parts:
        return
    cmd = parts[0].lower().lstrip("._/")
    if cmd not in ("ck", "stock", "chungkhoan", "ckhoan"):
        return
    sub = parts[1].lower() if len(parts) > 1 else ""
    args = parts[2:] if len(parts) > 2 else []
    if sub in ("", "help", "menu", "?"):
        _send(
            self, threadId, type,
            f"CHỨNG KHOÁN ẢO\n"
            f"Cú pháp: {self.prefix}ck list | chart <mã> | price <mã> | buy <mã> <sl> | sell <mã> <sl> | bag | rank",
            data, userId,
        )
        return
    if sub in ("list", "ls", "ds"):
        _cmd_list(self, threadId, type, data)
        return
    if sub in ("chart", "bieudo", "bd"):
        if not args:
            _send(self, threadId, type, f"Cú pháp: {self.prefix}ck chart <mã>", data, userId)
            return
        sym = _resolve_sym(args[0])
        if not sym:
            _send(self, threadId, type, f"Không có mã {args[0]}", data, userId)
            return
        _cmd_chart(self, threadId, type, data, sym)
        return
    if sub in ("price", "gia"):
        if not args:
            _send(self, threadId, type, f"Cú pháp: {self.prefix}ck price <mã>", data, userId)
            return
        sym = _resolve_sym(args[0])
        if not sym:
            _send(self, threadId, type, "Mã không tồn tại", data, userId)
            return
        state = _tick_all(force=False)
        p = state[sym]["price"]
        _send(self, threadId, type, f"💵 {sym}: {_fmt(p)}", data)
        return
    if sub in ("buy", "mua"):
        if len(args) < 2:
            _send(self, threadId, type, f"Cú pháp: {self.prefix}ck buy <mã> <số_lượng>", data, userId)
            return
        sym = _resolve_sym(args[0])
        if not sym:
            _send(self, threadId, type, "Mã không tồn tại", data, userId)
            return
        try:
            qty = int(re.sub(r"\D", "", args[1]) or "0")
        except Exception:
            qty = 0
        _cmd_buy(self, threadId, type, data, uid, sym, qty)
        return
    if sub in ("sell", "ban"):
        if len(args) < 2:
            _send(self, threadId, type, f"Cú pháp: {self.prefix}ck sell <mã> <số_lượng>", data, userId)
            return
        sym = _resolve_sym(args[0])
        if not sym:
            _send(self, threadId, type, "Mã không tồn tại", data, userId)
            return
        try:
            qty = int(re.sub(r"\D", "", args[1]) or "0")
        except Exception:
            qty = 0
        _cmd_sell(self, threadId, type, data, uid, sym, qty)
        return
    if sub in ("bag", "portfolio", "dm", "danhmuc", "me"):
        _cmd_portfolio(self, threadId, type, data, uid)
        return
    if sub in ("rank", "bxh", "top"):
        _cmd_rank(self, threadId, type, data)
        return
    if sub in ("tick", "update"):
        _tick_all(force=True)
        _send(self, threadId, type, "Đã cập nhật giá thị trường.", data, userId)
        return
    _send(self, threadId, type, f"Gõ {self.prefix}ck help để xem lệnh.", data, userId)
dependencies = {
    "name":        "stock",
    "permission":  0,
    "cooldown":    1,
    "description": "Chứng khoán ảo — chart nến, mua/bán, tiền money.json",
    "alias":       ["ck", "stock", "chungkhoan", "ckhoan"],
    "main":        stockCommand,
}