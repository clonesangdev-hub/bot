from app.core.index import *
bets: dict = {}
def create_bet(bet_id, player1, player2, amount, description, thread_id):
    return {
        "id": bet_id,
        "player1": player1,
        "player2": player2,
        "amount": amount,
        "description": description,
        "winner": None,
        "status": "active",
        "threadId": thread_id,
    }
def resolve_bet(bet_id, winner_id):
    if bet_id in bets and bets[bet_id]["status"] == "active":
        bets[bet_id]["status"] = "resolved"
        bets[bet_id]["winner"] = winner_id
        return True
    return False
def _help_text(prefix):
    return (
        "🎰 Trò chơi Cá Độ\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "📝 Cách dùng:\n"
        f"{prefix}caudo [@người] [số tiền] [nội dung cược]\n"
        f"{prefix}caudo resolve [ID cược] [@người thắng]\n"
        f"{prefix}caudo list\n\n"
        "💡 Ví dụ:\n"
        f"{prefix}caudo @Bạn 10000 Bạn thua mà\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    )
def caudoCommand(self, message, data, userId, threadId, type):
    prefix = getattr(self, "prefix", "/") or "/"
    text = getattr(message, "text", None)
    if text is None:
        text = str(message)
    args = text.split()[1:]
    try:
        if not args:
            self.replyMessageStyle(_help_text(prefix), data, threadId, type, color="or", title="CÁ ĐỘ", userId=userId)
            return
        sub = args[0].lower()
        if sub == "list":
            open_bets = [b for b in bets.values() if b["threadId"] == threadId and b["status"] == "active"]
            if not open_bets:
                self.replyMessageStyle("🚫 Nhóm này chưa có kèo cược nào đang mở.", data, threadId, type,
                                       color="or", title="CÁ ĐỘ", userId=userId)
                return
            lines = [f"• {b['id']} — {b['amount']:,} VNĐ — {b['description']}".replace(",", ".") for b in open_bets]
            self.replyMessageStyle("📋 Kèo đang mở:\n" + "\n".join(lines), data, threadId, type,
                                   color="gr", title="CÁ ĐỘ", userId=userId)
            return
        if sub == "resolve":
            if len(args) < 2:
                self.replyMessageStyle(f"Cú pháp: {prefix}caudo resolve [ID cược] [@người thắng]",
                                       data, threadId, type, color="r", title="CÁ ĐỘ", userId=userId)
                return
            bet_id = args[1]
            mentions = extractUids(data)
            winner_id = mentions[0] if mentions else (args[2] if len(args) > 2 else None)
            if not winner_id:
                self.replyMessageStyle("❌ Phải tag người thắng hoặc ghi rõ UID người thắng.",
                                       data, threadId, type, color="r", title="CÁ ĐỘ", userId=userId)
                return
            if bet_id not in bets:
                self.replyMessageStyle(f"❌ Không tìm thấy kèo cược '{bet_id}'.",
                                       data, threadId, type, color="r", title="CÁ ĐỘ", userId=userId)
                return
            bet = bets[bet_id]
            if bet["status"] != "active":
                self.replyMessageStyle(f"⚠️ Kèo cược '{bet_id}' đã được chốt trước đó rồi.",
                                       data, threadId, type, color="or", title="CÁ ĐỘ", userId=userId)
                return
            resolve_bet(bet_id, winner_id)
            winner_name = self.userName(winner_id) if hasattr(self, "userName") else winner_id
            self.replyMessageStyle(
                f"🏆 Kèo cược '{bet_id}' đã chốt!\n"
                f"👤 Người thắng: {winner_name}\n"
                f"💰 Số tiền: {bet['amount']:,} VNĐ\n"
                f"📝 Nội dung: {bet['description']}".replace(",", "."),
                data, threadId, type, color="gr", title="CÁ ĐỘ", userId=userId,
            )
            return
        if len(args) < 2:
            self.replyMessageStyle("❌ Thiếu tham số! Dùng: caudo [@người] [số tiền] [nội dung]",
                                   data, threadId, type, color="r", title="CÁ ĐỘ", userId=userId)
            return
        mentions = extractUids(data)
        opponent = mentions[0] if mentions else None
        amount_idx = 1 if opponent else 0
        if len(args) <= amount_idx:
            self.replyMessageStyle("❌ Thiếu số tiền cược!", data, threadId, type,
                                   color="r", title="CÁ ĐỘ", userId=userId)
            return
        try:
            amount = int(args[amount_idx])
            if amount <= 0:
                raise ValueError
        except ValueError:
            self.replyMessageStyle("❌ Số tiền không hợp lệ.", data, threadId, type,
                                   color="r", title="CÁ ĐỘ", userId=userId)
            return
        description = " ".join(args[amount_idx + 1:]) or "(không ghi nội dung)"
        bet_id = f"{userId}_{len(bets)}"
        bets[bet_id] = create_bet(bet_id, userId, opponent or "chưa xác định", amount, description, threadId)
        creator_name = self.userName(userId) if hasattr(self, "userName") else userId
        self.replyMessageStyle(
            f"🎰 Tạo cược thành công!\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Người tạo: {creator_name}\n"
            f"💰 Số tiền: {amount:,} VNĐ\n"
            f"📝 Nội dung: {description}\n"
            f"📌 ID cược: {bet_id}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 Gõ: {prefix}caudo resolve {bet_id} @người_thắng".replace(",", "."),
            data, threadId, type, color="gr", title="CÁ ĐỘ", userId=userId,
        )
    except Exception as e:
        logger.errorw(f"[caudo] lỗi: {e}")
        self.replyMessageStyle(f"❌ Có lỗi xảy ra: {e}", data, threadId, type,
                               color="r", title="CÁ ĐỘ", userId=userId)
dependencies = {
    "name":        "caudo",
    "permission":  0,
    "cooldown":    2,
    "description": "Trò chơi cá độ - Đặt cược với bạn bè",
    "alias":       ["bet", "gamble", "cd"],
    "main":        caudoCommand,
}