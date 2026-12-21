import os
def getDir() -> None:
    dirs = (
        "data/assets",
        "data/assets/cache/image",
        "data/assets/cache/video",
        "data/assets/cache/gif",
        "data/config/bot",
        "data/config/chat_count",
        "data/config/command",
    )
    for path in dirs:
        os.makedirs(path, exist_ok=True)
getDir()
