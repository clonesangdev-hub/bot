from app.core.index import *
import random
import time
import os
import json
import threading
des = {
    'version': "2.7.0",
    'credits': "taipham",
    'description': "LIFE RPG",
}
DATA_PATH = "modules/cache/life.json"
WORK_COOLDOWN = 30
dir_name = os.path.dirname(DATA_PATH)
if dir_name and not os.path.exists(dir_name):
    os.makedirs(dir_name, exist_ok=True)
try:
    USER_PERMISSION = PermissionLevel.USER.value
except Exception:
    USER_PERMISSION = 0
SHOP = {
    "food": {
        "banh-mi":   {"label": "🥖 Bánh mì",        "price": 15_000,  "desc": "Bánh mì truyền thống Việt Nam"},
        "pho-bo":    {"label": "🍜 Phở bò",          "price": 40_000,  "desc": "Phở bò Hà Nội thơm ngon"},
        "com-tam":   {"label": "🍚 Cơm tấm",         "price": 35_000,  "desc": "Cơm tấm sườn bì chả"},
        "bun-bo":    {"label": "🍜 Bún bò Huế",      "price": 40_000,  "desc": "Bún bò Huế chuẩn vị"},
        "tra-sua":   {"label": "🧋 Trà sữa",         "price": 30_000,  "desc": "Trà sữa trân châu đường đen"},
        "ca-phe":    {"label": "☕ Cà phê đen",      "price": 15_000,  "desc": "Cà phê đen đá đậm đà"},
        "nuoc-suoi": {"label": "💧 Nước suối",       "price": 5_000,   "desc": "Nước suối tinh khiết"},
        "bia-sg":    {"label": "🍺 Bia Sài Gòn",      "price": 12_000,  "desc": "Bia Sài Gòn uống giải sầu"},
        "banh-keo":  {"label": "🍬 Bánh kẹo",        "price": 20_000,  "desc": "Bánh kẹo ngọt ăn vặt"},
    },
    "electronics": {
        "dien-thoai": {"label": "📱 Điện thoại mới", "price": 5_000_000, "desc": "Smartphone giải trí"},
        "loa-bt":     {"label": "🔊 Loa bluetooth",  "price": 2_000_000, "desc": "Âm thanh cực sống động"},
        "laptop":     {"label": "💻 Laptop mới",     "price": 15_000_000, "desc": "Máy tính cấu hình cao để làm việc"},
    },
    "daily": {
        "dau-goi":  {"label": "🧴 Dầu gội",       "price": 50_000,  "desc": "Dầu gội đầu thơm mát"},
        "sua-tam":  {"label": "🧼 Sữa tắm",       "price": 45_000,  "desc": "Sữa tắm dưỡng da"},
        "kem-danh-rang": {"label": "🪥 Kem đánh răng", "price": 20_000, "desc": "Bảo vệ răng miệng"},
        "khan-mat": {"label": "🧻 Khăn mặt",      "price": 25_000,  "desc": "Khăn mặt cotton mềm"},
        "bot-giat": {"label": "🧺 Bột giặt",      "price": 60_000,  "desc": "Giặt sạch quần áo"},
        "nuoc-rua-chen": {"label": "🧽 Nước rửa chén", "price": 30_000, "desc": "Rửa sạch bát đũa"},
        "quan-ao":  {"label": "👕 Bộ quần áo mới", "price": 200_000, "desc": "Áo quần tươm tất"},
    },
}
CONSUMABLE_EFFECT = {
    "banh-mi": {"happiness": 5, "health": 10}, "pho-bo": {"happiness": 10, "health": 20},
    "com-tam": {"happiness": 8, "health": 15}, "bun-bo": {"happiness": 10, "health": 20},
    "tra-sua": {"happiness": 15, "health": 5}, "ca-phe": {"happiness": 10, "health": -2},
    "nuoc-suoi": {"happiness": 2, "health": 5}, "bia-sg": {"happiness": 12, "health": -5},
    "banh-keo": {"happiness": 8, "health": 2},
}
USE_COOLDOWN = 60
ELECTRONICS_EFFECT = {
    "dien-thoai": {"happiness": 15, "desc": "lướt điện thoại giải trí"},
    "loa-bt":     {"happiness": 12, "desc": "bật nhạc từ loa bluetooth thư giãn"},
    "laptop":     {"happiness": 10, "desc": "dùng laptop xem phim, lướt web"},
}
DAILY_EFFECT = {
    "dau-goi":       {"happiness": 3, "looks": 5,  "desc": "gội đầu thơm tho sạch sẽ"},
    "sua-tam":       {"happiness": 3, "looks": 5,  "desc": "tắm rửa sạch sẽ thơm tho"},
    "kem-danh-rang": {"happiness": 2, "looks": 3,  "desc": "đánh răng sạch sẽ thơm miệng"},
    "khan-mat":      {"happiness": 2, "looks": 2,  "desc": "lau mặt sảng khoái"},
    "quan-ao":       {"happiness": 5, "looks": 10, "desc": "diện bộ đồ mới tinh tươm"},
    "bot-giat":      {"happiness": 3, "looks": 0,  "desc": "giặt giũ quần áo thơm tho"},
    "nuoc-rua-chen": {"happiness": 2, "looks": 0,  "desc": "rửa bát đĩa sạch bong"},
}
HOUSES = {
    "nhacui": {"label": "🏠 Nhà gỗ tự xây bằng củi", "price": 0},
    "cap4": {"label": "🏠 Nhà cấp 4 khang trang", "price": 150_000_000},
    "chungcu": {"label": "🏢 Căn hộ chung cư cao cấp", "price": 1_200_000_000},
    "bietthu": {"label": "🏰 Biệt thự sân vườn xa hoa", "price": 8_000_000_000}
}
CARS = {
    "xedap":    {"label": "🚲 Xe đạp thường", "price": 1_500_000},
    "xedap-td": {"label": "🚵 Xe đạp thể thao", "price": 6_000_000},
    "wave":     {"label": "🛵 Xe máy Wave Alpha", "price": 18_000_000},
    "sh":       {"label": "🛵 Xe máy SH 150i bóng loáng", "price": 100_000_000},
    "xedien":   {"label": "🛺 Xe điện VinFast Klara", "price": 25_000_000},
    "oto-dien": {"label": "⚡ Ô tô điện VinFast VF8", "price": 900_000_000},
    "vios":     {"label": "🚗 Ô tô Toyota Vios siêu bền", "price": 550_000_000},
    "mec":      {"label": "🚗 Ô tô Mercedes C200 sang chảnh", "price": 1_800_000_000}
}
JOBS = {
    "tronho": {
        "label": "🧱 Trộn Hồ",
        "description": "Trộn xi măng, cát, nước thành hồ dẻo để xây dựng.",
        "income": (40_000, 90_000),
        "injuryChance": 12,
        "injuryHealth": (5, 15),
        "happinessCost": (3, 8),
        "req": {},
        "actions": {
            "tronho": {
                "desc": "hì hục xúc cát xách nước trộn từng mẻ hồ dẻo quánh dưới nắng",
                "dialogues": ["Mệt mỏi quá, rã rời cái lưng rồi phụ ơi!", "Trộn đều tay lên, thợ chính đang la ó đòi hồ kìa!", "Nắng nôi thế này vất vả thật, thèm cốc trà đá mát lạnh ghê."]
            },
            "ganhho": {
                "desc": "gánh hai xô hồ nặng trĩu vai đi thăng bằng trên giàn giáo",
                "dialogues": ["Dép trơn quá, đi đứng phải cẩn thận không ngã gãy cổ!", "Hồ nặng trĩu cả vai, ê ẩm hết mình mẩy rồi đại ca ơi.", "Gánh nốt chuyến này rồi kiếm chỗ mát hút điếu thuốc lào."]
            }
        }
    },
    "phuho": {
        "label": "🧑‍🏭 Phụ Hồ",
        "description": "Khuân gạch, sắt thép hỗ trợ thợ chính. Việc nặng, dễ chấn thương.",
        "income": (45_000, 100_000),
        "injuryChance": 15,
        "injuryHealth": (5, 20),
        "happinessCost": (4, 9),
        "req": {"strength": 30},
        "actions": {
            "phuho": {
                "desc": "khuân từng chồng gạch đỏ nặng trịch lên tầng cao",
                "dialogues": ["Chồng gạch này nặng quá sức tưởng tượng...", "Bê xếp cẩn thận nha tụi bây, gạch vỡ cai thầu phạt tiền đó!", "Anh thợ xây ơi đợi em xíu, em vác gạch lên liền!"]
            },
            "khuansat": {
                "desc": "vác những cây sắt phi dài ngoằng trên vai di chuyển quanh công trường",
                "dialogues": ["Sắt nhọn hoắt hà, sơ sẩy xước da một cái là đi tong mũi uốn ván.", "Mọi người tránh đường giùm em nha, sắt dài dễ va quệt lắm!", "Vừa vác vừa lo sập giàn giáo, đúng là nghề bán mồ hôi đổi tiền cơm."]
            }
        }
    },
    "thoxay": {
        "label": "👷 Thợ Xây",
        "description": "Xây tường, tô trát đòi hỏi tay nghề và độ chính xác cao.",
        "income": (70_000, 150_000),
        "injuryChance": 10,
        "injuryHealth": (5, 18),
        "happinessCost": (3, 7),
        "req": {"strength": 50},
        "actions": {
            "thoxay": {
                "desc": "đặt thước ngắm nghía rồi xây từng viên gạch thẳng tắp",
                "dialogues": ["Bức tường này phải xây thật thẳng, lệch một ly là dỡ đi xây lại mệt lắm.", "Hồ đâu rồi phụ ơi, nhanh cái tay lên cho thợ làm việc coi nào!", "Đường hoa văn này trát hơi khó nhưng tay nghề mình dư sức cân."]
            },
            "trattuong": {
                "desc": "cầm bàn xoa miết láng mịn lớp vữa dẻo trên bề mặt tường",
                "dialogues": ["Tô tường là phải thật đều tay, chỗ dày chỗ mỏng nhìn xấu hoắc hà.", "Mảng tường này rộng ghê, xoa muốn rụng cả khớp vai rồi.", "Nhìn bức tường láng bóng như gương thế này thấy sướng cả mắt!"]
            }
        }
    },
    "may": {
        "label": "🧵 Thợ May",
        "description": "May vá quần áo tại xưởng gia công. Công việc nhẹ nhàng khép kín.",
        "income": (35_000, 80_000),
        "injuryChance": 4,
        "injuryHealth": (1, 5),
        "happinessCost": (1, 4),
        "req": {},
        "actions": {
            "maydo": {
                "desc": "ngồi trước máy may đạp bàn đạp xoành xoạch cho kịp đơn hàng xuất khẩu",
                "dialogues": ["Đường chỉ này bị lệch một tí rồi, phải dùng kim gỡ ra may lại.", "Cố gắng tăng ca nốt tối nay để hoàn thành lô áo thun xuất khẩu.", "Mắt mờ hết cả đi vì tập trung nhìn vào mũi kim nãy giờ."]
            },
            "catvai": {
                "desc": "dùng chiếc kéo lớn cắt từng thớ vải thô theo rập thiết kế sẵn",
                "dialogues": ["Cắt chệch đi một đường kéo là hỏng cả mét vải đắt tiền ngay.", "Kéo cùn quá, tí nữa phải nhờ người đem đi mài lại mới được.", "Từng nét phấn vẽ rập đều phải chuẩn xác tuyệt đối."]
            }
        }
    },
    "fixbug": {
        "label": "💻 Lập Trình Viên (Fixbug)",
        "description": "Ngồi máy tính gõ code và sửa lỗi phần mềm. Hủy hoại tâm trí cực mạnh.",
        "income": (100_000, 250_000),
        "injuryChance": 0,
        "injuryHealth": (0, 0),
        "happinessCost": (6, 15),
        "req": {"iq": 50},
        "actions": {
            "gocode": {
                "desc": "gõ phím lọc cọc phát triển tính năng mới cho dự án",
                "dialogues": ["Ủa sao chạy dưới localhost ngon lành cành đào mà deploy lên server lại tèo?", "Tính năng này khách hàng thay đổi yêu cầu lần thứ 5 trong tuần rồi đó!", "Code có vẻ chạy mượt mà rồi, hy vọng tối nay không có cuộc gọi khẩn cấp báo sập."]
            },
            "debug": {
                "desc": "vò đầu bứt tai dò tìm nguyên nhân gây tràn bộ nhớ hệ thống",
                "dialogues": ["Hóa ra thiếu dấu chấm phẩy chết tiệt ở cuối dòng code!", "Đứa nào viết cái đống logic rác rưởi này vậy trời?! À... hóa ra là mình viết tháng trước.", "Dò bug từ sáng tới tối chỉ để thấy một lỗi cú pháp siêu ngớ ngẩn."]
            }
        }
    },
    "ship": {
        "label": "🛵 Shipper",
        "description": "Chạy xe giao hàng khắp các ngõ ngách thành phố bất kể nắng mưa.",
        "income": (30_000, 70_000),
        "injuryChance": 10,
        "injuryHealth": (3, 12),
        "happinessCost": (2, 6),
        "req": {},
        "actions": {
            "shiphang": {
                "desc": "phóng xe máy lạng lách giao đơn hàng hỏa tốc qua các con phố",
                "dialogues": ["Alo anh ơi, em shipper đẹp trai đang đợi ở đầu hẻm ra nhận hàng giùm em nha.", "Nắng nôi chạy xe ngoài đường rát hết cả da thịt.", "Làm ơn xin đừng bom hàng em, đơn này lời được có vài nghìn lẻ hà..."]
            },
            "layhang": {
                "desc": "đứng phân loại và sắp xếp các kiện hàng chất đống tại kho trung chuyển",
                "dialogues": ["Hôm nay hàng về nhiều dã man, chất cao như ngọn núi nhỏ luôn.", "Quét mã vạch mỏi nhừ cả tay mới gom đủ đơn đi giao.", "Xếp đống này lên yên sau xe cồng kềnh ghê, đi đường run sợ gặp bồ câu."]
            }
        }
    },
    "daubep": {
        "label": "🍳 Đầu Bếp",
        "description": "Chế biến các món ăn thơm ngon tại nhà hàng chuyên nghiệp.",
        "income": (50_000, 110_000),
        "injuryChance": 8,
        "injuryHealth": (2, 10),
        "happinessCost": (2, 5),
        "req": {"iq": 40},
        "actions": {
            "nauan": {
                "desc": "đứng trước ngọn lửa bếp khè rực cháy lắc chảo xào nấu điệu nghệ",
                "dialogues": ["Nêm thêm chút gia vị và nước mắm cốt cho chuẩn hương vị quê hương.", "Món gà sốt me bàn số 5 chuẩn bị lên mâm nhé phụ bếp ơi!", "Bếp khè nóng hầm hập, mồ hôi vã ra như tắm luôn rồi."]
            },
            "chebien": {
                "desc": "thái lát thịt mỏng, tỉa hoa rau củ quả để trang trí đĩa thức ăn bắt mắt",
                "dialogues": ["Dao vừa mới liếc bén ngót, làm việc phải tập trung kẻo mất đốt ngón tay.", "Món ăn ngon là phải đi đôi với bài trí đẹp mắt, thế mới hút khách.", "Mùi tỏi phi bơ thơm nức mũi thế này, ngửi thôi đã thấy thèm."]
            }
        }
    },
    "ktv": {
        "label": "👅 KTV",
        "description": "Phục vụ giải tỏa căng thẳng mệt mỏi cho quý khách hàng tại spa.",
        "income": (300_000, 500_000),
        "injuryChance": 12,
        "injuryHealth": (5, 15),
        "happinessCost": (2, 6),
        "req": {"looks": 50},
        "actions": {
            "tiepkhach": {
                "desc": "mỉm cười ngọt ngào rót đồ uống trò chuyện xua tan mệt mỏi cho khách",
                "dialogues": ["Anh có muốn uống thêm chút gì mát mẻ cho thư giãn không ạ?", "Lúc nãy mệt lắm mà tự dưng gặp anh cái em thấy vui tươi hẳn lên á.", "Cảm ơn anh đã tip chu đáo cho em nha, hôm nào rảnh nhớ ghé tìm em tiếp đó."]
            },
            "massage": {
                "desc": "thực hiện các động tác xoa bóp, đấm lưng bấm huyệt thư giãn cơ khớp",
                "dialogues": ["Lực tay em bóp thế này đã vừa vặn chưa anh, có cần mạnh hơn không ạ?", "Bả vai anh mỏi cứng ngắc luôn nè, chắc do ngồi làm việc máy tính nhiều quá.", "Nhắm mắt thư giãn đi anh ơi, gạt hết mọi ưu tư phiền muộn ngoài kia đi ạ!"]
            }
        }
    },
    "wibu": {
        "label": "😈 Wibu",
        "description": "Luyện kiếm pháp và chuẩn bị hành trang lên đường đi chuyển sinh.",
        "income": (60_000, 120_000),
        "injuryChance": 8,
        "injuryHealth": (5, 20),
        "happinessCost": (3, 7),
        "req": {"iq": 20},
        "actions": {
            "chuyensinh": {
                "desc": "đứng giữa quảng trường hét lớn 'Sức mạnh bóng tối hãy thức tỉnh' tìm xe tải để chuyển sinh",
                "dialogues": ["Hỡi thế giới phàm trần ngu muội kia, hãy run sợ trước sức mạnh của ta!", "Kakarot, mi không bao giờ có cửa làm đối thủ của ta đâu nha!", "Harem thế giới mới đang vẫy gọi ta phía trước rồi, tiến lên thôiii!"]
            },
            "caiphim": {
                "desc": "đóng chặt cửa phòng nằm ôm gối waifu 2D cày anime xuyên màn đêm",
                "dialogues": ["Waifu của tôi đáng yêu xỉu, ai dám bảo người yêu 2D không tồn tại bước ra đây?!", "Phân cảnh này xúc động rơi nước mắt, đúng là siêu phẩm anime của năm.", "Tự nhủ xem nốt tập này rồi đi ngủ... Ơ kìa, sao nghe tiếng chim hót sáng rồi?"]
            }
        }
    },
    "phimnhat": {
        "label": "🎬 Đóng Phim Nhật",
        "description": "Công việc đặc thù đòi hỏi nhan sắc vượt trội và một thể lực bền bỉ vô song.",
        "income": (500_000, 800_000),
        "injuryChance": 10,
        "injuryHealth": (10, 25),
        "happinessCost": (4, 9),
        "req": {"looks": 60, "strength": 40},
        "actions": {
            "dongphim": {
                "desc": "diễn xuất nhiệt tình, rên rỉ 'yamateee kudasai' chuẩn chỉ cùng bạn diễn nóng bỏng",
                "dialogues": ["Yamateee kudasaiii senpaiii ohh yeshh!", "Bạn diễn hôm nay nóng bỏng và phối hợp ăn ý không thể chê vào đâu được.", "Cảnh quay này tiêu tốn nhiều calo quá, mệt bở hơi tai mà sướng dã man!"]
            },
            "phongvan": {
                "desc": "ngồi ngượng ngùng trước ống kính máy quay chia sẻ cảm xúc hậu trường bộ phim",
                "dialogues": ["Dạ, cảnh quay vừa rồi em có đôi chút hồi hộp nhưng may mắn là đã hoàn thành tốt...", "Hy vọng tất cả mọi người sẽ yêu thích và đón nhận nồng nhiệt sản phẩm mới này của tụi em.", "Bạn diễn nam vô cùng lịch sự, tinh tế và luôn giúp đỡ em trong các góc quay khó."]
            }
        }
    }
}
def load_life():
    return load_json(DATA_PATH, {"users": {}})
def save_life(store):
    save_json(DATA_PATH, store)
def ensure_user(u):
    u.setdefault("gender", "boy")
    u.setdefault("age", 18)
    u.setdefault("job", None)
    if u["job"] and u["job"] not in JOBS:
        u["job"] = None
    u.setdefault("money", 50_000)
    u.setdefault("atm", 0)
    u.setdefault("health", 100)
    u.setdefault("iq", random.randint(20, 100))
    u.setdefault("strength", random.randint(20, 100))
    u.setdefault("happiness", 50)
    u.setdefault("hunger", 0)
    u.setdefault("lastUse", 0)
    u.setdefault("looks", random.randint(20, 100))
    u.setdefault("social", random.randint(20, 100))
    u.setdefault("morality", random.randint(30, 100))
    u.setdefault("personality", random.choice(["Nhân hậu", "Hài hước", "Thật thà", "Năng động(bị down)", "Kiên định"]))
    u.setdefault("family", {
        "cha": {"nghe": random.choice(["Nghệ nhân", "Làm vườn", "Công nhân", "Thương gia"]), "tuoi": random.randint(42, 60), "strength": random.randint(35, 95), "iq": random.randint(35, 95)},
        "me": {"nghe": random.choice(["Làm vườn", "Giáo viên", "Kinh doanh tự do", "Nội trợ"]), "tuoi": random.randint(39, 57), "strength": random.randint(25, 85), "iq": random.randint(40, 98)},
        "ace": random.randint(0, 3), "que": random.choice(["Nha Trang", "Hà Nội", "Sài Gòn", "Đà Nẵng"]), "kinhte": random.choice(["Nghèo", "Trung bình", "Khá giả"])
    })
    u.setdefault("bag", {})
    u.setdefault("houses", [])
    u.setdefault("cars", [])
    u.setdefault("children", 0)
    u.setdefault("friends", [])
    u.setdefault("friendRequests", [])
    u.setdefault("lover", None)
    u.setdefault("married", None)
    u.setdefault("lastWork", 0)
    u.setdefault("lastXin", 0)
    u.setdefault("lastChop", 0)
    u.setdefault("lastHoc", 0)
    u.setdefault("lastLamDep", 0)
    return u
HOC_COOLDOWN = 180
LAMDEP_COOLDOWN = 180
LAMDEP_COST = 100_000
def fmt_money(n):
    return f"{int(n):,}đ".replace(",", ".")
def morality_bar(m):
    filled = max(0, min(10, int(m // 10)))
    return "🟩" * filled + "░" * (10 - filled)
def get_job_detail_text(job_key, prefix):
    if job_key not in JOBS:
        return None
    j = JOBS[job_key]
    avg_income = (j["income"][0] + j["income"][1]) // 2
    avg_month_30 = avg_income * 30
    avg_month_90 = avg_income * 90
    req_str = "❌ Không đòi hỏi chỉ số"
    if j.get("req"):
        req_str = " | ".join([f"📊 {k.upper()} >= {v}" for k, v in j["req"].items()])
    act_lines = []
    for act_cmd, act_data in j.get("actions", {}).items():
        act_lines.append(f"  • `{prefix}life {act_cmd}`: {act_data.get('desc')}")
    act_txt = "\n".join(act_lines)
    text = (
        f"🔍 CHI TIẾT NGHỀ NGHIỆP: {j['label']} 🔍\n"
        f"━━━━━━━━━━━━━━\n"
        f"📝 Mô tả nghề: {j['description']}\n"
        f"🎯 Yêu cầu tuyển dụng: {req_str}\n"
        f"━━━━━━━━━━━━━━\n"
        f"💰 Hệ Thống Thu Nhập Tộc RPG:\n"
        f" ├ Lương mỗi ca: {fmt_money(j['income'][0])} ~ {fmt_money(j['income'][1])}\n"
        f" ├ Lương trung bình/ca: {fmt_money(avg_income)}\n"
        f" └ 📈 Lương tháng dự kiến:\n"
        f"   + Làm sương sương (30 ca/tháng): ~{fmt_money(avg_month_30)}\n"
        f"   + Cày cuốc tăng ca (90 ca/tháng): ~{fmt_money(avg_month_90)}\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚡ Các lệnh thao tác làm việc & Lời thoại:\n{act_txt}\n"
        f"━━━━━━━━━━━━━━\n"
        f"💡 *Mẹo: Để nộp đơn ứng tuyển nghề này, hãy gõ:* `{prefix}life job {job_key}`"
    )
    return text
def _life_success(self, text, threadId, type, data, userId=None):
    self.replyMessageStyle(text, data, threadId, type, color="gr", title="LIFE RPG", userId=userId)
SPAM_WINDOW_SEC = 2
SPAM_MAX_CALLS = 5
SPAM_BLOCK_SEC = 120
SPAM_STRIKE_LIMIT = 3
LIFE_ADMIN_UIDS = ["647719623320781871"
]
_life_spam_state = {}
_life_spam_lock = threading.Lock()
def _is_life_admin(uid):
    return str(uid) in LIFE_ADMIN_UIDS
def _life_fmt_duration(seconds):
    seconds = max(0, int(seconds))
    m, s = divmod(seconds, 60)
    if m and s:
        return f"{m} phút {s} giây"
    if m:
        return f"{m} phút"
    return f"{s} giây"
def _life_spam_gate(uid):
    now = time.time()
    with _life_spam_lock:
        st = _life_spam_state.setdefault(uid, {"timestamps": [], "blocked_until": 0.0})
        if st["blocked_until"] > now:
            return False, st["blocked_until"] - now, False
        st["timestamps"] = [t for t in st["timestamps"] if now - t <= SPAM_WINDOW_SEC]
        st["timestamps"].append(now)
        if len(st["timestamps"]) >= SPAM_MAX_CALLS:
            st["blocked_until"] = now + SPAM_BLOCK_SEC
            st["timestamps"] = []
            return False, SPAM_BLOCK_SEC, True
        return True, 0.0, False
def lifeCommand(self, message, data, userId, threadId, type):
    raw = (getattr(message, "text", "") or "").strip()
    parts = raw.split()
    prefix = raw[0] if raw else "?"
    uid = str(userId)
    store = load_life()
    store.setdefault("banned", {})
    store.setdefault("spamStrikes", {})
    sub = parts[1].lower() if len(parts) > 1 else ""
    args = parts[2:] if len(parts) > 1 else []
    if sub == "rm":
        if not _is_life_admin(uid):
            self.sendError("Bạn không có quyền sử dụng lệnh này.", threadId, type, data)
            return
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp: `{prefix}life rm @tag` để gỡ cấm vĩnh viễn cho người bị khoá do spam.", threadId, type, data)
            return
        removed_names = []
        for rid in mentions:
            rid = str(rid)
            was_banned = rid in store["banned"]
            store["banned"].pop(rid, None)
            store["spamStrikes"].pop(rid, None)
            with _life_spam_lock:
                _life_spam_state.pop(rid, None)
            if was_banned:
                try: rname = self.userName(rid)
                except: rname = rid
                removed_names.append(rname)
        save_life(store)
        if removed_names:
            _life_success(self, f"✅ Đã gỡ cấm vĩnh viễn lệnh `{prefix}life` cho: {', '.join(removed_names)}.", threadId, type, data, userId)
        else:
            self.sendWarning("Người được tag không nằm trong danh sách bị cấm.", threadId, type, data)
        return
    if uid in store["banned"]:
        self.sendError(
            f"🚫 Bạn đã bị CẤM VĨNH VIỄN sử dụng lệnh `{prefix}life` vì spam quá nhiều lần.\n"
            f"Liên hệ quản trị viên nếu muốn được gỡ cấm.",
            threadId, type, data
        )
        return
    allowed, wait_sec, newly_blocked = _life_spam_gate(uid)
    if newly_blocked:
        store["spamStrikes"][uid] = store["spamStrikes"].get(uid, 0) + 1
        if store["spamStrikes"][uid] >= SPAM_STRIKE_LIMIT:
            store["banned"][uid] = {"at": time.time(), "reason": "spam"}
            store["spamStrikes"].pop(uid, None)
            save_life(store)
            with _life_spam_lock:
                _life_spam_state.pop(uid, None)
            self.sendError(
                f"🚫 Bạn đã spam lệnh `{prefix}life` quá {SPAM_STRIKE_LIMIT} lần và bị CẤM VĨNH VIỄN sử dụng lệnh này.\n"
                f"Liên hệ quản trị viên nếu cần được gỡ cấm.",
                threadId, type, data
            )
            return
        save_life(store)
    if not allowed:
        strikes_now = store["spamStrikes"].get(uid, 0)
        self.sendWarning(
            f"⏳ Bạn thao tác lệnh `{prefix}life` quá nhanh (spam)! (Cảnh cáo {strikes_now}/{SPAM_STRIKE_LIMIT})\n"
            f"Tạm khoá lệnh `{prefix}life` trong {_life_fmt_duration(wait_sec)}, vui lòng quay lại sau.\n"
            f"⚠️ Spam đủ {SPAM_STRIKE_LIMIT} lần sẽ bị cấm vĩnh viễn!",
            threadId, type, data
        )
        return
    if len(parts) < 2:
        lifeHelp(self, message, data, userId, threadId, type, prefix)
        return
    u = store["users"].get(uid)
    try: user_name = self.userName(uid)
    except: user_name = "Cư dân"
    if sub == "start":
        if u:
            self.sendWarning(f"Bạn đã bước vào cuộc sống rồi! Dùng `{prefix}life info` để kiểm tra thông tin.", threadId, type, data)
            return
        gender = "girl" if (args and args[0].lower() in ("girl", "nu", "gai")) else "boy"
        age = 18
        if len(args) > 1 and args[1].isdigit():
            age = max(16, min(60, int(args[1])))
        new_u = ensure_user({"gender": gender, "age": age})
        store["users"][uid] = new_u
        save_life(store)
        _life_success(self,
            f"🌱 Chào mừng {user_name} đến với thế giới mới!\n"
            f"- Giới tính: {'👧 Nữ' if gender == 'girl' else '👦 Nam'} | Tuổi: {age}\n"
            f"- Tiền vốn ban đầu: {fmt_money(new_u['money'])}\n"
            f"👉 Nhập `{prefix}life job` để đến trung tâm tìm kiếm việc làm đầu đời!",
            threadId, type, data
        , userId)
        return
    if sub == "help":
        cat = args[0].lower() if args else ""
        lifeHelp(self, message, data, userId, threadId, type, prefix, cat)
        return
    if not u:
        self.sendError(f"Bạn chưa khởi tạo nhân vật cuộc sống! Hãy gõ `{prefix}life start` để bắt đầu.", threadId, type, data)
        return
    u = ensure_user(u)
    all_actions = {}
    for j_key, j_val in JOBS.items():
        for act_cmd, act_data in j_val.get("actions", {}).items():
            all_actions[act_cmd] = {"job_key": j_key, "desc": act_data.get("desc", ""), "dialogues": act_data.get("dialogues", [])}
    if sub in all_actions:
        act_info = all_actions[sub]
        if u["job"] != act_info["job_key"]:
            user_job_key = u["job"]
            if user_job_key and user_job_key in JOBS:
                j_current = JOBS[user_job_key]
                current_actions = ", ".join([f"`{prefix}life {cmd}`" for cmd in j_current.get("actions", {}).keys()])
                err_text = (
                    f"❌ SAI LỆNH THAO TÁC CÔNG VIỆC!\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"⚠️ Công việc hiện tại của bạn là: {j_current['label']}.\n"
                    f"👉 Các thao tác làm việc hợp lệ của bạn gồm:\n"
                    f"   {current_actions}\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"💡 Nếu bạn muốn nhảy việc sang nghề khác, hãy gõ `{prefix}life job [mã nghề]` để đổi việc!"
                )
            else:
                err_text = f"❌ BẠN ĐANG THẤT NGHIỆP!\n⚠️ Thao tác `{prefix}life {sub}` chỉ dành cho người có nghề.\n👉 Hãy gõ `{prefix}life job` để nhận một công việc nhé!"
            self.replyMessageStyle(err_text, data, threadId, type, color="r", title="ERROR", userId=userId)
            return
        now = int(time.time())
        remain = WORK_COOLDOWN - (now - u.get("lastWork", 0))
        if remain > 0:
            self.sendWarning(f"⏳ Bạn đang mệt, vui lòng đợi {remain}s để hồi phục thể lực tiếp tục làm việc.", threadId, type, data)
            return
        if u["health"] <= 15:
            self.sendError("🚨 Kiệt sức! Sức khỏe của bạn quá thấp không thể làm việc. Hãy đi ăn uống để hồi máu.", threadId, type, data)
            return
        if u.get("hunger", 0) >= 80:
            hungry_lines = [
                "Bụng réo ầm ầm rồi, đói quá làm không nổi nữa đâu...",
                "Hoa mắt chóng mặt vì đói, phải kiếm gì bỏ bụng đã!",
                "Đói lả cả người rồi, tay chân run lẩy bẩy không cầm nổi dụng cụ.",
            ]
            self.sendError(
                f"🍽️ QUÁ ĐÓI ĐỂ LÀM VIỆC!\n💬 \"__{random.choice(hungry_lines)}__\"\n"
                f"👉 Dùng `{prefix}life an [mã]` hoặc `{prefix}life shop` để mua đồ ăn trước đã!",
                threadId, type, data
            )
            return
        job_data = JOBS[u["job"]]
        base_income = random.randint(*job_data["income"])
        bonus = int(base_income * 0.5)
        total_income = base_income + bonus
        u["money"] += total_income
        u["health"] = max(5, u["health"] - random.randint(5, 12))
        u["happiness"] = min(100, max(0, u["happiness"] + random.randint(-5, 5)))
        u["hunger"] = min(100, u.get("hunger", 0) + random.randint(8, 15))
        u["lastWork"] = now
        store["users"][uid] = u
        save_life(store)
        dialogue = random.choice(act_info["dialogues"]) if act_info["dialogues"] else "Làm việc chăm chỉ..."
        _life_success(self,
            f"💼 Làm Việc Chăm Chỉ - {job_data['label']}:\n"
            f"👤 {user_name} {act_info['desc']}...\n"
            f"💬 \"__{dialogue}__\"\n"
            f"━━━━━━━━━━━━━━\n"
            f"💰 Lương cơ bản: +{fmt_money(base_income)} (Thưởng thao tác +50%: +{fmt_money(bonus)})\n"
            f"💵 Nhận tổng cộng: +{fmt_money(total_income)}\n"
            f"❤️ Thể lực tiêu hao, còn: {u['health']}/100\\n"
            f"🍽️ Độ đói: {u['hunger']}/100" + (" ⚠️ (sắp đói, nên ăn gì đó!)" if u['hunger'] >= 60 else ""),
            threadId, type, data
        , userId)
        return
    if sub == "chatcay":
        now = int(time.time())
        remain = 15 - (now - u.get("lastChop", 0))
        if remain > 0:
            self.sendWarning(f"⏳ Hãy đợi {remain}s để tiếp tục chặt cây.", threadId, type, data)
            return
        cui_gain = random.randint(2, 6)
        u["bag"]["cui"] = u["bag"].get("cui", 0) + cui_gain
        u["lastChop"] = now
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🪓 Chặt cây vặt:\n{user_name} đã vác rìu vào rừng chặt củi xanh.\n📦 Nhận được: +{cui_gain} củi (Dùng để xây nhà gỗ)!", threadId, type, data, userId)
        return
    if sub == "xaynha":
        cui_req = 40
        if u["bag"].get("cui", 0) < cui_req:
            self.sendError(f"Bạn cần tích lũy tối thiểu {cui_req} củi để dựng nhà. Hiện có: {u['bag'].get('cui', 0)} củi.", threadId, type, data)
            return
        u["bag"]["cui"] -= cui_req
        if u["bag"]["cui"] <= 0: del u["bag"]["cui"]
        u["houses"].append("nhacui")
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🏰 Xây nhà thành công:\n{user_name} đã tiêu hao {cui_req} củi dựng nên một chiếc 🏠 Nhà gỗ tự xây khang trang!", threadId, type, data, userId)
        return
    HOUSEWORK = {
        "naucom": "nấu cơm giúp bố mẹ nấu bữa cơm gia đình ấm cúng", "launha": "lau nhà dọn dẹp lau sàn nhà sáng bóng sạch sẽ",
        "ruabath": "rửa bát đĩa sạch sẽ cho mẹ.", "giatdo": "giặt đồ phơi quần áo thơm tho dưới nắng giúp cả nhà",
        "donvuon": "dọn vườn nhổ cỏ tỉa cây ngoài mảnh vườn nhỏ phụ giúp cha", "choga": "cho gà ăn rải nắm ngô gọi đàn gà vào chuồng phụ mẹ",
        "suanha": "sửa nhà đóng lại cái đinh gia cố bờ tường gỗ đỡ đần cha mẹ"
    }
    if sub in HOUSEWORK:
        money_gain = random.randint(2000, 6000)
        u["money"] += money_gain
        u["morality"] = min(100, u["morality"] + 1)
        store["users"][uid] = u
        save_life(store)
        task_title = "Rửa bát" if sub == "ruabath" else "Phụ giúp việc nhà"
        text = f"🍽️ {task_title}\n━━━━━━━━━━━━━━\n{user_name} {HOUSEWORK[sub]}\n💰 Phụ giúp được: {fmt_money(money_gain)}\n📈 Đạo đức: +1\n━━━━━━━━━━━━━━\n💵 Tiền mặt: {fmt_money(u['money'])}"
        self.replyMessageStyle(text, data, threadId, type, color="gr", title="SUCCESS", userId=userId)
        return
    if sub == "info":
        if args and args[0].lower() == "job":
            target_job_key = args[1].lower() if len(args) > 1 else u["job"]
            if not target_job_key:
                self.sendError(f"Bạn đang thất nghiệp! Vui lòng nhập mã nghề để tra cứu (VD: `{prefix}life info job wibu`)", threadId, type, data)
                return
            job_text = get_job_detail_text(target_job_key, prefix)
            if not job_text:
                self.sendError(f"Mã nghề `{target_job_key}` không tồn tại trong văn phòng việc làm!", threadId, type, data)
                return
            self.replyMessage(Message(text=job_text), data, threadId, type)
            return
        job_label = JOBS[u["job"]]["label"] if (u["job"] and u["job"] in JOBS) else "Thất nghiệp"
        c_data = u["family"]["cha"]
        m_data = u["family"]["me"]
        cha_str = f"{c_data['nghe']} (Tuổi: {c_data['tuoi']} | Sức mạnh: {c_data['strength']} | IQ: {c_data['iq']})" if isinstance(c_data, dict) else str(c_data)
        me_str = f"{m_data['nghe']} (Tuổi: {m_data['tuoi']} | Sức mạnh: {m_data['strength']} | IQ: {m_data['iq']})" if isinstance(m_data, dict) else str(m_data)
        houses_txt = ", ".join([HOUSES[h]["label"] for h in u["houses"] if h in HOUSES]) if u["houses"] else "Vô gia cư"
        cars_txt = ", ".join([CARS[c]["label"] for c in u["cars"] if c in CARS]) if u["cars"] else "Chưa sở hữu xe"
        text = (
            "🏥 THÔNG TIN NHÂN MẠNG 🏥\n"
            "━━━━━━━━━━━━━━\n"
            f"📝 {user_name}\n"
            f"- Giới tính: {'Nữ 👧' if u['gender']=='girl' else 'Nam 👦'} | Tuổi: {u['age']}\n"
            f"- Nghề nghiệp: {job_label}\n"
            "━━━━━━━━━━━━━━\n"
            "👪 Gia đình\n"
            f"- Cha: {cha_str}\n"
            f"- Mẹ: {me_str}\n"
            f"- Anh chị em: {u['family']['ace']} người | Quê: {u['family']['que']} | Kinh tế: {u['family']['kinhte']}\n"
            "━━━━━━━━━━━━━━\n"
            "📊 Chỉ số cá nhân\n"
            f"❤️ Máu: {u['health']}/100\n"
            f"🧠 IQ: {u['iq']}/100\n"
            f"💪 Sức mạnh: {u['strength']}/100\n"
            f"🥰 Hạnh phúc: {u['happiness']}/100\n"
            f"👗 Nhan sắc: {u['looks']}/100\n"
            f"🤝 Giao tiếp: {u['social']}/100\n"
            f"🍽️ Độ đói: {u.get('hunger', 0)}/100" + (" ⚠️ ĐÓI!" if u.get('hunger', 0) >= 80 else "") + "\n"
            "━━━━━━━━━━━━━━\n"
            f"⭐ Đạo đức: {morality_bar(u['morality'])} ({u['morality']}/100)\n"
            f"🧠 Nhân cách: {u['personality']}\n"
            "━━━━━━━━━━━━━━\n"
            "💰 Tài sản\n"
            f"- Tiền mặt: {fmt_money(u['money'])} | ATM: {fmt_money(u['atm'])}\n"
            f"- Nhà ở: {houses_txt}\n"
            f"- Xe cộ: {cars_txt}\n"
            "━━━━━━━━━━━━━━\n"
            f"👤 Bạn bè ({len(u['friends'])})\n"
        )
        if u["friends"]: text += "\n".join([f"• {f}" for f in u["friends"]])
        else: text += "- Chưa kết giao bạn bè."
        if u["lover"]: text += f"\n💕 Người yêu: {u['lover']}"
        if u["married"]: text += f"\n💍 Bạn đời: {u['married']}"
        if u["children"]: text += f"\n👶 Con cái: {u['children']} người con"
        hp_line = f"❤️ Máu: {u['health']}/100"
        hp_start = text.index(hp_line)
        style_json = json.dumps({"styles": [{
            "start": len(text[:hp_start].encode("utf-16-le")) // 2,
            "len": len(hp_line.encode("utf-16-le")) // 2,
            "st": "c_15a85f,f_12"
        }], "ver": 0})
        msg = Message(text=text)
        msg.style = style_json
        self.replyMessage(msg, data, threadId, type)
        return
    if sub == "restart":
        store["users"].pop(uid, None)
        save_life(store)
        _life_success(self, f"🔄 Bạn đã kết thúc kiếp này! Gõ `{prefix}life start` để tạo lại nhân vật.", threadId, type, data, userId)
        return
    if sub == "job":
        if not args:
            current_job = JOBS[u["job"]]["label"] if (u["job"] and u["job"] in JOBS) else "Chưa có nghề (Thất nghiệp)"
            lines = ["🏢 TRUNG TÂM GIỚI THIỆU VIỆC LÀM 🏢", "━━━━━━━━━━━━━━", f"📋 Nghề nghiệp hiện tại: {current_job}", "━━━━━━━━━━━━━━"]
            for key, j in JOBS.items():
                req_str = "Không"
                if j.get("req"): req_str = ", ".join([f"{k.upper()}>={v}" for k, v in j["req"].items()])
                act_cmds = " hoặc ".join([f"`{prefix}life {cmd}`" for cmd in j.get("actions", {}).keys()])
                lines.append(f"📌 {j['label']} (`{key}`)\n 💰 Thu nhập: {fmt_money(j['income'][0])}-{fmt_money(j['income'][1])}/ca\n └ Thao tác: {act_cmds}\n └ Yêu cầu: {req_str}")
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"👉 Gõ `{prefix}life job [mã nghề]` để nộp đơn ứng tuyển.")
            lines.append(f"👉 Gõ `{prefix}life job info [mã nghề]` hoặc `{prefix}life info job [mã nghề]` để xem chi tiết lương & thoại hành động!")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if args[0].lower() == "info":
            target_job_key = args[1].lower() if len(args) > 1 else u["job"]
            if not target_job_key:
                self.sendError(f"Bạn đang thất nghiệp! Vui lòng nhập mã nghề để tra cứu (VD: `{prefix}life job info wibu`)", threadId, type, data)
                return
            job_text = get_job_detail_text(target_job_key, prefix)
            if not job_text:
                self.sendError(f"Mã nghề `{target_job_key}` không tồn tại!", threadId, type, data)
                return
            self.replyMessage(Message(text=job_text), data, threadId, type)
            return
        job_key = args[0].lower()
        if job_key not in JOBS:
            self.sendError(f"Mã nghề `{job_key}` không tồn tại. Thử gõ `{prefix}life job` xem danh sách viết liền.", threadId, type, data)
            return
        target_job = JOBS[job_key]
        for stat, min_val in target_job.get("req", {}).items():
            if u.get(stat, 0) < min_val:
                self.sendError(f"Chỉ số {stat.upper()} của bạn chưa đạt yêu cầu {min_val} để làm {target_job['label']}!", threadId, type, data)
                return
        fee = 50_000
        fee_msg = ""
        if u["job"] is not None and u["job"] != job_key:
            if u["money"] < fee:
                self.sendError(f"Bạn cần {fmt_money(fee)} phí bồi thường hợp đồng cũ để nhảy việc!", threadId, type, data)
                return
            u["money"] -= fee
            fee_msg = f"\n💸 Phí đền bù hợp đồng cũ: -{fmt_money(fee)}."
        u["job"] = job_key
        store["users"][uid] = u
        save_life(store)
        act_help = " hoặc ".join([f"`{prefix}life {c}`" for c in target_job.get("actions", {}).keys()])
        _life_success(self, f"✅ TUYỂN DỤNG THÀNH CÔNG!\nBạn đã nhận chức {target_job['label']}!{fee_msg}\n👉 Thực hiện thao tác kiếm tiền: {act_help}", threadId, type, data, userId)
        return
    if sub == "shop":
        lines = ["🏬 SIÊU THỊ CUỘC SỐNG 🏬", "━━━━━━━━━━━━━━", f"💰 Tiền mặt: {fmt_money(u['money'])}", "━━━━━━━━━━━━━━", "🍔 ĐỒ ĂN THỨC UỐNG"]
        for key, it in SHOP["food"].items(): lines.append(f"- {it['label']} (`{key}`): {fmt_money(it['price'])}\n └ {it['desc']}")
        lines.append("━━━━━━━━━━━━━━\n📱 ĐIỆN TỬ")
        for key, it in SHOP["electronics"].items(): lines.append(f"- {it['label']} (`{key}`): {fmt_money(it['price'])}\n └ {it['desc']}")
        lines.append("━━━━━━━━━━━━━━\n🧴 NHU CẦU HÀNG NGÀY")
        for key, it in SHOP["daily"].items(): lines.append(f"- {it['label']} (`{key}`): {fmt_money(it['price'])}\n └ {it['desc']}")
        lines.append(f"━━━━━━━━━━━━━━\n🛒 Mua hàng: `{prefix}life buy [mã]`")
        self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "buy":
        if not args:
            self.sendError(f"Vui lòng nhập mã sản phẩm. Gõ `{prefix}life shop` xem chi tiết.", threadId, type, data)
            return
        item_key = args[0].lower()
        if item_key in ("nha", "house") or item_key in ("car", "xe", "oto"):
            if len(args) < 2:
                cat_name = "nhà" if item_key in ("nha", "house") else "xe"
                self.sendError(f"Cú pháp: `{prefix}life buy {item_key} [mã {cat_name}]`. Gõ `{prefix}life nha list` hoặc `{prefix}life xe list` để xem mã.", threadId, type, data)
                return
            key = args[1].lower()
            catalog = HOUSES if item_key in ("nha", "house") else CARS
            owned_list_key = "houses" if item_key in ("nha", "house") else "cars"
            if key not in catalog or (owned_list_key == "houses" and key == "nhacui"):
                self.sendError("Mã không hợp lệ.", threadId, type, data)
                return
            price = catalog[key]["price"]
            if u["money"] < price:
                self.sendError(f"Không đủ tiền! Cần {fmt_money(price)}.", threadId, type, data)
                return
            u["money"] -= price
            u[owned_list_key].append(key)
            store["users"][uid] = u
            save_life(store)
            _life_success(self, f"🎉 Chúc mừng bạn đã sở hữu thành công: {catalog[key]['label']}!", threadId, type, data, userId)
            return
        found_item = None
        for cat in SHOP.values():
            if item_key in cat: found_item = cat[item_key]; break
        if not found_item:
            self.sendError("Sản phẩm không bán tại siêu thị.", threadId, type, data)
            return
        if u["money"] < found_item["price"]:
            self.sendError(f"Bạn không đủ tiền mặt! Cần {fmt_money(found_item['price'])}.", threadId, type, data)
            return
        u["money"] -= found_item["price"]
        u["bag"][item_key] = u["bag"].get(item_key, 0) + 1
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🎉 Mua thành công 1x {found_item['label']}!\n💰 Đã trừ ví: -{fmt_money(found_item['price'])}.", threadId, type, data, userId)
        return
    if sub == "an":
        if not args:
            self.sendError(f"Cú pháp: `{prefix}life an [mã đồ ăn]`.", threadId, type, data)
            return
        item_key = args[0].lower()
        if item_key not in SHOP.get("food", {}):
            self.sendError(f"'{item_key}' không phải đồ ăn/uống. Dùng `{prefix}life use [mã]` cho điện tử/đồ dùng cá nhân.", threadId, type, data)
            return
        if u["bag"].get(item_key, 0) < 1:
            self.sendError(f"Bạn không có món `{item_key}` trong túi đồ.", threadId, type, data)
            return
        u["bag"][item_key] -= 1
        if u["bag"][item_key] <= 0: del u["bag"][item_key]
        eff = CONSUMABLE_EFFECT.get(item_key, {"happiness": 5, "health": 5})
        u["happiness"] = min(100, max(0, u["happiness"] + eff["happiness"]))
        u["health"] = min(100, max(0, u["health"] + eff["health"]))
        hunger_reduced = min(u.get("hunger", 0), max(10, eff["happiness"] + eff["health"]))
        u["hunger"] = max(0, u.get("hunger", 0) - hunger_reduced)
        store["users"][uid] = u
        save_life(store)
        label = SHOP["food"].get(item_key, {}).get("label", item_key)
        _life_success(self,
            f"😋 Bạn đã dùng {label}.\n📊 Chỉ số tăng: Hạnh phúc (+{eff['happiness']}), Sức khỏe (+{eff['health']})!"
            + (f"\n🍽️ Độ đói: -{hunger_reduced} (còn {u['hunger']}/100)" if hunger_reduced else ""),
            threadId, type, data
        , userId)
        return
    if sub == "use":
        if not args:
            self.sendError(
                f"Cú pháp: `{prefix}life use [mã đồ]`. Dùng cho đồ điện tử & đồ dùng cá nhân "
                f"(đồ ăn dùng lệnh `{prefix}life an [mã]` riêng).",
                threadId, type, data
            )
            return
        item_key = args[0].lower()
        if item_key in SHOP.get("electronics", {}):
            if u["bag"].get(item_key, 0) < 1:
                self.sendError(f"Bạn chưa sở hữu {SHOP['electronics'][item_key]['label']}! Mua tại `{prefix}life shop`.", threadId, type, data)
                return
            now = int(time.time())
            remain = USE_COOLDOWN - (now - u.get("lastUse", 0))
            if remain > 0:
                self.sendWarning(f"Vừa giải trí xong, nghỉ thêm {remain}s nữa.", threadId, type, data)
                return
            eff = ELECTRONICS_EFFECT.get(item_key, {"happiness": 8, "desc": "sử dụng thiết bị giải trí"})
            u["happiness"] = min(100, u["happiness"] + eff["happiness"])
            u["lastUse"] = now
            store["users"][uid] = u
            save_life(store)
            label = SHOP["electronics"][item_key]["label"]
            _life_success(
                self,
                f"🎮 Bạn {eff['desc']} bằng {label} (đồ vẫn còn nguyên, dùng lại thoải mái).\n"
                f"😊 Hạnh phúc +{eff['happiness']} (còn {u['happiness']}/100)",
                threadId, type, data, userId
            )
            return
        if item_key in SHOP.get("daily", {}):
            if u["bag"].get(item_key, 0) < 1:
                self.sendError(f"Bạn không có `{item_key}` trong túi đồ. Mua tại `{prefix}life shop`.", threadId, type, data)
                return
            u["bag"][item_key] -= 1
            if u["bag"][item_key] <= 0:
                del u["bag"][item_key]
            eff = DAILY_EFFECT.get(item_key, {"happiness": 3, "desc": "sử dụng đồ dùng cá nhân"})
            u["happiness"] = min(100, u["happiness"] + eff.get("happiness", 0))
            looks_gain = eff.get("looks", 0)
            if looks_gain:
                u["looks"] = min(100, u.get("looks", 50) + looks_gain)
            store["users"][uid] = u
            save_life(store)
            label = SHOP["daily"][item_key]["label"]
            text = f"✨ Bạn {eff['desc']} bằng {label} (đã dùng hết, cần mua thêm nếu muốn dùng nữa).\n😊 Hạnh phúc +{eff.get('happiness', 0)}"
            if looks_gain:
                text += f" | 👗 Nhan sắc +{looks_gain}"
            _life_success(self, text, threadId, type, data, userId)
            return
        self.sendError(
            f"'{item_key}' không phải đồ điện tử/đồ dùng cá nhân. "
            f"Nếu đó là đồ ăn, dùng `{prefix}life an [mã]` thay vì use.",
            threadId, type, data
        )
        return
        return
    if sub == "bag":
        text = f"🎒 TÚI ĐỒ — {user_name}\n━━━━━━━━━━━━━━\n💰 Ví tiền: Tiền mặt {fmt_money(u['money'])} | ATM {fmt_money(u['atm'])}\n━━━━━━━━━━━━━━\n📦 Đồ đang có\n"
        has_items = False
        for k, q in u["bag"].items():
            lbl = "🪵 Củi thô" if k == "cui" else k
            for cat in SHOP.values():
                if k in cat: lbl = cat[k]["label"]; break
            text += f"- {lbl} x{q}\n"; has_items = True
        for h in u["houses"]: text += f"- {HOUSES[h]['label'] if h in HOUSES else h} x1\n"; has_items = True
        for c in u["cars"]: text += f"- {CARS[c]['label'] if c in CARS else c} x1\n"; has_items = True
        if not has_items: text += "- Hành trang trống không.\n"
        self.replyMessage(Message(text=text), data, threadId, type)
        return
    if sub in ("chuyenkhoan", "pay"):
        mentions = extractUids(data)
        amount = next((int(a) for a in args if a.isdigit()), None)
        if not mentions or amount is None:
            self.sendError(f"Cú pháp: `{prefix}life {sub} @tag [số tiền]`", threadId, type, data)
            return
        target_id = str(mentions[0])
        if u["money"] < amount:
            self.sendError("Tài khoản ví của bạn không đủ tiền.", threadId, type, data)
            return
        target_u = ensure_user(store["users"].get(target_id, {}))
        u["money"] -= amount
        target_u["money"] += amount
        store["users"][uid] = u
        store["users"][target_id] = target_u
        save_life(store)
        try: t_name = self.userName(target_id)
        except: t_name = "Người nhận"
        _life_success(self, f"🏧 Bạn đã chuyển thành công {fmt_money(amount)} cho {t_name}.", threadId, type, data, userId)
        return
    if sub == "bank":
        action = args[0].lower() if args else ""
        if action in ("nap", "naptien", "gui"):
            if len(args) < 2 or not args[1].isdigit():
                self.sendError(f"Cú pháp: `{prefix}life bank nap [số tiền]`", threadId, type, data)
                return
            amount = int(args[1])
            if u["money"] < amount:
                self.sendError("Tiền mặt không đủ để nạp vào ATM.", threadId, type, data)
                return
            u["money"] -= amount
            u["atm"] += amount
            store["users"][uid] = u
            save_life(store)
            _life_success(self, f"🏦 Đã nạp {fmt_money(amount)} vào tài khoản ATM.\n💰 Tiền mặt: {fmt_money(u['money'])} | 🏧 ATM: {fmt_money(u['atm'])}", threadId, type, data, userId)
            return
        if action in ("rut", "ruttien"):
            if len(args) < 2 or not args[1].isdigit():
                self.sendError(f"Cú pháp: `{prefix}life bank rut [số tiền]`", threadId, type, data)
                return
            amount = int(args[1])
            if u["atm"] < amount:
                self.sendError("Số dư ATM không đủ để rút.", threadId, type, data)
                return
            u["atm"] -= amount
            u["money"] += amount
            store["users"][uid] = u
            save_life(store)
            _life_success(self, f"🏧 Đã rút {fmt_money(amount)} từ ATM về tiền mặt.\n💰 Tiền mặt: {fmt_money(u['money'])} | 🏧 ATM: {fmt_money(u['atm'])}", threadId, type, data, userId)
            return
        text = (
            f"🏦 TÀI KHOẢN NGÂN HÀNG\n━━━━━━━━━━━━━━\n"
            f"💰 Tiền mặt: {fmt_money(u['money'])}\n🏧 Số dư ATM: {fmt_money(u['atm'])}\n"
            f"━━━━━━━━━━━━━━\n"
            f"👉 `{prefix}life bank nap [số tiền]` - Gửi tiền mặt vào ATM\n"
            f"👉 `{prefix}life bank rut [số tiền]` - Rút tiền ATM ra tiền mặt"
        )
        self.replyMessageStyle(text, data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "xin":
        if u["job"]:
            self.sendError("Bạn đang có việc làm, đâu cần đi xin tiền! Dùng .life work để kiếm tiền đàng hoàng.", threadId, type, data)
            return
        now = int(time.time())
        remain = WORK_COOLDOWN - (now - u["lastXin"])
        if remain > 0:
            self.sendWarning(f"Vừa mới đi xin xong, nghỉ thêm {remain}s nữa.", threadId, type, data)
            return
        amount = random.randint(1_000, 15_000)
        lines_xin = [
            "🥺 Bạn ngồi ở vỉa hè chìa tay xin qua đường giúp đỡ...",
            "🙏 Bạn lang thang trước cổng chợ xin từng đồng lẻ...",
            "😔 Bạn đứng ở ngã tư đèn đỏ xin tiền người đi đường...",
        ]
        u["money"] += amount
        u["happiness"] = max(0, u["happiness"] - random.randint(1, 4))
        u["lastXin"] = now
        store["users"][uid] = u
        save_life(store)
        _life_success(self,
            f"{random.choice(lines_xin)}\n💰 Xin được: +{fmt_money(amount)}\n"
            f"😢 Hạnh phúc: {u['happiness']}/100 (Tủi thân vì phải đi xin ăn)",
            threadId, type, data
        , userId)
        return
    if sub == "nha":
        if not args:
            lines = ["🏡 BẤT ĐỘNG SẢN CỦA BẠN", "━━━━━━━━━━━━━━"]
            if u["houses"]:
                for h in u["houses"]:
                    lines.append(f"- {HOUSES[h]['label'] if h in HOUSES else h}")
            else:
                lines.append("(Bạn chưa sở hữu bất động sản nào)")
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"👉 Gõ `{prefix}life nha list` để xem danh mục mua thêm.")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if args[0].lower() in ("list", "xem", "shop", "catalog"):
            lines = ["🏡 DANH SÁCH BẤT ĐỘNG SẢN", "━━━━━━━━━━━━━━"]
            for k, v in HOUSES.items():
                if v['price'] > 0: lines.append(f"- {v['label']} (`{k}`): {fmt_money(v['price'])}")
            lines.append(f"━━━━━━━━━━━━━━\n👉 Lệnh mua: `{prefix}life nha [mã nhà]` hoặc `{prefix}life buy nha [mã nhà]`")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        house_key = args[0].lower()
        if house_key not in HOUSES or house_key == "nhacui":
            self.sendError("Mã bất động sản không hợp lệ.", threadId, type, data)
            return
        price = HOUSES[house_key]["price"]
        if u["money"] < price:
            self.sendError("Tiền mặt của bạn không đủ mua ngôi nhà này.", threadId, type, data)
            return
        u["money"] -= price
        u["houses"].append(house_key)
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🎉 Chúc mừng bạn đã sở hữu thành công: {HOUSES[house_key]['label']}!", threadId, type, data, userId)
        return
    if sub == "xe":
        if not args:
            lines = ["🚗 XE CỦA BẠN", "━━━━━━━━━━━━━━"]
            if u["cars"]:
                for c in u["cars"]:
                    lines.append(f"- {CARS[c]['label'] if c in CARS else c}")
            else:
                lines.append("(Bạn chưa sở hữu xe nào)")
            lines.append("━━━━━━━━━━━━━━")
            lines.append(f"👉 Gõ `{prefix}life xe list` để xem danh mục mua thêm.")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        if args[0].lower() in ("list", "xem", "shop", "catalog"):
            lines = ["🚗 SHOWROOM XE CỘ", "━━━━━━━━━━━━━━"]
            for k, v in CARS.items(): lines.append(f"- {v['label']} (`{k}`): {fmt_money(v['price'])}")
            lines.append(f"━━━━━━━━━━━━━━\n👉 Lệnh mua: `{prefix}life xe [mã xe]` hoặc `{prefix}life buy car [mã xe]`")
            self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        car_key = args[0].lower()
        if car_key not in CARS:
            self.sendError("Mã xe không đúng.", threadId, type, data)
            return
        price = CARS[car_key]["price"]
        if u["money"] < price:
            self.sendError("Bạn không đủ tiền mua chiếc xe này.", threadId, type, data)
            return
        u["money"] -= price
        u["cars"].append(car_key)
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🎉 Bạn đã mua thành công xe mới: {CARS[car_key]['label']}!", threadId, type, data, userId)
        return
    if sub == "tuoi":
        u["age"] += 1
        note = ""
        if 18 <= u["age"] <= 35:
            gain = random.randint(4, 8)
            u["strength"] = min(100, u["strength"] + gain)
            note = f"💪 Tuổi cường tráng! Sức mạnh +{gain}"
        else:
            u["strength"] = min(100, u["strength"] + random.randint(1, 3))
        if u["age"] > 60:
            loss = random.randint(2, 5)
            u["looks"] = max(0, u["looks"] - loss)
            note = (note + " | " if note else "") + f"📉 Tuổi cao, nhan sắc -{loss}"
        u["iq"] = min(100, u["iq"] + random.randint(1, 3))
        store["users"][uid] = u
        save_life(store)
        text = f"📅 THỜI GIAN TRÔI QUA\n━━━━━━━━━━━━━━\n🎂 {user_name} bước sang tuổi {u['age']}!\n━━━━━━━━━━━━━━\n📈 IQ +1~3" + (f"\n{note}" if note else "") + f"\n━━━━━━━━━━━━━━\n💡 `{prefix}life con` để xem con cái"
        self.replyMessage(Message(text=text), data, threadId, type)
        return
    if sub == "hoc":
        now = int(time.time())
        remain = HOC_COOLDOWN - (now - u["lastHoc"])
        if remain > 0:
            self.sendWarning(f"Bạn cần nghỉ thêm {remain}s nữa mới học tiếp được.", threadId, type, data)
            return
        gained = random.randint(2, 6)
        u["iq"] = min(100, u["iq"] + gained)
        u["lastHoc"] = now
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"📖 Bạn dành 3 phút ngồi học bài.\n🧠 IQ +{gained} (còn {u['iq']}/100)", threadId, type, data, userId)
        return
    if sub == "lamdep":
        now = int(time.time())
        remain = LAMDEP_COOLDOWN - (now - u["lastLamDep"])
        if remain > 0:
            self.sendWarning(f"Cần đợi thêm {remain}s nữa mới làm đẹp tiếp được.", threadId, type, data)
            return
        if u["money"] < LAMDEP_COST:
            self.sendError(f"Cần {fmt_money(LAMDEP_COST)} để đi làm đẹp.", threadId, type, data)
            return
        u["money"] -= LAMDEP_COST
        gained = random.randint(3, 8)
        u["looks"] = min(100, u["looks"] + gained)
        u["lastLamDep"] = now
        store["users"][uid] = u
        save_life(store)
        _life_success(self,
            f"💅 Bạn đi làm đẹp (spa/cắt tóc/skincare)...\n"
            f"👗 Nhan sắc +{gained} (còn {u['looks']}/100)\n💰 -{fmt_money(LAMDEP_COST)}",
            threadId, type, data
        , userId)
        return
    if sub == "addfr" or sub == "addfriend":
        mentions = extractUids(data)
        if not mentions:
            self.sendError("Hãy tag người bạn muốn kết giao hảo hữu.", threadId, type, data)
            return
        target_id = str(mentions[0])
        if target_id == uid:
            self.sendError("Không thể tự kết bạn với chính mình!", threadId, type, data)
            return
        target_u = ensure_user(store["users"].get(target_id, {}))
        try: my_name = self.userName(uid)
        except: my_name = "Ai đó"
        if my_name in target_u["friends"]:
            self.sendWarning("Hai bạn đã là bạn bè rồi!", threadId, type, data)
            return
        target_u.setdefault("friendRequests", [])
        if uid in target_u["friendRequests"]:
            self.sendWarning("Bạn đã gửi lời mời kết bạn rồi, chờ họ chấp nhận nhé.", threadId, type, data)
            return
        target_u["friendRequests"].append(uid)
        store["users"][target_id] = target_u
        save_life(store)
        _life_success(self, f"📨 Đã gửi lời mời kết bạn! Họ dùng `{prefix}life fr list` rồi `{prefix}life apc` để chấp nhận.", threadId, type, data, userId)
        return
    if sub == "fr" and len(args) > 1 and args[1].lower() == "list":
        reqs = u.get("friendRequests", [])
        if not reqs:
            self.replyMessageStyle("📭 Bạn không có lời mời kết bạn nào đang chờ.", data, threadId, type, color="yl", title="WARNING", userId=userId)
            return
        lines = ["📨 LỜI MỜI KẾT BẠN", "━━━━━━━━━━━━━━"]
        for i, rid in enumerate(reqs, 1):
            try: rname = self.userName(rid)
            except: rname = rid
            lines.append(f"{i}. {rname}")
        lines.append("━━━━━━━━━━━━━━")
        lines.append(f"👉 `{prefix}life apc 1,2,3` hoặc `{prefix}life apc all`")
        self.replyMessageStyle("\n".join(lines), data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    if sub == "apc":
        reqs = u.get("friendRequests", [])
        if not reqs:
            self.sendWarning("Bạn không có lời mời kết bạn nào đang chờ.", threadId, type, data)
            return
        if len(args) < 2:
            self.sendError(f"Cú pháp: `{prefix}life apc 1,2,3` hoặc `{prefix}life apc all`", threadId, type, data)
            return
        if args[1].lower() == "all":
            picked = list(reqs)
        else:
            idxs = [p.strip() for p in args[1].split(",") if p.strip().isdigit()]
            picked = []
            for s in idxs:
                i = int(s) - 1
                if 0 <= i < len(reqs):
                    picked.append(reqs[i])
        if not picked:
            self.sendError("Số thứ tự không hợp lệ.", threadId, type, data)
            return
        try: my_name = self.userName(uid)
        except: my_name = "Ai đó"
        accepted_names = []
        for rid in picked:
            r_u = ensure_user(store["users"].get(rid, {}))
            try: rname = self.userName(rid)
            except: rname = rid
            if my_name not in r_u["friends"]:
                r_u["friends"].append(my_name)
            if rname not in u["friends"]:
                u["friends"].append(rname)
            store["users"][rid] = r_u
            accepted_names.append(rname)
            u["friendRequests"].remove(rid)
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"🤝 Đã kết bạn với: {', '.join(accepted_names)}!", threadId, type, data, userId)
        return
    if sub == "friends":
        if not u["friends"]: _life_success(self, "Bạn hiện tại chưa có bạn bè.", threadId, type, data, userId)
        else: _life_success(self, "👥 Danh sách bạn bè: " + ", ".join(u["friends"]), threadId, type, data, userId)
        return
    if sub == "love":
        mentions = extractUids(data)
        if not mentions:
            self.sendError(f"Cú pháp tỏ tình: `{prefix}life love @tag`", threadId, type, data)
            return
        try: l_name = self.userName(str(mentions[0]))
        except: l_name = "Người yêu"
        u["lover"] = l_name
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"💓 Bạn đã dũng cảm tỏ tình và được {l_name} chấp nhận!", threadId, type, data, userId)
        return
    if sub == "marry":
        if not u["lover"]:
            self.sendError("Bạn phải có người yêu (dùng lệnh love) trước khi kết hôn!", threadId, type, data)
            return
        u["married"] = u["lover"]
        store["users"][uid] = u
        save_life(store)
        _life_success(self, f"💍 Đám cưới diễn ra rực rỡ! Bạn đã chính thức kết hôn với {u['married']}!", threadId, type, data, userId)
        return
    if sub == "con":
        if args and args[0] in ("sinh", "nuoi"):
            u["children"] += 1
            store["users"][uid] = u
            save_life(store)
            _life_success(self, "👶 Gia đình chào đón thêm một thiên thần nhỏ mới chào đời!", threadId, type, data, userId)
            return
        _life_success(self, f"👶 Hiện tại bạn đang có: {u['children']} người con. (Gõ `{prefix}life con sinh` để sinh em bé)", threadId, type, data, userId)
        return
    self.sendError(f"Lệnh không hợp lệ. Hãy gõ `{prefix}life` để xem hướng dẫn.", threadId, type, data)
def lifeHelp(self, message, data, userId, threadId, type, prefix, cat=""):
    if cat == "job":
        text = (
            "💼 NGHỀ NGHIỆP 💼\n"
            "━━━━━━━━━━━━━━\n"
            f"• {prefix}life job — Xem danh sách nghề + thao tác kiếm tiền riêng từng nghề\n"
            f"• {prefix}life job [mã nghề] — Ứng tuyển/đổi sang nghề đó\n"
            f"• {prefix}life job info [mã nghề] — Xem chi tiết lương & lời thoại của 1 nghề\n"
            f"• {prefix}life info job [mã nghề] — (tương tự lệnh trên)\n"
            "━━━━━━━━━━━━━━\n"
            "⚡ Sau khi có nghề, tự gõ đúng mã thao tác của nghề đó để kiếm tiền\n"
            f"   Xem đúng mã thao tác trong {prefix}life job hoặc {prefix}life job info [mã]\n"
            "━━━━━━━━━━━━━━\n"
            f"👉 Gõ {prefix}life help để về menu chính."
        )
        self.replyMessageStyle(text, data, threadId, type, color="yl", title="WARNING", userId=userId)
        return
    text = (
        "🌱 LIFE - CUỘC SỐNG MỚI 🌱\n"
        "━━━━━━━━━━━━━━\n"
        f"• {prefix}life start [boy/girl] [tuổi] — Khởi tạo nhân vật\n"
        f"• {prefix}life info — Xem thông tin cá nhân, chỉ số, gia đình và tài sản\n"
        "━━━━━━━━━━━━━━\n"
        "💼 NGHỀ NGHIỆP\n"
        f"• {prefix}life help job — Xem menu nghề nghiệp đầy đủ (thao tác riêng từng nghề)\n"
        "━━━━━━━━━━━━━━\n"
        "🏬 MUA SẮM & TÀI SẢN\n"
        f"• {prefix}life shop / {prefix}life buy [mã] — Siêu thị hàng hóa\n"
        f"• {prefix}life an [mã] — Ăn/uống (đồ ăn)\n"
        f"• {prefix}life use [mã] — Dùng đồ điện tử (không hết đồ) / đồ dùng cá nhân (dùng hết)\n"
        f"• {prefix}life bag — Mở hành trang\n"
        f"• {prefix}life nha / {prefix}life buy nha [mã] — Xem/mua nhà\n"
        f"• {prefix}life xe / {prefix}life buy car [mã] — Xem/mua xe\n"
        f"• {prefix}life chatcay / {prefix}life xaynha — Chặt củi rừng / Xây dựng nhà gỗ\n"
        "━━━━━━━━━━━━━━\n"
        "🏦 NGÂN HÀNG\n"
        f"• {prefix}life bank / {prefix}life bank nap|rut [tiền] — Tài khoản ATM\n"
        f"• {prefix}life pay @tag [tiền] — Chuyển tiền cho người khác\n"
        f"• {prefix}life xin — Xin tiền qua đường (chỉ khi thất nghiệp)\n"
        "━━━━━━━━━━━━━━\n"
        "💄 LÀM ĐẸP & HỌC TẬP\n"
        f"• {prefix}life hoc — Học bài tăng IQ (chờ 3 phút)\n"
        f"• {prefix}life lamdep — Làm đẹp ({fmt_money(LAMDEP_COST)}, chờ 3 phút)\n"
        "━━━━━━━━━━━━━━\n"
        "👨‍👩‍👧 GIA ĐÌNH & BẠN BÈ\n"
        f"• {prefix}life tuoi / {prefix}life con sinh — Tăng tuổi đời / Sinh thêm con cái\n"
        f"• {prefix}life addfr @tag / {prefix}life fr list / {prefix}life apc 1,2 hoặc all — Kết bạn\n"
        f"• {prefix}life love @tag / {prefix}life marry — Tỏ tình / Làm đám cưới\n"
        "━━━━━━━━━━━━━━\n"
        "🏡 VIỆC NHÀ (miễn phí, hồi hạnh phúc)\n"
        f"└ {prefix}life naucom, {prefix}life launha, {prefix}life ruabath, {prefix}life giatdo,\n"
        f"  {prefix}life donvuon, {prefix}life choga, {prefix}life suanha\n"
        "━━━━━━━━━━━━━━\n"
        "Bản quyền của:\n"
        "Cảm hứng từ thọ\n"
        "Anhyeuem\n"
        "Daika Tdai!"
        "qbao\n"
    )
    self.replyMessageStyle(text, data, threadId, type, color="yl", title="WARNING", userId=userId)
dependencies = {
    "name": "life",
    "permission": USER_PERMISSION,
    "cooldown": 0,
    "description": "Mô phỏng cuộc sống RPG hoàn chỉnh - Tra cứu chi tiết mọi công việc",
    "alias": [],
    "main": lifeCommand,
}