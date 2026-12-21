from app.core.index import *
import os
import re
import json
import time
import base64
import shutil
import logging
import requests
logger = logging.getLogger("agent")
GEMINI_API_KEYS = [k.strip() for k in os.environ.get("GEMINI_API_KEYS", os.environ.get("GEMINI_API_KEY", "")).split(",") if k.strip()]
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
OPENAI_API_KEYS = [k.strip() for k in os.environ.get("OPENAI_API_KEYS", os.environ.get("OPENAI_API_KEY", "")).split(",") if k.strip()]
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
BACKUP_DIR = "data/agent_backup"
os.makedirs(BACKUP_DIR, exist_ok=True)
_PROTECTED_PATHS = {
    os.path.abspath(__file__),
}
_PROTECTED_DIR_NAMES = {"__pycache__", ".git"}
def _is_protected(path):
    abspath = os.path.abspath(path)
    if abspath in _PROTECTED_PATHS:
        return True
    parts = abspath.split(os.sep)
    return any(p in _PROTECTED_DIR_NAMES for p in parts)
def _backup_file(path):
    if not os.path.isfile(path):
        return None
    ts = int(time.time())
    safe_name = path.replace(os.sep, "_").lstrip("_")
    backup_path = os.path.join(BACKUP_DIR, f"{ts}_{safe_name}")
    try:
        shutil.copy2(path, backup_path)
        return backup_path
    except Exception as e:
        logger.error(f"[agent] backup lỗi cho {path}: {e}")
        return None
def _get_quote_attach(data):
    try:
        quote = getattr(data, "quote", None)
        if not quote:
            return None
        attach = getattr(quote, "attach", None)
        if attach is None and isinstance(quote, dict):
            attach = quote.get("attach")
        if isinstance(attach, str):
            try:
                return json.loads(attach)
            except Exception:
                return None
        if isinstance(attach, dict):
            return attach
    except Exception:
        pass
    return None
def _get_quote_msg_type(data):
    try:
        quote = getattr(data, "quote", None)
        if not quote:
            return ""
        mt = getattr(quote, "msgType", None)
        if mt is None and isinstance(quote, dict):
            mt = quote.get("msgType")
        return str(mt or "").lower()
    except Exception:
        return ""
def _guess_mime_from_url(url):
    url_lower = (url or "").lower()
    if url_lower.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if url_lower.endswith(".png"):
        return "image/png"
    if url_lower.endswith(".webp"):
        return "image/webp"
    if url_lower.endswith(".gif"):
        return "image/gif"
    if url_lower.endswith(".pdf"):
        return "application/pdf"
    if url_lower.endswith(".txt"):
        return "text/plain"
    return "application/octet-stream"
def _download_as_base64(url, timeout=15):
    try:
        resp = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
        if resp.status_code != 200 or not resp.content:
            return None, None
        mime = resp.headers.get("Content-Type", "").split(";")[0].strip()
        if not mime or mime == "application/octet-stream":
            mime = _guess_mime_from_url(url)
        return base64.b64encode(resp.content).decode("ascii"), mime
    except Exception as e:
        logger.error(f"[agent] download lỗi {url}: {e}")
        return None, None
def _call_gemini(prompt_text, inline_parts=None):
    valid_keys = [k for k in GEMINI_API_KEYS if k]
    if not valid_keys:
        return None, "Chưa cấu hình GEMINI_API_KEYS trong agent.py"
    parts = [{"text": prompt_text}]
    if inline_parts:
        for b64_data, mime in inline_parts:
            parts.append({"inline_data": {"mime_type": mime, "data": b64_data}})
    payload = {"contents": [{"parts": parts}]}
    last_err = None
    for key in valid_keys:
        try:
            resp = requests.post(
                GEMINI_URL,
                params={"key": key},
                json=payload,
                timeout=45,
            )
            if resp.status_code != 200:
                logger.error(f"[agent] Gemini status {resp.status_code} (key ...{key[-6:]}): {resp.text[:300]}")
                last_err = f"Gemini lỗi status {resp.status_code}"
                if resp.status_code in (400, 401, 403):
                    continue
                return None, last_err
            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                return None, "Gemini không trả về nội dung (có thể bị chặn safety filter)"
            content_parts = candidates[0].get("content", {}).get("parts", [])
            text = "".join(p.get("text", "") for p in content_parts)
            return text.strip() or None, None
        except Exception as e:
            logger.error(f"[agent] Gemini exception (key ...{key[-6:]}): {e}")
            last_err = str(e)
            continue
    return None, last_err or "Tất cả API key đều lỗi"
def _call_openai(prompt_text):
    valid_keys = [k for k in OPENAI_API_KEYS if k]
    if not valid_keys:
        return None, "Chưa cấu hình OPENAI_API_KEYS trong agent.py"
    last_err = None
    for key in valid_keys:
        try:
            resp = requests.post(
                OPENAI_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": OPENAI_MODEL,
                    "messages": [{"role": "user", "content": prompt_text}],
                },
                timeout=45,
            )
            if resp.status_code != 200:
                logger.error(f"[agent] OpenAI status {resp.status_code} (key ...{key[-6:]}): {resp.text[:300]}")
                last_err = f"OpenAI lỗi status {resp.status_code}"
                if resp.status_code in (400, 401, 403, 429):
                    continue
                return None, last_err
            data = resp.json()
            choices = data.get("choices", [])
            if not choices:
                return None, "OpenAI không trả về nội dung"
            text = choices[0].get("message", {}).get("content", "")
            return text.strip() or None, None
        except Exception as e:
            logger.error(f"[agent] OpenAI exception (key ...{key[-6:]}): {e}")
            last_err = str(e)
            continue
    return None, last_err or "Tất cả OpenAI key đều lỗi"
def _cmd_agent_delete(self, data, userId, threadId, type, path):
    path = path.strip()
    if not path:
        self.replyMessageStyle(f"Cú pháp: {self.prefix}agent delete <đường_dẫn>", data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if not os.path.isfile(path):
        self.replyMessageStyle(f"Không tìm thấy file: {path}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    if _is_protected(path):
        self.replyMessageStyle(f"File này được bảo vệ, không thể xoá: {path}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    backup_path = _backup_file(path)
    try:
        os.remove(path)
        msg = f"Đã xoá: {path}"
        if backup_path:
            msg += f"\nĐã backup tại: {backup_path}"
        self.replyMessageStyle(msg, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
    except Exception as e:
        self.replyMessageStyle(f"Lỗi xoá file: {e}", data, threadId, type, color="r", title="ERROR", userId=userId)
def _cmd_agent_edit(self, data, userId, threadId, type, path, instruction):
    path = path.strip()
    if not path or not instruction.strip():
        self.replyMessageStyle(f"Cú pháp: {self.prefix}agent edit <đường_dẫn> | <yêu_cầu_sửa>", data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if not os.path.isfile(path):
        self.replyMessageStyle(f"Không tìm thấy file: {path}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    if _is_protected(path):
        self.replyMessageStyle(f"File này được bảo vệ, không thể sửa: {path}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    try:
        with open(path, "r", encoding="utf-8") as f:
            original_content = f.read()
    except Exception as e:
        self.replyMessageStyle(f"Không đọc được file (có thể không phải text): {e}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    if len(original_content) > 60000:
        self.replyMessageStyle("File quá lớn (>60k ký tự), agent không tự sửa được file này.", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    prompt = (
        "Bạn là 1 công cụ sửa code. Dưới đây là nội dung ĐẦY ĐỦ của 1 file, "
        "và yêu cầu chỉnh sửa. Trả về DUY NHẤT nội dung file MỚI sau khi đã sửa, "
        "không giải thích, không markdown code fence, không thêm bất kỳ chữ nào khác "
        "ngoài nội dung file.\n\n"
        f"=== YÊU CẦU SỬA ===\n{instruction}\n\n"
        f"=== NỘI DUNG FILE GỐC ({path}) ===\n{original_content}"
    )
    self.replyMessage(Message(text="🤖 Đang phân tích và sửa file, chờ chút..."), data, threadId, type)
    new_content, err = _call_gemini(prompt)
    if not new_content:
        self.replyMessageStyle(f"Agent không sửa được: {err}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    new_content = re.sub(r"^```[a-zA-Z]*\n?", "", new_content)
    new_content = re.sub(r"\n?```$", "", new_content)
    backup_path = _backup_file(path)
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        msg = f"Đã sửa file: {path}\nBackup bản gốc tại: {backup_path or '(lỗi backup)'}"
        self.replyMessageStyle(msg, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
    except Exception as e:
        self.replyMessageStyle(f"Lỗi ghi file: {e}", data, threadId, type, color="r", title="ERROR", userId=userId)
def _cmd_agent_read_quote(self, threadId, type, data, userId, extra_instruction):
    attach = _get_quote_attach(data)
    qmt = _get_quote_msg_type(data)
    if not attach:
        self.replyMessageStyle("Cần reply vào 1 tin nhắn có ảnh/file để dùng lệnh này.", data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    url = attach.get("href") or attach.get("url") or attach.get("normalUrl") or attach.get("hdUrl")
    title = attach.get("title") or attach.get("fname") or ""
    if not url:
        self.replyMessageStyle("Không lấy được đường dẫn từ tin nhắn đang reply.", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    self.replyMessage(Message(text="🤖 Đang đọc và phân tích, chờ chút..."), data, threadId, type)
    b64_data, mime = _download_as_base64(url)
    if not b64_data:
        self.replyMessageStyle("Không tải được nội dung để phân tích.", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    is_image = "photo" in qmt or "image" in qmt or (mime or "").startswith("image")
    if is_image:
        prompt = extra_instruction.strip() or "Hãy mô tả chi tiết nội dung của ảnh này, càng cụ thể càng tốt."
    else:
        prompt = extra_instruction.strip() or f"Đây là nội dung file '{title}'. Hãy đọc và tóm tắt/giải thích nội dung chi tiết."
    result_text, err = _call_gemini(prompt, inline_parts=[(b64_data, mime)])
    if not result_text:
        self.replyMessageStyle(f"Lỗi phân tích: {err}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    self.replyMessage(Message(text=result_text), data, threadId, type)
def _cmd_agent_chat(self, data, userId, threadId, type, question):
    self.replyMessage(Message(text="🤖 Đang suy nghĩ..."), data, threadId, type)
    result_text, err = _call_gemini(question)
    if not result_text:
        self.replyMessageStyle(f"Lỗi: {err}", data, threadId, type, color="r", title="ERROR", userId=userId)
        return
    self.replyMessage(Message(text=result_text), data, threadId, type)
def agentCommand(self, message, data, userId, threadId, type):
    raw = (message.text or "").strip()
    prefix = getattr(self, "prefix", "") or ""
    body = raw[len(prefix):] if (prefix and raw.startswith(prefix)) else raw
    parts = body.split(None, 1)
    args_str = parts[1].strip() if len(parts) > 1 else ""
    if not args_str:
        quote = getattr(data, "quote", None)
        if quote:
            _cmd_agent_read_quote(self, threadId, type, data, userId, "")
        else:
            self.replyMessageStyle(
                f"AGENT — hướng dẫn dùng:\n"
                f"• {prefix}agent <câu hỏi> — hỏi đáp tự do (Gemini)\n"
                f"• {prefix}agent gpt <câu hỏi> — hỏi đáp bằng GPT (OpenAI)\n"
                f"• (reply ảnh/file) {prefix}agent <yêu cầu> — đọc/mô tả chi tiết\n"
                f"• {prefix}agent delete <đường_dẫn> — xoá file trong bot\n"
                f"• {prefix}agent edit <đường_dẫn> | <yêu_cầu_sửa> — sửa file bằng AI",
                data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    lower = args_str.lower()
    if lower.startswith("delete "):
        path = args_str[7:].strip()
        _cmd_agent_delete(self, data, userId, threadId, type, path)
        return
    if lower.startswith("edit "):
        rest = args_str[5:]
        if "|" not in rest:
            self.replyMessageStyle(f"Cú pháp: {prefix}agent edit <đường_dẫn> | <yêu_cầu_sửa>", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        path, instruction = rest.split("|", 1)
        _cmd_agent_edit(self, data, userId, threadId, type, path.strip(), instruction.strip())
        return
    if lower.startswith("gpt "):
        question = args_str[4:].strip()
        if not question:
            self.replyMessageStyle(f"Cú pháp: {prefix}agent gpt <câu hỏi>", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        self.replyMessage(Message(text="🤖 (GPT) Đang suy nghĩ..."), data, threadId, type)
        result_text, err = _call_openai(question)
        if not result_text:
            self.replyMessageStyle(f"Lỗi: {err}", data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        self.replyMessage(Message(text=result_text), data, threadId, type)
        return
    quote = getattr(data, "quote", None)
    if quote:
        _cmd_agent_read_quote(self, threadId, type, data, userId, args_str)
        return
    _cmd_agent_chat(self, data, userId, threadId, type, args_str)
dependencies = {
    "name": "agent",
    "permission": 0,
    "cooldown": 3,
    "description": "AI agent: hỏi đáp, đọc ảnh/file khi reply, xoá/sửa file trong bot",
    "alias": ["ai", "agent"],
    "main": agentCommand,
}