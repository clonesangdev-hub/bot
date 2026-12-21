import threading
import time
import asyncio
import os
import uuid
import re
from src.services.browserAPI.audiomackApi import *
from src.services.pillow.soundcloudCard import draw_audiomack_card, draw_audiomack_gif
from src.services.pillow.soundcloudListCard import draw_audiomack_list
from app.module.utils import MediaCache
from app.core.index import *
Platf = "audiomack"
Timeout = 120
MUSIC_CAPTIONS = [
    "Âm nhạc là ngôn ngữ mà linh hồn dùng để nói chuyện với trái tim. 🎵",
    "Mỗi bài hát là một cuốn nhật ký không cần chữ viết. 🎶",
    "Có những điều không thể nói bằng lời, nhưng âm nhạc thì có thể. 🎼",
    "Âm nhạc chữa lành những vết thương mà lời nói không chạm tới được. 🎸",
    "Cuộc đời không có nhạc nền sẽ chỉ là một bộ phim câm. 🎹",
    "Hãy để âm thanh dẫn đường khi con tim lạc lối. 🎷",
    "Một giai điệu đúng lúc có thể thay đổi cả một ngày dài. 🎺",
    "Âm nhạc là khi ngôn ngữ kết thúc, cảm xúc bắt đầu. 🎻",
]
_caption_index = 0
def _next_caption():
    global _caption_index
    cap = MUSIC_CAPTIONS[_caption_index % len(MUSIC_CAPTIONS)]
    _caption_index += 1
    return cap
def _fmt(t):
    t = int(t or 0)
    if t > 24 * 3600:
        t //= 1000
    h, t = divmod(t, 3600)
    m, s = divmod(t, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"
def HandleAudiomackSend(self, Data, Song, ThreadId, ThreadType, UserId=None, LoadingMsgId=None, LoadingCliMsgId=None):
    if not hasattr(self, "MediaCache"):
        self.MediaCache = MediaCache()
    Sid = Song.get("id") or str(int(time.time() * 1000))
    Cache = self.MediaCache.get(Platf, Sid)
    def _delete_loading():
        if LoadingMsgId and LoadingCliMsgId:
            try:
                self.deleteMessage(LoadingMsgId, self.uid, LoadingCliMsgId, ThreadId)
            except Exception:
                pass
    def _send_card_caption_and_voice(file_url):
        card_path = None
        gif_path  = None
        image_url = None
        send_success = False
        song_info = {
            "cover":    Song.get("cover") or Song.get("image") or Song.get("thumb") or "",
            "title":    Song.get("title",  "Unknown"),
            "artist":   Song.get("artist", "Unknown"),
            "duration": Song.get("duration", 0),
        }
        try:
            os.makedirs("data/assets/cache/cards", exist_ok=True)
            u_id = uuid.uuid4().hex
            gif_path = f"data/assets/cache/cards/{u_id}.gif"
            card_path = f"data/assets/cache/cards/{u_id}.jpg"
            img_w, img_h = 960, 340
            try:
                draw_audiomack_gif(song_info, gif_path, frames_count=16, fps=12)
                try:
                    from PIL import Image as _PILImg
                    with _PILImg.open(gif_path) as _im:
                        img_w, img_h = _im.size
                except Exception:
                    pass
                image_res = self._uploadImage(gif_path, ThreadId, ThreadType)
                if isinstance(image_res, dict):
                    image_url = image_res.get("normalUrl") or image_res.get("hdUrl")
                elif isinstance(image_res, str) and image_res.startswith("http"):
                    image_url = image_res
            except Exception as e_gif:
                print(f"[AMCard] GIF render/upload fallback: {e_gif}")
            if not image_url:
                draw_audiomack_card(song_info, card_path)
                try:
                    from PIL import Image as _PILImg
                    with _PILImg.open(card_path) as _im:
                        img_w, img_h = _im.size
                except Exception:
                    img_w, img_h = 1280, 440
                image_res = self._uploadImage(card_path, ThreadId, ThreadType)
                if isinstance(image_res, dict):
                    image_url = image_res.get("normalUrl") or image_res.get("hdUrl")
                elif isinstance(image_res, str) and image_res.startswith("http"):
                    image_url = image_res
        except Exception as e:
            print(f"[AMCard] draw/upload error: {e}")
        _delete_loading()
        caption_line = _next_caption()
        if image_url:
            try:
                name         = self.userName(UserId) or str(UserId)
                mention_text = f"@{name}"
                caption      = f"🎵 {mention_text} {caption_line}"
                self.sendRemoteImage(
                    image_url,
                    ThreadId,
                    ThreadType,
                    width=img_w,
                    height=img_h,
                    message=Message(
                        text=caption,
                        mention=Mention(UserId, length=len(mention_text), offset=3)
                    )
                )
                send_success = True
            except Exception as e:
                print(f"[AMCard] sendRemoteImage error: {e}")
        if not send_success:
            self.sendMentionStyle(caption_line, UserId, ThreadId, ThreadType)
        self.sendRemoteVoice(file_url, ThreadId, ThreadType)
        if send_success:
            for p in (gif_path, card_path):
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass
    if Cache:
        FileUrl = Cache.get("fileUrl")
        if FileUrl and self.MediaCache.isAlive(FileUrl):
            try:
                self.sendReaction(Data, "", ThreadId, ThreadType, -1)
                _send_card_caption_and_voice(FileUrl)
                self.sendReaction(Data, "/-ok", ThreadId, ThreadType, 100000000)
                return
            except Exception:
                self.MediaCache.remove(Platf, Sid)
    Path = download(Song)
    if not Path:
        _delete_loading()
        self.sendMentionStyle("Failed download", UserId, ThreadId, ThreadType)
        return
    try:
        Upload = asyncio.run(self._uploadAttachmentAsync(Path, ThreadId, ThreadType))
        FileUrl = Upload.get("fileUrl") if isinstance(Upload, dict) else None
        if FileUrl:
            self.sendReaction(Data, "", ThreadId, ThreadType, -1)
            _send_card_caption_and_voice(FileUrl)
            self.sendReaction(Data, "/-ok", ThreadId, ThreadType, 100000000)
            self.MediaCache.set(
                Platf,
                Sid,
                {"title": Song.get("title"), "artist": Song.get("artist")},
                FileUrl,
            )
        else:
            _delete_loading()
            self.sendMentionStyle("Lỗi tải lên bài hát", UserId, ThreadId, ThreadType)
    finally:
        if Path and os.path.exists(Path):
            try:
                os.remove(Path)
            except Exception:
                pass
def FormatAudiomackList(self, Songs):
    Lines = ["Chọn số để phát bài:\n"]
    for i, s in enumerate(Songs, 1):
        Lines.append(
            f"{i}. {s.get('title','Unknown')} - {s.get('artist','Unknown')}"
        )
    Lines.append("\n0. Huỷ")
    return "\n".join(Lines)
def StartAudiomackCooldown(self, MsgObj, ThreadId, ThreadType):
    if not hasattr(self, "_audiomackCooldown"):
        self._audiomackCooldown = {}
    key = getattr(MsgObj, "msgId", None)
    if not key:
        return
    self._audiomackCooldown[key] = True
    msg = MessageObject(
        msgId=MsgObj.msgId,
        cliMsgId=MsgObj.clientId,
        msgType="webchat",
    )
    def Loop():
        for i in range(Timeout, 0, -1):
            if not self._audiomackCooldown.get(key):
                break
            self.sendMultiReaction(msg, "🕑", ThreadId, ThreadType, 102229, numreact=i)
            time.sleep(1)
            self.sendMultiReaction(msg, "", ThreadId, ThreadType, -1, numreact=i)
        self._audiomackCooldown.pop(key, None)
    threading.Thread(target=Loop, daemon=True).start()
def AudiomackCommand(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    if not hasattr(self, "audiomackStates"):
        self.audiomackStates = {}
    text = MessageObj.text if isinstance(MessageObj, Message) else str(MessageObj)
    Parts = text.strip().split()
    if len(Parts) < 2:
        return self.sendMentionStyle(
            f"📍 Vui lòng nhập từ khoá bài hát muốn tìm trên Audiomack.",
            UserId,
            ThreadId,
            ThreadType,
        )
    Arg = " ".join(Parts[1:])
    State = self.audiomackStates.get(UserId)
    if Arg.isdigit() and State:
        if time.time() - State["time"] > Timeout:
            self.audiomackStates.pop(UserId, None)
            return self.sendMentionStyle("Hết thời gian chọn bài", UserId, ThreadId, ThreadType)
        Num = int(Arg)
        if Num == 0:
            self.audiomackStates.pop(UserId, None)
            return
        Songs = State["songs"]
        if Num < 1 or Num > len(Songs):
            return
        key = State.get("msgId")
        if hasattr(self, "_audiomackCooldown") and key:
            self._audiomackCooldown[key] = False
        Song = Songs[Num - 1]
        self.audiomackStates.pop(UserId, None)
        LoadingMsg = self.sendMentionStyle(
            "⏳ Đợi mình tải nhạc chút nhé...",
            UserId, ThreadId, ThreadType,
        )
        LoadingMsgId = getattr(LoadingMsg, "msgId", None)
        LoadingCliId = getattr(LoadingMsg, "clientId", None)
        self.sendReaction(Data, "🕑", ThreadId, ThreadType, 1000000023)
        threading.Thread(
            target=lambda: HandleAudiomackSend(
                self, Data, Song, ThreadId, ThreadType,
                UserId=UserId,
                LoadingMsgId=LoadingMsgId,
                LoadingCliMsgId=LoadingCliId,
            ),
            daemon=True,
        ).start()
        return
    Songs = search_song(Arg)
    if not Songs:
        return self.sendMentionStyle("Không tìm thấy kết quả", UserId, ThreadId, ThreadType)
    Songs = Songs[:10]
    list_path = None
    list_url  = None
    send_list_ok = False
    try:
        os.makedirs("data/assets/cache/cards", exist_ok=True)
        list_path = f"data/assets/cache/cards/{uuid.uuid4().hex}.jpg"
        draw_audiomack_list(Songs, list_path, keyword=Arg)
        list_w, list_h = 1600, 820
        try:
            from PIL import Image as _PILImg
            with _PILImg.open(list_path) as _im:
                list_w, list_h = _im.size
        except Exception:
            pass
        image_res = self._uploadImage(list_path, ThreadId, ThreadType)
        if isinstance(image_res, dict):
            list_url = image_res.get("normalUrl") or image_res.get("hdUrl")
        elif isinstance(image_res, str) and image_res.startswith("http"):
            list_url = image_res
    except Exception as e:
        print(f"[AudiomackList] canvas error: {e}")
    if list_url:
        try:
            name         = self.userName(UserId) or str(UserId)
            mention_text = f"@{name}"
            caption      = f"🎵 {mention_text} Chọn số để phát • reply 0 để huỷ"
            Msg = self.sendRemoteImage(
                list_url,
                ThreadId,
                ThreadType,
                width=list_w,
                height=list_h,
                message=Message(
                    text=caption,
                    mention=Mention(UserId, length=len(mention_text), offset=3)
                )
            )
            send_list_ok = True
        except Exception as e:
            print(f"[AudiomackList] sendRemoteImage error: {e}")
            list_url = None
    if not list_url:
        Msg = self.sendMentionStyle(
            FormatAudiomackList(self, Songs),
            UserId,
            ThreadId,
            ThreadType,
        )
    if send_list_ok and list_path and os.path.exists(list_path):
        try:
            os.remove(list_path)
        except Exception:
            pass
    self.audiomackStates[UserId] = {
        "songs": Songs,
        "time": time.time(),
        "msgId": getattr(Msg, "msgId", None),
        "cliMsgId": getattr(Msg, "clientId", None),
        "threadId": ThreadId,
        "typeGr": ThreadType,
    }
    StartAudiomackCooldown(self, Msg, ThreadId, ThreadType)
def InitTimeoutAudiomack(self, Interval=1):
    def Loop():
        while True:
            Now = time.time()
            for Uid, State in list(getattr(self, "audiomackStates", {}).items()):
                if Now - State["time"] > Timeout:
                    self.audiomackStates.pop(Uid, None)
                    try:
                        self.deleteMessage(
                            State["msgId"],
                            self.uid,
                            State["cliMsgId"],
                            State["threadId"],
                        )
                    except Exception:
                        pass
                    self.sendMentionStyle(
                        "Hết thời gian chọn bài, vui lòng tìm kiếm lại",
                        Uid,
                        State["threadId"],
                        State["typeGr"],
                    )
            time.sleep(Interval)
    threading.Thread(target=Loop, daemon=True).start()
def AudiomackReply(self, MessageObj, Data, UserId, ThreadId, ThreadType):
    if not hasattr(self, "audiomackStates"):
        self.audiomackStates = {}
    State = self.audiomackStates.get(UserId)
    if not State:
        return
    Msg = MessageObj.text if isinstance(MessageObj, Message) else str(MessageObj)
    Msg = Msg.strip()
    if not Msg.isdigit():
        return
    MsgId = State.get("msgId")
    CliMsgId = State.get("cliMsgId")
    NumMessage = Message(text=f"{self.prefix}audiomack {Msg}")
    AudiomackCommand(self, NumMessage, Data, UserId, ThreadId, ThreadType)
    if MsgId and CliMsgId:
        try:
            self.deleteMessage(MsgId, self.uid, CliMsgId, ThreadId)
        except Exception:
            pass
dependencies = {
    "name": "audiomack",
    "permission": 0,
    "cooldown": 5,
    "description": "Songs on Audiomack",
    "main": AudiomackCommand,
}