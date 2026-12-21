from app.core.index import *
import os
import re
import json
import time
import base64
import random
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LOVELINK_PORT = int(os.environ.get("LOVELINK_PORT", 8787))
LOVELINK_BASE_URL = os.environ.get("LOVELINK_BASE_URL", f"http://127.0.0.1:{LOVELINK_PORT}")
def _project_root_guess():
    try:
        here = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return os.getcwd()
    return os.path.abspath(os.path.join(here, "..", "..", ".."))
AUDIO_DIR_CANDIDATES = [
    os.path.join("assets", "audio", "lovelink"),
    os.path.join(_project_root_guess(), "assets", "audio", "lovelink"),
]
AUDIO_DIR = AUDIO_DIR_CANDIDATES[0]
for _d in AUDIO_DIR_CANDIDATES:
    try:
        os.makedirs(_d, exist_ok=True)
    except Exception:
        pass
def _find_audio_file(fname):
    for d in AUDIO_DIR_CANDIDATES:
        p = os.path.join(d, fname)
        if os.path.exists(p):
            return p
    return None
SONGS = [
    ("NNCA",   "Nơi Này Có Anh",         "nnca.mp3"),
    ("PM",     "Phép Màu",               "pm.mp3"),
    ("THTTT",  "Tín Hiệu Từ Trái Tim",   "thttt.mp3"),
    ("CCYLD",  "Có Chắc Đây Là Yêu",     "ccyld.mp3"),
    ("CGM52",  "Cô Gái M52",             "cgm52.mp3"),
    ("HGEDAT", "Hẹn Em Dưới Ánh Trăng",  "hgedat.mp3"),
    ("MRTT",   "Mượn Rượu Tỏ Tình",      "mrtt.mp3"),
    ("NAP",    "Người Âm Phủ",           "nap.mp3"),
]
SONG_BY_CODE = {code: (name, fname) for code, name, fname in SONGS}
def _encode_payload(text: str, song_code: str) -> str:
    raw = json.dumps({"t": text, "c": song_code}, ensure_ascii=False).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
def _decode_payload(b64: str):
    pad = "=" * (-len(b64) % 4)
    raw = base64.urlsafe_b64decode(b64 + pad)
    data = json.loads(raw.decode("utf-8"))
    text = str(data.get("t", ""))[:200]
    code = str(data.get("c", ""))
    return text, code
def _resolve_song(spec: str):
    spec = (spec or "").strip()
    if not spec or spec.lower() == "random":
        code, name, _ = random.choice(SONGS)
        return code, name
    if spec.isdigit():
        idx = int(spec)
        if 1 <= idx <= len(SONGS):
            code, name, _ = SONGS[idx - 1]
            return code, name
        return None
    key = spec.upper()
    if key in SONG_BY_CODE:
        name, _ = SONG_BY_CODE[key]
        return key, name
    return None
def _song_menu_text():
    lines = [f"{i+1}. {code} - {name}" for i, (code, name, _) in enumerate(SONGS)]
    return "\n".join(lines)
def _esc_js_string(s: str) -> str:
    return json.dumps(s)
def _render_page(text: str, song_name: str, audio_url: str, has_audio: bool) -> str:
    text_js = _esc_js_string(text or "\u2764")
    song_js = _esc_js_string(song_name or "")
    audio_js = _esc_js_string(audio_url or "")
    has_audio_js = "true" if has_audio else "false"
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>{song_js and "Love Link" or "Love Link"}</title>
<style>
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: radial-gradient(ellipse at 50% 38%, #2a0a1c 0%, #14040f 42%, #050208 78%);
    overflow: hidden;
    font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  }}
  #stage {{ position: fixed; inset: 0; }}
  canvas {{ position: absolute; inset: 0; display: block; }}
  #tapOverlay {{
    position: fixed; inset: 0; z-index: 20;
    display: flex; align-items: center; justify-content: center;
    background: rgba(0,0,0,0.55); color: #ffd7ea;
    font-size: 18px; letter-spacing: .5px; text-align: center;
    backdrop-filter: blur(2px);
  }}
  #tapOverlay .btn {{
    padding: 14px 28px; border-radius: 999px;
    border: 1px solid rgba(255,120,180,.7);
    box-shadow: 0 0 18px rgba(255,90,170,.55), inset 0 0 12px rgba(255,90,170,.25);
    background: rgba(30,6,20,.6);
  }}
  #songTag {{
    position: fixed; left: 14px; bottom: 12px; z-index: 15;
    color: rgba(255,210,230,.75); font-size: 12px;
    text-shadow: 0 0 8px rgba(255,90,170,.8);
    pointer-events: none;
  }}
</style>
</head>
<body>
<div id="stage"><canvas id="c"></canvas></div>
<div id="songTag"></div>
<div id="tapOverlay"><div class="btn">💗 Chạm để xem &amp; bật nhạc</div></div>
<audio id="bgm" loop preload="auto"></audio>
<script>
(function () {{
  var TEXT = {text_js};
  var SONG_NAME = {song_js};
  var AUDIO_URL = {audio_js};
  var HAS_AUDIO = {has_audio_js};
  var TEXTS = TEXT.split('|').map(function (s) {{ return s.trim(); }}).filter(Boolean);
  if (!TEXTS.length) TEXTS = ['\u2764'];
  var canvas = document.getElementById('c');
  var ctx = canvas.getContext('2d');
  var W, H, DPR;
  function resize() {{
    DPR = Math.min(window.devicePixelRatio || 1, 2);
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = W * DPR; canvas.height = H * DPR;
    canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
  }}
  window.addEventListener('resize', resize);
  resize();
  // ---- các "hạt" chữ rơi, tự xoay liên tục kiểu confetti/lá rơi ----
  var GLOW = ['#ff2f8f', '#ff7fc0', '#ffffff', '#ff9ad1'];
  function rand(a, b) {{ return a + Math.random() * (b - a); }}
  function Particle(fresh) {{
    this.reset(fresh);
  }}
  Particle.prototype.reset = function (fresh) {{
    this.x = rand(0, W);
    this.y = fresh ? rand(-H, 0) : rand(H * 0.4, H);
    this.size = rand(14, 48);
    this.speed = rand(16, 50) * (this.size / 48);
    this.drift = rand(-16, 16);
    this.alpha = rand(0.22, 0.95);
    this.color = GLOW[(Math.random() * GLOW.length) | 0];
    this.isHeart = Math.random() < 0.14;
    this.text = TEXTS[(Math.random() * TEXTS.length) | 0];
    // xoay LIÊN TỤC quanh trục thẳng (rotAngle) + lật giả-3D quanh trục
    // ngang (flipAngle, mô phỏng bằng scaleY) — 2 tốc độ độc lập, chiều
    // ngẫu nhiên, để mỗi hạt xoay tự nhiên khác nhau chứ không đồng bộ.
    this.rotAngle = rand(0, Math.PI * 2);
    this.rotSpeed = rand(0.6, 2.4) * (Math.random() < 0.5 ? -1 : 1);
    this.flipAngle = rand(0, Math.PI * 2);
    this.flipSpeed = rand(0.8, 2.0) * (Math.random() < 0.5 ? -1 : 1);
    this.blink = rand(0, Math.PI * 2);
  }};
  Particle.prototype.step = function (dt) {{
    this.y += this.speed * dt;
    this.x += this.drift * dt;
    this.rotAngle += this.rotSpeed * dt;
    this.flipAngle += this.flipSpeed * dt;
    this.blink += dt * rand(1.2, 2.4);
    if (this.y > H + 60 || this.x < -80 || this.x > W + 80) {{
      this.reset(false);
      this.y = -40;
    }}
  }};
  Particle.prototype.draw = function () {{
    var a = this.alpha * (0.55 + 0.45 * Math.sin(this.blink));
    var flipScale = Math.cos(this.flipAngle); // -1..1 -> hiệu ứng lật giả-3D
    ctx.save();
    ctx.translate(this.x, this.y);
    ctx.rotate(this.rotAngle);
    ctx.scale(1, Math.max(0.15, Math.abs(flipScale)));
    ctx.globalAlpha = a;
    ctx.shadowColor = this.color;
    ctx.shadowBlur = this.size * 0.6;
    ctx.fillStyle = this.color;
    if (this.isHeart) {{
      drawHeart(this.size * 0.5);
    }} else {{
      ctx.font = '700 ' + this.size + 'px sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(this.text, 0, 0);
    }}
    ctx.restore();
  }};
  function drawHeart(r) {{
    ctx.beginPath();
    ctx.moveTo(0, r * 0.3);
    ctx.bezierCurveTo(0, -r * 0.4, -r, -r * 0.4, -r, r * 0.1);
    ctx.bezierCurveTo(-r, r * 0.6, 0, r * 0.9, 0, r * 1.3);
    ctx.bezierCurveTo(0, r * 0.9, r, r * 0.6, r, r * 0.1);
    ctx.bezierCurveTo(r, -r * 0.4, 0, -r * 0.4, 0, r * 0.3);
    ctx.fill();
  }}
  // mật độ hạt theo diện tích màn hình, có trần để máy yếu không lag
  var COUNT = Math.min(90, Math.max(36, Math.floor((W * H) / 16000)));
  var particles = [];
  for (var i = 0; i < COUNT; i++) particles.push(new Particle(true));
  // sao nền tĩnh lấp lánh nhẹ, không tính vào "chữ rơi"
  var stars = [];
  for (var s = 0; s < 90; s++) {{
    stars.push({{x: rand(0, W), y: rand(0, H), r: rand(0.5, 1.8), p: rand(0, Math.PI * 2)}});
  }}
  var last = performance.now();
  function tick(now) {{
    var dt = Math.min(0.04, (now - last) / 1000);
    last = now;
    ctx.clearRect(0, 0, W, H);
    ctx.save();
    for (var s2 = 0; s2 < stars.length; s2++) {{
      var st = stars[s2];
      st.p += dt * 1.5;
      ctx.globalAlpha = 0.35 + 0.35 * Math.sin(st.p);
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
      ctx.fill();
    }}
    ctx.restore();
    for (var j = 0; j < particles.length; j++) {{
      particles[j].step(dt);
      particles[j].draw();
    }}
    requestAnimationFrame(tick);
  }}
  requestAnimationFrame(tick);
  // ---- nhạc nền: trình duyệt mobile chặn autoplay có tiếng -> cần 1 lần
  // chạm để mở khoá, giống hầu hết trang nhạc/landing page thật ----
  var overlay = document.getElementById('tapOverlay');
  var songTag = document.getElementById('songTag');
  if (SONG_NAME) songTag.textContent = '🎵 ' + SONG_NAME;
  var bgm = document.getElementById('bgm');
  if (HAS_AUDIO && AUDIO_URL) {{
    bgm.src = AUDIO_URL;
  }}
  function unlock() {{
    overlay.style.display = 'none';
    if (HAS_AUDIO && AUDIO_URL) {{
      bgm.play().catch(function () {{}});
    }}
    window.removeEventListener('touchstart', unlock);
    window.removeEventListener('click', unlock);
  }}
  overlay.addEventListener('click', unlock);
  window.addEventListener('touchstart', unlock, {{ once: true }});
  window.addEventListener('click', unlock, {{ once: true }});
}})();
</script>
</body>
</html>"""
_MIME_MP3 = "audio/mpeg"
class _LoveLinkHandler(BaseHTTPRequestHandler):
    server_version = "LoveLink/1.0"
    def log_message(self, fmt, *args):
        pass
    def _send_html(self, body: str, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        try:
            from urllib.parse import urlparse, parse_qs, unquote
            parsed = urlparse(self.path)
            path = parsed.path
            if path == "/api/lovelink":
                qs = parse_qs(parsed.query)
                b64 = (qs.get("b") or [""])[0]
                try:
                    text, code = _decode_payload(b64)
                except Exception:
                    self._send_html("<h1>Link không hợp lệ hoặc đã hỏng.</h1>", 400)
                    return
                name, fname = SONG_BY_CODE.get(code, (None, None))
                audio_url = ""
                has_audio = False
                if fname:
                    found_path = _find_audio_file(fname)
                    if found_path:
                        audio_url = f"/api/lovelink/audio/{fname}"
                        has_audio = True
                        print(f"[lovelink] OK: tim thay nhac '{fname}' -> {found_path}")
                    else:
                        print(f"[lovelink] KHONG tim thay file nhac '{fname}'. Da tim trong: {AUDIO_DIR_CANDIDATES}")
                page = _render_page(text, name or "", audio_url, has_audio)
                self._send_html(page)
                return
            if path.startswith("/api/lovelink/audio/"):
                fname = unquote(path[len("/api/lovelink/audio/"):])
                if "/" in fname or "\\" in fname or not fname.endswith(".mp3"):
                    self.send_response(400); self.end_headers()
                    return
                local_path = _find_audio_file(fname)
                if not local_path:
                    self.send_response(404); self.end_headers()
                    return
                with open(local_path, "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", _MIME_MP3)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_response(404)
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:
            try:
                self._send_html(f"<h1>Loi server: {e}</h1>", 500)
            except Exception:
                pass
_server_lock = threading.Lock()
_server_started = False
def _print_audio_report():
    print(f"[lovelink] Tim file nhac trong: {AUDIO_DIR_CANDIDATES}")
    for code, name, fname in SONGS:
        found = _find_audio_file(fname)
        mark = "OK  " if found else "THIEU"
        print(f"[lovelink]   [{mark}] {fname:12s} ({name})" + (f" -> {found}" if found else ""))
def _ensure_server_started():
    global _server_started
    with _server_lock:
        if _server_started:
            return
        _print_audio_report()
        try:
            httpd = ThreadingHTTPServer(("0.0.0.0", LOVELINK_PORT), _LoveLinkHandler)
            t = threading.Thread(target=httpd.serve_forever, daemon=True)
            t.start()
            _server_started = True
            print(f"[lovelink] Da khoi dong web server noi bo tai cong {LOVELINK_PORT}")
        except OSError as e:
            _server_started = True
            print(f"[lovelink] Bo qua khoi dong server (co the da chay san): {e}")
def _cc(self):
    return getattr(self, "prefix", "/") or "/"
def _fail_menu_text(self):
    return (
        "❌ THIẾU NỘI DUNG\n"
        "💕 CHỌN NHẠC NỀN:\n\n"
        f"{_song_menu_text()}\n\n"
        f"Cú pháp: {_cc(self)}lovelink <nội dung> && <số/mã nhạc/random>\n"
        f"Ví dụ: {_cc(self)}lovelink phạm Binz && nnca"
    )
def LoveLinkCommand(self, message, data, userId, threadId, type):
    _ensure_server_started()
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split(maxsplit=1)
    body = parts[1].strip() if len(parts) > 1 else ""
    if not body:
        self.replyMessageStyle(
            _fail_menu_text(self), data, threadId, type,
            color="yl", title="", userId=userId,
        )
        return
    if "&&" in body:
        content, _, song_spec = body.partition("&&")
        content = content.strip()
        song_spec = song_spec.strip()
    else:
        content, song_spec = body.strip(), ""
    if not content:
        self.replyMessageStyle(
            _fail_menu_text(self), data, threadId, type,
            color="yl", title="", userId=userId,
        )
        return
    resolved = _resolve_song(song_spec)
    if resolved is None:
        self.replyMessageStyle(
            f"⚠️ Không nhận ra mã nhạc \"{song_spec}\".\n\n{_fail_menu_text(self)}",
            data, threadId, type, color="r", title="", userId=userId,
        )
        return
    song_code, song_name = resolved
    b64 = _encode_payload(content, song_code)
    link = f"{LOVELINK_BASE_URL}/api/lovelink?action=view&b={b64}"
    reply = (
        "💖 Lovelink của bạn đây, mời người ấy xem nhaa:\n"
        f"Nhạc: {song_name}\n"
        f"Nội dung: {content}\n"
        f"Link: {link}"
    )
    self.replyMessageStyle(reply, data, threadId, type, color="gr", title="", userId=userId)
dependencies = {
    "name":        "lovelink",
    "permission":  0,
    "cooldown":    3,
    "description": "Tạo trang Lovelink (lời tỏ tình chữ rơi neon + nhạc nền) và gửi link chia sẻ.",
    "alias":       ["ll"],
    "main":        LoveLinkCommand,
}