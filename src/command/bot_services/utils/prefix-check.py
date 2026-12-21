from app.core.index import *
from src.services.index import *
import json
def _utf16(s: str) -> int:
    return len(s.encode('utf-16-le')) // 2
_TITLE_FALLBACK = {'SUCCESS': '15a85f', 'WARNING': 'f7b503', 'ERROR': 'db342e'}
def _load_style_mod():
    import importlib.util as _ilu
    import os as _os
    for _rel in ('src/command/chat_bot/style.py',):
        if _os.path.isfile(_rel):
            try:
                _spec = _ilu.spec_from_file_location('style', _os.path.abspath(_rel))
                if _spec and _spec.loader:
                    _mod = _ilu.module_from_spec(_spec)
                    _spec.loader.exec_module(_mod)
                    return _mod
            except Exception:
                pass
    return None
def _psend(self, threadId, type, userId, title_key, body_text, bold_text=''):
    from api.util.msg import Message, Mention
    from api.util.Enum import ThreadType
    import json as _json
    color_fallback = _TITLE_FALLBACK.get(title_key, '15a85f')
    try:
        uname = self.userName(str(userId))
    except Exception:
        uname = str(userId)
    try:
        from src.services.utils.jsonio import read_settings as _rs
        _cfg = _rs(self.uid)
        _ts = _cfg.get('titleStyle', {}) or {}
        _bfs = _cfg.get('bodyFontSize', 11)
    except Exception:
        _ts, _bfs = ({}, 11)
    display_title = title_key
    ttag = None
    mix_info = None
    _mod = _load_style_mod()
    try:
        if _mod is not None:
            _info = _mod.get_title_style(self.uid, title_key)
            display_title = _info.get('text') or title_key
            if _info.get('mix'):
                mix_info = _info
            else:
                _tp = [_info.get('color') or f'c_{color_fallback}']
                if _info.get('bold'):
                    _tp.append('b')
                _tp.append('f_16')
                if _info.get('underline'):
                    _tp.append('u')
                if _info.get('strike'):
                    _tp.append('s')
                if _info.get('italic'):
                    _tp.append('i')
                ttag = ','.join(_tp)
    except Exception:
        pass
    if ttag is None and mix_info is None:
        _tp = [f'c_{color_fallback}', 'b', 'f_16']
        if _ts.get('gc_all') or _ts.get('gcv_all'):
            _tp.append('u')
        if _ts.get('gcv_all'):
            _tp.append('s')
        if _ts.get('italic_all'):
            _tp.append('i')
        ttag = ','.join(_tp)
    _b = []
    if _ts.get('bold_all'):
        _b.append('b')
    if _ts.get('gc_all') or _ts.get('gcv_all'):
        _b.append('u')
    if _ts.get('gcv_all'):
        _b.append('s')
    if _ts.get('italic_all'):
        _b.append('i')
    def _tag(bold):
        parts = list(_b)
        if bold and 'b' not in parts:
            parts.append('b')
        parts.append(f'f_{_bfs}')
        return ','.join(parts)
    head = f'@{uname}\n'
    mention = None
    if type == ThreadType.GROUP:
        try:
            mention = Mention(str(userId), length=_utf16(f'@{uname}'), offset=0)
        except Exception:
            mention = None
    full = head + display_title + '\n' + body_text + bold_text
    styles = []
    cur = _utf16(head)
    if mix_info is not None and _mod is not None:
        try:
            styles.extend(_mod.build_mix_styles(self.uid, display_title, start_cursor=cur, size=16, bold=mix_info.get('bold', False), underline=mix_info.get('underline', False), strike=mix_info.get('strike', False), italic=mix_info.get('italic', False)))
        except Exception:
            styles.append({'start': cur, 'len': _utf16(display_title), 'st': ttag})
    else:
        styles.append({'start': cur, 'len': _utf16(display_title), 'st': ttag})
    cur += _utf16(display_title + '\n')
    if body_text:
        styles.append({'start': cur, 'len': _utf16(body_text), 'st': _tag(False)})
        cur += _utf16(body_text)
    if bold_text:
        styles.append({'start': cur, 'len': _utf16(bold_text), 'st': _tag(True)})
    try:
        msg = Message(text=full, mention=mention) if mention else Message(text=full)
        msg.style = _json.dumps({'styles': styles, 'ver': 0})
        if mention is not None and type == ThreadType.GROUP:
            try:
                return self.sendMentionMessage(msg, threadId, ttl=0)
            except Exception as e:
                logger.error(f'prefix sendMention loi, fallback sendMessage: {e}')
        return self.sendMessage(msg, threadId, type)
    except Exception as e:
        logger.error(f'prefix psend loi: {e}')
        try:
            return self.sendMessage(Message(text=full), threadId, type)
        except Exception:
            return None
def _pick_my_bot(self, bots, userId):
    target_bot = next((b for b in bots if str(b.get('author_id')) == str(userId)), None)
    if target_bot:
        return target_bot
    try:
        lvl = self.permissionLevel(str(userId), '')
    except Exception:
        lvl = 0
    if lvl >= PermissionLevel.BOT_ADMIN.value:
        for b in bots:
            if str(b.get('author_id') or b.get('botId') or b.get('uid') or '') == str(self.uid):
                return b
        if getattr(self, 'imei', None):
            for b in bots:
                if b.get('imei') == self.imei:
                    return b
        if getattr(self, 'is_main_bot', False) and bots:
            return bots[0]
        if len(bots) == 1:
            return bots[0]
        entry = {'username': getattr(self, 'bot', None), 'author_id': str(self.uid), 'imei': getattr(self, 'imei', None), 'prefix': getattr(self, 'prefix', ','), 'session_cookies': getattr(self, 'session_cookies', {}), 'is_main_bot': bool(getattr(self, 'is_main_bot', True)), 'status': True, 'het_han': None, 'private_prefix': getattr(self, 'prefix', ','), 'group_prefix': getattr(self, 'prefix', ',')}
        bots.append(entry)
        return entry
    return None
def botm(self, bots, data):
    uids = extractUids(data)
    if uids:
        for uid in uids:
            uid_str = str(uid)
            if uid_str == str(self.uid):
                for b in bots:
                    if str(b.get('author_id') or b.get('botId') or b.get('uid') or '') == uid_str:
                        return b
                return _pick_my_bot(self, bots, self.uid)
            for b in bots:
                if str(b.get('author_id') or b.get('botId') or b.get('uid') or '') == uid_str:
                    return b
            try:
                mention_name = self.userName(uid_str).strip().lower()
            except Exception:
                mention_name = ''
            if mention_name:
                for b in bots:
                    b_name = str(b.get('username') or '').strip().lower()
                    if b_name and (b_name == mention_name or b_name in mention_name or mention_name in b_name):
                        return b
    text = getattr(data, 'msg', '') if hasattr(data, 'msg') else ''
    if not text and isinstance(data, dict):
        text = data.get('content', '') or data.get('msg', '')
    if text:
        text_lower = text.lower()
        for b in bots:
            b_name = str(b.get('username') or '').strip().lower()
            if b_name and len(b_name) >= 2 and (f'@{b_name}' in text_lower):
                return b
    return None
def _extract_sticker_info(quote) -> dict:
    raw = getattr(quote, 'attach', None)
    if not raw:
        return {}
    try:
        d = json.loads(raw) if isinstance(raw, str) else dict(raw)
    except Exception:
        return {}
    sticker_id = d.get('id') or d.get('stickerId') or d.get('stickerID')
    cate_id = d.get('catId') or d.get('cateId') or d.get('cateID')
    s_type = d.get('type') or d.get('stickerType') or 1
    if sticker_id is None or cate_id is None:
        return {}
    try:
        return {'stickerId': int(sticker_id), 'cateId': int(cate_id), 'type': int(s_type)}
    except (TypeError, ValueError):
        return {}
def _do_change_prefix(self, data, userId, threadId, type, target_bot, data_config, new_prefix):
    new_prefix = (new_prefix or '').strip().split()[0][:5] if new_prefix else ''
    if not new_prefix:
        return _psend(self, threadId, type, userId, 'WARNING', 'Thiếu ký tự prefix mới.')
    target_bot['prefix'] = new_prefix
    target_bot['group_prefix'] = new_prefix
    target_bot['private_prefix'] = new_prefix
    if 'data' not in data_config or not isinstance(data_config['data'], list):
        data_config['data'] = []
    if target_bot not in data_config['data']:
        found = False
        for b in data_config['data']:
            if b.get('author_id') and str(b.get('author_id')) == str(target_bot.get('author_id')) or (b.get('imei') and b.get('imei') == target_bot.get('imei')):
                b['prefix'] = new_prefix
                b['group_prefix'] = new_prefix
                b['private_prefix'] = new_prefix
                found = True
                break
        if not found:
            data_config['data'].append(target_bot)
    save_json(logindb, data_config)
    try:
        if str(target_bot.get('author_id') or target_bot.get('botId') or target_bot.get('uid') or '') == str(self.uid):
            _live = new_prefix
            if isinstance(_live, str) and _live.strip().lower() == 'none':
                _live = ''
            if hasattr(self, 'set_prefix_live'):
                self.set_prefix_live(_live)
            else:
                self.prefix = _live
                self.group_prefix = _live
                self.private_prefix = _live
    except Exception as e:
        logger.error(f'set prefix live loi: {e}')
    try:
        restart_single_bot(target_bot)
    except Exception:
        pass
    _shown = '(không dấu)' if str(new_prefix).strip().lower() == 'none' else new_prefix
    _psend(self, threadId, type, userId, 'SUCCESS', 'Đã đổi prefix thành: ', _shown)
def checkPrefix(self, message, data, userId, threadId, type):
    try:
        text = (message.text or '').strip()
        parts = text.split()
        data_config = load_json(logindb)
        if not isinstance(data_config, dict) or 'data' not in data_config:
            data_config = {'data': []}
        bots = data_config['data']
        uids = extractUids(data)
        target_bot = None
        if uids:
            target_bot = botm(self, bots, data)
            if not target_bot:
                if str(self.uid) in [str(x) for x in uids] or getattr(self, 'is_main_bot', False):
                    if str(self.uid) in [str(x) for x in uids]:
                        target_bot = _pick_my_bot(self, bots, self.uid)
                if not target_bot:
                    if not getattr(self, 'is_main_bot', False) and str(self.uid) not in [str(x) for x in uids]:
                        return
                    return _psend(self, threadId, type, userId, 'ERROR', 'I dont see ur mention id')
            else:
                is_me = str(target_bot.get('author_id') or target_bot.get('botId') or target_bot.get('uid') or '') == str(self.uid)
                if not is_me and (not getattr(self, 'is_main_bot', False)):
                    return
        if not target_bot:
            target_bot = _pick_my_bot(self, bots, userId)
            if not target_bot:
                return _psend(self, threadId, type, userId, 'ERROR', 'I dont know ur bot')
        raw_cmd = getattr(self, 'rawCommand', '').strip().lower()
        mention_words = set()
        if uids:
            for u in uids:
                try:
                    for w in self.userName(str(u)).split():
                        mention_words.add(w.lower())
                except Exception:
                    pass
        if target_bot and target_bot.get('username'):
            for w in str(target_bot.get('username')).split():
                mention_words.add(w.lower())
        tokens = [p for p in parts if not p.startswith('@') and p.lower() not in mention_words]
        cmd_triggers = {'prefix', '+', f"{getattr(self, 'prefix', '')}prefix".lower(), f"{getattr(self, 'prefix', '')}+".lower()}
        arg_tokens = [t for t in tokens if t.lower() not in cmd_triggers]
        if raw_cmd == '+':
            if not arg_tokens:
                if text.startswith('+') and len(text) > 1 and (not uids):
                    return _do_change_prefix(self, data, userId, threadId, type, target_bot, data_config, text[1:].strip())
                return _psend(self, threadId, type, userId, 'WARNING', f'Thiếu ký tự prefix mới. VD: {self.prefix}+ .')
            return _do_change_prefix(self, data, userId, threadId, type, target_bot, data_config, arg_tokens[0])
        if len(parts) >= 2 and parts[1].lower() == 'add':
            if not self.checkPermission(str(userId), threadId, PermissionLevel.BOT_ADMIN.value):
                return self._sendNoPermission(data, str(userId), threadId, type, PermissionLevel.BOT_ADMIN.value)
            quote = getattr(data, 'quote', None)
            if not quote:
                return _psend(self, threadId, type, userId, 'WARNING', f'Hãy reply đúng tin nhắn sticker rồi gõ {self.prefix}prefix add.')
            info = _extract_sticker_info(quote)
            if not info:
                return _psend(self, threadId, type, userId, 'ERROR', 'Không đọc được sticker từ tin nhắn được reply.')
            settings = read_settings(self.uid)
            settings['prefixSticker'] = info
            write_settings(self.uid, settings)
            return _psend(self, threadId, type, userId, 'SUCCESS', 'Stk được đặt rùi nha /-heart')
        if not arg_tokens:
            cur = target_bot.get('prefix') or getattr(self, 'prefix', ',')
            cur = '(không dấu)' if str(cur).strip().lower() == 'none' else cur
            _psend(self, threadId, type, userId, 'SUCCESS', 'Prefix hiện tại: ', cur)
            return
        new_prefix = arg_tokens[0]
        _do_change_prefix(self, data, userId, threadId, type, target_bot, data_config, new_prefix)
    except Exception as e:
        logger.error(f'Prefix error: {e}')
        try:
            _psend(self, threadId, type, userId, 'ERROR', 'Đã xảy ra lỗi')
        except Exception:
            pass
dependencies = {'name': 'prefix', 'alias': ['+'], 'permission': 3, 'description': 'Xem/doi prefix duy nhat. prefix / prefix <ky tu> / + <ky tu> (doi ngay tuc thi). add (reply sticker): luu sticker chao', 'cooldown': 0, 'main': checkPrefix}