from app.core.index import *
import json
def _get_admin_ids(info):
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
def _is_group_leader_or_admin(ctx, threadId, userId):
    try:
        gi = ctx.fetchGroupInfo(threadId)
        m = getattr(gi, 'gridInfoMap', None) or {}
        info = m.get(threadId) or m.get(str(threadId)) or {}
        if not isinstance(info, dict):
            return False
        creator = str(info.get('creatorId', '') or '')
        admins = {str(x) for x in _get_admin_ids(info) if x}
        return str(userId) == creator or str(userId) in admins
    except Exception:
        return False
def _try_delete_invoker(ctx, message, data, threadId, thread_type, userId):
    try:
        from api.util.Enum import ThreadType
        is_group = thread_type == ThreadType.GROUP
    except Exception:
        is_group = str(thread_type).upper() in ('GROUP', '1', 'THREADTYPE.GROUP')
    if not is_group:
        return
    try:
        if not _is_group_leader_or_admin(ctx, threadId, userId):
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
def _extract_voice_url(data):
    if getattr(data, 'msgType', '') == 'chat.voice':
        content = getattr(data, 'content', None)
        if content:
            href = getattr(content, 'href', None) or (content.get('href') if isinstance(content, dict) else None)
            if href:
                return href
    quote = getattr(data, 'quote', None)
    if isinstance(data, dict):
        quote = quote or data.get('quote')
    if quote is not None:
        qget = (lambda k: quote.get(k)) if isinstance(quote, dict) else lambda k: getattr(quote, k, None)
        if qget('msgType') == 'chat.voice':
            qc = qget('attach') or qget('content')
            if isinstance(qc, dict):
                href = qc.get('href') or qc.get('fileUrl') or qc.get('url')
                if href:
                    return href
            elif qc is not None:
                href = getattr(qc, 'href', None)
                if href:
                    return href
        raw = qget('attach')
        if raw and isinstance(raw, str):
            try:
                obj = json.loads(raw)
                href = obj.get('href') or obj.get('fileUrl') or obj.get('url') or obj.get('voiceUrl')
                if href:
                    return href
            except Exception:
                pass
    return None
def VdvoiceCommand(self, message, data, userId, threadId, thread_type):
    try:
        raw = (getattr(message, 'text', None) or str(message) or '').strip()
        prefix = getattr(self, 'prefix', '') or ''
        body = raw[len(prefix):].strip() if prefix and raw.startswith(prefix) else raw
        parts = body.split(None, 1)
        arg = parts[1].strip() if len(parts) > 1 else ''
        voice_url = _extract_voice_url(data)
        if voice_url:
            try:
                self.replyMessageStyle('🎙️ Đang lấy voice...', data, threadId, thread_type, color='yl')
            except Exception:
                pass
            try:
                self.sendRemoteVoice(voice_url, threadId, thread_type)
            except Exception as e:
                self.replyMessageStyle(f'❌ Lỗi gửi voice: {e}', data, threadId, thread_type, color='r')
                return
            _try_delete_invoker(self, message, data, threadId, thread_type, userId)
            return
        has_video = False
        if data and hasattr(data, 'attachments'):
            for att in data.attachments or []:
                if getattr(att, 'type', '') in ('video', 'Video') or hasattr(att, 'video'):
                    has_video = True
                    break
        if has_video:
            self.replyMessageStyle('🎬 Đang tách âm thanh...', data, threadId, thread_type, color='yl')
            self.replyMessageStyle('⚠️ Chức năng tách audio đang phát triển.', data, threadId, thread_type, color='yl')
            return
        if arg and 'soundcloud' in arg.lower():
            self.replyMessageStyle('🎵 Đang lấy audio từ SoundCloud...', data, threadId, thread_type, color='yl')
            self.replyMessageStyle('⚠️ Chức năng SoundCloud đang phát triển.', data, threadId, thread_type, color='yl')
            return
        self.replyMessageStyle('❌ Vui lòng reply vào tin nhắn voice để lấy voice (getvoice).\nHoặc reply vào video / gửi link SoundCloud', data, threadId, thread_type, color='r')
    except Exception as e:
        self.replyMessageStyle(f'❌ Lỗi: {e}', data, threadId, thread_type, color='r')
dependencies = {'name': 'vdvoice', 'permission': 0, 'cooldown': 5, 'description': 'Reply voice để lấy voice gửi lại (getvoice), tách audio video/SoundCloud', 'alias': ['vdv', 'getvoice'], 'main': VdvoiceCommand}