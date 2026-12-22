# zBot Unified WebSocket & HTTP API Docs (v2.3)

- **Production Base URL:** `https://botapiv1.onrender.com`
- **Unified WebSocket URL:** `wss://botapiv1.onrender.com/ws`
- **Live JSON Docs Endpoint:** `GET https://botapiv1.onrender.com/api/docs` (cần đăng nhập) hoặc WS op `api.docs`
- **Tổng số WebSocket ops:** **96 ops** (khớp 100% với `app/ws/gateway.py`)

## 1. Quy tắc hệ thống & Cách ly đa tài khoản

- Cách ly tuyệt đối theo từng tài khoản Zalo: settings (Data-<uid>.json), ADV (adv_<uid>.json), ảnh nền (bg_<uid>.jpg), rep_react (<uid>), fping/stping (<uid>:<gid>), groups/members cache và WS client đều tách riêng (truyền author_id offline sẽ báo lỗi thay vì fallback sang acc khác).
- 15 lá chắn Anti theo Box (13 list + antiBadWord + testMode) và 9 thông báo sự kiện (bao gồm chống thu hồi chat.undo) chỉ chạy trên Box đã bật lắng nghe (botOn=true).
- antiAdd là tính năng cấp tài khoản (bật/tắt qua features.toggle), luôn kiểm tra khi bot bị add vào nhóm mới (GroupEventType.JOIN) kể cả khi box đó chưa bật botOn.
- antiQR chỉ xoá khi giải mã ra payload QR thật (zxing-cpp / OpenCV detectAndDecode / pyzbar QRCODE), không bao giờ xoá ảnh thường/lưới/card.
- Điểm danh web (sangdev.online) giới hạn cứng 1 lần/ngày theo giờ Việt Nam (UTC+7) và tự đồng bộ lên Turso.

## 2. HTTP Endpoints

| Method | Path | Auth | Mô tả |
| --- | --- | --- | --- |
| `GET/HEAD` | `/health` | Public | Kiểm tra sống/chết server (dùng cho Render & UptimeRobot). |
| `POST` | `/api/auth/login` | Public | Đăng nhập admin, trả HttpOnly cookie + token. |
| `POST` | `/api/auth/logout` | Bắt buộc | Đăng xuất và thu hồi session token. |
| `GET` | `/api/auth/me` | Public | Kiểm tra trạng thái phiên đăng nhập hiện tại. |
| `POST` | `/api/ws/connect` | Bắt buộc | 1-shot handshake trả ws_url, trạng thái bot, qr_status. |
| `GET` | `/api/docs` | Bắt buộc | Trả toàn bộ tài liệu API & code mẫu dạng JSON. |
| `GET` | `/bg/preview` | Bắt buộc | Xem trước ảnh nền (chung hoặc riêng từng acc qua ?uid=<ZALO_UID>, ETag cached). |
| `WS` | `/ws` | Bắt buộc | Cổng WebSocket hợp nhất cho toàn bộ lệnh quản lý & realtime. |

## 3. 3 Phương thức xác thực (KHÔNG truyền token trên URL)

### 1. HttpOnly Cookie (Khuyên dùng cho Web/Browser)
- Gọi POST https://botapiv1.onrender.com/api/auth/login với credentials: 'include'.
- Mở kết nối WebSocket tới wss://botapiv1.onrender.com/ws — cookie tự động gửi kèm, không lộ token trên URL.

### 2. 1-shot POST + Frame đầu tiên (Khuyên dùng cho Server/Node/Bot khác)
- Gọi POST https://botapiv1.onrender.com/api/ws/connect (kèm email/password hoặc Bearer token) để lấy ws_url + token.
- Kết nối wss://botapiv1.onrender.com/ws và gửi frame đầu tiên: {"op":"auth","id":1,"d":{"token":"<TOKEN>"}}.

### 3. Đăng nhập trực tiếp trong WS
- Kết nối wss://botapiv1.onrender.com/ws, khi nhận event auth_required gửi: {"op":"auth.login","id":1,"d":{"email":"...","password":"..."}}.

## 4. Định dạng gói tin WebSocket

```json
// Request
{"op": "ten.op", "id": 1, "d": { ... }}
// Response OK
{"id": 1, "ok": true, "d": { ... }}
// Response Error
{"id": 1, "ok": false, "e": "error_message"}
// Server Push Event (qr, status, msg, out, event, log, auth_required)
{"ev": "qr", "d": { ... }}
```

## 5. Luồng thêm Acc Zalo qua QR Login (`ev: "qr"`)

Gọi `qr.start` với `{"force": true}` (không cần cookie sẵn). Server tự đẩy event `ev: "qr"` theo 7 trạng thái:

| `status` | Ý nghĩa | Hành động phía Web / Client |
| --- | --- | --- |
| `idle` | Chưa có phiên quét QR hoặc đã hết số lần thử. | Hiển thị nút gọi qr.start ({force: true}). |
| `generating` | Server đang gọi Zalo API tạo mã QR mới (xem attempt/max_attempts). | Hiện spinner chờ; giữ img ẩn. |
| `waiting_scan` | Mã QR đã sẵn sàng (tối đa 120 giây). Trường d.img là Data URI PNG base64. | Gán <img src={d.img} /> cho người dùng quét bằng app Zalo. |
| `waiting_confirm` | Điện thoại đã quét mã, đang chờ bấm Xác nhận đăng nhập (tối đa 60 giây). | Ẩn QR cũ và nhắc user bấm Xác nhận trên điện thoại. |
| `confirmed` | Đăng nhập thành công! Server đã tự lưu cookie vào login.json + Turso và khởi động bot. d.account = {uid, username, prefix}. | Gọi bot.list + group.sync({author_id: d.account.uid}). |
| `cancelled` | Phiên QR đã bị huỷ bởi qr.cancel. | Đóng spinner, cho phép tạo QR lại. |
| `error` | Lỗi tạm khi tạo QR (server sẽ tự thử lại nếu còn attempt). | Hiện thông báo d.msg; có thể bấm qr.start ({force: true}). |

Ví dụ gói `ev: "qr"` khi sẵn sàng quét:

```json
{
  "ev": "qr",
  "d": {
    "status": "waiting_scan",
    "msg": "Mở app Zalo trên điện thoại và quét mã QR này!",
    "img": "data:image/png;base64,iVBORw0KGgo...",
    "code": "<QR_CODE_SESSION>",
    "attempt": 1,
    "max_attempts": 2,
    "updated_at": 1766412000,
    "account": null
  }
}
```

### Code mẫu đầy đủ: Login → Mở WS → QR Login → Đồng bộ Box → Gửi tin (JavaScript)

```javascript
// LUỒNG ĐẦY ĐỦ: Đăng nhập Web → Mở WS → Tạo QR thêm Acc Zalo → Đồng bộ Box → Gửi tin
const BASE = 'https://botapiv1.onrender.com';
// 1) Đăng nhập quản trị (lưu HttpOnly Cookie — không lộ token trên URL)
await fetch(BASE + '/api/auth/login', {
  method: 'POST',
  credentials: 'include',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ email: 'ADMIN_EMAIL', password: 'ADMIN_PASSWORD' })
});

// 2) Mở WebSocket hợp nhất
const ws = new WebSocket('wss://botapiv1.onrender.com/ws');
let seq = 0; const pend = {};
const call = (op, d = {}) => new Promise((res, rej) => {
  const id = ++seq; pend[id] = { res, rej };
  ws.send(JSON.stringify({ op, id, d }));
});

// 3) Nhận phản hồi RPC + sự kiện realtime (qr, status, msg, out, event)
ws.onmessage = async (e) => {
  const m = JSON.parse(e.data);
  if (m.id && pend[m.id]) {
    m.ok ? pend[m.id].res(m.d) : pend[m.id].rej(m.e);
    delete pend[m.id];
    return;
  }
  if (m.ev === 'qr') {
    const q = m.d; // { status, msg, img, code, attempt, max_attempts, account }
    console.log('[QR]', q.status, q.msg);
    if (q.status === 'waiting_scan' && q.img) {
      // Gán thẳng vào thẻ <img id="qr" /> để người dùng quét bằng app Zalo
      document.querySelector('#qr').src = q.img;
    }
    if (q.status === 'confirmed' && q.account) {
      const uid = q.account.uid;
      console.log('Đã thêm acc Zalo:', q.account);
      // 4) Lấy danh sách acc & đồng bộ Box (batch 25 nhóm/lần)
      await call('bot.list');
      const sync = await call('group.sync', { author_id: uid });
      const gid = sync.dashboard.groups[0]?.id;
      if (gid) {
        // 5) Bật lắng nghe & gửi tin nhắn thử vào Box đầu tiên
        await call('group.bot.toggle', { author_id: uid, groupId: gid, enabled: true });
        await call('zalo.send', { author_id: uid, threadId: gid, threadType: 'GROUP', text: 'Bot đã online!' });
      }
    }
  }
};

// 6) Bắt đầu tạo QR ngay khi WS mở
ws.onopen = () => call('qr.start', { force: true });
```

### Code mẫu Node.js

```javascript
// Node.js 18+ (npm i ws)
import WebSocket from 'ws';
const BASE = 'https://botapiv1.onrender.com';
const r = await fetch(BASE + '/api/ws/connect', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ email: 'ADMIN_EMAIL', password: 'ADMIN_PASSWORD' })
}).then(x => x.json());
const ws = new WebSocket(r.ws_url, { headers: { Origin: BASE } });
ws.on('open', () => {
  ws.send(JSON.stringify({ op: 'auth', id: 1, d: { token: r.token } }));
  ws.send(JSON.stringify({ op: 'system.health', id: 2, d: {} }));
});
ws.on('message', raw => console.log(raw.toString()));
```

### Code mẫu Python (`aiohttp`)

```python
# Python 3.10+ (pip install aiohttp)
import asyncio, aiohttp

async def main():
    base = 'https://botapiv1.onrender.com'
    async with aiohttp.ClientSession() as s:
        await s.post(base + '/api/auth/login', json={
            'email': 'ADMIN_EMAIL', 'password': 'ADMIN_PASSWORD'
        })
        async with s.ws_connect('wss://botapiv1.onrender.com/ws', origin=base) as ws:
            await ws.send_json({'op': 'features.get', 'id': 1, 'd': {}})
            print(await ws.receive_json())
            await ws.send_json({'op': 'group.bot.toggle', 'id': 2, 'd': {'groupId': '<GID>', 'enabled': True}})
            print(await ws.receive_json())

asyncio.run(main())
```

### Code mẫu cURL

```bash
# 1) Health check (public)
curl https://botapiv1.onrender.com/health

# 2) Login & lưu HttpOnly cookie
curl -c cookies.txt -X POST https://botapiv1.onrender.com/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"ADMIN_EMAIL","password":"ADMIN_PASSWORD"}'

# 3) 1-shot handshake lấy WS URL
curl -b cookies.txt -X POST https://botapiv1.onrender.com/api/ws/connect \
  -H 'Content-Type: application/json' -d '{}'

# 4) Tải toàn bộ API Docs dạng JSON
curl -b cookies.txt https://botapiv1.onrender.com/api/docs
```

## 6. 7 Quy trình tích hợp chi tiết

### 1. Thêm Acc Zalo qua QR & Backup
Quy trình không cần cookie: tạo QR qua WS, nhận ảnh base64 từ event qr, tự lưu & sync Turso khi quét xong; hỗ trợ thêm bằng IMEI+Cookie hoặc import/export backup.

1. **Tạo mã QR mới** — `qr.start`
   - Payload `d`: `{"force": true}`
   - Ghi chú: Server tự đẩy các frame {ev:'qr', d:{status, img, msg, account}}. Kênh qr được subscribe mặc định.
2. **Lấy lại trạng thái / ảnh QR (nếu reload trang)** — `qr.status`
   - Payload `d`: `{"include_img": true}`
   - Ghi chú: Trả ngay snapshot QR hiện tại kèm data URI ảnh.
3. **Huỷ phiên QR đang chờ** — `qr.cancel`
   - Payload `d`: `{}`
   - Ghi chú: Dừng thread chờ quét và xoá file QR tạm.
4. **Xác nhận acc mới đã online** — `bot.list`
   - Payload `d`: `{}`
   - Ghi chú: Lấy author_id và kiểm tra _live=true.
5. **Hoặc thêm thủ công bằng IMEI + Cookie** — `bot.manual_login`
   - Payload `d`: `{"imei": "<IMEI>", "cookie": {"zpw_sek": "<ZPW_SEK>"}, "prefix": ",", "start": true}`
   - Ghi chú: Dùng khi đã có sẵn cookie Zalo hợp lệ.
6. **Xuất / Nhập backup session** — `session.export`
   - Payload `d`: `{"password": "<ADMIN_PASSWORD>"}`
   - Ghi chú: Khôi phục bằng op session.import ({b64, start: true}).

### 2. Đa tài khoản & Cách ly author_id
Mỗi acc Zalo có cấu hình, ADV, ảnh nền, rep_react, fping/stping và cache nhóm riêng biệt. Truyền đúng author_id để không bao giờ tác động nhầm acc khác.

1. **Lấy danh sách toàn bộ Acc Zalo** — `bot.list`
   - Payload `d`: `{}`
   - Ghi chú: Mỗi bot có author_id, username, prefix, is_main_bot, _live.
2. **Xem tổng quan cấu hình riêng 1 Acc** — `account.settings.get`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Trả globalSettings, adv riêng, bg riêng, style, antiThresholds, aclCount.
3. **Đổi prefix realtime (không cần restart)** — `bot.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "prefix": "."}`
   - Ghi chú: Áp dụng ngay trên bot đang chạy.
4. **Bật / Dừng / Khởi động lại Acc** — `bot.restart`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Tương tự có bot.start và bot.stop (bỏ author_id = tất cả).
5. **Sao chép cấu hình giữa 2 Acc** — `account.settings.copy`
   - Payload `d`: `{"from_author_id": "<UID1>", "to_author_id": "<UID2>", "copyGlobal": true, "copyStyle": true, "copyThresholds": true, "copyAdv": true, "copyAcl": false}`
   - Ghi chú: Không động vào cookie/IMEI của acc đích.

### 3. Quản lý Box, Chat trực tiếp & Lệnh riêng
Đồng bộ danh sách Box nhanh (batch 25 nhóm/lần), bật lắng nghe (botOn), chat trực tiếp như Zalo và bật/tắt từng lệnh riêng theo Box.

1. **Đồng bộ Box từ Zalo (batch 25 nhóm/req)** — `group.sync`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Tự harvest tên thành viên có sẵn trong currentMems và lưu Turso.
2. **Liệt kê / Tìm kiếm Box không dấu** — `group.list`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "q": "", "limit": 200}`
   - Ghi chú: Tự auto-sync (throttle 30s) nếu cache <= 2 nhóm.
3. **Bật/Tắt lắng nghe cho Box (botOn)** — `group.bot.toggle`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": true}`
   - Ghi chú: Phải bật botOn thì 15 lá chắn Anti & lệnh thành viên mới hoạt động.
4. **Đăng ký nhận tin nhắn realtime** — `sub`
   - Payload `d`: `{"channels": ["msg", "out", "event"]}`
   - Ghi chú: Nhận event msg (đến) và out (bot gửi) lọc theo tid === groupId.
5. **Tải lịch sử chat Box & Gửi tin** — `group.messages.list`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "limit": 80}`
   - Ghi chú: Gửi tin bằng zalo.send ({author_id, threadId, threadType:'GROUP', text}).
6. **Xem & Bật/Tắt lệnh riêng cho Box** — `group.commands.get`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>"}`
   - Ghi chú: Tắt 1 lệnh bằng group.commands.toggle ({author_id, groupId, name:'meme', enabled:false}).
7. **Cài luật {prefix}luat & chữ kèm ảnh Welcome** — `group.rules.set`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": true, "content": "1. Không spam link bẩn\n2. Tôn trọng thành viên", "welcomeCaptionEnabled": true, "welcomeCaption": "Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat"}`
   - Ghi chú: Khi có người mới vào (welcomeOn=true), bot tự gắn chữ này dưới ảnh Welcome Card kèm tag @mention.

### 4. 15 Anti, 9 Sự kiện & Multi-Box
Toàn bộ 15 lá chắn Anti (13 list + antiBadWord + testMode) và 9 sự kiện nhóm (bao gồm chống thu hồi chat.undo) chỉ chạy trên Box đã bật lắng nghe (botOn=true).

1. **Bật/Tắt nhanh 1 lá chắn Anti** — `group.anti.set`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "shield": "antiQR", "enabled": true}`
   - Ghi chú: antiQR chỉ xoá mã QR giải mã được, không xoá ảnh thường.
2. **Bật/Tắt tất cả 15 Anti cho Box** — `group.anti.toggle_all`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": true}`
   - Ghi chú: Hoặc dùng scopeAll=true để áp toàn bộ Box.
3. **Cập nhật hàng loạt Multi-Box** — `group.batch.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupIds": ["<GID1>", "<GID2>"], "botOn": true, "anti": {"antiUrl": true, "antiQR": true, "antiSpam": true}}`
   - Ghi chú: Áp cùng lúc botOn, dlAuto, isSlientAll, 15 Anti và 9 Event.
4. **Copy cấu hình từ Box mẫu sang nhiều Box** — `group.settings.copy`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "fromGroupId": "<SRC_GID>", "toGroupIds": ["<DST1>", "<DST2>"]}`
   - Ghi chú: Sao chép toàn bộ thiết lập của Box nguồn.
5. **Đặt từ cấm & Ngưỡng kick** — `group.badwords.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "words": ["scam", "lua dao"], "enabled": true}`
   - Ghi chú: Đặt ngưỡng vi phạm bằng anti.threshold.set ({threshold:7, applyAll:true}).
6. **Bật/Tắt 9 thông báo sự kiện nhóm** — `group.events.toggle_all`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "groupId": "<GROUP_ID>", "enabled": true}`
   - Ghi chú: Hoặc từng key bằng group.events.set (welcomeOn..joinRequestOn).

### 5. Quảng cáo (ADV) & Ảnh nền (BG) riêng Acc
Lưu tách biệt theo author_id (adv_<uid>.json & bg_<uid>.jpg), tự đồng bộ Turso adv:<uid>.

1. **Đọc cấu hình ADV riêng Acc** — `adv.get`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Trả on, text_enabled, interval_min, content, mode, allowGroups, disableGroups, card.
2. **Xem danh sách nhóm được phép gửi ADV** — `adv.groups.list`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Thêm sync:true để đồng bộ nhóm mới nhất từ Zalo.
3. **Chọn nhóm gửi ADV** — `adv.groups.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "mode": "allow", "allowGroups": ["<GID1>", "<GID2>"]}`
   - Ghi chú: Hoặc toggle từng nhóm: {author_id, groupId, allowed:true}.
4. **Lưu nội dung / chu kỳ & Gửi thử ngay** — `adv.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "on": true, "text_enabled": true, "interval_min": 60, "content": "Nội dung ADV", "compact": true}`
   - Ghi chú: Kích hoạt gửi ngay bằng adv.broadcast ({author_id}).
5. **Đặt ảnh nền riêng cho Acc** — `bg.set`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "scope": "account", "image_url": "https://example.com/bg.jpg"}`
   - Ghi chú: Hoặc truyền image_b64 (tối đa 5MB). Xem trước qua GET /bg/preview?uid=<ZALO_UID>.

### 6. Tính năng toàn cục, Style chữ & Icon
Bật/tắt các cờ cấp tài khoản (bao gồm antiAdd tự rời nhóm khi bị add), chỉnh cỡ/kiểu chữ (gồm gcv_all & mix_all) và gửi icon/sticker.

1. **Lấy toàn bộ trạng thái tính năng Acc** — `features.get`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Gồm globalSettings, antiAdd, repReact, dlAuto, maintenance, antiThresholds, style.
2. **Bật/Tắt bất kỳ tính năng nào** — `features.toggle`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "feature": "antiAdd", "enabled": true}`
   - Ghi chú: Hỗ trợ privateChatOff, ghostStatus, undoMode, autoAcceptFriend, antiAdd, cmdAutoReact, repReact...
3. **Chỉnh cỡ & kiểu chữ phản hồi bot** — `bot.style.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "titleFontSize": 14, "bodyFontSize": 12, "bold_all": true, "gc_all": false, "gcv_all": false, "italic_all": false, "mix_all": false}`
   - Ghi chú: Áp dụng cho cả tin style thường và MessageHelper._buildStyled.
4. **Cài đặt auto-react & rep-react riêng Acc** — `icon.settings.update`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "cmdAutoReact": true, "cmdReactIcon": "/-thanks"}`
   - Ghi chú: Thả icon vào tin nhắn cụ thể bằng zalo.react (alias: zalo.icon).
5. **Gửi sticker Zalo** — `zalo.sticker`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "threadId": "<TID>", "stickerId": 1, "cateId": 1, "threadType": "GROUP"}`
   - Ghi chú: Gọi đúng tài khoản author_id.

### 7. Tìm User, ACL, Điểm danh Web & Hệ thống
Tìm người dùng theo tên không dấu, cấp quyền/miễn trừ Anti, cấu hình token sangdev.online (1 lần/ngày VN) và quản lý bật/tắt nhóm API.

1. **Đồng bộ bạn bè vào cache tìm tên** — `user.friends.sync`
   - Payload `d`: `{"author_id": "<ZALO_UID>"}`
   - Ghi chú: Gọi 1 lần để tìm user theo tên thật trong mọi nhóm.
2. **Tìm kiếm người dùng theo tên không dấu** — `user.search`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "q": "sang", "limit": 20}`
   - Ghi chú: Trả UID, tên, avatar, nhóm chung, webId và các cờ quyền.
3. **Cấp quyền Admin / Chặn / Miễn trừ Anti** — `user.role.action`
   - Payload `d`: `{"author_id": "<ZALO_UID>", "uid": "<USER_UID>", "action": "add_admin", "compact": true}`
   - Ghi chú: Miễn trừ anti bằng group.acl.set ({author_id, uid, action:'grant', flag:'bypass'}).
4. **Cấu hình Token Điểm danh Web (sangdev.online)** — `checkin.config.update`
   - Payload `d`: `{"enabled": true, "api_base": "https://sangdev.online", "auth_token": "<WEB_API_TOKEN>"}`
   - Ghi chú: Kiểm tra token bằng checkin.test ({web_id:1}). Giới hạn cứng 1 lần/ngày VN.
5. **Bật/Tắt từng nhóm API WS** — `api.config.update`
   - Payload `d`: `{"group": "adv", "on": true}`
   - Ghi chú: Core ops luôn mở. Xem trạng thái bằng api.config.get.
6. **Sức khoẻ hệ thống & Sync Turso** — `system.health`
   - Payload `d`: `{}`
   - Ghi chú: Đẩy ngay dữ liệu lên Turso bằng system.turso.sync ({action:'push'}).

## 7. Bảng tra cứu đầy đủ 96 WebSocket Ops

### `core` — Core, Auth, QR Login & Docs (13 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `ping` | Kiểm tra kết nối | `{}` | Gửi ping qua WebSocket để đo độ trễ. |
| `auth` | Xác thực bằng token | `{"token": "string (required)"}` | Gửi token (nhận từ /api/auth/login hoặc /api/ws/connect) ở frame đầu tiên sau khi mở WS. |
| `auth.login` | Đăng nhập trực tiếp qua WS | `{"email": "string", "password": "string"}` | Xác thực trực tiếp bằng email/password quản trị qua WebSocket (không qua query URL). |
| `status` | Trạng thái hệ thống | `{}` | Lấy uptime, RAM, số WS clients, bots live/total, JSON store, keepalive, Turso (alias: system.status). |
| `system.status` | Trạng thái hệ thống (alias của status) | `{}` | Alias đầy đủ của op status — trả uptime, RAM, WS clients, bots live/total, store, keepalive và Turso. |
| `sub` | Đăng ký nhận event realtime | `{"channels": "string[]"}` | Kênh hỗ trợ: qr, status, msg, out, event, log. |
| `unsub` | Huỷ đăng ký event | `{"channels": "string[]"}` | Ngừng nhận push từ các kênh chỉ định. |
| `qr.start` | Tạo mã QR đăng nhập / thêm Acc Zalo | `{"force": "bool? (true = tạo QR mới dù đang chờ)", "max_attempts": "int? (mặc định QR_MAX_ATTEMPTS=2, tối đa 20)"}` | Khởi tạo phiên đăng nhập QR mới (không cần cookie sẵn). Server đẩy liên tục event {'ev':'qr','d':{...}} qua các trạng thái: generating → waiting_scan (kèm img: 'data:image/png;base64,...', code, attempt, max_attempts) → waiting_confirm → confirmed (kèm account: {uid, username, prefix} và tự lưu + sync Turso login_json). Có thể trả cancelled hoặc error. |
| `qr.status` | Xem trạng thái QR hiện tại | `{"include_img": "bool (default true)"}` | Trả snapshot trạng thái QR: status (idle\|generating\|waiting_scan\|waiting_confirm\|confirmed\|cancelled\|error), msg, attempt, max_attempts, updated_at, account (khi confirmed) và img (data URI PNG base64 nếu include_img=true). |
| `qr.cancel` | Huỷ phiên QR đang chờ | `{}` | Dừng vòng chờ quét QR hiện tại, xoá file QR tạm và đẩy event ev='qr' với status='cancelled'. |
| `api.config.get` | Xem cấu hình bật/tắt nhóm API | `{}` | Trả trạng thái công tắc tổng, nhóm API bị tắt và op bị tắt. |
| `api.config.update` | Bật/Tắt API theo tổng, nhóm hoặc từng op | `{"enabled": "bool?", "group": "string?", "on": "bool?", "op": "string?"}` | Quản lý quyền gọi WS API linh hoạt (core ops luôn mở). |
| `api.docs` | Tài liệu API & hướng dẫn kết nối | `{}` | Trả toàn bộ danh sách op, endpoint HTTP, code mẫu JS/Node/Python/cURL. |

### `bot` — Tài khoản Bot Zalo & Quản lý lệnh toàn cục (16 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `bot.list` | Danh sách tài khoản bot Zalo | `{}` | Trả {bots: [{username, author_id, imei, prefix, is_main_bot, status, het_han, has_cookie, _live}], count}. Dùng author_id làm tham số cách ly cho mọi op quản lý theo đúng từng acc. |
| `bot.dashboard` | Dashboard JSON tổng hợp theo Acc | `{"author_id": "string?", "lite": "bool?"}` | Trả {bot, groups, adv, globalSettings, stats, logs} riêng cho author_id chỉ định (đặt lite=true để bỏ mảng members giúp payload siêu nhẹ). |
| `bot.start` | Khởi động bot | `{"author_id": "string? (omit = all)"}` | Bật listener Zalo cho một hoặc toàn bộ tài khoản. |
| `bot.stop` | Dừng bot | `{"author_id": "string? (omit = all)"}` | Tắt listener Zalo cho một hoặc toàn bộ tài khoản. |
| `bot.restart` | Khởi động lại bot | `{"author_id": "string?"}` | Dừng và kết nối lại phiên Zalo WS cho bot chỉ định. |
| `bot.update` | Cập nhật prefix / tên / main | `{"author_id": "string", "prefix": "string?", "username": "string?", "is_main_bot": "bool?"}` | Đổi prefix realtime (không cần restart), username, is_main_bot, status. |
| `bot.delete` | Xoá tài khoản bot | `{"author_id": "string"}` | Dừng và xoá 1 tài khoản khỏi login.json. |
| `bot.logout` | Đăng xuất Zalo (xoá cookie) | `{"author_id": "string?", "start_qr": "bool?"}` | Đăng xuất 1 hoặc tất cả tài khoản Zalo; tuỳ chọn start_qr=true. |
| `bot.manual_login` | Thêm / Đăng nhập Acc Zalo bằng IMEI + Cookie | `{"imei": "string (required)", "cookie": "object\|string chứa zpw_sek (required)", "author_id": "string?", "username": "string?", "prefix": "string?", "is_main_bot": "bool?", "start": "bool? (default true)"}` | Lưu tài khoản thủ công (không qua QR), đồng bộ Turso login_json và khởi chạy nếu start=true. Bắt buộc cookie chứa zpw_sek. Trả {saved, started, msg, bots}. |
| `bot.commands` | Danh sách toàn bộ lệnh bot | `{"author_id": "string?"}` | Trả name, status, permission, alias, maintenance của 220+ lệnh. |
| `bot.command.toggle` | Bật/Tắt 1 lệnh bot | `{"author_id": "string", "name": "string", "status": "bool"}` | Cập nhật status bật/tắt của một lệnh cụ thể. |
| `bot.commands.bulk` | Bật/Tắt hàng loạt lệnh | `{"author_id": "string?", "names": "string[]?", "all": "bool?", "status": "bool"}` | Bật hoặc tắt nhiều lệnh (names) hoặc tất cả (all=true). |
| `bot.command.maintenance` | Bật/Tắt chế độ bảo trì lệnh | `{"author_id": "string?", "name": "string?", "names": "string[]?", "enabled": "bool"}` | Đưa 1 hoặc nhiều lệnh vào danh sách bảo trì (chỉ High Admin+ dùng được). |
| `bot.command.permission` | Đổi quyền hạn lệnh | `{"author_id": "string?", "name": "string", "permission": "int 0..6"}` | Đặt cấp quyền (0: USER, 1: GROUP_ADMIN, 2: BOT_ADMIN, 3: HIGH_ADMIN, 4: DEV, 5: OWNER, 6: ROOT). |
| `account.settings.get` | Lấy toàn bộ cấu hình riêng của 1 Acc Zalo | `{"author_id": "string"}` | Trả prefix, globalSettings, adv riêng, bg riêng, style, antiThresholds, số nhóm và ACL. |
| `account.settings.copy` | Sao chép cấu hình giữa 2 Acc Zalo | `{"from_author_id": "string", "to_author_id": "string", "copyGlobal": "bool?", "copyStyle": "bool?", "copyThresholds": "bool?", "copyAcl": "bool?", "copyAdv": "bool?", "copyAdvGroups": "bool?"}` | Copy globalSettings, style, antiThresholds, ACL và/hoặc ADV từ acc nguồn sang acc đích (không động vào cookie/IMEI). |

### `features` — Tính năng toàn cục & Style chữ (4 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `features.get` | Lấy toàn bộ trạng thái tính năng | `{"author_id": "string?"}` | Tổng hợp globalSettings, repReact, dlAuto, maintenance, antiThresholds, style, turso, keepalive. |
| `features.toggle` | Công tắc đa năng bật/tắt mọi tính năng | `{"feature": "string", "enabled": "bool?", "value": "string?", "groupId": "string?", "scopeAll": "bool?"}` | Hỗ trợ privateChatOff, ghostStatus, undoMode, autoAcceptFriend, cmdAutoReact, repReact, antiAdd, cmdReactIcon, prefix, botOn, dlAuto, testMode, isSlientAll, 13 anti list shields, antiBadWord, 9 event keys. |
| `bot.style.get` | Xem cấu hình style chữ bot | `{"author_id": "string?"}` | Trả titleFontSize, bodyFontSize, bold_all, gc_all, gcv_all, italic_all, mix_all. |
| `bot.style.update` | Cập nhật style chữ bot | `{"titleFontSize": "int 8..24?", "bodyFontSize": "int 8..24?", "bold_all": "bool?", "gc_all": "bool?", "gcv_all": "bool?", "italic_all": "bool?", "mix_all": "bool?"}` | Đổi titleFontSize (8..24), bodyFontSize (8..24) và các cờ định dạng: bold_all (in đậm), gc_all (gạch chân), gcv_all (gạch chân + gạch ngang), italic_all (in nghiêng), mix_all (mix màu cầu vồng cả tiêu đề & nội dung). |

### `group` — Quản lý Box, Chat trực tiếp, Lệnh riêng, Luật ({prefix}luat) & 15 Anti / 9 Event (21 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `group.list` | Danh sách nhóm | `{"author_id": "string?", "q": "string?", "offset": "int?", "limit": "int?"}` | Liệt kê nhóm có hỗ trợ tìm kiếm không dấu và phân trang. |
| `group.bot.toggle` | Bật/Tắt bot theo nhóm | `{"groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "enabled": "bool"}` | Bật hoặc tắt botOn cho 1 nhóm, danh sách groupIds, hoặc toàn bộ nhóm. |
| `group.dlauto.toggle` | Bật/Tắt tự động tải link (dlAuto) | `{"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"}` | Tự động tải video/ảnh TikTok, Douyin, YT, FB... trong nhóm. |
| `group.settings.update` | Cập nhật anti/event/botOn nhóm | `{"author_id": "string?", "groupId": "string?", "scopeAll": "bool?", "botOn": "bool?", "events": "object?", "anti": "object?", "compact": "bool?"}` | Ghi trực tiếp botOn, events (9 key), anti (13 anti list shields + antiBadWord + badWords + testMode = 15 lá chắn). Lưu ý: 15 lá chắn Anti chỉ hoạt động khi botOn=true. |
| `group.anti.set` | Bật/Tắt nhanh 1 hoặc nhiều lá chắn Anti | `{"author_id": "string?", "shield": "string?", "enabled": "bool?", "anti": "object?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?"}` | Bật/tắt riêng 15 lá chắn Anti theo Box (13 list shields: antiUrl, antiQR, antiSpam, antiCard, antiForward, antiBot, antiBotV2, antiTag, antiPhoto, antiVoice, antiFile, antiNude, antiSetup + antiBadWord + testMode). Chỉ chạy khi box đã bật lắng nghe (botOn=true). Lưu ý: antiAdd là cờ riêng từng acc Zalo qua features.toggle. |
| `group.events.set` | Bật/Tắt nhanh 1 hoặc nhiều Sự kiện nhóm | `{"author_id": "string?", "event": "string?", "enabled": "bool?", "events": "object?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?"}` | Hỗ trợ 9 event: welcomeOn, leaveOn, kickOn, blockOn, adminOn, settingOn, updateOn, newLinkOn, joinRequestOn. |
| `group.batch.update` | Cập nhật hàng loạt nhiều Box (Multi-Box) | `{"author_id": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "botOn": "bool?", "dlAuto": "bool?", "isSlientAll": "bool?", "anti": "object?", "events": "object?"}` | Áp dụng botOn, dlAuto, isSlientAll, 15 anti và 9 event cho danh sách groupIds hoặc toàn bộ box của acc Zalo chỉ trong 1 lần gọi. |
| `group.settings.copy` | Sao chép cấu hình từ Box này sang Box khác | `{"author_id": "string?", "fromGroupId": "string", "toGroupIds": "string[]?", "scopeAll": "bool?"}` | Copy toàn bộ botOn, dlAuto, isSlientAll, 15 anti và 9 event từ fromGroupId sang toGroupIds hoặc scopeAll. |
| `group.anti.toggle_all` | Bật/Tắt tất cả 15 lá chắn Anti | `{"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"}` | Áp dụng nhanh toàn bộ 15 lá chắn Anti theo nhóm (13 list + antiBadWord + testMode) cho 1 box hoặc toàn bộ box. |
| `group.events.toggle_all` | Bật/Tắt tất cả 9 sự kiện nhóm | `{"groupId": "string?", "scopeAll": "bool?", "enabled": "bool"}` | Welcome/Leave/Kick/Block/Admin/Setting/Update/NewLink/JoinRequest. |
| `group.badwords.update` | Cập nhật từ cấm (antiBadWord) | `{"groupId": "string", "words": "string[]\|string", "enabled": "bool?"}` | Ghi danh sách từ cấm cho nhóm và tuỳ chọn bật/tắt. |
| `group.sync` | Đồng bộ danh sách nhóm từ Zalo | `{"author_id": "string?"}` | Gọi fetchAllGroups + fetchGroupInfo để cập nhật cache nhóm. |
| `group.members.list` | Danh sách thành viên trong nhóm | `{"groupId": "string", "filter": "string?", "q": "string?", "limit": "int?"}` | Hỗ trợ filter (all, leaders, admins, blocked, top_chat), tìm kiếm và phân trang. |
| `group.members.sync` | Đồng bộ tên & avatar thành viên | `{"groupId": "string", "max_fetch": "int? (default 120)"}` | Lấy tên thành viên nhóm từ Zalo (tối đa max_fetch mỗi lần). |
| `group.chat.top` | Bảng xếp hạng chat | `{"groupId": "string?", "n": "int? (default 15)"}` | Top tương tác theo nhóm (nếu có groupId) hoặc toàn server. |
| `group.messages.list` | Lịch sử tin nhắn realtime trong Box | `{"author_id": "string?", "groupId": "string", "limit": "int? (default 80)"}` | Đọc tin nhắn đến/đi (in/out) của 1 box cụ thể từ JSON ring-buffer để hiển thị khung chat trực tiếp. |
| `group.commands.get` | Danh sách lệnh bật/tắt riêng theo Box | `{"author_id": "string?", "groupId": "string", "q": "string?"}` | Trả trạng thái từng lệnh trong 1 box (kết hợp status toàn cục và groupCommandsOff[groupId]). |
| `group.commands.toggle` | Bật/Tắt lệnh riêng cho 1 Box | `{"author_id": "string?", "groupId": "string", "name": "string?", "names": "string[]?", "all": "bool?", "enabled": "bool"}` | Cho phép bật/tắt 1 lệnh, danh sách names hoặc tất cả lệnh chỉ riêng trong box đã chọn. |
| `group.rules.get` | Xem luật nhóm ({prefix}luat) & chữ kèm ảnh Welcome | `{"author_id": "string?", "groupId": "string"}` | Đọc nội dung luật riêng của Box (Data-<uid>.json['groupRules'][groupId]), trạng thái bật lệnh luật, mẫu chữ kèm dưới ảnh Welcome và previewCaption đã thay biến. |
| `group.rules.set` | Cài đặt luật nhóm ({prefix}luat) & chữ kèm ảnh Welcome | `{"author_id": "string?", "groupId": "string?", "groupIds": "string[]?", "scopeAll": "bool?", "enabled": "bool?", "content": "string?", "welcomeCaptionEnabled": "bool?", "welcomeCaption": "string?", "clear": "bool?", "resetWelcome": "bool?"}` | Lưu luật riêng và mẫu chữ gửi kèm dưới ảnh Welcome cho 1 Box, nhiều groupIds hoặc scopeAll (tự đồng bộ Turso). Biến hỗ trợ: {mention}, {name}, {group}, {prefix}, {count}, {rules}. |
| `stats.reset` | Xoá thống kê đếm tin nhắn | `{"author_id": "string?"}` | Reset chat_count của bot. |

### `moderation` — Mute, ACL Bypass, Ngưỡng kick & Vi phạm (8 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `group.mute.list` | Xem danh sách cấm chat (mute) | `{"groupId": "string?"}` | Trả trạng thái isSlientAll và các UID đang bị mute trong nhóm. |
| `group.mute.set` | Khoá/Mở chat thành viên hoặc cả nhóm | `{"groupId": "string", "action": "string", "uid": "string?", "duration_sec": "int? (0=vĩnh viễn)"}` | action: mute \| unmute \| mute_all \| unmute_all. |
| `group.acl.list` | Danh sách miễn trừ Anti (ACL) | `{"author_id": "string?"}` | Trả toàn bộ UID đang có quyền bypass anti. |
| `group.acl.set` | Cấp/Thu hồi miễn trừ Anti (ACL) | `{"uid": "string", "action": "grant\|revoke", "flag": "bypass?"}` | action: grant \| revoke, flag mặc định bypass. |
| `anti.threshold.get` | Xem ngưỡng kick Anti | `{"author_id": "string?"}` | Trả kickThreshold mặc định và moduleThresholds cho từng module. |
| `anti.threshold.set` | Đặt ngưỡng kick Anti | `{"threshold": "int 1..50", "module": "string?", "applyAll": "bool?"}` | Đặt số lần vi phạm trước khi kick (1..50), theo từng module hoặc applyAll=true. |
| `group.violations.list` | Xem dữ liệu vi phạm Anti | `{"groupId": "string?"}` | Trả antiViolations và dailyViolations theo nhóm hoặc tổng hợp. |
| `group.violations.clear` | Xoá vi phạm Anti | `{"groupId": "string?", "uid": "string?", "module": "string?", "all": "bool?"}` | Xoá vi phạm của 1 user, 1 module, 1 nhóm hoặc all=true. |

### `user` — Tìm User, Bạn bè & Phân quyền (4 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `global.settings.update` | Cập nhật cài đặt toàn cục bot | `{"privateChatOff": "bool?", "ghostStatus": "bool?", "undoMode": "bool?", "autoAcceptFriend": "bool?", "prefix": "string?", "adminBot": "string[]?"}` | privateChatOff, ghostStatus, undoMode, autoAcceptFriend, adminBot, highAdmin, prefix. |
| `user.role.action` | Cấp/Gỡ quyền Admin hoặc chặn user | `{"uid": "string", "action": "string", "compact": "bool?"}` | action: add_admin \| remove_admin \| add_high_admin \| remove_high_admin \| add_dev \| remove_dev \| block_bot \| unblock_bot \| add_dontcare \| remove_dontcare. |
| `user.search` | Tìm kiếm người dùng theo TÊN (không dấu) hoặc UID | `{"author_id": "string?", "q": "string", "groupId": "string?", "limit": "int? (default 30)"}` | Quét members_cache, cache runtime, groups_cache, web_checkin_users và các danh sách quyền/ACL; trả về tên, avatar, nhóm, webId và cờ quyền. |
| `user.friends.sync` | Đồng bộ danh sách bạn bè Zalo vào cache tìm tên | `{"author_id": "string?"}` | Gọi fetchAllFriends() để nạp tên thật & avatar vào members_cache_<uid>.json và đồng bộ lên Turso. |

### `checkin` — Điểm danh Web (sangdev.online) (5 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `checkin.config.get` | Xem cấu hình điểm danh web sangdev.online | `{}` | Trả api_base, enabled, has_token, token_preview (đã che), fixed_amount, streak_rewards, daily_limit=1, số user liên kết & đã điểm danh hôm nay. |
| `checkin.config.update` | Set Token / Cấu hình điểm danh web (sangdev.online) | `{"enabled": "bool?", "api_base": "string?", "auth_token": "string?", "clear_token": "bool?", "fixed_amount": "int\|null?", "streak_rewards": "int[]\|string?", "description_template": "string?"}` | Cập nhật auth_token (JWT hoặc sk_...), api_base, enabled, fixed_amount (null = chuỗi 7 ngày), streak_rewards; tự đồng bộ ngay lên Turso (giới hạn cứng 1 lần/ngày VN). |
| `checkin.test` | Kiểm tra Token điểm danh web | `{"web_id": "int? (default 1)"}` | Gọi /api/admin/users/{web_id}/inspect trên sangdev.online để xác nhận token còn hoạt động. |
| `checkin.users.list` | Danh sách user liên kết & điểm danh web | `{"author_id": "string?", "q": "string?"}` | Hỗ trợ tìm theo tên/UID/web_id không dấu; hiển thị trạng thái checked_today (VN UTC+7), streak và tổng tiền. |
| `checkin.users.manage` | Quản lý user điểm danh web | `{"action": "unlink\|reset_today", "zalo_uid": "string?", "web_id": "string?"}` | action: unlink (huỷ liên kết web) hoặc reset_today (cho phép điểm danh lại trong ngày). |

### `adv` — Quảng cáo tự động (ADV riêng từng Acc) (5 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `adv.get` | Xem cấu hình ADV riêng từng Acc Zalo | `{"author_id": "string?"}` | Lưu tách biệt theo từng author_id (adv_<uid>.json + đồng bộ Turso adv:<uid>). |
| `adv.update` | Cập nhật ADV riêng cho 1 Acc Zalo | `{"author_id": "string?", "on": "bool?", "text_enabled": "bool?", "interval_min": "int?", "content": "string?", "mode": "allow\|blacklist?", "card": "object?", "compact": "bool?"}` | Bật/tắt ADV, text_enabled, interval_min (5..1440), nội dung, mode allow/blacklist, danh thiếp card. |
| `adv.groups.list` | Danh sách nhóm ADV riêng của Acc Zalo | `{"author_id": "string?", "q": "string?"}` | Trả trạng thái allow/disable của từng nhóm thuộc acc chỉ định. |
| `adv.groups.update` | Chọn nhóm gửi ADV riêng cho Acc Zalo | `{"author_id": "string?", "groupId": "string?", "allowed": "bool?", "selectAll": "bool?", "clearAll": "bool?", "mode": "allow\|blacklist?"}` | Chọn từng nhóm, selectAll, clearAll hoặc đổi mode allow/blacklist cho từng acc. |
| `adv.broadcast` | Gửi quảng cáo ngay (riêng Acc Zalo) | `{"author_id": "string?"}` | Kích hoạt 1 lượt gửi ADV cho đúng acc author_id. |

### `bg` — Ảnh nền (BG riêng từng Acc / Chung) (3 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `bg.get` | Xem ảnh nền (riêng Acc hoặc chung) | `{"author_id": "string?", "scope": "auto\|account\|global?", "include_preview": "bool?"}` | Hỗ trợ scope: auto \| account \| global kèm author_id. |
| `bg.set` | Đặt ảnh nền (riêng Acc hoặc chung) | `{"author_id": "string?", "scope": "account\|global?", "image_b64": "string?", "image_url": "string?"}` | Truyền author_id + scope='account' để đặt nền riêng cho 1 acc Zalo, hoặc scope='global' cho tất cả. |
| `bg.reset` | Xoá ảnh nền (riêng Acc hoặc chung) | `{"author_id": "string?", "scope": "account\|global?"}` | Đưa nền acc hoặc nền chung về mặc định. |

### `icon` — Auto-react, Icon & Sticker (5 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `icon.settings.get` | Xem cài đặt auto-react & rep-react | `{"author_id": "string?"}` | Trả cmdAutoReact, cmdReactIcon, repReact config. |
| `icon.settings.update` | Cập nhật auto-react & rep-react | `{"cmdAutoReact": "bool?", "cmdReactIcon": "string?", "enabled": "bool?", "chance": "int 0..100?"}` | Đổi icon phản hồi lệnh (mặc định /-thanks), tỉ lệ và danh sách icon rep-react. |
| `zalo.react` | Thả icon vào tin nhắn | `{"threadId": "string", "msgId": "string", "cliMsgId": "string", "icon": "string?", "threadType": "GROUP\|USER?"}` | Thả reaction (alias: zalo.icon). Hỗ trợ count 1..10. |
| `zalo.icon` | Thả icon vào tin nhắn (alias của zalo.react) | `{"threadId": "string", "msgId": "string", "cliMsgId": "string", "icon": "string?", "count": "int 1..10?", "threadType": "GROUP\|USER?"}` | Alias đầy đủ của op zalo.react — hỗ trợ count 1..10, dùng đúng bot_id/author_id nếu truyền. |
| `zalo.sticker` | Gửi sticker Zalo | `{"threadId": "string", "stickerId": "int", "cateId": "int", "threadType": "GROUP\|USER?"}` | Gửi sticker theo stickerId và cateId. |

### `zalo` — Gửi tin & Gọi Zalo API (3 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `zalo.send` | Gửi tin nhắn Zalo | `{"threadId": "string", "threadType": "GROUP\|USER", "text": "string", "bot_id": "string?"}` | Gửi tin nhắn text tới nhóm hoặc người dùng. |
| `zalo.account` | Thông tin tài khoản Zalo bot | `{"bot_id": "string?"}` | Gọi fetchAccountInfo của bot đang chọn. |
| `zalo.call` | Gọi method Zalo (theo allowlist) | `{"method": "string", "args": "array?", "kwargs": "object?", "bot_id": "string?"}` | Chỉ cho phép các method an toàn trong _ALLOWED_ZALO_METHODS. |

### `data` — JSON Ring-buffer & Logs (4 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `data.list` | Đọc lịch sử traffic JSON store | `{"limit": "int?", "dir": "string?", "kind": "string?"}` | Lọc theo dir (in/out/ev/ws), kind và limit. |
| `data.stats` | Thống kê dung lượng JSON store | `{}` | Trả số lượng bản ghi, bytes và bộ đếm in/out/ev/ws. |
| `data.clear` | Xoá toàn bộ JSON ring-buffer | `{}` | Làm trống ws_store.json. |
| `logs.get` | Đọc log gateway gần nhất | `{"limit": "int?"}` | Trả tối đa 150 dòng log nội bộ. |

### `session` — Backup & Khôi phục Session (2 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `session.export` | Xuất backup SESSION_JSON_B64 | `{"password": "string (required)"}` | Yêu cầu xác thực lại mật khẩu quản trị (có rate limit). Trả {b64, count} chứa toàn bộ login.json mã hoá Base64 để khôi phục hoặc chuyển host. |
| `session.import` | Nhập lại session JSON / Base64 | `{"b64": "string\|object (JSON hoặc Base64)", "start": "bool? (default true)"}` | Khôi phục danh sách tài khoản Zalo hợp lệ (có imei + zpw_sek), ghi login.json + Turso và tuỳ chọn tự khởi chạy. Trả {imported, started}. |

### `system` — Sức khoẻ hệ thống, Cache & Turso (3 ops)

| Op | Tiêu đề | Tham số `d` | Mô tả |
| --- | --- | --- | --- |
| `system.health` | Chẩn đoán sức khoẻ chi tiết | `{}` | Trả trạng thái từng bot (listening, last_rx_ago_s, prefix, commands_count), RSS RAM, Python version. |
| `system.cache.clear` | Xoá cache ảnh/settings & GC RAM | `{"max_age_sec": "int? (default 1800)"}` | Giải phóng globalBg cache, settings cache, file tạm cũ và gọi gc.collect(). |
| `system.turso.sync` | Đồng bộ ngay với Turso DB | `{"action": "flush\|push?"}` | action: flush (đẩy hàng đợi) hoặc push (đẩy toàn bộ login.json + Data-<uid>.json lên bảng zbot_kv). |
