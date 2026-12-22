from app.library.packages import *
from src.services.utils.jsonio import *
from api.util.Enum import PermissionLevel, MsgStyle, ThreadType
import json
import os
import sys
import importlib.util
_STYLE_MODULE_CACHE = {'module': None, 'path': None}
_STYLE_CANDIDATE_PATHS = ['src/command/chat_bot/style.py', 'src/commands/chat_bot/style.py', 'src/command/style.py', 'src/commands/style.py', 'command/style.py', 'commands/style.py']
def _find_style_by_scan():
    for base in ('src', '.'):
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in ('__pycache__', 'node_modules', '.git')]
            if 'style.py' in files:
                return os.path.abspath(os.path.join(root, 'style.py'))
    return None
def _import_style_safe():
    if _STYLE_MODULE_CACHE['module'] is not None:
        return _STYLE_MODULE_CACHE['module']
    found_path = None
    for rel in _STYLE_CANDIDATE_PATHS:
        if os.path.isfile(rel):
            found_path = os.path.abspath(rel)
            break
    if not found_path:
        cached = sys.modules.get('style')
        if cached is not None:
            _STYLE_MODULE_CACHE['module'] = cached
            return cached
    if not found_path:
        found_path = _find_style_by_scan()
        if found_path:
            logger.warningw(f'[commandHint] style.py không thấy ở path quen thuộc, tìm được qua quét: {found_path}. Cân nhắc thêm path này vào _STYLE_CANDIDATE_PATHS để không phải quét lại lần sau.')
    if not found_path:
        logger.errorw('[commandHint] KHÔNG tìm thấy style.py ở bất kỳ đâu trong src/')
        return None
    try:
        spec = importlib.util.spec_from_file_location('style', found_path)
        if not spec or not spec.loader:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _STYLE_MODULE_CACHE['module'] = module
        _STYLE_MODULE_CACHE['path'] = found_path
        try:
            sys.modules.setdefault('style', module)
        except Exception:
            pass
        return module
    except Exception as e:
        logger.errorw(f'[commandHint] _import_style_safe lỗi exec {found_path}: {e}')
        return None
COLOR_GREEN = 'c_15a85f'
PSTK_EQUIPPED_PATH = 'data/assets/pstk_lists/_equipped.json'
GREETING_STICKER_URL = ''
def _get_greeting_sticker(userId=None):
    try:
        if os.path.exists(PSTK_EQUIPPED_PATH):
            with open(PSTK_EQUIPPED_PATH, 'r', encoding='utf-8') as f:
                equipped = json.load(f)
            item = equipped.get('global') if isinstance(equipped, dict) else None
            if item and item.get('url'):
                return (item['url'], item.get('w', 512), item.get('h', 512))
    except Exception as e:
        logger.errorw(f'[commandHint] đọc sticker chào chung lỗi: {e}')
    if GREETING_STICKER_URL:
        return (GREETING_STICKER_URL, 512, 512)
    return (None, 512, 512)
def _dem_utf16(s):
    return len(s.encode('utf-16-le')) // 2
def _rich_style_tag(self, style):
    if not style:
        return None
    if 'f_' in style:
        return style
    from src.services.utils.jsonio import read_settings
    cfg = read_settings(self.uid)
    body_size = cfg.get('bodyFontSize', 12)
    title_size = cfg.get('titleFontSize', 12)
    if style == 'b':
        return f'b,f_{body_size}'
    if style.endswith('+b'):
        return f'{style[:-2]},b,f_{title_size}'
    return f'{style},f_{body_size}'
def _send_with_mention(self, msg, threadId, type):
    if getattr(msg, 'mention', None) and type == ThreadType.GROUP:
        try:
            return self.sendMentionMessage(msg, threadId, ttl=0)
        except Exception as e:
            logger.errorw(f'[mention] sendMentionMessage lỗi, fallback sendMessage thường: {e}')
    return self.sendMessage(msg, threadId, type)
def _reply_rich(self, data, threadId, type, parts, quote=True, userId=None):
    from api.util.msg import Message, Mention
    prefix_tag = ''
    mention = None
    if not quote and userId:
        try:
            name = self.userName(userId)
            prefix_tag = f'@{name}\n'
            mention = Mention(userId, length=_dem_utf16(f'@{name}'), offset=0)
        except Exception:
            pass
    _gc_all = False
    _gcv_all = False
    _bold_all = False
    _mix_all = False
    _italic_all = False
    try:
        from src.services.utils.jsonio import read_settings as _rs
        _title_cfg = _rs(self.uid).get('titleStyle', {})
        _gc_all = _title_cfg.get('gc_all', False)
        _gcv_all = _title_cfg.get('gcv_all', False)
        _bold_all = _title_cfg.get('bold_all', False)
        _mix_all = _title_cfg.get('mix_all', False)
        _italic_all = _title_cfg.get('italic_all', False)
    except Exception:
        pass
    cursor = _dem_utf16(prefix_tag)
    styles = []
    out = []
    for text, style in parts:
        stripped = text.rstrip('\n')
        if _mix_all and stripped:
            try:
                _sm = _import_style_safe()
                if _sm is None:
                    raise RuntimeError('style.py không load được')
                build_mix_styles = _sm.build_mix_styles
                extra = []
                if _gc_all or _gcv_all:
                    extra.append('u')
                if _gcv_all:
                    extra.append('s')
                if _bold_all:
                    extra.append('b')
                mix_ranges = list(build_mix_styles(self.uid, stripped, start_cursor=cursor, bold=_bold_all, underline=bool(_gc_all or _gcv_all), strike=_gcv_all, italic=_italic_all))
                styles.extend(mix_ranges)
            except Exception as e:
                logger.errorw(f'[rich] build_mix_styles lỗi, dùng tag thường: {e}')
                tag = _rich_style_tag(self, style) or 'f_12'
                styles.append({'start': cursor, 'len': _dem_utf16(stripped), 'st': tag})
            out.append(text)
            cursor += _dem_utf16(text)
            continue
        tag = _rich_style_tag(self, style)
        if _gc_all or _gcv_all or _bold_all or _italic_all:
            if tag:
                tag_parts = tag.split(',')
                if (_gc_all or _gcv_all) and 'u' not in tag_parts:
                    tag_parts.append('u')
                if _gcv_all and 's' not in tag_parts:
                    tag_parts.append('s')
                if _bold_all and 'b' not in tag_parts:
                    tag_parts.append('b')
                if _italic_all and 'i' not in tag_parts:
                    tag_parts.append('i')
                tag = ','.join(tag_parts)
            else:
                from src.services.utils.jsonio import read_settings as _rs2
                _sz = _rs2(self.uid).get('bodyFontSize', 12)
                extra = []
                if _gc_all or _gcv_all:
                    extra.append('u')
                if _gcv_all:
                    extra.append('s')
                if _bold_all:
                    extra.append('b')
                if _italic_all:
                    extra.append('i')
                tag = f'f_{_sz}' + (',' + ','.join(extra) if extra else '')
        if tag and stripped:
            styles.append({'start': cursor, 'len': _dem_utf16(stripped), 'st': tag})
        out.append(text)
        cursor += _dem_utf16(text)
    full_text = prefix_tag + ''.join(out)
    style_json = json.dumps({'styles': styles, 'ver': 0}) if styles else None
    try:
        msg = Message(text=full_text, mention=mention) if mention else Message(text=full_text)
        if style_json:
            msg.style = style_json
        if quote:
            return self.replyMessage(msg, data, threadId, type)
        else:
            return _send_with_mention(self, msg, threadId, type)
    except Exception as e:
        logger.errorw(f'[rich] gửi tin style lỗi: {e}')
        try:
            if quote:
                return self.replyMessage(Message(text=full_text), data, threadId, type)
            else:
                return self.sendMessage(Message(text=full_text), threadId, type)
        except Exception:
            try:
                return self.sendMessage(Message(text=full_text), threadId, type)
            except Exception:
                return None
def load_command_config(uid: str) -> dict:
    data = read_settings(uid) or {}
    cmds = data.get('command', [])
    return {c['name']: c for c in cmds if isinstance(c, dict) and 'name' in c}
def load_full_bot_config(uid: str) -> dict:
    path = f'data/config/bot/Data-{uid}.json'
    return load_json(path, {'command': [], 'offThreads': []})
def write_command_config(uid: str, commands: dict):
    def _mut(data: dict) -> dict:
        if not isinstance(data.get('command'), list):
            data['command'] = []
        by_name = {c['name']: c for c in data['command'] if isinstance(c, dict) and 'name' in c}
        for name, deps in commands.items():
            if name in by_name:
                entry = by_name[name]
                entry['alias'] = list(deps.get('alias', []))
                entry['permission'] = deps.get('permission', entry.get('permission', PermissionLevel.USER.value))
                entry['description'] = deps.get('description', entry.get('description', ''))
                entry['cooldown'] = deps.get('cooldown', entry.get('cooldown', 0))
            else:
                entry = {'name': name, 'permission': deps.get('permission', PermissionLevel.USER.value), 'description': deps.get('description', ''), 'alias': list(deps.get('alias', [])), 'cooldown': deps.get('cooldown', 0), 'status': deps.get('status', True)}
                data['command'].append(entry)
                by_name[name] = entry
        data['command'] = [c for c in data['command'] if isinstance(c, dict) and c.get('name') in commands]
        return data
    update_settings(uid, _mut)
def removeMention(self, data) -> str:
    try:
        content = data.get('content', '')
        if isinstance(content, dict):
            content = content.get('title', content)
        mentions = data.get('mentions') or []
        if not isinstance(content, str):
            return ''
        if isinstance(mentions, str):
            try:
                import json as _json
                mentions = _json.loads(mentions)
            except Exception:
                mentions = []
        if not isinstance(mentions, list):
            mentions = []
        mentions = sorted(mentions, key=lambda x: x.get('pos', 0), reverse=True)
        for m in mentions:
            pos = m.get('pos', 0)
            length = m.get('len', 0)
            content = content[:pos] + content[pos + length:]
        return ' '.join(content.split()).strip()
    except Exception:
        return ''
def loader(self, command_dir: str) -> dict:
    commands: dict = {}
    if command_dir not in sys.path:
        sys.path.insert(0, command_dir)
    global _LOADER_FILE_CACHE
    try:
        _LOADER_FILE_CACHE
    except NameError:
        _LOADER_FILE_CACHE = {}
    for root, dirs, files in os.walk(command_dir):
        dirs[:] = [d for d in dirs if d not in ('__pycache__', '.git', 'node_modules')]
        for file in sorted(files):
            if not file.endswith('.py') or file.startswith('__'):
                continue
            path = os.path.join(root, file)
            module_name = os.path.relpath(path, command_dir).replace(os.sep, '.').replace('.py', '')
            try:
                mtime = os.path.getmtime(path)
                cached = _LOADER_FILE_CACHE.get(path)
                if cached is not None and cached[0] == mtime:
                    dep_list = cached[1]
                else:
                    spec = importlib.util.spec_from_file_location(module_name, path)
                    if not spec or not spec.loader:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    module.__package__ = module_name.rpartition('.')[0]
                    sys.modules[module_name] = module
                    spec.loader.exec_module(module)
                    if not hasattr(module, 'dependencies'):
                        _LOADER_FILE_CACHE[path] = (mtime, [])
                        continue
                    raw_deps = module.dependencies
                    dep_list = raw_deps if isinstance(raw_deps, list) else [raw_deps]
                    _LOADER_FILE_CACHE[path] = (mtime, dep_list)
                for raw in dep_list:
                    deps = dict(raw)
                    deps.setdefault('permission', PermissionLevel.USER.value)
                    deps.setdefault('noPrefix', False)
                    deps.setdefault('is_main', False)
                    deps.setdefault('alias', [])
                    deps.setdefault('cooldown', 0)
                    deps.setdefault('status', True)
                    if deps['is_main'] and (not self.is_main_bot):
                        continue
                    name = deps.get('name')
                    main = deps.get('main')
                    if not name or not callable(main):
                        continue
                    on_load = deps.get('onLoad')
                    if callable(on_load):
                        try:
                            on_load(self)
                        except Exception as _ol_e:
                            logger.error(f'onLoad thất bại: {name} | {_ol_e}')
                    deps['_src'] = path
                    commands[name] = deps
            except Exception as e:
                logger.error(f'Load thất bại: {path} | {e}')
    write_command_config(self.uid, commands)
    seen_hooks = set()
    hooks = []
    for _iname, _ideps in commands.items():
        _hook = _ideps.get('intercept')
        if callable(_hook) and id(_hook) not in seen_hooks:
            seen_hooks.add(id(_hook))
            hooks.append((_iname, _hook))
    self._intercept_hooks = hooks
    return commands
class commandHandles:
    _cooldown_cache: dict = {}
    def permissionLevel(self, userId: str, threadId: str) -> int:
        settings = read_settings(self.uid)
        if userId in settings.get('ownerAdmin', []):
            return PermissionLevel.ROOT_OWNER.value
        if userId in settings.get('ownerPhuAdmin', []):
            return PermissionLevel.OWNER.value
        if userId in settings.get('developerAdmin', []):
            return PermissionLevel.DEVELOPER.value
        if userId in settings.get('highAdmin', []):
            return PermissionLevel.HIGH_ADMIN.value
        if userId in settings.get('adminBot', []):
            return PermissionLevel.BOT_ADMIN.value
        if userId in settings.get('groupAdmin', {}).get(threadId, []):
            return PermissionLevel.GROUP_ADMIN.value
        return PermissionLevel.USER.value
    def checkPermission(self, userId: str, threadId: str, level: int) -> bool:
        return level == 0 or self.permissionLevel(userId, threadId) >= level
    def _sendCommandHint(self, data, userId, threadId, type):
        name = self.userName(userId)
        body_template = None
        _style_mod = _import_style_safe()
        try:
            if _style_mod is not None:
                body_template = _style_mod.get_active_style_text(self)
        except Exception as e:
            logger.errorw(f'[commandHint] đọc style đang dùng lỗi, dùng mặc định: {e}')
        if not body_template:
            body_template = 'Gõ {prefix}menu để xem danh sách lệnh\nGõ {prefix}help để xem hướng dẫn sử dụng bot'
        try:
            body = body_template.format(name=name, prefix=self.prefix)
        except Exception:
            body = body_template
        _title_text = 'SUCCESS\n'
        _tag = f'{COLOR_GREEN}+b'
        _mix_on = False
        try:
            if _style_mod is None:
                _style_mod = _import_style_safe()
            if _style_mod is None:
                raise RuntimeError('style.py không load được (xem log _import_style_safe phía trên)')
            get_title_style = _style_mod.get_title_style
            build_title_tag = _style_mod.build_title_tag
            build_mix_styles = _style_mod.build_mix_styles
            _ts = get_title_style(self.uid, 'SUCCESS')
            _title_text = _ts['text'] + '\n'
            _mix_on = bool(_ts.get('mix'))
            if not _mix_on:
                _tag = build_title_tag(self.uid, 'SUCCESS')
        except Exception as e:
            logger.errorw(f'[commandHint] đọc titleStyle lỗi, dùng SUCCESS mặc định: {e}')
        stk_url, stk_w, stk_h = _get_greeting_sticker(userId)
        if stk_url:
            try:
                self.sendCustomSticker(staticImgUrl=stk_url, animationImgUrl=stk_url, threadId=threadId, threadType=type, width=stk_w, height=stk_h, ttl=3600000)
            except Exception as e:
                logger.errorw(f'[commandHint] gửi kèm sticker chào lỗi: {e}')
        _mix_all_on = False
        try:
            from src.services.utils.jsonio import read_settings as _rs3
            _mix_all_on = bool(_rs3(self.uid).get('titleStyle', {}).get('mix_all', False))
        except Exception:
            pass
        if _mix_on and (not _mix_all_on):
            self._sendCommandHintMixed(userId, threadId, type, _ts['text'], body)
            return
        parts = [(_title_text, _tag), (body, 'f_12')]
        _reply_rich(self, data, threadId, type, parts, quote=False, userId=userId)
    def _sendCommandHintMixed(self, userId, threadId, type, title_text, body):
        import json as _json
        from api.util.msg import Message, Mention
        _sm = _import_style_safe()
        if _sm is None:
            logger.errorw('[commandHint] _sendCommandHintMixed: không load được style.py')
            return
        build_mix_styles = _sm.build_mix_styles
        _utf16_len = _sm._utf16_len
        ts_now = {}
        try:
            ts_now = read_settings(self.uid).get('titleStyle', {})
        except Exception:
            pass
        _bold_all = ts_now.get('bold_all', False)
        _gc_all = ts_now.get('gc_all', False)
        _gcv_all = ts_now.get('gcv_all', False)
        prefix_tag = ''
        mention = None
        try:
            name = self.userName(userId)
            prefix_tag = f'@{name}\n'
            mention = Mention(userId, length=_utf16_len(f'@{name}'), offset=0)
        except Exception:
            pass
        tag_len = _utf16_len(prefix_tag)
        full_text = f'{prefix_tag}{title_text}\n{body}' if body else f'{prefix_tag}{title_text}'
        styles = list(build_mix_styles(self.uid, title_text, start_cursor=tag_len, size=16, bold=True, underline=bool(_gc_all or _gcv_all), strike=bool(_gcv_all)))
        if body:
            body_start = tag_len + _utf16_len(title_text + '\n')
            body_parts = []
            if _bold_all:
                body_parts.append('b')
            if _gc_all or _gcv_all:
                body_parts.append('u')
            if _gcv_all:
                body_parts.append('s')
            body_parts.append('f_12')
            styles.append({'start': body_start, 'len': _utf16_len(body), 'st': ','.join(body_parts)})
        try:
            msg = Message(text=full_text, mention=mention) if mention else Message(text=full_text)
            msg.style = _json.dumps({'styles': styles, 'ver': 0})
            _send_with_mention(self, msg, threadId, type)
        except Exception as e:
            logger.errorw(f'[commandHint] gửi mix lỗi: {e}')
            try:
                self.sendMessage(Message(text=full_text), threadId, type)
            except Exception:
                pass
    def _sendCommandSuggestions(self, data, userId, threadId, type, raw_cmd, config):
        import difflib
        all_names = set(config.keys()) | set(getattr(self, 'commands', {}).keys())
        alias_map = {}
        for name, conf in config.items():
            for a in conf.get('alias', []):
                alias_map[a] = name
        all_names |= set(alias_map.keys())
        matches = difflib.get_close_matches(raw_cmd, all_names, n=5, cutoff=0.6)
        if len(raw_cmd) >= 3:
            prefix_matches = [n for n in all_names if n.startswith(raw_cmd[:4]) and n != raw_cmd]
            for m in prefix_matches:
                if m not in matches:
                    matches.append(m)
        real_names = []
        for m in matches:
            real = alias_map.get(m, m)
            if real not in real_names:
                real_names.append(real)
        real_names = real_names[:6]
        try:
            _sm_w = _import_style_safe()
            if _sm_w is None:
                raise RuntimeError('style.py không load được')
            get_title_style = _sm_w.get_title_style
            build_title_tag = _sm_w.build_title_tag
            _ts_w = get_title_style(self.uid, 'WARNING')
            _tag_w = build_title_tag(self.uid, 'WARNING')
            _title_warn = _ts_w['text'] + '\n'
        except Exception:
            _title_warn = 'WARNING\n'
            _tag_w = 'c_f7b503+b'
        if not real_names:
            parts = [
                (_title_warn, _tag_w),
                (f'Không tìm thấy lệnh "{raw_cmd}"\n', 'f_12'),
                (f'Gõ {self.prefix}menu để xem danh sách lệnh.', 'f_12'),
            ]
            _reply_rich(self, data, threadId, type, parts)
            return
        parts = [(_title_warn, _tag_w), (f'Không tìm thấy lệnh "{raw_cmd}"\n', 'f_12'), ('Có phải bạn muốn dùng:\n\n', 'f_12')]
        for name in real_names:
            conf = config.get(name, {})
            perm = conf.get('permission', 0)
            label = PermissionLevel.label(perm) if hasattr(PermissionLevel, 'label') else ''
            suffix = f' [{label}]' if label else ''
            parts.append((f'{self.prefix}{name}', 'b'))
            parts.append((f'{suffix}\n', 'f_12'))
        _reply_rich(self, data, threadId, type, parts)
    def _sendNoPermission(self, data, userId, threadId, type, required_level: int):
        from api.util.msg import Mention
        _level_name = {0: 'Người dùng', 1: 'Group admin', 2: 'Bot admin', 3: 'High admin', 4: 'Developer', 5: 'Owner Phụ', 6: 'Owner Gốc'}
        user_level = self.permissionLevel(userId, threadId)
        user_label = _level_name.get(user_level, str(user_level))
        needed_label = _level_name.get(required_level, str(required_level))
        name = self.userName(userId)
        mention_obj = Mention(userId, offset=0, length=len(name))
        msg = f'Quyền hạn của bạn hiện tại là: {user_label}, lệnh yêu cầu quyền: {needed_label}'
        self.sendReaction(data, '🔒', threadId, type, 100000000)
        try:
            _sm_i = _import_style_safe()
            if _sm_i is None:
                raise RuntimeError('style.py không load được')
            get_title_style = _sm_i.get_title_style
            build_title_tag = _sm_i.build_title_tag
            _ts_i = get_title_style(self.uid, 'IGNORE')
            _tag_i = build_title_tag(self.uid, 'IGNORE')
            _title_ignore = _ts_i['text']
            _reply_rich(self, data, threadId, type, [(_title_ignore + '\n', _tag_i), (msg, 'f_12')])
        except Exception:
            self.replyMessageStyle(msg, data, threadId, type, color='r', title='IGNORE', userId=userId)
    def checkCooldown(self, userId: str, cmd: str, seconds: int) -> float:
        if seconds <= 0:
            return 0.0
        key = (userId, cmd)
        now = time.time()
        last = self._cooldown_cache.get(key)
        if last is None:
            self._cooldown_cache[key] = now
            return 0.0
        remain = seconds - (now - last)
        if remain > 0:
            return remain
        self._cooldown_cache[key] = now
        return 0.0
    _SPAM_WINDOW_SEC = 1.0
    _SPAM_MAX_IN_WINDOW = 4
    _SPAM_LOCK_SEC = 10
    _spam_hits: dict = {}
    _spam_locked: dict = {}
    _bot_uids_cache: tuple = (0, 0, frozenset())
    def _is_bot_uid(self, userId) -> bool:
        try:
            uid_s = str(userId)
            if uid_s == str(self.uid):
                return True
        except Exception:
            return False
        try:
            from api.util.paths import logindb
            st = os.stat(logindb)
            cm, cs, cuids = commandHandles._bot_uids_cache
            if cm != st.st_mtime_ns or cs != st.st_size:
                from src.services.utils.jsonio import load_json
                data_config = load_json(logindb)
                cuids = frozenset(str(b.get('uid')) for b in (data_config.get('data', []) if isinstance(data_config, dict) else []) if b.get('uid'))
                commandHandles._bot_uids_cache = (st.st_mtime_ns, st.st_size, cuids)
            if uid_s in cuids:
                return True
        except Exception:
            pass
        return False
    def _check_spam_lock(self, userId: str, threadId: str, type) -> bool:
        if self._is_bot_uid(userId):
            return False
        try:
            if self.permissionLevel(userId, threadId) >= PermissionLevel.DEVELOPER.value:
                return False
        except Exception:
            pass
        now = time.time()
        locked_until = self._spam_locked.get(userId, 0)
        if now < locked_until:
            return True
        hits = self._spam_hits.get(userId, [])
        hits = [t for t in hits if now - t <= self._SPAM_WINDOW_SEC]
        hits.append(now)
        self._spam_hits[userId] = hits
        if len(hits) <= self._SPAM_MAX_IN_WINDOW:
            return False
        self._spam_hits[userId] = []
        self._spam_locked[userId] = now + self._SPAM_LOCK_SEC
        return True
    def loadcommands(self, message, data, userId: str, threadId: str, type) -> bool:
        text = removeMention(self, data)
        if not text:
            return False
        tokens = text.split()
        if not tokens:
            return False
        _settings = read_settings(self.uid) or {}
        _bot_on_map = _settings.get('botOn', {})
        _bot_is_off = not _bot_on_map.get(str(threadId))
        if _bot_is_off and self.permissionLevel(userId, threadId) < PermissionLevel.HIGH_ADMIN.value:
            return False
        _pfx_raw = getattr(self, 'prefix', '') or ''
        _no_prefix_mode = not _pfx_raw or _pfx_raw.strip().lower() == 'none'
        _hooks = getattr(self, '_intercept_hooks', None)
        if _hooks is None:
            _hooks = [(_n, _d.get('intercept')) for _n, _d in self.commands.items() if callable(_d.get('intercept'))]
        for _iname, _hook in _hooks:
            try:
                if _hook(self, message, data, userId, threadId, type):
                    return True
            except Exception as e:
                logger.errorw(f'[intercept] {_iname} lỗi: {e}')
        if _no_prefix_mode:
            has_prefix = True
            if has_prefix and (not text.strip()):
                self._sendCommandHint(data, userId, threadId, type)
                return True
            raw_cmd = tokens[0].lower()
        else:
            has_prefix = text.startswith(self.prefix)
            if has_prefix and (not text[len(self.prefix):].strip()):
                self._sendCommandHint(data, userId, threadId, type)
                return True
            raw_cmd = text[len(self.prefix):].split()[0].lower() if has_prefix else tokens[0].lower()
        config = load_command_config(self.uid)
        command = self.commands.get(raw_cmd)
        real_cmd = raw_cmd
        if not command:
            for name, conf in config.items():
                if raw_cmd in conf.get('alias', []):
                    command = self.commands.get(name)
                    real_cmd = name
                    break
        if not command:
            if has_prefix:
                self._sendCommandSuggestions(data, userId, threadId, type, raw_cmd, config)
                return True
            return False
        self.rawCommand = raw_cmd
        self.commandName = real_cmd
        self.hasPrefix = has_prefix
        if not has_prefix and (not command.get('noPrefix', False)):
            return False
        if self._check_spam_lock(userId, threadId, type):
            try:
                from api.app.apiclient import pool as _bg_pool
                def _send_cd_react():
                    try:
                        self.sendReaction(data, '🕑', threadId, type, 100000000)
                    except Exception:
                        pass
                _bg_pool.submit(_send_cd_react)
            except Exception as cd:
                logger.errorw(f'Cooldown err {cd}')
            return True
        conf = config.get(real_cmd, {})
        if not conf.get('status', command.get('status', True)):
            return False
        _grp_off = (_settings.get('groupCommandsOff') or {}).get(str(threadId), [])
        if isinstance(_grp_off, list) and real_cmd in _grp_off and self.permissionLevel(userId, threadId) < PermissionLevel.HIGH_ADMIN.value:
            return False
        _maintenance = _settings.get('maintenance', [])
        if real_cmd in _maintenance:
            user_level_check = self.permissionLevel(userId, threadId)
            if user_level_check < PermissionLevel.HIGH_ADMIN.value:
                try:
                    _sm_m = _import_style_safe()
                    if _sm_m is None:
                        raise RuntimeError('style.py không load được')
                    get_title_style = _sm_m.get_title_style
                    build_title_tag = _sm_m.build_title_tag
                    _ts_m = get_title_style(self.uid, 'WARNING')
                    _tag_m = build_title_tag(self.uid, 'WARNING')
                    _reply_rich(self, data, threadId, type, [(_ts_m['text'] + '\n', _tag_m), (f'Lệnh {real_cmd} hiện đang trong chế độ bảo trì.\nVui lòng quay lại sử dụng sau khi lệnh đã hoàn thiện!', 'f_12')])
                except Exception:
                    self.replyMessageStyle(f'Lệnh {real_cmd} hiện đang trong chế độ bảo trì.\nVui lòng quay lại sử dụng sau khi lệnh đã hoàn thiện!', data, threadId, type, color='yl', title='WARNING', userId=userId)
                return True
        level = conf.get('permission', command.get('permission', 0))
        if not self.checkPermission(userId, threadId, level):
            self._sendNoPermission(data, userId, threadId, type, level)
            return True
        if raw_cmd != real_cmd:
            if has_prefix and (not _no_prefix_mode):
                text = text.replace(f'{self.prefix}{raw_cmd}', f'{self.prefix}{real_cmd}', 1)
            else:
                _toks = text.split(None, 1)
                if _toks and _toks[0].lower() == raw_cmd:
                    text = real_cmd + ((' ' + _toks[1]) if len(_toks) > 1 else '')
        _src = str(command.get('_src', '')).replace('\\', '/')
        if 'src/command/games' in _src:
            try:
                from src.command.games._account_shared import check_frozen
                if check_frozen(self, userId, threadId, type, data):
                    return True
            except Exception:
                pass
        if isinstance(_settings.get('cmdAutoReact'), bool):
            _cmd_auto_react = _settings['cmdAutoReact']
        else:
            _cmd_auto_react = os.environ.get('CMD_AUTO_REACT', '1') == '1'
        _cmd_react_icon = str(_settings.get('cmdReactIcon') or '/-thanks')
        from api.util.msg import Message
        try:
            if _cmd_auto_react:
                def _async_react():
                    try:
                        self.sendReaction(data, _cmd_react_icon, threadId, type, 100000000)
                    except Exception:
                        pass
                try:
                    from api.app.apiclient import pool as _bg_pool
                    _bg_pool.submit(_async_react)
                except Exception:
                    pass
            command['main'](self, Message(text=text), data, userId, threadId, type)
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            err_name = e.__class__.__name__
            logger.errorw(f'Lỗi lệnh {real_cmd}: {err_name}: {e}\n{tb}')
            print(f'[CMD ERROR] {real_cmd}: {err_name}: {e}\n{tb}')
            try:
                self.sendMessageStyle(f'Lệnh {real_cmd} bị lỗi, đã ghi log cho dev kiểm tra.\n({err_name}: {e})', threadId, type, color='r', title='ERROR', userId=userId)
            except Exception as e2:
                logger.errorw(f'Lỗi lệnh {real_cmd}: gửi thông báo lỗi cũng thất bại: {e2}')
                try:
                    self.sendMessage(Message(text=f'Lệnh {real_cmd} bị lỗi: {err_name}: {e}'), threadId, type)
                except Exception:
                    pass
        return True