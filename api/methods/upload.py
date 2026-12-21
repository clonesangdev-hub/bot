import os
import math
import time
import asyncio
import aiohttp
import json
import aiofiles
from concurrent.futures import ThreadPoolExecutor, Future
from ..util import utilzone
from ..models import *
class AttachmentsAPi:
    def _uploadImage(self, filePath, threadId, type):
        if not os.path.exists(filePath):
            raise ZaloUserError(f"{filePath} not found")
        RATE_LIMIT_CODE = 221
        MAX_RETRIES = 5
        BACKOFF_BASE = 3.0
        fileSize = os.path.getsize(filePath)
        fileName = filePath if "/" not in filePath else filePath.rstrip("/")[1]
        last_result = None
        for attempt in range(MAX_RETRIES + 1):
            params = {
                "params": {
                    "totalChunk": 1,
                    "fileName": fileName,
                    "clientId": utilzone.now(),
                    "totalSize": fileSize,
                    "imei": self._imei,
                    "jxl": 1,
                    "chunkId": 1
                },
                "zpw_ver": 645,
                "zpw_type": self.apiLogintype,
            }
            if type == ThreadType.USER:
                url = "https://tt-files-wpa.chat.zalo.me/api/message/photo_original/upload"
                params["type"] = 2
                params["params"]["toid"] = str(threadId)
            elif type == ThreadType.GROUP:
                url = "https://tt-files-wpa.chat.zalo.me/api/group/photo_original/upload"
                params["type"] = 11
                params["params"]["grid"] = str(threadId)
            else:
                raise ZaloUserError("Thread type is invalid")
            params["params"] = self._encode(params["params"])
            with open(filePath, "rb") as fh:
                files = [("chunkContent", fh)]
                response = self._post(url, params=params, files=files)
            data = response.json()
            results = data.get("data") if data.get("error_code") == 0 else None
            if results:
                results = self._decode(data["data"])
                results = results.get("data") if results.get("error_code") == 0 else results
                if results == None:
                    results = {"error_code": 1337, "error_message": "Data is None"}
                if isinstance(results, str):
                    try:
                        results = json.loads(results)
                    except:
                        results = {"error_code": 1337, "error_message": results}
                if isinstance(results, dict) and results.get("error_code") == RATE_LIMIT_CODE and attempt < MAX_RETRIES:
                    wait_s = BACKOFF_BASE * (2 ** attempt)
                    print(f"[_uploadImage] error_code=221 (vượt quá số request) - "
                          f"thử lại lần {attempt + 1}/{MAX_RETRIES} sau {wait_s:.0f}s...")
                    last_result = results
                    time.sleep(wait_s)
                    continue
                return results
            error_code = data.get("error_code")
            error_message = data.get("error_message") or data.get("data")
            raise ZaloAPIException(f"Error #{error_code} when sending requests: {error_message}")
        return last_result or {"error_code": RATE_LIMIT_CODE, "error_message": "Vượt quá số request cho phép (đã thử lại tối đa)"}
    async def _uploadAttachmentAsync(self, filePath, thread_id, thread_type):
        if not os.path.exists(filePath):
            raise ZaloUserError(f"{filePath} not found")
        ext = os.path.splitext(filePath)[1][1:].lower()
        urlType = {
            "image": "photo_original/upload",
            "aac": "voice/upload",
            "video": "asyncfile/upload",
            "others": "asyncfile/upload"
        }
        max_size = 9 * 1000 * 1000
        file_size = os.path.getsize(filePath)
        maxtype = ""
        if ext in ["jpg", "jpeg", "png"]:
            fileType = "image"
        elif ext in ["mp3", "aac", "m4a"]:
            if file_size > max_size:
                fileType = "others"
                maxtype = "khangapi.aac"
            else:
                fileType = "aac"
        elif ext == "mp4":
            fileType = "video"
        else:
            fileType = "others"
        if thread_type == ThreadType.USER:
            base_url = "https://tt-files-wpa.chat.zalo.me/api/message/"
            params = {"type": 2}
            params_extra = {"toid": str(thread_id)}
        else:
            base_url = "https://tt-files-wpa.chat.zalo.me/api/group/"
            params = {"type": 11}
            params_extra = {"grid": str(thread_id)}
        params.update({
            "zpw_ver": 645,
            "zpw_type": self.apiLogintype
        })
        chunk_size = 3145728
        total_chunks = math.ceil(file_size / chunk_size)
        clientId = utilzone.now()
        async def _upload_single_chunk_async(chunk_id, chunk):
            url = base_url + urlType[fileType]
            retry_count = 0
            success = False
            max_retries = 5
            while retry_count < max_retries and not success:
                try:
                    chunk_params = {
                        "totalChunk": total_chunks,
                        "fileName": os.path.basename(filePath),
                        "fileType": fileType,
                        "clientId": clientId,
                        "totalSize": file_size,
                        "imei": self._imei,
                        "jxl": 1,
                        "chunkId": chunk_id,
                        **params_extra
                    }
                    req_params = {**params, "params": self._encode(chunk_params)}
                    files = aiohttp.FormData()
                    files.add_field(
                        "chunkContent",
                        chunk,
                        filename=os.path.basename(filePath),
                        content_type="application/octet-stream"
                    )
                    response = await self._postas(url, params=req_params, data=files, timeout=30)
                    data = response
                    if data.get("error_code") == 0:
                        results = self._decode(data["data"])
                        if results.get("error_code") == 0:
                            success = True
                            break
                    retry_count += 1
                except Exception:
                    retry_count += 1
            if not success:
                raise ZaloAPIException(f"Không thể upload file sau {max_retries} lần thử lại")
            results = self._decode(data["data"])
            if results.get("error_code") == 0:
                results = results.get("data")
                if results.get("fileId") and results["fileId"] != "-1":
                    loop = asyncio.get_running_loop()
                    event = asyncio.Event()
                    res = {}
                    fid = str(results["fileId"])
                    async def callback_async(ws_data):
                        res.update({
                            "fileName": os.path.basename(filePath),
                            "totalSize": os.path.getsize(filePath),
                            "fileType": fileType,
                            "fileUrl": ws_data['fileUrl'],
                            "fileId": ws_data['fileId']
                        })
                        loop.call_soon_threadsafe(event.set)
                    self._upload_callbacks_async[fid] = callback_async
                    try:
                        await asyncio.wait_for(event.wait(), timeout=30)
                    except asyncio.TimeoutError:
                        raise ZaloAPIException("Timeout chờ phản hồi upload từ Zalo WebSocket")
                    finally:
                        self._upload_callbacks_async.pop(fid, None)
                    if maxtype:
                        url = res["fileUrl"]
                        res["fileUrl"] = f"{url}/{maxtype}"
                    return res
                elif results.get("photoId") and results.get("finished"):
                    return {
                        "fileType": fileType,
                        **results
                    }
        async with aiofiles.open(filePath, 'rb') as f:
            chunks = []
            while True:
                chunk = await f.read(chunk_size)
                if not chunk:
                    break
                chunks.append(chunk)
        max_concurrent_uploads = 40
        semaphore = asyncio.Semaphore(max_concurrent_uploads)
        progress = {"uploaded": 0}
        async def limited_upload(chunk_id, chunk):
            async with semaphore:
                result = await _upload_single_chunk_async(chunk_id + 1, chunk)
                progress["uploaded"] += 1
                percent = (progress["uploaded"] / total_chunks) * 100
                print(f"\rUpload progress: {progress['uploaded']}/{total_chunks} chunks ({percent:.2f}%)", end="")
                return result
        tasks = [limited_upload(i, chunk) for i, chunk in enumerate(chunks)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            if isinstance(result, dict):
                return result
        raise Exception("Upload failed: No successful chunk returned.")
        async def _upload_single_chunk_async(chunk_id, chunk):
            url = base_url + urlType[fileType]
            retry_count = 0
            success = False
            max_retries = 5
            while retry_count < max_retries and not success:
                try:
                    chunk_params = {
                        "totalChunk": total_chunks,
                        "fileName": os.path.basename(filePath),
                        "fileType": fileType,
                        "clientId": clientId,
                        "totalSize": file_size,
                        "imei": self._imei,
                        "isE2EE": 0,
                        "jxl": 0,
                        "chunkId": chunk_id,
                        **params_extra
                    }
                    req_params = {**params, "params": self._encode(chunk_params)}
                    files = aiohttp.FormData()
                    files.add_field(
                        "chunkContent",
                        chunk,
                        filename=os.path.basename(filePath),
                        content_type="application/octet-stream"
                    )
                    response = await self._postas(url, params=req_params, data=files, timeout=30)
                    data = response
                    if data.get("error_code") == 0:
                        results = self._decode(data["data"])
                        if results.get("error_code") == 0:
                            success = True
                            break
                    retry_count += 1
                except Exception as e:
                    retry_count += 1
            if not success:
                raise ZaloAPIException(f"Không thể upload file sau {max_retries} lần thử lại")
            if data.get("error_code") == 0:
                results = self._decode(data["data"])
                if results.get("error_code") == 0:
                    results = results.get("data")
                    if results.get("fileId") and results["fileId"] != "-1":
                        event = asyncio.Event()
                        res = {}
                        async def callback_async(ws_data):
                            print(f"📩 Received callback data: {ws_data}")
                            res.update({
                                "fileName": os.path.basename(filePath),
                                "totalSize": os.path.getsize(filePath),
                                "fileType": fileType,
                                "fileUrl":ws_data['fileUrl'],
                                "fileId":ws_data['fileId']
                            })
                            event.set()
                        self._upload_callbacks_async[str(results["fileId"])] = callback_async
                        while True:
                            try:
                                await asyncio.wait_for(event.wait(), timeout=25)
                                break
                            except asyncio.TimeoutError:
                                print(f"Timeout waiting for WebSocket response")
                        if maxtype:
                            url = res["fileUrl"]
                            res["fileUrl"] = f"{url}/{maxtype}"
                        return res
                    elif results.get("photoId") and results.get("finished"):
                        return {
                            "fileType": fileType,
                            **results
                        }
        async with aiofiles.open(filePath, 'rb') as f:
            chunks = []
            while True:
                chunk = await f.read(chunk_size)
                if not chunk:
                    break
                chunks.append(chunk)
        max_concurrent_uploads = 12 * 4
        semaphore = asyncio.Semaphore(max_concurrent_uploads)
        progress = {"uploaded": 0}
        async def limited_upload(chunk_id, chunk):
            async with semaphore:
                result = await _upload_single_chunk_async(chunk_id + 1, chunk)
                progress["uploaded"] += 1
                percent = (progress["uploaded"] / total_chunks) * 100
                print(f"\rUpload progress: {progress['uploaded']}/{total_chunks} chunks ({percent:.2f}%)", end="")
                return result
        tasks = [
            limited_upload(chunk_id, chunk)
            for chunk_id, chunk in enumerate(chunks)
        ]
        start_time = time.time()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.time()
        duration = end_time - start_time
        num_chunks = len(chunks)
        if duration > 0:
            chunks_per_sec = num_chunks / duration
            print(f"Upload speed: {chunks_per_sec:.2f} chunk(s)/s ({num_chunks} chunks in {duration:.2f}s)")
        else:
            print("Upload completed instantly.")
        for result in results:
            if isinstance(result, dict):
                return result
        raise Exception("Upload failed: No successful chunk returned.")
    def _uploadAttachment(self, filePath, threadId, type):
        if not os.path.exists(filePath):
            raise ZaloUserError(f"{filePath} not found")
        ext = os.path.splitext(filePath)[1][1:].lower()
        urlType = {
            "image": "photo_original/upload",
            "aac": "voice/upload",
            "video": "asyncfile/upload",
            "gif": "gif?",
            "others": "asyncfile/upload"
        }
        max_size = 9 * 1000 * 1000
        file_size = os.path.getsize(filePath)
        maxtype = ""
        if ext in ["jpg", "jpeg", "png"]:
            fileType = "image"
        elif ext in ["mp3", "aac", "m4a"]:
            if file_size > max_size:
                fileType = "others"
                maxtype = "ryan_bug.aac"
            else:
                fileType = "aac"
        elif ext == "mp4":
            fileType = "video"
        else:
            fileType = "others"
        if type == ThreadType.USER:
            base_url = "https://tt-files-wpa.chat.zalo.me/api/message/"
            params = {"type": 2}
            params_extra = {"toid": str(threadId)}
        else:
            base_url = "https://tt-files-wpa.chat.zalo.me/api/group/"
            params = {"type": 11}
            params_extra = {"grid": str(threadId)}
        params.update({
            "zpw_ver": 649,
            "zpw_type": self.apiLogintype
        })
        chunk_size = 3145728
        total_chunks = math.ceil(file_size / chunk_size)
        clientId = int(time.time() * 1000)
        def upload_single_chunk(chunk_id, chunk):
            max_retries = 5
            retry_count = 0
            data = None
            while retry_count < max_retries:
                try:
                    chunk_params = {
                        "totalChunk": total_chunks,
                        "fileName": os.path.basename(filePath),
                        "fileType": fileType,
                        "clientId": clientId,
                        "totalSize": file_size,
                        "imei": self._imei,
                        "isE2EE": 0,
                        "jxl": 0,
                        "chunkId": chunk_id,
                        **params_extra
                    }
                    req_params = {**params, "params": self._encode(chunk_params)}
                    files = [("chunkContent", (os.path.basename(filePath), chunk, "application/octet-stream"))]
                    url = base_url + urlType[fileType]
                    response = self._post(url, params=req_params, files=files, timeout=30)
                    data = response.json()
                    break
                except Exception as e:
                    print(f"\nLỗi khi upload chunk {chunk_id}: {str(e)}")
                    retry_count += 1
                    if retry_count < max_retries:
                        print(f"\rĐang thử lại chunk {chunk_id}/{total_chunks} lần {retry_count}...", end="")
                    if retry_count > max_retries:
                        print(f"\rHết lượt thử lại", end="")
            if not isinstance(data, dict):
                return None
            if data.get("error_code") == 0:
                results = self._decode(data["data"])
                if results.get("error_code") == 0:
                    results = results.get("data")
                    if results.get("fileId") and results["fileId"] != "-1":
                        future = Future()
                        fid = str(results["fileId"])
                        def callback(ws_data):
                            if not future.done():
                                future.set_result({
                                    "fileName": os.path.basename(filePath),
                                    "totalSize": os.path.getsize(filePath),
                                    "fileType": fileType,
                                    "fileUrl": ws_data['fileUrl'],
                                    "fileId": ws_data['fileId']
                                })
                        self._upload_callbacks[fid] = callback
                        try:
                            res = future.result(timeout=30)
                        except Exception:
                            raise ZaloAPIException("Timeout chờ phản hồi upload từ Zalo WebSocket")
                        finally:
                            self._upload_callbacks.pop(fid, None)
                        if maxtype:
                            url = res["fileUrl"]
                            res["fileUrl"] = f"{url}/{maxtype}"
                        print(f"\nĐã upload thành công file {res['fileName']}")
                        return res
                    elif results.get("photoId") and results.get("finished"):
                        return {
                            "fileType": fileType,
                            **results
                        }
            return None
        with open(filePath, 'rb') as f, ThreadPoolExecutor(max_workers=10) as executor:
            chunk_id = 1
            while chunk_id <= total_chunks:
                futures = []
                percent = (chunk_id / total_chunks) * 100
                print(f"\rĐang upload {os.path.basename(filePath)}: {percent:.2f}%", end="")
                for _ in range(2):
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    futures.append(executor.submit(upload_single_chunk, chunk_id, chunk))
                    chunk_id += 1
                for future in futures:
                    result = future.result()
                    if result:
                        return result
        raise ZaloAPIException("Upload failed: No successful chunk returned.")