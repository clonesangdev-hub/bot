from ....index import *
class SendMessageForwardApi:
    def _buildSendMessageForward(this, message, threadId, type, ttl=0):
        params = {"zpw_ver": 667, "zpw_type": this.apiLogintype}
        clientId = int(utils.now())
        grids = [{"clientId": clientId, "ttl": int(ttl or 0)}]
        if hasattr(message, "link") and message.link:
            payloadParams = {
                "grids": grids,
                "ttl": int(ttl or 0),
                "msgType": "3",
                "totalIds": 1,
                "msgInfo": json.dumps({
                    "link": str(getattr(message, "link", "")),
                    "linkTitle": str(getattr(message, "title", "") or str(getattr(message, "link", ""))),
                    "linkDesc": str(getattr(message, "desc", "") or ""),
                    "linkThumb": str(getattr(message, "thumb", "") or ""),
                    "linkType": "",
                    "message": str(getattr(message, "msg", "") or ""),
                    "extData": json.dumps({
                        "redirect_url": "",
                        "src": "",
                        "mediaTitle": "",
                        "streamUrl": "",
                        "type": 0,
                        "linkType": 0,
                        "artist": "",
                        "count": "",
                        "stream_icon": "",
                        "mediaId": "",
                        "video_duration": 0,
                        "arid": 0,
                        "href": str(getattr(message, "link", "")),
                        "tType": 1,
                        "tWidth": 0,
                        "tHeight": 0,
                        "brand_name": "Zalo Video",
                        "local_path_thumb_link": "",
                        "thumb_renew": str(getattr(message, "thumb", "") or ""),
                        "thumb_src_type": 1,
                        "width": 250,
                        "height": 250,
                    })
                })
            }
        else:
            payloadParams = {
                "grids": grids,
                "ttl": int(ttl or 0),
                "msgType": "1",
                "totalIds": 1,
                "msgInfo": json.dumps({
                    "message": str(getattr(message, "text", "") or "")
                })
            }
        if type == ThreadType.USER:
            url = "https://tt-files-wpa.chat.zalo.me/api/message/mforward"
            payloadParams["toIds"] = payloadParams.pop("grids")
            payloadParams["toIds"][0]["toUid"] = str(threadId)
            payloadParams["toIds"][0]["imei"] = this._imei
        elif type == ThreadType.GROUP:
            url = "https://tt-files-wpa.chat.zalo.me/api/group/mforward"
            payloadParams["visibility"] = 0
            payloadParams["grids"][0]["grid"] = str(threadId)
            payloadParams["grids"][0]["imei"] = this._imei
        else:
            raise ZaloUserError("Thread type is invalid")
        payload = {"params": this._encode(payloadParams)}
        return url, params, payload, clientId
    def _parseSendMessageForward(this, data, type, clientId=None):
        if data.get("error_code") == 0:
            results = data.get("data")
            if not results:
                raise ZaloAPIException("Error #1337: Data is None")
            results = this._decode(results) if isinstance(results, str) else results
            results = results.get("data") or results
            if isinstance(results, dict) and clientId is not None:
                results["clientId"] = clientId
            return Group.fromDict(results, None) if type == ThreadType.GROUP else User.fromDict(results, None)
        raise ZaloAPIException(
            f"Error #{data.get('error_code')} when sending requests: "
            f"{data.get('error_message') or data.get('data')}"
        )
    def sendMessageForward(this, message, threadId, type, ttl=0):
        url, params, payload, cli = this._buildSendMessageForward(message, threadId, type, ttl)
        data = this.PostSession(url, params=params, data=payload).json()
        return this._parseSendMessageForward(data, type, cli)
    async def sendMessageForwardAsync(this, message, threadId, type, ttl=0):
        url, params, payload, cli = this._buildSendMessageForward(message, threadId, type, ttl)
        data = await this.PostSessionAsync(url, params=params, data=payload)
        return this._parseSendMessageForward(data, type, cli)