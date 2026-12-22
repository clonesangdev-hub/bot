import os


def getDir() -> None:
    dirs = (
        "data/assets",
        "data/assets/cache/image",
        "data/assets/cache/video",
        "data/assets/cache/gif",
        "data/assets/cache/web_bg",
        "data/assets/cache/menu_bg",
        "data/assets/cache/event_bg",
        "data/assets/cache/check_bg",
        "data/assets/cache/giaykhen_bg",
        "data/assets/pstk_lists",
        "data/config/bot",
        "data/config/chat_count",
        "data/config/command",
        "data/money",
        "data/taixiu",
        "data/poker",
        "data/players",
        "data/tutien",
        "data/yoyo",
        "data/cauca",
        "data/stock",
        "data/zacl/players",
        "data/weather",
        "data/share",
        "data/agent",
        "data/groupcheck/tmp",
        "modules/cache",
        "modules/cache/nongtr",
        "assets_cache",
        "assets/log",
        "src/command/chat_bot/cache",
    )
    for path in dirs:
        os.makedirs(path, exist_ok=True)


getDir()
