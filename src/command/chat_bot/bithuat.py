from app.core.index import *
import json
import time
import threading
from concurrent.futures import ThreadPoolExecutor
import re
BTH_WORKERS = 30
BTH_MAX_COUNT = 5000
is_bithuat_running = False
_bth_lock = threading.Lock()
def stop_bithuat():
    global is_bithuat_running
    is_bithuat_running = False
def _send_undo_delete_loop(self, abort_event, origin_msg_id, owner_id, cli_msg_id, threadId, thread_type):
    can_delete = thread_type == ThreadType.GROUP and hasattr(self, "deleteMessage")
    can_undo   = hasattr(self, "undoMessage")
    if not can_delete and not can_undo:
        return
    while not abort_event.is_set():
        if can_delete:
            try:
                self.deleteMessage(origin_msg_id, owner_id, cli_msg_id, threadId)
            except Exception as e:
                print(f"[BTH DELETE] {e}")
        if can_undo:
            try:
                self.undoMessage(origin_msg_id, cli_msg_id, threadId, thread_type)
            except Exception as e:
                print(f"[BTH UNDO] {e}")
        abort_event.wait(0.3)
def _run_parallel_with_abort(send_fn, delete_undo_fn):
    abort_event = threading.Event()
    def _send_wrapper():
        try:
            send_fn(abort_event)
        finally:
            abort_event.set()
    def _delete_undo_wrapper():
        delete_undo_fn(abort_event)
    t1 = threading.Thread(target=_send_wrapper,      daemon=True)
    t2 = threading.Thread(target=_delete_undo_wrapper, daemon=True)
    t1.start()
    t2.start()
    t1.join()
    abort_event.set()
    t2.join(timeout=2)
def _send_red_bold(self, text, threadId, thread_type, userId=None, data=None):
    t = text or ""
    if "Hướng dẫn" in t or "Cách Dùng" in t or "Cú pháp" in t:
        color, title = "yl", "WARNING"
    elif t.lstrip().startswith("✅") or "Hoàn tất" in t:
        color, title = "gr", "SUCCESS"
    else:
        color, title = "r", "ERROR"
    try:
        if data is not None and hasattr(self, "replyMessageStyle"):
            return self.replyMessageStyle(t, data, threadId, thread_type, color=color, title=title, userId=userId)
        if hasattr(self, "sendMessageStyle"):
            return self.sendMessageStyle(t, threadId, thread_type, color=color, title=title, userId=userId)
    except Exception:
        pass
    try:
        style = MultiMsgStyle([
            MessageStyle(offset=0, length=len(t), style="bold", auto_format=False),
            MessageStyle(offset=0, length=len(t), style="color", color="db342e", auto_format=False),
            MessageStyle(offset=0, length=len(t), style="font", size="14", auto_format=False),
        ])
        msg = Message(text=t, style=style)
        if hasattr(self, "sendMessage"):
            self.sendMessage(msg, threadId, thread_type)
        elif hasattr(self, "send"):
            self.send(msg, threadId, thread_type)
        else:
            self.replyMessage(msg, None, threadId, thread_type)
    except Exception:
        pass
def BithuatCommand(self, message, data, userId, threadId, thread_type):
    global is_bithuat_running
    raw = (getattr(message, "text", None) or str(message) or "").strip()
    prefix = getattr(self, "prefix", "") or ""
    if prefix and raw.startswith(prefix):
        body = raw[len(prefix):].strip()
    else:
        body = raw
    body = re.sub(r"\s*\|\s*", "|", body)
    parts = body.split(None, 1)
    cmd = parts[0].lower() if parts else ""
    if cmd not in ("bithuat", "bth"):
        return
    if len(parts) < 2 or not parts[1].strip():
        help_text = (
            "Hướng dẫn dùng lệnh bí thuật:\n"
            f"Cú pháp: {prefix}bth <nội_dung>|<số lần>|<delay>|<tag>"
        )
        _send_red_bold(self, help_text, threadId, thread_type, userId, data)
        return
    action = parts[1].strip()
    if action.lower() == "stop":
        if is_bithuat_running:
            stop_bithuat()
            try:
                self.replyMessageStyle("✅ Đã dừng Bí Thuật.", data, threadId, thread_type, color="g")
            except Exception:
                pass
        return
    args = [a.strip() for a in action.split("|")]
    if args and re.fullmatch(r"[-_!！.。\s@]*", args[0] or ""):
        args[0] = ""
    while len(args) < 3:
        args.append("")
    text = args[0]
    try:
        count = int(float(args[1])) if args[1] else 0
    except Exception:
        return
    try:
        d = float(args[2]) if args[2] else 0
        delay_ms = int(d)
    except Exception:
        delay_ms = 0
    mode_raw = "|".join(args[3:]).lower() if len(args) > 3 else ""
    is_tag = any(x in mode_raw for x in ("@", "tag", "1", "all"))
    if count <= 0:
        return
    count = min(count, BTH_MAX_COUNT)
    if is_tag:
        final_text = f"@All {text}".strip() if text else "@All"
    else:
        final_text = text if text else "‎"
    origin_msg_id  = getattr(data, "msgId",    None) or getattr(data, "globalMsgId", None)
    origin_cli_id  = getattr(data, "cliMsgId", None)
    origin_owner   = userId
    is_bithuat_running = True
    def task_send(abort_event):
        global is_bithuat_running
        state = {"sent": 1, "fail": 0, "idx": 0}
        def task_ok():
            with _bth_lock:
                return is_bithuat_running and not abort_event.is_set() and state["fail"] < 5
        try:
            seed = self.sendMessage(Message(text=final_text), threadId, thread_type)
            seed_msg_id = None
            for src in (seed, getattr(seed, "data", None)):
                if src is None:
                    continue
                for key in ("msgId", "cliMsgId", "id"):
                    val = src.get(key) if isinstance(src, dict) else getattr(src, key, None)
                    if val:
                        seed_msg_id = val
                        break
                if seed_msg_id:
                    break
            if not seed_msg_id:
                _send_red_bold(self, "[BTH] Gửi tin gốc thất bại, đã dừng.", threadId, thread_type, userId, data)
                return
            if delay_ms > 0:
                time.sleep(delay_ms / 1000.0)
            remaining = count - 1
            def _fw_once(_):
                if not task_ok():
                    return False
                if delay_ms > 0:
                    time.sleep(delay_ms / 1000.0)
                if not task_ok():
                    return False
                try:
                    self.sendMessageForward(Message(text=final_text), threadId, thread_type)
                    with _bth_lock:
                        state["sent"] += 1
                        state["fail"] = 0
                    return True
                except Exception as e:
                    print(f"[BTH] Forward lỗi: {e}")
                    with _bth_lock:
                        state["fail"] += 1
                    return False
            if remaining > 0 and task_ok():
                workers = min(remaining, BTH_WORKERS)
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    list(ex.map(_fw_once, range(remaining)))
            try:
                self.replyMessageStyle(
                    f"✅ [BTH] Hoàn tất: đã gửi {state['sent']}/{count} tin.",
                    data, threadId, thread_type, color="g",
                )
            except Exception:
                _send_red_bold(self, f"[BTH] Hoàn tất: đã gửi {state['sent']}/{count} tin.", threadId, thread_type, userId, data)
        except Exception as e:
            _send_red_bold(self, f"[BTH] Lỗi: {e}", threadId, thread_type, userId, data)
        finally:
            is_bithuat_running = False
    def task_delete_undo(abort_event):
        if origin_msg_id and origin_cli_id:
            _send_undo_delete_loop(
                self, abort_event,
                origin_msg_id, origin_owner, origin_cli_id,
                threadId, thread_type,
            )
    def run():
        _run_parallel_with_abort(task_send, task_delete_undo)
    threading.Thread(target=run, daemon=True).start()
dependencies = {
    "name": "bithuat",
    "permission": 4,
    "cooldown": 0,
    "description": "bth nội dung|số lần|delay|tag (spam ẩn forward song song)",
    "alias": ["bth"],
    "main": BithuatCommand,
}