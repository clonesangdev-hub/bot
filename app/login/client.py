from .data import *
from .qr import *
from .config_sync import sync_config_into_logindb
import signal


def _register_signal_handlers():
    def _handle_sig(signum, frame):
        logger.info(f"Nhận tín hiệu dừng ({signum}), đang tắt bot an toàn...")
        shutdown_event.set()
    for sig_name in ("SIGTERM", "SIGINT"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _handle_sig)
            except Exception:
                pass


def _load_valid_items():
    if not os.path.isfile(logindb):
        return {"data": []}, []
    raw = load_json(logindb)
    if not isinstance(raw, dict) or not isinstance(raw.get("data"), list):
        return {"data": []}, []
    items = [
        it for it in raw["data"]
        if isinstance(it, dict)
        and it.get("imei")
        and isinstance(it.get("session_cookies"), dict)
        and it["session_cookies"].get("zpw_sek")
        and it.get("status") is True
        and check_bot_expiration(it)
    ]
    return raw, items


def main():
    _register_signal_handlers()
    ws_hub = None
    ws_store = None
    try:
        from app.ws import ws_hub as _ws_hub, ws_store as _ws_store
        from app.ws.turso_store import turso_store as _turso_store
        ws_hub = _ws_hub
        ws_store = _ws_store

        # 0. Restore persistent session/settings from Turso (isolated zbot_kv table) BEFORE gateway/bots start.
        try:
            _t_res = _turso_store.restore_all_to_disk()
            if _t_res.get("enabled"):
                logger.info(
                    f"[Turso] Đã đồng bộ bảng zbot_kv: khôi phục {_t_res.get('restored', 0)} mục, seed {_t_res.get('seeded', 0)} mục"
                )
        except Exception as _te:
            logger.warning(f"[Turso] Lỗi khôi phục khi khởi động: {_te}")

        # 1. Start unified WebSocket gateway FIRST so Render /health & /ws are immediately live.
        port = ws_hub.start(host="0.0.0.0")
        logger.info(f"[WS-Gateway] Đã mở tại http://0.0.0.0:{port}/ (ws: /ws | health: /health)")

        # 2. Wire QR login manager -> WebSocket push + hot-start bot.
        def _on_qr_state(snap: dict):
            ws_hub.publish("qr", snap)
            st = snap.get("status")
            if st in ("generating", "waiting_scan", "waiting_confirm", "confirmed", "cancelled", "error"):
                item = ws_store.record(direction="ev", kind=f"qr.{st}", text=snap.get("msg", ""))
                ws_hub.publish("event", item)

        def _on_qr_login(entry: dict):
            def _boot_new():
                ok, msg = start_bot_item(entry)
                if ok:
                    logger.login(f"[WS] Đã khởi động bot ngay sau khi quét QR: {msg}")
                else:
                    logger.error(f"[WS] Khởi động bot sau QR thất bại: {msg}")
                ws_hub.publish("status", ws_hub.build_status())
            threading.Thread(target=_boot_new, name="qr-hot-start", daemon=True).start()

        qr_manager.set_callbacks(on_state=_on_qr_state, on_login=_on_qr_login)

        def _on_expired(username, err_msg):
            ws_hub.add_log("warn", f"Cookie hết hạn ({username}): {err_msg}")
            ws_hub.publish("status", ws_hub.build_status())
            if os.environ.get("AUTO_QR_ON_EXPIRE", "1") != "0" and not shutdown_event.is_set():
                qr_manager.start(stop_event=shutdown_event)

        set_expired_callback(_on_expired)

        # 3. Sync optional env/config (zero cookies by default).
        sync_config_into_logindb()

        force_qr = ("--qr" in sys.argv) or (os.environ.get("FORCE_QR_LOGIN") == "1")
        qr_on_demand = bool(os.environ.get("QR_ON_DEMAND") == "1" or os.environ.get("RENDER"))
        data, valid_items = _load_valid_items()
        save_config(data)

        if force_qr or not valid_items:
            if force_qr:
                logger.login("Chế độ --qr: tạo mã QR mới đẩy qua WebSocket...")
                qr_manager.start(stop_event=shutdown_event)
            elif qr_on_demand:
                logger.login("Chưa có cookie — chế độ QR_ON_DEMAND (0 request thừa). Mở URL Render để tự tạo QR!")
            else:
                logger.login("Chưa có cookie — sẵn sàng đăng nhập QR qua WebSocket!")
                qr_manager.start(stop_event=shutdown_event)
        else:
            start_threads(valid_items)
            ws_hub.publish("status", ws_hub.build_status())
            if (
                not has_started_listeners()
                and has_expired_login()
                and os.environ.get("AUTO_QR_ON_EXPIRE", "1") != "0"
                and not shutdown_event.is_set()
            ):
                if qr_on_demand:
                    logger.warning("Cookie cũ hết hạn — mở URL Render hoặc bấm 'Tạo QR mới' để đăng nhập lại (0 request thừa).")
                else:
                    logger.warning("Cookie cũ hết hạn — tự động tạo mã QR mới qua WebSocket...")
                    qr_manager.start(stop_event=shutdown_event)

        # 4. Stay alive indefinitely on Render/hosting + self-heal dead listeners.
        last_sup_check = time.time()
        while not shutdown_event.is_set():
            time.sleep(1)
            now = time.time()
            if (now - last_sup_check) >= 30:
                last_sup_check = now
                try:
                    if (
                        not has_expired_login()
                        and not is_manually_stopped()
                        and not qr_manager.is_running()
                    ):
                        _, valid_now = _load_valid_items()
                        if not valid_now and _turso_store.is_enabled():
                            try:
                                _t_retry = _turso_store.restore_all_to_disk()
                                if _t_retry.get("restored", 0) > 0:
                                    logger.info(f"[supervisor][Turso] Đã thử khôi phục lại {_t_retry['restored']} mục từ zbot_kv.")
                                    _, valid_now = _load_valid_items()
                            except Exception as _tre:
                                logger.warning(f"[supervisor][Turso] retry restore lỗi: {_tre}")
                        alive_uids = get_alive_uids()
                        missing = [
                            it for it in valid_now
                            if str(it.get("author_id") or "") not in alive_uids
                            and str(it.get("imei") or "") not in alive_uids
                            and not is_uid_stopped(it.get("author_id"), it.get("imei"))
                        ]
                        if missing:
                            logger.warning(f"[supervisor] Phát hiện {len(missing)} tài khoản đã dừng — tự động kết nối lại sau 15s...")
                            for _ in range(15):
                                if shutdown_event.is_set() or is_manually_stopped():
                                    break
                                time.sleep(1)
                            if not shutdown_event.is_set() and not is_manually_stopped():
                                alive_after = get_alive_uids()
                                restarted = 0
                                for it in missing:
                                    aid = str(it.get("author_id") or "")
                                    imei = str(it.get("imei") or "")
                                    if aid in alive_after or imei in alive_after or is_uid_stopped(aid, imei):
                                        continue
                                    ok, msg = start_bot_item(it)
                                    if ok:
                                        restarted += 1
                                    else:
                                        logger.warning(f"[supervisor] Restart {aid or imei[:8]} lỗi: {msg}")
                                if restarted:
                                    ws_hub.publish("status", ws_hub.build_status(), force=True)
                except Exception as sup_err:
                    logger.warning(f"[supervisor] lỗi: {sup_err}")
    except KeyboardInterrupt:
        logger.info("Đang dừng bot...")
    except Exception as e:
        logger.error(f"Lỗi trong quá trình khởi động: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            qr_manager.cancel()
        except Exception:
            pass
        clean()
        try:
            if ws_store is not None:
                ws_store.flush(force=True)
        except Exception:
            pass
        try:
            from app.ws.turso_store import turso_store as _turso_store
            _turso_store.flush()
        except Exception:
            pass
        try:
            from src.services.data.chatCounter import flush_all as _flush_cc
            _flush_cc()
        except Exception:
            pass
        try:
            if ws_hub is not None:
                ws_hub.stop()
        except Exception:
            pass


if __name__ == "__main__":
    import atexit
    atexit.register(clean)
    main()
