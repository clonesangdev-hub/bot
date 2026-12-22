from .index import *

_listen_threads: List[threading.Thread] = []
_client_threads: Dict[str, threading.Thread] = {}
_stopped_uids: set = set()
_expired_login_detected: bool = False
_manual_stopped: bool = False
_active_lock = threading.Lock()
_active_clients: Dict[str, object] = {}
_expired_callback = None
mainclient = None


def set_expired_callback(fn) -> None:
    global _expired_callback
    _expired_callback = fn


def has_started_listeners() -> bool:
    with _active_lock:
        return bool(_listen_threads)


def has_alive_listeners() -> bool:
    with _active_lock:
        if any(t.is_alive() for t in _listen_threads):
            return True
        for c in _active_clients.values():
            if getattr(c, "listening", False):
                return True
        return False


def has_expired_login() -> bool:
    return _expired_login_detected


def is_manually_stopped() -> bool:
    return _manual_stopped


def is_uid_stopped(*keys: Optional[str]) -> bool:
    with _active_lock:
        if _manual_stopped:
            return True
        return any(str(k) in _stopped_uids for k in keys if k)


def get_alive_uids() -> set:
    alive = set()
    with _active_lock:
        for uid, t in list(_client_threads.items()):
            c = _active_clients.get(uid)
            if (t is not None and t.is_alive()) or (c is not None and getattr(c, "listening", False)):
                alive.add(str(uid))
        for uid, c in list(_active_clients.items()):
            if c is not None and getattr(c, "listening", False):
                alive.add(str(uid))
                imei = str(getattr(c, "imei", "") or "")
                if imei:
                    alive.add(imei)
    return alive


def get_main_client():
    return mainclient


def get_all_clients() -> Dict[str, object]:
    with _active_lock:
        return dict(_active_clients)


def get_client_by_id(bot_id: Optional[str] = None):
    with _active_lock:
        if not bot_id or str(bot_id) == "main":
            if mainclient is not None:
                return mainclient
            if _active_clients:
                return next(iter(_active_clients.values()))
            return None
        sid = str(bot_id)
        if sid in _active_clients:
            return _active_clients[sid]
        if sid in clientlist:
            return clientlist[sid]
        if mainclient is not None and str(getattr(mainclient, "uid", "")) == sid:
            return mainclient
        return None


def _safe_stop_client(client) -> None:
    if client is None:
        return
    try:
        if hasattr(client, "stop_listening"):
            client.stop_listening()
    except Exception:
        pass
    try:
        if hasattr(client, "bools") and client.bools:
            client.bools.shutdown(wait=False)
    except Exception:
        pass
    try:
        client.listening = False
    except Exception:
        pass


def stop_bot_by_id(bot_id: Optional[str] = None) -> int:
    global mainclient, _manual_stopped
    stopped = 0
    targets = []
    with _active_lock:
        if bot_id is None:
            _manual_stopped = True
            if mainclient is not None:
                targets.append(mainclient)
                mainclient = None
            for k, c in list(_active_clients.items()):
                if c not in targets:
                    targets.append(c)
            _active_clients.clear()
            clientlist.clear()
            _listen_threads.clear()
            _client_threads.clear()
            _stopped_uids.clear()
        else:
            sid = str(bot_id)
            _stopped_uids.add(sid)
            # Match by uid, clientlist key, or imei without affecting other accounts.
            matched_keys = []
            for k, c in list(_active_clients.items()):
                c_uid = str(getattr(c, "uid", "") or "")
                c_imei = str(getattr(c, "imei", "") or "")
                if k == sid or c_uid == sid or c_imei == sid or (sid == "main" and c is mainclient):
                    matched_keys.append(k)
                    if c not in targets:
                        targets.append(c)
                    if c_uid:
                        _stopped_uids.add(c_uid)
                    if c_imei:
                        _stopped_uids.add(c_imei)
            for k in matched_keys:
                _active_clients.pop(k, None)
                _client_threads.pop(k, None)
            for k in list(clientlist.keys()):
                c = clientlist.get(k)
                if k == sid or (c in targets):
                    if c not in targets and c is not None:
                        targets.append(c)
                    clientlist.pop(k, None)
            if mainclient is not None and (sid == "main" or mainclient in targets or str(getattr(mainclient, "uid", "")) == sid or str(getattr(mainclient, "imei", "")) == sid):
                if mainclient not in targets:
                    targets.append(mainclient)
                mainclient = next(iter(_active_clients.values()), None)
    for c in targets:
        _safe_stop_client(c)
        stopped += 1
    return stopped


def run_bot(
    imei: str,
    session_cookies: Dict,
    prefix: str,
    is_main_bot: bool,
    username: Optional[str] = None,
    author_id: Optional[str] = None,
    status: Optional[bool] = None,
    group_prefix: Optional[str] = None,
    private_prefix: Optional[str] = None,
) -> Tuple[bool, str]:
    global mainclient, _expired_login_detected
    try:
        if not isinstance(session_cookies, dict) or not session_cookies.get("zpw_sek"):
            msg = f"Cookie phiên không hợp lệ cho Tên: {username}"
            logger.error(f"Lỗi: {msg}")
            return False, msg

        zrcapis_cls = get_zrcapis_cls()
        pfx = prefix or ","
        client = zrcapis_cls(
            "</>",
            "</>",
            imei=imei,
            session_cookies=session_cookies,
            prefix=pfx,
            group_prefix=pfx,
            private_prefix=pfx,
            is_main_bot=is_main_bot,
        )
        if status is False:
            _safe_stop_client(client)
            return False, "Bot status=False"

        uid_str = str(getattr(client, "uid", "") or author_id or imei)
        old_same = None
        with _active_lock:
            _stopped_uids.discard(uid_str)
            if author_id:
                _stopped_uids.discard(str(author_id))
            if imei:
                _stopped_uids.discard(str(imei))
            # Only stop a previous client for THIS SAME account (multi-account safe).
            old_same = _active_clients.get(uid_str) or clientlist.get(uid_str)
            if old_same is None and author_id:
                old_same = _active_clients.get(str(author_id)) or clientlist.get(str(author_id))
            _active_clients[uid_str] = client
            if not is_main_bot:
                clientlist[uid_str] = client
                if author_id:
                    clientlist[str(author_id)] = client
            if is_main_bot or mainclient is None or mainclient is old_same:
                mainclient = client
        if old_same is not None and old_same is not client:
            _safe_stop_client(old_same)

        if hasattr(client, "bot") and hasattr(client, "uid"):
            save_username_to_config(client.bot, client.uid, imei)

        def listen_wrapper():
            try:
                client.listen(thread=True)
            except Exception as e:
                if not shutdown_event.is_set():
                    logger.error(f"Lỗi khi listen bot {username or uid_str}: {e}")

        _t = threading.Thread(target=listen_wrapper, name=f"zalo-ws-{uid_str[:8]}", daemon=True)
        with _active_lock:
            _listen_threads[:] = [t for t in _listen_threads if t.is_alive()]
            _listen_threads.append(_t)
            _client_threads[uid_str] = _t
            if author_id:
                _client_threads[str(author_id)] = _t
        _t.start()
        return True, f"Started {getattr(client, 'bot', username or uid_str)}"
    except Exception as e:
        err_s = str(e)
        if "#102" in err_s or "ZaloLoginError" in type(e).__name__ or "login" in err_s.lower():
            _expired_login_detected = True
            logger.critical(f"{username} Was has expired Imei Cookies and Get failed Login")
            if callable(_expired_callback):
                try:
                    _expired_callback(username, err_s)
                except Exception:
                    pass
            return False, f"Cookie hết hạn: {err_s}"
        logger.error(f"Lỗi khi chạy bot {username}: {e}")
        return False, str(e)


def start_bot_item(item: Dict) -> Tuple[bool, str]:
    global _manual_stopped
    if not isinstance(item, dict):
        return False, "Invalid bot item"
    _manual_stopped = False
    imei = item.get("imei", "")
    session_cookies = item.get("session_cookies", {})
    prefix = item.get("prefix") or item.get("group_prefix") or item.get("private_prefix") or ","
    is_main_bot = bool(item.get("is_main_bot", False))
    username = item.get("username")
    author_id = item.get("author_id")
    status = item.get("status", True)
    with _active_lock:
        if author_id:
            _stopped_uids.discard(str(author_id))
        if imei:
            _stopped_uids.discard(str(imei))
    if not imei or not isinstance(session_cookies, dict) or not session_cookies.get("zpw_sek"):
        return False, "Thiếu IMEI hoặc zpw_sek"
    return run_bot(
        imei, session_cookies, prefix, is_main_bot,
        username, author_id, status, prefix, prefix,
    )


def start_threads(data: List[Dict]) -> None:
    global _expired_login_detected, _manual_stopped
    _expired_login_detected = False
    _manual_stopped = False
    with _active_lock:
        _listen_threads[:] = [t for t in _listen_threads if t.is_alive()]
        _stopped_uids.clear()
    threads = []
    for item in data:
        imei = item.get("imei", "")
        session_cookies = item.get("session_cookies", {})
        prefix = item.get("prefix") or item.get("group_prefix") or item.get("private_prefix") or ","
        is_main_bot = bool(item.get("is_main_bot", False))
        username = item.get("username")
        author_id = item.get("author_id")
        status = item.get("status", False)
        if not isinstance(session_cookies, dict) or not session_cookies.get("zpw_sek"):
            logger.error(f"Lỗi: Cookie không hợp lệ cho Tên: {username}")
            continue
        thread = threading.Thread(
            target=run_bot,
            args=(imei, session_cookies, prefix, is_main_bot, username, author_id, status, prefix, prefix),
            daemon=True,
        )
        threads.append(thread)
        thread.start()
    for thread in threads:
        thread.join()


def clean():
    try:
        shutdown_event.set()
        stop_bot_by_id(None)
    except Exception as e:
        logger.error(f"Lỗi khi cleanup: {e}")


def check_bot_expiration(bot_item):
    het_han = bot_item.get("het_han")
    if not het_han or str(het_han).lower() == "unlimited":
        return True
    try:
        from datetime import datetime
        expiry_date = datetime.strptime(het_han, "%H:%M:%S/%d/%m/%Y")
        current_date = datetime.now()
        if current_date > expiry_date:
            bot_item["status"] = False
            username = bot_item.get("username", "Unknown")
            logger.warning(f"Bot {username} đã hết hạn ({het_han}). Tự động tắt.")
            return False
        return True
    except Exception as e:
        logger.error(f"Lỗi kiểm tra hạn sử dụng: {e}")
        return True
