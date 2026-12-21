import random
import json
from fbchat import Message
config = {
    "name": "caudo",
    "aliases": ["bet", "gamble", "cd"],
    "version": "2.0.0",
    "role": 0,
    "author": "Cascade",
    "description": "Trò chơi cá độ - Đặt cược với bạn bè",
    "category": "Game",
    "usage": "caudo [@người] [số tiền] [nội dung cược]",
    "cooldowns": 2
}
bets = {}
def create_bet(bet_id, player1, player2, amount, description):
    return {
        'id': bet_id,
        'player1': player1,
        'player2': player2,
        'amount': amount,
        'description': description,
        'winner': None,
        'status': 'active'
    }
def resolve_bet(bet_id, winner_id):
    if bet_id in bets:
        bets[bet_id]['status'] = 'resolved'
        bets[bet_id]['winner'] = winner_id
        return True
    return False
def run(client, args, mid, author_id, message, message_object, thread_id, thread_type):
    try:
        if not args:
            client.send(Message("""
🎰 Trò chơi Cá Độ
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📝 Cách dùng:
caudo [@người] [số tiền] [nội dung cược]
💡 Ví dụ:
caudo @Bạn 10000 Bạn thua mà
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""), thread_id=thread_id, thread_type=thread_type)
            return
        if len(args) < 3:
            client.send(Message("❌ Thiếu tham số! Dùng: caudo [@người] [số tiền] [nội dung]"),
                       thread_id=thread_id, thread_type=thread_type)
            return
        try:
            amount = int(args[1])
            if amount <= 0:
                client.send(Message("❌ Số tiền phải lớn hơn 0"),
                           thread_id=thread_id, thread_type=thread_type)
                return
        except ValueError:
            client.send(Message("❌ Số tiền không hợp lệ"),
                       thread_id=thread_id, thread_type=thread_type)
            return
        description = ' '.join(args[2:])
        bet_id = f"{author_id}_{len(bets)}"
        bet = create_bet(bet_id, author_id, "opponent", amount, description)
        bets[bet_id] = bet
        msg = f"""
🎰 Tạo cược thành công!
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
👤 Người tạo: <{author_id}>
💰 Số tiền: {amount:,} VNĐ
📝 Nội dung: {description}
📌 ID cược: {bet_id}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 Gõ: caudo resolve {bet_id} [người thắng]
"""
        client.send(Message(msg), thread_id=thread_id, thread_type=thread_type)
    except Exception as e:
        print(f"[caudo] Error: {str(e)}")
        client.send(Message(f"❌ Lỗi: {str(e)}"),
                   thread_id=thread_id, thread_type=thread_type)