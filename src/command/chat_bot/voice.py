import os
import uuid
import asyncio
import threading
from app.core.index import *
try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False
LANG_MAP: dict[str, str] = {'vi': 'vi', 'vn': 'vi', 'en': 'en', 'us': 'en', 'zh': 'zh-CN', 'cn': 'zh-CN', 'zh-TW': 'zh-TW', 'tw': 'zh-TW', 'ja': 'ja', 'jp': 'ja', 'ko': 'ko', 'kr': 'ko', 'fr': 'fr', 'de': 'de', 'th': 'th', 'es': 'es', 'it': 'it', 'ru': 'ru', 'pt': 'pt', 'ar': 'ar', 'hi': 'hi', 'id': 'id', 'ms': 'ms'}
_CACHE_DIR = 'data/assets/cache/voice'
VOICE_STYLE_MAP: dict[str, str] = {'nu': 'vi-VN-HoaiMyNeural', 'nữ': 'vi-VN-HoaiMyNeural', 'gai': 'vi-VN-HoaiMyNeural', 'girl': 'vi-VN-HoaiMyNeural', 'nam': 'vi-VN-NamMinhNeural', 'trai': 'vi-VN-NamMinhNeural', 'boy': 'vi-VN-NamMinhNeural'}
def _get_admin_ids_voice(info):
    for k in ('adminIds', 'adminIdList', 'admins', 'adminList', 'adminIdMap', 'adminMap', 'adminUidList', 'adminUidMap'):
        if k not in info:
            continue
        v = info.get(k)
        if isinstance(v, dict):
            return [str(x) for x in v.keys() if x]
        if isinstance(v, (list, tuple, set)):
            return [str(x) for x in v if x]
        if isinstance(v, str):
            return [x for x in v.replace(' ', '').split(',') if x]
    return []
def _try_delete_invoker_voice(ctx, message, data, threadId, thread_type, userId):
    try:
        from api.util.Enum import ThreadType
        if thread_type != ThreadType.GROUP:
            return
    except Exception:
        if str(thread_type).upper() not in ('GROUP', '1', 'THREADTYPE.GROUP'):
            return
    try:
        gi = ctx.fetchGroupInfo(threadId)
        m = getattr(gi, 'gridInfoMap', None) or {}
        info = m.get(threadId) or m.get(str(threadId)) or {}
        if not isinstance(info, dict):
            return
        creator = str(info.get('creatorId', '') or '')
        admins = {str(x) for x in _get_admin_ids_voice(info) if x}
        if str(userId) != creator and str(userId) not in admins:
            return
    except Exception:
        return
    msg_id = cli_id = None
    for src in (message, data):
        try:
            mid = getattr(src, 'msgId', None)
            cid = getattr(src, 'cliMsgId', None) or getattr(src, 'clientMsgId', None)
            if isinstance(src, dict):
                mid = mid or src.get('msgId')
                cid = cid or src.get('cliMsgId') or src.get('clientMsgId')
            msg_id = msg_id or mid
            cli_id = cli_id or cid
        except Exception:
            continue
    if not (msg_id and cli_id):
        return
    try:
        ctx.deleteMessage(msg_id, str(userId), cli_id, threadId)
    except Exception:
        pass
class VoiceCommand:
    def __init__(self, ctx):
        self._ctx = ctx
        self.prefix = getattr(ctx, 'prefix', '/')
        self.cmd = getattr(ctx, 'commandName', 'voice')
    def _reply(self, text: str, data, threadId, type, *, color: str, title: str, userId):
        return self._ctx.replyMessageStyle(text, data, threadId, type, color=color, title=title, userId=userId)
    @staticmethod
    def _extract_text_from_quote(quote) -> str | None:
        msg = (getattr(quote, 'msg', None) or '').strip()
        return msg if msg else None
    @staticmethod
    def _synthesize(text: str, lang: str) -> str:
        os.makedirs(_CACHE_DIR, exist_ok=True)
        path = f'{_CACHE_DIR}/voice_{uuid.uuid4().hex}.mp3'
        gTTS(text=text, lang=lang, slow=False).save(path)
        return path
    @staticmethod
    def _synthesize_neural(text: str, voice: str) -> str:
        os.makedirs(_CACHE_DIR, exist_ok=True)
        path = f'{_CACHE_DIR}/voice_{uuid.uuid4().hex}.mp3'
        asyncio.run(edge_tts.Communicate(text, voice).save(path))
        return path
    @staticmethod
    def _cleanup(path: str):
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
    def _process(self, text: str, mode: str, value: str, data, threadId, type, userId, message=None):
        path = None
        try:
            if mode == 'voice':
                path = self._synthesize_neural(text, value)
                gioi = 'Nữ' if value in ('vi-VN-HoaiMyNeural',) else 'Nam'
                label = f'🎭 Giọng đọc: {gioi} (AI tự nhiên)'
            else:
                path = self._synthesize(text, value)
                label = f'🌐 Ngôn ngữ: {value}'
            upload = asyncio.run(self._ctx._uploadAttachmentAsync(path, threadId, type))
            file_url = upload.get('fileUrl') if upload else None
            if not file_url:
                self._reply('Upload thất bại, thử lại sau.', data, threadId, type, color='r', title='ERROR', userId=userId)
                return
            self._reply(f'✅ Đã chuyển văn bản sang giọng nói!\n{label}', data, threadId, type, color='gr', title='COMPLETE', userId=userId)
            self._ctx.sendRemoteVoice(file_url, threadId, type)
            _try_delete_invoker_voice(self._ctx, message, data, threadId, type, userId)
        except Exception as e:
            self._reply(f'Lỗi xử lý: {e}', data, threadId, type, color='r', title='ERROR', userId=userId)
        finally:
            if path:
                self._cleanup(path)
    def run(self, message, data, userId, threadId, type):
        text_raw = (getattr(message, 'text', '') or '').strip()
        cmd_token = f'{self.prefix}{self.cmd}'
        args_raw = text_raw[len(cmd_token):].strip() if text_raw.lower().startswith(cmd_token.lower()) else text_raw
        if args_raw.lower().startswith('help=lang'):
            lines = [f"{'Mã':<8} {'Ngôn Ngữ'}", '─' * 28]
            lines += [f'{code:<8} {lang}' for code, lang in sorted(LANG_MAP.items())]
            return self._reply('\n'.join(lines), data, threadId, type, color='yl', title='WARNING', userId=userId)
        mode, value, text_to_speak = ('lang', 'vi', '')
        tokens = args_raw.split(maxsplit=1)
        if tokens and tokens[0].lower() in VOICE_STYLE_MAP:
            mode, value = ('voice', VOICE_STYLE_MAP[tokens[0].lower()])
            text_to_speak = tokens[1].strip() if len(tokens) > 1 else ''
        elif tokens and tokens[0].lower() in LANG_MAP:
            mode, value = ('lang', LANG_MAP[tokens[0].lower()])
            text_to_speak = tokens[1].strip() if len(tokens) > 1 else ''
        else:
            text_to_speak = args_raw
        if not text_to_speak:
            quote = getattr(data, 'quote', None)
            quote_msg = self._extract_text_from_quote(quote) if quote else None
            if quote_msg:
                text_to_speak = quote_msg
            else:
                guide = f'Nhập Nội Dung Cần Chuyển Sang Giọng Nói\n\nVí Dụ:\n  📍 {self.prefix}{self.cmd} Hello Kefl.\n  📍 {self.prefix}{self.cmd} ja Xin chào từ tiếng Nhật.\n  📍 {self.prefix}{self.cmd} nu Xin chào, mình là giọng nữ nè.\n  📍 {self.prefix}{self.cmd} nam Xin chào, mình là giọng nam nè.\n  📍 {self.prefix}{self.cmd} help=lang Xem các ngôn ngữ hỗ trợ.'
                return self._reply(guide, data, threadId, type, color='or', title='CAUTION', userId=userId)
        if mode == 'voice' and (not EDGE_TTS_AVAILABLE):
            return self._reply('Thiếu thư viện edge-tts.\nCài đặt: pip install edge-tts', data, threadId, type, color='r', title='ERROR', userId=userId)
        if mode == 'lang' and (not GTTS_AVAILABLE):
            return self._reply('Thiếu thư viện gTTS.\nCài đặt: pip install gtts', data, threadId, type, color='r', title='ERROR', userId=userId)
        processing_text = '🎭 Đang tạo giọng đọc AI, chờ chút nha...' if mode == 'voice' else f'🎙️ Đang tạo giọng nói...\n🌐 Ngôn ngữ: {value}'
        self._reply(processing_text, data, threadId, type, color='or', title='PROCESSING', userId=userId)
        threading.Thread(target=self._process, args=(text_to_speak, mode, value, data, threadId, type, userId, message), daemon=True).start()
def voiceCommand(self, message, data, userId, threadId, type):
    VoiceCommand(self).run(message, data, userId, threadId, type)
dependencies = {'name': 'voice', 'permission': 0, 'cooldown': 10, 'description': 'Chuyển văn bản sang giọng nói', 'main': voiceCommand}