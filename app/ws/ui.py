INDEX_HTML = r"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>zBot WS Control — Multi-Account &amp; Anti</title>
<style>
:root{--bg:#090d16;--card:#111827;--bd:#1f2937;--ac:#22d3ee;--ok:#10b981;--warn:#f59e0b;--err:#ef4444;--tx:#e5e7eb;--mu:#9ca3af;--sw:#334155}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--tx);font:13px/1.45 system-ui,-apple-system,sans-serif;padding:12px}
.wrap{max-width:1200px;margin:0 auto;display:grid;gap:12px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:10px 14px}
.acctBar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:linear-gradient(90deg,#0f172a,#111827);border:1px solid #1e3a5f;border-radius:10px;padding:8px 14px}
.brand{font-weight:700;font-size:15px;display:flex;align-items:center;gap:8px}
.dot{width:9px;height:9px;border-radius:50%;background:var(--err);display:inline-block}
.dot.on{background:var(--ok);box-shadow:0 0 8px var(--ok)}
.pills{display:flex;flex-wrap:wrap;gap:6px;font-size:12px;color:var(--mu);align-items:center}
.pill{background:#0b1220;border:1px solid var(--bd);padding:3px 8px;border-radius:999px}
.pill b{color:var(--tx)}
.tabs{display:flex;flex-wrap:wrap;gap:6px;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:6px}
.tabBtn{background:transparent;color:var(--mu);border:1px solid transparent;border-radius:7px;padding:7px 14px;font-size:13px;font-weight:600;cursor:pointer}
.tabBtn:hover{color:var(--tx);border-color:var(--bd)}
.tabBtn.active{background:var(--ac);color:#041016;border-color:var(--ac)}
.tabPane{display:none;gap:12px}
.tabPane.active{display:grid}
.grid{display:grid;grid-template-columns:320px 1fr;gap:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:12px}
@media(max-width:780px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:10px}
.card h3{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--ac);display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;align-items:center}
.qrbox{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}
.qrbox img{width:220px;height:220px;background:#fff;padding:6px;border-radius:10px;object-fit:contain;display:none}
.qrph{width:220px;height:220px;border:1px dashed var(--bd);border-radius:10px;display:flex;align-items:center;justify-content:center;color:var(--mu);padding:16px}
.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
button{background:#1e293b;color:var(--tx);border:1px solid var(--bd);border-radius:7px;padding:6px 10px;font-size:12px;cursor:pointer}
button:hover{border-color:var(--ac)}
button.p{background:var(--ac);color:#041016;border-color:var(--ac);font-weight:600}
button.d{background:#3b141a;color:#fca5a5;border-color:#7f1d1d}
button.g{background:#0d2f24;color:#6ee7b7;border-color:#065f46}
button.w{background:#3b2f0b;color:#fde68a;border-color:#92400e}
button.sm{padding:4px 8px;font-size:11.5px}
input,select,textarea{background:#0b1220;color:var(--tx);border:1px solid var(--bd);border-radius:7px;padding:6px 8px;font:12px ui-monospace,monospace}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 5px;border-bottom:1px solid var(--bd);vertical-align:middle}
th{color:var(--mu);font-weight:600}
.feed{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:8px;max-height:220px;overflow:auto;font:11.5px/1.4 ui-monospace,monospace;display:flex;flex-direction:column;gap:4px}
.fi{border-bottom:1px solid #162032;padding-bottom:3px;word-break:break-word}
.tag{display:inline-block;padding:1px 6px;border-radius:4px;font-size:10px;margin-right:4px;background:#1f2937;color:#cbd5e1}
.t-in{color:#38bdf8}.t-out{color:#34d399}.t-ev{color:#fbbf24}.t-ws{color:#c084fc}
.ok{color:var(--ok)}.warn{color:var(--warn)}.err{color:var(--err)}.mu{color:var(--mu)}
pre{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:10px;max-height:250px;overflow:auto;font:11.5px/1.45 ui-monospace,monospace;white-space:pre-wrap;word-break:break-word}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:#0b1220;border:1px solid var(--bd);color:var(--mu);border-radius:999px;padding:4px 10px;font-size:11.5px;cursor:pointer}
.chip.active{background:var(--ac);border-color:var(--ac);color:#041016;font-weight:600}
/* Toggle Switches */
.swGrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:8px}
.swCard{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#0b1220;border:1px solid var(--bd);border-radius:9px;padding:9px 11px;transition:border-color .15s}
.swCard.on{border-color:#065f46;background:#081c18}
.swInfo{display:flex;flex-direction:column;gap:2px;min-width:0}
.swTitle{font-size:12.5px;font-weight:600;color:var(--tx)}
.swDesc{font-size:11px;color:var(--mu)}
.sw{position:relative;display:inline-block;width:40px;height:22px;flex-shrink:0}
.sw input{opacity:0;width:0;height:0;position:absolute}
.sw span{position:absolute;inset:0;background:var(--sw);border-radius:999px;cursor:pointer;transition:background .18s}
.sw span::before{content:"";position:absolute;width:16px;height:16px;left:3px;top:3px;background:#fff;border-radius:50%;transition:transform .18s}
.sw input:checked + span{background:var(--ok)}
.sw input:checked + span::before{transform:translateX(18px)}
.kv{display:grid;grid-template-columns:130px 1fr auto;gap:8px;align-items:center;padding:6px 8px;background:#0b1220;border:1px solid var(--bd);border-radius:7px;font-size:12px}
.kv code{color:var(--ac);word-break:break-all}
.opList{display:grid;gap:8px;max-height:460px;overflow:auto;padding-right:4px}
.opItem{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:9px 10px;display:flex;flex-direction:column;gap:4px}
.opHead{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between}
.opName{font:700 12.5px ui-monospace,monospace;color:var(--ac)}
.cmdList{max-height:300px;overflow:auto;border:1px solid var(--bd);border-radius:8px;background:#0b1220}
.cmdRow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;padding:5px 8px;border-bottom:1px solid #162032;font-size:12px}
.multiPanel{background:#08101c;border:1px dashed #1e3a5f;border-radius:9px;padding:10px;display:none;flex-direction:column;gap:8px}
.multiPanel.open{display:flex}
.boxList{max-height:150px;overflow:auto;display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:4px}
.boxItem{display:flex;gap:6px;align-items:center;padding:4px 6px;border-radius:6px;background:#0b1220;border:1px solid var(--bd);font-size:11.5px;cursor:pointer}
.av{width:28px;height:28px;border-radius:50%;object-fit:cover;background:#1f2937}
.boxLayout{display:grid;grid-template-columns:300px 1fr;gap:12px;align-items:start}
@media(max-width:860px){.boxLayout{grid-template-columns:1fr}}
.boxSideList{max-height:580px;overflow:auto;display:flex;flex-direction:column;gap:5px;padding-right:2px}
.boxRow{display:flex;align-items:center;justify-content:space-between;gap:8px;background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:7px 9px;cursor:pointer;transition:border-color .15s,background .15s}
.boxRow:hover{border-color:#334155}
.boxRow.active{border-color:var(--ac);background:#0c1d2e}
.boxRowMain{min-width:0;flex:1;display:flex;flex-direction:column;gap:2px}
.boxRowTitle{font-size:12.5px;font-weight:600;color:var(--tx);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.boxRowMeta{font-size:11px;color:var(--mu);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.subTabs{display:flex;flex-wrap:wrap;gap:6px;border-bottom:1px solid var(--bd);padding-bottom:8px}
.subTab{background:#0b1220;color:var(--mu);border:1px solid var(--bd);border-radius:7px;padding:5px 11px;font-size:12px;font-weight:600;cursor:pointer}
.subTab.active{background:var(--ac);color:#041016;border-color:var(--ac)}
.subPane{display:none;flex-direction:column;gap:10px}
.subPane.active{display:flex}
.warnBanner{background:#2f2207;border:1px solid #92400e;color:#fde68a;border-radius:8px;padding:8px 10px;font-size:12px}
.chatLog{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:10px;height:310px;overflow:auto;display:flex;flex-direction:column;gap:6px}
.chatBubble{max-width:85%;padding:6px 10px;border-radius:10px;font-size:12.5px;line-height:1.35;word-break:break-word}
.chatBubble.in{align-self:flex-start;background:#162032;border:1px solid #243249}
.chatBubble.out{align-self:flex-end;background:#083029;border:1px solid #065f46}
.chatMeta{font-size:10.5px;color:var(--mu);margin-bottom:2px}
.pvCard{background:linear-gradient(180deg,#0a1220,#080f1a);border:1px solid #1e3a5f;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:8px}
.pvHead{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;font-size:11.5px;color:var(--ac)}
.pvChat{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:8px}
.pvUser{align-self:flex-end;background:#1e3a5f;color:#e0f2fe;padding:6px 10px;border-radius:10px;font-size:12px;position:relative;max-width:80%}
.pvReact{display:inline-flex;align-items:center;gap:3px;background:#0f172a;border:1px solid var(--bd);border-radius:999px;padding:1px 6px;font-size:11px;margin-left:6px}
.pvBot{align-self:flex-start;background:#162032;border:1px solid #243249;padding:8px 11px;border-radius:10px;max-width:92%;line-height:1.45;word-break:break-word}
.pvMention{color:#60a5fa;font-size:12px;font-weight:600;margin-bottom:2px}
.pvTitle{display:inline-block;color:#15a85f}
.pvBody{display:block;color:#e5e7eb;margin-top:2px}
.pvBadges{display:flex;flex-wrap:wrap;gap:5px}
.pvBadge{font-size:10.5px;padding:2px 7px;border-radius:999px;background:#0f172a;border:1px solid var(--bd);color:var(--mu)}
.pvBadge.on{border-color:#065f46;color:#6ee7b7;background:#081c18}
.pvBadge.warn{border-color:#92400e;color:#fde68a;background:#2f2207}
.gate{position:fixed;inset:0;background:radial-gradient(circle at top,#111d33,#090d16 65%);display:flex;align-items:center;justify-content:center;padding:16px;z-index:99}
.gateCard{width:100%;max-width:360px;background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:24px;display:flex;flex-direction:column;gap:12px;box-shadow:0 20px 60px rgba(0,0,0,.5)}
.gateCard h2{font-size:18px;color:var(--tx);display:flex;align-items:center;gap:8px}
.gateCard label{display:flex;flex-direction:column;gap:5px;font-size:12px;color:var(--mu)}
.gateCard input{padding:9px 10px;font-size:13px;font-family:inherit}
.gateErr{color:#fca5a5;font-size:12px;min-height:16px}
</style>
</head>
<body>
<div id="loginGate" class="gate">
  <form id="loginForm" class="gateCard">
    <h2><span class="dot on"></span>zBot Control Panel</h2>
    <div class="mu" style="font-size:12px">Chỉ hỗ trợ đăng nhập quản trị (không có đăng ký).</div>
    <label>Email
      <input id="loginEmail" type="email" autocomplete="username" placeholder="email@example.com" required>
    </label>
    <label>Mật khẩu
      <input id="loginPass" type="password" autocomplete="current-password" placeholder="Nhập mật khẩu" required>
    </label>
    <div id="loginErr" class="gateErr"></div>
    <button id="loginBtn" type="submit" class="p" style="padding:9px 12px;font-size:13px">Đăng nhập</button>
  </form>
</div>

<div id="appWrap" class="wrap" style="display:none">
  <div class="bar">
    <div class="brand"><span id="dot" class="dot"></span>zBot WS Gateway <span id="conn" class="mu">Connecting...</span></div>
    <div class="pills">
      <span class="pill">RAM <b id="ram">-</b> MB</span>
      <span class="pill">Up <b id="up">-</b></span>
      <span class="pill">WS <b id="wsc">-</b></span>
      <span class="pill">Bots <b id="botsN">-</b></span>
      <span class="pill">JSON <b id="jsz">-</b> KB (<b id="jcnt">-</b>)</span>
      <span class="pill">KA <b id="ka">-</b></span>
      <span class="pill">DB <b id="dbSt">-</b></span>
      <span class="pill" id="userPill" style="display:none"><b id="userEmail"></b></span>
      <button id="btnWebLogout" class="d" style="padding:3px 9px;border-radius:999px">Đăng xuất Web</button>
    </div>
  </div>

  <!-- ACTIVE ZALO ACCOUNT CONTEXT BAR -->
  <div class="acctBar">
    <div class="row">
      <b style="color:var(--ac)">Đang cấu hình Acc Zalo:</b>
      <select id="activeBot" style="min-width:240px;font-weight:600"><option value="">Chưa có tài khoản Zalo</option></select>
      <span id="acctBadge" class="pill mu">Riêng từng tài khoản (ADV / BG / Nhóm / Anti / Event)</span>
    </div>
    <div class="row">
      <button id="btnCopyAcctToggle" class="sm w">Copy cấu hình sang Acc khác</button>
    </div>
  </div>
  <div id="copyAcctPanel" class="multiPanel">
    <div class="row">
      <span class="mu">Sao chép từ Acc hiện tại sang Acc đích:</span>
      <select id="copyDstBot" style="min-width:220px"></select>
      <label class="row"><input id="cpGlobal" type="checkbox" checked> Cài đặt chung</label>
      <label class="row"><input id="cpStyle" type="checkbox" checked> Style chữ</label>
      <label class="row"><input id="cpTh" type="checkbox" checked> Ngưỡng Anti</label>
      <label class="row"><input id="cpAdv" type="checkbox" checked> ADV</label>
      <label class="row"><input id="cpAcl" type="checkbox"> ACL Bypass</label>
      <button id="btnCopyAcctDo" class="sm p">Thực hiện Copy</button>
    </div>
  </div>

  <div class="tabs">
    <button class="tabBtn active" data-tab="control">Điều khiển &amp; QR</button>
    <button class="tabBtn" data-tab="groups">Quản lý Box &amp; Anti</button>
    <button class="tabBtn" data-tab="features">Tính năng &amp; Lệnh Bot</button>
    <button class="tabBtn" data-tab="docs">API Docs &amp; Kết nối</button>
  </div>

  <!-- TAB 1: CONTROL & QR -->
  <div id="tab-control" class="tabPane active">
    <div class="grid">
      <div class="card">
        <h3>QR Login <span id="qst" class="mu">idle</span></h3>
        <div class="qrbox">
          <img id="qrimg" alt="QR Code">
          <div id="qrph" class="qrph">Đang chờ mã QR qua WebSocket...</div>
          <div id="qmsg" class="mu">Không cần cookie sẵn</div>
        </div>
        <div class="row" style="justify-content:center">
          <button id="btnQrStart" class="p">+ Thêm / Quét QR Zalo</button>
          <button id="btnQrCancel">Huỷ QR</button>
          <button id="btnLogoutAll" class="d">Xoá hết Zalo</button>
          <button id="btnExportSession">Backup</button>
        </div>
      </div>

      <div style="display:grid;gap:12px">
        <div class="card">
          <h3>Danh sách Bot Zalo (Đa tài khoản) <button id="btnBotRefresh">Làm mới</button></h3>
          <div style="overflow:auto">
            <table>
              <thead><tr><th>Tên</th><th>UID</th><th>Prefix</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
              <tbody id="botRows"><tr><td colspan="5" class="mu">Chưa có bot nào</td></tr></tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <h3>Gửi API Zalo qua WebSocket</h3>
          <div class="row">
            <input id="tid" placeholder="threadId" style="width:150px">
            <select id="ttype"><option value="GROUP">GROUP</option><option value="USER">USER</option></select>
            <input id="msg" placeholder="Nội dung tin nhắn..." style="flex:1;min-width:140px">
            <button id="btnSendZalo" class="p">Gửi</button>
          </div>
          <div class="row">
            <input id="method" placeholder="method (vd: fetchAccountInfo)" style="width:210px">
            <input id="kwargs" placeholder='{"uid":"..."} JSON' style="flex:1;min-width:140px">
            <button id="btnCallZalo">Gọi API</button>
          </div>
          <pre id="apiOut" style="max-height:130px">Kết quả API sẽ hiện ở đây...</pre>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3>Quảng cáo (ADV) — Riêng Acc: <span id="advAcctName" style="color:var(--ok)">-</span>
          <span class="row">
            <button id="btnLoadAdv" class="sm">Tải</button>
            <button id="btnAdvBroadcast" class="sm g">Gửi ngay</button>
          </span>
        </h3>
        <div class="swGrid" style="grid-template-columns:repeat(3,1fr)">
          <div class="swCard" id="scAdvOn"><div class="swInfo"><span class="swTitle">Bật ADV</span></div><label class="sw"><input id="advOn" type="checkbox"><span></span></label></div>
          <div class="swCard" id="scAdvTxt"><div class="swInfo"><span class="swTitle">Gửi Text</span></div><label class="sw"><input id="advTextOn" type="checkbox"><span></span></label></div>
          <div class="swCard" id="scAdvCard"><div class="swInfo"><span class="swTitle">Gửi Card</span></div><label class="sw"><input id="advCardOn" type="checkbox"><span></span></label></div>
        </div>
        <div class="row">
          <span class="mu">Chu kỳ (phút):</span>
          <input id="advInt" type="number" min="5" max="1440" value="60" style="width:76px">
          <select id="advMode"><option value="blacklist">Tất cả trừ nhóm tắt</option><option value="allow">Chỉ nhóm được chọn</option></select>
        </div>
        <textarea id="advText" rows="2" placeholder="Nội dung text quảng cáo riêng cho acc này..."></textarea>
        <div class="row">
          <input id="advCardUid" placeholder="UID Card" style="flex:1;min-width:110px">
          <input id="advCardPhone" placeholder="SĐT / text card" style="flex:1;min-width:110px">
        </div>
        <input id="advCardMsg" placeholder="Chữ gửi kèm ngay sau danh thiếp..." style="width:100%">
        <button id="btnSaveAdv" class="p">Lưu ADV cho Acc đang chọn</button>
        <div class="row" style="justify-content:space-between;margin-top:2px">
          <span class="mu" id="advGrpSt">Sẽ gửi tới: -</span>
          <span class="row">
            <button id="btnSyncAdvGroups" class="sm p">Đồng bộ nhóm</button>
            <button id="btnLoadAdvGroups" class="sm">Tải DS</button>
            <button id="btnAdvAllOn" class="sm g">Chọn hết</button>
            <button id="btnAdvAllOff" class="sm d">Bỏ hết</button>
          </span>
        </div>
        <div id="advGrpSearchWrap" style="display:block">
          <input id="advGrpSearch" placeholder="Tìm nhóm ADV theo tên (không dấu)..." style="width:100%">
        </div>
        <div id="advGrpBox" class="feed" style="max-height:145px;display:flex"><div class="mu">Đang tải danh sách nhóm ADV...</div></div>
      </div>

      <div class="card">
        <h3>Ảnh nền (Set BG) <span id="bgSt" class="mu">default</span></h3>
        <div class="row">
          <select id="bgScope" style="flex:1">
            <option value="account">Riêng Acc Zalo đang chọn</option>
            <option value="global">Chung cho tất cả Acc</option>
          </select>
        </div>
        <input id="bgFile" type="file" accept="image/png,image/jpeg,image/webp">
        <div class="row">
          <button id="btnUploadBg" class="p">Đặt nền</button>
          <button id="btnResetBg" class="d">Xoá nền</button>
          <button id="btnLoadBg">Kiểm tra</button>
        </div>
        <img id="bgPrev" style="max-height:95px;border-radius:6px;object-fit:cover;display:none" alt="BG">
      </div>

      <div class="card">
        <h3>Bật/Tắt API (WS) &amp; Icon
          <button id="apiMasterBtn" class="g">API: BẬT</button>
        </h3>
        <div id="apiGrpBox" class="row"></div>
        <div class="swCard" id="scCmdReact">
          <div class="swInfo"><span class="swTitle">Auto-react icon khi có lệnh</span><span class="swDesc">Chạy nền không làm chậm lệnh</span></div>
          <label class="sw"><input id="cmdReactOn" type="checkbox"><span></span></label>
        </div>
        <div class="row">
          <input id="cmdReactIcon" value="/-thanks" style="width:105px" placeholder="/-thanks">
          <button id="btnSaveIconCfg">Lưu icon</button>
        </div>
        <div class="row">
          <input id="rTid" placeholder="threadId" style="width:105px">
          <input id="rMid" placeholder="msgId" style="width:88px">
          <input id="rCid" placeholder="cliMsgId" style="width:88px">
          <input id="rIcon" value="/-heart" style="width:76px">
          <button id="btnSendIcon" class="p">Thả icon</button>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>Lưu lượng WebSocket &amp; JSON Store
        <span class="row">
          <button id="liveBtn">Live: TẮT</button>
          <button id="btnLoadStore">Tải JSON</button>
          <button id="btnClearStore" class="d">Xoá JSON</button>
        </span>
      </h3>
      <div id="feed" class="feed"><div class="mu">Chưa có dữ liệu...</div></div>
    </div>
  </div>

  <!-- TAB 2: QUAN LY BOX & ANTI (2-COLUMN WORKSPACE) -->
  <div id="tab-groups" class="tabPane">
    <div class="boxLayout">
      <!-- LEFT COLUMN: BOX PICKER -->
      <div class="card">
        <h3>Danh sách Box
          <span class="row">
            <button id="btnSysSyncGroups" class="sm p">Đồng bộ Box</button>
            <button id="btnMultiBoxToggle" class="sm w">Multi-Box</button>
          </span>
        </h3>
        <div class="chips" id="boxFilterChips">
          <button class="chip" data-bf="listening">Đang lắng nghe (<span id="bfListenCnt">0</span>)</button>
          <button class="chip active" data-bf="all">Tất cả Box (<span id="bfAllCnt">0</span>)</button>
        </div>
        <div class="row">
          <input id="grpFilter" placeholder="Tìm box theo tên (không dấu) hoặc ID..." style="flex:1;min-width:160px">
          <button id="btnGrpListLoad" class="sm">Tải</button>
        </div>
        <div id="boxListSide" class="boxSideList"><div class="mu">Chưa có box nào — bấm "Đồng bộ Box".</div></div>
      </div>

      <!-- RIGHT COLUMN: SELECTED BOX WORKSPACE -->
      <div class="card">
        <h3>
          <span id="selBoxTitle">Chọn 1 Box bên trái để quản lý</span>
          <span class="row">
            <label class="row" style="font-size:11.5px;text-transform:none;letter-spacing:0;color:var(--tx)">
              <span>Lắng nghe Box này</span>
              <label class="sw"><input id="gfBotOn" type="checkbox"><span></span></label>
            </label>
          </span>
        </h3>
        <div class="row" style="justify-content:space-between">
          <span id="featGrpMeta" class="mu">Chưa chọn box</span>
          <select id="featGrpSel" style="display:none"><option value=""></option></select>
        </div>

        <div id="multiBoxPanel" class="multiPanel">
          <div class="row" style="justify-content:space-between">
            <span><b>Multi-Box:</b> <span id="multiCnt" class="ok">0 box</span> đã chọn</span>
            <span class="row">
              <button id="btnMultiSelAll" class="sm g">Chọn hết</button>
              <button id="btnMultiClear" class="sm">Bỏ chọn</button>
              <button id="btnAntiMultiOn" class="sm w">Bật Anti cơ bản</button>
              <button id="btnMultiCopy" class="sm p">Copy cấu hình Box đang xem</button>
            </span>
          </div>
          <div id="multiBoxList" class="boxList" style="display:none"></div>
        </div>

        <div class="subTabs" id="boxSubTabs">
          <button class="subTab active" data-st="chat">Chat Box</button>
          <button class="subTab" data-st="anti">15 Anti &amp; 9 Event</button>
          <button class="subTab" data-st="cmds">Lệnh Box này</button>
          <button class="subTab" data-st="members">Thành viên</button>
        </div>

        <!-- SUB-TAB: CHAT -->
        <div id="sub-chat" class="subPane active">
          <div class="row" style="justify-content:space-between">
            <span class="mu">Tin nhắn đến &amp; đi realtime của box đang chọn</span>
            <button id="btnChatReload" class="sm">Tải lịch sử</button>
          </div>
          <div id="chatLog" class="chatLog"><div class="mu">Chọn 1 box bên trái để xem &amp; nhắn tin trực tiếp...</div></div>
          <div class="row">
            <input id="boxChatInput" placeholder="Nhập tin nhắn gửi vào box (Enter để gửi)..." style="flex:1;min-width:180px">
            <button id="btnBoxChatSend" class="p">Gửi</button>
          </div>
          <div class="row">
            <span class="mu">Gửi nhanh icon:</span>
            <button class="sm" data-quick-txt="👍">👍</button>
            <button class="sm" data-quick-txt="❤️">❤️</button>
            <button class="sm" data-quick-txt="/-thanks">/-thanks</button>
            <button class="sm" data-quick-txt="OK">OK</button>
          </div>
        </div>

        <!-- SUB-TAB: 15 ANTI & 9 EVENTS -->
        <div id="sub-anti" class="subPane">
          <div id="antiListenWarn" class="warnBanner" style="display:none">
            Box này chưa bật lắng nghe — toàn bộ 15 lá chắn Anti sẽ KHÔNG hoạt động cho tới khi bạn bật công tắc <b>"Lắng nghe Box này"</b> ở trên (hoặc gõ <code>,bot on</code> trong nhóm Zalo).
          </div>
          <div class="swGrid" style="grid-template-columns:repeat(auto-fill,minmax(200px,1fr))">
            <div class="swCard" id="scDlAuto"><div class="swInfo"><span class="swTitle">Tự động tải Link</span><span class="swDesc">dlAuto TikTok, YT...</span></div><label class="sw"><input id="gfDlAuto" type="checkbox"><span></span></label></div>
            <div class="swCard" id="scMuteAll"><div class="swInfo"><span class="swTitle">Khoá chat nhóm</span><span class="swDesc">isSlientAll</span></div><label class="sw"><input id="gfMuteAll" type="checkbox"><span></span></label></div>
          </div>
          <div class="row" style="justify-content:space-between">
            <b style="color:var(--ac)">15 Lá Chắn Anti (chỉ áp dụng box đang lắng nghe)</b>
            <span class="row">
              <button id="btnAntiAllOn" class="sm g">Bật hết Anti</button>
              <button id="btnAntiAllOff" class="sm d">Tắt hết Anti</button>
            </span>
          </div>
          <div id="antiGrid" class="swGrid"></div>
          <div class="row">
            <input id="gfBadWords" placeholder="Từ cấm (phân cách dấu phẩy): scam, lừa đảo..." style="flex:1;min-width:200px">
            <button id="btnSaveBw" class="p sm">Lưu từ cấm</button>
            <span class="mu">Ngưỡng kick:</span>
            <input id="antiThVal" type="number" min="1" max="50" value="7" style="width:62px">
            <button id="btnAntiThSave" class="sm">Lưu</button>
            <button id="btnAntiThAll" class="sm w">Áp all</button>
          </div>
          <div class="row">
            <button id="btnViolList" class="sm">Xem vi phạm Box</button>
            <button id="btnViolClearGrp" class="sm w">Xoá vi phạm Box</button>
            <button id="btnViolClearAll" class="sm d">Xoá tất cả vi phạm</button>
          </div>
          <div class="row" style="justify-content:space-between;margin-top:4px">
            <b style="color:var(--ac)">9 Thông Báo Sự Kiện Nhóm</b>
            <span class="row">
              <button id="btnEvAllOn" class="sm g">Bật hết Event</button>
              <button id="btnEvAllOff" class="sm d">Tắt hết Event</button>
            </span>
          </div>
          <div id="evGrid" class="swGrid"></div>
        </div>

        <!-- SUB-TAB: PER-BOX COMMANDS & RULES -->
        <div id="sub-cmds" class="subPane">
          <div id="boxRulesCard" class="pvCard">
            <div class="pvHead">
              <span>📜 Luật Nhóm (<span id="rulePfxLbl">,</span>luat) &amp; Chữ kèm ảnh Welcome</span>
              <span class="row" style="text-transform:none;letter-spacing:0;color:var(--tx)">
                <label class="row" style="font-size:11px"><span>Gửi chữ dưới ảnh Welcome</span><label class="sw"><input id="ruleWelOn" type="checkbox" checked><span></span></label></label>
                <label class="row" style="font-size:11px"><span>Bật lệnh luật</span><label class="sw"><input id="ruleEnabled" type="checkbox" checked><span></span></label></label>
              </span>
            </div>
            <textarea id="ruleContent" rows="3" placeholder="Nhập nội dung luật (nội quy) của box này...&#10;VD: 1. Không spam link bẩn&#10;2. Tôn trọng thành viên" style="width:100%"></textarea>
            <div class="row">
              <span class="mu" style="font-size:11.5px">Chữ kèm dưới ảnh Welcome:</span>
              <div id="ruleVarChips" class="chips">
                <button class="chip sm" data-rvar="{mention}">{mention}</button>
                <button class="chip sm" data-rvar="{name}">{name}</button>
                <button class="chip sm" data-rvar="{group}">{group}</button>
                <button class="chip sm" data-rvar="{prefix}">{prefix}</button>
                <button class="chip sm" data-rvar="{count}">{count}</button>
                <button class="chip sm" data-rvar="{rules}">{rules}</button>
              </div>
            </div>
            <input id="ruleWelCaption" value="Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat" placeholder="Mẫu chữ dưới ảnh Welcome..." style="width:100%">
            <div class="pvChat" style="padding:8px">
              <div class="mu" style="font-size:11px">[Ảnh Welcome Card — Thành viên mới]</div>
              <div id="ruleWelPreview" style="font-size:12px;color:var(--tx);white-space:pre-wrap"></div>
            </div>
            <div class="row">
              <button id="btnRuleSave" class="sm p">Lưu Luật &amp; Welcome</button>
              <button id="btnRuleDefault" class="sm">Mẫu mặc định</button>
              <button id="btnRuleClear" class="sm d">Xoá luật</button>
              <button id="btnRuleMulti" class="sm w">Áp cho Multi-Box</button>
              <button id="btnRuleTestSend" class="sm g">Gửi thử vào Box</button>
            </div>
          </div>
          <div class="row" style="justify-content:space-between">
            <input id="boxCmdSearch" placeholder="Tìm lệnh bật/tắt riêng cho box này..." style="flex:1;min-width:180px">
            <button id="btnBoxCmdLoad" class="sm">Tải lại</button>
            <button id="btnBoxCmdAllOn" class="sm g">Bật hết</button>
            <button id="btnBoxCmdAllOff" class="sm d">Tắt hết</button>
          </div>
          <div class="mu" id="boxCmdStat">Đang tắt riêng box này: 0 lệnh</div>
          <div id="boxCmdList" class="cmdList" style="max-height:300px"><div class="mu" style="padding:10px">Chọn box và bấm "Tải lại" để cấu hình lệnh riêng.</div></div>
        </div>

        <!-- SUB-TAB: MEMBERS -->
        <div id="sub-members" class="subPane">
          <div class="row" style="justify-content:space-between">
            <div id="memFilters" class="chips">
              <button class="chip active" data-mf="all">Tất cả</button>
              <button class="chip" data-mf="leaders">Trưởng/Phó</button>
              <button class="chip" data-mf="admins">Admin Bot</button>
              <button class="chip" data-mf="blocked">Bị chặn</button>
              <button class="chip" data-mf="top_chat">Top chat</button>
            </div>
            <span class="row">
              <button id="btnMemLoad" class="sm">Tải TV cache</button>
              <button id="btnMemSync" class="sm p">Tải tên TV box</button>
            </span>
          </div>
          <input id="memSearch" placeholder="Tìm thành viên theo tên hoặc UID..." style="width:100%">
          <div style="overflow:auto;max-height:340px">
            <table>
              <thead><tr><th>Thành viên</th><th>Vai trò</th><th>Tin nhắn</th><th>Quyền Bot</th><th>Thao tác</th></tr></thead>
              <tbody id="memRows"><tr><td colspan="5" class="mu">Chọn nhóm và bấm "Tải TV cache"</td></tr></tbody>
            </table>
          </div>
        </div>

        <pre id="grpOut" style="max-height:80px">Thao tác box / anti / sự kiện sẽ hiện tại đây...</pre>
      </div>
    </div>
  </div>

  <!-- TAB 3: FEATURES & COMMANDS -->
  <div id="tab-features" class="tabPane">
    <div class="grid2">
      <div class="card">
        <h3>Tính năng toàn cục (Riêng Acc này) <button id="btnFeatRefresh" class="sm">Tải lại</button></h3>
        <div id="globalFeatGrid" class="swGrid"></div>
        <div class="mu" style="font-size:11.5px">Style chữ phản hồi bot (kéo thanh trượt để xem mẫu thay đổi ngay):</div>
        <div id="styleGrid" class="swGrid"></div>
        <div class="row">
          <span class="mu">Cỡ tiêu đề:</span>
          <input id="stTitleRange" type="range" min="8" max="24" value="12" style="width:95px">
          <input id="stTitleSz" type="number" min="8" max="24" value="12" style="width:58px">
          <span class="mu">Cỡ nội dung:</span>
          <input id="stBodyRange" type="range" min="8" max="24" value="12" style="width:95px">
          <input id="stBodySz" type="number" min="8" max="24" value="12" style="width:58px">
          <button id="btnSaveStyleSz" class="sm p">Lưu cỡ chữ</button>
          <button id="btnResetStyle" class="sm">Mặc định (12/12)</button>
        </div>
        <div id="livePreviewCard" class="pvCard">
          <div class="pvHead">
            <span>MẪU THỬ TRỰC TIẾP (Live Preview)</span>
            <span id="pvAcctMeta" class="mu">Acc: - • Prefix: ,</span>
          </div>
          <div class="pvChat">
            <div class="pvUser">
              <span id="pvUserCmd">,menu</span>
              <span id="pvReactPill" class="pvReact" style="display:none">/-thanks</span>
            </div>
            <div class="pvBot">
              <div class="pvMention">@Thành viên</div>
              <div id="pvTitleText" class="pvTitle">SUCCESS</div>
              <div id="pvBodyText" class="pvBody">Gõ ,menu để xem danh sách lệnh<br>Gõ ,help để xem hướng dẫn sử dụng bot</div>
            </div>
          </div>
          <div id="pvBehaviorBadges" class="pvBadges"></div>
          <div id="pvFeatureBadges" class="pvBadges"></div>
        </div>
        <div class="row">
          <button id="btnSysClearCache" class="sm">Xoá Cache / GC</button>
          <button id="btnSysTursoPush" class="sm g">Sync Turso (Push all)</button>
          <button id="btnSysHealth" class="sm">Health</button>
          <button id="btnTopGlobal" class="sm">Top Chat Global</button>
        </div>
        <pre id="featOut" style="max-height:130px">Trạng thái tính năng...</pre>
      </div>

      <div class="card">
        <h3>Quyền người dùng &amp; Miễn trừ Anti (ACL) — Tìm theo tên</h3>
        <div class="row">
          <input id="userSearchInput" placeholder="Nhập tên để tìm (VD: Sang, Thanh, Khánh)..." style="flex:1;min-width:170px">
          <button id="btnUserSearch" class="sm p">Tìm</button>
          <button id="btnFriendsSync" class="sm">Đồng bộ bạn bè</button>
        </div>
        <div id="userSearchBox" class="feed" style="max-height:190px"><div class="mu">Gõ tên người dùng ở trên để tìm và bấm chọn nhanh (không cần nhớ UID)...</div></div>
        <div id="selUserBadge" class="pill mu" style="display:none"></div>
        <div class="row">
          <input id="roleUid" placeholder="Hoặc UID tự động điền khi chọn" style="flex:1;min-width:130px">
          <select id="roleAct">
            <option value="add_admin">Thêm Admin Bot</option>
            <option value="remove_admin">Gỡ Admin Bot</option>
            <option value="add_high_admin">Thêm High Admin</option>
            <option value="remove_high_admin">Gỡ High Admin</option>
            <option value="add_dev">Thêm Dev</option>
            <option value="remove_dev">Gỡ Dev</option>
            <option value="block_bot">Chặn dùng Bot</option>
            <option value="unblock_bot">Gỡ chặn Bot</option>
            <option value="add_dontcare">Thêm DontCare</option>
            <option value="remove_dontcare">Gỡ DontCare</option>
          </select>
          <button id="btnApplyRole" class="p sm">Áp dụng</button>
        </div>
        <div class="row">
          <input id="aclUid" placeholder="UID miễn trừ anti (tự điền khi chọn)" style="flex:1;min-width:130px">
          <button id="btnAclGrant" class="sm g">+ Bypass</button>
          <button id="btnAclRevoke" class="sm d">Gỡ</button>
          <button id="btnAclLoad" class="sm">Tải ACL</button>
        </div>
        <div id="aclBox" class="feed" style="max-height:110px"><div class="mu">Bấm Tải ACL để xem...</div></div>
        <button id="btnDashboard" class="sm">Xem Dashboard JSON đầy đủ</button>
      </div>
    </div>

    <div class="card">
      <h3>Điểm danh Web (sangdev.online) — Cộng tiền 1 lần / ngày
        <span class="row">
          <span id="ddTokSt" class="pill mu">Token: -</span>
          <span id="ddStat" class="pill mu">Hôm nay: -</span>
          <button id="btnDdLoad" class="sm">Tải cấu hình</button>
        </span>
      </h3>
      <div class="swCard" id="scDdEn">
        <div class="swInfo"><span class="swTitle">Bật Điểm danh Web</span><span class="swDesc">Mỗi người dùng &amp; mỗi ID web tối đa 1 lần / ngày (giờ VN UTC+7), lưu ngay lên Turso</span></div>
        <label class="sw"><input id="ddEnabled" type="checkbox" checked><span></span></label>
      </div>
      <div class="row">
        <input id="ddApiBase" value="https://sangdev.online" placeholder="https://sangdev.online" style="flex:1;min-width:190px">
        <input id="ddToken" type="password" placeholder="Dán Token / API Key sk_... mới (để trống = giữ token cũ)" style="flex:2;min-width:220px">
      </div>
      <div class="row">
        <input id="ddFixedAmt" type="number" min="0" placeholder="Thưởng cố định (trống = chuỗi 7 ngày)" style="width:220px">
        <input id="ddStreak" placeholder="Chuỗi 7 ngày: 1000,1500,2000,2500,3000,4000,5000" style="flex:1;min-width:200px">
      </div>
      <div class="row">
        <input id="ddDesc" placeholder="Mô tả cộng tiền: Điểm danh Zalo (Ngày {day})" style="flex:1;min-width:200px">
        <button id="btnDdSave" class="p">Lưu Token &amp; Cấu hình Web</button>
        <button id="btnDdTest" class="g">Test Token (ID #1)</button>
        <button id="btnDdClearTok" class="d sm">Xoá token</button>
      </div>
      <pre id="ddOut" style="max-height:80px">Kết quả cấu hình / test token web...</pre>
      <div class="row">
        <input id="ddUserSearch" placeholder="Tìm user liên kết theo tên, UID, ID web..." style="flex:1;min-width:190px">
        <button id="btnDdUsersLoad" class="sm p">Tải DS điểm danh</button>
      </div>
      <div style="overflow:auto;max-height:220px">
        <table>
          <thead><tr><th>User Zalo</th><th>Web ID / Tên</th><th>Hôm nay</th><th>Chuỗi / Ngày</th><th>Tổng nhận</th><th>Thao tác</th></tr></thead>
          <tbody id="ddUsersBox"><tr><td colspan="6" class="mu">Bấm "Tải DS điểm danh" để xem...</td></tr></tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h3>Quản lý 220+ Lệnh Bot (Bật/Tắt, Bảo trì &amp; Quyền)
        <span class="row">
          <button id="btnCmdAllOn" class="sm g">Bật tất cả</button>
          <button id="btnCmdAllOff" class="sm d">Tắt tất cả</button>
          <button id="btnCmdLoad" class="sm p">Tải lệnh</button>
        </span>
      </h3>
      <div class="row">
        <input id="cmdSearch" placeholder="Tìm tên lệnh hoặc alias..." style="flex:1;min-width:180px">
        <select id="cmdFilter">
          <option value="all">Tất cả</option>
          <option value="on">Đang bật</option>
          <option value="off">Đang tắt</option>
          <option value="maint">Đang bảo trì</option>
        </select>
        <span id="cmdCount" class="mu">0 lệnh</span>
      </div>
      <div id="cmdListBox" class="cmdList"><div class="mu" style="padding:10px">Bấm "Tải lệnh" để quản lý toàn bộ lệnh bot.</div></div>
    </div>
  </div>

  <!-- TAB 4: API DOCS & CONNECTION GUIDE -->
  <div id="tab-docs" class="tabPane">
    <div class="card">
      <h3>Hướng dẫn kết nối nhanh (WS &amp; HTTP)
        <span class="row">
          <button id="btnDocsReload" class="sm">Làm mới Docs</button>
          <a href="/api/docs" target="_blank" rel="noopener" style="color:var(--ac);font-size:12px">Mở /api/docs JSON</a>
        </span>
      </h3>
      <div id="docsEndpoints" style="display:grid;gap:6px"><div class="mu">Đang tải thông tin kết nối...</div></div>
      <div id="docsAuth" style="display:grid;gap:6px;margin-top:4px"></div>
      <div id="docsNotes" style="display:grid;gap:5px;margin-top:6px"></div>
    </div>

    <div class="card">
      <h3>Quy trình tích hợp chi tiết (Thêm Acc Zalo QR, Đa Acc, Box, Anti, ADV, Check-in)</h3>
      <div id="docsWfTabs" class="chips"></div>
      <div id="docsWfSummary" class="mu" style="font-size:12px"></div>
      <div id="docsWfBody" style="display:grid;gap:7px"></div>
      <div style="margin-top:6px">
        <b style="color:var(--ac);font-size:12px">Bảng trạng thái sự kiện QR WebSocket (<code>ev: "qr"</code>)</b>
        <div id="docsQrStates" style="overflow:auto;margin-top:6px"></div>
      </div>
    </div>

    <div class="card">
      <h3>Code mẫu kết nối
        <span class="row">
          <button class="chip active" data-snip="qr_flow">QR Login Full (JS)</button>
          <button class="chip" data-snip="javascript">JavaScript</button>
          <button class="chip" data-snip="nodejs">Node.js</button>
          <button class="chip" data-snip="python">Python</button>
          <button class="chip" data-snip="curl">cURL</button>
          <button id="btnCopySnip" class="p sm">Copy code</button>
        </span>
      </h3>
      <pre id="docsSnippet">// Đang tải...</pre>
    </div>

    <div class="grid">
      <div class="card">
        <h3>Try-It WS Tester</h3>
        <label class="mu">Tên op
          <input id="tryOp" value="group.batch.update" style="width:100%;margin-top:4px">
        </label>
        <label class="mu">Payload <code>d</code> (JSON)
          <textarea id="tryData" rows="6" style="width:100%;margin-top:4px">{}</textarea>
        </label>
        <button id="btnTrySend" class="p">Gửi qua WebSocket</button>
        <pre id="tryOut" style="max-height:260px">Kết quả trả về...</pre>
      </div>

      <div class="card">
        <h3>Danh mục toàn bộ API (<span id="opsCount">0</span> ops)
          <input id="opsSearch" placeholder="Tìm op hoặc mô tả..." style="width:190px">
        </h3>
        <div id="opsGrpFilter" class="chips"></div>
        <div id="opsListBox" class="opList"><div class="mu">Đang tải tài liệu API...</div></div>
      </div>
    </div>
  </div>
</div>

<script nonce="__CSP_NONCE__">
(function(){
  'use strict';
  let ws = null, seq = 0, retry = 1000, retryTimer = null, pend = {}, liveOn = false, loggedIn = false, apiEnabled = true;
  let botsCache = [], docsCache = null, curSnip = 'qr_flow', curOpGrp = 'all', curWfId = 'qr_add_account';
  let grpCache = [], cmdCache = [], dlAutoSet = new Set(), muteAllMap = {}, multiSel = new Set(), curMemFilter = 'all';
  let advGrpCache = [], userSearchTimer = null, boxFilter = 'all', curSubTab = 'chat', multiOpen = false, boxCmdCache = [];

  const stripVn = s => String(s || '').toLowerCase().replace(/đ/g, 'd').normalize('NFKD').replace(/[\u0300-\u036f]/g, '');

  const ANTI_DEFS = [
    ['antiUrl','Chặn Link (URL)','Tự xoá & cảnh báo link rác'],
    ['antiSpam','Chống Spam','Chặn flood tin nhắn'],
    ['antiBadWord','Chặn Từ Cấm','Lọc từ khoá nhạy cảm'],
    ['antiQR','Chặn Mã QR','Chỉ xoá mã QR thật, không xoá ảnh thường'],
    ['antiCard','Chặn Danh Thiếp','Chặn rải contact card'],
    ['antiForward','Chặn Forward','Chặn chuyển tiếp hàng loạt'],
    ['antiBot','Chặn Bot Khác','Phát hiện & kick bot lạ'],
    ['antiBotV2','Chặn Bot V2','Lọc bot nâng cao v2'],
    ['antiTag','Chặn Tag Ẩn','Chặn spam @mention'],
    ['antiPhoto','Chặn Ảnh','Cấm gửi ảnh thường'],
    ['antiVoice','Chặn Voice','Cấm gửi tin nhắn thoại'],
    ['antiFile','Chặn File','Cấm gửi tệp đính kèm'],
    ['antiNude','Chặn Ảnh 18+','Lọc nội dung nhạy cảm'],
    ['antiSetup','Chặn Đổi Cài Đặt','Khoá chỉnh sửa nhóm'],
    ['testMode','Chống Thu Hồi','Tự đăng lại tin thu hồi']
  ];
  const EV_DEFS = [
    ['welcomeOn','Chào mừng','Ảnh/tin khi có TV mới'],
    ['leaveOn','Rời nhóm','Báo khi TV tự rời'],
    ['kickOn','Bị kick','Báo khi TV bị kick'],
    ['blockOn','Bị chặn','Báo khi TV bị block'],
    ['adminOn','Đổi Admin','Thêm/gỡ phó nhóm'],
    ['settingOn','Đổi cài đặt','Khoá chat, đổi tên...'],
    ['updateOn','Cập nhật nhóm','Đổi ảnh/mô tả nhóm'],
    ['newLinkOn','Link mới','Đổi link mời nhóm'],
    ['joinRequestOn','Duyệt vào nhóm','Báo khi có yêu cầu vào']
  ];
  const GLOBAL_FEATS = [
    ['privateChatOff','Tắt chat riêng','Chỉ trả lời trong nhóm'],
    ['ghostStatus','Chế độ Ghost','Tự xoá tin bot sau 60s'],
    ['undoMode','Thu hồi bằng tim','Thả ❤️ xoá tin bot'],
    ['autoAcceptFriend','Tự kết bạn','Auto chấp nhận lời mời'],
    ['antiAdd','Chặn bị thêm nhóm','Tự rời khi bị add vào nhóm mới'],
    ['cmdAutoReact','Auto-react lệnh','Thả icon phản hồi nền'],
    ['repReact','Auto-react reply','Thả icon ngẫu nhiên']
  ];
  const STYLE_DEFS = [
    ['bold_all','In đậm tất cả','bold_all'],
    ['gc_all','Gạch chân','gc_all'],
    ['gcv_all','Gạch chân + ngang','gcv_all'],
    ['italic_all','In nghiêng','italic_all'],
    ['mix_all','Mix màu chữ','mix_all (cầu vồng tiêu đề & nội dung)']
  ];
  const MIX_HEX = ['#db342e','#f27806','#f7b503','#15a85f','#1a73e8','#9370f5'];
  let curGlobalState = {}, curStyleState = {}, curAntiAddOn = false, curRepReactOn = false;

  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"'`]/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;', '`': '&#96;'
  }[c]));
  const fmtUp = s => {
    s = Math.floor(s || 0);
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
    return h ? `${h}h${m}m` : m ? `${m}m${x}s` : `${x}s`;
  };
  const fmtT = t => new Date((t || Date.now() / 1000) * 1000).toLocaleTimeString('vi-VN', {hour12: false});
  const selBot = () => ($('activeBot') && $('activeBot').value) || '';
  const botArg = extra => {
    const o = Object.assign({}, extra || {});
    const aid = selBot();
    if (aid) { o.author_id = aid; o.bot_id = aid; }
    return o;
  };
  const setCardOn = (id, on) => { const el = $(id); if (el) el.classList.toggle('on', !!on); };
  const out = (k, r) => { $('apiOut').textContent = k + ':\n' + JSON.stringify(r, null, 2); };
  const gOut = (k, r) => { $('grpOut').textContent = k + ':\n' + JSON.stringify(r, null, 2); };
  const fOut = (k, r) => { $('featOut').textContent = k + ':\n' + JSON.stringify(r, null, 2); };

  function copyText(txt, btn) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(() => {
        if (btn) { const old = btn.textContent; btn.textContent = 'Đã copy!'; setTimeout(() => { btn.textContent = old; }, 1200); }
      }).catch(() => {});
    }
  }

  function swCardHtml(title, desc, attrName, key, checked) {
    return `<div class="swCard ${checked ? 'on' : ''}">
      <div class="swInfo"><span class="swTitle">${esc(title)}</span><span class="swDesc">${esc(desc)}</span></div>
      <label class="sw"><input type="checkbox" ${attrName}="${esc(key)}" ${checked ? 'checked' : ''}><span></span></label>
    </div>`;
  }

  function showTab(name) {
    document.querySelectorAll('.tabBtn').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
    document.querySelectorAll('.tabPane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
    if (name === 'groups' && loggedIn) {
      if (!liveOn) req('sub', {channels: ['msg', 'out']});
      loadFeaturesLight(); loadGroupListForFeat();
    }
    if (name === 'features' && loggedIn) { loadFeatures(); loadCheckinCfg(); if (!cmdCache.length) loadCmds(); }
    if (name === 'docs' && loggedIn) { loadDocs(false); }
  }

  function showGate(msg) {
    loggedIn = false;
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    if (ws) { try { ws.onclose = null; ws.close(); } catch (e) {} ws = null; }
    $('dot').classList.remove('on'); $('conn').textContent = 'Locked';
    $('appWrap').style.display = 'none'; $('loginGate').style.display = 'flex';
    $('loginErr').textContent = msg || ''; $('userPill').style.display = 'none';
  }

  function enterApp(email) {
    loggedIn = true;
    $('loginGate').style.display = 'none'; $('appWrap').style.display = 'grid';
    $('loginErr').textContent = '';
    if (email) { $('userEmail').textContent = email; $('userPill').style.display = 'inline-flex'; }
    if (!ws || ws.readyState > 1) connect();
  }

  function doLogin(ev) {
    if (ev) ev.preventDefault();
    const email = $('loginEmail').value.trim(), password = $('loginPass').value;
    $('loginErr').textContent = ''; $('loginBtn').disabled = true;
    fetch('/api/auth/login', {
      method: 'POST', credentials: 'include',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({email, password})
    }).then(r => r.json().then(j => ({ok: r.ok, j}))).then(({ok, j}) => {
      $('loginBtn').disabled = false;
      if (!ok || !j.ok) { $('loginErr').textContent = (j && j.e) || 'Đăng nhập thất bại'; return; }
      $('loginPass').value = ''; enterApp(j.email || email);
    }).catch(() => { $('loginBtn').disabled = false; $('loginErr').textContent = 'Lỗi kết nối máy chủ'; });
  }

  function doLogout() {
    fetch('/api/auth/logout', {
      method: 'POST', credentials: 'include',
      headers: {'Content-Type': 'application/json'}, body: '{}'
    }).catch(() => {}).finally(() => showGate(''));
  }

  function setQr(q) {
    if (!q) return;
    $('qst').textContent = q.status || 'idle';
    $('qmsg').textContent = q.msg || '';
    if (q.img) { $('qrimg').src = q.img; $('qrimg').style.display = 'block'; $('qrph').style.display = 'none'; }
    else {
      $('qrimg').style.display = 'none'; $('qrph').style.display = 'flex';
      $('qrph').textContent = q.status === 'confirmed' ? 'Đăng nhập thành công!' : (q.msg || 'Chưa có QR');
    }
    if (q.status === 'confirmed' && loggedIn) setTimeout(() => { req('bot.list'); req('status'); }, 600);
  }

  function setStatus(s) {
    if (!s) return;
    $('ram').textContent = s.ram_mb != null ? s.ram_mb : '-';
    $('up').textContent = fmtUp(s.uptime);
    $('wsc').textContent = s.ws_clients != null ? s.ws_clients : '-';
    if (s.bots) $('botsN').textContent = `${s.bots.live}/${s.bots.total}`;
    if (s.store) { $('jsz').textContent = (s.store.bytes / 1024).toFixed(1); $('jcnt').textContent = `${s.store.count}/${s.store.max_items}`; }
    if (s.keepalive) $('ka').textContent = s.keepalive.enabled ? `ON(${s.keepalive.count}/${s.keepalive.skipped || 0})` : 'OFF';
    if ($('dbSt')) $('dbSt').textContent = (s.turso && s.turso.enabled) ? 'Turso' : 'Local';
  }

  function renderBotSelector(list) {
    botsCache = Array.isArray(list) ? list : [];
    const sel = $('activeBot'), dst = $('copyDstBot');
    const prev = sel.value;
    if (!botsCache.length) {
      sel.innerHTML = '<option value="">Chưa có tài khoản Zalo</option>';
      dst.innerHTML = '<option value="">--</option>';
      return;
    }
    const opts = botsCache.map(b => {
      const id = String(b.author_id || b.imei || '');
      const st = b._live ? '●' : (b.status ? '◐' : '○');
      const lbl = `${st} ${b.username || '(chưa rõ)'}${b.is_main_bot ? ' ★' : ''} (${id})`;
      return `<option value="${esc(id)}">${esc(lbl)}</option>`;
    }).join('');
    sel.innerHTML = opts;
    if (prev && Array.from(sel.options).some(o => o.value === prev)) sel.value = prev;
    dst.innerHTML = botsCache.filter(b => String(b.author_id || b.imei || '') !== sel.value).map(b => {
      const id = String(b.author_id || b.imei || '');
      return `<option value="${esc(id)}">${esc((b.username || id) + ' (' + id + ')')}</option>`;
    }).join('') || '<option value="">(cần >= 2 acc)</option>';
    const curB = botsCache.find(b => String(b.author_id || b.imei || '') === sel.value);
    $('acctBadge').textContent = curB ? `${curB._live ? 'LIVE' : 'OFF'} • Prefix: ${curB.prefix || ','} • Riêng Acc` : 'Riêng từng Acc';
    if ($('advAcctName')) $('advAcctName').textContent = curB ? `${curB.username || curB.author_id} (${curB.author_id || ''})` : '-';
  }

  function renderBots(list) {
    const arr = Array.isArray(list) ? list : [];
    renderBotSelector(arr);
    const tb = $('botRows');
    if (!arr.length) { tb.innerHTML = '<tr><td colspan="5" class="mu">Chưa có bot nào — hãy quét QR</td></tr>'; return; }
    tb.innerHTML = arr.map(b => {
      const id = String(b.author_id || b.imei || ''), pfx = String(b.prefix || ',');
      const live = b._live ? '<span class="ok">LIVE</span>' : (b.status ? '<span class="warn">WAIT</span>' : '<span class="mu">OFF</span>');
      const toggleBtn = b._live
        ? `<button class="sm" data-act="bot.stop" data-id="${esc(id)}">Dừng</button>`
        : `<button class="sm g" data-act="bot.start" data-id="${esc(id)}">Chạy</button>`;
      return `<tr>
        <td>${esc(b.username || '(chưa rõ)')}${b.is_main_bot ? ' <span class="ok">★</span>' : ''}</td>
        <td class="mu">${esc(id)}</td><td>${esc(pfx)}</td><td>${live}</td>
        <td class="row">
          ${toggleBtn}
          <button class="sm p" data-act="bot.use" data-id="${esc(id)}">Cấu hình</button>
          <button class="sm" data-act="bot.prefix" data-id="${esc(id)}" data-prefix="${esc(pfx)}">Prefix</button>
          <button class="sm d" data-act="bot.delete" data-id="${esc(id)}">Xoá</button>
        </td>
      </tr>`;
    }).join('');
  }

  function pushFeed(it) {
    const f = $('feed');
    if (f.firstChild && f.firstChild.classList && f.firstChild.classList.contains('mu')) f.innerHTML = '';
    const d = it.d || 'ev', cls = d === 'in' ? 't-in' : d === 'out' ? 't-out' : d === 'ws' ? 't-ws' : 't-ev';
    const el = document.createElement('div'); el.className = 'fi';
    const meta = [it.tid ? `tid:${it.tid}` : '', it.u ? `u:${it.u}` : ''].filter(Boolean).join(' ');
    el.innerHTML = `<span class="mu">${esc(fmtT(it.t))}</span> <span class="tag ${esc(cls)}">${esc(d)}:${esc(it.k || '')}</span> ${meta ? `<span class="mu">[${esc(meta)}]</span> ` : ''}${esc(it.m || '')}`;
    f.prepend(el);
    while (f.children.length > 80) f.lastChild.remove();
  }

  const _LONG_OPS = new Set(['group.sync','group.members.sync','user.friends.sync','group.list','adv.groups.list']);
  function req(op, d) {
    const ms = _LONG_OPS.has(op) ? 45000 : 20000;
    return new Promise((res, rej) => {
      if (!ws || ws.readyState !== 1) { rej('WS chưa kết nối'); return; }
      const id = ++seq; pend[id] = {res, rej};
      ws.send(JSON.stringify({op, id, d: d || {}}));
      setTimeout(() => { if (pend[id]) { delete pend[id]; rej('timeout'); } }, ms);
    }).then(r => {
      if (op === 'bot.list' && r && r.bots) renderBots(r.bots);
      if ((op === 'qr.start' || op === 'qr.status' || op === 'qr.cancel') && r) setQr(r);
      if ((op === 'status' || op === 'system.status') && r) setStatus(r);
      return r;
    }).catch(e => { $('apiOut').textContent = 'Lỗi: ' + e; return null; });
  }

  function botOp(op, id) { req(op, {author_id: id}).then(() => setTimeout(() => { req('bot.list'); req('status'); }, 400)); }

  function loadAdv() {
    req('adv.get', botArg()).then(r => {
      if (!r) return;
      $('advOn').checked = !!r.on; setCardOn('scAdvOn', r.on);
      $('advTextOn').checked = r.text_enabled !== false; setCardOn('scAdvTxt', r.text_enabled !== false);
      const card = r.card || {};
      $('advCardOn').checked = !!card.enabled; setCardOn('scAdvCard', card.enabled);
      $('advCardUid').value = card.user_id || '';
      $('advCardPhone').value = card.phone || '';
      $('advCardMsg').value = card.message || '';
      $('advInt').value = r.interval_min || 60;
      $('advMode').value = r.mode === 'allow' ? 'allow' : 'blacklist';
      $('advText').value = r.content || '';
      out('adv.get (' + (r.author_id || 'default') + ')', r);
    });
  }

  function renderAdvGroups(r) {
    if (!r) return;
    advGrpCache = r.groups || [];
    $('advGrpSt').textContent = `Sẽ gửi tới ${r.allowedCount}/${r.total} nhóm (${r.mode})`;
    $('advGrpSearchWrap').style.display = 'block';
    const box = $('advGrpBox'); box.style.display = 'flex';
    filterAdvGroups();
  }
  function loadAdvGroups(sync) {
    $('advGrpSt').textContent = sync ? 'Đang đồng bộ nhóm...' : 'Đang tải nhóm...';
    req('adv.groups.list', botArg(sync ? {sync: true} : {})).then(r => {
      if (r) renderAdvGroups(r);
      else $('advGrpSt').textContent = 'Lỗi tải nhóm';
    });
  }
  function filterAdvGroups() {
    const q = stripVn(($('advGrpSearch') && $('advGrpSearch').value) || '').trim();
    const list = q ? advGrpCache.filter(g => stripVn(g.name).includes(q) || String(g.id).includes(q)) : advGrpCache;
    $('advGrpBox').innerHTML = list.map(g =>
      `<label style="display:flex;gap:6px;align-items:center"><input type="checkbox" data-adv-gid="${esc(g.id)}" ${g.allowed ? 'checked' : ''}><span>${esc(g.name)} <span class="mu">(${esc(g.totalMember)})</span></span></label>`
    ).join('') || '<div class="mu">Chưa có nhóm hoặc không khớp từ khoá — bấm "Đồng bộ nhóm".</div>';
  }

  function loadBg() {
    const scope = $('bgScope').value;
    req('bg.get', botArg({scope})).then(r => {
      if (!r) return;
      $('bgSt').textContent = `${r.bg_mode || 'default'}`;
      if (r.has_custom_bg && r.preview_url) {
        const sep = r.preview_url.includes('?') ? '&' : '?';
        $('bgPrev').src = r.preview_url + sep + 't=' + Date.now();
        $('bgPrev').style.display = 'block';
      } else $('bgPrev').style.display = 'none';
      out('bg.get', r);
    });
  }

  function renderApiCfg(r) {
    if (!r) return;
    apiEnabled = r.enabled !== false;
    $('apiMasterBtn').textContent = apiEnabled ? 'API: BẬT' : 'API: TẮT';
    $('apiMasterBtn').className = apiEnabled ? 'g' : 'd';
    const dis = new Set(r.disabled_groups || []);
    $('apiGrpBox').innerHTML = Object.keys(r.groups || {}).map(g => {
      const isOff = dis.has(g);
      return `<button class="sm ${isOff ? 'd' : 'g'}" data-api-grp="${esc(g)}" data-on="${isOff ? '1' : '0'}">${esc(g)}</button>`;
    }).join('');
  }

  function loadApiCfg() { req('api.config.get').then(renderApiCfg); }
  function loadIconCfg() {
    req('icon.settings.get', botArg()).then(r => {
      if (!r) return;
      $('cmdReactOn').checked = !!r.cmdAutoReact; setCardOn('scCmdReact', r.cmdAutoReact);
      $('cmdReactIcon').value = r.cmdReactIcon || '/-thanks';
    });
  }

  // --- GROUPS TAB ---
  function loadFeaturesLight() {
    req('features.get', botArg()).then(r => {
      if (!r) return;
      dlAutoSet = new Set((r.dlAuto || []).map(String));
      if (r.antiThresholds) $('antiThVal').value = r.antiThresholds.kickThreshold || 7;
      renderSelectedGroup();
    });
    req('group.mute.list', botArg()).then(r => {
      if (r && r.isSlientAll) muteAllMap = r.isSlientAll;
      renderSelectedGroup();
    });
  }

  function loadGroupListForFeat(sync) {
    req('group.list', botArg(sync ? {limit: 400, sync: true} : {limit: 400})).then(r => {
      if (!r) return;
      grpCache = r.groups || [];
      renderGroupDropdown();
      renderMultiBoxList();
      renderSelectedGroup();
      if (curSubTab === 'chat' && $('featGrpSel').value) loadBoxChat();
      if (curSubTab === 'cmds' && $('featGrpSel').value) loadBoxCmds();
      if (curSubTab === 'members' && $('featGrpSel').value) loadMembers();
    });
  }

  function renderGroupDropdown() {
    const listenCnt = grpCache.filter(g => !!g.botOn).length;
    if ($('bfListenCnt')) $('bfListenCnt').textContent = String(listenCnt);
    if ($('bfAllCnt')) $('bfAllCnt').textContent = String(grpCache.length);
    const q = stripVn(($('grpFilter').value || '').trim());
    let list = grpCache;
    if (boxFilter === 'listening') list = list.filter(g => !!g.botOn);
    if (q) list = list.filter(g => stripVn(g.name).includes(q) || String(g.id).includes(q));

    const sel = $('featGrpSel'), prev = sel.value;
    sel.innerHTML = '<option value="">-- Chọn nhóm --</option>' + grpCache.map(g =>
      `<option value="${esc(g.id)}">${esc(g.name)}</option>`
    ).join('');
    if (prev && grpCache.some(g => String(g.id) === prev)) sel.value = prev;
    else if (list.length) sel.value = String(list[0].id);
    else if (grpCache.length) sel.value = String(grpCache[0].id);

    const side = $('boxListSide');
    if (!side) return;
    if (!list.length) {
      side.innerHTML = '<div class="mu" style="padding:8px">Không có box phù hợp. Thử bấm "Tất cả Box" hoặc "Đồng bộ Box".</div>';
      return;
    }
    side.innerHTML = list.map(g => {
      const id = String(g.id), active = id === sel.value;
      const anti = g.anti || {};
      const antiCnt = ANTI_DEFS.reduce((acc, [k]) => acc + (anti[k] ? 1 : 0), 0);
      const cb = multiOpen ? `<input type="checkbox" data-mbox="${esc(id)}" ${multiSel.has(id) ? 'checked' : ''} style="flex-shrink:0">` : '';
      return `<div class="boxRow ${active ? 'active' : ''}" data-pick-gid="${esc(id)}">
        ${cb}
        <div class="boxRowMain">
          <div class="boxRowTitle">${esc(g.name)}</div>
          <div class="boxRowMeta">${esc(g.totalMember || 0)} TV • ${esc(g.msgCount || 0)} tin${antiCnt ? ` • ${antiCnt} anti` : ''}</div>
        </div>
        <label class="sw" title="Bật/tắt lắng nghe box này"><input type="checkbox" data-row-boton="${esc(id)}" ${g.botOn ? 'checked' : ''}><span></span></label>
      </div>`;
    }).join('');
  }

  function renderMultiBoxList() {
    $('multiCnt').textContent = `${multiSel.size} box`;
    $('multiBoxList').innerHTML = '';
  }

  function renderSelectedGroup() {
    const gid = $('featGrpSel').value;
    const g = grpCache.find(x => String(x.id) === gid);
    if (!g) {
      if ($('selBoxTitle')) $('selBoxTitle').textContent = 'Chọn 1 Box bên trái để quản lý';
      $('featGrpMeta').textContent = 'Chưa chọn box';
      if ($('antiListenWarn')) $('antiListenWarn').style.display = 'none';
      $('gfBotOn').checked = false;
      $('antiGrid').innerHTML = ANTI_DEFS.map(([k, t, d]) => swCardHtml(t, d, 'data-anti-key', k, false)).join('');
      $('evGrid').innerHTML = EV_DEFS.map(([k, t, d]) => swCardHtml(t, d, 'data-ev-key', k, false)).join('');
      return;
    }
    const anti = g.anti || {}, evs = g.events || {};
    if ($('selBoxTitle')) $('selBoxTitle').textContent = g.name || gid;
    $('featGrpMeta').textContent = `ID: ${g.id} • ${g.totalMember} TV • ${g.msgCount || 0} tin • ${g.botOn ? 'ĐANG LẮNG NGHE' : 'CHƯA BẬT LẮNG NGHE'}`;
    if ($('antiListenWarn')) $('antiListenWarn').style.display = g.botOn ? 'none' : 'block';
    $('gfBotOn').checked = !!g.botOn;
    $('gfDlAuto').checked = dlAutoSet.has(String(g.id)); setCardOn('scDlAuto', dlAutoSet.has(String(g.id)));
    $('gfMuteAll').checked = !!muteAllMap[String(g.id)]; setCardOn('scMuteAll', muteAllMap[String(g.id)]);
    $('antiGrid').innerHTML = ANTI_DEFS.map(([k, t, d]) => swCardHtml(t, d, 'data-anti-key', k, !!anti[k])).join('');
    $('evGrid').innerHTML = EV_DEFS.map(([k, t, d]) => swCardHtml(t, d, 'data-ev-key', k, !!evs[k])).join('');
    $('gfBadWords').value = (anti.badWords || []).join(', ');
  }

  function showSubTab(name) {
    curSubTab = name;
    document.querySelectorAll('#boxSubTabs .subTab').forEach(b => b.classList.toggle('active', b.dataset.st === name));
    document.querySelectorAll('.subPane').forEach(p => p.classList.toggle('active', p.id === 'sub-' + name));
    if (!loggedIn || !$('featGrpSel').value) return;
    if (name === 'chat') loadBoxChat();
    if (name === 'cmds') loadBoxCmds();
    if (name === 'members') loadMembers();
  }

  function appendChatBubble(m) {
    const log = $('chatLog');
    if (log.firstChild && log.firstChild.classList && log.firstChild.classList.contains('mu')) log.innerHTML = '';
    const el = document.createElement('div');
    const dir = m.d === 'out' ? 'out' : 'in';
    el.className = 'chatBubble ' + dir;
    const who = m.name || (dir === 'out' ? 'Bot' : (m.u ? 'User ' + String(m.u).slice(-6) : 'Thành viên'));
    el.innerHTML = `<div class="chatMeta">${esc(who)} • ${esc(fmtT(m.t))}</div><div>${esc(m.m || '')}</div>`;
    log.appendChild(el);
    while (log.children.length > 100) log.firstChild.remove();
    log.scrollTop = log.scrollHeight;
  }

  function loadBoxChat() {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.messages.list', botArg({groupId: gid, limit: 80})).then(r => {
      const log = $('chatLog'); log.innerHTML = '';
      const msgs = (r && r.messages) || [];
      if (!msgs.length) { log.innerHTML = '<div class="mu">Chưa có tin nhắn nào lưu trong bộ nhớ tạm cho box này. Tin nhắn mới sẽ hiện realtime ngay tại đây!</div>'; return; }
      msgs.forEach(appendChatBubble);
    });
  }

  function sendBoxChat(txtOverride) {
    const gid = $('featGrpSel').value; if (!gid) { alert('Hãy chọn 1 box bên trái trước!'); return; }
    const txt = (txtOverride != null ? txtOverride : $('boxChatInput').value).trim();
    if (!txt) return;
    if (txtOverride == null) $('boxChatInput').value = '';
    req('zalo.send', botArg({threadId: gid, threadType: 'GROUP', text: txt})).then(r => {
      if (r) { gOut('zalo.send', r); setTimeout(loadBoxChat, 250); }
    });
  }

  const DEFAULT_RULE_WEL = 'Chào mừng {mention} đến với box {group}! Hãy đọc luật ở đây nhé: {prefix}luat';

  function renderRuleWelPreview() {
    if (!$('ruleWelPreview')) return;
    const aid = selBot();
    const curB = botsCache.find(b => String(b.author_id || b.imei || '') === aid);
    const pfx = (curB && curB.prefix) ? String(curB.prefix) : ',';
    const gid = $('featGrpSel').value;
    const curG = grpCache.find(g => String(g.id) === gid);
    const gname = (curG && curG.name) ? String(curG.name) : 'nhóm';
    const gcnt = (curG && curG.totalMember) ? String(curG.totalMember) : '10';
    if ($('rulePfxLbl')) $('rulePfxLbl').textContent = pfx;
    const welOn = !!($('ruleWelOn') && $('ruleWelOn').checked);
    if (!welOn) {
      $('ruleWelPreview').textContent = '(Đang tắt gửi chữ kèm dưới ảnh Welcome)';
      return;
    }
    const tpl = (($('ruleWelCaption') && $('ruleWelCaption').value) || '').trim() || DEFAULT_RULE_WEL;
    const rulesTxt = (($('ruleContent') && $('ruleContent').value) || '').trim();
    const rendered = tpl
      .replaceAll('{prefix}', pfx).replaceAll('{Prefix}', pfx)
      .replaceAll('{mention}', '@Thành viên mới')
      .replaceAll('{name}', 'Thành viên mới')
      .replaceAll('{group}', gname)
      .replaceAll('{count}', gcnt)
      .replaceAll('{rules}', rulesTxt).replaceAll('{luat}', rulesTxt);
    $('ruleWelPreview').textContent = rendered;
  }

  function loadBoxRules() {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.rules.get', botArg({groupId: gid})).then(r => {
      if (!r) return;
      if ($('ruleEnabled')) $('ruleEnabled').checked = r.enabled !== false;
      if ($('ruleWelOn')) $('ruleWelOn').checked = r.welcomeCaptionEnabled !== false;
      if ($('ruleContent')) $('ruleContent').value = r.content || '';
      if ($('ruleWelCaption')) $('ruleWelCaption').value = r.welcomeCaption || DEFAULT_RULE_WEL;
      if ($('rulePfxLbl')) $('rulePfxLbl').textContent = r.prefix || ',';
      renderRuleWelPreview();
    });
  }

  function loadBoxCmds() {
    const gid = $('featGrpSel').value; if (!gid) return;
    loadBoxRules();
    req('group.commands.get', botArg({groupId: gid})).then(r => {
      if (!r) return;
      boxCmdCache = r.commands || [];
      $('boxCmdStat').textContent = `Đang tắt riêng box này: ${r.offCount || 0} lệnh (Tổng ${r.total || 0})`;
      renderBoxCmdList();
    });
  }

  function renderBoxCmdList() {
    const q = stripVn(($('boxCmdSearch').value || '').trim());
    const list = q ? boxCmdCache.filter(c => stripVn(c.name + ' ' + (c.alias || []).join(' ') + ' ' + (c.description || '')).includes(q)) : boxCmdCache;
    if (!list.length) { $('boxCmdList').innerHTML = '<div class="mu" style="padding:10px">Không có lệnh phù hợp.</div>'; return; }
    $('boxCmdList').innerHTML = list.slice(0, 150).map(c => {
      const on = !c.boxOff && c.globalStatus !== false;
      const gOff = c.globalStatus === false ? ' <span class="err">(tắt global)</span>' : '';
      return `<div class="cmdRow">
        <span><b>${esc(c.name)}</b>${gOff} <span class="mu">${esc((c.description || '').slice(0, 48))}</span></span>
        <label class="sw"><input type="checkbox" data-bcmd="${esc(c.name)}" ${on ? 'checked' : ''} ${c.globalStatus === false ? 'disabled' : ''}><span></span></label>
      </div>`;
    }).join('');
  }

  function syncGrpFromResp(r) {
    if (!r || !r.groupId) return;
    const g = grpCache.find(x => String(x.id) === String(r.groupId));
    if (g) {
      if (typeof r.botOn === 'boolean') g.botOn = r.botOn;
      if (r.anti) g.anti = r.anti;
      if (r.events) g.events = r.events;
    }
    if (typeof r.dlAuto === 'boolean') { if (r.dlAuto) dlAutoSet.add(String(r.groupId)); else dlAutoSet.delete(String(r.groupId)); }
    if (typeof r.isSlientAll === 'boolean') muteAllMap[String(r.groupId)] = r.isSlientAll;
    renderSelectedGroup();
  }

  function loadMembers() {
    const gid = $('featGrpSel').value; if (!gid) return;
    const q = $('memSearch').value.trim();
    req('group.members.list', botArg({groupId: gid, filter: curMemFilter, q, limit: 100})).then(r => {
      if (!r) return;
      const list = r.members || [];
      $('memRows').innerHTML = list.map(m => {
        const av = m.avatar ? `<img class="av" src="${esc(m.avatar)}" alt="">` : '';
        const role = m.groupRole === 'owner' ? '<span class="warn">Trưởng nhóm</span>' : (m.groupRole === 'deputy' ? '<span class="ok">Phó nhóm</span>' : 'Thành viên');
        return `<tr>
          <td><div class="row">${av}<div><b>${esc(m.name)}</b><div class="mu" style="font-size:11px">${esc(m.uid)}</div></div></div></td>
          <td>${role}</td><td>${esc(m.msgCount || 0)}</td><td>${esc(m.botRoleLabel || 'Bình thường')}</td>
          <td class="row">
            <button class="sm p" data-mact="${m.isAdmin ? 'remove_admin' : 'add_admin'}" data-muid="${esc(m.uid)}">${m.isAdmin ? '-Admin' : '+Admin'}</button>
            <button class="sm d" data-mact="${m.isBlocked ? 'unblock_bot' : 'block_bot'}" data-muid="${esc(m.uid)}">${m.isBlocked ? 'Mở chặn' : 'Chặn'}</button>
            <button class="sm w" data-mact="mute" data-muid="${esc(m.uid)}">Mute</button>
            <button class="sm g" data-mact="bypass" data-muid="${esc(m.uid)}">+Bypass</button>
          </td>
        </tr>`;
      }).join('') || '<tr><td colspan="5" class="mu">Không có thành viên (thử bấm "Tải tên TV box này").</td></tr>';
    });
  }

  function colorizeMixHtml(text) {
    let ci = 0;
    return Array.from(String(text || '')).map(ch => {
      if (ch === '\n') return '<br>';
      if (!ch.trim()) return esc(ch);
      const col = MIX_HEX[ci++ % MIX_HEX.length];
      return `<span style="color:${col}">${esc(ch)}</span>`;
    }).join('');
  }

  function renderGlobalPreview() {
    if (!$('livePreviewCard')) return;
    const aid = selBot();
    const curB = botsCache.find(b => String(b.author_id || b.imei || '') === aid);
    const pfx = (curB && curB.prefix) ? String(curB.prefix) : ',';
    const bName = (curB && (curB.username || curB.author_id)) || 'Bot';
    const tSz = Math.max(8, Math.min(24, parseInt(($('stTitleSz') && $('stTitleSz').value) || '12', 10) || 12));
    const bSz = Math.max(8, Math.min(24, parseInt(($('stBodySz') && $('stBodySz').value) || '12', 10) || 12));
    const bold = !!curStyleState.bold_all;
    const gc = !!curStyleState.gc_all;
    const gcv = !!curStyleState.gcv_all;
    const italic = !!curStyleState.italic_all;
    const mix = !!curStyleState.mix_all;

    $('pvAcctMeta').textContent = `Acc: ${bName} • Prefix: ${pfx} • Tiêu đề ${tSz}px / Nội dung ${bSz}px`;
    $('pvUserCmd').textContent = `${pfx}menu`;

    const reactOn = curGlobalState.cmdAutoReact != null ? !!curGlobalState.cmdAutoReact : !!($('cmdReactOn') && $('cmdReactOn').checked);
    const reactIcon = ($('cmdReactIcon') && $('cmdReactIcon').value.trim()) || '/-thanks';
    const rPill = $('pvReactPill');
    if (rPill) {
      rPill.style.display = reactOn ? 'inline-flex' : 'none';
      rPill.textContent = reactIcon;
    }

    const deco = [];
    if (gc || gcv) deco.push('underline');
    if (gcv) deco.push('line-through');
    const cssDeco = deco.length ? deco.join(' ') : 'none';

    const tEl = $('pvTitleText');
    tEl.style.fontSize = tSz + 'px';
    tEl.style.fontWeight = (bold || !italic) ? '700' : '400';
    tEl.style.fontStyle = italic ? 'italic' : 'normal';
    tEl.style.textDecoration = cssDeco;
    tEl.style.color = mix ? '' : '#15a85f';
    if (mix) tEl.innerHTML = colorizeMixHtml('SUCCESS');
    else tEl.textContent = 'SUCCESS';

    const bodyTxt = `Gõ ${pfx}menu để xem danh sách lệnh\nGõ ${pfx}help để xem hướng dẫn sử dụng bot`;
    const bEl = $('pvBodyText');
    bEl.style.fontSize = bSz + 'px';
    bEl.style.fontWeight = bold ? '700' : '400';
    bEl.style.fontStyle = italic ? 'italic' : 'normal';
    bEl.style.textDecoration = cssDeco;
    bEl.style.color = mix ? '' : '#e5e7eb';
    if (mix) bEl.innerHTML = colorizeMixHtml(bodyTxt);
    else bEl.innerHTML = esc(bodyTxt).replace(/\n/g, '<br>');

    const ghostOn = !!curGlobalState.ghostStatus;
    const undoOn = !!curGlobalState.undoMode;
    $('pvBehaviorBadges').innerHTML =
      `<span class="pvBadge ${ghostOn ? 'warn' : ''}">${ghostOn ? '⏱ Tự xoá sau 60s (Ghost BẬT)' : '⏱ Ghost: TẮT (giữ tin nhắn)'}</span>` +
      `<span class="pvBadge ${undoOn ? 'on' : ''}">${undoOn ? '❤️ Thả tim thu hồi tin bot (Undo BẬT)' : '❤️ Undo thả tim: TẮT'}</span>`;

    const privOff = !!curGlobalState.privateChatOff;
    const autoFr = !!curGlobalState.autoAcceptFriend;
    $('pvFeatureBadges').innerHTML =
      `<span class="pvBadge ${privOff ? 'warn' : ''}">${privOff ? '🔒 Chat riêng: TẮT (chỉ rep nhóm)' : '💬 Chat riêng: BẬT'}</span>` +
      `<span class="pvBadge ${autoFr ? 'on' : ''}">${autoFr ? '🤝 Tự kết bạn: BẬT' : '🤝 Tự kết bạn: TẮT'}</span>` +
      `<span class="pvBadge ${curAntiAddOn ? 'warn' : ''}">${curAntiAddOn ? '🚪 AntiAdd: BẬT (tự rời khi bị add)' : '🚪 AntiAdd: TẮT'}</span>` +
      `<span class="pvBadge ${curRepReactOn ? 'on' : ''}">${curRepReactOn ? '🎲 Rep-react: BẬT' : '🎲 Rep-react: TẮT'}</span>`;
  }

  // --- FEATURES TAB ---
  function loadFeatures() {
    req('features.get', botArg()).then(r => {
      if (!r) return;
      const gs = r.globalSettings || {}, st = r.style || {};
      curGlobalState = Object.assign({}, gs);
      curStyleState = Object.assign({}, st);
      curAntiAddOn = !!(r.antiAdd && r.antiAdd.enabled);
      curRepReactOn = !!(r.repReact && r.repReact.enabled);
      $('globalFeatGrid').innerHTML = GLOBAL_FEATS.map(([k, t, d]) => {
        const on = k === 'repReact' ? curRepReactOn : (k === 'antiAdd' ? curAntiAddOn : !!gs[k]);
        return swCardHtml(t, d, 'data-feat', k, on);
      }).join('');
      $('styleGrid').innerHTML = STYLE_DEFS.map(([k, t, d]) => swCardHtml(t, d, 'data-style', k, !!st[k])).join('');
      const ts = st.titleFontSize || 12, bs = st.bodyFontSize || 12;
      $('stTitleSz').value = ts; if ($('stTitleRange')) $('stTitleRange').value = ts;
      $('stBodySz').value = bs; if ($('stBodyRange')) $('stBodyRange').value = bs;
      if ($('cmdReactIcon') && gs.cmdReactIcon) $('cmdReactIcon').value = gs.cmdReactIcon;
      if ($('cmdReactOn')) { $('cmdReactOn').checked = !!gs.cmdAutoReact; setCardOn('scCmdReact', !!gs.cmdAutoReact); }
      dlAutoSet = new Set((r.dlAuto || []).map(String));
      if (r.antiThresholds) $('antiThVal').value = r.antiThresholds.kickThreshold || 7;
      renderGlobalPreview();
      fOut('features.get (' + (r.author_id || '') + ')', {activeGroups: r.activeGroupsCount, commands: `${r.totalCommands - r.disabledCommandsCount}/${r.totalCommands}`, maintenance: (r.maintenance || []).length});
    });
  }

  function loadCmds() {
    req('bot.commands', botArg()).then(r => { cmdCache = (r && r.commands) || []; renderCmdList(); });
  }

  // --- SMART USER NAME SEARCH & CHECK-IN ---
  function selectUser(uid, name) {
    $('roleUid').value = uid;
    $('aclUid').value = uid;
    const b = $('selUserBadge');
    b.style.display = 'inline-flex';
    b.innerHTML = `Đang chọn: <b>${esc(name || uid)}</b> (${esc(uid)})`;
  }

  function runUserSearch() {
    const q = ($('userSearchInput').value || '').trim();
    req('user.search', botArg({q, limit: 25})).then(r => {
      if (!r) return;
      const list = r.users || [];
      $('userSearchBox').innerHTML = list.map(u => {
        const av = u.avatar ? `<img class="av" src="${esc(u.avatar)}" alt="">` : '';
        const tags = [
          u.isDev ? '<span class="tag t-ws">Dev</span>' : '',
          u.isHighAdmin ? '<span class="tag t-ev">High</span>' : '',
          u.isAdmin ? '<span class="tag t-out">Admin</span>' : '',
          u.hasBypass ? '<span class="tag t-in">Bypass</span>' : '',
          u.isBlocked ? '<span class="tag" style="color:#fca5a5">Blocked</span>' : '',
          u.webId ? `<span class="tag">#${esc(u.webId)}</span>` : ''
        ].filter(Boolean).join('');
        const grps = (u.groups && u.groups.length) ? ` • ${esc(u.groups.slice(0, 2).join(', '))}` : '';
        return `<div class="fi row" style="justify-content:space-between;padding:5px 2px">
          <div class="row" style="min-width:0;flex:1">${av}<div style="min-width:0"><div><b>${esc(u.name)}</b> ${tags}</div><div class="mu" style="font-size:11px">${esc(u.uid)}${grps}</div></div></div>
          <div class="row">
            <button class="sm" data-upick="${esc(u.uid)}" data-uname="${esc(u.name)}">Chọn</button>
            <button class="sm p" data-urole="${u.isAdmin ? 'remove_admin' : 'add_admin'}" data-uid="${esc(u.uid)}">${u.isAdmin ? '-Adm' : '+Adm'}</button>
            <button class="sm ${u.hasBypass ? 'd' : 'g'}" data-uacl="${u.hasBypass ? 'revoke' : 'grant'}" data-uid="${esc(u.uid)}">${u.hasBypass ? '-Byp' : '+Byp'}</button>
            <button class="sm d" data-urole="${u.isBlocked ? 'unblock_bot' : 'block_bot'}" data-uid="${esc(u.uid)}">${u.isBlocked ? 'Mở' : 'Chặn'}</button>
          </div>
        </div>`;
      }).join('') || '<div class="mu">Không tìm thấy user. Bấm "Đồng bộ bạn bè" hoặc "Tải tên TV box này" ở tab Nhóm để có thêm tên!</div>';
    });
  }

  function loadCheckinCfg() {
    req('checkin.config.get').then(r => {
      if (!r) return;
      $('ddEnabled').checked = !!r.enabled; setCardOn('scDdEn', r.enabled);
      $('ddApiBase').value = r.api_base || 'https://sangdev.online';
      $('ddFixedAmt').value = r.fixed_amount != null ? r.fixed_amount : '';
      $('ddStreak').value = (r.streak_rewards || []).join(',');
      $('ddDesc').value = r.description_template || 'Điểm danh Zalo (Ngày {day})';
      $('ddTokSt').textContent = r.has_token ? `Token: ${r.token_preview} (${r.token_source})` : 'Token: CHƯA SET';
      $('ddStat').textContent = `Hôm nay: ${r.today_count || 0} • LK: ${r.linked_count || 0} • 1 lần/ngày`;
    });
  }

  function loadCheckinUsers() {
    const q = ($('ddUserSearch').value || '').trim();
    req('checkin.users.list', botArg({q})).then(r => {
      if (!r) return;
      const list = r.users || [];
      $('ddUsersBox').innerHTML = list.map(u => {
        const st = u.checked_today ? '<span class="ok">Đã điểm danh ✅</span>' : '<span class="mu">Chưa</span>';
        return `<tr>
          <td><b>${esc(u.zalo_name)}</b><div class="mu" style="font-size:11px">${esc(u.zalo_uid)}</div></td>
          <td>#${esc(u.web_id || '-')} ${esc(u.web_name || '')}</td>
          <td>${st}</td>
          <td>${esc(u.streak || 0)} / ${esc(u.total_days || 0)}</td>
          <td>${esc(Number(u.total_earned || 0).toLocaleString('vi-VN'))}đ</td>
          <td class="row">
            <button class="sm w" data-dd-act="reset_today" data-zuid="${esc(u.zalo_uid)}" data-wid="${esc(u.web_id || '')}">Reset ngày</button>
            <button class="sm d" data-dd-act="unlink" data-zuid="${esc(u.zalo_uid)}" data-wid="${esc(u.web_id || '')}">Huỷ LK</button>
          </td>
        </tr>`;
      }).join('') || '<tr><td colspan="6" class="mu">Không có user nào.</td></tr>';
    });
  }

  function renderCmdList() {
    const q = ($('cmdSearch').value || '').trim().toLowerCase(), flt = $('cmdFilter').value;
    const list = cmdCache.filter(c => {
      if (flt === 'on' && c.status === false) return false;
      if (flt === 'off' && c.status !== false) return false;
      if (flt === 'maint' && !c.maintenance) return false;
      if (!q) return true;
      return String(c.name || '').toLowerCase().includes(q) || (c.alias || []).some(a => String(a).toLowerCase().includes(q));
    });
    $('cmdCount').textContent = `${list.length}/${cmdCache.length} lệnh`;
    if (!list.length) { $('cmdListBox').innerHTML = '<div class="mu" style="padding:10px">Không có lệnh phù hợp.</div>'; return; }
    $('cmdListBox').innerHTML = list.slice(0, 150).map(c => {
      const on = c.status !== false, mt = !!c.maintenance, perm = Number(c.permission || 0);
      const pOpts = [0,1,2,3,4,5,6].map(p => `<option value="${p}" ${perm === p ? 'selected' : ''}>P${p}</option>`).join('');
      return `<div class="cmdRow">
        <span><b>${esc(c.name)}</b> <span class="mu">${c.alias && c.alias.length ? '(' + esc(c.alias.join(', ')) + ')' : ''}</span></span>
        <span class="row">
          <select class="sm" data-cmd-perm="${esc(c.name)}" style="padding:2px 4px;font-size:11px">${pOpts}</select>
          <button class="sm ${mt ? 'w' : ''}" data-cmd-maint="${esc(c.name)}" data-en="${mt ? '0' : '1'}">${mt ? 'Bảo trì: BẬT' : 'Bảo trì'}</button>
          <button class="sm ${on ? 'g' : 'd'}" data-cmd-tog="${esc(c.name)}" data-st="${on ? '0' : '1'}">${on ? 'BẬT' : 'TẮT'}</button>
        </span>
      </div>`;
    }).join('');
  }

  // --- DOCS TAB ---
  function loadDocs(force) {
    if (docsCache && !force) { renderDocs(); return; }
    req('api.docs').then(r => { if (!r) return; docsCache = r; renderDocs(); });
  }

  function renderDocs() {
    if (!docsCache) return;
    const conn = docsCache.connection || {}, eps = conn.endpoints || [];
    $('docsEndpoints').innerHTML =
      `<div class="kv"><span class="mu">HTTP Base</span><code>${esc(conn.http_base || '')}</code><button class="sm" data-copy="${esc(conn.http_base || '')}">Copy</button></div>` +
      `<div class="kv"><span class="mu">WebSocket URL</span><code>${esc(conn.ws_url || '')}</code><button class="sm" data-copy="${esc(conn.ws_url || '')}">Copy</button></div>` +
      `<div style="overflow:auto"><table><thead><tr><th>Method</th><th>Path</th><th>Auth</th><th>Mô tả</th></tr></thead><tbody>` +
      eps.map(e => `<tr><td><span class="tag t-ws">${esc(e.method)}</span></td><td><code>${esc(e.path)}</code></td><td>${e.auth ? '<span class="warn">Auth</span>' : '<span class="ok">Public</span>'}</td><td class="mu">${esc(e.desc)}</td></tr>`).join('') +
      `</tbody></table></div>`;
    $('docsAuth').innerHTML = (conn.auth_methods || []).map(a =>
      `<div class="opItem"><b>${esc(a.title)}</b><div class="mu" style="font-size:12px">${(a.steps || []).map(s => '• ' + esc(s)).join('<br>')}</div></div>`
    ).join('');
    const notes = docsCache.architecture_notes || [];
    if ($('docsNotes')) {
      $('docsNotes').innerHTML = notes.length
        ? `<div class="opItem"><b style="color:var(--ok)">Quy tắc hệ thống &amp; Cách ly tài khoản (v${esc(docsCache.version || '')})</b><div class="mu" style="font-size:12px">${notes.map(n => '• ' + esc(n)).join('<br>')}</div></div>`
        : '';
    }
    renderWorkflows();
    renderQrStates();
    renderSnippet();
    const grps = ['all'].concat(Array.from(new Set((docsCache.ops || []).map(o => o.group))));
    $('opsGrpFilter').innerHTML = grps.map(g =>
      `<button class="chip ${curOpGrp === g ? 'active' : ''}" data-op-grp="${esc(g)}">${esc(g === 'all' ? 'Tất cả' : g)}</button>`
    ).join('');
    renderOpsList();
  }

  function renderWorkflows() {
    const wfs = (docsCache && docsCache.workflows) || [];
    if (!wfs.length || !$('docsWfTabs')) return;
    if (!wfs.some(w => w.id === curWfId)) curWfId = wfs[0].id;
    $('docsWfTabs').innerHTML = wfs.map(w =>
      `<button class="chip ${w.id === curWfId ? 'active' : ''}" data-wf="${esc(w.id)}">${esc(w.title)}</button>`
    ).join('');
    const wf = wfs.find(w => w.id === curWfId) || wfs[0];
    $('docsWfSummary').textContent = wf.summary || '';
    $('docsWfBody').innerHTML = (wf.steps || []).map((st, idx) => {
      const dStr = JSON.stringify(st.d || {});
      return `<div class="opItem">
        <div class="opHead">
          <span><b>Bước ${idx + 1}: ${esc(st.title)}</b> <span class="opName">${esc(st.op)}</span></span>
          <span class="row">
            <button class="sm" data-copy="${esc(JSON.stringify({op: st.op, id: idx + 1, d: st.d || {}}))}">Copy</button>
            <button class="sm p" data-try-op="${esc(st.op)}" data-try-d="${esc(dStr)}">Nạp vào Tester</button>
          </span>
        </div>
        <div class="mu" style="font-size:12px">${esc(st.note || '')}</div>
        <div style="font:11px ui-monospace,monospace;color:#93c5fd">d: ${esc(dStr)}</div>
      </div>`;
    }).join('');
  }

  function renderQrStates() {
    const qe = docsCache && docsCache.qr_events;
    if (!qe || !$('docsQrStates')) return;
    const rows = (qe.states || []).map(s =>
      `<tr><td><span class="tag t-ws">${esc(s.status)}</span></td><td>${esc(s.meaning)}</td><td class="mu">${esc(s.action)}</td></tr>`
    ).join('');
    $('docsQrStates').innerHTML = `<table><thead><tr><th>status</th><th>Ý nghĩa</th><th>Xử lý trên Web/Client</th></tr></thead><tbody>${rows}</tbody></table>`;
  }

  function renderSnippet() {
    if (!docsCache || !docsCache.snippets) return;
    $('docsSnippet').textContent = docsCache.snippets[curSnip] || '';
    document.querySelectorAll('button[data-snip]').forEach(b => b.classList.toggle('active', b.dataset.snip === curSnip));
  }

  function renderOpsList() {
    if (!docsCache) return;
    const q = stripVn(($('opsSearch').value || '').trim());
    const list = (docsCache.ops || []).filter(o => {
      if (curOpGrp !== 'all' && o.group !== curOpGrp) return false;
      if (!q) return true;
      return stripVn(o.op).includes(q) || stripVn(o.title).includes(q) || stripVn(o.description).includes(q);
    });
    $('opsCount').textContent = String(list.length);
    $('opsListBox').innerHTML = list.map(o => {
      const exObj = o.example ? o.example : {op: o.op, id: 1, d: {}};
      const exStr = JSON.stringify(exObj.d || {});
      const pktStr = JSON.stringify(exObj);
      return `<div class="opItem">
        <div class="opHead">
          <span><span class="opName">${esc(o.op)}</span> <span class="tag">${esc(o.group)}</span> <b>${esc(o.title)}</b></span>
          <span class="row">
            <button class="sm" data-copy="${esc(pktStr)}">Copy JSON</button>
            <button class="sm p" data-try-op="${esc(o.op)}" data-try-d="${esc(exStr)}">Thử ngay</button>
          </span>
        </div>
        <div class="mu" style="font-size:12px">${esc(o.description)}</div>
        <div style="font:11px ui-monospace,monospace;color:#93c5fd">d: ${esc(JSON.stringify(o.params || {}))}</div>
      </div>`;
    }).join('') || '<div class="mu">Không tìm thấy API phù hợp.</div>';
  }

  function connect() {
    if (!loggedIn) return;
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    const proto = location.protocol === 'https:' ? 'wss' : 'ws';
    ws = new WebSocket(`${proto}://${location.host}/ws`);
    ws.onopen = () => {
      retry = 1000; $('dot').classList.add('on'); $('conn').textContent = 'Online';
      if (liveOn) req('sub', {channels: ['msg', 'out', 'event']});
    };
    ws.onmessage = ev => {
      let m; try { m = JSON.parse(ev.data); } catch (e) { return; }
      if (m.id && pend[m.id]) { const p = pend[m.id]; delete pend[m.id]; if (m.ok) p.res(m.d); else p.rej(m.e || 'error'); return; }
      if (m.ev === 'welcome' && m.d) {
        if (m.d.status) setStatus(m.d.status);
        if (m.d.qr) setQr(m.d.qr);
        if (m.d.bots) renderBots(m.d.bots);
        if (m.d.items) { const f = $('feed'); f.innerHTML = ''; m.d.items.slice().reverse().forEach(pushFeed); }
        loadApiCfg(); loadIconCfg(); loadAdv(); loadAdvGroups(false);
      } else if (m.ev === 'qr') setQr(m.d);
      else if (m.ev === 'status') setStatus(m.d);
      else if (m.ev === 'msg' || m.ev === 'out' || m.ev === 'event') {
        pushFeed(m.d);
        if ((m.ev === 'msg' || m.ev === 'out') && $('tab-groups').classList.contains('active') && curSubTab === 'chat') {
          const curGid = $('featGrpSel').value, aid = selBot();
          if (curGid && String(m.d.tid || '') === curGid && (!aid || !m.d.b || String(m.d.b) === aid)) {
            appendChatBubble(m.d);
          }
        }
      }
      else if (m.ev === 'auth_required') showGate('Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.');
    };
    ws.onclose = () => {
      if (!loggedIn) return;
      $('dot').classList.remove('on'); $('conn').textContent = 'Reconnecting...';
      retryTimer = setTimeout(connect, retry); retry = Math.min(15000, retry * 1.7);
    };
  }

  function reloadForActiveAccount() {
    if (!loggedIn) return;
    renderBotSelector(botsCache);
    loadIconCfg(); loadAdv(); loadAdvGroups(false); loadBg();
    multiSel.clear(); grpCache = []; cmdCache = []; boxCmdCache = [];
    if ($('tab-groups').classList.contains('active')) { loadFeaturesLight(); loadGroupListForFeat(false); }
    if ($('tab-features').classList.contains('active')) { loadFeatures(); loadCmds(); }
    else { renderGlobalPreview(); }
  }

  // Static listeners (CSP nonce-safe, zero inline handlers)
  $('loginForm').addEventListener('submit', doLogin);
  $('btnWebLogout').addEventListener('click', doLogout);
  $('activeBot').addEventListener('change', reloadForActiveAccount);
  $('btnCopyAcctToggle').addEventListener('click', () => $('copyAcctPanel').classList.toggle('open'));
  $('btnCopyAcctDo').addEventListener('click', () => {
    const dst = $('copyDstBot').value, src = selBot();
    if (!src || !dst) { alert('Cần chọn 2 tài khoản Zalo khác nhau!'); return; }
    req('account.settings.copy', {
      from_author_id: src, to_author_id: dst,
      copyGlobal: $('cpGlobal').checked, copyStyle: $('cpStyle').checked,
      copyThresholds: $('cpTh').checked, copyAdv: $('cpAdv').checked, copyAcl: $('cpAcl').checked
    }).then(r => { out('account.settings.copy', r); $('copyAcctPanel').classList.remove('open'); });
  });
  document.querySelectorAll('.tabBtn').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));

  // Control tab
  $('btnQrStart').addEventListener('click', () => req('qr.start', {force: true}));
  $('btnQrCancel').addEventListener('click', () => req('qr.cancel'));
  $('btnLogoutAll').addEventListener('click', () => { if (confirm('Xoá hết tài khoản Zalo & cookie để quét QR mới?')) req('bot.logout', {start_qr: true}).then(() => { req('bot.list'); req('status'); }); });
  $('btnExportSession').addEventListener('click', () => {
    const pw = prompt('Nhập lại mật khẩu quản trị để xuất backup:'); if (!pw) return;
    req('session.export', {password: pw}).then(r => { if (r && r.b64) $('apiOut').textContent = 'SESSION_JSON_B64=\n' + r.b64; });
  });
  $('btnBotRefresh').addEventListener('click', () => req('bot.list'));
  $('btnSendZalo').addEventListener('click', () => req('zalo.send', botArg({threadId: $('tid').value.trim(), threadType: $('ttype').value, text: $('msg').value})).then(r => out('zalo.send', r)));
  $('btnCallZalo').addEventListener('click', () => {
    let kw = {}; try { kw = $('kwargs').value.trim() ? JSON.parse($('kwargs').value) : {}; } catch (e) { $('apiOut').textContent = 'JSON kwargs lỗi'; return; }
    req('zalo.call', botArg({method: $('method').value.trim(), kwargs: kw})).then(r => out('zalo.call', r));
  });
  $('btnLoadAdv').addEventListener('click', loadAdv);
  $('btnAdvBroadcast').addEventListener('click', () => req('adv.broadcast', botArg()).then(r => out('adv.broadcast', r)));
  $('advOn').addEventListener('change', () => setCardOn('scAdvOn', $('advOn').checked));
  $('advTextOn').addEventListener('change', () => setCardOn('scAdvTxt', $('advTextOn').checked));
  $('advCardOn').addEventListener('change', () => setCardOn('scAdvCard', $('advCardOn').checked));
  $('btnSaveAdv').addEventListener('click', () => {
    req('adv.update', botArg({
      on: $('advOn').checked, text_enabled: $('advTextOn').checked,
      interval_min: parseInt($('advInt').value || '60', 10),
      mode: $('advMode').value, content: $('advText').value,
      card: {enabled: $('advCardOn').checked, user_id: $('advCardUid').value.trim(), phone: $('advCardPhone').value.trim(), message: $('advCardMsg').value},
      compact: true
    })).then(r => out('adv.update', r));
  });
  $('btnLoadAdvGroups').addEventListener('click', () => loadAdvGroups(false));
  $('btnSyncAdvGroups').addEventListener('click', () => loadAdvGroups(true));
  $('advGrpSearch').addEventListener('input', filterAdvGroups);
  $('btnAdvAllOn').addEventListener('click', () => req('adv.groups.update', botArg({selectAll: true})).then(renderAdvGroups));
  $('btnAdvAllOff').addEventListener('click', () => req('adv.groups.update', botArg({clearAll: true})).then(renderAdvGroups));
  $('bgScope').addEventListener('change', loadBg);
  $('btnUploadBg').addEventListener('click', () => {
    const f = $('bgFile').files[0]; if (!f) { out('bg.set', {error: 'Chọn file ảnh trước'}); return; }
    const rd = new FileReader();
    rd.onload = () => req('bg.set', botArg({scope: $('bgScope').value, image_b64: rd.result})).then(r => { out('bg.set', r); loadBg(); });
    rd.readAsDataURL(f);
  });
  $('btnResetBg').addEventListener('click', () => req('bg.reset', botArg({scope: $('bgScope').value})).then(r => { out('bg.reset', r); loadBg(); }));
  $('btnLoadBg').addEventListener('click', loadBg);
  $('apiMasterBtn').addEventListener('click', () => req('api.config.update', {enabled: !apiEnabled}).then(renderApiCfg));
  $('cmdReactOn').addEventListener('change', () => {
    curGlobalState.cmdAutoReact = $('cmdReactOn').checked;
    setCardOn('scCmdReact', $('cmdReactOn').checked);
    renderGlobalPreview();
  });
  $('cmdReactIcon').addEventListener('input', renderGlobalPreview);
  $('btnSaveIconCfg').addEventListener('click', () => req('icon.settings.update', botArg({cmdAutoReact: $('cmdReactOn').checked, cmdReactIcon: $('cmdReactIcon').value})).then(r => { out('icon.settings.update', r); renderGlobalPreview(); }));
  $('btnSendIcon').addEventListener('click', () => req('zalo.react', botArg({threadId: $('rTid').value.trim(), msgId: $('rMid').value.trim(), cliMsgId: $('rCid').value.trim(), icon: $('rIcon').value.trim() || '/-heart'})).then(r => out('zalo.react', r)));
  $('liveBtn').addEventListener('click', () => { liveOn = !liveOn; $('liveBtn').textContent = liveOn ? 'Live: BẬT' : 'Live: TẮT'; $('liveBtn').className = liveOn ? 'g' : ''; req(liveOn ? 'sub' : 'unsub', {channels: ['msg', 'out', 'event']}); });
  $('btnLoadStore').addEventListener('click', () => req('data.list', {limit: 60}).then(r => { const f = $('feed'); f.innerHTML = ''; ((r && r.items) || []).reverse().forEach(pushFeed); }));
  $('btnClearStore').addEventListener('click', () => { if (confirm('Xoá toàn bộ JSON store?')) req('data.clear').then(() => { $('feed').innerHTML = '<div class="mu">Đã xoá</div>'; req('status'); }); });

  // Groups tab (2-column Box Manager)
  $('btnGrpListLoad').addEventListener('click', () => loadGroupListForFeat(false));
  $('btnSysSyncGroups').addEventListener('click', () => req('group.sync', botArg()).then(r => { gOut('group.sync', {synced: r && r.synced_count, members: r && r.synced_members}); loadGroupListForFeat(false); }));
  $('grpFilter').addEventListener('input', () => { renderGroupDropdown(); renderSelectedGroup(); });
  $('boxFilterChips').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-bf]'); if (!b) return;
    boxFilter = b.dataset.bf;
    $('boxFilterChips').querySelectorAll('.chip').forEach(c => c.classList.toggle('active', c.dataset.bf === boxFilter));
    renderGroupDropdown(); renderSelectedGroup();
  });
  $('boxListSide').addEventListener('click', ev => {
    if (ev.target.closest('.sw') || ev.target.closest('input[data-mbox]')) return;
    const row = ev.target.closest('.boxRow[data-pick-gid]'); if (!row) return;
    $('featGrpSel').value = row.dataset.pickGid;
    renderGroupDropdown(); renderSelectedGroup();
    if (curSubTab === 'chat') loadBoxChat();
    if (curSubTab === 'cmds') loadBoxCmds();
    if (curSubTab === 'members') loadMembers();
  });
  $('boxListSide').addEventListener('change', ev => {
    const mcb = ev.target.closest('input[data-mbox]');
    if (mcb) {
      if (mcb.checked) multiSel.add(mcb.dataset.mbox); else multiSel.delete(mcb.dataset.mbox);
      $('multiCnt').textContent = `${multiSel.size} box`;
      return;
    }
    const sw = ev.target.closest('input[data-row-boton]');
    if (sw) {
      const gid = sw.dataset.rowBoton, on = sw.checked;
      req('group.bot.toggle', botArg({groupId: gid, enabled: on})).then(r => {
        const g = grpCache.find(x => String(x.id) === gid); if (g) g.botOn = on;
        renderGroupDropdown(); renderSelectedGroup(); gOut('group.bot.toggle', r);
      });
    }
  });
  $('boxSubTabs').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-st]'); if (!b) return;
    showSubTab(b.dataset.st);
  });
  $('btnChatReload').addEventListener('click', loadBoxChat);
  $('btnBoxChatSend').addEventListener('click', () => sendBoxChat(null));
  $('boxChatInput').addEventListener('keydown', ev => { if (ev.key === 'Enter' && !ev.shiftKey) { ev.preventDefault(); sendBoxChat(null); } });
  $('sub-chat').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-quick-txt]'); if (!b) return;
    sendBoxChat(b.dataset.quickTxt);
  });
  $('btnBoxCmdLoad').addEventListener('click', loadBoxCmds);
  $('ruleWelOn').addEventListener('change', renderRuleWelPreview);
  $('ruleEnabled').addEventListener('change', renderRuleWelPreview);
  $('ruleWelCaption').addEventListener('input', renderRuleWelPreview);
  $('ruleContent').addEventListener('input', renderRuleWelPreview);
  $('ruleVarChips').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-rvar]'); if (!b) return;
    const inp = $('ruleWelCaption'), v = b.dataset.rvar || '';
    const start = inp.selectionStart != null ? inp.selectionStart : inp.value.length;
    const end = inp.selectionEnd != null ? inp.selectionEnd : inp.value.length;
    inp.value = inp.value.slice(0, start) + v + inp.value.slice(end);
    inp.focus();
    try { inp.setSelectionRange(start + v.length, start + v.length); } catch (e) {}
    renderRuleWelPreview();
  });
  $('btnRuleSave').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) { alert('Hãy chọn 1 box bên trái!'); return; }
    req('group.rules.set', botArg({
      groupId: gid,
      enabled: $('ruleEnabled').checked,
      content: $('ruleContent').value,
      welcomeCaptionEnabled: $('ruleWelOn').checked,
      welcomeCaption: $('ruleWelCaption').value
    })).then(r => { gOut('group.rules.set', r); renderRuleWelPreview(); });
  });
  $('btnRuleDefault').addEventListener('click', () => {
    $('ruleWelCaption').value = DEFAULT_RULE_WEL;
    $('ruleWelOn').checked = true;
    renderRuleWelPreview();
  });
  $('btnRuleClear').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    if (!confirm('Xoá nội dung luật của box này?')) return;
    req('group.rules.set', botArg({groupId: gid, clear: true})).then(r => {
      $('ruleContent').value = '';
      gOut('group.rules.clear', r);
      renderRuleWelPreview();
    });
  });
  $('btnRuleMulti').addEventListener('click', () => {
    const targets = Array.from(multiSel);
    if (!targets.length) { alert('Hãy mở Multi-Box và tích chọn các box cần áp dụng luật!'); return; }
    req('group.rules.set', botArg({
      groupIds: targets,
      enabled: $('ruleEnabled').checked,
      content: $('ruleContent').value,
      welcomeCaptionEnabled: $('ruleWelOn').checked,
      welcomeCaption: $('ruleWelCaption').value
    })).then(r => gOut('group.rules.multi', r));
  });
  $('btnRuleTestSend').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    const aid = selBot();
    const curB = botsCache.find(b => String(b.author_id || b.imei || '') === aid);
    const pfx = (curB && curB.prefix) ? String(curB.prefix) : ',';
    const body = ($('ruleContent').value || '').trim();
    const txt = body ? `📜 LUẬT NHÓM (${pfx}luat)\n\n${body}` : `Nhóm chưa cài luật. Dùng ${pfx}luat set <nội dung>.`;
    req('zalo.send', botArg({threadId: gid, threadType: 'GROUP', text: txt})).then(r => gOut('luat.test', r));
  });
  $('boxCmdSearch').addEventListener('input', renderBoxCmdList);
  $('btnBoxCmdAllOn').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.commands.toggle', botArg({groupId: gid, all: true, enabled: true})).then(loadBoxCmds); });
  $('btnBoxCmdAllOff').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; if (confirm('Tắt tất cả lệnh trong box này?')) req('group.commands.toggle', botArg({groupId: gid, all: true, enabled: false})).then(loadBoxCmds); });
  $('boxCmdList').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-bcmd]'); if (!inp) return;
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.commands.toggle', botArg({groupId: gid, name: inp.dataset.bcmd, enabled: inp.checked})).then(r => {
      const c = boxCmdCache.find(x => x.name === inp.dataset.bcmd); if (c) c.boxOff = !inp.checked;
      $('boxCmdStat').textContent = `Đang tắt riêng box này: ${(r && r.offCount) || 0} lệnh (Tổng ${boxCmdCache.length})`;
      gOut('group.commands.toggle', r);
    });
  });
  $('featGrpSel').addEventListener('change', () => { renderSelectedGroup(); });
  $('btnMultiBoxToggle').addEventListener('click', () => {
    multiOpen = !multiOpen;
    $('multiBoxPanel').classList.toggle('open', multiOpen);
    renderGroupDropdown(); renderMultiBoxList();
  });
  $('btnMultiSelAll').addEventListener('click', () => { grpCache.forEach(g => multiSel.add(String(g.id))); renderGroupDropdown(); renderMultiBoxList(); });
  $('btnMultiClear').addEventListener('click', () => { multiSel.clear(); renderGroupDropdown(); renderMultiBoxList(); });
  $('multiBoxList').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-mbox]'); if (!inp) return;
    if (inp.checked) multiSel.add(inp.dataset.mbox); else multiSel.delete(inp.dataset.mbox);
    $('multiCnt').textContent = `${multiSel.size} box`;
  });
  $('btnMultiCopy').addEventListener('click', () => {
    const src = $('featGrpSel').value, targets = Array.from(multiSel);
    if (!src || !targets.length) { alert('Chọn Box nguồn và tích ít nhất 1 Box đích!'); return; }
    req('group.settings.copy', botArg({fromGroupId: src, toGroupIds: targets})).then(r => { gOut('group.settings.copy', r); loadGroupListForFeat(false); });
  });
  $('gfBotOn').addEventListener('change', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.bot.toggle', botArg({groupId: gid, enabled: $('gfBotOn').checked})).then(r => { const g = grpCache.find(x => String(x.id) === gid); if (g) g.botOn = $('gfBotOn').checked; renderGroupDropdown(); renderSelectedGroup(); gOut('group.bot.toggle', r); }); });
  $('gfDlAuto').addEventListener('change', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.dlauto.toggle', botArg({groupId: gid, enabled: $('gfDlAuto').checked})).then(r => { if ($('gfDlAuto').checked) dlAutoSet.add(gid); else dlAutoSet.delete(gid); setCardOn('scDlAuto', $('gfDlAuto').checked); gOut('group.dlauto.toggle', r); }); });
  $('gfMuteAll').addEventListener('change', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.mute.set', botArg({groupId: gid, action: $('gfMuteAll').checked ? 'mute_all' : 'unmute_all'})).then(r => { muteAllMap[gid] = $('gfMuteAll').checked; setCardOn('scMuteAll', $('gfMuteAll').checked); gOut('group.mute.set', r); }); });
  $('antiGrid').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-anti-key]'); if (!inp) return;
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.anti.set', botArg({groupId: gid, shield: inp.dataset.antiKey, enabled: inp.checked})).then(r => { syncGrpFromResp(r); gOut('group.anti.set', r); });
  });
  $('evGrid').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-ev-key]'); if (!inp) return;
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.events.set', botArg({groupId: gid, event: inp.dataset.evKey, enabled: inp.checked})).then(r => { syncGrpFromResp(r); gOut('group.events.set', r); });
  });
  $('btnAntiAllOn').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.anti.toggle_all', botArg({groupId: gid, enabled: true, compact: true})).then(r => { syncGrpFromResp(r); gOut('anti.toggle_all', r); }); });
  $('btnAntiAllOff').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.anti.toggle_all', botArg({groupId: gid, enabled: false, compact: true})).then(r => { syncGrpFromResp(r); gOut('anti.toggle_all', r); }); });
  $('btnAntiMultiOn').addEventListener('click', () => {
    const targets = Array.from(multiSel); if (!targets.length) { alert('Hãy mở Multi-Box và tích chọn nhóm!'); return; }
    req('group.batch.update', botArg({groupIds: targets, botOn: true, anti: {antiUrl: true, antiQR: true, antiSpam: true, antiCard: true}})).then(r => { gOut('group.batch.update', r); loadGroupListForFeat(); });
  });
  $('btnEvAllOn').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.events.toggle_all', botArg({groupId: gid, enabled: true, compact: true})).then(r => { syncGrpFromResp(r); gOut('events.toggle_all', r); }); });
  $('btnEvAllOff').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.events.toggle_all', botArg({groupId: gid, enabled: false, compact: true})).then(r => { syncGrpFromResp(r); gOut('events.toggle_all', r); }); });
  $('btnSaveBw').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.badwords.update', botArg({groupId: gid, words: $('gfBadWords').value, compact: true})).then(r => { syncGrpFromResp(r); gOut('badwords', r); }); });
  $('btnAntiThSave').addEventListener('click', () => req('anti.threshold.set', botArg({threshold: parseInt($('antiThVal').value || '7', 10)})).then(r => gOut('anti.threshold.set', r)));
  $('btnAntiThAll').addEventListener('click', () => req('anti.threshold.set', botArg({threshold: parseInt($('antiThVal').value || '7', 10), applyAll: true})).then(r => gOut('anti.threshold.set', r)));
  $('btnViolList').addEventListener('click', () => req('group.violations.list', botArg({groupId: $('featGrpSel').value || ''})).then(r => gOut('violations', r)));
  $('btnViolClearGrp').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.violations.clear', botArg({groupId: gid})).then(r => gOut('violations.clear', r)); });
  $('btnViolClearAll').addEventListener('click', () => { if (confirm('Xoá toàn bộ vi phạm Anti của Acc này?')) req('group.violations.clear', botArg({all: true})).then(r => gOut('violations.clear', r)); });
  $('btnMemLoad').addEventListener('click', loadMembers);
  $('btnMemSync').addEventListener('click', () => { const gid = $('featGrpSel').value; if (!gid) return; req('group.members.sync', botArg({groupId: gid, max_fetch: 120})).then(r => { gOut('members.sync', r); loadMembers(); }); });
  $('memSearch').addEventListener('input', () => { if ($('featGrpSel').value) loadMembers(); });
  $('memFilters').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-mf]'); if (!b) return;
    curMemFilter = b.dataset.mf;
    $('memFilters').querySelectorAll('.chip').forEach(c => c.classList.toggle('active', c.dataset.mf === curMemFilter));
    loadMembers();
  });
  $('memRows').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-mact]'); if (!b) return;
    const act = b.dataset.mact, muid = b.dataset.muid, gid = $('featGrpSel').value;
    if (act === 'mute') req('group.mute.set', botArg({groupId: gid, uid: muid, action: 'mute', duration_sec: 3600})).then(r => gOut('mute', r));
    else if (act === 'bypass') req('group.acl.set', botArg({uid: muid, action: 'grant', flag: 'bypass'})).then(r => gOut('acl', r));
    else req('user.role.action', botArg({uid: muid, action: act, compact: true})).then(() => loadMembers());
  });

  // Features tab
  $('btnFeatRefresh').addEventListener('click', loadFeatures);
  $('globalFeatGrid').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-feat]'); if (!inp) return;
    const fk = inp.dataset.feat, on = inp.checked;
    if (fk === 'antiAdd') curAntiAddOn = on;
    else if (fk === 'repReact') curRepReactOn = on;
    else curGlobalState[fk] = on;
    inp.closest('.swCard').classList.toggle('on', on);
    renderGlobalPreview();
    req('features.toggle', botArg({feature: fk, enabled: on})).then(r => { fOut('features.toggle', r); });
  });
  $('styleGrid').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-style]'); if (!inp) return;
    const sk = inp.dataset.style, on = inp.checked;
    curStyleState[sk] = on;
    inp.closest('.swCard').classList.toggle('on', on);
    renderGlobalPreview();
    const p = {}; p[sk] = on;
    req('bot.style.update', botArg(p)).then(r => { fOut('bot.style.update', r); });
  });
  $('stTitleRange').addEventListener('input', () => { $('stTitleSz').value = $('stTitleRange').value; renderGlobalPreview(); });
  $('stTitleSz').addEventListener('input', () => {
    const v = Math.max(8, Math.min(24, parseInt($('stTitleSz').value || '12', 10) || 12));
    $('stTitleRange').value = v; renderGlobalPreview();
  });
  $('stBodyRange').addEventListener('input', () => { $('stBodySz').value = $('stBodyRange').value; renderGlobalPreview(); });
  $('stBodySz').addEventListener('input', () => {
    const v = Math.max(8, Math.min(24, parseInt($('stBodySz').value || '12', 10) || 12));
    $('stBodyRange').value = v; renderGlobalPreview();
  });
  $('btnSaveStyleSz').addEventListener('click', () => {
    const ts = Math.max(8, Math.min(24, parseInt($('stTitleSz').value || '12', 10) || 12));
    const bs = Math.max(8, Math.min(24, parseInt($('stBodySz').value || '12', 10) || 12));
    $('stTitleSz').value = ts; $('stTitleRange').value = ts;
    $('stBodySz').value = bs; $('stBodyRange').value = bs;
    curStyleState.titleFontSize = ts; curStyleState.bodyFontSize = bs;
    renderGlobalPreview();
    req('bot.style.update', botArg({titleFontSize: ts, bodyFontSize: bs})).then(r => fOut('style', r));
  });
  $('btnResetStyle').addEventListener('click', () => {
    const payload = {titleFontSize: 12, bodyFontSize: 12, bold_all: false, gc_all: false, gcv_all: false, italic_all: false, mix_all: false};
    curStyleState = Object.assign({}, payload);
    $('stTitleSz').value = 12; $('stTitleRange').value = 12;
    $('stBodySz').value = 12; $('stBodyRange').value = 12;
    $('styleGrid').querySelectorAll('input[data-style]').forEach(inp => {
      inp.checked = false; inp.closest('.swCard').classList.remove('on');
    });
    renderGlobalPreview();
    req('bot.style.update', botArg(payload)).then(r => fOut('style.reset', r));
  });
  $('btnSysClearCache').addEventListener('click', () => req('system.cache.clear', {}).then(r => fOut('system.cache.clear', r)));
  $('btnSysTursoPush').addEventListener('click', () => req('system.turso.sync', botArg({action: 'push'})).then(r => fOut('system.turso.sync', r)));
  $('btnSysHealth').addEventListener('click', () => req('system.health', {}).then(r => fOut('system.health', r)));
  $('btnTopGlobal').addEventListener('click', () => req('group.chat.top', botArg({n: 15})).then(r => fOut('group.chat.top', r)));
  $('btnApplyRole').addEventListener('click', () => req('user.role.action', botArg({uid: $('roleUid').value.trim(), action: $('roleAct').value, compact: true})).then(r => fOut('user.role.action', r)));
  $('btnUserSearch').addEventListener('click', runUserSearch);
  $('userSearchInput').addEventListener('input', () => {
    if (userSearchTimer) clearTimeout(userSearchTimer);
    userSearchTimer = setTimeout(runUserSearch, 220);
  });
  $('btnFriendsSync').addEventListener('click', () => req('user.friends.sync', botArg()).then(r => { fOut('user.friends.sync', r); runUserSearch(); }));
  $('userSearchBox').addEventListener('click', ev => {
    const bp = ev.target.closest('button[data-upick]');
    if (bp) { selectUser(bp.dataset.upick, bp.dataset.uname); return; }
    const br = ev.target.closest('button[data-urole]');
    if (br) { req('user.role.action', botArg({uid: br.dataset.uid, action: br.dataset.urole, compact: true})).then(r => { fOut('role', r); runUserSearch(); }); return; }
    const ba = ev.target.closest('button[data-uacl]');
    if (ba) { req('group.acl.set', botArg({uid: ba.dataset.uid, action: ba.dataset.uacl, flag: 'bypass'})).then(r => { fOut('acl', r); runUserSearch(); }); }
  });
  $('ddEnabled').addEventListener('change', () => setCardOn('scDdEn', $('ddEnabled').checked));
  $('btnDdLoad').addEventListener('click', loadCheckinCfg);
  $('btnDdSave').addEventListener('click', () => {
    const payload = {
      enabled: $('ddEnabled').checked,
      api_base: $('ddApiBase').value.trim() || 'https://sangdev.online',
      fixed_amount: $('ddFixedAmt').value.trim() || null,
      streak_rewards: $('ddStreak').value.trim(),
      description_template: $('ddDesc').value.trim(),
    };
    const tok = $('ddToken').value.trim();
    if (tok) payload.auth_token = tok;
    req('checkin.config.update', payload).then(r => {
      $('ddToken').value = '';
      $('ddOut').textContent = JSON.stringify(r, null, 2);
      loadCheckinCfg();
    });
  });
  $('btnDdTest').addEventListener('click', () => req('checkin.test', {web_id: 1}).then(r => { $('ddOut').textContent = JSON.stringify(r, null, 2); }));
  $('btnDdClearTok').addEventListener('click', () => { if (confirm('Xoá token web lưu trong config?')) req('checkin.config.update', {clear_token: true}).then(r => { $('ddOut').textContent = JSON.stringify(r, null, 2); loadCheckinCfg(); }); });
  $('btnDdUsersLoad').addEventListener('click', loadCheckinUsers);
  $('ddUserSearch').addEventListener('input', loadCheckinUsers);
  $('ddUsersBox').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-dd-act]'); if (!b) return;
    req('checkin.users.manage', {action: b.dataset.ddAct, zalo_uid: b.dataset.zuid, web_id: b.dataset.wid}).then(r => { $('ddOut').textContent = JSON.stringify(r, null, 2); loadCheckinUsers(); loadCheckinCfg(); });
  });
  $('btnAclLoad').addEventListener('click', () => req('group.acl.list', botArg()).then(r => {
    const ents = (r && r.entries) || [];
    $('aclBox').innerHTML = ents.map(e => `<div class="fi"><b>${esc(e.name || e.uid)}</b> <span class="mu">(${esc(e.uid)})</span> <span class="ok">${esc((e.flags || []).join(','))}</span></div>`).join('') || '<div class="mu">Trống</div>';
  }));
  $('btnAclGrant').addEventListener('click', () => req('group.acl.set', botArg({uid: $('aclUid').value.trim(), action: 'grant', flag: 'bypass'})).then(r => fOut('acl', r)));
  $('btnAclRevoke').addEventListener('click', () => req('group.acl.set', botArg({uid: $('aclUid').value.trim(), action: 'revoke', flag: 'bypass'})).then(r => fOut('acl', r)));
  $('btnDashboard').addEventListener('click', () => req('bot.dashboard', botArg({lite: true})).then(r => fOut('bot.dashboard', r)));
  $('btnCmdLoad').addEventListener('click', loadCmds);
  $('btnCmdAllOn').addEventListener('click', () => req('bot.commands.bulk', botArg({all: true, status: true})).then(loadCmds));
  $('btnCmdAllOff').addEventListener('click', () => { if (confirm('Tắt toàn bộ lệnh trên acc này?')) req('bot.commands.bulk', botArg({all: true, status: false})).then(loadCmds); });
  $('cmdSearch').addEventListener('input', renderCmdList);
  $('cmdFilter').addEventListener('change', renderCmdList);
  $('cmdListBox').addEventListener('change', ev => {
    const sel = ev.target.closest('select[data-cmd-perm]'); if (!sel) return;
    req('bot.command.permission', botArg({name: sel.dataset.cmdPerm, permission: parseInt(sel.value, 10)})).then(r => fOut('command.permission', r));
  });
  $('cmdListBox').addEventListener('click', ev => {
    const bt = ev.target.closest('button[data-cmd-tog]');
    if (bt) { const name = bt.dataset.cmdTog, st = bt.dataset.st === '1'; req('bot.command.toggle', botArg({name, status: st})).then(r => { if (!r) return; const c = cmdCache.find(x => x.name === name); if (c) c.status = st; renderCmdList(); }); return; }
    const bm = ev.target.closest('button[data-cmd-maint]');
    if (bm) { const name = bm.dataset.cmdMaint, en = bm.dataset.en === '1'; req('bot.command.maintenance', botArg({name, enabled: en})).then(r => { if (!r) return; const c = cmdCache.find(x => x.name === name); if (c) c.maintenance = en; renderCmdList(); }); }
  });

  // Docs tab
  $('btnDocsReload').addEventListener('click', () => loadDocs(true));
  document.querySelectorAll('button[data-snip]').forEach(b => b.addEventListener('click', () => { curSnip = b.dataset.snip; renderSnippet(); }));
  $('btnCopySnip').addEventListener('click', () => copyText($('docsSnippet').textContent, $('btnCopySnip')));
  $('docsEndpoints').addEventListener('click', ev => { const b = ev.target.closest('button[data-copy]'); if (b) copyText(b.dataset.copy, b); });
  $('docsWfTabs').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-wf]'); if (!b) return;
    curWfId = b.dataset.wf; renderWorkflows();
  });
  $('docsWfBody').addEventListener('click', ev => {
    const bc = ev.target.closest('button[data-copy]');
    if (bc) { copyText(bc.dataset.copy, bc); return; }
    const bt = ev.target.closest('button[data-try-op]');
    if (!bt) return;
    $('tryOp').value = bt.dataset.tryOp;
    try { $('tryData').value = JSON.stringify(JSON.parse(bt.dataset.tryD || '{}'), null, 2); } catch (e) { $('tryData').value = '{}'; }
    $('tryOut').textContent = 'Đã nạp mẫu bước này. Bấm "Gửi qua WebSocket" để chạy!';
    $('tryOp').scrollIntoView({behavior: 'smooth', block: 'center'});
  });
  $('opsSearch').addEventListener('input', renderOpsList);
  $('opsGrpFilter').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-op-grp]'); if (!b) return;
    curOpGrp = b.dataset.opGrp;
    $('opsGrpFilter').querySelectorAll('.chip').forEach(c => c.classList.toggle('active', c.dataset.opGrp === curOpGrp));
    renderOpsList();
  });
  $('opsListBox').addEventListener('click', ev => {
    const bc = ev.target.closest('button[data-copy]');
    if (bc) { copyText(bc.dataset.copy, bc); return; }
    const b = ev.target.closest('button[data-try-op]'); if (!b) return;
    $('tryOp').value = b.dataset.tryOp;
    try { $('tryData').value = JSON.stringify(JSON.parse(b.dataset.tryD || '{}'), null, 2); } catch (e) { $('tryData').value = '{}'; }
    $('tryOut').textContent = 'Đã nạp mẫu. Bấm "Gửi qua WebSocket" để chạy!';
  });
  $('btnTrySend').addEventListener('click', () => {
    const op = $('tryOp').value.trim(); let d = {};
    try { d = $('tryData').value.trim() ? JSON.parse($('tryData').value) : {}; } catch (e) { $('tryOut').textContent = 'JSON lỗi: ' + e.message; return; }
    $('tryOut').textContent = 'Đang gửi ' + op + '...';
    req(op, d).then(r => { $('tryOut').textContent = JSON.stringify(r, null, 2); });
  });

  // Dynamic bot rows & ADV/API boxes
  $('botRows').addEventListener('click', ev => {
    const btn = ev.target.closest('button[data-act]'); if (!btn) return;
    const act = btn.dataset.act, id = btn.dataset.id || '';
    if (act === 'bot.start' || act === 'bot.stop') botOp(act, id);
    else if (act === 'bot.use') { $('activeBot').value = id; reloadForActiveAccount(); showTab('groups'); }
    else if (act === 'bot.prefix') { const p = prompt('Prefix mới:', btn.dataset.prefix || ','); if (p !== null) req('bot.update', {author_id: id, prefix: p}).then(() => req('bot.list')); }
    else if (act === 'bot.delete') { if (confirm('Xoá bot?')) botOp('bot.delete', id); }
  });
  $('advGrpBox').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-adv-gid]'); if (!inp) return;
    req('adv.groups.update', botArg({groupId: inp.dataset.advGid, allowed: inp.checked})).then(renderAdvGroups);
  });
  $('apiGrpBox').addEventListener('click', ev => {
    const btn = ev.target.closest('button[data-api-grp]'); if (!btn) return;
    req('api.config.update', {group: btn.dataset.apiGrp, on: btn.dataset.on === '1'}).then(renderApiCfg);
  });

  fetch('/api/auth/me', {credentials: 'include'})
    .then(r => r.json())
    .then(j => { if (j && j.authenticated) enterApp(j.email || ''); else showGate(''); })
    .catch(() => showGate(''));
})();
</script>
</body>
</html>
"""
