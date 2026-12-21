import os
import time
import threading
import asyncio
import requests
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from api.util.Enum import PermissionLevel
from api.util.msg import Message
from app.module.commandLoader import removeMention
try:
    import yt_dlp
    _YTDLP_OK = True
except Exception as _e:
    _YTDLP_OK = False
    _YTDLP_ERR = str(_e)
DEFAULT_LIMIT = 10
PENDING_TTL = 60
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TMP_DIR = os.path.join(BASE_DIR, "google_tmp")
_PENDING = {}
def _clear_tmp_dir():
    try:
        if not os.path.isdir(TMP_DIR):
            return
        for fn in os.listdir(TMP_DIR):
            try:
                os.remove(os.path.join(TMP_DIR, fn))
            except OSError:
                pass
    except Exception:
        pass
def _try_delete_sent_message(self, sent, thread_id, thread_type):
    if sent is None:
        return
    msg_id = None
    cli_msg_id = None
    for key in ("msgId", "msgID", "msg_id", "messageId"):
        try:
            v = sent.get(key) if isinstance(sent, dict) else getattr(sent, key, None)
        except Exception:
            v = None
        if v:
            msg_id = v
            break
    for key in ("cliMsgId", "cliMsgID", "cli_msg_id", "clientMsgId"):
        try:
            v = sent.get(key) if isinstance(sent, dict) else getattr(sent, key, None)
        except Exception:
            v = None
        if v:
            cli_msg_id = v
            break
    if not msg_id:
        return
    for attempt in (
        lambda: self.deleteMessage(msg_id, cli_msg_id, thread_id, thread_type),
        lambda: self.recallMessage(msg_id, cli_msg_id, thread_id, thread_type),
        lambda: self.undoMessage(msg_id, cli_msg_id, thread_id, thread_type),
        lambda: self.deleteGroupMsg(msg_id, getattr(self, "uid", None), cli_msg_id, thread_id),
    ):
        try:
            attempt()
            return
        except Exception:
            continue
def _start_pending_timeout(self, key, entry):
    def _run():
        time.sleep(PENDING_TTL)
        cur = _PENDING.get(key)
        if cur is not entry:
            return
        _PENDING.pop(key, None)
        try:
            _try_delete_sent_message(self, entry.get("sent"), entry.get("thread_id"), entry.get("type"))
        except Exception:
            pass
    threading.Thread(target=_run, daemon=True).start()
_FONT_BOLD_CANDIDATES = [
    "assets/fonts/BeVietnamPro-Bold.ttf", "data/assets/fonts/BeVietnamPro-Bold.ttf",
    "fonts/BeVietnamPro-Bold.ttf", "fonts/Montserrat-Bold.ttf", "fonts/Roboto-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
_FONT_REGULAR_CANDIDATES = [
    "assets/fonts/BeVietnamPro-Regular.ttf", "data/assets/fonts/BeVietnamPro-Medium.ttf",
    "fonts/BeVietnamPro-Regular.ttf", "fonts/Montserrat-Regular.ttf", "fonts/Roboto-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
_FONT_SCAN_DIRS = ["/system/fonts/", "/usr/share/fonts/", "/data/data/com.termux/files/usr/share/fonts/"]
_font_cache = {}
_system_font_cache = {}
def _scan_system_font(bold=True):
    if bold in _system_font_cache:
        return _system_font_cache[bold]
    found = None
    for base in _FONT_SCAN_DIRS:
        if not os.path.isdir(base):
            continue
        fallback = None
        for root, _dirs, files in os.walk(base):
            for fn in files:
                if not fn.lower().endswith((".ttf", ".otf")):
                    continue
                full = os.path.join(root, fn)
                if bold and "bold" in fn.lower():
                    found = full
                    break
                fallback = fallback or full
            if found:
                break
        found = found or fallback
        if found:
            break
    _system_font_cache[bold] = found
    return found
def get_font(size, bold=False):
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    for p in (_FONT_BOLD_CANDIDATES if bold else _FONT_REGULAR_CANDIDATES):
        try:
            if os.path.exists(p):
                f = ImageFont.truetype(p, size)
                _font_cache[key] = f
                return f
        except Exception:
            continue
    sys_path = _scan_system_font(bold=bold)
    if sys_path:
        try:
            f = ImageFont.truetype(sys_path, size)
            _font_cache[key] = f
            return f
        except Exception:
            pass
    f = ImageFont.load_default()
    _font_cache[key] = f
    return f
def _tc(draw, cx, y, text, font, fill):
    w = draw.textlength(text, font=font)
    draw.text((cx - w / 2, y), text, font=font, fill=fill)
def _fit_text(draw, text, max_width, font):
    if draw.textlength(text, font=font) <= max_width:
        return text
    while text and draw.textlength(text + "…", font=font) > max_width:
        text = text[:-1]
    return (text.rstrip() + "…") if text else "…"
def _fmt_duration(sec):
    if not sec:
        return "?"
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
def _search_videos(keyword, limit=DEFAULT_LIMIT):
    ydl_opts = {
        "quiet": True, "no_warnings": True, "extract_flat": "in_playlist",
        "skip_download": True, "socket_timeout": 15,
    }
    query = f"ytsearch{limit}:{keyword}"
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(query, download=False)
    entries = (info or {}).get("entries", []) or []
    results = []
    for e in entries[:limit]:
        vid = e.get("id")
        title = (e.get("title") or "(không có tiêu đề)").strip()
        uploader = e.get("uploader") or e.get("channel") or "?"
        duration = e.get("duration")
        url = e.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else None)
        results.append({
            "id": vid, "title": title, "uploader": uploader,
            "duration": duration, "url": url,
        })
    return results
def _strip_ansi(text):
    import re as _re
    return _re.sub(r"\x1b\[[0-9;]*m", "", str(text))
_IMPERSONATE_OK = None
def _has_impersonate_support():
    global _IMPERSONATE_OK
    if _IMPERSONATE_OK is None:
        try:
            import curl_cffi
            _IMPERSONATE_OK = True
        except Exception:
            _IMPERSONATE_OK = False
    return _IMPERSONATE_OK
def _search_site_recent_videos(site_url, limit=10):
    base_opts = {
        "quiet": True, "no_warnings": True, "extract_flat": "in_playlist",
        "skip_download": True, "socket_timeout": 15, "playlistend": limit,
    }
    def _run(opts):
        with yt_dlp.YoutubeDL(opts) as ydl:
            return ydl.extract_info(site_url, download=False)
    try:
        info = _run(base_opts)
    except Exception as e:
        err = _strip_ansi(e)
        is_cf_block = "403" in err or "Cloudflare" in err or "impersonat" in err.lower()
        if is_cf_block and _has_impersonate_support():
            impersonate_opts = dict(base_opts)
            impersonate_opts["extractor_args"] = {"generic": {"impersonate": [""]}}
            info = _run(impersonate_opts)
        elif is_cf_block and not _has_impersonate_support():
            raise RuntimeError(
                "Trang này chặn bot bằng Cloudflare. Cần cài thêm thư viện hỗ trợ "
                "giả trình duyệt thật: pip install curl_cffi --break-system-packages"
            )
        else:
            raise RuntimeError(err)
    entries = (info or {}).get("entries")
    if entries is None:
        entries = [info] if info else []
    results = []
    for e in entries[:limit]:
        if not e:
            continue
        vid = e.get("id")
        title = (e.get("title") or "(không có tiêu đề)").strip()
        uploader = e.get("uploader") or e.get("channel") or "?"
        duration = e.get("duration")
        url = e.get("url") or e.get("webpage_url") or (f"https://www.youtube.com/watch?v={vid}" if vid else None)
        if not url:
            continue
        results.append({"id": vid, "title": title, "uploader": uploader, "duration": duration, "url": url})
    return results
def _fetch_thumbnail(video_id, w, h):
    try:
        url = f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg"
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("RGB")
    except Exception:
        img = Image.new("RGB", (w, h), (40, 40, 48))
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((max(1, int(sw * scale)), max(1, int(sh * scale))), Image.LANCZOS)
    sw, sh = img.size
    left, top = (sw - w) // 2, (sh - h) // 2
    return img.crop((left, top, left + w, top + h))
def render_search_board(keyword, results, out_path):
    W = 1080
    pad = 24
    gap = 18
    cols = 3
    card_w = (W - 2 * pad - gap * (cols - 1)) // cols
    thumb_h = int(card_w * 9 / 16)
    text_h = 78
    card_h = thumb_h + text_h
    head_h = 104
    foot_h = 64
    rows = (len(results) + cols - 1) // cols
    H = head_h + rows * card_h + (rows - 1) * gap + foot_h
    img = Image.new("RGB", (W, H), (15, 15, 20))
    draw = ImageDraw.Draw(img)
    title_font = get_font(30, bold=True)
    sub_font = get_font(17, bold=False)
    draw.text((pad, 24), "🔎 KẾT QUẢ TÌM KIẾM", font=title_font, fill=(255, 255, 255))
    kw_text = _fit_text(draw, f'"{keyword}"  ·  {len(results)} video', W - 2 * pad, sub_font)
    draw.text((pad, 62), kw_text, font=sub_font, fill=(160, 160, 175))
    draw.line([(pad, head_h - 8), (W - pad, head_h - 8)], fill=(50, 50, 60), width=2)
    num_font = get_font(22, bold=True)
    title_font2 = get_font(17, bold=True)
    meta_font = get_font(14, bold=False)
    for i, r in enumerate(results):
        col = i % cols
        row = i // cols
        cx0 = pad + col * (card_w + gap)
        cy0 = head_h + row * (card_h + gap)
        draw.rounded_rectangle([cx0, cy0, cx0 + card_w, cy0 + card_h], radius=14, fill=(26, 26, 34))
        thumb = _fetch_thumbnail(r.get("id"), card_w, thumb_h)
        mask = Image.new("L", (card_w, thumb_h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, card_w, thumb_h + 20], radius=14, fill=255)
        img.paste(thumb, (cx0, cy0), mask)
        nb_r = 18
        nb_cx, nb_cy = cx0 + 22, cy0 + 22
        draw.ellipse([nb_cx - nb_r, nb_cy - nb_r, nb_cx + nb_r, nb_cy + nb_r], fill=(0, 0, 0, 180))
        _tc(draw, nb_cx, nb_cy - 13, str(i + 1), num_font, (255, 205, 80))
        dur_text = _fmt_duration(r.get("duration"))
        dw = draw.textlength(dur_text, font=meta_font)
        dur_box = [cx0 + card_w - dw - 16, cy0 + thumb_h - 26, cx0 + card_w - 6, cy0 + thumb_h - 6]
        draw.rounded_rectangle(dur_box, radius=5, fill=(0, 0, 0, 180))
        draw.text((dur_box[0] + 5, dur_box[1] + 2), dur_text, font=meta_font, fill=(255, 255, 255))
        tx, ty = cx0 + 12, cy0 + thumb_h + 8
        max_w = card_w - 24
        words = (r.get("title") or "").split()
        line1, line2, cur = "", "", ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=title_font2) <= max_w:
                cur = trial
            else:
                if not line1:
                    line1, cur = cur, w
                else:
                    line2 = _fit_text(draw, (cur + " " + w).strip(), max_w, title_font2)
                    cur = ""
                    break
        if not line1:
            line1 = cur
        elif not line2:
            line2 = cur
        draw.text((tx, ty), line1, font=title_font2, fill=(240, 240, 245))
        if line2:
            draw.text((tx, ty + 22), line2, font=title_font2, fill=(240, 240, 245))
        chan_txt = _fit_text(draw, f"📺 {r.get('uploader', '?')}", max_w, meta_font)
        draw.text((tx, ty + 48), chan_txt, font=meta_font, fill=(150, 150, 165))
    foot_font = get_font(17, bold=True)
    draw.line([(pad, H - foot_h + 10), (W - pad, H - foot_h + 10)], fill=(50, 50, 60), width=2)
    draw.text((pad, H - foot_h + 24), "💬 Gõ trơn 1 số (vd: 3) để tải video đó", font=foot_font, fill=(120, 200, 255))
    img.save(out_path, "JPEG", quality=90)
    return out_path
def _compress_video_if_needed(path, max_bytes=20 * 1024 * 1024):
    try:
        size = os.path.getsize(path)
    except OSError:
        return path
    if size <= max_bytes:
        return path
    tmp = path + ".cmp.mp4"
    try:
        import subprocess
        cmd = [
            "ffmpeg", "-y", "-i", path,
            "-vf", "scale='min(854,iw)':-2",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
            "-c:a", "aac", "-b:a", "96k",
            "-movflags", "+faststart",
            "-max_muxing_queue_size", "9999",
            tmp,
        ]
        proc = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180
        )
        if proc.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            try:
                os.remove(path)
            except OSError:
                pass
            os.replace(tmp, path)
    except Exception:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
    return path
def _download_video_file(url, out_path):
    cookie_path = os.path.join(BASE_DIR, "cookies.txt")
    has_cookies = os.path.exists(cookie_path)
    FORMAT_CANDIDATES = [
        "18/best[height<=360][ext=mp4]/best[height<=360]/worst",
        "best[height<=480][ext=mp4]/best[height<=480]/18/worst",
        "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=480]+bestaudio/best[height<=480]",
        "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]/best",
        "best/worst",
    ]
    CLIENTS = ["android", "ios", "android_vr", "tv_embedded", "web", None]
    last_err = ""
    for fmt in FORMAT_CANDIDATES:
        for client in CLIENTS:
            opts = {
                "quiet": True,
                "no_warnings": True,
                "outtmpl": out_path,
                "merge_output_format": "mp4",
                "socket_timeout": 30,
                "max_filesize": 50 * 1024 * 1024,
                "retries": 3,
                "fragment_retries": 3,
                "workaround_incompatible_formats": True,
                "youtube_include_dash_manifest": True,
                "format": fmt,
                "logger": type("QuietLogger", (), {
                    "debug": staticmethod(lambda *a, **k: None),
                    "warning": staticmethod(lambda *a, **k: None),
                    "error": staticmethod(lambda *a, **k: None),
                })(),
            }
            if has_cookies:
                opts["cookiefile"] = cookie_path
            if client:
                opts["extractor_args"] = {"youtube": {"player_client": [client]}}
            try:
                if os.path.exists(out_path):
                    os.remove(out_path)
                for suf in (".part", ".ytdl", ".f1.mp4", ".f2.m4a", ".f3.mp4"):
                    p = out_path + suf if not suf.startswith(".f") else out_path.replace(".mp4", suf)
                    try:
                        if os.path.exists(p):
                            os.remove(p)
                    except OSError:
                        pass
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([url])
                final = out_path
                if not (os.path.exists(final) and os.path.getsize(final) > 0):
                    base = os.path.dirname(out_path)
                    candidates = [
                        os.path.join(base, fn)
                        for fn in os.listdir(base)
                        if fn.endswith((".mp4", ".mkv", ".webm", ".m4a"))
                    ]
                    candidates = [p for p in candidates if os.path.getsize(p) > 0]
                    if candidates:
                        final = max(candidates, key=os.path.getmtime)
                        if final != out_path:
                            try:
                                os.replace(final, out_path)
                                final = out_path
                            except OSError:
                                pass
                if os.path.exists(final) and os.path.getsize(final) > 0:
                    _compress_video_if_needed(final)
                    if os.path.exists(final) and os.path.getsize(final) > 0:
                        if final != out_path:
                            try:
                                os.replace(final, out_path)
                            except OSError:
                                return final
                        return out_path
            except Exception as e:
                last_err = str(e)
                if "Requested format is not available" in last_err or "format is not available" in last_err.lower():
                    break
                continue
    raise RuntimeError(f"Tải thất bại. Lỗi cuối: {_strip_ansi(last_err)}")
def _search_web(keyword, limit=10):
    import re as _re
    from html import unescape as _unescape
    results = []
    try:
        resp = requests.post(
            "https://html.duckduckgo.com/html/",
            data={"q": keyword},
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"},
            timeout=10,
        )
        if resp.status_code == 200:
            blocks = _re.findall(
                r'<a rel="nofollow" class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?'
                r'<a class="result__snippet"[^>]*>(.*?)</a>',
                resp.text, _re.S,
            )
            for url, title_html, snippet_html in blocks[:limit]:
                title = _unescape(_re.sub(r"<[^>]+>", "", title_html)).strip()
                snippet = _unescape(_re.sub(r"<[^>]+>", "", snippet_html)).strip()
                real_url = url
                if "uddg=" in url:
                    from urllib.parse import parse_qs, urlparse, unquote
                    qs = parse_qs(urlparse(url).query)
                    if qs.get("uddg"):
                        real_url = unquote(qs["uddg"][0])
                results.append({"title": title or real_url, "snippet": snippet, "url": real_url})
    except Exception:
        pass
    if results:
        return results
    # Fallback: Bing Web Search
    try:
        resp = requests.get(
            "https://www.bing.com/search",
            params={"q": keyword, "count": limit},
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
                "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
            },
            timeout=10,
        )
        if resp.status_code == 200:
            algos = _re.findall(r'<li class="b_algo"[^>]*>(.*?)</li>', resp.text, _re.S)
            for block in algos:
                m_a = _re.search(r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, _re.S)
                if not m_a:
                    continue
                url = _unescape(m_a.group(1)).strip()
                title = _unescape(_re.sub(r"<[^>]+>", "", m_a.group(2))).strip()
                m_p = _re.search(r'<p[^>]*>(.*?)</p>', block, _re.S)
                snippet = _unescape(_re.sub(r"<[^>]+>", "", m_p.group(1))).strip() if m_p else ""
                results.append({"title": title or url, "snippet": snippet, "url": url})
                if len(results) >= limit:
                    break
    except Exception:
        pass
    return results
def render_web_board(keyword, results, out_path):
    W = 1000
    pad = 24
    head_h = 100
    foot_h = 50
    row_hs = []
    draw_tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    title_font2 = get_font(20, bold=True)
    meta_font = get_font(16, bold=False)
    url_font = get_font(15, bold=False)
    max_w = W - 2 * pad - 50
    def _wrap(text, font, w, max_lines=2):
        words = text.split()
        lines, cur = [], ""
        for word in words:
            trial = (cur + " " + word).strip()
            if draw_tmp.textlength(trial, font=font) <= w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
                if len(lines) >= max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        return lines[:max_lines]
    wrapped = []
    for r in results:
        snippet_lines = _wrap(r["snippet"], meta_font, max_w) if r["snippet"] else []
        row_h = 46 + 24 + len(snippet_lines) * 22 + 18
        row_hs.append(row_h)
        wrapped.append(snippet_lines)
    H = head_h + sum(row_hs) + foot_h
    img = Image.new("RGB", (W, H), (18, 18, 24))
    draw = ImageDraw.Draw(img)
    title_font = get_font(30, bold=True)
    sub_font = get_font(17, bold=False)
    draw.text((pad, 24), "🌐 KẾT QUẢ TÌM WEB", font=title_font, fill=(255, 255, 255))
    kw_text = _fit_text(draw, f'"{keyword}"  ·  {len(results)} kết quả', W - 2 * pad, sub_font)
    draw.text((pad, 62), kw_text, font=sub_font, fill=(160, 160, 175))
    draw.line([(pad, head_h - 8), (W - pad, head_h - 8)], fill=(50, 50, 60), width=2)
    num_font = get_font(28, bold=True)
    y = head_h
    for i, (r, snippet_lines, row_h) in enumerate(zip(results, wrapped, row_hs)):
        if i % 2 == 1:
            draw.rectangle([0, y, W, y + row_h], fill=(24, 24, 32))
        draw.text((pad, y + 10), str(i + 1), font=num_font, fill=(120, 190, 255))
        tx = pad + 50
        title_txt = _fit_text(draw, r["title"], W - pad - tx, title_font2)
        draw.text((tx, y + 10), title_txt, font=title_font2, fill=(240, 240, 245))
        from urllib.parse import urlparse
        domain = urlparse(r["url"]).netloc or r["url"]
        draw.text((tx, y + 38), domain, font=url_font, fill=(120, 200, 140))
        sy = y + 62
        for line in snippet_lines:
            draw.text((tx, sy), line, font=meta_font, fill=(170, 170, 182))
            sy += 22
        y += row_h
    foot_font = get_font(16, bold=False)
    draw.line([(pad, H - foot_h + 10), (W - pad, H - foot_h + 10)], fill=(50, 50, 60), width=2)
    draw.text((pad, H - foot_h + 20), "💬 Gõ trơn 1 số (vd: 3) để lấy 10 video mới nhất trong web đó",
              font=foot_font, fill=(120, 200, 255))
    img.save(out_path, "JPEG", quality=90)
    return out_path
def GoogleCommand(self, message, data, userId, threadId, type):
    raw = getattr(message, "text", "") or ""
    parts = raw.split(maxsplit=1)
    if len(parts) >= 2 and parts[1].strip().lower().startswith("web"):
        rest = parts[1].strip()[3:].strip()
        if not rest:
            self.replyMessageStyle(
                "Cú pháp: .ytp web <từ khoá>\nVD: .ytp web motphim",
                data, threadId, type, color="yl", title="GOOGLE", userId=userId
            )
            return
        try:
            web_results = _search_web(rest, limit=10)
        except Exception as e:
            self.replyMessageStyle(f"Tìm web lỗi: {_strip_ansi(e)}", data, threadId, type, color="r", title="GOOGLE", userId=userId)
            return
        if not web_results:
            self.replyMessageStyle(
                f"Không tìm thấy kết quả web nào cho: {rest}",
                data, threadId, type, color="yl", title="GOOGLE", userId=userId
            )
            return
        os.makedirs(TMP_DIR, exist_ok=True)
        web_board_path = os.path.join(TMP_DIR, f"web_{userId}_{int(time.time()*1000)}.jpg")
        try:
            render_web_board(rest, web_results, web_board_path)
            sent = self.sendLocalImage(imagePath=web_board_path, threadId=threadId, type=type, message=Message(text=""))
        except Exception as e:
            print(f"[google] lỗi vẽ bảng web: {e}")
            self.replyMessageStyle(f"Lỗi vẽ ảnh kết quả web: {_strip_ansi(e)}", data, threadId, type, color="r", title="GOOGLE", userId=userId)
            return
        finally:
            try:
                os.remove(web_board_path)
            except OSError:
                pass
        entry = {"kind": "web", "results": web_results, "ts": time.time(),
                  "sent": sent, "thread_id": threadId, "type": type}
        _PENDING[(str(userId), str(threadId))] = entry
        _start_pending_timeout(self, (str(userId), str(threadId)), entry)
        return
    if not _YTDLP_OK:
        self.replyMessageStyle(
            f"Chưa cài yt-dlp trên máy chạy bot.\nChạy lệnh: pip install yt-dlp\nLỗi import: {_YTDLP_ERR}",
            data, threadId, type, color="r", title="GOOGLE", userId=userId
        )
        return
    if len(parts) < 2 or not parts[1].strip():
        self.replyMessageStyle(
            "Cú pháp: .ytp <từ khoá>\nVD: .ytp mèo con dễ thương",
            data, threadId, type, color="yl", title="GOOGLE", userId=userId
        )
        return
    keyword = parts[1].strip()
    try:
        results = _search_videos(keyword, limit=DEFAULT_LIMIT)
    except Exception as e:
        self.replyMessageStyle(f"Tìm kiếm lỗi: {_strip_ansi(e)}", data, threadId, type, color="r", title="GOOGLE", userId=userId)
        return
    if not results:
        self.replyMessageStyle(
            f"Không tìm thấy video nào cho từ khoá: {keyword}",
            data, threadId, type, color="yl", title="GOOGLE", userId=userId
        )
        return
    os.makedirs(TMP_DIR, exist_ok=True)
    board_path = os.path.join(TMP_DIR, f"search_{userId}_{int(time.time()*1000)}.jpg")
    try:
        render_search_board(keyword, results, board_path)
        sent = self.sendLocalImage(imagePath=board_path, threadId=threadId, type=type, message=Message(text=""))
    except Exception as e:
        print(f"[google] lỗi vẽ bảng kết quả: {e}")
        self.replyMessageStyle(f"Lỗi vẽ ảnh kết quả: {_strip_ansi(e)}", data, threadId, type, color="r", title="GOOGLE", userId=userId)
        return
    finally:
        try:
            os.remove(board_path)
        except OSError:
            pass
    key = (str(userId), str(threadId))
    entry = {"kind": "video", "results": results, "ts": time.time(),
              "sent": sent, "thread_id": threadId, "type": type}
    _PENDING[key] = entry
    _start_pending_timeout(self, key, entry)
def GoogleIntercept(self, message, data, userId, threadId, type):
    text = removeMention(self, data).strip()
    if not text or not text.isdigit():
        return False
    key = (str(userId), str(threadId))
    pending = _PENDING.get(key)
    if not pending or time.time() - pending["ts"] > PENDING_TTL:
        return False
    idx = int(text)
    results = pending["results"]
    if not (1 <= idx <= len(results)):
        return False
    del _PENDING[key]
    _try_delete_sent_message(self, pending.get("sent"), pending.get("thread_id"), pending.get("type"))
    if pending.get("kind") == "web":
        return _handle_web_pick(self, data, userId, threadId, type, results[idx - 1])
    return _handle_video_pick(self, data, userId, threadId, type, results[idx - 1])
def _handle_web_pick(self, data, userId, threadId, type, site):
    if not _YTDLP_OK:
        self.replyMessageStyle(
            f"Chưa cài yt-dlp trên máy chạy bot.\nChạy lệnh: pip install yt-dlp\nLỗi import: {_YTDLP_ERR}",
            data, threadId, type, color="r", title="GOOGLE", userId=userId
        )
        return True
    try:
        self.replyMessageStyle(f"⏳ Đang lấy video mới nhất trong: {site['url']}...",
                                data, threadId, type, color="gr", title="GOOGLE", userId=userId)
    except Exception:
        pass
    try:
        videos = _search_site_recent_videos(site["url"], limit=DEFAULT_LIMIT)
    except Exception as e:
        err = _strip_ansi(e)
        if "Unsupported URL" in err:
            msg = (
                "Trang này không phải nền tảng video (YouTube/TikTok/Vimeo...) mà là "
                "trang web thường (vd trang phim tự dựng giao diện riêng) — yt-dlp chỉ "
                "đọc được các trang video CÓ HỖ TRỢ SẴN, không tự bóc tách được danh sách "
                "phim từ mọi trang bất kỳ. Không phải lỗi cấu hình, đây là giới hạn thật "
                "của cách làm này với loại trang này."
            )
        else:
            msg = f"Trang này không lấy được danh sách video: {err}"
        self.replyMessageStyle(msg, data, threadId, type, color="r", title="GOOGLE", userId=userId)
        return True
    if not videos:
        self.replyMessageStyle(
            "Trang này không có video nào để lấy (không phải trang kênh/video).",
            data, threadId, type, color="yl", title="GOOGLE", userId=userId
        )
        return True
    os.makedirs(TMP_DIR, exist_ok=True)
    board_path = os.path.join(TMP_DIR, f"siteweb_{userId}_{int(time.time()*1000)}.jpg")
    try:
        render_search_board(site["url"], videos, board_path)
        sent = self.sendLocalImage(imagePath=board_path, threadId=threadId, type=type, message=Message(text=""))
    except Exception as e:
        print(f"[google] lỗi vẽ bảng video của web: {e}")
        self.replyMessageStyle(f"Lỗi vẽ ảnh kết quả: {_strip_ansi(e)}", data, threadId, type, color="r", title="GOOGLE", userId=userId)
        return True
    finally:
        try:
            os.remove(board_path)
        except OSError:
            pass
    key = (str(userId), str(threadId))
    entry = {"kind": "video", "results": videos, "ts": time.time(),
              "sent": sent, "thread_id": threadId, "type": type}
    _PENDING[key] = entry
    _start_pending_timeout(self, key, entry)
    return True
def _handle_video_pick(self, data, userId, threadId, type, video):
    if not video.get("url"):
        self.replyMessageStyle("Video này không có link hợp lệ.", data, threadId, type, color="r", title="GOOGLE", userId=userId)
        return True
    try:
        self.replyMessageStyle(f"⏳ Đang tải: {video['title']}...", data, threadId, type, color="gr", title="GOOGLE", userId=userId)
    except Exception:
        pass
    os.makedirs(TMP_DIR, exist_ok=True)
    vid_path = os.path.join(TMP_DIR, f"vid_{userId}_{int(time.time()*1000)}.mp4")
    try:
        _download_video_file(video["url"], vid_path)
        if not os.path.exists(vid_path) or os.path.getsize(vid_path) == 0:
            raise RuntimeError("File tải về rỗng")
        size_mb = os.path.getsize(vid_path) / (1024 * 1024)
        if size_mb > 20:
            _compress_video_if_needed(vid_path, max_bytes=18 * 1024 * 1024)
            size_mb = os.path.getsize(vid_path) / (1024 * 1024)
        if size_mb > 40:
            raise RuntimeError(
                f"Video quá lớn ({size_mb:.1f}MB) sau khi nén — Zalo không nhận. "
                "Thử video ngắn hơn."
            )
        file_url = None
        last_upload_err = ""
        for attempt in range(2):
            try:
                upload = asyncio.run(self._uploadAttachmentAsync(vid_path, threadId, type))
                file_url = (upload or {}).get("fileUrl")
                if file_url:
                    break
                last_upload_err = "Upload lên Zalo thất bại (không có fileUrl)"
            except Exception as ue:
                last_upload_err = str(ue)
                if attempt == 0 and (
                    "chunk" in last_upload_err.lower()
                    or "Upload failed" in last_upload_err
                    or "successful chunk" in last_upload_err.lower()
                ):
                    _compress_video_if_needed(vid_path, max_bytes=12 * 1024 * 1024)
                    continue
                break
        if not file_url:
            raise RuntimeError(last_upload_err or "Upload lên Zalo thất bại")
        thumb_url = f"https://i.ytimg.com/vi/{video['id']}/mqdefault.jpg" if video.get("id") else ""
        dur_ms = int((video.get("duration") or 10) * 1000)
        self.sendRemoteVideo(file_url, thumb_url, dur_ms, threadId, type, width=854, height=480)
    except Exception as e:
        print(f"[google] lỗi tải/gửi video: {e}")
        self.replyMessageStyle(
            f"Tải/gửi video thất bại: {_strip_ansi(e)}",
            data, threadId, type, color="r", title="GOOGLE", userId=userId
        )
    finally:
        _clear_tmp_dir()
    return True
dependencies = {
    "name": "google",
    "permission": PermissionLevel.USER.value,
    "cooldown": 15,
    "description": "Tìm video YouTube (.ytp <từ khoá>, gõ số để tải) hoặc tìm trang web thật "
                    "(.ytp web <từ khoá>, gõ số để lấy 10 video mới nhất trong web đó — gõ trơn, "
                    "không cần reply, danh sách tự xoá sau 60s).",
    "alias": ["ytp"],
    "main": GoogleCommand,
    "intercept": GoogleIntercept,
}