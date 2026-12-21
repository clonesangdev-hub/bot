from app.core.index import *
from app.module.commandLoader import removeMention
import os, random, threading, time, json
DEFAULT_SIZE = 13
SIZE = DEFAULT_SIZE
DIFFICULTY_BOARD_SIZE = {1: 3, 2: 5, 3: 9, 4: 13}
def board_size_for_difficulty(difficulty, default=DEFAULT_SIZE):
    return DIFFICULTY_BOARD_SIZE.get(difficulty, default)
def win_length_for_size(size):
    if size <= 3:
        return 3
    if size <= 5:
        return 4
    return 5
def cell_to_num(r, c, size=SIZE):
    return r * size + c + 1
def num_to_cell(n, size=SIZE):
    n -= 1
    return n // size, n % size
_DIRECTIONS = [(0, 1), (1, 0), (1, 1), (1, -1)]
class Board:
    def __init__(self, size=SIZE):
        self.size = size
        self.win_len = win_length_for_size(size)
        self.cells = [[0] * size for _ in range(size)]
        self.history = []
    def in_bounds(self, r, c):
        return 0 <= r < self.size and 0 <= c < self.size
    def place(self, r, c, symbol):
        self.cells[r][c] = symbol
        self.history.append((r, c))
    def undo_last(self):
        if not self.history:
            return
        r, c = self.history.pop()
        self.cells[r][c] = 0
    def last_move(self):
        return self.history[-1] if self.history else None
    def is_full(self):
        return len(self.history) >= self.size * self.size
    def empty_cells(self):
        return [(r, c) for r in range(self.size) for c in range(self.size)
                if self.cells[r][c] == 0]
    def _run_in_dir(self, r, c, dr, dc, symbol):
        cells = []
        rr, cc = r + dr, c + dc
        while self.in_bounds(rr, cc) and self.cells[rr][cc] == symbol:
            cells.append((rr, cc))
            rr += dr
            cc += dc
        return cells
    def get_win_line(self, r, c, symbol):
        for dr, dc in _DIRECTIONS:
            forward = self._run_in_dir(r, c, dr, dc, symbol)
            backward = self._run_in_dir(r, c, -dr, -dc, symbol)
            line = list(reversed(backward)) + [(r, c)] + forward
            if len(line) >= self.win_len:
                return line
        return None
    def check_win(self, r, c, symbol):
        return self.get_win_line(r, c, symbol) is not None
    def has_any_win(self):
        for r in range(self.size):
            for c in range(self.size):
                v = self.cells[r][c]
                if v != 0 and self.check_win(r, c, v):
                    return v
        return 0
    def candidate_moves(self, radius=2):
        if not self.history:
            mid = self.size // 2
            return [(mid, mid)]
        candidates = set()
        for (r, c) in self.history:
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    rr, cc = r + dr, c + dc
                    if self.in_bounds(rr, cc) and self.cells[rr][cc] == 0:
                        candidates.add((rr, cc))
        if not candidates:
            candidates = set(self.empty_cells())
        return list(candidates)
_SCORE_FIVE       = 100_000_000
_SCORE_OPEN_FOUR  = 5_000_000
_SCORE_FOUR       = 500_000
_SCORE_OPEN_THREE = 50_000
_SCORE_THREE      = 5_000
_SCORE_OPEN_TWO   = 500
_SCORE_TWO        = 100
_DIFFICULTY_DEFENSE_WEIGHT = {1: 0.5, 2: 0.75, 3: 0.95, 4: 1.05}
_DIFFICULTY_NOISE = {1: 3000, 2: 1200, 3: 300, 4: 0}
_DIFFICULTY_LOOKAHEAD_TOPN = {1: 0, 2: 0, 3: 6, 4: 10}
class CaroAI:
    def __init__(self, difficulty=3):
        self.difficulty = difficulty
        self.defense_weight = _DIFFICULTY_DEFENSE_WEIGHT.get(difficulty, 1.0)
        self.noise = _DIFFICULTY_NOISE.get(difficulty, 500)
        self.lookahead_topn = _DIFFICULTY_LOOKAHEAD_TOPN.get(difficulty, 0)
        self._last_eval_count = 0
        self._last_time_ms = 0
    def best_move(self, board, my_symbol):
        start = time.time()
        self._last_eval_count = 0
        opp_symbol = 1 if my_symbol == 2 else 2
        candidates = board.candidate_moves(radius=2)
        if board.size <= 3:
            move = self._minimax_root(board, my_symbol, opp_symbol,
                                       max_depth=board.size * board.size)
            self._last_time_ms = int((time.time() - start) * 1000)
            return move
        scored = []
        for (r, c) in candidates:
            self._last_eval_count += 1
            atk = self._score_cell(board, r, c, my_symbol)
            dfn = self._score_cell(board, r, c, opp_symbol)
            score = atk + self.defense_weight * dfn
            if self.noise:
                score += random.uniform(0, self.noise)
            scored.append((score, r, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        if self.lookahead_topn:
            scored = self._refine_with_lookahead(board, scored[:self.lookahead_topn],
                                                   my_symbol, opp_symbol) + scored[self.lookahead_topn:]
            scored.sort(key=lambda x: x[0], reverse=True)
        self._last_time_ms = int((time.time() - start) * 1000)
        if not scored:
            empties = board.empty_cells()
            return random.choice(empties) if empties else (0, 0)
        best_score = scored[0][0]
        top = [s for s in scored if s[0] >= best_score - 1e-6]
        _, r, c = random.choice(top) if len(top) > 1 and self.noise else scored[0]
        return r, c
    def stats(self):
        return f"{self._last_eval_count} ô đánh giá · {self._last_time_ms}ms"
    def _score_cell(self, board, r, c, symbol):
        total = 0
        for dr, dc in _DIRECTIONS:
            total += self._score_direction(board, r, c, dr, dc, symbol)
        return total
    def _score_direction(self, board, r, c, dr, dc, symbol):
        win_len = board.win_len
        def val(rr, cc):
            if not board.in_bounds(rr, cc):
                return -1
            return board.cells[rr][cc]
        count = 1
        rr, cc = r + dr, c + dc
        while val(rr, cc) == symbol:
            count += 1
            rr += dr
            cc += dc
        open_forward = val(rr, cc) == 0
        rr, cc = r - dr, c - dc
        while val(rr, cc) == symbol:
            count += 1
            rr -= dr
            cc -= dc
        open_backward = val(rr, cc) == 0
        open_ends = int(open_forward) + int(open_backward)
        if count >= win_len:
            return _SCORE_FIVE
        if count == win_len - 1:
            return _SCORE_OPEN_FOUR if open_ends == 2 else (_SCORE_FOUR if open_ends == 1 else 0)
        if count == win_len - 2:
            return _SCORE_OPEN_THREE if open_ends == 2 else (_SCORE_THREE if open_ends == 1 else 0)
        if count == win_len - 3:
            return _SCORE_OPEN_TWO if open_ends == 2 else (_SCORE_TWO if open_ends == 1 else 0)
        return count
    def _refine_with_lookahead(self, board, top_candidates, my_symbol, opp_symbol):
        refined = []
        for (score, r, c) in top_candidates:
            board.place(r, c, my_symbol)
            if board.check_win(r, c, my_symbol):
                board.undo_last()
                refined.append((_SCORE_FIVE, r, c))
                continue
            reply_candidates = board.candidate_moves(radius=2)
            worst_case = 0
            for (rr, cc) in reply_candidates:
                self._last_eval_count += 1
                reply_score = self._score_cell(board, rr, cc, opp_symbol)
                if reply_score > worst_case:
                    worst_case = reply_score
            board.undo_last()
            refined.append((score - 0.5 * worst_case, r, c))
        return refined
    def _minimax_root(self, board, my_symbol, opp_symbol, max_depth=9):
        best_score = None
        best_move = None
        candidates = board.empty_cells() or [(0, 0)]
        random.shuffle(candidates)
        for (r, c) in candidates:
            board.place(r, c, my_symbol)
            self._last_eval_count += 1
            if board.check_win(r, c, my_symbol):
                score = _SCORE_FIVE
            else:
                score = -self._minimax(board, opp_symbol, my_symbol, max_depth - 1,
                                        -10**9, 10**9)
            board.undo_last()
            if best_score is None or score > best_score:
                best_score = score
                best_move = (r, c)
        return best_move or candidates[0]
    def _minimax(self, board, turn_symbol, other_symbol, depth, alpha, beta):
        if board.is_full() or depth <= 0:
            return 0
        best = -10**9
        for (r, c) in board.empty_cells():
            board.place(r, c, turn_symbol)
            self._last_eval_count += 1
            if board.check_win(r, c, turn_symbol):
                val = _SCORE_FIVE - (9 - depth)
            else:
                val = -self._minimax(board, other_symbol, turn_symbol, depth - 1, -beta, -alpha)
            board.undo_last()
            if val > best:
                best = val
            if best > alpha:
                alpha = best
            if alpha >= beta:
                break
        return best
DIFFICULTY_NAMES = {1: "Dễ", 2: "Trung bình", 3: "Khó", 4: "Ác mộng"}
TURN_TIMEOUT = 30
HUMAN_SYMBOL = 1
BOT_SYMBOL = 2
class CaroSession:
    def __init__(self, user_id, thread_id, thread_type, difficulty=3):
        self.user_id = str(user_id)
        self.thread_id = str(thread_id)
        self.thread_type = thread_type
        self.difficulty = difficulty
        size = board_size_for_difficulty(difficulty)
        self.board = Board(size=size)
        self.ai = CaroAI(difficulty=difficulty)
        self.human_player = HUMAN_SYMBOL
        self.bot_player = BOT_SYMBOL
        self.move_count = 0
        self.is_user_turn = True
        self.msg_id = None
        self.cli_msg_id = None
        self.created_at = time.time()
        self.last_action = time.time()
    def touch(self):
        self.last_action = time.time()
class _SessionManager:
    def __init__(self):
        self._sessions = {}
    def create(self, user_id, thread_id, thread_type, difficulty=3):
        uid = str(user_id)
        sess = CaroSession(uid, thread_id, thread_type, difficulty)
        self._sessions[uid] = sess
        return sess
    def get(self, user_id):
        return self._sessions.get(str(user_id))
    def remove(self, user_id):
        self._sessions.pop(str(user_id), None)
    def cleanup_expired(self, timeout=TURN_TIMEOUT + 60):
        now = time.time()
        dead = [uid for uid, s in self._sessions.items()
                if now - s.last_action > timeout]
        for uid in dead:
            self._sessions.pop(uid, None)
SessionManager = _SessionManager()
try:
    from src.services.pillow.caroDraw import make_board_image
    _PILLOW_OK = True
except Exception:
    _PILLOW_OK = False
RANK_DIR     = "data/config/caro_rank"
RANK_MEDALS  = ["🥇", "🥈", "🥉"]
PVP_TIMEOUT      = 30
PVP_TURN_TIMEOUT = 60
class PvPSession:
    def __init__(self, challenger_id, challenger_name,
                 opponent_id, opponent_name,
                 thread_id, thread_type, size=13):
        self.challenger_id   = str(challenger_id)
        self.challenger_name = challenger_name
        self.opponent_id     = str(opponent_id)
        self.opponent_name   = opponent_name
        self.thread_id       = str(thread_id)
        self.thread_type     = thread_type
        self.size            = size
        self.board           = Board(size=size)
        self.current_turn    = self.challenger_id
        self.move_count      = 0
        self.msg_id          = None
        self.cli_msg_id      = None
        self.created_at      = time.time()
        self.last_action     = time.time()
    def touch(self):
        self.last_action = time.time()
    def player_symbol(self, uid):
        return 1 if str(uid) == self.challenger_id else 2
    def player_name(self, uid):
        uid = str(uid)
        if uid == self.challenger_id:
            return self.challenger_name
        return self.opponent_name
    def other_id(self, uid):
        uid = str(uid)
        return self.opponent_id if uid == self.challenger_id else self.challenger_id
class _PvPManager:
    def __init__(self):
        self._pending  = {}
        self._sessions = {}
    def add_pending(self, challenger_id, challenger_name,
                    opponent_id, opponent_name,
                    thread_id, thread_type):
        self._pending[str(opponent_id)] = {
            "challenger_id":   str(challenger_id),
            "challenger_name": challenger_name,
            "opponent_id":     str(opponent_id),
            "opponent_name":   opponent_name,
            "thread_id":       str(thread_id),
            "thread_type":     thread_type,
            "created_at":      time.time(),
        }
    def get_pending(self, opponent_id):
        return self._pending.get(str(opponent_id))
    def remove_pending(self, opponent_id):
        self._pending.pop(str(opponent_id), None)
    def has_pending_as_challenger(self, challenger_id):
        cid = str(challenger_id)
        return any(v["challenger_id"] == cid for v in self._pending.values())
    def _key(self, uid1, uid2):
        a, b = str(uid1), str(uid2)
        return (min(a, b), max(a, b))
    def create_session(self, p):
        sess = PvPSession(
            p["challenger_id"], p["challenger_name"],
            p["opponent_id"],   p["opponent_name"],
            p["thread_id"],     p["thread_type"],
        )
        key = self._key(p["challenger_id"], p["opponent_id"])
        self._sessions[key] = sess
        return sess
    def get_session(self, uid1, uid2=None):
        if uid2 is None:
            uid1 = str(uid1)
            for (a, b), sess in self._sessions.items():
                if uid1 in (a, b):
                    return sess
            return None
        return self._sessions.get(self._key(uid1, uid2))
    def remove_session(self, uid1, uid2=None):
        if uid2 is None:
            sess = self.get_session(uid1)
            if sess:
                key = self._key(sess.challenger_id, sess.opponent_id)
                self._sessions.pop(key, None)
        else:
            self._sessions.pop(self._key(uid1, uid2), None)
    def cleanup_expired(self):
        now = time.time()
        dead_p = [k for k, v in self._pending.items()
                  if now - v["created_at"] > PVP_TIMEOUT + 5]
        for k in dead_p:
            self._pending.pop(k, None)
        dead_s = [k for k, s in self._sessions.items()
                  if now - s.last_action > PVP_TURN_TIMEOUT + 10]
        for k in dead_s:
            self._sessions.pop(k, None)
PvPManager = _PvPManager()
def _u16(s):
    return len(s.encode("utf-16-le")) // 2
COLOR_SUCCESS = "c_15a85f"
COLOR_GREEN   = "c_15a85f"
COLOR_YELLOW  = "c_f7b503"
COLOR_BLACK   = "c_1a1a1a"
COLOR_RED     = "c_db342e"
def _send_result_card(self, thread_id, thread_type, user_id, name, is_win, pts):
    import json as _json
    mention_text = f"@{name}"
    title_text   = "SUCCESS"
    if is_win:
        line1 = "Bá đạo trên từng hạt gạo"
        pts_text = f"+{pts} điểm"
        status_text = "Thắng cuộc"
    else:
        line1 = "Thất bại toàn tập"
        pts_text = f"{pts} điểm" if pts < 0 else f"-{pts} điểm"
        status_text = "Thất bại"
    result_line = f"{name} là người {status_text}" if is_win else name
    full_text = f"{mention_text}\n{title_text}\n\n{line1}\n{result_line}\n{pts_text} {status_text}"
    cursor = _u16(mention_text + "\n")
    style_list = [{"start": cursor, "len": _u16(title_text), "st": f"{COLOR_SUCCESS},b,f_18"}]
    cursor += _u16(title_text + "\n\n")
    style_list.append({"start": cursor, "len": _u16(line1), "st": "b,f_20"})
    cursor += _u16(line1 + "\n")
    if is_win:
        style_list.append({"start": cursor, "len": _u16(name), "st": "b,f_20"})
    cursor += _u16(result_line + "\n")
    pts_style = f"{COLOR_GREEN},b,f_20" if is_win else f"{COLOR_BLACK},b,u,f_20"
    style_list.append({"start": cursor, "len": _u16(pts_text), "st": pts_style})
    cursor += _u16(pts_text + " ")
    status_style = f"{COLOR_YELLOW},b,f_20" if is_win else f"{COLOR_BLACK},b,f_20"
    style_list.append({"start": cursor, "len": _u16(status_text), "st": status_style})
    mention = Mention(str(user_id), length=_u16(mention_text), offset=0)
    try:
        msg = Message(text=full_text, mention=mention)
        msg.style = _json.dumps({"styles": style_list, "ver": 0})
        return self.sendMessage(msg, thread_id, thread_type)
    except Exception:
        try:
            return self.send(Message(text=full_text), thread_id, thread_type)
        except Exception:
            return None
def _pvp_send_board(self, sess, extra="", is_final=False, react_data=None):
    import json as _json
    board    = sess.board
    thread_id   = sess.thread_id
    thread_type = sess.thread_type
    if sess.msg_id and sess.cli_msg_id:
        try:
            self.undoMessage(sess.msg_id, sess.cli_msg_id, thread_id, thread_type)
        except Exception:
            pass
    sess.msg_id = sess.cli_msg_id = None
    lr, lc = board.last_move() or (-1, -1)
    def _u16(s):
        return len(s.encode("utf-16-le")) // 2
    turn_id   = sess.current_turn
    turn_name = sess.player_name(turn_id)
    turn_sym  = "X" if sess.player_symbol(turn_id) == 1 else "O"
    turn_mention_text = f"@{turn_name}"
    head = (
        f"{sess.challenger_name} [X] VS {sess.opponent_name} [O]\n"
        f"Nước #{sess.move_count}"
        + (f"\n{extra}" if extra else "")
    )
    caption_mention = None
    caption_style   = None
    if not is_final:
        prompt_prefix = "Lượt của "
        prompt_suffix = f" [{turn_sym}]"
        caption = f"{head}\n{prompt_prefix}{turn_mention_text}{prompt_suffix}"
        cursor = _u16(f"{head}\n{prompt_prefix}")
        caption_mention = Mention(str(turn_id), length=_u16(turn_mention_text), offset=cursor)
        caption_style = _json.dumps({"styles": [
            {"start": cursor, "len": _u16(turn_mention_text), "st": "b,f_16"},
        ], "ver": 0})
    else:
        caption = head
    msg = None
    if _PILLOW_OK:
        try:
            img_path = make_board_image(
                board.cells,
                last_r=lr, last_c=lc,
                move_num=sess.move_count,
                difficulty=3,
                extra=caption,
                difficulty_names=DIFFICULTY_NAMES,
                win_line=[],
                last_player=board.cells[lr][lc] if lr >= 0 else 0,
            )
            from PIL import Image as _Img
            with _Img.open(img_path) as im:
                iw, ih = im.size
            res = self._uploadImage(img_path, thread_id, thread_type)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
            else:
                img_url = None
            if img_path and os.path.exists(img_path):
                try: os.remove(img_path)
                except Exception: pass
            if img_url:
                cap_msg = Message(text=caption, mention=caption_mention) if caption_mention else Message(text=caption)
                if caption_style:
                    cap_msg.style = caption_style
                msg = self.sendRemoteImage(
                    img_url, thread_id, thread_type,
                    width=iw or 2560, height=ih or 2560,
                    message=cap_msg,
                )
        except Exception as e:
            print(f"[PvP Board] {e}")
    if msg is None:
        lines = []
        bsize = board.size
        for r in range(bsize):
            row_parts = []
            for c in range(bsize):
                val = board.cells[r][c]
                is_last = (r == lr and c == lc)
                if val == 1:
                    row_parts.append("(X)" if is_last else " X ")
                elif val == 2:
                    row_parts.append("(O)" if is_last else " O ")
                else:
                    row_parts.append(f"{cell_to_num(r, c, bsize):>3}")
            lines.append(" ".join(row_parts))
        text = caption + "\n" + "─"*38 + "\n" + "\n".join(lines)
        fallback_msg = Message(text=text, mention=caption_mention) if caption_mention else Message(text=text)
        if caption_style:
            fallback_msg.style = caption_style
        msg = self.send(fallback_msg, thread_id, thread_type)
    if msg and not is_final:
        sess.msg_id     = getattr(msg, "msgId",    None)
        sess.cli_msg_id = getattr(msg, "clientId", None)
    return msg
def _pvp_countdown(self, sess, snap_move):
    def _run():
        remaining = PVP_TURN_TIMEOUT
        while remaining > 0:
            s = PvPManager.get_session(sess.challenger_id, sess.opponent_id)
            if not s or s.move_count != snap_move:
                return
            time.sleep(1)
            remaining -= 1
        s = PvPManager.get_session(sess.challenger_id, sess.opponent_id)
        if s and s.move_count == snap_move:
            loser_id   = s.current_turn
            loser_name = s.player_name(loser_id)
            winner_id  = s.other_id(loser_id)
            winner_name = s.player_name(winner_id)
            _update_rank(self, s.thread_id, winner_id, winner_name, "win",  15)
            _update_rank(self, s.thread_id, loser_id,  loser_name,  "lose", -8)
            PvPManager.remove_session(sess.challenger_id, sess.opponent_id)
            self.send(
                Message(text=f"{loser_name} hết {PVP_TURN_TIMEOUT}s! Thua do timeout."),
                sess.thread_id, sess.thread_type,
            )
            _send_result_card(self, sess.thread_id, sess.thread_type, winner_id, winner_name, True,  15)
            _send_result_card(self, sess.thread_id, sess.thread_type, loser_id,  loser_name,  False, -8)
    threading.Thread(target=_run, daemon=True).start()
def _pvp_player_move(self, uid, row, col, sess, data, thread_id, thread_type):
    board  = sess.board
    bsize  = board.size
    symbol = sess.player_symbol(uid)
    if not (0 <= row < bsize and 0 <= col < bsize):
        self.replyMessageStyle(
            f"❌ Ô ngoài phạm vi! Nhập 1–{bsize*bsize}.",
            data, thread_id, thread_type, color="r", title="CARO PvP", userId=uid)
        return
    if board.cells[row][col] != 0:
        self.replyMessageStyle(
            f"❌ Ô {cell_to_num(row, col, bsize)} đã có quân!",
            data, thread_id, thread_type, color="r", title="CARO PvP", userId=uid)
        return
    board.place(row, col, symbol)
    sess.move_count += 1
    num = cell_to_num(row, col, bsize)
    if board.check_win(row, col, symbol):
        win_name  = sess.player_name(uid)
        lose_id   = sess.other_id(uid)
        lose_name = sess.player_name(lose_id)
        sym_label = "X" if symbol == 1 else "O"
        win_rank_db = _load_rank(thread_id)
        _update_rank(self, thread_id, uid,     win_name,  "win",  15)
        _update_rank(self, thread_id, lose_id, lose_name, "lose", -8)
        _pvp_send_board(self, sess,
            extra=f"{win_name} ({sym_label}) thắng! Ô {num}",
            is_final=True)
        _send_result_card(self, thread_id, thread_type, uid,     win_name,  True,  15)
        _send_result_card(self, thread_id, thread_type, lose_id, lose_name, False, -8)
        PvPManager.remove_session(sess.challenger_id, sess.opponent_id)
        return
    if board.is_full():
        _update_rank(self, thread_id, sess.challenger_id, sess.challenger_name, "draw", 5)
        _update_rank(self, thread_id, sess.opponent_id,   sess.opponent_name,   "draw", 5)
        _pvp_send_board(self, sess, extra="Hòa! +5 điểm mỗi người", is_final=True)
        PvPManager.remove_session(sess.challenger_id, sess.opponent_id)
        return
    sess.current_turn = sess.other_id(uid)
    sess.touch()
    _pvp_send_board(self, sess)
    _pvp_countdown(self, sess, sess.move_count)
def _rank_path(thread_id):
    os.makedirs(RANK_DIR, exist_ok=True)
    return os.path.join(RANK_DIR, f"thread_{thread_id}.json")
def _load_rank(thread_id):
    try:
        with open(_rank_path(thread_id), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}
def _save_rank(thread_id, data):
    try:
        with open(_rank_path(thread_id), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
def _calc_match_points(board, result, session):
    cells = board.cells
    history = board.history
    human = session.human_player
    move_count = session.move_count
    difficulty = session.difficulty
    bsize = board.size
    human_moves = [pos for i, pos in enumerate(history) if i % 2 == 0]
    quality_score = 0
    for r, c in human_moves:
        row_count = sum(1 for cc in range(bsize) if cells[r][cc] == human)
        col_count = sum(1 for rr in range(bsize) if cells[rr][c] == human)
        diag1 = sum(1 for d in range(-4, 5)
                    if 0 <= r+d < bsize and 0 <= c+d < bsize and cells[r+d][c+d] == human)
        diag2 = sum(1 for d in range(-4, 5)
                    if 0 <= r+d < bsize and 0 <= c-d < bsize and cells[r+d][c-d] == human)
        quality_score += max(row_count, col_count, diag1, diag2)
    avg_quality = quality_score / max(len(human_moves), 1)
    diff_mult   = {1: 0.5, 2: 0.8, 3: 1.2, 4: 1.8}.get(difficulty, 1.0)
    if result == "win":
        base = 20 + int(avg_quality * 3)
        pts  = int(base * diff_mult)
    elif result == "draw":
        base = 8 + int(avg_quality * 1.5)
        pts  = int(base * diff_mult)
    elif result == "lose":
        base = max(2, int(avg_quality * 0.8))
        pts  = -int(base * diff_mult * 0.5)
    else:
        base = max(1, int(avg_quality * 0.5))
        pts  = -int(base * diff_mult * 0.8)
    return max(-30, min(80, pts))
def _update_rank(self, thread_id, user_id, name, result, pts):
    db  = _load_rank(thread_id)
    uid = str(user_id)
    if uid not in db:
        db[uid] = {"name": name, "points": 0}
    db[uid]["name"]   = name
    db[uid]["points"] = db[uid].get("points", 0) + pts
    _save_rank(thread_id, db)
def _format_rank(db):
    rows = sorted(db.items(), key=lambda x: x[1].get("points", 0), reverse=True)
    if not rows:
        return "Chưa có ai chơi caro ở đây."
    lines = []
    for i, (uid, r) in enumerate(rows):
        medal = RANK_MEDALS[i] if i < 3 else f"{i+1}."
        pts   = r.get("points", 0)
        sign  = "+" if pts >= 0 else ""
        lines.append(f"{medal} {r['name']}  —  {sign}{pts} điểm")
    return "\n".join(lines)
def _stop_board_cooldown(ctx, key):
    if key and hasattr(ctx, "_caroCooldown"):
        ctx._caroCooldown[key] = False
def _start_board_cooldown(ctx, MsgObj, ThreadId, ThreadType):
    if not hasattr(ctx, "_caroCooldown"):
        ctx._caroCooldown = {}
    key = MsgObj.msgId
    if not key:
        return
    ctx._caroCooldown[key] = True
    msg = MessageObject(
        msgId    = MsgObj.msgId,
        cliMsgId = getattr(MsgObj, "clientId", None),
        msgType  = "webchat",
    )
    def _loop():
        for i in range(TURN_TIMEOUT, 0, -1):
            if not ctx._caroCooldown.get(key):
                break
            ctx.sendMultiReaction(msg, "🕑", ThreadId, ThreadType, 102229, numreact=i)
            time.sleep(1)
            ctx.sendMultiReaction(msg, "", ThreadId, ThreadType, -1, numreact=i)
        ctx._caroCooldown.pop(key, None)
    threading.Thread(target=_loop, daemon=True).start()
def _delete_old_board(self, session):
    _stop_board_cooldown(self, session.msg_id)
    if session.msg_id and session.cli_msg_id:
        try:
            self.undoMessage(session.msg_id, session.cli_msg_id,
                             session.thread_id, session.thread_type)
        except Exception:
            pass
    session.msg_id     = None
    session.cli_msg_id = None
def _send_board(self, board, thread_id, thread_type,
                last_r=-1, last_c=-1, move_num=0, difficulty=3, extra="",
                session=None, react_data=None, user_id=None,
                win_line=None, last_player=0, is_final=False):
    if session:
        _delete_old_board(self, session)
    if react_data is not None and not is_final:
        try:
            self.sendReaction(react_data, "🤓", thread_id, thread_type, 100000000)
        except Exception:
            pass
    name         = self.userName(str(user_id)) or str(user_id) if user_id else None
    mention_text = f"@{name}" if name else None
    caption_text = f"{mention_text}\n{extra}" if mention_text and extra else (mention_text or extra)
    mention      = Mention(str(user_id), length=len(mention_text), offset=0) if mention_text else None
    msg = None
    if _PILLOW_OK:
        img_path = img_url = None
        img_w = img_h = 0
        try:
            img_path = make_board_image(
                board.cells,
                last_r=last_r, last_c=last_c,
                move_num=move_num, difficulty=difficulty,
                extra=extra, difficulty_names=DIFFICULTY_NAMES,
                win_line=win_line or [], last_player=last_player,
            )
            from PIL import Image as _Img
            with _Img.open(img_path) as im:
                img_w, img_h = im.size
            res = self._uploadImage(img_path, thread_id, thread_type)
            if isinstance(res, dict):
                img_url = res.get("normalUrl") or res.get("hdUrl")
            elif isinstance(res, str) and res.startswith("http"):
                img_url = res
        except Exception as e:
            print(f"[CaroDraw] upload error: {e}")
        finally:
            if img_path and os.path.exists(img_path):
                try:
                    os.remove(img_path)
                except Exception:
                    pass
        if img_url:
            try:
                msg = self.sendRemoteImage(
                    img_url, thread_id, thread_type,
                    width=img_w or 2560, height=img_h or 2560,
                    message=Message(text=caption_text, mention=mention),
                )
            except Exception as e:
                print(f"[CaroDraw] sendRemoteImage error: {e}")
    if msg is None:
        lines = []
        bsize = board.size
        for r in range(bsize):
            row_parts = []
            for c in range(bsize):
                val = board.cells[r][c]
                is_last = (r == last_r and c == last_c)
                if val == 1:
                    sym = "(✕)" if is_last else " ✕ "
                elif val == 2:
                    sym = "(◉)" if is_last else " ◉ "
                else:
                    sym = f"{cell_to_num(r, c, bsize):>3}"
                row_parts.append(sym)
            lines.append(" ".join(row_parts))
        diff_label = DIFFICULTY_NAMES.get(difficulty, "")
        text = (
            f"🎮 CARO | {diff_label} | Nước #{move_num}\n"
            f"✕ = Bạn  ◉ = Bot\n{'─'*38}\n"
        ) + "\n".join(lines)
        if extra:
            text += f"\n{'─'*38}\n{extra}"
        msg = self.send(
            Message(text=f"{caption_text}\n{text}" if mention_text else text, mention=mention),
            thread_id, thread_type,
        )
    if react_data is not None and not is_final:
        try:
            self.sendReaction(react_data, "", thread_id, thread_type, -1)
        except Exception:
            pass
    if session and msg and not is_final:
        session.msg_id     = getattr(msg, "msgId",    None)
        session.cli_msg_id = getattr(msg, "clientId", None)
        _start_board_cooldown(self, msg, thread_id, thread_type)
    return msg
def _bot_move_first(self, session, data, thread_id, thread_type, user_id):
    board = session.board
    bsize = board.size
    p = getattr(self, "prefix", "/")
    c = getattr(self, "rawCommand", None) or getattr(self, "commandName", "caro")
    br, bc = bsize // 2, bsize // 2
    board.place(br, bc, session.bot_player)
    session.move_count += 1
    session.is_user_turn = True
    session.touch()
    bot_num    = cell_to_num(br, bc, bsize)
    diff_label = DIFFICULTY_NAMES[session.difficulty]
    _send_board(
        self, board, thread_id, thread_type,
        last_r=br, last_c=bc, move_num=session.move_count,
        difficulty=session.difficulty,
        extra=(
            f"🎮 Ván mới! Mức: {diff_label} ({bsize}x{bsize}) | 🤖 Bot đi trước\n"
            f"✕ = Bạn  ◉ = Bot (ô {bot_num})\n"
            f"💬 Nhập số ô (1–{bsize * bsize}) hoặc: hàng cột\n"
            f"⏳ {TURN_TIMEOUT}s mỗi lượt\n"
            f"🛑 {p}{c} stop · 🏳 {p}{c} lose"
        ),
        session=session, react_data=data, user_id=user_id,
    )
    _start_countdown(self, session, data)
def _start_countdown(self, session, data):
    snap_turn = session.move_count
    def _run():
        remaining = TURN_TIMEOUT
        while remaining > 0:
            sess = SessionManager.get(session.user_id)
            if not sess or not sess.is_user_turn or sess.move_count != snap_turn:
                return
            time.sleep(1)
            remaining -= 1
        sess = SessionManager.get(session.user_id)
        if sess and sess.is_user_turn and sess.move_count == snap_turn:
            _stop_board_cooldown(self, sess.msg_id)
            SessionManager.remove(session.user_id)
            self.send(
                Message(text=f"⌛ Hết {TURN_TIMEOUT}s! Ván cờ kết thúc do timeout."),
                session.thread_id, session.thread_type,
            )
    threading.Thread(target=_run, daemon=True).start()
def _parse_move(parts, size=SIZE):
    try:
        if len(parts) == 1:
            token = parts[0].strip().rstrip(".,")
            if token.isdigit():
                n = int(token)
                if 1 <= n <= size * size:
                    return num_to_cell(n, size)
                return None, None
            if "," in token:
                a, b = token.split(",", 1)
                return int(a.strip()) - 1, int(b.strip()) - 1
        if len(parts) >= 2:
            a = parts[0].lstrip("-").rstrip(".,")
            b = parts[1].lstrip("-").rstrip(".,")
            if a.isdigit() and b.isdigit():
                return int(parts[0]) - 1, int(parts[1]) - 1
    except Exception:
        pass
    return None, None
def _bot_move(self, session, data, thread_id, thread_type):
    board = session.board
    ai    = session.ai
    try:
        self.sendReaction(data, "🤔", thread_id, thread_type, 100000000)
    except Exception:
        pass
    br, bc = ai.best_move(board, session.bot_player)
    board.place(br, bc, session.bot_player)
    session.move_count += 1
    try:
        self.sendReaction(data, "", thread_id, thread_type, -1)
    except Exception:
        pass
    bot_num = cell_to_num(br, bc, board.size)
    if board.check_win(br, bc, session.bot_player):
        win_line = board.get_win_line(br, bc, session.bot_player)
        name = self.userName(session.user_id) or session.user_id
        pts  = _calc_match_points(board, "lose", session)
        _update_rank(self, thread_id, session.user_id, name, "lose", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self, board, thread_id, thread_type,
                    last_r=br, last_c=bc, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🤖 Bot thắng! Ô {bot_num}\n📊 {ai.stats()}\n{sign}{pts} điểm",
                    session=session, user_id=session.user_id,
                    win_line=win_line, last_player=2, is_final=True)
        SessionManager.remove(session.user_id)
        return
    if board.is_full():
        name = self.userName(session.user_id) or session.user_id
        pts  = _calc_match_points(board, "draw", session)
        _update_rank(self, thread_id, session.user_id, name, "draw", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self, board, thread_id, thread_type,
                    last_r=br, last_c=bc, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🤝 Hòa!\n{sign}{pts} điểm",
                    session=session, user_id=session.user_id,
                    last_player=2, is_final=True)
        SessionManager.remove(session.user_id)
        return
    session.is_user_turn = True
    session.touch()
    _send_board(self, board, thread_id, thread_type,
                last_r=br, last_c=bc, move_num=session.move_count,
                difficulty=session.difficulty,
                extra=f"🤖 Bot đặt ô {bot_num}\n💬 Nhập số ô hoặc: hàng cột\n🛑 stop · 🏳 lose",
                session=session, react_data=data, user_id=session.user_id,
                last_player=2)
    _start_countdown(self, session, data)
def _player_move(self, row, col, session, data, user_id, thread_id, thread_type):
    board = session.board
    bsize = board.size
    if not (0 <= row < bsize and 0 <= col < bsize):
        self.replyMessageStyle(
            f"❌ Số ô ngoài phạm vi! Nhập 1–{bsize*bsize}.",
            data, thread_id, thread_type, color="r", title="LỖI", userId=user_id)
        return
    if board.cells[row][col] != 0:
        self.replyMessageStyle(
            f"❌ Ô {cell_to_num(row, col, bsize)} đã có quân rồi!",
            data, thread_id, thread_type, color="r", title="LỖI", userId=user_id)
        return
    board.place(row, col, session.human_player)
    session.move_count += 1
    session.is_user_turn = False
    session.touch()
    player_num = cell_to_num(row, col, bsize)
    if board.check_win(row, col, session.human_player):
        win_line = board.get_win_line(row, col, session.human_player)
        name = self.userName(str(user_id)) or str(user_id)
        pts  = _calc_match_points(board, "win", session)
        _update_rank(self, thread_id, str(user_id), name, "win", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self, board, thread_id, thread_type,
                    last_r=row, last_c=col, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🎉 Bạn thắng! Ô {player_num}\n{sign}{pts} điểm",
                    session=session, user_id=user_id,
                    win_line=win_line, last_player=1, is_final=True)
        SessionManager.remove(session.user_id)
        return
    if board.is_full():
        name = self.userName(str(user_id)) or str(user_id)
        pts  = _calc_match_points(board, "draw", session)
        _update_rank(self, thread_id, str(user_id), name, "draw", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self, board, thread_id, thread_type,
                    last_r=row, last_c=col, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🤝 Hòa!\n{sign}{pts} điểm",
                    session=session, user_id=user_id,
                    last_player=1, is_final=True)
        SessionManager.remove(session.user_id)
        return
    threading.Thread(
        target=lambda: _bot_move(self, session, data, thread_id, thread_type),
        daemon=True
    ).start()
class CaroCommand:
    def __init__(self, ctx):
        self._ctx   = ctx
        self.prefix = getattr(ctx, "prefix", "/")
        self.cmd    = getattr(ctx, "rawCommand", None) or getattr(ctx, "commandName", "caro")
    def _reply(self, text, data, threadId, type, *, color, title, userId):
        return self._ctx.replyMessageStyle(
            text, data, threadId, type, color=color, title=title, userId=userId)
    def _guide(self, data, threadId, type, userId):
        import json as _json
        p, c = self.prefix, self.cmd
        COLOR_SUCCESS = "c_15a85f"
        COLOR_RED     = "c_db342e"
        def _u16(s):
            return len(s.encode("utf-16-le")) // 2
        name = self._ctx.userName(userId) or str(userId)
        mention_text = f"@{name}"
        title_text   = "CARO"
        sections = [
            ("📍CÚ PHÁP", (
                f"{p}{c} start  — chơi với bot\n"
                f"{p}{c} challenge @tên  — thách đấu\n"
                f"{p}{c} accept  — nhận thách đấu"
            )),
            ("📍CHẾ ĐỘ", (
                f"1 > Dễ\n"
                f"2 > Trung bình\n"
                f"3 > Khó\n"
                f"4 > Ác mộng"
            )),
        ]
        parts_text  = [mention_text, title_text, ""]
        style_list  = []
        cursor = _u16(mention_text + "\n")
        style_list.append({"start": cursor, "len": _u16(title_text), "st": f"{COLOR_SUCCESS},b,f_30"})
        cursor += _u16(title_text + "\n\n")
        for label, body in sections:
            parts_text.append(label)
            parts_text.append(body)
            parts_text.append("")
            style_list.append({"start": cursor, "len": _u16(label), "st": f"{COLOR_RED},b,f_30,u"})
            cursor += _u16(label + "\n")
            style_list.append({"start": cursor, "len": _u16(body), "st": "f_12"})
            cursor += _u16(body + "\n\n")
        full_text = "\n".join(parts_text).rstrip("\n")
        mention = Mention(str(userId), length=_u16(mention_text), offset=0)
        try:
            msg = Message(text=full_text, mention=mention)
            msg.style = _json.dumps({"styles": style_list, "ver": 0})
            return self._ctx.sendMessage(msg, threadId, type)
        except Exception:
            return self._reply(full_text, data, threadId, type,
                               color="or", title="CARO", userId=userId)
    def _extract_parts(self, message):
        text = (getattr(message, "text", "") or "").strip()
        p, c = self.prefix, self.cmd
        if p and text.startswith(p):
            text = text[len(p):].strip()
        parts = text.split()
        if parts and parts[0].lower() == c.lower():
            parts = parts[1:]
        return parts
    def _do_start(self, difficulty, uid, session, data, threadId, type, userId,
                  bot_first=False):
        if session:
            _delete_old_board(self._ctx, session)
            SessionManager.remove(uid)
        diff_label = DIFFICULTY_NAMES[difficulty]
        try:
            self._ctx.replyMessageStyle(
                f"⏳ Chờ giây lát, đang khởi tạo bàn cờ...\n"
                f"🎮 Chế độ: {diff_label}"
                + (" | 🤖 Bot đi trước" if bot_first else " | 👤 Bạn đi trước"),
                data, threadId, type,
                color="yl", title="WARNING", userId=userId,
            )
        except Exception:
            pass
        new_sess = SessionManager.create(uid, str(threadId), type, difficulty)
        p, c     = self.prefix, self.cmd
        if bot_first:
            new_sess.is_user_turn = False
            threading.Thread(
                target=lambda: _bot_move_first(self._ctx, new_sess, data, threadId, type, userId),
                daemon=True,
            ).start()
        else:
            bsize = new_sess.board.size
            _send_board(
                self._ctx, new_sess.board, threadId, type,
                move_num=0, difficulty=difficulty,
                extra=(
                    f"🎮 Ván mới! Mức: {diff_label} ({bsize}x{bsize})\n"
                    f"✕ = Bạn (đi trước)  ◉ = Bot\n"
                    f"💬 Nhập số ô (1–{bsize*bsize}) hoặc: hàng cột\n"
                    f"⏳ {TURN_TIMEOUT}s mỗi lượt\n"
                    f"🛑 {p}{c} stop · 🏳 {p}{c} lose"
                ),
                session=new_sess, react_data=data, user_id=userId,
            )
            _start_countdown(self._ctx, new_sess, data)
    def _do_stop(self, uid, session, data, threadId, type, userId):
        if session and session.move_count >= 5:
            p, c = self.prefix, self.cmd
            self._reply(
                f"🚫 Không thể hủy sau 5 nước trở lên.\n"
                f"Dùng {p}{c} lose để đầu hàng (bot thắng).",
                data, threadId, type, color="r", title="CARO", userId=userId,
            )
            return
        if session:
            _delete_old_board(self._ctx, session)
        SessionManager.remove(uid)
        self._reply("🛑 Ván cờ đã hủy. Không tính điểm.",
                    data, threadId, type, color="yl", title="CARO", userId=userId)
    def _do_lose(self, session, uid, data, threadId, type, userId):
        board = session.board
        last  = board.last_move()
        lr, lc = last if last else (-1, -1)
        name = self._ctx.userName(str(userId)) or str(userId)
        pts  = _calc_match_points(board, "surrender", session)
        _update_rank(self._ctx, str(threadId), str(userId), name, "lose", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self._ctx, board, threadId, type,
                    last_r=lr, last_c=lc, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🏳 Bạn đầu hàng! Bot thắng.\n{sign}{pts} điểm",
                    session=session, user_id=userId, is_final=True)
        SessionManager.remove(uid)
    def _do_rank(self, data, threadId, type, userId):
        db   = _load_rank(str(threadId))
        text = _format_rank(db)
        self._reply(f"🏆 Bảng Xếp Hạng Caro\n\n{text}",
                    data, threadId, type, color="or", title="CARO RANK", userId=userId)
    def _do_top(self, data, threadId, type, userId):
        import json as _json
        db   = _load_rank(str(threadId))
        rows = sorted(db.items(), key=lambda x: x[1].get("points", 0), reverse=True)
        name = self._ctx.userName(userId) or str(userId)
        mention_text = f"@{name}"
        title_text   = "SUCCESS"
        label_text   = "📍TOP CARO"
        parts_text  = [mention_text, title_text, "", label_text]
        style_list  = []
        cursor = _u16(mention_text + "\n")
        style_list.append({"start": cursor, "len": _u16(title_text), "st": f"{COLOR_SUCCESS},b,f_18"})
        cursor += _u16(title_text + "\n\n")
        style_list.append({"start": cursor, "len": _u16(label_text), "st": f"{COLOR_RED},b,f_20,u"})
        cursor += _u16(label_text + "\n")
        if not rows:
            line = "Chưa có ai chơi caro ở đây."
            parts_text.append(line)
        else:
            for i, (uid, r) in enumerate(rows):
                rank_num  = f"{i+1}."
                rank_name = r.get("name", uid)
                pts       = r.get("points", 0)
                pts_text  = f"{pts} điểm"
                line = f"{rank_num} {rank_name} - {pts_text}"
                parts_text.append(line)
                style_list.append({"start": cursor, "len": _u16(rank_num), "st": "b,f_18,u"})
                cursor += _u16(rank_num + " ")
                cursor += _u16(rank_name + " - ")
                style_list.append({"start": cursor, "len": _u16(pts_text),
                                   "st": f"{COLOR_BLACK},b,f_18"})
                cursor += _u16(pts_text + "\n")
        full_text = "\n".join(parts_text).rstrip("\n")
        mention = Mention(str(userId), length=_u16(mention_text), offset=0)
        try:
            msg = Message(text=full_text, mention=mention)
            msg.style = _json.dumps({"styles": style_list, "ver": 0})
            return self._ctx.sendMessage(msg, threadId, type)
        except Exception:
            return self._reply(full_text, data, threadId, type,
                               color="or", title="CARO", userId=userId)
    def _send_vs_card(self, threadId, type, userId, title_text, left_name, left_sym, right_name, right_sym):
        import json as _json
        COLOR_SUCCESS = "c_15a85f"
        def _u16(s):
            return len(s.encode("utf-16-le")) // 2
        name = self._ctx.userName(userId) or str(userId)
        mention_text = f"@{name}"
        vs_line = f"{left_name} [{left_sym}] VS {right_name} [{right_sym}]"
        full_text = f"{mention_text}\n{title_text}\n\n{vs_line}"
        mention = Mention(str(userId), length=_u16(mention_text), offset=0)
        cursor = _u16(mention_text + "\n")
        style_list = [{"start": cursor, "len": _u16(title_text), "st": f"{COLOR_SUCCESS},b,f_30"}]
        cursor += _u16(title_text + "\n\n")
        vs_offset = _u16(f"{left_name} [{left_sym}] ")
        style_list.append({"start": cursor + vs_offset, "len": _u16("VS"), "st": "b,f_16"})
        try:
            msg = Message(text=full_text, mention=mention)
            msg.style = _json.dumps({"styles": style_list, "ver": 0})
            return self._ctx.sendMessage(msg, threadId, type)
        except Exception:
            return self._ctx.replyMessageStyle(
                full_text, None, threadId, type,
                color="or", title="CARO", userId=userId)
    def _do_challenge(self, parts, data, threadId, type, userId):
        p, c = self.prefix, self.cmd
        uid  = str(userId)
        if SessionManager.get(uid):
            self._reply(
                f"⚠️ Bạn đang có ván với bot chưa kết thúc.\nDùng {p}{c} lose hoặc {p}{c} stop trước.",
                data, threadId, type, color="yl", title="CARO PvP", userId=userId)
            return
        if PvPManager.get_session(uid):
            self._reply(
                f"⚠️ Bạn đang trong ván PvP. Dùng {p}{c} lose để đầu hàng trước.",
                data, threadId, type, color="yl", title="CARO PvP", userId=userId)
            return
        if PvPManager.has_pending_as_challenger(uid):
            self._reply(
                "⚠️ Bạn đã gửi thách đấu đang chờ. Hủy bằng cách chờ timeout.",
                data, threadId, type, color="yl", title="CARO PvP", userId=userId)
            return
        mention_data = getattr(data, "mention", None) or getattr(data, "mentions", None)
        opp_id = None
        if mention_data:
            if isinstance(mention_data, dict):
                ids = list(mention_data.keys())
                opp_id = ids[0] if ids else None
            elif isinstance(mention_data, list) and mention_data:
                opp_id = getattr(mention_data[0], "uid", None) or mention_data[0]
        if not opp_id:
            self._reply(
                f"❌ Cần tag người chơi!\nVD: {p}{c} challenge @tên",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        opp_id = str(opp_id)
        if opp_id == uid:
            self._reply("😂 Không thể tự thách đấu chính mình!",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        if PvPManager.get_pending(opp_id):
            self._reply(
                "⚠️ Người đó đang có thách đấu khác chờ xử lý.",
                data, threadId, type, color="yl", title="CARO PvP", userId=userId)
            return
        my_name  = self._ctx.userName(uid)  or uid
        opp_name = self._ctx.userName(opp_id) or opp_id
        PvPManager.add_pending(uid, my_name, opp_id, opp_name, str(threadId), type)
        self._send_vs_card(threadId, type, userId,
                           title_text="THÁCH ĐẤU",
                           left_name=my_name, left_sym="O",
                           right_name=opp_name, right_sym="X")
        def _auto_cancel():
            time.sleep(PVP_TIMEOUT)
            if PvPManager.get_pending(opp_id):
                PvPManager.remove_pending(opp_id)
                self._ctx.send(
                    Message(text=f"⏰ Thách đấu {my_name} → {opp_name} đã hết hạn ({PVP_TIMEOUT}s)."),
                    str(threadId), type,
                )
        threading.Thread(target=_auto_cancel, daemon=True).start()
    def _do_accept(self, data, threadId, type, userId):
        uid     = str(userId)
        pending = PvPManager.get_pending(uid)
        if not pending:
            self._reply(
                "❌ Không có thách đấu nào gửi cho bạn.",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        if pending["thread_id"] != str(threadId):
            self._reply(
                "❌ Thách đấu này không thuộc nhóm này.",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        chal_id = pending["challenger_id"]
        if SessionManager.get(chal_id) or PvPManager.get_session(chal_id):
            PvPManager.remove_pending(uid)
            self._reply(
                "❌ Người thách đấu đang bận ván khác. Thách đấu bị hủy.",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        PvPManager.remove_pending(uid)
        sess = PvPManager.create_session(pending)
        self._send_vs_card(threadId, type, userId,
                           title_text="VÁN ĐẤU BẮT ĐẦU",
                           left_name=sess.challenger_name, left_sym="X",
                           right_name=sess.opponent_name, right_sym="O")
        _pvp_send_board(self._ctx, sess)
        _pvp_countdown(self._ctx, sess, 0)
    def _do_decline(self, data, threadId, type, userId):
        uid     = str(userId)
        pending = PvPManager.get_pending(uid)
        if not pending:
            self._reply(
                "❌ Không có thách đấu nào để từ chối.",
                data, threadId, type, color="r", title="CARO PvP", userId=userId)
            return
        PvPManager.remove_pending(uid)
        chal_name = pending["challenger_name"]
        my_name   = self._ctx.userName(uid) or uid
        self._ctx.replyMessageStyle(
            f"❌ {my_name} từ chối thách đấu của {chal_name}.",
            data, threadId, type,
            color="r", title="CARO PvP", userId=userId,
        )
    def run(self, message, data, userId, threadId, type):
        parts   = self._extract_parts(message)
        uid     = str(userId)
        session = SessionManager.get(uid)
        sub     = parts[0].lower() if parts else ""
        if sub == "challenge":
            self._do_challenge(parts, data, threadId, type, userId)
            return
        if sub in ("accept",):
            self._do_accept(data, threadId, type, userId)
            return
        if sub in ("decline", "reject"):
            self._do_decline(data, threadId, type, userId)
            return
        if sub in ("stop", "quit", "end"):
            if session:
                self._do_stop(uid, session, data, threadId, type, userId)
            else:
                self._reply("❌ Không có ván nào đang chạy.",
                            data, threadId, type, color="r", title="CARO", userId=userId)
            return
        if sub in ("lose", "surrender", "gg"):
            if session:
                self._do_lose(session, uid, data, threadId, type, userId)
            else:
                self._reply("❌ Không có ván nào đang chạy.",
                            data, threadId, type, color="r", title="CARO", userId=userId)
            return
        if sub == "rank":
            self._do_rank(data, threadId, type, userId)
            return
        if sub == "top":
            self._do_top(data, threadId, type, userId)
            return
        if sub == "start":
            if session:
                p, c = self.prefix, self.cmd
                self._reply(
                    f"⚠️ Bạn đang có ván cờ chưa kết thúc.\n"
                    f"Vui lòng hoàn thiện ván chơi hoặc dùng:\n"
                    f"  {p}{c} lose  →  🏳 Đầu hàng\n"
                    f"  {p}{c} stop  →  🛑 Hủy (chỉ khả dụng khi chưa quá 5 nước)",
                    data, threadId, type, color="yl", title="CARO", userId=userId,
                )
                return
            thread_session = next(
                (s for s in SessionManager._sessions.values()
                 if s.thread_id == str(threadId) and s.user_id != uid),
                None,
            )
            if thread_session:
                owner = self._ctx.userName(thread_session.user_id) or thread_session.user_id
                self._reply(
                    f"⚠️ Hiện đang có người chơi trong nhóm này.\n"
                    f"Vui lòng thử lại khi ván đó kết thúc.",
                    data, threadId, type, color="yl", title="CARO", userId=userId,
                )
                return
            remaining = parts[1:]
            bot_first = "-a" in [x.lower() for x in remaining]
            lvl_parts = [x for x in remaining if x not in ("-a", "-A")]
            lvl = lvl_parts[0] if lvl_parts else ""
            if lvl in ("1", "2", "3", "4"):
                self._do_start(int(lvl), uid, session, data, threadId, type, userId,
                               bot_first=bot_first)
            elif lvl == "":
                self._do_start(3, uid, session, data, threadId, type, userId,
                               bot_first=bot_first)
            else:
                p, c = self.prefix, self.cmd
                self._reply(
                    f"Chọn mức khó (bàn cờ to hơn theo mức):\n"
                    f"  {p}{c} start 1 (Dễ — bàn 3x3)\n"
                    f"  {p}{c} start 2 (Trung bình — bàn 5x5)\n"
                    f"  {p}{c} start 3 (Khó — bàn 9x9)\n"
                    f"  {p}{c} start 4 (Ác mộng — bàn 13x13)\n"
                    f"📍Thêm -a để bot đi trước. VD: {p}{c} start 3 -a",
                    data, threadId, type, color="or", title="CARO", userId=userId,
                )
            return
        if sub in ("1", "2", "3", "4"):
            if session:
                p, c = self.prefix, self.cmd
                self._reply(
                    f"⚠️ Bạn đang có ván cờ chưa kết thúc.\n"
                    f"Vui lòng hoàn thiện ván chơi hoặc dùng:\n"
                    f"  {p}{c} lose  →  🏳 Đầu hàng\n"
                    f"  {p}{c} stop  →  🛑 Hủy (chỉ khả dụng khi chưa quá 5 nước)",
                    data, threadId, type, color="yl", title="CARO", userId=userId,
                )
                return
            thread_session = next(
                (s for s in SessionManager._sessions.values()
                 if s.thread_id == str(threadId) and s.user_id != uid),
                None,
            )
            if thread_session:
                owner = self._ctx.userName(thread_session.user_id) or thread_session.user_id
                self._reply(
                    f"⚠️ Hiện đang có người chơi trong nhóm này ({owner}).\n"
                    f"Vui lòng thử lại khi ván đó kết thúc.",
                    data, threadId, type, color="yl", title="CARO", userId=userId,
                )
                return
            bot_first = "-a" in [x.lower() for x in parts[1:]]
            self._do_start(int(sub), uid, session, data, threadId, type, userId,
                           bot_first=bot_first)
            return
        if session and str(threadId) == session.thread_id:
            row, col = _parse_move(parts, size=session.board.size)
            if row is not None:
                if not session.is_user_turn:
                    try:
                        self._ctx.sendReaction(data, "🤔", threadId, type, 100000000)
                    except Exception:
                        pass
                    return
                _player_move(self._ctx, row, col, session, data, userId, threadId, type)
                return
        pvp_sess = PvPManager.get_session(uid)
        if pvp_sess and pvp_sess.thread_id == str(threadId):
            if str(pvp_sess.current_turn) == uid:
                row, col = _parse_move(parts, size=pvp_sess.board.size)
                if row is not None:
                    _pvp_player_move(self._ctx, uid, row, col, pvp_sess,
                                     data, threadId, type)
                    return
            else:
                row, col = _parse_move(parts, size=pvp_sess.board.size)
                if row is not None:
                    try:
                        self._ctx.sendReaction(data, "🤔", threadId, type, 100000000)
                    except Exception:
                        pass
                    return
        self._guide(data, threadId, type, userId)
def caroCommand(self, message, data, userId, threadId, type):
    return CaroCommand(self).run(message, data, userId, threadId, type)
def CaroReply(self, message, data, userId, threadId, type):
    uid     = str(userId)
    session = SessionManager.get(uid)
    if not session or str(threadId) != session.thread_id:
        return
    cleaned = removeMention(self, data).strip() or (getattr(message, "text", "") or "").strip()
    if not cleaned:
        return
    tokens = cleaned.split()
    arg0   = tokens[0].lower().strip()
    if arg0 in ("stop", "quit", "end"):
        _delete_old_board(self, session)
        SessionManager.remove(uid)
        self.replyMessageStyle("🛑 Ván cờ đã hủy. Không tính điểm.",
            data, threadId, type, color="yl", title="CARO", userId=userId)
        return
    if arg0 in ("lose", "surrender", "gg"):
        board = session.board
        last  = board.last_move()
        lr, lc = last if last else (-1, -1)
        name = self.userName(uid) or uid
        pts  = _calc_match_points(board, "surrender", session)
        _update_rank(self, str(threadId), uid, name, "lose", pts)
        sign = "+" if pts >= 0 else ""
        _send_board(self, board, threadId, type,
                    last_r=lr, last_c=lc, move_num=session.move_count,
                    difficulty=session.difficulty,
                    extra=f"🏳 Bạn đầu hàng! Bot thắng.\n{sign}{pts} điểm",
                    session=session, user_id=userId, is_final=True)
        SessionManager.remove(uid)
        return
    if arg0.lstrip("./!?@#$%^&*") in ("caro", "carô", "gomoku"):
        return
    if not session.is_user_turn:
        return
    row, col = _parse_move(tokens, size=session.board.size)
    if row is None:
        return
    _player_move(self, row, col, session, data, userId, str(threadId), type)
def PvPReply(self, message, data, userId, threadId, type):
    uid      = str(userId)
    pvp_sess = PvPManager.get_session(uid)
    if not pvp_sess or pvp_sess.thread_id != str(threadId):
        return
    cleaned = removeMention(self, data).strip() or (getattr(message, "text", "") or "").strip()
    if not cleaned:
        return
    tokens = cleaned.split()
    arg0   = tokens[0].lower().strip()
    if arg0 in ("stop", "lose", "surrender", "gg"):
        loser_name = pvp_sess.player_name(uid)
        other_id   = pvp_sess.other_id(uid)
        other_name = pvp_sess.player_name(other_id)
        _update_rank(self, str(threadId), uid,      loser_name, "lose", -8)
        _update_rank(self, str(threadId), other_id, other_name, "win",  15)
        board = pvp_sess.board
        last  = board.last_move()
        lr, lc = last if last else (-1, -1)
        _pvp_send_board(self, pvp_sess,
            extra=f"{loser_name} đầu hàng! {other_name} thắng.", is_final=True)
        _send_result_card(self, str(threadId), type, other_id, other_name, True,  15)
        _send_result_card(self, str(threadId), type, uid,       loser_name, False, -8)
        PvPManager.remove_session(uid)
        return
    if pvp_sess.current_turn != uid:
        return
    row, col = _parse_move(tokens, size=pvp_sess.board.size)
    if row is None:
        return
    _pvp_player_move(self, uid, row, col, pvp_sess, data, str(threadId), type)
def _start_caro_cleanup(bot_instance):
    def _loop():
        while True:
            time.sleep(30)
            SessionManager.cleanup_expired()
            PvPManager.cleanup_expired()
    threading.Thread(target=_loop, daemon=True).start()
dependencies = {
    "name":        "caro",
    "permission":  0,
    "cooldown":    0,
    "description": "Chơi cờ caro với bot AI hoặc người khác (PvP)",
    "main":        caroCommand,
    "onLoad":      _start_caro_cleanup,
    "onReply":     CaroReply,
    "onReplyPvP":  PvPReply,
}