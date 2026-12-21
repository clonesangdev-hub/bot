HELP_ITEMS = [
    {"icon": "🎭", "cmd": "{p}gem [câu hỏi]",           "desc": "Hỏi AI"},
    {"icon": "🎮", "cmd": "{p}game",                     "desc": "Xem danh sách lệnh game"},
    {"icon": "🌤️", "cmd": "{p}thoitiet [thành phố]",     "desc": "Xem thời tiết"},
    {"icon": "🖊️", "cmd": "{p}Pinterest [Tên ảnh]",      "desc": "Tìm ảnh ngẫu nhiên"},
    {"icon": "🎧", "cmd": "{p}zing [tên bài hát]",       "desc": "Tìm bài hát"},
    {"icon": "🎬", "cmd": "{p}capcut [nội dung]",        "desc": "Tìm video capcut"},
]
GAME_ITEMS = [
    {"icon": "🎴", "cmd": "{p}menu",                                                "desc": "Menu bot"},
    {"icon": "💸", "cmd": "{p}money daily",                                         "desc": "Nhận phần thưởng hàng ngày"},
    {"icon": "🗿", "cmd": "{p}myboy",                                               "desc": "Quản lí bot"},
    {"icon": "🏆", "cmd": "{p}money top",                                           "desc": "Xem top người chơi giàu nhất"},
    {"icon": "💰", "cmd": "{p}money check",                                         "desc": "Kiểm tra số dư tài khoản"},
    {"icon": "🎲", "cmd": "{p}nongtrai",                                            "desc": "Chơi trò chơi Nông Trại"},
    {"icon": "🎲", "cmd": "{p}taixiu",                                              "desc": "Chơi trò chơi Tài Xỉu"},
    {"icon": "🎲", "cmd": "{p}tutien",                                              "desc": "Chơi trò chơi Tu Tiên"},
    {"icon": "🎲", "cmd": "{p}caro",                                                "desc": "Chơi trò chơi Caro"},
    {"icon": "🎲", "cmd": "{p}baucua",                                              "desc": "Chơi trò chơi Bầu Cua"},
    {"icon": "🎲", "cmd": "{p}altp",                                                "desc": "Chơi trò chơi Kéo Búa Bao"},
    {"icon": "💰", "cmd": "{p}money pay [số tiền] [@người nhận]",                  "desc": "Chuyển tiền cho người khác"},
]
def build(items, prefix):
    return [{**it, "cmd": it["cmd"].format(p=prefix)} for it in items]