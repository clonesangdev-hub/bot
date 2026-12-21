import subprocess
import io
import contextlib
from api.util.Enum import PermissionLevel
MAX_CHUNK = 1400
TIMEOUT_SHELL = 30
TIMEOUT_PY = 15
def _run_shell(cmd, timeout=TIMEOUT_SHELL):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        out = (r.stdout or "") + (r.stderr or "")
        if not out.strip():
            out = f"(khong co output, exit code {r.returncode})"
        return out
    except subprocess.TimeoutExpired:
        return f"Lenh chay qua {timeout}s, da bi huy (timeout)"
    except Exception as e:
        return f"Loi chay lenh: {e}"
def _run_python(code, timeout=TIMEOUT_PY):
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(code, {"__name__": "__hook__"})
        out = buf.getvalue()
        if not out.strip():
            out = "(khong co output)"
        return out
    except Exception as e:
        return buf.getvalue() + f"\nLoi: {e}"
def _split_chunks(text, size=MAX_CHUNK):
    lines = text.split("\n")
    chunks = []
    cur = ""
    for ln in lines:
        while len(ln) > size:
            if cur:
                chunks.append(cur)
                cur = ""
            chunks.append(ln[:size])
            ln = ln[size:]
        if len(cur) + len(ln) + 1 > size:
            chunks.append(cur)
            cur = ln
        else:
            cur = cur + "\n" + ln if cur else ln
    if cur:
        chunks.append(cur)
    if not chunks:
        chunks = [""]
    return chunks
def HookCommand(self, message, data, userId, threadId, type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split()
    if len(parts) < 2:
        self.replyMessageStyle(
            "Cu phap: .hook <lenh>\n"
            "VD: .hook :sys who\n"
            "VD: .hook :py print(1+1)\n"
            "Khong ghi :sys/:py se mac dinh chay nhu lenh shell.",
            data, threadId, type, color="yl", title="HOOK", userId=userId
        )
        return
    arg = raw.split(maxsplit=1)[1].strip()
    if arg.startswith(":sys "):
        output = _run_shell(arg[5:].strip())
    elif arg.startswith(":sys"):
        output = _run_shell(arg[4:].strip())
    elif arg.startswith(":py "):
        output = _run_python(arg[4:].strip())
    elif arg.startswith(":py"):
        output = _run_python(arg[3:].strip())
    else:
        output = _run_shell(arg)
    chunks = _split_chunks(output)
    total = len(chunks)
    for i, chunk in enumerate(chunks, start=1):
        title = "WARNING" if total == 1 else f"WARNING (Phan {i}/{total})"
        try:
            self.replyMessageStyle(chunk, data, threadId, type, color="yl", title=title, userId=userId)
        except Exception as e:
            print(f"[hook] gui phan {i}/{total} loi: {e}")
dependencies = {
    "name": "hook",
    "permission": PermissionLevel.HIGH_ADMIN.value,
    "cooldown": 5,
    "description": "Chay lenh he thong/python truc tiep tu chat (chi Super Admin tro len)",
    "main": HookCommand,
}