from app.core.index import *
import os
import re
import json
import time
import random
from types import SimpleNamespace
def _safe_extract_uids(message, data):
    for candidate in (message, data):
        try:
            result = extractUids(candidate)
            if result:
                return result
        except Exception:
            continue
    return []
def _parse_body(self, message):
    raw = (message.text or '').strip()
    prefix = getattr(self, 'prefix', '') or ''
    if isinstance(prefix, str) and prefix.strip().lower() == 'none':
        prefix = ''
    body = raw[len(prefix):] if prefix and raw.startswith(prefix) else raw
    parts = body.split(None, 1)
    return parts[1].strip() if len(parts) > 1 else ''
def _utf16_len(text):
    return len(text.encode('utf-16-le')) // 2
PIN_MARK = '📍'
_URL_RE = re.compile('^https?://\\S+$', re.IGNORECASE)
_BARE_FILE_NAME_RE = re.compile('^[^\\s<>:"/\\\\|?*]+\\.[A-Za-z0-9]{1,8}$')
CLI_MSG_TYPE_MEDIA = 32
CLI_MSG_TYPE_FILE = 46
CLI_MSG_TYPE_TEXT = 1
def _get_quote_ns(data):
    q = getattr(data, 'quote', None)
    if q is None and isinstance(data, dict):
        q = data.get('quote')
    return q or None
def _qget(quote, key, default=None):
    if quote is None:
        return default
    if isinstance(quote, dict):
        return quote.get(key, default)
    return getattr(quote, key, default)
def _get_quote_attach_raw_str(data):
    quote = _get_quote_ns(data)
    attach = _qget(quote, 'attach')
    if attach is None:
        return None
    if isinstance(attach, str):
        return attach
    try:
        return json.dumps(attach, ensure_ascii=False)
    except Exception:
        return None
def _get_quote_attach_dict(data):
    raw = _get_quote_attach_raw_str(data)
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None
def _get_quote_cli_msg_type(data, default=None):
    quote = _get_quote_ns(data)
    v = _qget(quote, 'cliMsgType')
    try:
        return int(v) if v is not None else default
    except Exception:
        return default
def _looks_like_sticker(attach_dict):
    if not isinstance(attach_dict, dict):
        return False
    href = attach_dict.get('href') or ''
    if 'stickerCreatedBy' in href:
        return True
    params_raw = attach_dict.get('params')
    params = {}
    if isinstance(params_raw, str):
        try:
            params = json.loads(params_raw)
        except Exception:
            params = {}
    elif isinstance(params_raw, dict):
        params = params_raw
    return 'pStickerType' in params or 'webp' in params
def _looks_like_file(attach_dict):
    if not isinstance(attach_dict, dict):
        return False
    params_raw = attach_dict.get('params')
    params = {}
    if isinstance(params_raw, str):
        try:
            params = json.loads(params_raw)
        except Exception:
            params = {}
    elif isinstance(params_raw, dict):
        params = params_raw
    if any((k in params for k in ('fileExt', 'fileSize', 'fType', 'checksum'))):
        return True
    title = attach_dict.get('title') or ''
    return bool(re.search('\\.[A-Za-z0-9]{1,8}$', title)) and (not _looks_like_sticker(attach_dict))
def _get_quote_owner(data):
    quote = _get_quote_ns(data)
    owner = _qget(quote, 'ownerId')
    return str(owner) if owner else None
def _extract_file_name(text_after_tag):
    m = re.match('^\\[file\\](.*)$', text_after_tag, re.IGNORECASE | re.DOTALL)
    if not m:
        return (None, text_after_tag)
    rest = m.group(1).strip()
    return (rest or None, '')
def _build_manual_photo_attach(img_url):
    params = {'width': 720, 'height': 1280, 'hd': img_url, 'is_group_layout': 0, 'contentId': str(random.randint(100000, 999999)), 'convertible': 'jxl', 'is_original': 0}
    return json.dumps({'title': '', 'description': '', 'href': img_url, 'thumb': img_url, 'childnumber': '0', 'action': '', 'params': json.dumps(params, ensure_ascii=False)}, ensure_ascii=False)
def _build_manual_file_attach(file_name):
    base = file_name.strip()
    ext = os.path.splitext(base)[1].lstrip('.').lower()
    if not ext:
        ext = 'zip'
        base = f'{base}.{ext}'
    placeholder_url = f'https://tinyurl.com/fakefile#{base}'
    params = {'fileSize': '0', 'checksum': '', 'fileExt': ext, 'fileUrlToRenew': '', 'thumbLocalPath': '', 'thumbUrlToRenew': '', 'fType': 1, 'fdata': ''}
    return json.dumps({'title': base, 'description': '', 'href': placeholder_url, 'thumb': placeholder_url, 'childnumber': '0', 'action': '', 'params': json.dumps(params, ensure_ascii=False)}, ensure_ascii=False)
_CLI_TO_MSGTYPE_STR = {CLI_MSG_TYPE_FILE: 'share.file', CLI_MSG_TYPE_TEXT: 'webchat'}
def _msgtype_str_for(cli_msg_type, is_sticker=False):
    if cli_msg_type == CLI_MSG_TYPE_MEDIA:
        return 'chat.sticker' if is_sticker else 'chat.photo'
    return _CLI_TO_MSGTYPE_STR.get(cli_msg_type, 'webchat')
class _AttachDict(dict):
    def toDict(self):
        return dict(self)
def _fake_owner_msg(target_id, target_name, attach_str, cli_msg_type, msg_text='', is_sticker=False):
    now_ms = int(time.time() * 1000)
    try:
        owner_id = int(target_id)
    except Exception:
        owner_id = target_id
    cli_msg_id = now_ms - random.randint(1000, 999999)
    if cli_msg_type == CLI_MSG_TYPE_TEXT:
        content_val = msg_text or ''
    else:
        try:
            attach_dict = json.loads(attach_str) if attach_str else {}
        except Exception:
            attach_dict = {}
        content_val = _AttachDict(attach_dict)
    return SimpleNamespace(uidFrom=owner_id, msgId=cli_msg_id, cliMsgId=cli_msg_id, msgType=_msgtype_str_for(cli_msg_type, is_sticker), content=content_val, ts=now_ms - random.randint(5, 600) * 1000, ownerId=owner_id, globalMsgId=0, cliMsgType=cli_msg_type, msg=msg_text or '', attach=attach_str or '', fromD=target_name, ttl=0)
def _get_admin_ids_fq(info):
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
def _is_group_leader_or_admin_fq(self, threadId, userId):
    try:
        gi = self.fetchGroupInfo(threadId)
        m = getattr(gi, 'gridInfoMap', None) or {}
        if isinstance(m, dict):
            info = m.get(threadId) or m.get(str(threadId)) or {}
        else:
            info = {}
        if not isinstance(info, dict):
            try:
                info = dict(info)
            except Exception:
                return False
        creator = str(info.get('creatorId', '') or '')
        admins = {str(x) for x in _get_admin_ids_fq(info) if x is not None and str(x)}
        return str(userId) == creator or str(userId) in admins
    except Exception:
        return False
def _delete_own_command_message(self, message, data, threadId, thread_type, userId=None):
    msg_id = cli_msg_id = None
    owner_fallback = None
    for src in (message, data):
        try:
            mid = getattr(src, 'msgId', None)
            cid = getattr(src, 'cliMsgId', None) or getattr(src, 'clientMsgId', None)
            own = getattr(src, 'uidFrom', None)
            if isinstance(src, dict):
                mid = mid or src.get('msgId')
                cid = cid or src.get('cliMsgId') or src.get('clientMsgId')
                own = own or src.get('uidFrom')
            msg_id = msg_id or mid
            cli_msg_id = cli_msg_id or cid
            owner_fallback = owner_fallback or own
        except Exception:
            continue
    if not (msg_id and cli_msg_id and threadId):
        try:
            logger.error(f'[FQ] Không xoá được tin nhắn lệnh: thiếu msgId/cliMsgId/threadId (msgId={msg_id}, cliMsgId={cli_msg_id}, threadId={threadId}).')
        except Exception:
            pass
        return
    try:
        is_group = False
        try:
            is_group = thread_type == ThreadType.GROUP
        except NameError:
            is_group = str(thread_type).upper() in ('GROUP', '1', 'THREADTYPE.GROUP')
        if is_group:
            try:
                _bot_is_admin = _is_group_leader_or_admin_fq(self, threadId, getattr(self, 'uid', None))
                _user_is_admin = _is_group_leader_or_admin_fq(self, threadId, userId) if userId is not None else False
                if not (_bot_is_admin or _user_is_admin):
                    return
            except Exception:
                pass
            owner = str(userId) if userId is not None else (str(owner_fallback) if owner_fallback else getattr(self, 'uid', None))
            self.deleteMessage(msg_id, owner, cli_msg_id, threadId)
        else:
            self.undoMessage(msg_id, cli_msg_id, threadId, thread_type)
    except Exception as e:
        try:
            logger.error(f'[FQ] Lỗi tự xoá tin nhắn lệnh fq: {e}')
        except Exception:
            pass
def _extract_name_from_userinfo(res, uid):
    try:
        if isinstance(res, dict):
            candidates = []
            if uid in res:
                candidates.append(res[uid])
            cp = res.get('changed_profiles')
            if isinstance(cp, dict) and uid in cp:
                candidates.append(cp[uid])
            gp = res.get('profiles')
            if isinstance(gp, dict) and uid in gp:
                candidates.append(gp[uid])
            candidates.append(res)
            for c in candidates:
                if isinstance(c, dict):
                    for key in ('displayName', 'zaloName', 'name', 'username'):
                        if c.get(key):
                            return str(c[key])
        else:
            for key in ('displayName', 'zaloName', 'name', 'username'):
                v = getattr(res, key, None)
                if v:
                    return str(v)
    except Exception:
        pass
    return None
def _fetch_target_name(self, data, target_id):
    for fn_name in ('getUserInfo', 'fetchUserInfo', 'getUserProfile', 'getProfile'):
        fn = getattr(self, fn_name, None)
        if not callable(fn):
            continue
        for call_args in ((target_id,), ([target_id],)):
            try:
                res = fn(*call_args)
                name = _extract_name_from_userinfo(res, target_id)
                if name:
                    return name
            except Exception:
                continue
    try:
        raw_mentions = getattr(data, 'mentions', None)
        if raw_mentions is None and isinstance(data, dict):
            raw_mentions = data.get('mentions')
        if raw_mentions:
            for m in raw_mentions:
                uid = m.get('uid') if isinstance(m, dict) else getattr(m, 'uid', None)
                if str(uid) == str(target_id):
                    name = m.get('name') or m.get('displayName') if isinstance(m, dict) else getattr(m, 'name', None) or getattr(m, 'displayName', None)
                    if name:
                        return str(name)
    except Exception:
        pass
    return None
def _build_tagged_message(self, target_id, target_name, reply_content):
    tag = f'@{target_name}'
    body = (reply_content or '').strip() or '\u200b'
    full_text = f'{tag} {body}'
    mention_obj = None
    try:
        mention_obj = Mention(str(target_id), length=_utf16_len(tag), offset=0)
    except Exception:
        mention_obj = None
    if mention_obj is not None:
        try:
            return Message(text=full_text, mention=mention_obj)
        except Exception:
            pass
    return Message(text=full_text)
def FakeQuoteCommand(self, message, data, userId, threadId, thread_type):
    body = _parse_body(self, message)
    if '&' not in body:
        self.replyMessageStyle(' Sai cú pháp rồi em yêu /-heart !\n• Reply ảnh/sticker/FILE thật, rồi gõ: fq &nội_dung @Tên\n• Dán link ảnh: fq link_ảnh&nội_dung @Tên\n• File tự đặt tên: fq tên.zip&nội_dung @Tên\n• Fq thường: fq nội_dung_fake&nội_dung_reply @Tên ', data, threadId, thread_type, color='r', title='FAKE QUOTE', userId=userId)
        return
    fake_part, reply_content = body.split('&', 1)
    fake_body = fake_part.strip()
    reply_content = reply_content.strip()
    target_id = None
    try:
        mentions = _safe_extract_uids(message, data)
        if mentions:
            target_id = str(mentions[0])
    except Exception as e:
        logger.error(f'[FQ] Lỗi lấy mention: {e}')
    if not target_id:
        owner = _get_quote_owner(data)
        if owner:
            target_id = owner
    if not target_id:
        self.replyMessageStyle('❌ Cần tag (@) người bạn muốn fake tin nhắn, hoặc reply tin nhắn của họ.', data, threadId, thread_type, color='r', title='FAKE QUOTE', userId=userId)
        return
    if str(target_id) == str(userId):
        self.replyMessageStyle('❌ Không thể tự fake tin nhắn của chính mình.', data, threadId, thread_type, color='r', title='FAKE QUOTE', userId=userId)
        return
    target_name = _fetch_target_name(self, data, target_id) or str(target_id)
    reply_msg = _build_tagged_message(self, target_id, target_name, reply_content)
    def _send(attach_str, cli_msg_type, msg_text='', is_sticker=False):
        fake_msg = _fake_owner_msg(target_id, target_name, attach_str, cli_msg_type, msg_text, is_sticker)
        try:
            self.replyMessage(reply_msg, fake_msg, threadId, thread_type)
        except Exception as e:
            logger.error(f'[FQ] Lỗi gửi fake quote: {e}')
            self.replyMessageStyle(f'❌ Lỗi gửi fake quote: {e}', data, threadId, thread_type, color='r', title='FAKE QUOTE', userId=userId)
            return
        _delete_own_command_message(self, message, data, threadId, thread_type, userId)
    if not fake_body:
        real_attach_str = _get_quote_attach_raw_str(data)
        real_cli_type = _get_quote_cli_msg_type(data)
        real_attach_dict = _get_quote_attach_dict(data)
        if real_attach_str and real_cli_type == CLI_MSG_TYPE_MEDIA and (not _looks_like_file(real_attach_dict)):
            is_stk = _looks_like_sticker(real_attach_dict)
            _send(real_attach_str, real_cli_type, is_sticker=is_stk)
            return
        if real_attach_str and (real_cli_type == CLI_MSG_TYPE_FILE or _looks_like_file(real_attach_dict)):
            _send(real_attach_str, CLI_MSG_TYPE_FILE)
            return
        if real_attach_str:
            try:
                logger.error(f'[FQ] Reply có attach nhưng không nhận diện được loại (cliMsgType={real_cli_type}). attach={real_attach_str[:300]}')
            except Exception:
                pass
        _send(attach_str='', cli_msg_type=CLI_MSG_TYPE_TEXT, msg_text='...')
        return
    if _URL_RE.match(fake_body):
        attach_str = _build_manual_photo_attach(fake_body)
        _send(attach_str, CLI_MSG_TYPE_MEDIA)
        return
    m_file = re.match('^\\[file\\](.*)$', fake_body, re.IGNORECASE | re.DOTALL)
    if m_file:
        file_name = m_file.group(1).strip()
        if not file_name:
            self.replyMessageStyle(f'Cần gõ tên file sau [file].\nCú pháp: {self.prefix}fq [file]<tên_file>&<nội_dung> @Tên', data, threadId, thread_type, color='r', title='FAKE QUOTE', userId=userId)
            return
        attach_str = _build_manual_file_attach(file_name)
        _send(attach_str, CLI_MSG_TYPE_FILE)
        return
    if _BARE_FILE_NAME_RE.match(fake_body):
        attach_str = _build_manual_file_attach(fake_body)
        _send(attach_str, CLI_MSG_TYPE_FILE)
        return
    _send(attach_str='', cli_msg_type=CLI_MSG_TYPE_TEXT, msg_text=fake_body)
dependencies = {'name': 'fq', 'permission': 0, 'cooldown': 5, 'description': 'Fake quote', 'alias': ['fakequote', 'fakeq', 'fq2'], 'main': FakeQuoteCommand}