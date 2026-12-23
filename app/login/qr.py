from .index import *
from app.module.apiQr import (
    clear_last_qr,
    generate_qr_with_b64,
    get_last_qr_bytes,
    init_session,
    render_qr_ascii,
    verify_client,
    waiting_confirm,
    waiting_scan,
)

_QR_CACHE_PATH = "data/assets/cache/image/qr_code.png"
_QR_ROOT_PATH = "qr_code.png"


def check() -> bool:
    try:
        if not os.path.exists(logindb):
            return False
        data = load_json(logindb)
        if not isinstance(data, dict) or not data.get("data"):
            return False
        valid_items = [
            item for item in data["data"]
            if isinstance(item, dict)
            and item.get("imei")
            and isinstance(item.get("session_cookies"), dict)
            and item.get("session_cookies").get("zpw_sek")
            and item.get("status") is True
        ]
        return len(valid_items) > 0
    except Exception as e:
        logger.error(f"Lỗi khi kiểm tra dữ liệu đăng nhập: {e}")
        return False


def _resolve_default_prefix() -> str:
    env_p = os.environ.get("ZALO_PREFIX")
    if env_p:
        return env_p
    try:
        import importlib
        cfg = importlib.import_module("config")
        p = getattr(cfg, "PREFIX", None)
        if p:
            return str(p)
    except Exception:
        pass
    return ","


def _sleep_interruptible(seconds: float, stop_event=None) -> bool:
    end = time.time() + max(0.0, seconds)
    while time.time() < end:
        if stop_event is not None and stop_event.is_set():
            return True
        time.sleep(min(0.4, max(0.05, end - time.time())))
    return bool(stop_event is not None and stop_event.is_set())


def _cleanup_qr_files():
    clear_last_qr()
    for p in (_QR_CACHE_PATH, _QR_ROOT_PATH):
        try:
            if os.path.isfile(p):
                os.remove(p)
        except Exception:
            pass


def _save_qr_account(
    result: dict,
    owner_user_id: str = "",
    custom_prefix: str = "",
    allow_claim_unowned: bool = False,
) -> dict:
    imei = result["imei"]
    uid = str(result["uid"]) if result.get("uid") else None
    display_name = result.get("name") or None
    cookies_all = result.get("cookies")
    if isinstance(cookies_all, dict) and cookies_all.get("zpw_sek"):
        session_cookies = cookies_all
    else:
        session_cookies = result["cookie"]
    prefix = (str(custom_prefix or "").strip()[:5]) or _resolve_default_prefix()
    clean_owner = str(owner_user_id or "").strip()

    data = load_json(logindb)
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        data = {"data": []}

    existing_idx = next(
        (
            i for i, it in enumerate(data["data"])
            if isinstance(it, dict)
            and (
                (uid and str(it.get("author_id") or "") == uid)
                or (uid and isinstance(it.get("alias_uids"), list) and uid in [str(x) for x in it["alias_uids"] if x])
                or it.get("imei") == imei
            )
        ),
        None,
    )
    has_active_main = any(
        isinstance(it, dict) and it.get("is_main_bot") and it.get("status") is True
        for i, it in enumerate(data["data"])
        if i != existing_idx
    )
    alias_uids: List[str] = []
    if existing_idx is not None:
        prev = data["data"][existing_idx]
        prev_owner = str(prev.get("owner_user_id") or "").strip()
        prev_active = bool(prev.get("status") is True)
        if clean_owner and prev_owner and prev_owner != clean_owner and prev_active:
            raise PermissionError("Tài khoản Zalo này đang thuộc về người dùng khác trên hệ thống!")
        if clean_owner and not prev_owner and prev_active and not allow_claim_unowned:
            raise PermissionError("Tài khoản Zalo này đang hoạt động dưới quyền Admin trên Server!")
        keep_main = bool(prev.get("is_main_bot")) or (not has_active_main)
        keep_prefix = (str(custom_prefix or "").strip()[:5]) or prev.get("prefix") or prefix
        final_owner = clean_owner or prev_owner
        alias_uids = [str(x).strip() for x in (prev.get("alias_uids") or []) if str(x).strip()]
        prev_aid = str(prev.get("author_id") or "").strip()
        if prev_aid and uid and prev_aid != uid and prev_aid not in alias_uids:
            alias_uids.append(prev_aid)
    else:
        keep_main = not has_active_main
        keep_prefix = prefix
        final_owner = clean_owner

    entry = {
        "username": display_name,
        "author_id": uid,
        "alias_uids": alias_uids[-5:],
        "owner_user_id": final_owner,
        "imei": imei,
        "prefix": keep_prefix,
        "session_cookies": session_cookies,
        "is_main_bot": keep_main,
        "status": True,
        "het_han": None,
        "private_prefix": keep_prefix,
        "group_prefix": keep_prefix,
    }
    if existing_idx is not None:
        data["data"][existing_idx] = entry
    else:
        data["data"].append(entry)

    save_json(logindb, data)
    try:
        from app.ws.turso_store import turso_store
        turso_store.set_sync("login_json", data)
    except Exception:
        pass
    return entry


class QRLoginManager:
    """Thread-safe QR login state machine pushing events over WebSocket."""

    _ACTIVE_STATES = {"generating", "waiting_scan", "scanned", "waiting_confirm"}

    def __init__(self):
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._cancel_event: Optional[threading.Event] = None
        self._session_seq: int = 0
        self._on_state = None
        self._on_login = None
        self._state: Dict[str, Any] = {
            "status": "idle",
            "msg": "Chưa bắt đầu quét QR",
            "img": None,
            "code": None,
            "attempt": 0,
            "max_attempts": 5,
            "updated_at": int(time.time()),
            "account": None,
            "owner_user_id": "",
            "session_id": "",
        }

    def set_callbacks(self, on_state=None, on_login=None) -> None:
        with self._lock:
            if on_state is not None:
                self._on_state = on_state
            if on_login is not None:
                self._on_login = on_login

    def is_running(self) -> bool:
        with self._lock:
            return bool(self._thread and self._thread.is_alive() and self._state.get("status") in self._ACTIVE_STATES)

    def snapshot(self, include_img: bool = True) -> Dict[str, Any]:
        with self._lock:
            snap = dict(self._state)
        if not include_img:
            snap.pop("img", None)
        return snap

    def _emit(self, include_img: bool = True, expected_seq: Optional[int] = None, **updates) -> Optional[Dict[str, Any]]:
        with self._lock:
            if expected_seq is not None and expected_seq != self._session_seq:
                return None
            self._state.update(updates)
            self._state["updated_at"] = int(time.time())
            cb = self._on_state
            snap = dict(self._state)
        if not include_img:
            snap.pop("img", None)
        if callable(cb):
            try:
                cb(snap)
            except Exception as e:
                logger.warning(f"[qr_manager] on_state lỗi: {e}")
        return snap

    def start(
        self,
        max_attempts: Optional[int] = None,
        stop_event=None,
        force: bool = False,
        owner_user_id: str = "",
        session_id: str = "",
        prefix: str = "",
        allow_claim_unowned: bool = False,
    ) -> Dict[str, Any]:
        if max_attempts is None:
            try:
                max_attempts = max(1, min(20, int(os.environ.get("QR_MAX_ATTEMPTS", "2"))))
            except Exception:
                max_attempts = 2

        clean_owner = str(owner_user_id or "").strip()
        clean_sid = str(session_id or "").strip() or os.urandom(8).hex()
        clean_prefix = str(prefix or "").strip()[:5]

        with self._lock:
            is_active = bool(
                self._thread
                and self._thread.is_alive()
                and self._state.get("status") in self._ACTIVE_STATES
            )
            cur_owner = str(self._state.get("owner_user_id") or "").strip()
            if is_active and clean_owner and cur_owner and cur_owner != clean_owner:
                raise RuntimeError("Server đang có người dùng khác quét QR. Vui lòng thử lại sau ít giây!")

            if is_active and not force and (not clean_owner or cur_owner == clean_owner):
                snap = dict(self._state)
                cb = self._on_state
            else:
                if self._cancel_event is not None:
                    self._cancel_event.set()
                self._session_seq += 1
                my_seq = self._session_seq
                self._cancel_event = threading.Event()
                local_cancel = self._cancel_event
                self._state.update({
                    "status": "generating",
                    "msg": "Đang tạo mã QR...",
                    "img": None,
                    "code": None,
                    "attempt": 0,
                    "max_attempts": max_attempts,
                    "updated_at": int(time.time()),
                    "account": None,
                    "owner_user_id": clean_owner,
                    "session_id": clean_sid,
                })
                t = threading.Thread(
                    target=self._run_worker,
                    args=(max_attempts, local_cancel, stop_event, my_seq, clean_owner, clean_prefix, allow_claim_unowned),
                    name=f"qr-login-worker-{my_seq}",
                    daemon=True,
                )
                self._thread = t
                snap = dict(self._state)
                cb = self._on_state
                t.start()

        if callable(cb):
            try:
                cb(snap)
            except Exception:
                pass
        return snap

    def cancel(self) -> Dict[str, Any]:
        with self._lock:
            self._session_seq += 1
            ev = self._cancel_event
            if ev is not None:
                ev.set()
        _cleanup_qr_files()
        return self._emit(
            include_img=True,
            status="cancelled",
            msg="Đã huỷ phiên quét QR",
            img=None,
            code=None,
        )

    def _is_stopped(self, local_cancel: threading.Event, stop_event) -> bool:
        return local_cancel.is_set() or (stop_event is not None and stop_event.is_set())

    def _make_combined_stop(self, local_cancel: threading.Event, stop_event):
        if stop_event is None:
            return local_cancel

        class _CombinedEvent:
            def is_set(self):
                return local_cancel.is_set() or stop_event.is_set()

            def set(self):
                local_cancel.set()

        return _CombinedEvent()

    def _run_worker(
        self,
        max_attempts: int,
        local_cancel: threading.Event,
        stop_event,
        my_seq: int,
        owner_user_id: str = "",
        custom_prefix: str = "",
        allow_claim_unowned: bool = False,
    ) -> None:
        combined = self._make_combined_stop(local_cancel, stop_event)
        try:
            for attempt in range(1, max_attempts + 1):
                if self._is_stopped(local_cancel, stop_event):
                    return
                self._emit(
                    include_img=True,
                    expected_seq=my_seq,
                    status="generating",
                    msg=f"Đang tạo mã QR (lần {attempt}/{max_attempts})...",
                    img=None,
                    code=None,
                    attempt=attempt,
                    max_attempts=max_attempts,
                )
                try:
                    sessions = init_session()
                    sessions = verify_client(sessions)
                    code, sessions, qr_data_uri = generate_qr_with_b64(sessions)
                except Exception as e:
                    logger.error(f"[qr_manager] Lỗi tạo QR (lần {attempt}): {e}")
                    code, qr_data_uri = None, None

                if self._is_stopped(local_cancel, stop_event):
                    return

                if not code or not qr_data_uri:
                    self._emit(
                        include_img=True,
                        expected_seq=my_seq,
                        status="error",
                        msg=f"Không tạo được QR (lần {attempt}/{max_attempts}), đang thử lại...",
                        img=None,
                        code=None,
                    )
                    if attempt < max_attempts and _sleep_interruptible(5, combined):
                        return
                    continue

                self._emit(
                    include_img=True,
                    expected_seq=my_seq,
                    status="waiting_scan",
                    msg="Mở app Zalo trên điện thoại và quét mã QR này!",
                    img=qr_data_uri,
                    code=code,
                    attempt=attempt,
                )

                if os.environ.get("QR_CONSOLE_ASCII", "1") != "0":
                    try:
                        ascii_qr = render_qr_ascii(get_last_qr_bytes())
                        print("\n" + "=" * 50)
                        print(f"  QUÉT MÃ QR ĐĂNG NHẬP ZALO (lần {attempt}/{max_attempts})")
                        print("=" * 50)
                        if ascii_qr:
                            print(ascii_qr)
                        port_raw = os.environ.get("PORT", os.environ.get("WS_PORT", "8080"))
                        print(f"  • Mở trình duyệt: http://0.0.0.0:{port_raw}/")
                        print("  • QR đẩy trực tiếp qua WebSocket (siêu nhẹ)")
                        print("=" * 50 + "\n", flush=True)
                    except Exception as e:
                        logger.warning(f"[qr_manager] Không render được QR ASCII: {e}")

                scanned = waiting_scan(code, sessions, max_wait=120, stop_event=combined)
                if self._is_stopped(local_cancel, stop_event):
                    return
                if not scanned:
                    logger.warning("[qr_manager] QR đã hết hạn.")
                    if attempt < max_attempts:
                        self._emit(
                            include_img=False,
                            expected_seq=my_seq,
                            status="generating",
                            msg="QR hết hạn, đang tạo mã mới...",
                            img=None,
                            code=None,
                        )
                        if _sleep_interruptible(2, combined):
                            return
                    continue

                logger.login("Đã quét QR! Hãy bấm XÁC NHẬN ĐĂNG NHẬP trên điện thoại...")
                self._emit(
                    include_img=False,
                    expected_seq=my_seq,
                    status="waiting_confirm",
                    msg="Đã quét! Bấm XÁC NHẬN ĐĂNG NHẬP trên điện thoại...",
                )

                result = waiting_confirm(code, sessions, max_wait=60, stop_event=combined)
                if self._is_stopped(local_cancel, stop_event):
                    return
                if not result or not result.get("imei") or not (result.get("cookie") or {}).get("zpw_sek"):
                    logger.warning("[qr_manager] Chưa xác nhận kịp hoặc thiếu zpw_sek.")
                    if attempt < max_attempts:
                        self._emit(
                            include_img=True,
                            expected_seq=my_seq,
                            status="generating",
                            msg="Xác nhận thất bại, đang tạo QR mới...",
                            img=None,
                            code=None,
                        )
                        if _sleep_interruptible(2, combined):
                            return
                    continue

                try:
                    entry = _save_qr_account(
                        result,
                        owner_user_id=owner_user_id,
                        custom_prefix=custom_prefix,
                        allow_claim_unowned=allow_claim_unowned,
                    )
                except PermissionError as perm_err:
                    _cleanup_qr_files()
                    self._emit(
                        include_img=True,
                        expected_seq=my_seq,
                        status="error",
                        msg=str(perm_err),
                        img=None,
                        code=None,
                        account=None,
                    )
                    return

                _cleanup_qr_files()
                acct_public = {
                    "uid": entry.get("author_id"),
                    "alias_uids": entry.get("alias_uids") or [],
                    "imei": entry.get("imei") or "",
                    "username": entry.get("username") or "Zalo User",
                    "prefix": entry.get("prefix") or ",",
                    "owner_user_id": entry.get("owner_user_id") or "",
                }
                self._emit(
                    include_img=True,
                    expected_seq=my_seq,
                    status="confirmed",
                    msg=f"Đăng nhập thành công: {acct_public['username']} ({acct_public['uid'] or 'unknown'})",
                    img=None,
                    code=None,
                    account=acct_public,
                )
                logger.login(f"Đăng nhập QR thành công! Tài khoản: {acct_public['username']} ({acct_public['uid'] or 'unknown'})")

                cb_login = self._on_login
                if callable(cb_login):
                    try:
                        cb_login(entry)
                    except Exception as e:
                        logger.error(f"[qr_manager] on_login lỗi: {e}")
                return

            if not self._is_stopped(local_cancel, stop_event):
                _cleanup_qr_files()
                self._emit(
                    include_img=True,
                    expected_seq=my_seq,
                    status="idle",
                    msg="QR hết hạn — mở lại trang hoặc bấm 'Tạo QR mới' để quét lại.",
                    img=None,
                    code=None,
                )
        finally:
            if local_cancel.is_set() and self._state.get("status") not in ("confirmed", "idle"):
                pass


qr_manager = QRLoginManager()


def auto_qr_login(stop_event=None) -> bool:
    """Blocking helper wrapping qr_manager for legacy callers."""
    max_attempts = int(os.environ.get("QR_MAX_ATTEMPTS", "5"))
    qr_manager.start(max_attempts=max_attempts, stop_event=stop_event)
    while qr_manager.is_running():
        if stop_event is not None and stop_event.is_set():
            qr_manager.cancel()
            return False
        time.sleep(0.5)
    return qr_manager.snapshot(include_img=False).get("status") == "confirmed"


def manual_entry() -> bool:
    try:
        logger.login("Chưa có dữ liệu đăng nhập — nhập tay IMEI và Cookie để tiếp tục.")
        imei = input(">> Nhập IMEI: ").strip()
        zpw_sek_raw = input(">> Nhập Cookie \"zpw_sek\" (dán token trần hoặc cả cục JSON đều được): ").strip()
        if not imei or not zpw_sek_raw:
            logger.error("Thiếu IMEI hoặc Cookie — đã huỷ.")
            return False
        session_cookies = parse_cookie_input(zpw_sek_raw)
        if not session_cookies.get("zpw_sek"):
            logger.error("Không đọc được zpw_sek hợp lệ từ dữ liệu vừa nhập — đã huỷ.")
            return False
        prefix = input(">> Prefix lệnh (Enter = giữ ','): ").strip() or ","
        data = load_json(logindb)
        if not isinstance(data, dict) or "data" not in data:
            data = {"data": []}
        entry = {
            "username": None,
            "author_id": None,
            "imei": imei,
            "prefix": prefix,
            "session_cookies": session_cookies,
            "is_main_bot": len(data["data"]) == 0,
            "status": True,
            "het_han": None,
            "private_prefix": prefix,
            "group_prefix": prefix,
        }
        existing_idx = next((i for i, it in enumerate(data["data"]) if it.get("imei") == imei), None)
        if existing_idx is not None:
            data["data"][existing_idx] = entry
        else:
            data["data"].append(entry)
        save_json(logindb, data)
        logger.login("Đã lưu thông tin đăng nhập vào config")
        return True
    except Exception as e:
        logger.error(f"Lỗi khi nhập tay IMEI/Cookie: {e}")
        return False
