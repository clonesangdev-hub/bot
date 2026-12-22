INDEX_HTML = r"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>zBot WS Control</title>
<style>
:root{--bg:#090d16;--card:#111827;--bd:#1f2937;--ac:#22d3ee;--ok:#10b981;--warn:#f59e0b;--err:#ef4444;--tx:#e5e7eb;--mu:#9ca3af}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--tx);font:13px/1.45 system-ui,-apple-system,sans-serif;padding:12px}
.wrap{max-width:1080px;margin:0 auto;display:grid;gap:12px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:10px 14px}
.brand{font-weight:700;font-size:15px;display:flex;align-items:center;gap:8px}
.dot{width:9px;height:9px;border-radius:50%;background:var(--err);display:inline-block}
.dot.on{background:var(--ok);box-shadow:0 0 8px var(--ok)}
.pills{display:flex;flex-wrap:wrap;gap:6px;font-size:12px;color:var(--mu)}
.pill{background:#0b1220;border:1px solid var(--bd);padding:3px 8px;border-radius:999px}
.pill b{color:var(--tx)}
.grid{display:grid;grid-template-columns:320px 1fr;gap:12px}
@media(max-width:780px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid var(--bd);border-radius:10px;padding:14px;display:flex;flex-direction:column;gap:10px}
.card h3{font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--ac);display:flex;justify-content:space-between;align-items:center}
.qrbox{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}
.qrbox img{width:236px;height:236px;background:#fff;padding:6px;border-radius:10px;object-fit:contain;display:none}
.qrph{width:236px;height:236px;border:1px dashed var(--bd);border-radius:10px;display:flex;align-items:center;justify-content:center;color:var(--mu);padding:16px}
.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
button{background:#1e293b;color:var(--tx);border:1px solid var(--bd);border-radius:7px;padding:6px 10px;font-size:12px;cursor:pointer}
button:hover{border-color:var(--ac)}
button.p{background:var(--ac);color:#041016;border-color:var(--ac);font-weight:600}
button.d{background:#3b141a;color:#fca5a5;border-color:#7f1d1d}
button.g{background:#0d2f24;color:#6ee7b7;border-color:#065f46}
input,select,textarea{background:#0b1220;color:var(--tx);border:1px solid var(--bd);border-radius:7px;padding:6px 8px;font:12px ui-monospace,monospace}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{text-align:left;padding:6px 4px;border-bottom:1px solid var(--bd)}
th{color:var(--mu);font-weight:600}
.feed{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:8px;max-height:220px;overflow:auto;font:11.5px/1.4 ui-monospace,monospace;display:flex;flex-direction:column;gap:4px}
.fi{border-bottom:1px solid #162032;padding-bottom:3px;word-break:break-word}
.tag{display:inline-block;padding:0 5px;border-radius:4px;font-size:10px;margin-right:4px;background:#1f2937}
.t-in{color:#38bdf8}.t-out{color:#34d399}.t-ev{color:#fbbf24}.t-ws{color:#c084fc}
.ok{color:var(--ok)}.warn{color:var(--warn)}.err{color:var(--err)}.mu{color:var(--mu)}
pre{background:#0b1220;border:1px solid var(--bd);border-radius:8px;padding:8px;max-height:140px;overflow:auto;font:11px ui-monospace,monospace;white-space:pre-wrap;word-break:break-all}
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
  <form id="loginForm" class="gateCard" onsubmit="return doLogin(event)">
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
      <select id="activeBot" title="Chọn tài khoản Zalo thao tác" onchange="onSelectBot()" style="padding:3px 8px;border-radius:999px;font-size:12px"><option value="">Tài khoản mặc định</option></select>
      <span class="pill">RAM <b id="ram">-</b> MB</span>
      <span class="pill">Up <b id="up">-</b></span>
      <span class="pill">WS <b id="wsc">-</b></span>
      <span class="pill">Bots <b id="botsN">-</b></span>
      <span class="pill">JSON <b id="jsz">-</b> KB (<b id="jcnt">-</b>)</span>
      <span class="pill">KA <b id="ka">-</b></span>
      <span class="pill">DB <b id="dbSt">-</b></span>
      <span class="pill" id="userPill" style="display:none"><b id="userEmail"></b></span>
      <button class="d" style="padding:3px 9px;border-radius:999px" onclick="doLogout()">Đăng xuất Web</button>
    </div>
  </div>

  <div class="grid">
    <div class="card">
      <h3>QR Login <span id="qst" class="mu">idle</span></h3>
      <div class="qrbox">
        <img id="qrimg" alt="QR Code">
        <div id="qrph" class="qrph">Đang chờ mã QR qua WebSocket...</div>
        <div id="qmsg" class="mu">Không cần cookie sẵn</div>
      </div>
      <div class="row" style="justify-content:center">
        <button class="p" onclick="req('qr.start',{force:true})">+ Thêm / Quét QR Zalo</button>
        <button onclick="req('qr.cancel')">Huỷ QR</button>
        <button class="d" onclick="logoutAll()">Xoá hết Zalo</button>
        <button onclick="exportSession()">Backup</button>
      </div>
    </div>

    <div style="display:grid;gap:12px">
      <div class="card">
        <h3>Danh sách Bot <button onclick="req('bot.list')">Làm mới</button></h3>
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
          <button class="p" onclick="sendZalo()">Gửi</button>
        </div>
        <div class="row">
          <input id="method" placeholder="method (vd: fetchAccountInfo)" style="width:200px">
          <input id="kwargs" placeholder='{"uid":"..."} JSON' style="flex:1;min-width:140px">
          <button onclick="callZalo()">Gọi API</button>
        </div>
        <pre id="apiOut">Kết quả API sẽ hiện ở đây...</pre>
      </div>
    </div>
  </div>

  <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">
    <div class="card">
      <h3>Quảng cáo (ADV)
        <span class="row">
          <button onclick="loadAdv()">Tải</button>
          <button onclick="req('adv.broadcast').then(r=>out('adv.broadcast',r))">Gửi ngay</button>
        </span>
      </h3>
      <div class="row">
        <label><input id="advOn" type="checkbox"> Bật ADV</label>
        <input id="advInt" type="number" min="5" max="1440" value="60" style="width:76px" placeholder="phút">
        <span class="mu">phút</span>
      </div>
      <textarea id="advText" rows="2" placeholder="Nội dung quảng cáo..."></textarea>
      <button class="p" onclick="saveAdv()">Lưu ADV</button>
      <div class="row" style="justify-content:space-between;margin-top:4px">
        <span class="mu" id="advGrpSt">Nhóm gửi ADV:</span>
        <span class="row">
          <button onclick="loadAdvGroups()">Chọn nhóm</button>
          <button onclick="advGrpAll(true)">Chọn hết</button>
          <button class="d" onclick="advGrpAll(false)">Bỏ hết</button>
        </span>
      </div>
      <div id="advGrpBox" class="feed" style="max-height:110px;display:none"></div>
    </div>

    <div class="card">
      <h3>Ảnh nền chung (Set BG) <span id="bgSt" class="mu">default</span></h3>
      <input id="bgFile" type="file" accept="image/png,image/jpeg,image/webp">
      <div class="row">
        <button class="p" onclick="uploadBg()">Đặt nền</button>
        <button class="d" onclick="resetBg()">Xoá nền</button>
        <button onclick="loadBg()">Kiểm tra</button>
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
        </select>
        <button class="p" onclick="applyRole()">Áp dụng</button>
      </div>
      <button onclick="req('bot.dashboard',botArg()).then(r=>out('bot.dashboard',r))">Xem Dashboard JSON</button>
    </div>

    <div class="card">
      <h3>Bật/Tắt API (WS) & Icon
        <button id="apiMasterBtn" class="g" onclick="toggleApiMaster()">API: BẬT</button>
      </h3>
      <div id="apiGrpBox" class="row"></div>
      <div class="row">
        <label><input id="cmdReactOn" type="checkbox"> Auto-react lệnh</label>
        <input id="cmdReactIcon" value="/-thanks" style="width:92px" placeholder="/-thanks">
        <button onclick="saveIconCfg()">Lưu</button>
      </div>
      <div class="row">
        <input id="rTid" placeholder="threadId" style="width:105px">
        <input id="rMid" placeholder="msgId" style="width:90px">
        <input id="rCid" placeholder="cliMsgId" style="width:90px">
        <input id="rIcon" value="/-heart" style="width:76px">
        <button class="p" onclick="sendIcon()">Thả icon</button>
      </div>
    </div>
  </div>

  <div class="card">
    <h3>Lưu lượng WebSocket & JSON Store
      <span class="row">
        <button id="liveBtn" onclick="toggleLive()">Live: TẮT</button>
        <button onclick="loadStore()">Tải JSON</button>
        <button class="d" onclick="clearStore()">Xoá JSON</button>
      </span>
    </h3>
    <div id="feed" class="feed"><div class="mu">Chưa có dữ liệu...</div></div>
  </div>
</div>

<script>
(function(){
  let ws, seq=0, retry=1000, retryTimer=null, pend={}, liveOn=false, loggedIn=false, lastBots=[];
  const qs = new URLSearchParams(location.search);
  let tok = qs.get('token') || sessionStorage.getItem('ws_tok') || '';
  if(qs.get('token')) sessionStorage.setItem('ws_tok', tok);
  const $ = id => document.getElementById(id);
  const esc = s => String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const fmtUp = s => {s=Math.floor(s||0);const h=Math.floor(s/3600),m=Math.floor((s%3600)/60),x=s%60;return h?`${h}h${m}m`:m?`${m}m${x}s`:`${x}s`;};
  const fmtT = t => new Date((t||Date.now()/1000)*1000).toLocaleTimeString('vi-VN',{hour12:false});
  const selBot = () => ($('activeBot') && $('activeBot').value) || '';
  window.botArg = extra => {
    const o = Object.assign({}, extra||{});
    const aid = selBot();
    if(aid){ o.author_id = aid; o.bot_id = aid; }
    return o;
  };
  function authHeaders(extra){
    const h = Object.assign({}, extra||{});
    if(tok) h['Authorization'] = 'Bearer ' + tok;
    return h;
  }
  function showGate(msg){
    loggedIn = false;
    if(retryTimer){ clearTimeout(retryTimer); retryTimer=null; }
    if(ws){ try{ws.onclose=null; ws.close();}catch(e){} ws=null; }
    $('dot').classList.remove('on'); $('conn').textContent='Locked';
    $('appWrap').style.display='none';
    $('loginGate').style.display='flex';
    $('loginErr').textContent = msg||'';
    $('userPill').style.display='none';
  }
  function enterApp(email){
    loggedIn = true;
    $('loginGate').style.display='none';
    $('appWrap').style.display='grid';
    $('loginErr').textContent='';
    if(email){ $('userEmail').textContent=email; $('userPill').style.display='inline-flex'; }
    if(!ws || ws.readyState>1) connect();
  }
  window.doLogin = function(ev){
    if(ev) ev.preventDefault();
    const email = $('loginEmail').value.trim();
    const password = $('loginPass').value;
    $('loginErr').textContent='';
    $('loginBtn').disabled=true;
    fetch('/api/auth/login',{
      method:'POST',
      credentials:'include',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({email,password})
    }).then(r=>r.json().then(j=>({ok:r.ok,status:r.status,j}))).then(({ok,j})=>{
      $('loginBtn').disabled=false;
      if(!ok || !j.ok){
        $('loginErr').textContent = (j && j.e) || 'Đăng nhập thất bại';
        return;
      }
      if(j.token){ tok = j.token; sessionStorage.setItem('ws_tok', tok); }
      $('loginPass').value='';
      enterApp(j.email||email);
    }).catch(()=>{
      $('loginBtn').disabled=false;
      $('loginErr').textContent='Lỗi kết nối máy chủ';
    });
    return false;
  };
  window.doLogout = function(){
    fetch('/api/auth/logout',{
      method:'POST',
      credentials:'include',
      headers:authHeaders({'Content-Type':'application/json'}),
      body:JSON.stringify({token:tok})
    }).catch(()=>{}).finally(()=>{
      tok=''; sessionStorage.removeItem('ws_tok');
      showGate('');
    });
  };
  window.onSelectBot = () => {
    if(loggedIn){
      loadIconCfg();
      loadAdv();
    }
  };

  function setQr(q){
    if(!q) return;
    $('qst').textContent = q.status||'idle';
    $('qmsg').textContent = q.msg||'';
    if(q.img){
      $('qrimg').src = q.img; $('qrimg').style.display='block'; $('qrph').style.display='none';
    } else {
      $('qrimg').style.display='none'; $('qrph').style.display='flex';
      $('qrph').textContent = q.status==='confirmed' ? 'Đăng nhập thành công!' : (q.msg||'Chưa có QR');
    }
    if(q.status==='confirmed' && loggedIn){
      setTimeout(()=>{ req('bot.list'); req('status'); }, 600);
    }
  }

  function setStatus(s){
    if(!s) return;
    $('ram').textContent = s.ram_mb!=null ? s.ram_mb : '-';
    $('up').textContent = fmtUp(s.uptime);
    $('wsc').textContent = s.ws_clients!=null ? s.ws_clients : '-';
    if(s.bots) $('botsN').textContent = `${s.bots.live}/${s.bots.total}`;
    if(s.store){
      $('jsz').textContent = (s.store.bytes/1024).toFixed(1);
      $('jcnt').textContent = `${s.store.count}/${s.store.max_items}`;
    }
    if(s.keepalive) $('ka').textContent = s.keepalive.enabled ? `ON(${s.keepalive.count}/${s.keepalive.skipped||0})` : 'OFF';
    if($('dbSt')) $('dbSt').textContent = (s.turso && s.turso.enabled) ? 'Turso' : 'Local';
  }

  function renderBotSelector(list){
    const sel = $('activeBot');
    if(!sel) return;
    const prev = sel.value;
    if(!list || !list.length){
      sel.innerHTML = '<option value="">Chưa có tài khoản Zalo</option>';
      return;
    }
    sel.innerHTML = list.map(b=>{
      const id = esc(b.author_id||b.imei||'');
      const st = b._live ? '●' : (b.status ? '◐' : '○');
      const lbl = `${st} ${b.username||'(chưa rõ)'}${b.is_main_bot?' ★':''} (${id})`;
      return `<option value="${id}">${esc(lbl)}</option>`;
    }).join('');
    if(prev && Array.from(sel.options).some(o=>o.value===prev)) sel.value = prev;
  }

  function renderBots(list){
    lastBots = Array.isArray(list) ? list : [];
    renderBotSelector(lastBots);
    const tb = $('botRows');
    if(!lastBots.length){tb.innerHTML='<tr><td colspan="5" class="mu">Chưa có bot nào — hãy quét QR</td></tr>';return;}
    tb.innerHTML = lastBots.map(b=>{
      const id = esc(b.author_id||b.imei||'');
      const live = b._live ? '<span class="ok">LIVE</span>' : (b.status ? '<span class="warn">WAIT</span>' : '<span class="mu">OFF</span>');
      return `<tr>
        <td>${esc(b.username||'(chưa rõ)')}${b.is_main_bot?' <span class="ok">★</span>':''}</td>
        <td class="mu">${id}</td>
        <td>${esc(b.prefix||',')}</td>
        <td>${live}</td>
        <td class="row">
          ${b._live ? `<button onclick="botOp('bot.stop','${id}')">Dừng</button>` : `<button class="g" onclick="botOp('bot.start','${id}')">Chạy</button>`}
          <button onclick="editPrefix('${id}','${esc(b.prefix||',')}')">Prefix</button>
          <button class="d" onclick="if(confirm('Xoá bot?'))botOp('bot.delete','${id}')">Xoá</button>
        </td>
      </tr>`;
    }).join('');
  }

  function pushFeed(it){
    const f = $('feed');
    if(f.firstChild && f.firstChild.classList && f.firstChild.classList.contains('mu')) f.innerHTML='';
    const d = it.d||'ev', cls = d==='in'?'t-in':d==='out'?'t-out':d==='ws'?'t-ws':'t-ev';
    const el = document.createElement('div');
    el.className='fi';
    const meta = [it.tid?`tid:${it.tid}`:'', it.u?`u:${it.u}`:''].filter(Boolean).join(' ');
    el.innerHTML = `<span class="mu">${fmtT(it.t)}</span> <span class="tag ${cls}">${esc(d)}:${esc(it.k||'')}</span> ${meta?`<span class="mu">[${esc(meta)}]</span> `:''}${esc(it.m||'')}`;
    f.prepend(el);
    while(f.children.length>80) f.lastChild.remove();
  }

  window.req = function(op, d){
    return new Promise((res,rej)=>{
      if(!ws || ws.readyState!==1){rej('WS chưa kết nối');return;}
      const id = ++seq;
      pend[id] = {res,rej};
      ws.send(JSON.stringify({op, id, d:d||{}}));
      setTimeout(()=>{if(pend[id]){delete pend[id];rej('timeout');}},20000);
    }).then(r=>{
      if(op==='bot.list' && r && r.bots) renderBots(r.bots);
      if((op==='qr.start'||op==='qr.status'||op==='qr.cancel') && r) setQr(r);
      if((op==='status'||op==='system.status') && r) setStatus(r);
      return r;
    }).catch(e=>{$('apiOut').textContent='Lỗi: '+e;});
  };
  window.botOp = (op,id) => req(op,{author_id:id}).then(()=>setTimeout(()=>{req('bot.list');req('status');},400));
  window.editPrefix = (id,cur) => {const p=prompt('Prefix mới:',cur); if(p!==null) req('bot.update',{author_id:id,prefix:p}).then(()=>req('bot.list'));};
  window.logoutAll = () => {if(confirm('Đăng xuất tất cả tài khoản Zalo & xoá cookie?')) req('bot.logout',{start_qr:true}).then(()=>{req('bot.list');req('status');});};
  window.exportSession = () => req('session.export').then(r=>{if(r&&r.b64){$('apiOut').textContent='SESSION_JSON_B64=\n'+r.b64; try{navigator.clipboard.writeText(r.b64);}catch(e){}}});
  window.loadStore = () => req('data.list',{limit:60}).then(r=>{const f=$('feed');f.innerHTML='';(r&&r.items||[]).reverse().forEach(pushFeed);});
  window.clearStore = () => {if(confirm('Xoá toàn bộ JSON store?')) req('data.clear').then(()=>{$('feed').innerHTML='<div class="mu">Đã xoá</div>';req('status');});};
  window.out = (k,r) => {$('apiOut').textContent = k + ':\n' + JSON.stringify(r,null,2);};
  window.loadAdv = () => req('adv.get',botArg()).then(r=>{if(!r)return; $('advOn').checked=!!r.on; $('advInt').value=r.interval_min||60; $('advText').value=r.content||''; out('adv.get',r);});
  window.saveAdv = () => req('adv.update',botArg({on:$('advOn').checked,interval_min:parseInt($('advInt').value||'60',10),content:$('advText').value,compact:true})).then(r=>out('adv.update',r&&r.adv||r));
  window.renderAdvGroups = r => {
    if(!r) return;
    $('advGrpSt').textContent = `ADV (${r.mode}): ${r.allowedCount}/${r.total} nhóm`;
    const box = $('advGrpBox'); box.style.display='flex';
    box.innerHTML = (r.groups||[]).map(g=>`<label style="display:flex;gap:6px;align-items:center"><input type="checkbox" ${g.allowed?'checked':''} onchange="advGrpToggle('${esc(g.id)}',this.checked)"><span>${esc(g.name)} <span class="mu">(${g.totalMember})</span></span></label>`).join('') || '<div class="mu">Chưa có nhóm</div>';
  };
  window.loadAdvGroups = () => req('adv.groups.list',botArg()).then(renderAdvGroups);
  window.advGrpToggle = (id,allowed) => req('adv.groups.update',botArg({groupId:id,allowed})).then(renderAdvGroups);
  window.advGrpAll = sel => req('adv.groups.update',botArg(sel ? {selectAll:true} : {clearAll:true})).then(renderAdvGroups);
  window.loadBg = () => req('bg.get').then(r=>{if(!r)return; $('bgSt').textContent=r.bg_mode||'default'; if(r.has_custom_bg){$('bgPrev').src='/bg/preview?t='+Date.now()+(tok?'&token='+encodeURIComponent(tok):'');$('bgPrev').style.display='block';}else{$('bgPrev').style.display='none';} out('bg.get',r);});
  window.uploadBg = () => {
    const f=$('bgFile').files[0]; if(!f){out('bg.set',{error:'Chọn file ảnh trước'});return;}
    const rd=new FileReader();
    rd.onload=()=>req('bg.set',{image_b64:rd.result}).then(r=>{out('bg.set',r);loadBg();});
    rd.readAsDataURL(f);
  };
  window.resetBg = () => req('bg.reset').then(r=>{out('bg.reset',r);loadBg();});
  window.applyRole = () => req('user.role.action',botArg({uid:$('roleUid').value.trim(),action:$('roleAct').value})).then(r=>out('user.role.action',r&&r.globalSettings||r));
  let apiEnabled=true;
  window.renderApiCfg = r => {
    if(!r) return;
    apiEnabled = r.enabled!==false;
    $('apiMasterBtn').textContent = apiEnabled ? 'API: BẬT' : 'API: TẮT';
    $('apiMasterBtn').className = apiEnabled ? 'g' : 'd';
    const dis = new Set(r.disabled_groups||[]);
    $('apiGrpBox').innerHTML = Object.keys(r.groups||{}).map(g=>`<button class="${dis.has(g)?'d':'g'}" onclick="toggleApiGrp('${esc(g)}',${dis.has(g)})">${esc(g)}</button>`).join('');
  };
  window.loadApiCfg = () => req('api.config.get').then(renderApiCfg);
  window.toggleApiMaster = () => req('api.config.update',{enabled:!apiEnabled}).then(renderApiCfg);
  window.toggleApiGrp = (g,on) => req('api.config.update',{group:g,on}).then(renderApiCfg);
  window.loadIconCfg = () => req('icon.settings.get',botArg()).then(r=>{if(!r)return; $('cmdReactOn').checked=!!r.cmdAutoReact; $('cmdReactIcon').value=r.cmdReactIcon||'/-thanks';});
  window.saveIconCfg = () => req('icon.settings.update',botArg({cmdAutoReact:$('cmdReactOn').checked,cmdReactIcon:$('cmdReactIcon').value})).then(r=>out('icon.settings.update',r));
  window.sendIcon = () => req('zalo.react',botArg({threadId:$('rTid').value.trim(),msgId:$('rMid').value.trim(),cliMsgId:$('rCid').value.trim(),icon:$('rIcon').value.trim()||'/-heart'})).then(r=>out('zalo.react',r));
  window.sendZalo = () => req('zalo.send',botArg({threadId:$('tid').value.trim(),threadType:$('ttype').value,text:$('msg').value})).then(r=>{$('apiOut').textContent=JSON.stringify(r,null,2);});
  window.callZalo = () => {
    let kw={}; try{kw=$('kwargs').value.trim()?JSON.parse($('kwargs').value):{};}catch(e){$('apiOut').textContent='JSON kwargs lỗi';return;}
    req('zalo.call',botArg({method:$('method').value.trim(),kwargs:kw})).then(r=>{$('apiOut').textContent=JSON.stringify(r,null,2);});
  };

  window.toggleLive = () => {
    liveOn = !liveOn;
    $('liveBtn').textContent = liveOn ? 'Live: BẬT' : 'Live: TẮT';
    $('liveBtn').className = liveOn ? 'g' : '';
    req(liveOn ? 'sub' : 'unsub', {channels:['msg','out','event']});
  };
  function connect(){
    if(!loggedIn) return;
    if(retryTimer){ clearTimeout(retryTimer); retryTimer=null; }
    const proto = location.protocol==='https:'?'wss':'ws';
    const url = `${proto}://${location.host}/ws` + (tok?`?token=${encodeURIComponent(tok)}`:'');
    ws = new WebSocket(url);
    ws.onopen = () => {
      retry=1000; $('dot').classList.add('on'); $('conn').textContent='Online';
      if(liveOn) req('sub',{channels:['msg','out','event']});
    };
    ws.onmessage = ev => {
      let m; try{m=JSON.parse(ev.data);}catch(e){return;}
      if(m.id && pend[m.id]){
        const p=pend[m.id]; delete pend[m.id];
        if(m.ok) p.res(m.d); else p.rej(m.e||'error');
        return;
      }
      if(m.ev==='welcome' && m.d){
        if(m.d.status) setStatus(m.d.status);
        if(m.d.qr) setQr(m.d.qr);
        if(m.d.bots) renderBots(m.d.bots);
        if(m.d.items){const f=$('feed');f.innerHTML='';m.d.items.slice().reverse().forEach(pushFeed);}
        loadApiCfg(); loadIconCfg();
      }
      else if(m.ev==='qr') setQr(m.d);
      else if(m.ev==='status') setStatus(m.d);
      else if(m.ev==='msg'||m.ev==='out'||m.ev==='event') pushFeed(m.d);
      else if(m.ev==='auth_required'){
        tok=''; sessionStorage.removeItem('ws_tok');
        showGate('Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.');
      }
    };
    ws.onclose = () => {
      if(!loggedIn) return;
      $('dot').classList.remove('on'); $('conn').textContent='Reconnecting...';
      retryTimer = setTimeout(connect, retry); retry = Math.min(15000, retry*1.7);
    };
  }
  fetch('/api/auth/me',{credentials:'include',headers:authHeaders()})
    .then(r=>r.json())
    .then(j=>{
      if(j && j.authenticated) enterApp(j.email||'');
      else showGate('');
    })
    .catch(()=>showGate(''));
})();
</script>
</body>
</html>
"""
