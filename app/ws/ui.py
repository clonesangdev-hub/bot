INDEX_HTML = r"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>zBot WS Control &amp; API Docs</title>
<style>
:root{--bg:#090d16;--card:#111827;--bd:#1f2937;--ac:#22d3ee;--ok:#10b981;--warn:#f59e0b;--err:#ef4444;--tx:#e5e7eb;--mu:#9ca3af}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--tx);font:13px/1.45 system-ui,-apple-system,sans-serif;padding:12px}
.wrap{max-width:1160px;margin:0 auto;display:grid;gap:12px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:10px 14px}
.brand{font-weight:700;font-size:15px;display:flex;align-items:center;gap:8px}
.dot{width:9px;height:9px;border-radius:50%;background:var(--err);display:inline-block}
.dot.on{background:var(--ok);box-shadow:0 0 8px var(--ok)}
.pills{display:flex;flex-wrap:wrap;gap:6px;font-size:12px;color:var(--mu)}
.pill{background:#0b1220;border:1px solid var(--bd);padding:3px 8px;border-radius:999px}
.pill b{color:var(--tx)}
.tabs{display:flex;flex-wrap:wrap;gap:6px;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:6px}
.tabBtn{background:transparent;color:var(--mu);border:1px solid transparent;border-radius:7px;padding:7px 14px;font-size:13px;font-weight:600;cursor:pointer}
.tabBtn:hover{color:var(--tx);border-color:var(--bd)}
.tabBtn.active{background:var(--ac);color:#041016;border-color:var(--ac)}
.tabPane{display:none;gap:12px}
.tabPane.active{display:grid}
.grid{display:grid;grid-template-columns:320px 1fr;gap:12px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}
@media(max-width:780px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:10px}
.card h3{font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--ac);display:flex;flex-wrap:wrap;gap:6px;justify-content:space-between;align-items:center}
.qrbox{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}
.qrbox img{width:236px;height:236px;background:#fff;padding:6px;border-radius:10px;object-fit:contain;display:none}
.qrph{width:236px;height:236px;border:1px dashed var(--bd);border-radius:10px;display:flex;align-items:center;justify-content:center;color:var(--mu);padding:16px}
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
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--bd);vertical-align:top}
th{color:var(--mu);font-weight:600}
.feed{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:8px;max-height:240px;overflow:auto;font:11.5px/1.4 ui-monospace,monospace;display:flex;flex-direction:column;gap:4px}
.fi{border-bottom:1px solid #162032;padding-bottom:3px;word-break:break-word}
.tag{display:inline-block;padding:1px 6px;border-radius:4px;font-size:10px;margin-right:4px;background:#1f2937;color:#cbd5e1}
.t-in{color:#38bdf8}.t-out{color:#34d399}.t-ev{color:#fbbf24}.t-ws{color:#c084fc}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{background:#0b1220;border:1px solid var(--bd);color:var(--mu);border-radius:999px;padding:4px 10px;font-size:11.5px;cursor:pointer}
.chip.on{background:#0d2f24;border-color:#065f46;color:#6ee7b7;font-weight:600}
.chip.active{background:var(--ac);border-color:var(--ac);color:#041016;font-weight:600}
.ok{color:var(--ok)}.warn{color:var(--warn)}.err{color:var(--err)}.mu{color:var(--mu)}
pre{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:10px;max-height:260px;overflow:auto;font:11.5px/1.45 ui-monospace,monospace;white-space:pre-wrap;word-break:break-word}
.kv{display:grid;grid-template-columns:130px 1fr auto;gap:8px;align-items:center;padding:6px 8px;background:#0b1220;border:1px solid var(--bd);border-radius:7px;font-size:12px}
.kv code{color:var(--ac);word-break:break-all}
.opList{display:grid;gap:8px;max-height:460px;overflow:auto;padding-right:4px}
.opItem{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:9px 10px;display:flex;flex-direction:column;gap:4px}
.opHead{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between}
.opName{font:700 12.5px ui-monospace,monospace;color:var(--ac)}
.cmdList{max-height:280px;overflow:auto;border:1px solid var(--bd);border-radius:8px;background:#0b1220}
.cmdRow{display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:space-between;padding:5px 8px;border-bottom:1px solid #162032;font-size:12px}
.gate{position:fixed;inset:0;background:radial-gradient(circle at top,#111d33,#090d16 65%);display:flex;align-items:center;justify-content:center;padding:16px;z-index:99}
.gateCard{width:100%;max-width:360px;background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:24px;display:flex;flex-direction:column;gap:12px;box-shadow:0 20px 60px rgba(0,0,0,.5)}
.gateCard h2{font-size:18px;color:var(--tx);display:flex;align-items:center;gap:8px}
.gateCard label{display:flex;flex-direction:column;gap:5px;font-size:12px;color:var(--mu)}
.gateCard input{padding:9px 10px;font-size:13px;font-family:inherit}
.gateErr{color:#fca5a5;font-size:12px;min-height:16px}
.chkGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:6px}
.chk{display:flex;gap:6px;align-items:center;background:#0b1220;border:1px solid var(--bd);padding:6px 8px;border-radius:7px;font-size:12px;cursor:pointer}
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
      <select id="activeBot" title="Chọn tài khoản Zalo thao tác" style="padding:3px 8px;border-radius:999px;font-size:12px"><option value="">Tài khoản mặc định</option></select>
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

  <div class="tabs">
    <button class="tabBtn active" data-tab="control">Điều khiển &amp; QR</button>
    <button class="tabBtn" data-tab="features">Tính năng &amp; Nhóm</button>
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
          <h3>Danh sách Bot <button id="btnBotRefresh">Làm mới</button></h3>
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
          <pre id="apiOut">Kết quả API sẽ hiện ở đây...</pre>
        </div>
      </div>
    </div>

    <div class="grid2">
      <div class="card">
        <h3>Quảng cáo (ADV)
          <span class="row">
            <button id="btnLoadAdv">Tải</button>
            <button id="btnAdvBroadcast">Gửi ngay</button>
          </span>
        </h3>
        <div class="row">
          <label><input id="advOn" type="checkbox"> Bật ADV</label>
          <input id="advInt" type="number" min="5" max="1440" value="60" style="width:76px" placeholder="phút">
          <span class="mu">phút</span>
        </div>
        <textarea id="advText" rows="2" placeholder="Nội dung quảng cáo..."></textarea>
        <button id="btnSaveAdv" class="p">Lưu ADV</button>
        <div class="row" style="justify-content:space-between;margin-top:4px">
          <span class="mu" id="advGrpSt">Nhóm gửi ADV:</span>
          <span class="row">
            <button id="btnLoadAdvGroups">Chọn nhóm</button>
            <button id="btnAdvAllOn">Chọn hết</button>
            <button id="btnAdvAllOff" class="d">Bỏ hết</button>
          </span>
        </div>
        <div id="advGrpBox" class="feed" style="max-height:110px;display:none"></div>
      </div>

      <div class="card">
        <h3>Ảnh nền chung (Set BG) <span id="bgSt" class="mu">default</span></h3>
        <input id="bgFile" type="file" accept="image/png,image/jpeg,image/webp">
        <div class="row">
          <button id="btnUploadBg" class="p">Đặt nền</button>
          <button id="btnResetBg" class="d">Xoá nền</button>
          <button id="btnLoadBg">Kiểm tra</button>
        </div>
        <img id="bgPrev" style="max-height:80px;border-radius:6px;object-fit:cover;display:none" alt="BG">
      </div>

      <div class="card">
        <h3>Quyền người dùng</h3>
        <div class="row">
          <input id="roleUid" placeholder="UID người dùng" style="flex:1;min-width:120px">
        </div>
        <div class="row">
          <select id="roleAct" style="flex:1">
            <option value="add_admin">Thêm Admin Bot</option>
            <option value="remove_admin">Gỡ Admin Bot</option>
            <option value="add_high_admin">Thêm High Admin</option>
            <option value="remove_high_admin">Gỡ High Admin</option>
            <option value="block_bot">Chặn dùng Bot</option>
            <option value="unblock_bot">Gỡ chặn Bot</option>
            <option value="add_dontcare">Thêm DontCare (tự xoá tin)</option>
            <option value="remove_dontcare">Gỡ DontCare</option>
          </select>
          <button id="btnApplyRole" class="p">Áp dụng</button>
        </div>
        <button id="btnDashboard">Xem Dashboard JSON</button>
      </div>

      <div class="card">
        <h3>Bật/Tắt API (WS) &amp; Icon
          <button id="apiMasterBtn" class="g">API: BẬT</button>
        </h3>
        <div id="apiGrpBox" class="row"></div>
        <div class="row">
          <label><input id="cmdReactOn" type="checkbox"> Auto-react lệnh</label>
          <input id="cmdReactIcon" value="/-thanks" style="width:92px" placeholder="/-thanks">
          <button id="btnSaveIconCfg">Lưu</button>
        </div>
        <div class="row">
          <input id="rTid" placeholder="threadId" style="width:105px">
          <input id="rMid" placeholder="msgId" style="width:90px">
          <input id="rCid" placeholder="cliMsgId" style="width:90px">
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

  <!-- TAB 2: FEATURES & GROUPS -->
  <div id="tab-features" class="tabPane">
    <div class="grid2">
      <div class="card">
        <h3>Tính năng toàn cục &amp; Hệ thống
          <button id="btnFeatRefresh">Tải lại</button>
        </h3>
        <div class="chkGrid">
          <label class="chk"><input type="checkbox" data-feat="privateChatOff"> Tắt chat riêng (privateChatOff)</label>
          <label class="chk"><input type="checkbox" data-feat="ghostStatus"> Ghost mode (tự xoá tin bot)</label>
          <label class="chk"><input type="checkbox" data-feat="undoMode"> Thả tim thu hồi tin bot</label>
          <label class="chk"><input type="checkbox" data-feat="autoAcceptFriend"> Tự chấp nhận kết bạn</label>
          <label class="chk"><input type="checkbox" data-feat="cmdAutoReact"> Auto-react lệnh</label>
          <label class="chk"><input type="checkbox" data-feat="repReact"> Tự react khi reply</label>
        </div>
        <div class="mu" style="font-size:11.5px;margin-top:4px">Style chữ phản hồi bot:</div>
        <div class="chkGrid">
          <label class="chk"><input type="checkbox" data-style="bold_all"> In đậm tất cả (bold_all)</label>
          <label class="chk"><input type="checkbox" data-style="gc_all"> Gạch chân (gc_all)</label>
          <label class="chk"><input type="checkbox" data-style="italic_all"> In nghiêng (italic_all)</label>
          <label class="chk"><input type="checkbox" data-style="mix_all"> Mix màu (mix_all)</label>
        </div>
        <div class="row" style="margin-top:4px">
          <button id="btnSysSyncGroups" class="p">Đồng bộ nhóm</button>
          <button id="btnSysClearCache">Xoá Cache / GC</button>
          <button id="btnSysTursoPush" class="g">Sync Turso</button>
          <button id="btnSysHealth">Health</button>
        </div>
        <pre id="featOut" style="max-height:130px">Trạng thái thao tác tính năng...</pre>
      </div>

      <div class="card">
        <h3>Ngưỡng kick Anti &amp; Miễn trừ (ACL)</h3>
        <div class="row">
          <span class="mu">Ngưỡng kick mặc định:</span>
          <input id="antiThVal" type="number" min="1" max="50" value="7" style="width:70px">
          <button id="btnAntiThSave" class="p">Lưu</button>
          <button id="btnAntiThAll" class="w">Áp all module</button>
        </div>
        <div class="row">
          <input id="aclUid" placeholder="UID miễn trừ anti (bypass)" style="flex:1;min-width:140px">
          <button id="btnAclGrant" class="g">+ Bypass</button>
          <button id="btnAclRevoke" class="d">Gỡ</button>
          <button id="btnAclLoad">Tải</button>
        </div>
        <div id="aclBox" class="feed" style="max-height:120px"><div class="mu">Bấm Tải để xem ACL...</div></div>
        <div class="row">
          <button id="btnViolList">Xem vi phạm</button>
          <button id="btnViolClearAll" class="d">Xoá tất cả vi phạm</button>
        </div>
      </div>
    </div>

    <div class="card">
      <h3>Quản lý Nhóm — Bật/Tắt nhanh (Bot / AutoDL / 14 Anti / 8 Sự kiện)
        <span class="row">
          <button id="btnGrpListLoad" class="p">Tải danh sách nhóm</button>
        </span>
      </h3>
      <div class="row">
        <select id="featGrpSel" style="flex:1;min-width:220px"><option value="">-- Chọn nhóm --</option></select>
        <span id="featGrpMeta" class="mu"></span>
      </div>
      <div class="chkGrid">
        <label class="chk"><input id="gfBotOn" type="checkbox"> <b>Bật Bot nhóm (botOn)</b></label>
        <label class="chk"><input id="gfDlAuto" type="checkbox"> Tự động tải link (dlAuto)</label>
        <label class="chk"><input id="gfTestMode" type="checkbox"> Chống thu hồi (testMode)</label>
        <label class="chk"><input id="gfMuteAll" type="checkbox"> Khoá chat cả nhóm (isSlientAll)</label>
      </div>
      <div class="row" style="justify-content:space-between">
        <span class="mu"><b>14 lá chắn Anti</b></span>
        <span class="row">
          <button id="btnAntiAllOn" class="g sm">Bật hết Anti</button>
          <button id="btnAntiAllOff" class="d sm">Tắt hết Anti</button>
        </span>
      </div>
      <div id="antiChips" class="chips"></div>
      <div class="row" style="justify-content:space-between">
        <span class="mu"><b>8 sự kiện nhóm</b></span>
        <span class="row">
          <button id="btnEvAllOn" class="g sm">Bật hết Sự kiện</button>
          <button id="btnEvAllOff" class="d sm">Tắt hết Sự kiện</button>
        </span>
      </div>
      <div id="evChips" class="chips"></div>
      <div class="row">
        <input id="gfBadWords" placeholder="Từ cấm (ngăn cách dấu phẩy): scam, lừa đảo..." style="flex:1;min-width:200px">
        <label class="chk"><input id="gfBwOn" type="checkbox"> Bật lọc từ cấm</label>
        <button id="btnSaveBw" class="p">Lưu từ cấm</button>
      </div>
    </div>

    <div class="card">
      <h3>Quản lý Lệnh Bot (Bật/Tắt &amp; Bảo trì)
        <span class="row">
          <input id="cmdSearch" placeholder="Tìm tên lệnh..." style="width:180px">
          <button id="btnCmdLoad" class="p">Tải lệnh</button>
          <span id="cmdCount" class="mu">0 lệnh</span>
        </span>
      </h3>
      <div id="cmdListBox" class="cmdList"><div class="mu" style="padding:10px">Bấm "Tải lệnh" để xem và bật/tắt 220+ lệnh bot.</div></div>
    </div>
  </div>

  <!-- TAB 3: API DOCS & CONNECTION GUIDE -->
  <div id="tab-docs" class="tabPane">
    <div class="card">
      <h3>Hướng dẫn kết nối nhanh (WS &amp; HTTP)
        <span class="row">
          <button id="btnDocsReload">Làm mới Docs</button>
          <a id="docsJsonLink" href="/api/docs" target="_blank" rel="noopener" style="color:var(--ac);font-size:12px">Mở /api/docs JSON</a>
        </span>
      </h3>
      <div id="docsEndpoints" style="display:grid;gap:6px"><div class="mu">Đang tải thông tin kết nối...</div></div>
      <div id="docsAuth" style="display:grid;gap:6px;margin-top:4px"></div>
    </div>

    <div class="card">
      <h3>Code mẫu kết nối
        <span class="row">
          <button class="chip active" data-snip="javascript">JavaScript</button>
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
          <input id="tryOp" value="features.get" style="width:100%;margin-top:4px">
        </label>
        <label class="mu">Payload <code>d</code> (JSON)
          <textarea id="tryData" rows="5" style="width:100%;margin-top:4px">{}</textarea>
        </label>
        <button id="btnTrySend" class="p">Gửi qua WebSocket</button>
        <pre id="tryOut" style="max-height:240px">Kết quả trả về...</pre>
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
  let docsCache = null, curSnip = 'javascript', curOpGrp = 'all';
  let grpCache = [], cmdCache = [], dlAutoSet = new Set(), muteAllMap = {};

  const ANTI_KEYS = [
    ['antiUrl','Anti Link'], ['antiSpam','Anti Spam'], ['antiBot','Anti Bot'], ['antiBotV2','Anti BotV2'],
    ['antiCard','Anti Card'], ['antiQR','Anti QR'], ['antiForward','Anti Forward'], ['antiTag','Anti Tag'],
    ['antiPhoto','Anti Ảnh'], ['antiVoice','Anti Voice'], ['antiFile','Anti File'], ['antiNude','Anti 18+'],
    ['antiSetup','Anti Setup'], ['antiAdd','Anti Add']
  ];
  const EV_KEYS = [
    ['welcomeOn','Chào mừng'], ['leaveOn','Rời nhóm'], ['kickOn','Bị kick'], ['blockOn','Bị chặn'],
    ['adminOn','Đổi Admin'], ['settingOn','Đổi cài đặt'], ['updateOn','Cập nhật'], ['newLinkOn','Link mới']
  ];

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
  const out = (k, r) => { $('apiOut').textContent = k + ':\n' + JSON.stringify(r, null, 2); };
  const fOut = (k, r) => { $('featOut').textContent = k + ':\n' + JSON.stringify(r, null, 2); };

  function copyText(txt, btn) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(() => {
        if (btn) { const old = btn.textContent; btn.textContent = 'Đã copy!'; setTimeout(() => { btn.textContent = old; }, 1200); }
      }).catch(() => {});
    }
  }

  function showTab(name) {
    document.querySelectorAll('.tabBtn').forEach(b => b.classList.toggle('active', b.dataset.tab === name));
    document.querySelectorAll('.tabPane').forEach(p => p.classList.toggle('active', p.id === 'tab-' + name));
    if (name === 'features' && loggedIn) { loadFeatures(); if (!grpCache.length) loadGroupListForFeat(); }
    if (name === 'docs' && loggedIn) { loadDocs(false); }
  }

  function showGate(msg) {
    loggedIn = false;
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    if (ws) { try { ws.onclose = null; ws.close(); } catch (e) {} ws = null; }
    $('dot').classList.remove('on');
    $('conn').textContent = 'Locked';
    $('appWrap').style.display = 'none';
    $('loginGate').style.display = 'flex';
    $('loginErr').textContent = msg || '';
    $('userPill').style.display = 'none';
  }

  function enterApp(email) {
    loggedIn = true;
    $('loginGate').style.display = 'none';
    $('appWrap').style.display = 'grid';
    $('loginErr').textContent = '';
    if (email) { $('userEmail').textContent = email; $('userPill').style.display = 'inline-flex'; }
    if (!ws || ws.readyState > 1) connect();
  }

  function doLogin(ev) {
    if (ev) ev.preventDefault();
    const email = $('loginEmail').value.trim();
    const password = $('loginPass').value;
    $('loginErr').textContent = '';
    $('loginBtn').disabled = true;
    fetch('/api/auth/login', {
      method: 'POST', credentials: 'include',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({email, password})
    }).then(r => r.json().then(j => ({ok: r.ok, j}))).then(({ok, j}) => {
      $('loginBtn').disabled = false;
      if (!ok || !j.ok) { $('loginErr').textContent = (j && j.e) || 'Đăng nhập thất bại'; return; }
      $('loginPass').value = '';
      enterApp(j.email || email);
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
    if (q.img) {
      $('qrimg').src = q.img;
      $('qrimg').style.display = 'block';
      $('qrph').style.display = 'none';
    } else {
      $('qrimg').style.display = 'none';
      $('qrph').style.display = 'flex';
      $('qrph').textContent = q.status === 'confirmed' ? 'Đăng nhập thành công!' : (q.msg || 'Chưa có QR');
    }
    if (q.status === 'confirmed' && loggedIn) {
      setTimeout(() => { req('bot.list'); req('status'); }, 600);
    }
  }

  function setStatus(s) {
    if (!s) return;
    $('ram').textContent = s.ram_mb != null ? s.ram_mb : '-';
    $('up').textContent = fmtUp(s.uptime);
    $('wsc').textContent = s.ws_clients != null ? s.ws_clients : '-';
    if (s.bots) $('botsN').textContent = `${s.bots.live}/${s.bots.total}`;
    if (s.store) {
      $('jsz').textContent = (s.store.bytes / 1024).toFixed(1);
      $('jcnt').textContent = `${s.store.count}/${s.store.max_items}`;
    }
    if (s.keepalive) $('ka').textContent = s.keepalive.enabled ? `ON(${s.keepalive.count}/${s.keepalive.skipped || 0})` : 'OFF';
    if ($('dbSt')) $('dbSt').textContent = (s.turso && s.turso.enabled) ? 'Turso' : 'Local';
  }

  function renderBotSelector(list) {
    const sel = $('activeBot');
    if (!sel) return;
    const prev = sel.value;
    if (!list || !list.length) {
      sel.innerHTML = '<option value="">Chưa có tài khoản Zalo</option>';
      return;
    }
    sel.innerHTML = list.map(b => {
      const id = String(b.author_id || b.imei || '');
      const st = b._live ? '●' : (b.status ? '◐' : '○');
      const lbl = `${st} ${b.username || '(chưa rõ)'}${b.is_main_bot ? ' ★' : ''} (${id})`;
      return `<option value="${esc(id)}">${esc(lbl)}</option>`;
    }).join('');
    if (prev && Array.from(sel.options).some(o => o.value === prev)) sel.value = prev;
  }

  function renderBots(list) {
    const arr = Array.isArray(list) ? list : [];
    renderBotSelector(arr);
    const tb = $('botRows');
    if (!arr.length) {
      tb.innerHTML = '<tr><td colspan="5" class="mu">Chưa có bot nào — hãy quét QR</td></tr>';
      return;
    }
    tb.innerHTML = arr.map(b => {
      const id = String(b.author_id || b.imei || '');
      const pfx = String(b.prefix || ',');
      const live = b._live ? '<span class="ok">LIVE</span>' : (b.status ? '<span class="warn">WAIT</span>' : '<span class="mu">OFF</span>');
      const toggleBtn = b._live
        ? `<button data-act="bot.stop" data-id="${esc(id)}">Dừng</button>`
        : `<button class="g" data-act="bot.start" data-id="${esc(id)}">Chạy</button>`;
      return `<tr>
        <td>${esc(b.username || '(chưa rõ)')}${b.is_main_bot ? ' <span class="ok">★</span>' : ''}</td>
        <td class="mu">${esc(id)}</td>
        <td>${esc(pfx)}</td>
        <td>${live}</td>
        <td class="row">
          ${toggleBtn}
          <button data-act="bot.prefix" data-id="${esc(id)}" data-prefix="${esc(pfx)}">Prefix</button>
          <button class="d" data-act="bot.delete" data-id="${esc(id)}">Xoá</button>
        </td>
      </tr>`;
    }).join('');
  }

  function pushFeed(it) {
    const f = $('feed');
    if (f.firstChild && f.firstChild.classList && f.firstChild.classList.contains('mu')) f.innerHTML = '';
    const d = it.d || 'ev';
    const cls = d === 'in' ? 't-in' : d === 'out' ? 't-out' : d === 'ws' ? 't-ws' : 't-ev';
    const el = document.createElement('div');
    el.className = 'fi';
    const meta = [it.tid ? `tid:${it.tid}` : '', it.u ? `u:${it.u}` : ''].filter(Boolean).join(' ');
    el.innerHTML = `<span class="mu">${esc(fmtT(it.t))}</span> <span class="tag ${esc(cls)}">${esc(d)}:${esc(it.k || '')}</span> ${meta ? `<span class="mu">[${esc(meta)}]</span> ` : ''}${esc(it.m || '')}`;
    f.prepend(el);
    while (f.children.length > 80) f.lastChild.remove();
  }

  function req(op, d) {
    return new Promise((res, rej) => {
      if (!ws || ws.readyState !== 1) { rej('WS chưa kết nối'); return; }
      const id = ++seq;
      pend[id] = {res, rej};
      ws.send(JSON.stringify({op, id, d: d || {}}));
      setTimeout(() => { if (pend[id]) { delete pend[id]; rej('timeout'); } }, 20000);
    }).then(r => {
      if (op === 'bot.list' && r && r.bots) renderBots(r.bots);
      if ((op === 'qr.start' || op === 'qr.status' || op === 'qr.cancel') && r) setQr(r);
      if ((op === 'status' || op === 'system.status') && r) setStatus(r);
      return r;
    }).catch(e => { $('apiOut').textContent = 'Lỗi: ' + e; return null; });
  }

  function botOp(op, id) {
    req(op, {author_id: id}).then(() => setTimeout(() => { req('bot.list'); req('status'); }, 400));
  }

  function loadAdv() {
    req('adv.get', botArg()).then(r => {
      if (!r) return;
      $('advOn').checked = !!r.on;
      $('advInt').value = r.interval_min || 60;
      $('advText').value = r.content || '';
      out('adv.get', r);
    });
  }

  function renderAdvGroups(r) {
    if (!r) return;
    $('advGrpSt').textContent = `ADV (${r.mode}): ${r.allowedCount}/${r.total} nhóm`;
    const box = $('advGrpBox');
    box.style.display = 'flex';
    box.innerHTML = (r.groups || []).map(g => {
      const gid = String(g.id || '');
      return `<label style="display:flex;gap:6px;align-items:center"><input type="checkbox" data-adv-gid="${esc(gid)}" ${g.allowed ? 'checked' : ''}><span>${esc(g.name)} <span class="mu">(${esc(g.totalMember)})</span></span></label>`;
    }).join('') || '<div class="mu">Chưa có nhóm</div>';
  }

  function loadBg() {
    req('bg.get').then(r => {
      if (!r) return;
      $('bgSt').textContent = r.bg_mode || 'default';
      if (r.has_custom_bg) {
        $('bgPrev').src = '/bg/preview?t=' + Date.now();
        $('bgPrev').style.display = 'block';
      } else {
        $('bgPrev').style.display = 'none';
      }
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
      return `<button class="${isOff ? 'd' : 'g'}" data-api-grp="${esc(g)}" data-on="${isOff ? '1' : '0'}">${esc(g)}</button>`;
    }).join('');
  }

  function loadApiCfg() { req('api.config.get').then(renderApiCfg); }
  function loadIconCfg() {
    req('icon.settings.get', botArg()).then(r => {
      if (!r) return;
      $('cmdReactOn').checked = !!r.cmdAutoReact;
      $('cmdReactIcon').value = r.cmdReactIcon || '/-thanks';
    });
  }

  // --- FEATURES TAB ---
  function loadFeatures() {
    req('features.get', botArg()).then(r => {
      if (!r) return;
      const gs = r.globalSettings || {};
      document.querySelectorAll('input[data-feat]').forEach(inp => {
        const k = inp.dataset.feat;
        if (k === 'repReact') inp.checked = !!(r.repReact && r.repReact.enabled);
        else inp.checked = !!gs[k];
      });
      const st = r.style || {};
      document.querySelectorAll('input[data-style]').forEach(inp => {
        inp.checked = !!st[inp.dataset.style];
      });
      dlAutoSet = new Set((r.dlAuto || []).map(String));
      if (r.antiThresholds) $('antiThVal').value = r.antiThresholds.kickThreshold || 7;
      fOut('features.get', {activeGroups: r.activeGroupsCount, commands: `${r.totalCommands - r.disabledCommandsCount}/${r.totalCommands}`, maintenance: (r.maintenance || []).length});
      renderSelectedGroup();
    });
    req('group.mute.list', botArg()).then(r => {
      if (r && r.isSlientAll) muteAllMap = r.isSlientAll;
      renderSelectedGroup();
    });
  }

  function loadGroupListForFeat() {
    req('group.list', botArg({limit: 300})).then(r => {
      if (!r) return;
      grpCache = r.groups || [];
      const sel = $('featGrpSel');
      const prev = sel.value;
      sel.innerHTML = '<option value="">-- Chọn nhóm --</option>' + grpCache.map(g => {
        const mark = g.botOn ? '● ' : '○ ';
        return `<option value="${esc(g.id)}">${esc(mark + g.name)} (${esc(g.totalMember)})</option>`;
      }).join('');
      if (prev && grpCache.some(g => String(g.id) === prev)) sel.value = prev;
      else if (grpCache.length) sel.value = String(grpCache[0].id);
      renderSelectedGroup();
    });
  }

  function renderSelectedGroup() {
    const gid = $('featGrpSel').value;
    const g = grpCache.find(x => String(x.id) === gid);
    if (!g) {
      $('featGrpMeta').textContent = '';
      $('antiChips').innerHTML = '';
      $('evChips').innerHTML = '';
      return;
    }
    $('featGrpMeta').textContent = `ID: ${g.id} • ${g.totalMember} TV • ${g.msgCount || 0} tin`;
    $('gfBotOn').checked = !!g.botOn;
    $('gfDlAuto').checked = dlAutoSet.has(String(g.id));
    $('gfTestMode').checked = !!(g.anti && g.anti.testMode);
    $('gfMuteAll').checked = !!muteAllMap[String(g.id)];
    const anti = g.anti || {};
    $('antiChips').innerHTML = ANTI_KEYS.map(([k, lbl]) => {
      const on = !!anti[k];
      return `<button class="chip ${on ? 'on' : ''}" data-anti-key="${esc(k)}" data-on="${on ? '0' : '1'}">${esc(lbl)}</button>`;
    }).join('');
    const evs = g.events || {};
    $('evChips').innerHTML = EV_KEYS.map(([k, lbl]) => {
      const on = !!evs[k];
      return `<button class="chip ${on ? 'on' : ''}" data-ev-key="${esc(k)}" data-on="${on ? '0' : '1'}">${esc(lbl)}</button>`;
    }).join('');
    $('gfBadWords').value = (anti.badWords || []).join(', ');
    $('gfBwOn').checked = !!anti.antiBadWord;
  }

  function syncGrpFromCompact(r) {
    if (!r || !r.groupId) return;
    const g = grpCache.find(x => String(x.id) === String(r.groupId));
    if (g) {
      g.botOn = !!r.botOn;
      if (r.anti) g.anti = r.anti;
      if (r.events) g.events = r.events;
    }
    renderSelectedGroup();
  }

  function renderCmdList() {
    const q = ($('cmdSearch').value || '').trim().toLowerCase();
    const list = q ? cmdCache.filter(c => String(c.name || '').toLowerCase().includes(q) || (c.alias || []).some(a => String(a).toLowerCase().includes(q))) : cmdCache;
    $('cmdCount').textContent = `${list.length}/${cmdCache.length} lệnh`;
    if (!list.length) { $('cmdListBox').innerHTML = '<div class="mu" style="padding:10px">Không có lệnh phù hợp.</div>'; return; }
    $('cmdListBox').innerHTML = list.slice(0, 120).map(c => {
      const on = c.status !== false;
      const mt = !!c.maintenance;
      return `<div class="cmdRow">
        <span><b>${esc(c.name)}</b> <span class="mu">P${esc(c.permission || 0)}${c.alias && c.alias.length ? ' • ' + esc(c.alias.join(',')) : ''}</span></span>
        <span class="row">
          <button class="sm ${mt ? 'w' : ''}" data-cmd-maint="${esc(c.name)}" data-en="${mt ? '0' : '1'}">${mt ? 'Đang bảo trì' : 'Bảo trì'}</button>
          <button class="sm ${on ? 'g' : 'd'}" data-cmd-tog="${esc(c.name)}" data-st="${on ? '0' : '1'}">${on ? 'BẬT' : 'TẮT'}</button>
        </span>
      </div>`;
    }).join('');
  }

  // --- DOCS TAB ---
  function loadDocs(force) {
    if (docsCache && !force) { renderDocs(); return; }
    req('api.docs').then(r => {
      if (!r) return;
      docsCache = r;
      renderDocs();
    });
  }

  function renderDocs() {
    if (!docsCache) return;
    const conn = docsCache.connection || {};
    const eps = conn.endpoints || [];
    $('docsEndpoints').innerHTML =
      `<div class="kv"><span class="mu">HTTP Base</span><code>${esc(conn.http_base || '')}</code><button class="sm" data-copy="${esc(conn.http_base || '')}">Copy</button></div>` +
      `<div class="kv"><span class="mu">WebSocket URL</span><code>${esc(conn.ws_url || '')}</code><button class="sm" data-copy="${esc(conn.ws_url || '')}">Copy</button></div>` +
      `<div style="overflow:auto"><table><thead><tr><th>Method</th><th>Path</th><th>Auth</th><th>Mô tả</th></tr></thead><tbody>` +
      eps.map(e => `<tr><td><span class="tag t-ws">${esc(e.method)}</span></td><td><code>${esc(e.path)}</code></td><td>${e.auth ? '<span class="warn">Auth</span>' : '<span class="ok">Public</span>'}</td><td class="mu">${esc(e.desc)}</td></tr>`).join('') +
      `</tbody></table></div>`;
    $('docsAuth').innerHTML = (conn.auth_methods || []).map(a =>
      `<div class="opItem"><b>${esc(a.title)}</b><div class="mu" style="font-size:12px">${(a.steps || []).map(s => '• ' + esc(s)).join('<br>')}</div></div>`
    ).join('');
    renderSnippet();
    const grps = ['all'].concat(Array.from(new Set((docsCache.ops || []).map(o => o.group))));
    $('opsGrpFilter').innerHTML = grps.map(g =>
      `<button class="chip ${curOpGrp === g ? 'active' : ''}" data-op-grp="${esc(g)}">${esc(g === 'all' ? 'Tất cả' : g)}</button>`
    ).join('');
    renderOpsList();
  }

  function renderSnippet() {
    if (!docsCache || !docsCache.snippets) return;
    $('docsSnippet').textContent = docsCache.snippets[curSnip] || '';
    document.querySelectorAll('button[data-snip]').forEach(b => b.classList.toggle('active', b.dataset.snip === curSnip));
  }

  function renderOpsList() {
    if (!docsCache) return;
    const q = ($('opsSearch').value || '').trim().toLowerCase();
    const list = (docsCache.ops || []).filter(o => {
      if (curOpGrp !== 'all' && o.group !== curOpGrp) return false;
      if (!q) return true;
      return String(o.op).toLowerCase().includes(q) || String(o.title).toLowerCase().includes(q) || String(o.description).toLowerCase().includes(q);
    });
    $('opsCount').textContent = String(list.length);
    $('opsListBox').innerHTML = list.map((o, idx) => {
      const exStr = JSON.stringify(o.example ? o.example.d : {});
      return `<div class="opItem">
        <div class="opHead">
          <span><span class="opName">${esc(o.op)}</span> <span class="tag">${esc(o.group)}</span> <b>${esc(o.title)}</b></span>
          <button class="sm p" data-try-op="${esc(o.op)}" data-try-d="${esc(exStr)}">Thử ngay</button>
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
      retry = 1000;
      $('dot').classList.add('on');
      $('conn').textContent = 'Online';
      if (liveOn) req('sub', {channels: ['msg', 'out', 'event']});
    };
    ws.onmessage = ev => {
      let m;
      try { m = JSON.parse(ev.data); } catch (e) { return; }
      if (m.id && pend[m.id]) {
        const p = pend[m.id];
        delete pend[m.id];
        if (m.ok) p.res(m.d); else p.rej(m.e || 'error');
        return;
      }
      if (m.ev === 'welcome' && m.d) {
        if (m.d.status) setStatus(m.d.status);
        if (m.d.qr) setQr(m.d.qr);
        if (m.d.bots) renderBots(m.d.bots);
        if (m.d.items) {
          const f = $('feed');
          f.innerHTML = '';
          m.d.items.slice().reverse().forEach(pushFeed);
        }
        loadApiCfg();
        loadIconCfg();
      } else if (m.ev === 'qr') setQr(m.d);
      else if (m.ev === 'status') setStatus(m.d);
      else if (m.ev === 'msg' || m.ev === 'out' || m.ev === 'event') pushFeed(m.d);
      else if (m.ev === 'auth_required') showGate('Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.');
    };
    ws.onclose = () => {
      if (!loggedIn) return;
      $('dot').classList.remove('on');
      $('conn').textContent = 'Reconnecting...';
      retryTimer = setTimeout(connect, retry);
      retry = Math.min(15000, retry * 1.7);
    };
  }

  // Static listeners (CSP nonce-safe, zero inline handlers)
  $('loginForm').addEventListener('submit', doLogin);
  $('btnWebLogout').addEventListener('click', doLogout);
  $('activeBot').addEventListener('change', () => {
    if (!loggedIn) return;
    loadIconCfg(); loadAdv();
    if ($('tab-features').classList.contains('active')) { loadFeatures(); loadGroupListForFeat(); }
  });
  document.querySelectorAll('.tabBtn').forEach(b => b.addEventListener('click', () => showTab(b.dataset.tab)));

  // Control tab
  $('btnQrStart').addEventListener('click', () => req('qr.start', {force: true}));
  $('btnQrCancel').addEventListener('click', () => req('qr.cancel'));
  $('btnLogoutAll').addEventListener('click', () => {
    if (confirm('Xoá hết tài khoản Zalo & cookie để quét QR mới?')) {
      req('bot.logout', {start_qr: true}).then(() => { req('bot.list'); req('status'); });
    }
  });
  $('btnExportSession').addEventListener('click', () => {
    const pw = prompt('Nhập lại mật khẩu quản trị để xuất backup:');
    if (!pw) return;
    req('session.export', {password: pw}).then(r => {
      if (r && r.b64) $('apiOut').textContent = 'SESSION_JSON_B64=\n' + r.b64;
    });
  });
  $('btnBotRefresh').addEventListener('click', () => req('bot.list'));
  $('btnSendZalo').addEventListener('click', () => {
    req('zalo.send', botArg({threadId: $('tid').value.trim(), threadType: $('ttype').value, text: $('msg').value}))
      .then(r => { $('apiOut').textContent = JSON.stringify(r, null, 2); });
  });
  $('btnCallZalo').addEventListener('click', () => {
    let kw = {};
    try { kw = $('kwargs').value.trim() ? JSON.parse($('kwargs').value) : {}; }
    catch (e) { $('apiOut').textContent = 'JSON kwargs lỗi'; return; }
    req('zalo.call', botArg({method: $('method').value.trim(), kwargs: kw}))
      .then(r => { $('apiOut').textContent = JSON.stringify(r, null, 2); });
  });
  $('btnLoadAdv').addEventListener('click', loadAdv);
  $('btnAdvBroadcast').addEventListener('click', () => req('adv.broadcast', botArg()).then(r => out('adv.broadcast', r)));
  $('btnSaveAdv').addEventListener('click', () => {
    req('adv.update', botArg({on: $('advOn').checked, interval_min: parseInt($('advInt').value || '60', 10), content: $('advText').value, compact: true}))
      .then(r => out('adv.update', (r && r.adv) || r));
  });
  $('btnLoadAdvGroups').addEventListener('click', () => req('adv.groups.list', botArg()).then(renderAdvGroups));
  $('btnAdvAllOn').addEventListener('click', () => req('adv.groups.update', botArg({selectAll: true})).then(renderAdvGroups));
  $('btnAdvAllOff').addEventListener('click', () => req('adv.groups.update', botArg({clearAll: true})).then(renderAdvGroups));
  $('btnUploadBg').addEventListener('click', () => {
    const f = $('bgFile').files[0];
    if (!f) { out('bg.set', {error: 'Chọn file ảnh trước'}); return; }
    const rd = new FileReader();
    rd.onload = () => req('bg.set', {image_b64: rd.result}).then(r => { out('bg.set', r); loadBg(); });
    rd.readAsDataURL(f);
  });
  $('btnResetBg').addEventListener('click', () => req('bg.reset').then(r => { out('bg.reset', r); loadBg(); }));
  $('btnLoadBg').addEventListener('click', loadBg);
  $('btnApplyRole').addEventListener('click', () => {
    req('user.role.action', botArg({uid: $('roleUid').value.trim(), action: $('roleAct').value, compact: true}))
      .then(r => out('user.role.action', (r && r.globalSettings) || r));
  });
  $('btnDashboard').addEventListener('click', () => req('bot.dashboard', botArg({lite: true})).then(r => out('bot.dashboard', r)));
  $('apiMasterBtn').addEventListener('click', () => req('api.config.update', {enabled: !apiEnabled}).then(renderApiCfg));
  $('btnSaveIconCfg').addEventListener('click', () => {
    req('icon.settings.update', botArg({cmdAutoReact: $('cmdReactOn').checked, cmdReactIcon: $('cmdReactIcon').value}))
      .then(r => out('icon.settings.update', r));
  });
  $('btnSendIcon').addEventListener('click', () => {
    req('zalo.react', botArg({
      threadId: $('rTid').value.trim(), msgId: $('rMid').value.trim(),
      cliMsgId: $('rCid').value.trim(), icon: $('rIcon').value.trim() || '/-heart'
    })).then(r => out('zalo.react', r));
  });
  $('liveBtn').addEventListener('click', () => {
    liveOn = !liveOn;
    $('liveBtn').textContent = liveOn ? 'Live: BẬT' : 'Live: TẮT';
    $('liveBtn').className = liveOn ? 'g' : '';
    req(liveOn ? 'sub' : 'unsub', {channels: ['msg', 'out', 'event']});
  });
  $('btnLoadStore').addEventListener('click', () => {
    req('data.list', {limit: 60}).then(r => {
      const f = $('feed'); f.innerHTML = '';
      ((r && r.items) || []).reverse().forEach(pushFeed);
    });
  });
  $('btnClearStore').addEventListener('click', () => {
    if (confirm('Xoá toàn bộ JSON store?')) {
      req('data.clear').then(() => { $('feed').innerHTML = '<div class="mu">Đã xoá</div>'; req('status'); });
    }
  });

  // Features tab listeners
  $('btnFeatRefresh').addEventListener('click', loadFeatures);
  document.querySelectorAll('input[data-feat]').forEach(inp => {
    inp.addEventListener('change', () => {
      req('features.toggle', botArg({feature: inp.dataset.feat, enabled: inp.checked})).then(r => fOut('features.toggle', r));
    });
  });
  document.querySelectorAll('input[data-style]').forEach(inp => {
    inp.addEventListener('change', () => {
      const p = {}; p[inp.dataset.style] = inp.checked;
      req('bot.style.update', botArg(p)).then(r => fOut('bot.style.update', r));
    });
  });
  $('btnSysSyncGroups').addEventListener('click', () => req('group.sync', botArg()).then(r => { fOut('group.sync', {synced: r && r.synced_count, members: r && r.synced_members}); loadGroupListForFeat(); }));
  $('btnSysClearCache').addEventListener('click', () => req('system.cache.clear', {}).then(r => fOut('system.cache.clear', r)));
  $('btnSysTursoPush').addEventListener('click', () => req('system.turso.sync', botArg({action: 'push'})).then(r => fOut('system.turso.sync', r)));
  $('btnSysHealth').addEventListener('click', () => req('system.health', {}).then(r => fOut('system.health', r)));
  $('btnAntiThSave').addEventListener('click', () => req('anti.threshold.set', botArg({threshold: parseInt($('antiThVal').value || '7', 10)})).then(r => fOut('anti.threshold.set', r)));
  $('btnAntiThAll').addEventListener('click', () => req('anti.threshold.set', botArg({threshold: parseInt($('antiThVal').value || '7', 10), applyAll: true})).then(r => fOut('anti.threshold.set', r)));
  $('btnAclLoad').addEventListener('click', () => req('group.acl.list', botArg()).then(r => {
    const ents = (r && r.entries) || [];
    $('aclBox').innerHTML = ents.map(e => `<div class="fi"><b>${esc(e.name || e.uid)}</b> <span class="mu">(${esc(e.uid)})</span> <span class="ok">${esc((e.flags || []).join(','))}</span></div>`).join('') || '<div class="mu">Trống</div>';
  }));
  $('btnAclGrant').addEventListener('click', () => req('group.acl.set', botArg({uid: $('aclUid').value.trim(), action: 'grant', flag: 'bypass'})).then(r => fOut('group.acl.set', r)));
  $('btnAclRevoke').addEventListener('click', () => req('group.acl.set', botArg({uid: $('aclUid').value.trim(), action: 'revoke', flag: 'bypass'})).then(r => fOut('group.acl.set', r)));
  $('btnViolList').addEventListener('click', () => req('group.violations.list', botArg({groupId: $('featGrpSel').value || ''})).then(r => fOut('group.violations.list', r)));
  $('btnViolClearAll').addEventListener('click', () => {
    if (confirm('Xoá toàn bộ dữ liệu vi phạm Anti?')) req('group.violations.clear', botArg({all: true})).then(r => fOut('group.violations.clear', r));
  });
  $('btnGrpListLoad').addEventListener('click', loadGroupListForFeat);
  $('featGrpSel').addEventListener('change', renderSelectedGroup);
  $('gfBotOn').addEventListener('change', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.bot.toggle', botArg({groupId: gid, enabled: $('gfBotOn').checked})).then(r => {
      const g = grpCache.find(x => String(x.id) === gid); if (g) g.botOn = $('gfBotOn').checked;
      fOut('group.bot.toggle', r);
    });
  });
  $('gfDlAuto').addEventListener('change', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.dlauto.toggle', botArg({groupId: gid, enabled: $('gfDlAuto').checked})).then(r => {
      if ($('gfDlAuto').checked) dlAutoSet.add(gid); else dlAutoSet.delete(gid);
      fOut('group.dlauto.toggle', r);
    });
  });
  $('gfTestMode').addEventListener('change', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('features.toggle', botArg({feature: 'testMode', groupId: gid, enabled: $('gfTestMode').checked})).then(r => { syncGrpFromCompact(r); fOut('testMode', r); });
  });
  $('gfMuteAll').addEventListener('change', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.mute.set', botArg({groupId: gid, action: $('gfMuteAll').checked ? 'mute_all' : 'unmute_all'})).then(r => {
      muteAllMap[gid] = $('gfMuteAll').checked; fOut('group.mute.set', r);
    });
  });
  $('btnAntiAllOn').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.anti.toggle_all', botArg({groupId: gid, enabled: true, compact: true})).then(syncGrpFromCompact);
  });
  $('btnAntiAllOff').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.anti.toggle_all', botArg({groupId: gid, enabled: false, compact: true})).then(syncGrpFromCompact);
  });
  $('btnEvAllOn').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.events.toggle_all', botArg({groupId: gid, enabled: true, compact: true})).then(syncGrpFromCompact);
  });
  $('btnEvAllOff').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.events.toggle_all', botArg({groupId: gid, enabled: false, compact: true})).then(syncGrpFromCompact);
  });
  $('btnSaveBw').addEventListener('click', () => {
    const gid = $('featGrpSel').value; if (!gid) return;
    req('group.badwords.update', botArg({groupId: gid, words: $('gfBadWords').value, enabled: $('gfBwOn').checked, compact: true})).then(r => { syncGrpFromCompact(r); fOut('badwords', r); });
  });
  $('antiChips').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-anti-key]'); if (!b) return;
    const gid = $('featGrpSel').value; if (!gid) return;
    req('features.toggle', botArg({feature: b.dataset.antiKey, groupId: gid, enabled: b.dataset.on === '1'})).then(syncGrpFromCompact);
  });
  $('evChips').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-ev-key]'); if (!b) return;
    const gid = $('featGrpSel').value; if (!gid) return;
    req('features.toggle', botArg({feature: b.dataset.evKey, groupId: gid, enabled: b.dataset.on === '1'})).then(syncGrpFromCompact);
  });
  $('btnCmdLoad').addEventListener('click', () => req('bot.commands', botArg()).then(r => { cmdCache = (r && r.commands) || []; renderCmdList(); }));
  $('cmdSearch').addEventListener('input', renderCmdList);
  $('cmdListBox').addEventListener('click', ev => {
    const bt = ev.target.closest('button[data-cmd-tog]');
    if (bt) {
      const name = bt.dataset.cmdTog, st = bt.dataset.st === '1';
      req('bot.command.toggle', botArg({name, status: st})).then(r => {
        if (!r) return;
        const c = cmdCache.find(x => x.name === name); if (c) c.status = st; renderCmdList();
      });
      return;
    }
    const bm = ev.target.closest('button[data-cmd-maint]');
    if (bm) {
      const name = bm.dataset.cmdMaint, en = bm.dataset.en === '1';
      req('bot.command.maintenance', botArg({name, enabled: en})).then(r => {
        if (!r) return;
        const c = cmdCache.find(x => x.name === name); if (c) c.maintenance = en; renderCmdList();
      });
    }
  });

  // Docs tab listeners
  $('btnDocsReload').addEventListener('click', () => loadDocs(true));
  document.querySelectorAll('button[data-snip]').forEach(b => b.addEventListener('click', () => { curSnip = b.dataset.snip; renderSnippet(); }));
  $('btnCopySnip').addEventListener('click', () => copyText($('docsSnippet').textContent, $('btnCopySnip')));
  $('docsEndpoints').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-copy]');
    if (b) copyText(b.dataset.copy, b);
  });
  $('opsSearch').addEventListener('input', renderOpsList);
  $('opsGrpFilter').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-op-grp]'); if (!b) return;
    curOpGrp = b.dataset.opGrp;
    $('opsGrpFilter').querySelectorAll('.chip').forEach(c => c.classList.toggle('active', c.dataset.opGrp === curOpGrp));
    renderOpsList();
  });
  $('opsListBox').addEventListener('click', ev => {
    const b = ev.target.closest('button[data-try-op]'); if (!b) return;
    $('tryOp').value = b.dataset.tryOp;
    try { $('tryData').value = JSON.stringify(JSON.parse(b.dataset.tryD || '{}'), null, 2); }
    catch (e) { $('tryData').value = '{}'; }
    $('tryOut').textContent = 'Đã nạp mẫu. Bấm "Gửi qua WebSocket" để chạy!';
  });
  $('btnTrySend').addEventListener('click', () => {
    const op = $('tryOp').value.trim();
    let d = {};
    try { d = $('tryData').value.trim() ? JSON.parse($('tryData').value) : {}; }
    catch (e) { $('tryOut').textContent = 'JSON payload lỗi: ' + e.message; return; }
    $('tryOut').textContent = 'Đang gửi ' + op + '...';
    req(op, d).then(r => { $('tryOut').textContent = JSON.stringify(r, null, 2); });
  });

  // Delegated listeners for dynamic rows (XSS-safe)
  $('botRows').addEventListener('click', ev => {
    const btn = ev.target.closest('button[data-act]');
    if (!btn) return;
    const act = btn.dataset.act;
    const id = btn.dataset.id || '';
    if (act === 'bot.start' || act === 'bot.stop') botOp(act, id);
    else if (act === 'bot.prefix') {
      const p = prompt('Prefix mới:', btn.dataset.prefix || ',');
      if (p !== null) req('bot.update', {author_id: id, prefix: p}).then(() => req('bot.list'));
    } else if (act === 'bot.delete') {
      if (confirm('Xoá bot?')) botOp('bot.delete', id);
    }
  });
  $('advGrpBox').addEventListener('change', ev => {
    const inp = ev.target.closest('input[data-adv-gid]');
    if (!inp) return;
    req('adv.groups.update', botArg({groupId: inp.dataset.advGid, allowed: inp.checked})).then(renderAdvGroups);
  });
  $('apiGrpBox').addEventListener('click', ev => {
    const btn = ev.target.closest('button[data-api-grp]');
    if (!btn) return;
    req('api.config.update', {group: btn.dataset.apiGrp, on: btn.dataset.on === '1'}).then(renderApiCfg);
  });

  fetch('/api/auth/me', {credentials: 'include'})
    .then(r => r.json())
    .then(j => {
      if (j && j.authenticated) enterApp(j.email || '');
      else showGate('');
    })
    .catch(() => showGate(''));
})();
</script>
</body>
</html>
"""
