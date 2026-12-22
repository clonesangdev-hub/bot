import random
import signal
import traceback
import websocket
import struct
import threading
import time
import requests, json
from ..util import utilzone
from ..models import *
from ..util.pack import *
from . import appstate
from ..util.logging import Logging
from urllib.parse import urlencode, urlparse
from concurrent.futures import ThreadPoolExecutor, Future
import os, math
from ..methods.util import utilsApi
from ..methods.upload import AttachmentsAPi
from ..methods.fetch import FetchAPi
from ..methods.get import GetAPi
from ..methods.account import AccAPi
from ..methods.threadgroup import GroupAPi
from ..methods.user import ActionAPi
from ..methods.send import SendAPi
import asyncio
import aiohttp
import re
import queue
import aiofiles
import time
_LOW_MEM = bool(os.environ.get("RENDER") or os.environ.get("LOW_MEM_MODE") == "1")
pool = ThreadPoolExecutor(max_workers=max(2, int(os.environ.get("BOT_POOL_WORKERS", "8" if _LOW_MEM else "12"))))
logger = Logging(theme="catppuccin-mocha", log_text_color="black")
ApisMethod = (AttachmentsAPi, utilsApi,
               FetchAPi, GetAPi, AccAPi, GroupAPi,
                 ActionAPi, SendAPi)

class ZaloAPI(*ApisMethod):
    def __init__(self, phone, password, imei, session_cookies=None, user_agent=None, auto_login=True):
        self._state = appstate.State()
        self._condition = threading.Event()
        self._listening = False
        self._start_fix = False
        self.typeLogin = "PC"
        self.apiLogintype = 24
        self._upload_callbacks = {}
        self._upload_callbacks_async = {}
        self._ping_failures = 0
        self._last_ws_open = 0.0
        self._last_rx_ts = 0.0
        self.ping_interval = None
        self.bools = ThreadPoolExecutor(max_workers=max(2, int(os.environ.get("BOT_MSG_WORKERS", "10" if _LOW_MEM else "12"))))
        self._cmd_pool = ThreadPoolExecutor(max_workers=max(4, int(os.environ.get("BOT_CMD_WORKERS", "8"))))
        if auto_login:
            if (
                not session_cookies
                or not self.setSession(session_cookies)
                or not self.isLoggedIn()
            ):
                self.login(phone, password, imei, user_agent)
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
\
       
    @property
    def _session(self):
        return self._state._session
    @property
    def _cookies(self):
        return self._state.get_cookies()
    @property
    def _headers(self):
        return self._state._headers
\
\
       
    def uid(self):
        return self.uid
    def setTyping(self, threadId, type):
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "imei": self._imei
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-chat1-wpa.chat.zalo.me/api/message/typing"
            payload["params"]["toid"] = str(threadId)
            payload["params"]["destType"] = 3
        elif type == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/typing"
            payload["params"]["grid"] = str(threadId)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            results = self._decode(results)
            return True
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def markAsDelivered(
        self,
        msgId,
        cliMsgId,
        senderId,
        threadId,
        type,
        seen=0,
        method="webchat"
    ):
        destination_id = "0" if type == ThreadType.USER else threadId
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        }
        payload = {
            "params": {
                "msgInfos": {
                    "seen": 0,
                    "data": [{
                        "cmi": str(cliMsgId),
                        "gmi": str(msgId),
                        "si": str(senderId),
                        "di": str(destination_id),
                        "mt": method,
                        "st": 3,
                        "at": 0,
                        "ts": str(utilzone.now())
                    }]
                }
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-chat3-wpa.chat.zalo.me/api/message/deliveredv2"
            payload["params"]["msgInfos"]["data"][0]["cmd"] = 501
        else:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/deliveredv2"
            payload["params"]["msgInfos"]["data"][0]["cmd"] = 521
            payload["params"]["msgInfos"]["grid"] = str(destination_id)
            payload["params"]["imei"] = self._imei
        payload["params"]["msgInfos"] = json.dumps(payload["params"]["msgInfos"])
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            self.onMessageDelivered(msgId, threadId, type, utilzone.now())
            return True
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
    def markAsRead(
        self,
        msgId,
        cliMsgId,
        senderId,
        threadId,
        type,
        method="webchat"
    ):
        destination_id = "0" if type == ThreadType.USER else threadId
        params = {
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype,
            "nretry": 0
        }
        payload = {
            "params": {
                "msgInfos": {
                    "data": [{
                        "cmi": str(cliMsgId),
                        "gmi": str(msgId),
                        "si": str(senderId),
                        "di": str(destination_id),
                        "mt": method,
                        "st": 3,
                        "ts": str(utilzone.now())
                    }]
                },
                "imei": self._imei
            }
        }
        if type == ThreadType.USER:
            url = "https://tt-chat1-wpa.chat.zalo.me/api/message/seenv2"
            payload["params"]["msgInfos"]["data"][0]["at"] = 7
            payload["params"]["msgInfos"]["data"][0]["cmd"] = 501
            payload["params"]["senderId"] = str(destination_id)
        elif type == ThreadType.GROUP:
            url = "https://tt-group-wpa.chat.zalo.me/api/group/seenv2"
            payload["params"]["msgInfos"]["data"][0]["at"] = 0
            payload["params"]["msgInfos"]["data"][0]["cmd"] = 511
            payload["params"]["grid"] = str(destination_id)
        else:
            raise ZaloUserError("Thread type is invalid")
        payload["params"]["msgInfos"] = json.dumps(payload["params"]["msgInfos"])
        payload["params"] = self._encode(payload["params"])
        response = self._post(url, params=params, data=payload)
        data = response.json()
        results = data.get("data") if data.get("error_code") == 0 else None
        if results:
            self.onMarkedSeen(msgId, threadId, type, utilzone.now())
            return True
        error_code = data.get("error_code")
        error_message = data.get("error_message") or data.get("data")
        raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
\
\
       
    def isLoggedIn(self):
        return self._state.is_logged_in()
    def getSession(self):
        return self._state.get_cookies()
    def setSession(self, session_cookies):
        try:
            if not isinstance(session_cookies, dict):
                return False
            self._state.set_cookies(session_cookies)
            self.uid = self._state.user_id
        except Exception as e:
            print("Failed loading session")
            return False
        return True
    def getSecretKey(self):
        return self._state.get_secret_key()
    def setSecretKey(self, secret_key):
        try:
            self._state.set_secret_key(secret_key)
            return True
        except:
            return False
    def login(self, phone, password, imei, user_agent=None):
        if not (phone and password):
            raise ZaloUserError("Phone and password not set")
        self.onLoggingIn()
        self._state.login(
            phone,
            password,
            imei,
            user_agent=user_agent
        )
        try:
            self._imei = self._state.user_imei
            self.uid = self.fetchAccountInfo().profile.get("userId", self._state.user_id)
        except:
            self._imei = None
            self.uid = self._state.user_id
        self.onLoggedIn(self._state._config.get("phone_number"))
\
\
       
\
\
       
    def stop_listening(self):
        self._should_reconnect = False
        if hasattr(self, "ping_interval") and self.ping_interval:
            try:
                self.ping_interval.cancel()
            except Exception:
                pass
            self.ping_interval = None
            logger.info("WebSocket ping scheduler has been canceled.")
        if hasattr(self, "ws") and self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
            try:
                self.bools.shutdown(wait=False)
            except Exception:
                pass
            try:
                if getattr(self, "_cmd_pool", None):
                    self._cmd_pool.shutdown(wait=False)
            except Exception:
                pass
            logger.info("WebSocket connection has been closed manually.")
        else:
            logger.warning("WebSocket is not running or already closed.")
        self.listening = False
        return
    def _listen(self, thread=False, reconnect=5):
        self._condition.clear()
        params = {"zpw_ver": 647, "zpw_type": self.apiLogintype, "t": utilzone.now()}
        url = self._state._config["zpw_ws"][0] + "?" + urlencode(params)
        user_agent = self._state._headers.get("User-Agent") or utilzone.HEADERS["User-Agent"]
        raw_cookies = utilzone.dict_to_raw_cookies(self._state.get_cookies())
        if not raw_cookies:
            raise ZaloUserError("Unable to load cookies! Probably due to incorrect cookie format (cookies must be dict)")
        headers = {
            "Accept-Encoding": "gzip, deflate, br, zstd",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "no-cache",
            "Connection": "Upgrade",
            "Host": urlparse(url).netloc,
            "Origin": "https://chat.zalo.me",
            "Pragma": "no-cache",
            "Sec-WebSocket-Extensions": "permessage-deflate; client_max_window_bits",
            "Sec-WebSocket-Version": "13",
            "Upgrade": "websocket",
            "User-Agent": user_agent,
            "Cookie": raw_cookies,
        }
        def on_open(ws):
            self.listening = True
            self._should_reconnect = True
            self._ping_failures = 0
            now_ts = time.time()
            self._last_ws_open = now_ts
            self._last_rx_ts = now_ts
            self.onListening()
            if getattr(self, "ping_interval", None) is None:
                self.ws_ping_scheduler()
        def on_close(ws, status_code, msg):
            logger.info(f"WebSocket connection closed: {status_code} - {msg}")
            self.listening = False
            if getattr(self, "ping_interval", None):
                try:
                    self.ping_interval.cancel()
                except Exception:
                    pass
                self.ping_interval = None
        def on_error(ws, error):
            if isinstance(error, KeyboardInterrupt):
                ws.close()
                logger.warning("Stop Listen Because KeyboardInterrupt Exception!")
                pid = os.getpid()
                os.kill(pid, signal.SIGTERM)
            self.onErrorCallBack(error)
        def _pick_pool(msg_content):
            cmd_pool = getattr(self, "_cmd_pool", None)
            if cmd_pool is not None and isinstance(msg_content, str):
                s = msg_content.lstrip()
                if s:
                    pfx = getattr(self, "prefix", "") or ""
                    if (pfx and s.startswith(pfx)) or s.lower().strip() == "prefix":
                        return cmd_pool
            return self.bools
        def on_message(ws, data):
            if not isinstance(data, bytes):
                return
            # Any binary frame (including Zalo native eventId pong) proves the socket is alive.
            self._last_rx_ts = time.time()
            try:
                encodedHeader = data[:4]
                version, cmd, subCmd = utilzone.getHeader(encodedHeader)
                dataToDecode = data[4:]
                decodedData = dataToDecode.decode("utf-8")
                if not decodedData or "eventId" in decodedData:
                    return
                parsed = json.loads(decodedData)
                if version == 1 and cmd == 1 and subCmd == 1 and "key" in parsed:
                    self.ws_key = parsed["key"]
                    if getattr(self, "ping_interval", None):
                        try:
                            self.ping_interval.cancel()
                        except Exception:
                            pass
                        self.ping_interval = None
                    self.ws_ping_scheduler()
                    return
                if not hasattr(self, "ws_key"):
                    return logger.error("Unable to decrypt data because key not found")
                parsedData = utilzone.zws_decode(parsed, self.ws_key)
                if version == 1 and cmd == 3000 and subCmd == 0:
                    if os.environ.get("STOP_ON_DUPLICATE_WS") == "1":
                        logger.warning("Another connection is opened, stopping (STOP_ON_DUPLICATE_WS=1)")
                        self._should_reconnect = False
                    else:
                        logger.warning("Another connection is opened, waiting 30s before reconnecting...")
                        self._dup_backoff = 30
                    ws.close()
                elif version == 1 and cmd == 501 and subCmd == 0:
                    userMsgs = parsedData["data"]["msgs"]
                    for message in userMsgs:
                        msgObj = MessageObject.fromDict(message, None)
                        [
                            _pick_pool(msgObj.content).submit(self.onMessage, msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.uidFrom) or msgObj.idTo), ThreadType.USER)
                            if self.thread else
                            self.onMessage(msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.uidFrom) or msgObj.idTo), ThreadType.USER)
                        ]
                elif version == 1 and cmd == 521 and subCmd == 0:
                    groupMsgs = parsedData["data"]["groupMsgs"]
                    try:
                        for message in groupMsgs:
                            msgObj = MessageObject.fromDict(message, None)
                            [
                                _pick_pool(msgObj.content).submit(self.onMessage, msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.idTo) or self.uid), ThreadType.GROUP)
                                if self.thread else
                                self.onMessage(msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.idTo) or self.uid), ThreadType.GROUP)
                            ]
                    except Exception as e:
                        pass
                elif version == 1 and cmd == 601 and subCmd == 0:
                    controls = parsedData["data"].get("controls", [])
                    for control in controls:
                        if control["content"]["act_type"] == "group":
                            if control["content"]["act"] == "join_reject":
                                continue
                            groupEventData = json.loads(control["content"]["data"]) if isinstance(control["content"]["data"], str) else control["content"]["data"]
                            groupEventType = utilzone.getGroupEventType(control["content"]["act"])
                            EventData = EventObject.fromDict(groupEventData)
                            EventType = groupEventType
                            [
                                self.bools.submit(self.onEvent, EventData, EventType)
                                if self.thread else
                                self.onEvent(EventData, EventType)
                            ]
                        elif control["content"]["act_type"] == "file_done":
                            file_data = {
                                "fileUrl": control["content"]["data"]["url"],
                                "fileId": control["content"]["fileId"]
                            }
                            if str(control["content"]["fileId"]) in self._upload_callbacks:
                                callback = self._upload_callbacks.get(str(control["content"]["fileId"]))
                                if callback:
                                    callback(file_data)
                                    self._upload_callbacks.pop(str(control["content"]["fileId"]), None)
                            elif str(control["content"]["fileId"]) in self._upload_callbacks_async:
                                callback = self._upload_callbacks_async.get(str(control["content"]["fileId"]))
                                if callback:
                                    asyncio.run(callback(file_data))
                                    self._upload_callbacks_async.pop(str(control["content"]["fileId"]), None)
                        elif control["content"]["act_type"] == "voice_aac_success":
                            file_data = {
                                "fileUrl": control["content"]["data"].get("5") or control["content"]["data"].get("6"),
                                "fileId": control["content"]["fileId"]
                            }
                            if str(control["content"]["fileId"]) in self._upload_callbacks:
                                callback = self._upload_callbacks.get(str(control["content"]["fileId"]))
                                if callback:
                                    callback(file_data)
                                    self._upload_callbacks.pop(str(control["content"]["fileId"]), None)
                            elif str(control["content"]["fileId"]) in self._upload_callbacks_async:
                                callback = self._upload_callbacks_async.get(str(control["content"]["fileId"]))
                                if callback:
                                    asyncio.run(callback(file_data))
                                    self._upload_callbacks_async.pop(str(control["content"]["fileId"]), None)
                        continue
                elif cmd == 612:
                    reacts = parsedData["data"].get("reacts", [])
                    reactGroups = parsedData["data"].get("reactGroups", [])
                    for react in reacts:
                        react["content"] = json.loads(react["content"])
                        msgObj = MessageObject.fromDict(react, None)
                        [
                            self.bools.submit(self.onMessage, msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.uidFrom) or msgObj.idTo), ThreadType.USER)
                            if self.thread else
                            self.onMessage(msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.uidFrom) or msgObj.idTo), ThreadType.USER)
                        ]
                    for reactGroup in reactGroups:
                        reactGroup["content"] = json.loads(reactGroup["content"])
                        msgObj = MessageObject.fromDict(reactGroup, None)
                        [
                            self.bools.submit(self.onMessage, msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.idTo) or self.uid), ThreadType.GROUP)
                            if self.thread else
                            self.onMessage(msgObj.msgId, str(int(msgObj.uidFrom) or self.uid), msgObj.content, msgObj, str(int(msgObj.idTo) or self.uid), ThreadType.GROUP)
                        ]
            except Exception as e:
                self.onErrorCallBack(e)
        ws = websocket.WebSocketApp(
            url,
            header=headers,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
            on_open=on_open
        )
        self.ws = ws
        self.thread = thread
        if not isinstance(reconnect, int):
            reconnect = 5
        self._should_reconnect = True
        # IMPORTANT: Do NOT pass RFC 6455 ping_timeout here. Zalo WS uses its own
        # binary ping (cmd=2, subCmd=1) and does not reliably answer RFC 6455 PING
        # frames, which caused forced disconnects every ~45s and dropped commands.
        ws.run_forever()
    def ws_ping_scheduler(self):
        if not getattr(self, "_should_reconnect", True) or not getattr(self, "listening", False):
            return
        ws = getattr(self, "ws", None)
        sock_ok = False
        try:
            last_rx = float(getattr(self, "_last_rx_ts", 0.0) or 0.0)
            if last_rx > 0 and (time.time() - last_rx) > 140:
                logger.warning(f"Zalo WS không nhận được frame nào trong {int(time.time() - last_rx)}s, đóng để tự kết nối lại.")
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass
                return
            sock = getattr(ws, "sock", None) if ws is not None else None
            sock_ok = ws is not None and sock is not None and getattr(sock, "connected", False)
            if not sock_ok:
                self._ping_failures = getattr(self, "_ping_failures", 0) + 1
                logger.warning(f"WebSocket không còn kết nối khi gửi ping (lần {self._ping_failures}), đóng để tự kết nối lại.")
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass
                return
            payload = {
                "version": 1,
                "cmd": 2,
                "subCmd": 1,
                "data": {"eventId": int(time.time() * 1000)}
            }
            encoded_data = json.dumps(payload["data"]).encode()
            header = struct.pack("<BIB", payload["version"], payload["cmd"], payload["subCmd"])
            data = header + encoded_data
            ws.send(data, websocket.ABNF.OPCODE_BINARY)
            self._ping_failures = 0
        except Exception as e:
            self._ping_failures = getattr(self, "_ping_failures", 0) + 1
            logger.warning(f"Ping loi (lần {self._ping_failures}): {e}")
            if self._ping_failures >= 2 and ws is not None:
                logger.warning("Ping lỗi liên tiếp >= 2 lần, đóng WebSocket để tự kết nối lại.")
                try:
                    ws.close()
                except Exception:
                    pass
                return
        finally:
            try:
                old_t = getattr(self, "ping_interval", None)
                if old_t is not None and old_t is not threading.current_thread():
                    old_t.cancel()
                if getattr(self, "_should_reconnect", True) and getattr(self, "listening", False):
                    t = threading.Timer(35, self.ws_ping_scheduler)
                    t.daemon = True
                    self.ping_interval = t
                    self.ping_interval.start()
                else:
                    self.ping_interval = None
            except Exception:
                pass
    def listen(self, thread=False, reconnect=5):
        if not isinstance(reconnect, int) or reconnect < 0:
            reconnect = 5
        self._should_reconnect = True
        consecutive_fails = 0
        while True:
            self._last_ws_open = 0.0
            self._dup_backoff = 0
            try:
                self._listen(thread, reconnect)
            except Exception as e:
                logger.error(f"Listen error: {e}")
            if not self._should_reconnect:
                logger.info("Auto reconnect disabled, stopping.")
                break
            dup_wait = int(getattr(self, "_dup_backoff", 0) or 0)
            if self._last_ws_open > 0 and (time.time() - self._last_ws_open) >= 30:
                consecutive_fails = 0
            else:
                consecutive_fails += 1
            if consecutive_fails >= 2 and getattr(self, "_imei", None):
                try:
                    logger.info("Refreshing Zalo WS endpoint & secret key via getLoginInfo...")
                    self._state._config.pop("secret_key", None)
                    self._state.login("</>", "</>", self._imei)
                except Exception as ref_err:
                    err_s = str(ref_err)
                    if "#102" in err_s or "ZaloLoginError" in type(ref_err).__name__:
                        logger.critical(f"Cookie hết hạn khi reconnect: {err_s}")
                        self._should_reconnect = False
                        self.onErrorCallBack(ref_err)
                        break
                    logger.warning(f"Refresh loginInfo thất bại: {ref_err}")
            base_delay = max(min(reconnect, 3), 2)
            delay = max(dup_wait, base_delay if consecutive_fails == 0 else min(60, base_delay * (2 ** min(consecutive_fails - 1, 5))))
            logger.info(f"Reconnecting in {delay} seconds...")
            for _ in range(int(delay)):
                if not self._should_reconnect:
                    break
                time.sleep(1)
\
\
       
\
\
       
    def onLoggingIn(self, phone=None):
        pass
    def onLoggedIn(self, phone=None):
        pass
    def onListening(self):
        logger.debug(f"Listening for: {self.bot} - {self.uid} at {self.typeLogin} | {self.apiLogintype}")
    def onMessage(
        self,
        mid=None,
        userId=None,
        message=None,
        data=None,
        threadId=None,
        type=ThreadType.USER
    ):
        logger.info("{} from {} in {}".format(message, threadId, type.name))
    def onEvent(self, EventData, EventType):
        pass
    def onMessageDelivered(
        self,
        msg_ids=None,
        threadId=None,
        type=ThreadType.USER,
        ts=None
    ):
        logger.info(
            "Marked messages {} as delivered in [({}, {})] at {}.".format(
                msg_ids, threadId, type.name, int(ts / 1000)
            )
        )
    def onMarkedSeen(
        self,
        msg_ids=None,
        threadId=None,
        type=ThreadType.USER,
        ts=None
    ):
        logger.info(
            "Marked messages {} as seen in [({}, {})] at {}.".format(
                msg_ids, threadId, type.name, int(ts / 1000)
            )
        )
    def onErrorCallBack(self, error, ts=None):
        if ts is None:
            ts = int(time.time())
        if "login" in str(error):
            msg = "❌ Imei Cookies Has Expired Or Null Error To Run!"
            logger.error(msg)
            print(f"[ERROR #{ts}] {msg}")
        else:
            logger.error(f"An error occurred at {ts}: {error}")
            print(traceback.format_exc())
\
\
       
