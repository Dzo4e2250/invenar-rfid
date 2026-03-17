"""HTML templates for the RFID Scanner application."""


def login_page_html() -> str:
    return """<!DOCTYPE html>
<html lang="sl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RFID Scanner - Prijava</title>
    <link rel="manifest" href="/manifest.json">
    <meta name="theme-color" content="#1a1a2e">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #1a1a2e; color: white; min-height: 100vh;
            display: flex; align-items: center; justify-content: center;
        }
        .login-card { background: #16213e; padding: 40px; border-radius: 16px; width: 100%; max-width: 400px; margin: 20px; }
        h1 { text-align: center; margin-bottom: 8px; color: #00d4ff; font-size: 28px; }
        .subtitle { text-align: center; opacity: 0.6; margin-bottom: 30px; font-size: 14px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 6px; font-size: 14px; opacity: 0.8; }
        input[type="email"], input[type="password"] {
            width: 100%; padding: 12px 15px; font-size: 16px;
            border: 2px solid #4a4a6a; border-radius: 8px;
            background: #1a1a2e; color: white; outline: none;
        }
        input:focus { border-color: #00d4ff; }
        .btn-login {
            width: 100%; padding: 14px; font-size: 16px; font-weight: bold;
            background: #00d4ff; color: #1a1a2e; border: none; border-radius: 8px;
            cursor: pointer; transition: opacity 0.2s;
        }
        .btn-login:hover { opacity: 0.9; }
        .btn-login:disabled { opacity: 0.5; cursor: not-allowed; }
        .error-msg {
            background: rgba(255,71,87,0.2); border: 1px solid #ff4757; color: #ff4757;
            padding: 10px; border-radius: 8px; margin-bottom: 20px;
            display: none; text-align: center; font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="login-card">
        <h1>RFID Scanner</h1>
        <p class="subtitle">Lindstrom - Prijava v sistem</p>
        <div class="error-msg" id="errorMsg"></div>
        <div class="form-group">
            <label>E-posta</label>
            <input type="email" id="email" placeholder="email@example.com" autocomplete="email">
        </div>
        <div class="form-group">
            <label>Geslo</label>
            <input type="password" id="password" placeholder="Geslo" autocomplete="current-password">
        </div>
        <button class="btn-login" id="loginBtn" onclick="doLogin()">Prijava</button>
    </div>
    <script>
        async function doLogin() {
            var email = document.getElementById('email').value.trim();
            var password = document.getElementById('password').value;
            var btn = document.getElementById('loginBtn');
            var errEl = document.getElementById('errorMsg');
            errEl.style.display = 'none';
            if (!email || !password) { errEl.textContent = 'Vnesi e-posto in geslo'; errEl.style.display = 'block'; return; }
            btn.disabled = true; btn.textContent = 'Preverjam...';
            try {
                var response = await fetch('/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email, password: password }) });
                var data = await response.json();
                if (data.success) { window.location.href = '/'; }
                else { errEl.textContent = data.error || 'Napacna e-posta ali geslo'; errEl.style.display = 'block'; }
            } catch (err) { errEl.textContent = 'Napaka pri povezavi s streznikom'; errEl.style.display = 'block'; }
            btn.disabled = false; btn.textContent = 'Prijava';
        }
        document.getElementById('password').addEventListener('keydown', function(e) { if (e.key === 'Enter') doLogin(); });
        document.getElementById('email').addEventListener('keydown', function(e) { if (e.key === 'Enter') document.getElementById('password').focus(); });
        // Clear old service worker and caches on login page
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.getRegistrations().then(function(regs) {
                regs.forEach(function(r) { r.unregister(); });
            });
            caches.keys().then(function(names) {
                names.forEach(function(n) { caches.delete(n); });
            });
        }
    </script>
</body>
</html>"""


def main_app_html(user_email: str = "", user_role: str = "user") -> str:
    is_admin = user_role == "admin"
    admin_display = "" if is_admin else "display:none;"
    html = """<!DOCTYPE html>
<html lang="sl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RFID Scanner</title>
    <link rel="manifest" href="/manifest.json">
    <meta name="theme-color" content="#0d1117">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <style>
        :root { --bg-base: #0d1117; --bg-card: #161b22; --bg-elevated: #1c2333; --border: #30363d; --primary: #00d4ff; --success: #92D050; --danger: #FF6B6B; --warning: #ffa502; --text: #e6edf3; --text-muted: #8b949e; --tab-height: 60px; --safe-bottom: env(safe-area-inset-bottom, 0px); --blue: #4A90D9; --blue-bg: #1a2a4a; }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: var(--bg-base); color: var(--text); min-height: 100vh; min-height: 100dvh; }
        .tabs { display: flex; background: var(--bg-card); position: fixed; bottom: 0; left: 0; right: 0; z-index: 100; border-top: 1px solid var(--border); padding: 4px 0 var(--safe-bottom) 0; box-shadow: 0 -4px 20px rgba(0,0,0,0.5); }
        .tab { flex: 1; padding: 6px 4px 8px; text-align: center; cursor: pointer; transition: all 0.2s; font-size: 11px; color: var(--text-muted); display: flex; flex-direction: column; align-items: center; gap: 3px; -webkit-tap-highlight-color: transparent; position: relative; }
        .tab .tab-icon { font-size: 22px; line-height: 1; }
        .tab .tab-label { font-weight: 500; letter-spacing: 0.3px; }
        .tab.active { color: var(--primary); }
        .tab.active::before { content: ''; position: absolute; top: 0; left: 20%; right: 20%; height: 3px; background: var(--primary); border-radius: 0 0 3px 3px; }
        .tab.active .tab-icon { filter: drop-shadow(0 0 6px rgba(0,212,255,0.4)); }
        .tab:active { transform: scale(0.92); }
        .tab-badge { position: absolute; top: 2px; right: 25%; width: 8px; height: 8px; background: var(--danger); border-radius: 50%; display: none; }
        .tab-content { display: none; padding: 20px; padding-bottom: calc(var(--tab-height) + var(--safe-bottom) + 12px); max-width: 800px; margin: 0 auto; }
        .tab-content.active { display: block; }
        #scanner-tab.active { display: flex; flex-direction: column; height: calc(100dvh - var(--tab-height) - var(--safe-bottom)); padding-bottom: 0; overflow: hidden; }
        h1 { text-align: center; margin-bottom: 20px; color: #00d4ff; }
        h2 { margin-bottom: 15px; color: #00d4ff; font-size: 18px; }
        .camera-container { position: relative; width: 100%; height: clamp(160px, calc(100dvh - var(--tab-height) - var(--safe-bottom) - 380px), 240px); background: #000; border-radius: 12px; overflow: hidden; margin-bottom: 4px; }
        #video { width: 100%; height: 100%; object-fit: cover; display: block; }
        #canvas { display: none; }
        .scan-guide { position: absolute; top: 4%; left: 3%; width: 94%; height: 92%; pointer-events: none; z-index: 10; }
        .scan-guide-border { position: absolute; top: 0; left: 0; right: 0; bottom: 0; border: 2px solid rgba(0,212,255,0.9); border-radius: 8px; box-shadow: 0 0 0 12px rgba(0,0,0,0.5); }
        .scan-corner { position: absolute; width: 20px; height: 20px; border-color: #00d4ff; border-style: solid; }
        .scan-corner.tl { top: -1px; left: -1px; border-width: 3px 0 0 3px; border-radius: 8px 0 0 0; }
        .scan-corner.tr { top: -1px; right: -1px; border-width: 3px 3px 0 0; border-radius: 0 8px 0 0; }
        .scan-corner.bl { bottom: -1px; left: -1px; border-width: 0 0 3px 3px; border-radius: 0 0 0 8px; }
        .scan-corner.br { bottom: -1px; right: -1px; border-width: 0 3px 3px 0; border-radius: 0 0 8px 0; }
        .scan-hint { text-align: center; font-size: 11px; color: rgba(0,212,255,0.5); margin-bottom: 10px; }
        .controls { display: flex; gap: 12px; margin-bottom: 16px; align-items: center; justify-content: center; }
        button { padding: 12px 20px; font-size: 15px; font-weight: bold; border: none; border-radius: 8px; cursor: pointer; transition: transform 0.1s, opacity 0.2s; }
        button:active { transform: scale(0.98); }
        button:disabled { opacity: 0.5; cursor: not-allowed; }
        .btn-capture { width: 72px; height: 72px; border-radius: 50%; background: #00d4ff; color: #1a1a2e; font-size: 11px; font-weight: bold; padding: 0; border: 4px solid rgba(0,212,255,0.3); box-shadow: 0 0 20px rgba(0,212,255,0.3); flex-shrink: 0; }
        .btn-capture:active { transform: scale(0.92); box-shadow: 0 0 30px rgba(0,212,255,0.5); }
        .btn-side { padding: 8px 12px; font-size: 12px; border-radius: 8px; min-width: 50px; }
        .btn-primary { background: #00d4ff; color: #1a1a2e; }
        .btn-secondary { background: #4a4a6a; color: white; }
        .btn-success { background: #00c853; color: white; }
        .btn-danger { background: #ff4757; color: white; }
        .btn-warning { background: #ffa502; color: #1a1a2e; }
        .btn-undo { background: #9b59b6; color: white; font-size: 13px; padding: 8px 16px; margin-top: 8px; }
        .btn-torch { background: #ffa502; color: #1a1a2e; font-size: 16px; padding: 8px 12px; min-width: auto; flex: 0 0 auto; }
        .ctrl-btn { display: flex; flex-direction: column; align-items: center; gap: 2px; }
        .ctrl-btn .ctrl-label { font-size: 9px; color: var(--text-muted); font-weight: 500; letter-spacing: 0.3px; }
        .ctrl-btn-batch { border: 1px dashed var(--border) !important; background: transparent !important; color: var(--text-muted) !important; }
        .ctrl-btn-batch:hover { border-color: var(--primary) !important; color: var(--primary) !important; }
        .rfid-panel { background: var(--bg-card); border: 2px solid var(--primary); border-radius: 12px; padding: 15px; margin-bottom: 15px; overflow: hidden; max-height: 0; opacity: 0; transition: max-height 0.3s ease, opacity 0.3s ease, padding 0.3s ease, margin 0.3s ease; padding: 0 15px; margin-bottom: 0; }
        .rfid-panel.visible { max-height: 200px; opacity: 1; padding: 15px; margin-bottom: 15px; }
        #fileInput, #excelInput, #batchFileInput { display: none; }
        .batch-feed-item { padding:4px 0; border-bottom:1px solid var(--border); display:flex; align-items:center; gap:6px; }
        .batch-feed-dot { width:8px; height:8px; border-radius:50%; flex-shrink:0; }
        .batch-person-group { background:var(--bg-card); border-radius:10px; padding:12px; margin-bottom:10px; }
        .batch-person-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; font-weight:bold; }
        .batch-item-row { display:flex; justify-content:space-between; align-items:center; padding:6px 0; border-bottom:1px solid var(--border); font-size:13px; }
        .batch-item-row:last-child { border-bottom:none; }
        .batch-stat { display:inline-flex; align-items:center; gap:4px; padding:4px 10px; border-radius:6px; font-size:12px; font-weight:bold; }
        .batch-upload-drag { border-color:var(--primary) !important; background:rgba(0,212,255,0.05); }
        .loading { text-align: center; padding: 40px; display: none; }
        .spinner { width: 50px; height: 50px; border: 4px solid #2a2a4a; border-top-color: #00d4ff; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 15px; }
        @keyframes spin { to { transform: rotate(360deg); } }
        .stats-bar { background: #16213e; padding: 15px; border-radius: 8px; margin-bottom: 20px; display: flex; justify-content: space-around; text-align: center; }
        .stat-value { font-size: 28px; font-weight: bold; color: #00d4ff; }
        .stat-value.green { color: #92D050; }
        .stat-value.red { color: #FF6B6B; }
        .stat-value.blue { color: var(--blue); }
        .stat-label { font-size: 12px; opacity: 0.7; margin-top: 2px; }
        .progress-container { background: #2a2a4a; border-radius: 10px; height: 20px; margin-bottom: 20px; overflow: hidden; position: relative; }
        .progress-bar { height: 100%; border-radius: 10px; transition: width 0.3s; display: flex; }
        .progress-green { background: #92D050; height: 100%; }
        .progress-red { background: #FF6B6B; height: 100%; }
        .progress-blue { background: var(--blue); height: 100%; }
        .progress-text { position: absolute; top: 0; left: 0; right: 0; text-align: center; line-height: 20px; font-size: 12px; font-weight: bold; color: white; text-shadow: 0 0 3px rgba(0,0,0,0.5); }
        .confidence-bar { background: #2a2a4a; border-radius: 6px; height: 8px; margin: 6px 0; overflow: hidden; }
        .confidence-fill { height: 100%; border-radius: 6px; transition: width 0.3s; }
        .confidence-text { font-size: 11px; opacity: 0.7; }
        .search-section { background: #16213e; padding: 20px; border-radius: 12px; margin-bottom: 20px; }
        .search-input { flex: 1; padding: 12px 15px; font-size: 18px; font-family: monospace; letter-spacing: 3px; text-align: center; border: 2px solid #4a4a6a; border-radius: 8px; background: #1a1a2e; color: #00d4ff; outline: none; }
        .search-input:focus { border-color: #00d4ff; }
        .match-card { background: #16213e; border: 2px solid #4a4a6a; border-radius: 12px; padding: 15px; margin-bottom: 10px; }
        .match-card.already-green { border-color: #92D050; opacity: 0.7; }
        .match-card .match-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
        .match-card .match-rfid { font-family: monospace; font-size: 13px; color: #00d4ff; word-break: break-all; }
        .match-card .match-info { display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 10px; font-size: 14px; }
        .match-card .match-info span { opacity: 0.8; }
        .match-card .match-info strong { color: #00d4ff; }
        .badge { display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: bold; }
        .badge-green { background: #92D050; color: #1a1a2e; }
        .badge-blue { background: var(--blue); color: white; }
        .badge-row { background: #4a4a6a; color: white; }
        .badge-fuzzy { background: #9b59b6; color: white; }
        .review-item { display: flex; justify-content: space-between; align-items: center; padding: 10px 15px; background: #16213e; border-radius: 8px; margin-bottom: 6px; font-size: 14px; }
        .review-item.green { border-left: 4px solid #92D050; }
        .review-item.red { border-left: 4px solid #FF6B6B; }
        .review-item.blue { border-left: 4px solid var(--blue); }
        .review-item .ri-rfid { font-family: monospace; font-size: 12px; color: #00d4ff; }
        .review-item .ri-name { flex: 1; margin-left: 15px; }
        .empty-state { text-align: center; padding: 60px 20px; opacity: 0.6; }
        .toast-container { position: fixed; top: env(safe-area-inset-top, 12px); left: 50%; transform: translateX(-50%); z-index: 1000; display: flex; flex-direction: column; gap: 8px; width: 90%; max-width: 400px; pointer-events: none; }
        .toast { background: var(--success); color: white; padding: 12px 16px; border-radius: 10px; font-weight: 600; font-size: 14px; pointer-events: auto; animation: toastIn 0.3s ease-out; box-shadow: 0 4px 20px rgba(0,0,0,0.4); }
        .toast.removing { animation: toastOut 0.3s ease-in forwards; }
        @keyframes toastIn { from { opacity: 0; transform: translateY(-20px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes toastOut { from { opacity: 1; transform: translateY(0); } to { opacity: 0; transform: translateY(-20px); } }
        .section-title { margin: 20px 0 10px; font-size: 16px; color: #aaa; }
        .no-excel-msg { text-align: center; padding: 40px; opacity: 0.6; }
        .scan-history { margin-top: 8px; margin-bottom: 0; flex: 1; min-height: 0; display: flex; flex-direction: column; }
        .scan-history-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
        .scan-history-header h3 { font-size: 13px; color: var(--text-muted); margin: 0; font-weight: 600; }
        .scan-history-header .sh-count { font-size: 11px; color: var(--text-muted); opacity: 0.6; }
        .scan-history-list { flex: 1; overflow-y: auto; min-height: 0; }
        .history-item { display: flex; align-items: center; padding: 7px 10px; background: var(--bg-card); border-radius: 8px; margin-bottom: 4px; font-size: 12px; gap: 8px; border-left: 3px solid var(--border); }
        .history-item.hi-confirmed { border-left-color: var(--success); }
        .history-item.hi-unknown { border-left-color: var(--danger); }
        .history-item.hi-manual { border-left-color: var(--blue); }
        .history-item.hi-undo { border-left-color: var(--warning); }
        .history-item .hi-icon { font-size: 14px; flex-shrink: 0; }
        .history-item .hi-rfid { font-family: monospace; color: var(--primary); flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .history-item .hi-person { opacity: 0.7; flex-shrink: 0; max-width: 100px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .history-item .hi-time { opacity: 0.5; flex-shrink: 0; font-size: 11px; }
        @media (max-width: 600px) { .stats-bar { flex-wrap: wrap; gap: 10px; } .match-card .match-info { flex-direction: column; gap: 5px; } }
        .hamburger { position: fixed; top: 10px; right: 10px; z-index: 150; width: 40px; height: 40px; display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 22px; color: #aaa; background: rgba(22,33,62,0.9); border-radius: 8px; transition: color 0.2s, transform 0.3s; }
        .hamburger:hover { color: #00d4ff; }
        .hamburger.active { color: #00d4ff; transform: rotate(90deg); }
        .settings-overlay { display: none; position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.6); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px); z-index: 200; }
        .settings-panel { position: fixed; top: 0; right: -320px; width: 300px; height: 100%; background: var(--bg-card); z-index: 201; transition: right 0.3s ease; padding: 0; overflow-y: auto; box-shadow: -8px 0 30px rgba(0,0,0,0.4); }
        .settings-panel.open { right: 0; }
        .settings-panel-inner { padding: 20px; }
        .settings-close { position: absolute; top: 12px; right: 16px; font-size: 24px; color: #aaa; cursor: pointer; background: none; border: none; padding: 4px; z-index: 5; }
        .settings-close:hover { color: #fff; }
        .settings-user-header { display: flex; align-items: center; gap: 12px; padding: 20px; padding-bottom: 16px; border-bottom: 1px solid var(--border); margin-bottom: 16px; }
        .settings-avatar { width: 40px; height: 40px; border-radius: 50%; background: var(--primary); color: var(--bg-base); display: flex; align-items: center; justify-content: center; font-size: 16px; font-weight: bold; flex-shrink: 0; }
        .settings-user-info { overflow: hidden; }
        .settings-user-email { font-size: 14px; font-weight: 600; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .settings-user-role { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
        .settings-section { margin-bottom: 20px; }
        .settings-section-title { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; padding-bottom: 6px; border-bottom: 1px solid var(--border); }
        .settings-nav-link { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; cursor: pointer; color: var(--text); font-size: 14px; transition: background 0.2s; border: none; background: none; width: 100%; text-align: left; }
        .settings-nav-link:hover { background: var(--bg-elevated); }
        .settings-nav-icon { font-size: 18px; width: 24px; text-align: center; }
        .settings-footer { text-align: center; padding-top: 12px; border-top: 1px solid var(--border); margin-top: 8px; }
        @media (max-width: 600px) { .settings-panel { width: 100%; right: -110%; } }
        .setting-group { margin-bottom: 24px; }
        .setting-group label { display: block; font-size: 13px; color: #aaa; margin-bottom: 8px; }
        .model-select { width: 100%; padding: 10px 12px; font-size: 14px; background: #1a1a2e; color: #e0e0e0; border: 2px solid #4a4a6a; border-radius: 8px; cursor: pointer; outline: none; appearance: none; -webkit-appearance: none; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23888' d='M6 8L1 3h10z'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 12px center; }
        .model-select:focus { border-color: #00d4ff; }
        .model-select option { background: #1a1a2e; color: #e0e0e0; padding: 8px; }
        .scan-overlay { display: none; position: fixed; top: 0; left: 0; right: 0; bottom: var(--tab-height); z-index: 90; background: rgba(0,0,0,0.85); backdrop-filter: blur(4px); justify-content: center; align-items: center; padding: 20px; }
        .scan-overlay.visible { display: flex; }
        .scan-overlay-card { width: 100%; max-width: 380px; border-radius: 16px; padding: 24px; text-align: center; animation: overlayIn 0.3s ease-out; }
        @keyframes overlayIn { from { opacity: 0; transform: scale(0.9); } to { opacity: 1; transform: scale(1); } }
        .scan-overlay-progress { height: 3px; background: rgba(255,255,255,0.15); border-radius: 2px; margin-top: 16px; overflow: hidden; }
        .scan-overlay-progress-bar { height: 100%; border-radius: 2px; transition: width 0.1s linear; }
        .offline-banner { display: none; position: fixed; top: 0; left: 0; right: 0; padding: 6px; background: var(--danger); color: white; text-align: center; font-size: 12px; font-weight: bold; z-index: 500; }
        .offline-banner.visible { display: block; }
        .scan-status-bar { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; padding-right: 50px; background: var(--bg-card); border-radius: 10px; margin-bottom: 10px; font-size: 13px; }
        .scan-status-total { font-weight: bold; color: var(--text); }
        .scan-status-total span { color: var(--primary); font-size: 16px; margin-right: 2px; }
        .scan-status-counts { display: flex; gap: 10px; font-size: 12px; color: var(--text-muted); }
        .scan-status-counts .sc-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 3px; vertical-align: middle; }
        .scan-loading-overlay { display: none; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); z-index: 20; justify-content: center; align-items: center; flex-direction: column; gap: 10px; }
        .scan-loading-overlay.visible { display: flex; }
        .toggle-switch { position: relative; width: 44px; height: 24px; background: #4a4a6a; border-radius: 12px; cursor: pointer; transition: background 0.2s; flex-shrink: 0; }
        .toggle-switch.active { background: var(--primary); }
        .toggle-switch::after { content: ''; position: absolute; top: 2px; left: 2px; width: 20px; height: 20px; background: white; border-radius: 50%; transition: transform 0.2s; }
        .toggle-switch.active::after { transform: translateX(20px); }
        .setting-row { display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid var(--border); }
        .setting-row-label { font-size: 14px; }
        .danger-zone { margin-top: 30px; border-left: 3px solid var(--danger); background: rgba(255,107,107,0.06); border-radius: 0 12px 12px 0; padding: 4px 0; }
        .danger-zone summary { cursor: pointer; font-size: 14px; color: var(--danger); padding: 12px 14px; font-weight: bold; }
        .danger-zone summary:hover { opacity: 0.8; }

        /* Excel tab redesign */
        .excel-drop-zone { border: 2px dashed var(--border); border-radius: 16px; padding: 35px 20px; text-align: center; cursor: pointer; transition: border-color 0.2s, background 0.2s; margin-bottom: 12px; }
        .excel-drop-zone:hover { border-color: var(--primary); background: rgba(0,212,255,0.04); }
        .excel-drop-zone.drag-over { border-color: var(--primary); background: rgba(0,212,255,0.08); border-style: solid; }
        .excel-drop-zone .drop-icon { font-size: 36px; margin-bottom: 8px; }
        .excel-drop-zone .drop-text { font-size: 15px; color: var(--text-muted); }
        .excel-drop-zone .drop-hint { font-size: 12px; color: var(--text-muted); opacity: 0.6; margin-top: 6px; }
        .btn-text { background: none; border: none; color: var(--primary); font-size: 14px; cursor: pointer; padding: 8px 0; opacity: 0.8; transition: opacity 0.2s; }
        .btn-text:hover { opacity: 1; text-decoration: underline; }
        .excel-actions-row { display: flex; align-items: center; justify-content: space-between; margin-top: 6px; margin-bottom: 10px; flex-wrap: wrap; gap: 8px; }
        .progress-legend { display: flex; align-items: center; gap: 12px; font-size: 12px; color: var(--text-muted); }
        .legend-dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }
        .btn-export { background: none; border: 1px solid var(--border); color: var(--text-muted); font-size: 13px; padding: 6px 14px; border-radius: 8px; cursor: pointer; transition: all 0.2s; }
        .btn-export:hover { border-color: var(--primary); color: var(--primary); }
        .stat-total { font-size: 20px !important; }
        #preview { display: none; width: 100%; height: 100%; object-fit: cover; }

        /* Person cards for Persons tab */
        .person-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 15px; margin-bottom: 10px; cursor: pointer; transition: border-color 0.2s; }
        .person-card:hover { border-color: var(--primary); }
        .person-card.manual-person { background: var(--bg-elevated); border-left: 4px solid #888; opacity: 0.75; }
        .person-card .person-name { font-size: 16px; font-weight: bold; margin-bottom: 4px; }
        .person-card .person-stats { font-size: 12px; color: var(--text-muted); display: flex; gap: 12px; }
        .person-progress { background: #2a2a4a; border-radius: 6px; height: 8px; margin-top: 8px; overflow: hidden; display: flex; }
        .person-progress .pp-green { background: var(--success); height: 100%; }
        .person-progress .pp-blue { background: var(--blue); height: 100%; }
        .person-progress .pp-empty { background: transparent; height: 100%; flex: 1; }
        .person-detail { background: var(--bg-card); border-radius: 12px; padding: 20px; margin-bottom: 15px; }
        .person-detail h2 { margin-bottom: 5px; }
        .person-detail .pd-stats { display: flex; gap: 16px; flex-wrap: wrap; font-size: 13px; color: var(--text-muted); margin-bottom: 12px; }
        .garment-row { display: flex; align-items: center; padding: 10px 12px; background: var(--bg-elevated); border-radius: 8px; margin-bottom: 4px; font-size: 13px; border-left: 4px solid var(--success); }
        .garment-row.not-scanned { border-left-color: var(--border); opacity: 0.6; }
        .garment-row.blue { border-left-color: var(--blue); }
        .garment-row .gr-rfid { font-family: monospace; font-size: 11px; color: var(--primary); flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .garment-row .gr-article { font-size: 12px; color: var(--text-muted); margin-left: 10px; }
        .garment-row .gr-status { margin-left: 10px; font-size: 12px; font-weight: bold; }
        .garment-row .gr-actions { display: flex; gap: 4px; margin-left: 8px; flex-shrink: 0; }
        .garment-row .gr-actions button { background: none; border: none; cursor: pointer; font-size: 14px; padding: 2px 4px; border-radius: 4px; opacity: 0.6; transition: opacity 0.2s; }
        .garment-row .gr-actions button:hover { opacity: 1; }
        .garment-edit-form { display: flex; flex-direction: column; gap: 6px; padding: 10px 12px; background: var(--bg-elevated); border-radius: 8px; margin-bottom: 4px; border-left: 4px solid var(--primary); }
        .garment-edit-form input { padding: 6px 8px; font-size: 13px; border: 1px solid var(--border); border-radius: 6px; background: var(--bg-base); color: var(--text); outline: none; }
        .garment-edit-form input:focus { border-color: var(--primary); }
        .garment-edit-form .edit-actions { display: flex; gap: 6px; justify-content: flex-end; }
        .garment-edit-form .edit-actions button { padding: 5px 12px; font-size: 12px; border-radius: 6px; border: none; cursor: pointer; }
        .garment-edit-form .btn-save { background: var(--success); color: white; }
        .garment-edit-form .btn-cancel { background: var(--bg-base); color: var(--text-muted); border: 1px solid var(--border) !important; }
        .add-rfid-section { background: var(--bg-elevated); border: 2px dashed var(--border); border-radius: 12px; padding: 15px; margin-top: 15px; text-align: center; }
        .add-rfid-section input { width: 100%; padding: 10px; font-size: 16px; font-family: monospace; letter-spacing: 2px; text-align: center; border: 2px solid var(--border); border-radius: 8px; background: var(--bg-base); color: var(--primary); outline: none; margin-bottom: 10px; }
        .add-rfid-section input:focus { border-color: var(--primary); }
    </style>
</head>
<body>
    <!-- Hamburger menu -->
    <div class="hamburger" onclick="toggleSettings()">&#9776;</div>

    <!-- Tab bar -->
    <div class="tabs">
        <div class="tab" data-tab="excel" onclick="showTab('excel')">
            <span class="tab-icon">&#128196;</span>
            <span class="tab-label">Excel</span>
        </div>
        <div class="tab" data-tab="scanner" onclick="showTab('scanner')">
            <span class="tab-icon">&#128247;</span>
            <span class="tab-label">Skener</span>
            <div class="tab-badge" id="scanBadge"></div>
        </div>
        <div class="tab active" data-tab="persons" onclick="showTab('persons')">
            <span class="tab-icon">&#128101;</span>
            <span class="tab-label">Osebe</span>
        </div>
    </div>

    <!-- Settings panel -->
    <div class="settings-overlay" id="settingsOverlay" onclick="closeSettings()"></div>
    <div class="settings-panel" id="settingsPanel">
        <button class="settings-close" onclick="closeSettings()">&times;</button>

        <div class="settings-user-header">
            <div class="settings-avatar" id="settingsAvatar">?</div>
            <div class="settings-user-info">
                <div class="settings-user-email">__USER_EMAIL__</div>
                <div class="settings-user-role">__USER_ROLE__</div>
            </div>
        </div>

        <div class="settings-panel-inner">
            <div class="settings-section">
                <div class="settings-section-title">Navigacija</div>
                <button class="settings-nav-link" onclick="closeSettings();showTab('review')">
                    <span class="settings-nav-icon">&#128203;</span> Pregled skeniranj
                </button>
            </div>

            <div class="settings-section">
                <div class="settings-section-title">Nastavitve</div>
                <div class="setting-row">
                    <span class="setting-row-label">&#128266; Zvok</span>
                    <div class="toggle-switch" id="toggleSound" onclick="toggleSetting('sound')"></div>
                </div>
                <div class="setting-row">
                    <span class="setting-row-label">&#128243; Vibracija</span>
                    <div class="toggle-switch" id="toggleVibration" onclick="toggleSetting('vibration')"></div>
                </div>
                <div class="setting-row">
                    <span class="setting-row-label">&#128225; RFID bralnik</span>
                    <div class="toggle-switch" id="toggleRfid" onclick="toggleSetting('rfid')"></div>
                </div>
                <div style="margin-top:12px;">
                    <label style="display:block;font-size:13px;color:#aaa;margin-bottom:8px;">OCR Model</label>
                    <select class="model-select" id="modelSelect" onchange="selectModel(this.value)">
                        <option value="gpt-4o">GPT-4o - Priporocen</option>
                        <option value="gpt-4o-mini">GPT-4o Mini - Hiter</option>
                        <option value="gpt-4.1">GPT-4.1 - Najnovejsi OpenAI</option>
                        <option value="gpt-4.1-mini">GPT-4.1 Mini - Hiter najnovejsi</option>
                        <option value="google/gemini-3.1-pro-preview">Gemini 3.1 Pro - Google AI</option>
                        <option value="google/gemini-3-pro-preview">Gemini 3 Pro - Google AI</option>
                        <option value="anthropic/claude-sonnet-4.6">Claude Sonnet 4.6 - Anthropic</option>
                        <option value="qwen/qwen2.5-vl-72b-instruct">Qwen 72B - Odprtokodni</option>
                        <option value="qwen/qwen3-vl-8b-instruct">Qwen 8B - Hiter odprtokodni</option>
                    </select>
                </div>
            </div>

            <div class="settings-section">
                <div class="settings-section-title">Podatki</div>
                <div id="archivesList" style="max-height:200px;overflow-y:auto;"></div>
            </div>

            <div class="settings-section">
                <div class="settings-section-title">Račun</div>
                <button class="settings-nav-link" onclick="showChangePassword()">
                    <span class="settings-nav-icon">&#128274;</span> Spremeni geslo
                </button>
                <button class="settings-nav-link" style="color:var(--danger);" onclick="doLogout()">
                    <span class="settings-nav-icon">&#128682;</span> Odjava
                </button>
            </div>

            <div class="settings-section" style="__ADMIN_DISPLAY__">
                <div class="settings-section-title">Administracija</div>
                <button class="settings-nav-link" onclick="showUserManagement()">
                    <span class="settings-nav-icon">&#128119;</span> Upravljanje uporabnikov
                </button>
            </div>

            <div class="settings-footer">
                <div style="font-size:11px;color:var(--text-muted);opacity:0.5;">v8.0.0</div>
            </div>
        </div>
    </div>

    <!-- Change password modal -->
    <div id="changePasswordModal" style="display:none;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.7);z-index:300;justify-content:center;align-items:center;">
        <div style="background:var(--bg-card);border-radius:16px;padding:24px;width:90%;max-width:360px;">
            <h2 style="margin-bottom:16px;">&#128274; Spremeni geslo</h2>
            <input type="password" id="oldPassword" placeholder="Trenutno geslo" style="width:100%;padding:10px;margin-bottom:10px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
            <input type="password" id="newPassword" placeholder="Novo geslo (min 6 znakov)" style="width:100%;padding:10px;margin-bottom:10px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
            <input type="password" id="confirmPassword" placeholder="Potrdi novo geslo" style="width:100%;padding:10px;margin-bottom:16px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
            <div style="display:flex;gap:10px;">
                <button class="btn-secondary" style="flex:1;" onclick="hideChangePassword()">Preklic</button>
                <button class="btn-primary" style="flex:1;" onclick="doChangePassword()">Spremeni</button>
            </div>
        </div>
    </div>

    <!-- User management modal -->
    <div id="userManagementModal" style="display:none;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,0.7);z-index:300;justify-content:center;align-items:flex-start;padding-top:40px;">
        <div style="background:var(--bg-card);border-radius:16px;padding:24px;width:90%;max-width:500px;max-height:80vh;overflow-y:auto;">
            <h2 style="margin-bottom:16px;">&#128119; Uporabniki</h2>
            <div id="userList" style="margin-bottom:16px;"></div>
            <details style="margin-bottom:16px;">
                <summary style="cursor:pointer;color:var(--primary);font-weight:bold;">+ Dodaj uporabnika</summary>
                <div style="margin-top:10px;">
                    <input id="newUserEmail" placeholder="Email" style="width:100%;padding:8px;margin-bottom:8px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
                    <input id="newUserPassword" type="password" placeholder="Geslo" style="width:100%;padding:8px;margin-bottom:8px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
                    <select id="newUserRole" style="width:100%;padding:8px;margin-bottom:8px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);font-size:14px;">
                        <option value="user">Uporabnik</option>
                        <option value="admin">Admin</option>
                    </select>
                    <button class="btn-success" style="width:100%;" onclick="doCreateUser()">Ustvari</button>
                </div>
            </details>
            <button class="btn-secondary" style="width:100%;" onclick="hideUserManagement()">Zapri</button>
        </div>
    </div>

    <!-- Excel tab -->
    <div id="excel-tab" class="tab-content">
        <h1>&#128196; Excel</h1>
        <input type="file" id="excelInput" accept=".xlsx,.xls" style="display:none;">
        <div class="excel-drop-zone" id="excelDropZone" onclick="document.getElementById('excelInput').click()">
            <div class="drop-icon">&#128196;</div>
            <div class="drop-text">Klikni ali povleci .xlsx datoteko</div>
            <div class="drop-hint">Zamenja obstoječe podatke</div>
        </div>
        <div style="text-align:center;margin-bottom:16px;">
            <button class="btn-text" onclick="uploadExcel('append')">&#65291; Dodaj k obstoječim</button>
        </div>
        <div id="excelWarnings" style="display:none;background:var(--bg-elevated);border:2px solid var(--warning);border-radius:12px;padding:15px;margin-bottom:20px;">
            <h3 style="color:var(--warning);margin-bottom:8px;">&#9888; Opozorila</h3>
            <div id="excelWarningsList" style="font-size:13px;color:var(--text-muted);"></div>
        </div>
        <div class="stats-bar" id="excelStats">
            <div><div class="stat-value stat-total" id="statTotal">-</div><div class="stat-label">Skupaj</div></div>
            <div><div class="stat-value green" id="statGreen">-</div><div class="stat-label">Skenirani</div></div>
            <div><div class="stat-value blue" id="statBlue">-</div><div class="stat-label">Ročni</div></div>
            <div><div class="stat-value red" id="statRed">-</div><div class="stat-label">Neznani</div></div>
        </div>
        <div class="progress-container">
            <div class="progress-bar" id="progressBar">
                <div class="progress-green" id="progressGreen" style="width:0%"></div>
                <div class="progress-blue" id="progressBlue" style="width:0%"></div>
                <div class="progress-red" id="progressRed" style="width:0%"></div>
            </div>
            <div class="progress-text" id="progressText" style="font-size:16px;">0%</div>
        </div>
        <div class="excel-actions-row">
            <div class="progress-legend">
                <span><span class="legend-dot" style="background:#92D050;"></span>Skenirani</span>
                <span><span class="legend-dot" style="background:var(--blue);"></span>Ročni</span>
                <span><span class="legend-dot" style="background:#FF6B6B;"></span>Neznani</span>
            </div>
            <button class="btn-export" onclick="window.location.href='/download-excel'">&#128229; Izvozi Excel</button>
        </div>
        <div id="noExcelMsg" class="no-excel-msg">
            <p>&#128196; Naložite Excel datoteko s seznamom artiklov.</p>
            <p style="font-size:12px;margin-top:10px;">Potrebni stolpci: RFID, Oseba, Artikel</p>
        </div>
        <div style="__ADMIN_DISPLAY__">
            <details class="danger-zone">
                <summary>&#9888; Nevarna cona (Admin)</summary>
                <div style="padding:10px 14px;display:flex;flex-wrap:wrap;gap:8px;justify-content:center;">
                    <button class="btn-warning" style="font-size:12px;padding:6px 12px;" onclick="adminAction('clear-unknowns')">Briši neznane</button>
                    <button class="btn-warning" style="font-size:12px;padding:6px 12px;" onclick="adminAction('clear-scan-log')">Briši log</button>
                    <button class="btn-danger" style="font-size:12px;padding:6px 12px;" onclick="adminAction('reset-scans')">Ponastavi skeniranja</button>
                    <button class="btn-danger" style="font-size:12px;padding:6px 12px;" onclick="adminAction('clear-all')">Briši VSE</button>
                </div>
                <div style="text-align:center;margin-top:10px;">
                    <button class="btn-secondary" style="font-size:12px;padding:6px 12px;" onclick="doArchive()">&#128451; Arhiviraj sejo</button>
                </div>
            </details>
        </div>
    </div>

    <!-- Persons tab (default active) -->
    <div id="persons-tab" class="tab-content active">
        <h1>&#128101; Osebe</h1>

        <!-- Person list view -->
        <div id="personListView">
            <div style="margin-bottom:15px;display:flex;gap:8px;align-items:center;">
                <input type="text" id="personSearchInput" class="search-input" placeholder="&#128269; Isci osebo..." style="flex:1;letter-spacing:normal;text-align:left;font-size:15px;font-family:inherit;">
                <button onclick="addNewPerson()" style="width:44px;height:44px;border-radius:10px;border:2px solid var(--primary);background:var(--bg-elevated);color:var(--primary);font-size:22px;font-weight:bold;cursor:pointer;flex-shrink:0;" title="Dodaj osebo">+</button>
            </div>
            <div id="personListContainer" style="max-height:calc(100dvh - 220px);overflow-y:auto;">
                <div class="empty-state" id="personEmptyState">
                    <p>&#128101; Nalozite Excel za prikaz oseb.</p>
                </div>
            </div>
        </div>

        <!-- Person detail view (hidden by default) -->
        <div id="personDetailView" style="display:none;">
            <button class="btn-secondary" style="margin-bottom:15px;font-size:13px;padding:6px 14px;" onclick="backToPersonList()">&#8592; Nazaj</button>
            <div class="person-detail">
                <h2 id="pdPersonName">-</h2>
                <div class="pd-stats">
                    <span>Skupaj: <strong id="pdTotal">0</strong></span>
                    <span>Skenirani: <strong id="pdScanned" style="color:var(--success);">0</strong></span>
                    <span>Rocni: <strong id="pdManual" style="color:var(--blue);">0</strong></span>
                    <span>Preostali: <strong id="pdRemaining">0</strong></span>
                </div>
                <div class="progress-container" style="height:12px;margin-bottom:0;">
                    <div class="progress-bar" id="pdProgressBar">
                        <div class="progress-green" id="pdProgressGreen" style="width:0%"></div>
                        <div class="progress-blue" id="pdProgressBlue" style="width:0%"></div>
                    </div>
                    <div class="progress-text" id="pdProgressText" style="font-size:11px;line-height:12px;">0%</div>
                </div>
            </div>

            <div class="section-title">Nepreiskani artikli</div>
            <div id="pdUnscannedList"></div>

            <div class="section-title">Skenirani artikli</div>
            <div id="pdScannedList"></div>

            <div class="section-title">Rocno dodani artikli</div>
            <div id="pdManualList"></div>

            <div class="add-rfid-section">
                <div style="font-weight:bold;margin-bottom:10px;color:var(--primary);">&#10133; Dodaj RFID rocno</div>
                <input type="text" id="addRfidInput" placeholder="RFID koda" maxlength="24">
                <div style="display:flex;gap:8px;margin-bottom:8px;">
                    <input type="text" id="addRfidArticle" placeholder="Artikel" style="flex:1;padding:8px;font-size:13px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);outline:none;">
                    <input type="text" id="addRfidSize" placeholder="Vel." style="width:60px;padding:8px;font-size:13px;border:2px solid var(--border);border-radius:8px;background:var(--bg-base);color:var(--text);outline:none;">
                </div>
                <button class="btn-primary" style="width:100%;padding:10px;font-size:14px;" onclick="addRfidToPerson()">Dodaj</button>
            </div>
        </div>
    </div>

    <!-- Scanner tab -->
    <div id="scanner-tab" class="tab-content">
        <div class="scan-status-bar">
            <div class="scan-status-total">Skenirano: <span id="scanCountBig">0</span></div>
            <div class="scan-status-counts">
                <span><span class="sc-dot" style="background:#92D050;"></span><span id="scanCountGreen">0</span></span>
                <span><span class="sc-dot" style="background:var(--blue);"></span><span id="scanCountBlue">0</span></span>
                <span><span class="sc-dot" style="background:#FF6B6B;"></span><span id="scanCountRed">0</span></span>
            </div>
        </div>

        <div class="camera-container">
            <video id="video" autoplay playsinline muted></video>
            <canvas id="canvas"></canvas>
            <img id="preview" alt="preview">
            <div class="scan-guide">
                <div class="scan-guide-border"></div>
                <div class="scan-corner tl"></div>
                <div class="scan-corner tr"></div>
                <div class="scan-corner bl"></div>
                <div class="scan-corner br"></div>
            </div>
            <div class="scan-loading-overlay" id="scanLoadingOverlay">
                <div class="spinner"></div>
                <div style="color:white;font-size:14px;">Analiziram...</div>
            </div>
        </div>
        <div class="scan-hint">Poravnajte nalepko znotraj okvirja</div>

        <div class="controls">
            <div class="ctrl-btn">
                <button class="btn-side btn-torch" id="torchBtn" onclick="toggleTorch()" style="display:none;">&#128294;</button>
            </div>
            <button class="btn-capture" id="captureBtn" onclick="captureAndScan()">SKENIRAJ</button>
            <input type="file" id="fileInput" accept="image/*">
            <div class="ctrl-btn">
                <button class="btn-side btn-secondary" onclick="document.getElementById('fileInput').click()">&#128194;</button>
                <span class="ctrl-label">Datoteka</span>
            </div>
            <div class="ctrl-btn">
                <button class="btn-side ctrl-btn-batch" onclick="openBatchMode()" title="Paketno skeniranje">&#128248;+</button>
                <span class="ctrl-label">Paketno</span>
            </div>
        </div>

        <!-- RFID Reader panel -->
        <div id="rfidReaderPanel" class="rfid-panel">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;">
                <span style="font-weight:bold;color:var(--primary);">&#128225; RFID Bralnik</span>
                <span id="rfidReaderStatus" style="font-size:12px;color:var(--text-muted);">Pripravljen</span>
            </div>
            <input type="text" id="rfidReaderInput" class="search-input" placeholder="Skeniraj RFID..." style="width:100%;margin-bottom:8px;" autofocus>
            <div style="font-size:11px;color:var(--text-muted);text-align:center;">Fokusirajte polje in skenirajte z bralnikom</div>
        </div>

        <!-- Scan result -->
        <div id="scanResult" style="display:none;"></div>

        <!-- Scan history -->
        <div class="scan-history" id="scanHistorySection">
            <div class="scan-history-header">
                <h3>&#128339; Zadnja skeniranja</h3>
                <span class="sh-count" id="scanHistoryCount"></span>
            </div>
            <div class="scan-history-list" id="scanHistory">
                <div class="empty-state" style="padding:20px;"><p>Še ni skeniranj.</p></div>
            </div>
        </div>

        <!-- Batch scanning section -->
        <div id="batchSection" style="display:none;">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:15px;">
                <h3 style="color:var(--primary);margin:0;">&#128248; Paketno skeniranje</h3>
                <button class="btn-secondary" style="font-size:12px;padding:6px 12px;" onclick="closeBatchMode()">&#10005; Nazaj</button>
            </div>

            <!-- Upload area -->
            <div id="batchUploadArea" style="border:2px dashed var(--border);border-radius:12px;padding:30px;text-align:center;cursor:pointer;margin-bottom:15px;transition:border-color 0.2s;" onclick="document.getElementById('batchFileInput').click()">
                <div style="font-size:36px;margin-bottom:8px;">&#128247;</div>
                <div style="font-size:14px;color:var(--text-muted);">Tapni za izbiro slik ali povleci sem</div>
                <div style="font-size:12px;color:var(--text-muted);margin-top:4px;">JPEG, PNG, WebP &bull; Max 10MB/slika</div>
                <input type="file" id="batchFileInput" accept="image/*" multiple style="display:none;">
            </div>

            <!-- Progress -->
            <div id="batchProgress" style="display:none;margin-bottom:15px;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
                    <span style="font-size:13px;font-weight:bold;" id="batchProgressLabel">Nalagam...</span>
                    <span style="font-size:12px;color:var(--text-muted);" id="batchProgressCount">0 / 0</span>
                </div>
                <div style="background:var(--bg-card);border-radius:6px;height:8px;overflow:hidden;">
                    <div id="batchProgressBar" style="height:100%;background:var(--primary);width:0%;transition:width 0.3s;border-radius:6px;"></div>
                </div>
                <div id="batchLiveFeed" style="margin-top:10px;max-height:150px;overflow-y:auto;font-size:12px;"></div>
            </div>

            <!-- Results -->
            <div id="batchResults" style="display:none;">
                <div id="batchStatsBar" style="display:flex;gap:8px;margin-bottom:15px;flex-wrap:wrap;"></div>
                <div id="batchResultsList"></div>
            </div>
        </div>
    </div>

    <!-- Review tab -->
    <div id="review-tab" class="tab-content">
        <h1>&#128203; Pregled</h1>
        <div id="reviewContent">
            <div class="section-title">&#9989; Skenirani (<span id="reviewGreenCount">0</span>)</div>
            <div id="reviewGreen"></div>
            <div class="section-title" style="color:var(--blue);">&#128310; Rocno dodani (<span id="reviewBlueCount">0</span>)</div>
            <div id="reviewBlue"></div>
            <div class="section-title" style="color:var(--danger);">&#10060; Neznani (<span id="reviewRedCount">0</span>)</div>
            <div id="reviewRed"></div>
            <div id="reviewPagination" style="text-align:center;margin-top:15px;"></div>
        </div>
    </div>

    <!-- Scan overlay -->
    <div class="scan-overlay" id="scanOverlay">
        <div class="scan-overlay-card" id="scanOverlayCard">
            <div id="scanOverlayContent"></div>
            <div class="scan-overlay-progress">
                <div class="scan-overlay-progress-bar" id="scanOverlayProgress" style="width:0%;background:var(--primary);"></div>
            </div>
        </div>
    </div>

    <!-- Offline banner -->
    <div class="offline-banner" id="offlineBanner">&#9888; Brez povezave</div>

    <!-- Toast container -->
    <div class="toast-container" id="toastContainer"></div>

    <script>
    // ===== State =====
    let currentModel = localStorage.getItem('ocrModel') || 'gpt-4o';
    let settings = {
        sound: localStorage.getItem('sound') !== 'false',
        vibration: localStorage.getItem('vibration') !== 'false',
        rfid: localStorage.getItem('rfid') === 'true',
    };
    let scanning = false;
    let torchOn = false;
    let videoStream = null;
    let currentTab = 'persons';
    let reviewPage = 1;
    let lastScanId = null;
    let personsList = [];
    let currentPersonName = null;
    let rfidBuffer = '';
    let rfidTimer = null;

    // ===== Utility: fetch wrapper =====
    async function apiFetch(url, options = {}) {
        try {
            const res = await fetch(url, options);
            if (res.status === 401) {
                window.location.href = '/login';
                return null;
            }
            return await res.json();
        } catch (e) {
            console.error('API error:', e);
            return null;
        }
    }

    // ===== Logout =====
    async function doLogout() {
        await fetch('/logout', { method: 'POST' });
        window.location.href = '/login';
    }

    // ===== Toast =====
    function showToast(message, type = 'success', duration = 3000) {
        const container = document.getElementById('toastContainer');
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.textContent = message;
        if (type === 'error') toast.style.background = 'var(--danger)';
        else if (type === 'info') toast.style.background = 'var(--primary)';
        else if (type === 'warning') toast.style.background = 'var(--warning)';
        container.appendChild(toast);
        setTimeout(() => {
            toast.classList.add('removing');
            setTimeout(() => toast.remove(), 300);
        }, duration);
    }

    // ===== Create element helper =====
    function createEl(tag, attrs = {}, text = '') {
        const el = document.createElement(tag);
        Object.entries(attrs).forEach(([k, v]) => {
            if (k === 'className') el.className = v;
            else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
            else if (k === 'onclick') el.onclick = v;
            else if (k === 'innerHTML') el.innerHTML = v;
            else el.setAttribute(k, v);
        });
        if (text) el.textContent = text;
        return el;
    }

    // ===== Haptics =====
    function doVibrate(pattern) {
        if (settings.vibration && navigator.vibrate) navigator.vibrate(pattern);
    }
    function playSound(type) {
        if (!settings.sound) return;
        try {
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.connect(gain);
            gain.connect(ctx.destination);
            gain.gain.value = 0.3;
            if (type === 'success') { osc.frequency.value = 880; osc.type = 'sine'; }
            else if (type === 'error') { osc.frequency.value = 220; osc.type = 'square'; }
            else { osc.frequency.value = 660; osc.type = 'sine'; }
            osc.start();
            osc.stop(ctx.currentTime + 0.15);
        } catch (e) {}
    }

    // ===== Settings =====
    function initSettings() {
        document.getElementById('toggleSound').classList.toggle('active', settings.sound);
        document.getElementById('toggleVibration').classList.toggle('active', settings.vibration);
        document.getElementById('toggleRfid').classList.toggle('active', settings.rfid);
        // Set model selection
        document.getElementById('modelSelect').value = currentModel;
        // RFID panel visibility
        document.getElementById('rfidReaderPanel').classList.toggle('visible', settings.rfid);
    }
    function toggleSetting(key) {
        settings[key] = !settings[key];
        localStorage.setItem(key, settings[key]);
        document.getElementById('toggle' + key.charAt(0).toUpperCase() + key.slice(1)).classList.toggle('active', settings[key]);
        if (key === 'rfid') {
            document.getElementById('rfidReaderPanel').classList.toggle('visible', settings.rfid);
        }
    }
    function selectModel(model) {
        currentModel = model;
        localStorage.setItem('ocrModel', model);
        document.getElementById('modelSelect').value = model;
    }
    function toggleSettings() {
        document.getElementById('settingsPanel').classList.add('open');
        document.getElementById('settingsOverlay').style.display = 'block';
        document.querySelector('.hamburger').classList.add('active');
        loadArchives();
    }
    function closeSettings() {
        document.getElementById('settingsPanel').classList.remove('open');
        document.getElementById('settingsOverlay').style.display = 'none';
        document.querySelector('.hamburger').classList.remove('active');
    }

    async function loadArchives() {
        var container = document.getElementById('archivesList');
        container.innerHTML = '<div style="text-align:center;opacity:0.5;font-size:12px;">Nalagam...</div>';
        var data = await apiFetch('/archives');
        if (!data || !data.archives || data.archives.length === 0) {
            container.innerHTML = '<div style="text-align:center;opacity:0.5;font-size:12px;">Ni shranjenih arhivov</div>';
            return;
        }
        container.innerHTML = '';
        data.archives.forEach(function(a) {
            var sizeKB = Math.round(a.size / 1024);
            var row = createEl('div', {}, '');
            row.style.cssText = 'display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-bottom:1px solid var(--border);font-size:12px;';
            row.innerHTML = '<div><div style="font-weight:bold;">' + a.created + '</div><div style="opacity:0.6;">' + sizeKB + ' KB</div></div>' +
                '<a href="/archives/' + encodeURIComponent(a.filename) + '" style="color:var(--primary);text-decoration:none;font-size:12px;">&#11015; Prenesi</a>';
            container.appendChild(row);
        });
    }

    // ===== Show tab =====
    function showTab(tab) {
        currentTab = tab;
        document.querySelectorAll('.tab').forEach(t => t.classList.toggle('active', t.dataset.tab === tab));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
        const tabEl = document.getElementById(tab + '-tab');
        if (tabEl) tabEl.classList.add('active');

        if (tab === 'scanner') {
            startCamera();
        } else {
            stopCamera();
        }
        if (tab === 'review') loadReview();
        if (tab === 'persons') loadPersons();
        if (tab === 'excel') refreshStats();
    }

    // ===== Camera =====
    async function startCamera() {
        if (videoStream) return;
        const video = document.getElementById('video');
        const preview = document.getElementById('preview');
        try {
            const constraints = { video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } } };
            videoStream = await navigator.mediaDevices.getUserMedia(constraints);
            video.srcObject = videoStream;
            video.style.display = 'block';
            preview.style.display = 'none';

            // Check torch capability
            const track = videoStream.getVideoTracks()[0];
            if (track) {
                const caps = track.getCapabilities ? track.getCapabilities() : {};
                if (caps.torch) {
                    document.getElementById('torchBtn').style.display = '';
                }
            }
        } catch (e) {
            console.error('Camera error:', e);
        }
    }
    function stopCamera() {
        if (videoStream) {
            videoStream.getTracks().forEach(t => t.stop());
            videoStream = null;
            torchOn = false;
            document.getElementById('torchBtn').style.display = 'none';
        }
    }
    async function toggleTorch() {
        if (!videoStream) return;
        const track = videoStream.getVideoTracks()[0];
        if (!track) return;
        torchOn = !torchOn;
        try {
            await track.applyConstraints({ advanced: [{ torch: torchOn }] });
            document.getElementById('torchBtn').style.background = torchOn ? '#ff6b6b' : '#ffa502';
        } catch (e) {}
    }

    // ===== Capture and scan =====
    async function captureAndScan() {
        if (scanning) return;
        scanning = true;
        const btn = document.getElementById('captureBtn');
        btn.disabled = true;
        btn.textContent = '...';

        const video = document.getElementById('video');
        const canvas = document.getElementById('canvas');
        const preview = document.getElementById('preview');

        canvas.width = video.videoWidth || 1280;
        canvas.height = video.videoHeight || 720;
        canvas.getContext('2d').drawImage(video, 0, 0);

        // Show preview
        const dataUrl = canvas.toDataURL('image/jpeg', 0.92);
        preview.src = dataUrl;
        preview.style.display = 'block';
        video.style.display = 'none';

        // Show loading overlay
        document.getElementById('scanLoadingOverlay').classList.add('visible');

        canvas.toBlob(async (blob) => {
            await processImage(blob);
            scanning = false;
            btn.disabled = false;
            btn.textContent = 'SKENIRAJ';
            document.getElementById('scanLoadingOverlay').classList.remove('visible');

            // Return to video after delay
            setTimeout(() => {
                preview.style.display = 'none';
                video.style.display = 'block';
            }, 2000);
        }, 'image/jpeg', 0.92);
    }

    // ===== Process image =====
    async function processImage(blob) {
        const formData = new FormData();
        formData.append('file', blob, 'scan.jpg');

        showScanOverlay('analyzing');

        try {
            const res = await fetch('/scan?model=' + encodeURIComponent(currentModel) + '&verify_model=auto', { method: 'POST', body: formData });
            if (res.status === 401) { window.location.href = '/login'; return; }
            const ocrData = await res.json();

            if (ocrData.blurry) {
                showScanOverlay('noread');
                doVibrate([100, 50, 100]);
                playSound('error');
                setTimeout(hideScanOverlay, 2500);
                return;
            }

            const ext = ocrData.extracted || {};
            const data = {
                rfid: ext.serijska_rfid || '',
                sifra_artikla: ext.sifra_artikla || '',
                koda_artikla: ext.koda_artikla || '',
                velikost: ext.velikost || '',
                rfid_suffix: ext.rfid_zadnjih6 || '',
                confidence: ocrData.confidence || 0,
                method: ocrData.method || '',
                person: ext.stranka_lokacija || '',
            };

            if (!data.rfid && !data.sifra_artikla) {
                showScanOverlay('noread');
                doVibrate([100, 50, 100]);
                playSound('error');
                setTimeout(hideScanOverlay, 2500);
                return;
            }

            // Search for match
            const searchData = {
                query: data.rfid || '',
                sifra_artikla: data.sifra_artikla || '',
                koda_artikla: data.koda_artikla || '',
                velikost: data.velikost || '',
                rfid_suffix: data.rfid_suffix || '',
            };
            const searchRes = await apiFetch('/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(searchData),
            });

            if (!searchRes) {
                showScanOverlay('error');
                setTimeout(hideScanOverlay, 2500);
                return;
            }

            if (searchRes.no_excel) {
                // No Excel loaded - add as unknown
                const addRes = await apiFetch('/add-unknown', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ rfid_code: data.rfid || 'MANUAL', article_num: data.sifra_artikla || '', article: data.koda_artikla || '', size: data.velikost || '', person: '' }),
                });
                showScanOverlay('added_unknown');
                doVibrate([200]);
                playSound('info');
                setTimeout(hideScanOverlay, 2500);
                loadScanHistory();
                updateScanCounter();
                return;
            }

            const matches = searchRes.matches || [];
            if (matches.length === 0) {
                showScanOverlay('nomatch', data);
                doVibrate([100, 50, 100]);
                playSound('error');
                return;
            }

            const best = matches[0];
            if (best.auto_confirmable && !best.is_scanned) {
                showAutoResult(best, data);
            } else if (best.is_scanned) {
                showScanOverlay('already_scanned', { ...data, match: best });
                doVibrate([100, 50, 100, 50, 100]);
                playSound('error');
                setTimeout(hideScanOverlay, 3000);
            } else if (best.rfid_mismatch) {
                showScanOverlay('mismatch', { ...data, match: best, matches: matches });
                doVibrate([300]);
                playSound('error');
            } else {
                showScanOverlay('manual_confirm', { ...data, matches: matches });
                doVibrate([200]);
                playSound('info');
            }
        } catch (e) {
            console.error('Scan error:', e);
            showScanOverlay('error');
            setTimeout(hideScanOverlay, 2500);
        }
    }

    // ===== Auto result - confirm automatically =====
    async function showAutoResult(match, ocrData) {
        showScanOverlay('confirming', { match });

        const confirmRes = await apiFetch('/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ garment_id: match.id, ocr_rfid: ocrData.rfid || '' }),
        });

        if (confirmRes && confirmRes.success) {
            lastScanId = match.id;
            showScanOverlay('success', { match, confirmRes });
            doVibrate([100]);
            playSound('success');
            loadScanHistory();
            updateScanCounter();
            setTimeout(hideScanOverlay, 2500);
        } else if (confirmRes && confirmRes.already_scanned) {
            showScanOverlay('already_scanned', { match });
            doVibrate([100, 50, 100, 50, 100]);
            playSound('error');
            setTimeout(hideScanOverlay, 3000);
        } else {
            showScanOverlay('error');
            playSound('error');
            setTimeout(hideScanOverlay, 2500);
        }
    }

    // ===== Scan overlay =====
    function showScanOverlay(state, data = {}) {
        const overlay = document.getElementById('scanOverlay');
        const card = document.getElementById('scanOverlayCard');
        const content = document.getElementById('scanOverlayContent');
        const progress = document.getElementById('scanOverlayProgress');
        overlay.classList.add('visible');

        let html = '';
        switch (state) {
            case 'analyzing':
                html = '<div style="font-size:40px;">&#128269;</div><div style="margin-top:12px;font-size:16px;">Analiziram nalepko...</div>';
                card.style.background = 'var(--bg-card)';
                progress.style.width = '30%';
                progress.style.background = 'var(--primary)';
                break;
            case 'confirming':
                html = '<div style="font-size:40px;">&#9989;</div><div style="margin-top:12px;font-size:16px;">Potrjujem...</div>';
                if (data.match) html += '<div style="margin-top:8px;font-size:13px;opacity:0.7;">' + (data.match.person || '') + '</div>';
                card.style.background = 'var(--bg-card)';
                progress.style.width = '70%';
                progress.style.background = 'var(--success)';
                break;
            case 'success':
                html = '<div style="font-size:48px;">&#9989;</div><div style="margin-top:12px;font-size:18px;font-weight:bold;color:var(--success);">Potrjeno!</div>';
                if (data.confirmRes) html += '<div style="margin-top:8px;font-size:14px;">' + (data.confirmRes.db_person || '') + '</div>';
                if (data.confirmRes) html += '<div style="font-size:12px;opacity:0.6;margin-top:4px;">' + (data.confirmRes.db_article_num || '') + ' ' + (data.confirmRes.db_article || '') + '</div>';
                html += '<button class="btn-undo" onclick="doUndo()">&#8617; Razveljavi</button>';
                card.style.background = '#1a3a1a';
                progress.style.width = '100%';
                progress.style.background = 'var(--success)';
                break;
            case 'noread':
                html = '<div style="font-size:48px;">&#128566;</div><div style="margin-top:12px;font-size:16px;">Nalepke ni mogoce prebrati</div><div style="font-size:13px;opacity:0.7;margin-top:8px;">Poskusite znova z boljso osvetlitvijo</div>';
                card.style.background = 'var(--bg-card)';
                progress.style.width = '100%';
                progress.style.background = 'var(--danger)';
                break;
            case 'nomatch':
                lastNomatchData = data;
                html = '<div style="font-size:48px;">&#10060;</div><div style="margin-top:12px;font-size:18px;font-weight:bold;color:var(--danger);">Ni zadetkov v bazi</div>';
                if (data.person) html += '<div style="margin-top:10px;font-size:16px;font-weight:bold;">&#128100; ' + data.person + '</div>';
                html += '<div style="margin-top:8px;font-size:12px;opacity:0.8;">';
                if (data.rfid) html += '<div>RFID: <span style="font-family:monospace;color:var(--primary);">' + data.rfid + '</span></div>';
                if (data.sifra_artikla) html += '<div>Artikel: <strong>' + data.sifra_artikla + '</strong></div>';
                if (data.velikost) html += '<div>Vel: <strong>' + data.velikost + '</strong></div>';
                html += '</div>';
                html += '<div style="margin-top:14px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap;">';
                if (data.person) html += '<button class="btn-primary" style="font-size:13px;padding:8px 16px;" onclick="addToPersonFromScan()">&#10133; Dodaj pod ' + data.person + '</button>';
                html += '<button class="btn-danger" style="font-size:13px;padding:8px 16px;" onclick="addAsUnknown(\\'' + ((data.rfid || '').replace(/'/g, "\\'")) + '\\',\\'' + ((data.sifra_artikla || '').replace(/'/g, "\\'")) + '\\',\\'' + ((data.koda_artikla || '').replace(/'/g, "\\'")) + '\\',\\'' + ((data.velikost || '').replace(/'/g, "\\'")) + '\\')">Dodaj kot neznan</button>';
                html += '<button class="btn-secondary" style="font-size:13px;padding:8px 16px;" onclick="hideScanOverlay()">Preklic</button>';
                html += '</div>';
                card.style.background = '#3a1a1a';
                progress.style.width = '100%';
                progress.style.background = 'var(--danger)';
                break;
            case 'already_scanned':
                html = '<div style="font-size:48px;">&#9888;</div><div style="margin-top:12px;font-size:16px;color:var(--warning);">Ze skeniran!</div>';
                if (data.match) html += '<div style="margin-top:8px;font-size:14px;">' + (data.match.person || '') + '</div>';
                card.style.background = '#3a3a1a';
                progress.style.width = '100%';
                progress.style.background = 'var(--warning)';
                break;
            case 'mismatch':
                html = '<div style="font-size:48px;">&#9888;</div><div style="margin-top:12px;font-size:16px;color:var(--warning);">RFID neskladje</div>';
                if (data.match) {
                    html += '<div style="margin-top:8px;font-size:13px;">OCR: <span style="font-family:monospace;color:var(--primary);">...' + (data.match.ocr_suffix || '') + '</span></div>';
                    html += '<div style="font-size:13px;">DB: <span style="font-family:monospace;color:var(--warning);">...' + (data.match.db_suffix || '') + '</span></div>';
                    html += '<div style="font-size:14px;margin-top:8px;">' + (data.match.person || '') + ' - ' + (data.match.article_num || '') + '</div>';
                }
                html += '<div style="margin-top:12px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap;">';
                if (data.match) html += '<button class="btn-success" style="font-size:13px;padding:8px 16px;" onclick="confirmManual(' + data.match.id + ',\\'' + ((data.rfid || '').replace(/'/g, "\\'")) + '\\')">Potrdi vseeno</button>';
                html += '<button class="btn-secondary" style="font-size:13px;padding:8px 16px;" onclick="hideScanOverlay()">Preklic</button>';
                html += '</div>';
                card.style.background = '#3a3a1a';
                progress.style.width = '100%';
                progress.style.background = 'var(--warning)';
                break;
            case 'manual_confirm':
                html = '<div style="font-size:40px;">&#128270;</div><div style="margin-top:12px;font-size:16px;">Izberite pravilen artikel</div>';
                if (data.matches) {
                    data.matches.slice(0, 5).forEach(function(m) {
                        const scannedClass = m.is_scanned ? ' already-green' : '';
                        html += '<div class="match-card' + scannedClass + '" style="margin-top:10px;text-align:left;">';
                        html += '<div class="match-header"><span class="match-rfid">' + (m.rfid_code || '-') + '</span>';
                        if (m.is_scanned) html += '<span class="badge badge-green">Skeniran</span>';
                        html += '</div>';
                        html += '<div class="match-info"><span>Oseba: <strong>' + (m.person || '-') + '</strong></span><span>Artikel: <strong>' + (m.article_num || '-') + '</strong></span></div>';
                        if (!m.is_scanned) html += '<button class="btn-success" style="font-size:12px;padding:6px 12px;" onclick="confirmManual(' + m.id + ',\\'' + ((data.rfid || data.query || '').replace(/'/g, "\\'")) + '\\')">Potrdi</button>';
                        html += '</div>';
                    });
                }
                html += '<div style="margin-top:12px;"><button class="btn-secondary" style="font-size:13px;padding:8px 16px;" onclick="hideScanOverlay()">Preklic</button></div>';
                card.style.background = 'var(--bg-card)';
                progress.style.width = '100%';
                progress.style.background = 'var(--primary)';
                break;
            case 'added_unknown':
                html = '<div style="font-size:48px;">&#128308;</div><div style="margin-top:12px;font-size:16px;">Dodan kot neznan</div>';
                card.style.background = '#3a1a1a';
                progress.style.width = '100%';
                progress.style.background = 'var(--danger)';
                break;
            case 'error':
                html = '<div style="font-size:48px;">&#9888;</div><div style="margin-top:12px;font-size:16px;color:var(--danger);">Napaka</div><div style="font-size:13px;opacity:0.7;margin-top:8px;">Poskusite znova</div>';
                card.style.background = 'var(--bg-card)';
                progress.style.width = '100%';
                progress.style.background = 'var(--danger)';
                break;
        }
        content.innerHTML = html;
    }
    function hideScanOverlay() {
        document.getElementById('scanOverlay').classList.remove('visible');
    }

    // ===== Add as unknown =====
    var lastNomatchData = null;

    async function addToPersonFromScan() {
        if (!lastNomatchData || !lastNomatchData.person) return;
        var pName = lastNomatchData.person.trim();
        var res = await apiFetch('/persons/' + encodeURIComponent(pName) + '/add-rfid', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                rfid_code: lastNomatchData.rfid || 'MANUAL',
                article_num: lastNomatchData.sifra_artikla || '',
                article: lastNomatchData.koda_artikla || '',
                size: lastNomatchData.velikost || '',
            }),
        });
        if (res && res.success) {
            showToast('Dodano pod ' + pName + ' (rocno)', 'success');
            doVibrate([100]);
            playSound('success');
            loadScanHistory();
            updateScanCounter();
            hideScanOverlay();
        } else {
            showToast(res && res.error ? res.error : 'Napaka pri dodajanju', 'error');
        }
    }

    async function addAsUnknown(rfid, sifra, koda, vel) {
        const res = await apiFetch('/add-unknown', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rfid_code: rfid || 'MANUAL', article_num: sifra || '', article: koda || '', size: vel || '', person: '' }),
        });
        if (res && res.success) {
            showScanOverlay('added_unknown');
            doVibrate([200]);
            playSound('info');
            loadScanHistory();
            updateScanCounter();
            setTimeout(hideScanOverlay, 2500);
        } else {
            showToast('Napaka pri dodajanju', 'error');
            hideScanOverlay();
        }
    }

    // ===== Scan counter =====
    async function updateScanCounter() {
        const data = await apiFetch('/stats');
        if (!data || !data.loaded) return;
        const total = data.green + data.red + data.blue;
        document.getElementById('scanCountBig').textContent = total;
        document.getElementById('scanCountGreen').textContent = data.green;
        document.getElementById('scanCountBlue').textContent = data.blue;
        document.getElementById('scanCountRed').textContent = data.red;
    }

    // ===== Undo =====
    async function doUndo() {
        if (!lastScanId) return;
        const res = await apiFetch('/undo', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ garment_id: lastScanId }),
        });
        if (res && res.success) {
            showToast('Razveljavljeno', 'info');
            hideScanOverlay();
            loadScanHistory();
            updateScanCounter();
            lastScanId = null;
        } else {
            showToast('Napaka pri razveljavitvi', 'error');
        }
    }

    // ===== Scan history =====
    async function loadScanHistory() {
        const data = await apiFetch('/scan-history');
        if (!data) return;
        const container = document.getElementById('scanHistory');
        const countEl = document.getElementById('scanHistoryCount');
        if (!data.history || data.history.length === 0) {
            container.textContent = '';
            var empty = createEl('div', { className: 'empty-state' });
            empty.style.padding = '20px';
            var emptyP = createEl('p');
            emptyP.textContent = 'Še ni skeniranj.';
            empty.appendChild(emptyP);
            container.appendChild(empty);
            if (countEl) countEl.textContent = '';
            return;
        }
        if (countEl) countEl.textContent = data.history.length + ' zapisov';
        container.textContent = '';
        var actionClasses = { confirmed: 'hi-confirmed', added_unknown: 'hi-unknown', undo: 'hi-undo', added_manual: 'hi-manual' };
        var icons = { confirmed: '\\u2705', added_unknown: '\\uD83D\\uDD34', undo: '\\u21A9', added_manual: '\\uD83D\\uDD36' };
        data.history.forEach(function(h) {
            var icon = icons[h.action] || '\\uD83D\\uDCC4';
            var cls = actionClasses[h.action] || '';
            var item = createEl('div', { className: 'history-item ' + cls });
            var iconSpan = createEl('span', { className: 'hi-icon' });
            iconSpan.textContent = icon;
            var rfidSpan = createEl('span', { className: 'hi-rfid' });
            rfidSpan.textContent = h.rfid_code || '-';
            var personSpan = createEl('span', { className: 'hi-person' });
            personSpan.textContent = h.person || '';
            var timeSpan = createEl('span', { className: 'hi-time' });
            timeSpan.textContent = h.time_ago || '';
            item.appendChild(iconSpan);
            item.appendChild(rfidSpan);
            item.appendChild(personSpan);
            item.appendChild(timeSpan);
            container.appendChild(item);
        });
    }

    // ===== Confirm manual (from overlay or person detail) =====
    async function confirmManual(garmentId, ocrRfid) {
        const res = await apiFetch('/confirm', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ garment_id: garmentId, ocr_rfid: ocrRfid || '' }),
        });
        if (res && res.success) {
            lastScanId = garmentId;
            showToast('Potrjeno: ' + (res.db_person || '') + ' - ' + (res.db_article_num || ''), 'success');
            hideScanOverlay();
            doVibrate([100]);
            playSound('success');
            loadScanHistory();
            updateScanCounter();
            // Refresh person detail if viewing
            if (currentPersonName) loadPersonGarments(currentPersonName);
        } else if (res && res.already_scanned) {
            showToast('Artikel je ze skeniran', 'warning');
            hideScanOverlay();
        } else {
            showToast('Napaka pri potrjevanju', 'error');
        }
    }

    // ===== Excel upload =====
    document.getElementById('excelInput').addEventListener('change', function(e) {
        if (e.target.files.length > 0) uploadExcelFile(e.target.files[0], 'replace');
        e.target.value = '';
    });

    // Drag & drop for Excel drop zone
    (function() {
        var dropZone = document.getElementById('excelDropZone');
        ['dragenter', 'dragover'].forEach(function(evt) {
            dropZone.addEventListener(evt, function(e) {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.add('drag-over');
            });
        });
        ['dragleave', 'drop'].forEach(function(evt) {
            dropZone.addEventListener(evt, function(e) {
                e.preventDefault();
                e.stopPropagation();
                dropZone.classList.remove('drag-over');
            });
        });
        dropZone.addEventListener('drop', function(e) {
            var files = e.dataTransfer.files;
            if (files.length > 0) uploadExcelFile(files[0], 'replace');
        });
    })();

    function uploadExcel(mode) {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.xlsx,.xls';
        input.onchange = function(e) {
            if (e.target.files.length > 0) uploadExcelFile(e.target.files[0], mode);
        };
        input.click();
    }

    async function uploadExcelFile(file, mode) {
        const formData = new FormData();
        formData.append('file', file);
        showToast('Nalagam Excel...', 'info', 5000);

        try {
            const res = await fetch('/upload-excel?mode=' + mode, { method: 'POST', body: formData });
            if (res.status === 401) { window.location.href = '/login'; return; }
            const data = await res.json();
            if (data.success) {
                var sheetsInfo = data.sheets_processed && data.sheets_processed.length > 1 ? ' iz ' + data.sheets_processed.length + ' listov' : '';
                showToast('Nalozeno: ' + data.total_rows + ' vrstic' + sheetsInfo + ' (' + data.mode + ')', 'success', 4000);
                refreshStats();
                loadPersons();
                // Show warnings if any
                if (data.warnings && data.warnings.length > 0) {
                    const warningsEl = document.getElementById('excelWarnings');
                    const listEl = document.getElementById('excelWarningsList');
                    listEl.innerHTML = data.warnings.map(function(w) { return '<div style="margin-bottom:4px;">&#9888; ' + w + '</div>'; }).join('');
                    warningsEl.style.display = 'block';
                } else {
                    document.getElementById('excelWarnings').style.display = 'none';
                }
            } else {
                showToast(data.error || 'Napaka', 'error', 5000);
            }
        } catch (e) {
            showToast('Napaka pri nalaganju', 'error');
        }
    }

    // ===== Stats =====
    async function refreshStats() {
        const data = await apiFetch('/stats');
        if (!data) return;
        document.getElementById('statTotal').textContent = data.total || '-';
        document.getElementById('statGreen').textContent = data.green || '0';
        document.getElementById('statBlue').textContent = data.blue || '0';
        document.getElementById('statRed').textContent = data.red || '0';

        if (data.loaded) {
            document.getElementById('noExcelMsg').style.display = 'none';
            const total = data.total || 1;
            const greenPct = (data.green / total * 100).toFixed(1);
            const bluePct = (data.blue / total * 100).toFixed(1);
            const redPct = (data.red / total * 100).toFixed(1);
            const donePct = ((data.green + data.blue) / total * 100).toFixed(1);
            document.getElementById('progressGreen').style.width = greenPct + '%';
            document.getElementById('progressBlue').style.width = bluePct + '%';
            document.getElementById('progressRed').style.width = redPct + '%';
            document.getElementById('progressText').textContent = donePct + '% (' + (data.green + data.blue) + '/' + total + ')';
        } else {
            document.getElementById('noExcelMsg').style.display = 'block';
            document.getElementById('progressGreen').style.width = '0%';
            document.getElementById('progressBlue').style.width = '0%';
            document.getElementById('progressRed').style.width = '0%';
            document.getElementById('progressText').textContent = '0%';
        }
    }

    // ===== Admin actions =====
    async function adminAction(action) {
        const messages = {
            'clear-unknowns': 'Brisem neznane artikle?',
            'clear-scan-log': 'Brisem dnevnik skeniranj?',
            'reset-scans': 'Ponastavim vsa skeniranja? Vsi artikli bodo ponovno nepreiskani.',
            'clear-all': 'POZOR: Brisem VSE podatke? Ta akcija je nepovratna!',
        };
        if (!confirm(messages[action] || 'Ste prepricani?')) return;
        const res = await apiFetch('/' + action, { method: 'POST' });
        if (res && res.success) {
            showToast('Uspesno: ' + (res.message || action), 'success');
            refreshStats();
            loadScanHistory();
            updateScanCounter();
            loadPersons();
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }
    async function doArchive() {
        if (!confirm('Arhiviram trenutno sejo?')) return;
        const res = await apiFetch('/archive-session');
        if (res && res.success) {
            showToast('Seja arhivirana', 'success');
            refreshStats();
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }

    // ===== Persons tab =====
    let personSearchTimeout = null;

    async function loadPersons(query) {
        const q = query !== undefined ? query : (document.getElementById('personSearchInput')?.value || '');
        const data = await apiFetch('/persons?q=' + encodeURIComponent(q));
        if (!data) return;
        personsList = data.persons || [];
        renderPersonList();
    }

    function onPersonSearch() {
        clearTimeout(personSearchTimeout);
        personSearchTimeout = setTimeout(function() {
            loadPersons(document.getElementById('personSearchInput').value);
        }, 300);
    }

    function renderPersonList() {
        const container = document.getElementById('personListContainer');

        while (container.firstChild) container.removeChild(container.firstChild);

        if (personsList.length === 0) {
            var empty = createEl('div', { className: 'empty-state' });
            var emptyP = createEl('p', {}, 'Ni rezultatov.');
            empty.appendChild(emptyP);
            container.appendChild(empty);
            return;
        }

        personsList.forEach(function(p) {
            var isManualOnly = (p.total > 0 && p.total === p.manual);
            const card = createEl('div', { className: 'person-card' + (isManualOnly ? ' manual-person' : '') });
            card.onclick = function() { showPersonDetail(p.name); };

            const greenPct = p.total > 0 ? (p.scanned / p.total * 100) : 0;
            const bluePct = p.total > 0 ? (p.manual / p.total * 100) : 0;

            let statusText = p.done + '/' + p.total;
            if (p.pct >= 100) statusText += ' &#9989;';

            card.innerHTML = '<div class="person-name">' + p.name + '</div>' +
                '<div class="person-stats"><span>Skupaj: ' + p.total + '</span><span>Opravljeno: ' + statusText + ' (' + p.pct + '%)</span></div>' +
                '<div class="person-progress"><div class="pp-green" style="width:' + greenPct + '%"></div><div class="pp-blue" style="width:' + bluePct + '%"></div><div class="pp-empty"></div></div>';
            container.appendChild(card);
        });
    }

    function addNewPerson() {
        var name = prompt('Vnesite ime osebe:');
        if (!name || !name.trim()) return;
        showPersonDetail(name.trim());
    }
    window.addNewPerson = addNewPerson;

    async function showPersonDetail(name) {
        currentPersonName = name;
        document.getElementById('personListView').style.display = 'none';
        document.getElementById('personDetailView').style.display = 'block';
        document.getElementById('pdPersonName').textContent = name;
        await loadPersonGarments(name);
    }

    function backToPersonList() {
        currentPersonName = null;
        document.getElementById('personDetailView').style.display = 'none';
        document.getElementById('personListView').style.display = 'block';
        loadPersons();
    }

    async function loadPersonGarments(name) {
        const data = await apiFetch('/persons/' + encodeURIComponent(name) + '/garments');
        if (!data) return;

        document.getElementById('pdTotal').textContent = data.total;
        document.getElementById('pdScanned').textContent = data.scanned;
        document.getElementById('pdManual').textContent = data.manual;
        document.getElementById('pdRemaining').textContent = data.unscanned;

        const total = data.total || 1;
        const greenPct = (data.scanned / total * 100).toFixed(1);
        const bluePct = (data.manual / total * 100).toFixed(1);
        document.getElementById('pdProgressGreen').style.width = greenPct + '%';
        document.getElementById('pdProgressBlue').style.width = bluePct + '%';
        document.getElementById('pdProgressText').textContent = data.pct + '%';

        // Render garment lists
        const unscannedList = document.getElementById('pdUnscannedList');
        const scannedList = document.getElementById('pdScannedList');
        const manualList = document.getElementById('pdManualList');
        unscannedList.innerHTML = '';
        scannedList.innerHTML = '';
        manualList.innerHTML = '';

        (data.garments || []).forEach(function(g) {
            const row = createEl('div', { className: 'garment-row', id: 'garment-row-' + g.id });
            row.dataset.rfid = g.rfid_code || '';
            row.dataset.articleNum = g.article_num || '';
            row.dataset.size = g.size || '';
            if (g.status === 'unscanned') {
                row.classList.add('not-scanned');
                row.innerHTML = '<span class="gr-rfid">...' + (g.rfid_last6 || '') + '</span>' +
                    '<span class="gr-article">' + (g.article_num || '') + ' ' + (g.size || '') + '</span>' +
                    '<span class="gr-status" style="color:var(--text-muted);">&#9744;</span>';
                row.style.cursor = 'pointer';
                row.onclick = function() { confirmPersonGarment(g); };
                unscannedList.appendChild(row);
            } else if (g.status === 'scanned') {
                var scannedActions = '<span class="gr-actions">' +
                    '<button title="Uredi" onclick="event.stopPropagation();editPersonGarment(' + g.id + ',this)">&#9998;</button>' +
                    '<button title="Razveljavi" onclick="event.stopPropagation();deletePersonGarment(' + g.id + ',\\'scanned\\')">&#8634;</button>' +
                    '</span>';
                if (g.mismatch) {
                    row.style.borderLeft = '3px solid var(--warning)';
                    row.innerHTML = '<span class="gr-rfid">...' + (g.rfid_last6 || '') + '</span>' +
                        '<span class="gr-article">' + (g.article_num || '') + ' ' + (g.size || '') + '</span>' +
                        '<span class="gr-status" style="color:var(--warning);">&#9888;</span>' + scannedActions;
                } else {
                    row.innerHTML = '<span class="gr-rfid">...' + (g.rfid_last6 || '') + '</span>' +
                        '<span class="gr-article">' + (g.article_num || '') + ' ' + (g.size || '') + '</span>' +
                        '<span class="gr-status" style="color:var(--success);">&#9989;</span>' + scannedActions;
                }
                scannedList.appendChild(row);
            } else if (g.status === 'manual') {
                var manualActions = '<span class="gr-actions">' +
                    '<button title="Uredi" onclick="event.stopPropagation();editPersonGarment(' + g.id + ',this)">&#9998;</button>' +
                    '<button title="Izbrisi" onclick="event.stopPropagation();deletePersonGarment(' + g.id + ',\\'manual\\')">&#128465;</button>' +
                    '</span>';
                row.classList.add('blue');
                row.innerHTML = '<span class="gr-rfid">...' + (g.rfid_last6 || '') + '</span>' +
                    '<span class="gr-article">' + (g.article_num || '') + ' ' + (g.size || '') + '</span>' +
                    '<span class="gr-status" style="color:var(--blue);">&#128310;</span>' + manualActions;
                manualList.appendChild(row);
            }
        });

        if (unscannedList.children.length === 0) unscannedList.innerHTML = '<div style="padding:10px;opacity:0.5;font-size:13px;">Ni nepreiskanih artiklov</div>';
        if (scannedList.children.length === 0) scannedList.innerHTML = '<div style="padding:10px;opacity:0.5;font-size:13px;">Ni skeniranih artiklov</div>';
        if (manualList.children.length === 0) manualList.innerHTML = '<div style="padding:10px;opacity:0.5;font-size:13px;">Ni rocno dodanih artiklov</div>';
    }

    function confirmPersonGarment(garment) {
        if (!confirm('Potrdi skeniranje artikla ' + (garment.rfid_last6 || garment.rfid_code) + '?')) return;
        confirmManual(garment.id, '');
    }

    async function addRfidToPerson() {
        if (!currentPersonName) return;
        const rfidInput = document.getElementById('addRfidInput');
        const articleInput = document.getElementById('addRfidArticle');
        const sizeInput = document.getElementById('addRfidSize');
        const rfid = rfidInput.value.trim();
        if (!rfid) { showToast('Vnesite RFID kodo', 'warning'); return; }

        const res = await apiFetch('/persons/' + encodeURIComponent(currentPersonName) + '/add-rfid', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                rfid_code: rfid,
                article_num: articleInput.value.trim(),
                article: '',
                size: sizeInput.value.trim(),
            }),
        });
        if (res && res.success) {
            showToast('RFID dodan: ' + rfid, 'success');
            rfidInput.value = '';
            articleInput.value = '';
            sizeInput.value = '';
            doVibrate([100]);
            playSound('success');
            loadPersonGarments(currentPersonName);
            updateScanCounter();
        } else {
            showToast(res?.error || 'Napaka pri dodajanju', 'error');
        }
    }

    async function deletePersonGarment(garmentId, status) {
        var msg = (status === 'scanned')
            ? 'Razveljavi skeniranje? Artikel se vrne med nepreiskane.'
            : 'Ali res zelite popolnoma izbrisati ta artikel?';
        if (!confirm(msg)) return;
        var res = await apiFetch('/persons/garment/' + garmentId, { method: 'DELETE' });
        if (res && res.success) {
            var toast = (res.action === 'reverted') ? 'Skeniranje razveljavljeno' : 'Artikel izbrisan';
            showToast(toast, 'success');
            if (currentPersonName) loadPersonGarments(currentPersonName);
            updateScanCounter();
        } else {
            showToast((res && res.error) || 'Napaka pri brisanju', 'error');
        }
    }
    window.deletePersonGarment = deletePersonGarment;

    function editPersonGarment(garmentId, btn) {
        var row = document.getElementById('garment-row-' + garmentId);
        if (!row) return;
        var rfid = row.dataset.rfid || '';
        var articleNum = row.dataset.articleNum || '';
        var size = row.dataset.size || '';
        var form = createEl('div', { className: 'garment-edit-form', id: 'garment-edit-' + garmentId });
        var rfidInput = createEl('input', { type: 'text', value: rfid, placeholder: 'RFID koda' });
        rfidInput.style.fontFamily = 'monospace';
        var artInput = createEl('input', { type: 'text', value: articleNum, placeholder: 'Artikel' });
        var sizeInput = createEl('input', { type: 'text', value: size, placeholder: 'Velikost' });
        var actions = createEl('div', { className: 'edit-actions' });
        var saveBtn = createEl('button', { className: 'btn-save', textContent: 'Shrani' });
        var cancelBtn = createEl('button', { className: 'btn-cancel', textContent: 'Preklici' });
        saveBtn.onclick = function() { savePersonGarment(garmentId, rfidInput.value, artInput.value, sizeInput.value); };
        cancelBtn.onclick = function() { if (currentPersonName) loadPersonGarments(currentPersonName); };
        actions.appendChild(saveBtn);
        actions.appendChild(cancelBtn);
        form.appendChild(rfidInput);
        form.appendChild(artInput);
        form.appendChild(sizeInput);
        form.appendChild(actions);
        row.parentNode.replaceChild(form, row);
        rfidInput.focus();
    }
    window.editPersonGarment = editPersonGarment;

    async function savePersonGarment(garmentId, rfid, articleNum, size) {
        var res = await apiFetch('/persons/garment/' + garmentId, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rfid_code: rfid.trim(), article_num: articleNum.trim(), size: size.trim() }),
        });
        if (res && res.success) {
            showToast('Artikel posodobljen', 'success');
            if (currentPersonName) loadPersonGarments(currentPersonName);
        } else {
            showToast((res && res.error) || 'Napaka pri urejanju', 'error');
        }
    }

    // ===== Review tab =====
    async function loadReview(page) {
        reviewPage = page || 1;
        const data = await apiFetch('/review?page=' + reviewPage + '&per_page=50');
        if (!data) return;

        document.getElementById('reviewGreenCount').textContent = data.green_total || 0;
        document.getElementById('reviewBlueCount').textContent = data.blue_total || 0;
        document.getElementById('reviewRedCount').textContent = data.red_total || 0;

        const greenContainer = document.getElementById('reviewGreen');
        const blueContainer = document.getElementById('reviewBlue');
        const redContainer = document.getElementById('reviewRed');
        greenContainer.innerHTML = '';
        blueContainer.innerHTML = '';
        redContainer.innerHTML = '';

        (data.green || []).forEach(function(g) {
            const item = createEl('div', { className: 'review-item green' });
            let html = '<span class="ri-rfid">' + (g.rfid_code || '-') + '</span><span class="ri-name">' + (g.person || '-') + '</span>';
            if (g.mismatch) html += '<span class="badge badge-fuzzy" title="OCR: ' + (g.ocr_rfid || '') + '">&#8800;</span>';
            item.innerHTML = html;
            greenContainer.appendChild(item);
        });
        (data.blue || []).forEach(function(g) {
            const item = createEl('div', { className: 'review-item blue' });
            item.innerHTML = '<span class="ri-rfid">' + (g.rfid_code || '-') + '</span><span class="ri-name">' + (g.person || '-') + '</span><span class="badge badge-blue">Rocni</span>';
            blueContainer.appendChild(item);
        });
        (data.red || []).forEach(function(g) {
            const item = createEl('div', { className: 'review-item red' });
            item.innerHTML = '<span class="ri-rfid">' + (g.rfid_code || '-') + '</span><span class="ri-name">' + (g.person || '-') + '</span>';
            redContainer.appendChild(item);
        });

        // Pagination
        const pagination = document.getElementById('reviewPagination');
        const maxPage = Math.max(1, Math.ceil(Math.max(data.green_total, data.red_total, data.blue_total) / 50));
        if (maxPage > 1) {
            let pHtml = '';
            if (reviewPage > 1) pHtml += '<button class="btn-secondary" style="font-size:12px;padding:4px 10px;margin:2px;" onclick="loadReview(' + (reviewPage - 1) + ')">&#8592;</button>';
            pHtml += '<span style="margin:0 10px;font-size:13px;">' + reviewPage + ' / ' + maxPage + '</span>';
            if (reviewPage < maxPage) pHtml += '<button class="btn-secondary" style="font-size:12px;padding:4px 10px;margin:2px;" onclick="loadReview(' + (reviewPage + 1) + ')">&#8594;</button>';
            pagination.innerHTML = pHtml;
        } else {
            pagination.innerHTML = '';
        }
    }

    // ===== RFID Reader =====
    function initRfidReader() {
        const input = document.getElementById('rfidReaderInput');
        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                const rfid = input.value.trim().toUpperCase();
                if (rfid.length >= 6) {
                    processRfidScan(rfid);
                    input.value = '';
                }
            }
        });
        // Also handle rapid input from USB readers
        input.addEventListener('input', function(e) {
            clearTimeout(rfidTimer);
            rfidTimer = setTimeout(function() {
                const val = input.value.trim().toUpperCase();
                if (val.length >= 10) {
                    processRfidScan(val);
                    input.value = '';
                }
            }, 150);
        });
    }

    async function processRfidScan(rfid) {
        document.getElementById('rfidReaderStatus').textContent = 'Iscem...';
        document.getElementById('rfidReaderStatus').style.color = 'var(--primary)';

        const searchRes = await apiFetch('/search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query: rfid, sifra_artikla: '', koda_artikla: '', velikost: '', rfid_suffix: '' }),
        });

        if (!searchRes || !searchRes.matches || searchRes.matches.length === 0) {
            document.getElementById('rfidReaderStatus').textContent = 'Ni zadetka';
            document.getElementById('rfidReaderStatus').style.color = 'var(--danger)';
            doVibrate([100, 50, 100]);
            playSound('error');
            // Show result area
            showRfidResult(null, rfid);
            return;
        }

        const best = searchRes.matches[0];
        if (best.auto_confirmable && !best.is_scanned) {
            // Auto-confirm
            const confirmRes = await apiFetch('/confirm', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ garment_id: best.id, ocr_rfid: rfid }),
            });
            if (confirmRes && confirmRes.success) {
                lastScanId = best.id;
                document.getElementById('rfidReaderStatus').textContent = 'Potrjeno!';
                document.getElementById('rfidReaderStatus').style.color = 'var(--success)';
                doVibrate([100]);
                playSound('success');
                loadScanHistory();
                updateScanCounter();
                showRfidResult(confirmRes, rfid);
                if (currentPersonName) loadPersonGarments(currentPersonName);
            } else {
                document.getElementById('rfidReaderStatus').textContent = confirmRes?.error || 'Napaka';
                document.getElementById('rfidReaderStatus').style.color = 'var(--danger)';
            }
        } else if (best.is_scanned) {
            document.getElementById('rfidReaderStatus').textContent = 'Ze skeniran!';
            document.getElementById('rfidReaderStatus').style.color = 'var(--warning)';
            doVibrate([100, 50, 100, 50, 100]);
            playSound('error');
        } else {
            // Manual confirmation needed
            document.getElementById('rfidReaderStatus').textContent = 'Rocna potrditev';
            document.getElementById('rfidReaderStatus').style.color = 'var(--warning)';
            doVibrate([200]);
            playSound('info');
            showScanOverlay('manual_confirm', { rfid: rfid, matches: searchRes.matches });
        }

        setTimeout(function() {
            document.getElementById('rfidReaderStatus').textContent = 'Pripravljen';
            document.getElementById('rfidReaderStatus').style.color = 'var(--text-muted)';
        }, 3000);
    }

    function showRfidResult(confirmRes, rfid) {
        const resultEl = document.getElementById('scanResult');
        if (confirmRes && confirmRes.success) {
            resultEl.style.display = 'block';
            resultEl.innerHTML = '<div class="match-card" style="border-color:var(--success);"><div class="match-header"><span class="match-rfid">' + rfid + '</span><span class="badge badge-green">Potrjeno</span></div>' +
                '<div class="match-info"><span>Oseba: <strong>' + (confirmRes.db_person || '-') + '</strong></span><span>Artikel: <strong>' + (confirmRes.db_article_num || '-') + '</strong></span></div>' +
                '<button class="btn-undo" onclick="doUndo()">&#8617; Razveljavi</button></div>';
        } else {
            resultEl.style.display = 'block';
            resultEl.innerHTML = '<div class="match-card" style="border-color:var(--danger);"><div class="match-header"><span class="match-rfid">' + rfid + '</span><span class="badge badge-row">Ni zadetka</span></div>' +
                '<button class="btn-danger" style="font-size:12px;padding:6px 12px;margin-top:8px;" onclick="addAsUnknown(\\'' + rfid.replace(/'/g, "\\'") + '\\',\\'\\',\\'\\',\\'\\')">Dodaj kot neznan</button></div>';
        }
        setTimeout(function() { resultEl.style.display = 'none'; }, 8000);
    }

    // ===== File input handler =====
    document.getElementById('fileInput').addEventListener('change', function(e) {
        if (e.target.files.length > 0) {
            const file = e.target.files[0];
            processImage(file);
            e.target.value = '';
        }
    });

    // ===== BATCH SCANNING =====
    var batchState = { id: null, total: 0, processed: 0, uploading: false, processing: false };

    function openBatchMode() {
        document.querySelector('.camera-container').style.display = 'none';
        document.querySelector('.scan-hint').style.display = 'none';
        document.querySelector('.controls').style.display = 'none';
        document.getElementById('scanResult').style.display = 'none';
        var hist = document.getElementById('scanHistorySection');
        if (hist) hist.style.display = 'none';
        var rfidPanel = document.getElementById('rfidReaderPanel');
        if (rfidPanel) rfidPanel.classList.remove('visible');
        document.getElementById('batchSection').style.display = 'block';
        document.getElementById('batchUploadArea').style.display = 'block';
        document.getElementById('batchProgress').style.display = 'none';
        document.getElementById('batchResults').style.display = 'none';
        document.getElementById('batchLiveFeed').textContent = '';
        batchState = { id: null, total: 0, processed: 0, uploading: false, processing: false };
    }

    function closeBatchMode() {
        document.getElementById('batchSection').style.display = 'none';
        document.querySelector('.camera-container').style.display = '';
        document.querySelector('.scan-hint').style.display = '';
        document.querySelector('.controls').style.display = '';
        var hist = document.getElementById('scanHistorySection');
        if (hist) hist.style.display = '';
    }

    (function() {
        document.addEventListener('DOMContentLoaded', function() {
            var area = document.getElementById('batchUploadArea');
            if (!area) return;
            area.addEventListener('dragover', function(e) { e.preventDefault(); area.classList.add('batch-upload-drag'); });
            area.addEventListener('dragleave', function() { area.classList.remove('batch-upload-drag'); });
            area.addEventListener('drop', function(e) {
                e.preventDefault();
                area.classList.remove('batch-upload-drag');
                if (e.dataTransfer.files.length > 0) startBatchUpload(e.dataTransfer.files);
            });
            document.getElementById('batchFileInput').addEventListener('change', function(e) {
                if (e.target.files.length > 0) startBatchUpload(e.target.files);
                e.target.value = '';
            });
        });
    })();

    async function startBatchUpload(files) {
        if (batchState.uploading) return;
        var imageFiles = Array.from(files).filter(function(f) { return f.type.startsWith('image/'); });
        if (imageFiles.length === 0) { showToast('Ni slik za nalaganje', 'warning'); return; }

        batchState.uploading = true;
        batchState.total = imageFiles.length;
        batchState.processed = 0;

        document.getElementById('batchUploadArea').style.display = 'none';
        document.getElementById('batchProgress').style.display = 'block';
        document.getElementById('batchProgressLabel').textContent = 'Nalagam slike...';
        document.getElementById('batchProgressCount').textContent = '0 / ' + imageFiles.length;
        document.getElementById('batchProgressBar').style.width = '0%';
        document.getElementById('batchProgressBar').style.background = 'var(--primary)';

        var model = document.getElementById('modelSelect').value || 'gpt-4o';
        var chunkSize = 3;
        var uploaded = 0;

        for (var i = 0; i < imageFiles.length; i += chunkSize) {
            var chunk = imageFiles.slice(i, i + chunkSize);
            var formData = new FormData();
            chunk.forEach(function(f) { formData.append('files', f); });
            formData.append('model', model);
            formData.append('total_expected', imageFiles.length.toString());
            if (batchState.id) formData.append('batch_id', batchState.id.toString());

            try {
                var res = await apiFetch('/batch/upload', { method: 'POST', body: formData });
                if (res && res.batch_id) {
                    batchState.id = res.batch_id;
                    uploaded = res.total_so_far || (uploaded + chunk.length);
                    var uploadPct = Math.round((uploaded / imageFiles.length) * 30);
                    document.getElementById('batchProgressBar').style.width = uploadPct + '%';
                    document.getElementById('batchProgressCount').textContent = uploaded + ' / ' + imageFiles.length;
                }
            } catch (err) {
                showToast('Napaka pri nalaganju', 'error');
                batchState.uploading = false;
                return;
            }
        }

        batchState.uploading = false;
        batchState.processing = true;
        document.getElementById('batchProgressLabel').textContent = 'Obdelujem slike z AI...';
        document.getElementById('batchProgressBar').style.width = '30%';

        if (batchState.id) {
            try {
                var statusRes = await apiFetch('/batch/' + batchState.id + '/status');
                if (statusRes && statusRes.status === 'uploading') {
                    var fd2 = new FormData();
                    fd2.append('batch_id', batchState.id.toString());
                    fd2.append('model', model);
                    await apiFetch('/batch/start', { method: 'POST', body: fd2 });
                }
            } catch (e) {}
        }
    }

    function onBatchProgress(data) {
        if (!batchState.id || data.batch_id != batchState.id) return;
        batchState.processed++;
        var pct = 30 + Math.round((batchState.processed / batchState.total) * 70);
        document.getElementById('batchProgressBar').style.width = Math.min(pct, 99) + '%';
        document.getElementById('batchProgressCount').textContent = batchState.processed + ' / ' + batchState.total;
        document.getElementById('batchProgressLabel').textContent = 'Obdelujem... (' + batchState.processed + '/' + batchState.total + ')';

        var feed = document.getElementById('batchLiveFeed');
        var div = document.createElement('div');
        div.className = 'batch-feed-item';
        var dotColor = '#888';
        var mc = data.match_confidence || '';
        var labelText = data.filename || '';
        if (mc === 'auto_confirmed') { dotColor = 'var(--success)'; labelText += ' - Potrjeno'; }
        else if (mc === 'added_to_person') { dotColor = '#ffa502'; labelText += ' - Dodano k osebi ' + (data.person_name || ''); }
        else if (mc === 'added_unknown') { dotColor = 'var(--danger)'; labelText += ' - Dodano kot neznano'; }
        else if (mc === 'review_needed') { dotColor = '#ffa502'; labelText += ' - Za pregled'; }
        else if (mc === 'already_scanned') { dotColor = 'var(--text-muted)'; labelText += ' - Ze skenirano'; }
        else if (mc === 'error') { dotColor = 'var(--danger)'; labelText += ' - Napaka'; }
        var dot = document.createElement('span');
        dot.className = 'batch-feed-dot';
        dot.style.background = dotColor;
        var span = document.createElement('span');
        span.textContent = labelText;
        div.appendChild(dot);
        div.appendChild(span);
        feed.insertBefore(div, feed.firstChild);
    }

    function onBatchComplete(data) {
        if (!batchState.id || data.batch_id != batchState.id) return;
        batchState.processing = false;
        document.getElementById('batchProgressBar').style.width = '100%';
        document.getElementById('batchProgressBar').style.background = 'var(--success)';
        document.getElementById('batchProgressLabel').textContent = 'Koncano!';
        updateScanCounter();
        loadScanHistory();
        setTimeout(function() { loadBatchResults(batchState.id); }, 500);
    }

    async function loadBatchResults(batchId) {
        var data = await apiFetch('/batch/' + batchId + '/results');
        if (!data) return;

        document.getElementById('batchProgress').style.display = 'none';
        document.getElementById('batchResults').style.display = 'block';

        var job = data.job || {};
        var statsEl = document.getElementById('batchStatsBar');
        statsEl.textContent = '';

        function addStat(text, bgColor, fgColor) {
            var s = document.createElement('span');
            s.className = 'batch-stat';
            s.style.background = bgColor;
            s.style.color = fgColor;
            s.textContent = text;
            statsEl.appendChild(s);
        }
        if (job.confirmed > 0) addStat('Potrjenih: ' + job.confirmed, 'rgba(0,200,83,0.2)', 'var(--success)');
        if (job.review_needed > 0) addStat('Za pregled: ' + job.review_needed, 'rgba(255,165,2,0.2)', '#ffa502');
        if (job.errors > 0) addStat('Napak: ' + job.errors, 'rgba(255,71,87,0.2)', 'var(--danger)');

        var addedPerson = 0, addedUnknown = 0;
        function countItems(items) {
            items.forEach(function(it) {
                if (it.match_confidence === 'added_to_person') addedPerson++;
                if (it.match_confidence === 'added_unknown') addedUnknown++;
            });
        }
        var byPerson = data.by_person || {};
        Object.keys(byPerson).forEach(function(k) { countItems(byPerson[k]); });
        countItems(data.no_person || []);
        if (addedPerson > 0) addStat('Dodanih k osebi: ' + addedPerson, 'rgba(255,165,2,0.2)', '#ffa502');
        if (addedUnknown > 0) addStat('Neznanih: ' + addedUnknown, 'rgba(255,71,87,0.2)', 'var(--danger)');

        var listEl = document.getElementById('batchResultsList');
        listEl.textContent = '';

        var persons = Object.keys(byPerson).sort();
        persons.forEach(function(person) {
            var items = byPerson[person];
            var groupDiv = document.createElement('div');
            groupDiv.className = 'batch-person-group';

            var confirmed = items.filter(function(it) { return it.match_confidence === 'auto_confirmed' || it.match_confidence === 'manually_confirmed'; }).length;

            var header = document.createElement('div');
            header.className = 'batch-person-header';
            var nameSpan = document.createElement('span');
            nameSpan.textContent = person;
            var countSpan = document.createElement('span');
            countSpan.style.cssText = 'font-size:12px;color:var(--text-muted);';
            countSpan.textContent = confirmed + '/' + items.length;
            header.appendChild(nameSpan);
            header.appendChild(countSpan);
            groupDiv.appendChild(header);

            items.forEach(function(it) {
                var row = document.createElement('div');
                row.className = 'batch-item-row';
                row.id = 'batch-item-' + it.item_id;
                renderBatchItemDOM(row, it);
                groupDiv.appendChild(row);
            });

            listEl.appendChild(groupDiv);
        });

        if (data.no_person && data.no_person.length > 0) {
            var noGroup = document.createElement('div');
            noGroup.className = 'batch-person-group';
            var noHeader = document.createElement('div');
            noHeader.className = 'batch-person-header';
            var noName = document.createElement('span');
            noName.style.color = 'var(--danger)';
            noName.textContent = 'Brez osebe';
            var noCount = document.createElement('span');
            noCount.style.cssText = 'font-size:12px;color:var(--text-muted);';
            noCount.textContent = '' + data.no_person.length;
            noHeader.appendChild(noName);
            noHeader.appendChild(noCount);
            noGroup.appendChild(noHeader);

            data.no_person.forEach(function(it) {
                var row = document.createElement('div');
                row.className = 'batch-item-row';
                row.id = 'batch-item-' + it.item_id;
                renderBatchItemDOM(row, it);
                noGroup.appendChild(row);
            });
            listEl.appendChild(noGroup);
        }
    }

    function renderBatchItemDOM(row, it) {
        row.textContent = '';
        var mc = it.match_confidence || '';
        var info = document.createElement('div');
        info.style.flex = '1';
        var mainLine = document.createElement('div');
        mainLine.textContent = it.garment_article_num || it.filename || '';
        if (it.garment_size) mainLine.textContent += ' (' + it.garment_size + ')';
        info.appendChild(mainLine);

        if (it.garment_rfid) {
            var rfidLine = document.createElement('div');
            rfidLine.style.cssText = 'font-size:11px;color:var(--text-muted);';
            rfidLine.textContent = '...' + it.garment_rfid.slice(-6);
            info.appendChild(rfidLine);
        }

        var actions = document.createElement('div');
        actions.style.cssText = 'display:flex;align-items:center;gap:4px;';

        var badge = document.createElement('span');
        if (mc === 'auto_confirmed' || mc === 'manually_confirmed') {
            badge.className = 'badge badge-green';
            badge.textContent = 'Potrjeno';
        } else if (mc === 'added_to_person') {
            badge.className = 'badge';
            badge.style.cssText = 'background:rgba(255,165,2,0.2);color:#ffa502;';
            badge.textContent = 'Dodano k osebi';
        } else if (mc === 'added_unknown') {
            badge.className = 'badge badge-red';
            badge.textContent = 'Dodano neznano';
        } else if (mc === 'already_scanned') {
            badge.className = 'badge';
            badge.style.cssText = 'background:rgba(150,150,150,0.2);color:#999;';
            badge.textContent = 'Ze skenirano';
        } else if (mc === 'review_needed') {
            badge.className = 'badge badge-yellow';
            badge.textContent = 'Za pregled';
            if (it.garment_id) {
                var btn = document.createElement('button');
                btn.className = 'btn-success';
                btn.style.cssText = 'font-size:11px;padding:3px 8px;margin-left:4px;';
                btn.textContent = 'Potrdi';
                btn.setAttribute('data-itemid', it.item_id);
                btn.setAttribute('data-garmentid', it.garment_id);
                btn.addEventListener('click', function() {
                    batchConfirm(parseInt(this.getAttribute('data-itemid')), parseInt(this.getAttribute('data-garmentid')));
                });
                actions.appendChild(btn);
            }
        } else if (mc === 'error' || mc === 'rejected') {
            badge.className = 'badge badge-red';
            badge.textContent = mc === 'error' ? 'Napaka' : 'Zavrnjeno';
        } else if (mc === 'no_match') {
            badge.className = 'badge badge-red';
            badge.textContent = 'Ni ujemanja';
        }
        actions.insertBefore(badge, actions.firstChild);

        row.appendChild(info);
        row.appendChild(actions);
    }

    async function batchConfirm(itemId, garmentId) {
        var res = await apiFetch('/batch/confirm-item', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ item_id: itemId, garment_id: garmentId, action: 'confirm' }),
        });
        if (res && res.success) {
            showToast('Potrjeno', 'success');
            var row = document.getElementById('batch-item-' + itemId);
            if (row) renderBatchItemDOM(row, {
                match_confidence: 'manually_confirmed',
                garment_article_num: res.db_article_num || '',
                garment_size: res.db_size || '',
                garment_rfid: res.db_rfid || '',
                item_id: itemId, garment_id: garmentId
            });
            updateScanCounter();
        } else {
            showToast((res && res.error) || 'Napaka pri potrditvi', 'error');
        }
    }

    // ===== SSE (Server-Sent Events) =====
    function initSSE() {
        let retryDelay = 1000;
        function connect() {
            const es = new EventSource('/events/stream');
            es.onopen = function() {
                retryDelay = 1000;
                document.getElementById('offlineBanner').classList.remove('visible');
            };
            es.onmessage = function(e) {
                try {
                    const data = JSON.parse(e.data);
                    if (data.type === 'scan_confirmed' || data.type === 'unknown_added' || data.type === 'manual_added') {
                        updateScanCounter();
                        loadScanHistory();
                        if (currentTab === 'review') loadReview(reviewPage);
                        if (currentTab === 'persons' && currentPersonName) loadPersonGarments(currentPersonName);
                        if (currentTab === 'persons' && !currentPersonName) loadPersons();
                        // Show badge on scanner tab if not active
                        if (currentTab !== 'scanner') {
                            document.getElementById('scanBadge').style.display = 'block';
                        }
                    } else if (data.type === 'excel_uploaded') {
                        refreshStats();
                        loadPersons();
                    } else if (data.type === 'scan_undone') {
                        updateScanCounter();
                        loadScanHistory();
                        if (currentTab === 'review') loadReview(reviewPage);
                        if (currentTab === 'persons' && currentPersonName) loadPersonGarments(currentPersonName);
                    } else if (data.type === 'garment_deleted' || data.type === 'garment_edited') {
                        updateScanCounter();
                        if (currentTab === 'persons' && currentPersonName) loadPersonGarments(currentPersonName);
                        if (currentTab === 'persons' && !currentPersonName) loadPersons();
                        if (currentTab === 'review') loadReview(reviewPage);
                    } else if (data.type === 'batch_progress') {
                        onBatchProgress(data);
                    } else if (data.type === 'batch_complete') {
                        onBatchComplete(data);
                    }
                } catch (err) {}
            };
            es.onerror = function() {
                es.close();
                document.getElementById('offlineBanner').classList.add('visible');
                setTimeout(connect, retryDelay);
                retryDelay = Math.min(retryDelay * 2, 30000);
            };
        }
        connect();
    }

    // ===== Change password =====
    function showChangePassword() {
        closeSettings();
        document.getElementById('changePasswordModal').style.display = 'flex';
    }
    function hideChangePassword() {
        document.getElementById('changePasswordModal').style.display = 'none';
        document.getElementById('oldPassword').value = '';
        document.getElementById('newPassword').value = '';
        document.getElementById('confirmPassword').value = '';
    }
    async function doChangePassword() {
        const oldPw = document.getElementById('oldPassword').value;
        const newPw = document.getElementById('newPassword').value;
        const confirmPw = document.getElementById('confirmPassword').value;
        if (!oldPw || !newPw) { showToast('Izpolnite vsa polja', 'warning'); return; }
        if (newPw.length < 6) { showToast('Geslo mora imeti vsaj 6 znakov', 'warning'); return; }
        if (newPw !== confirmPw) { showToast('Gesli se ne ujemata', 'warning'); return; }

        const res = await apiFetch('/change-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ old_password: oldPw, new_password: newPw }),
        });
        if (res && res.success) {
            showToast('Geslo spremenjeno', 'success');
            hideChangePassword();
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }

    // ===== User management =====
    function showUserManagement() {
        closeSettings();
        document.getElementById('userManagementModal').style.display = 'flex';
        loadUsers();
    }
    function hideUserManagement() {
        document.getElementById('userManagementModal').style.display = 'none';
    }
    async function loadUsers() {
        const data = await apiFetch('/admin/users');
        if (!data || !data.users) return;
        const container = document.getElementById('userList');
        container.innerHTML = '';
        data.users.forEach(function(u) {
            const div = createEl('div', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid var(--border)' } });
            div.innerHTML = '<div><div style="font-weight:bold;">' + u.email + '</div><div style="font-size:12px;color:var(--text-muted);">' + u.role + '</div></div>' +
                '<div style="display:flex;gap:4px;">' +
                '<button class="btn-secondary" style="font-size:11px;padding:4px 8px;" onclick="resetUserPw(' + u.id + ')">Reset PW</button>' +
                '<button class="btn-danger" style="font-size:11px;padding:4px 8px;" onclick="deleteUser(' + u.id + ',\\'' + u.email.replace(/'/g, "\\'") + '\\')">&#128465;</button>' +
                '</div>';
            container.appendChild(div);
        });
    }
    async function doCreateUser() {
        const email = document.getElementById('newUserEmail').value.trim();
        const password = document.getElementById('newUserPassword').value;
        const role = document.getElementById('newUserRole').value;
        if (!email || !password) { showToast('Izpolnite email in geslo', 'warning'); return; }
        const res = await apiFetch('/admin/users', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password, role }),
        });
        if (res && res.success) {
            showToast('Uporabnik ustvarjen', 'success');
            document.getElementById('newUserEmail').value = '';
            document.getElementById('newUserPassword').value = '';
            loadUsers();
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }
    async function deleteUser(userId, email) {
        if (!confirm('Brisem uporabnika ' + email + '?')) return;
        const res = await apiFetch('/admin/users/' + userId, { method: 'DELETE' });
        if (res && res.success) {
            showToast('Uporabnik izbrisan', 'success');
            loadUsers();
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }
    async function resetUserPw(userId) {
        const newPw = prompt('Novo geslo za uporabnika:');
        if (!newPw) return;
        if (newPw.length < 6) { showToast('Geslo mora imeti vsaj 6 znakov', 'warning'); return; }
        const res = await apiFetch('/admin/users/' + userId + '/reset-password', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ new_password: newPw }),
        });
        if (res && res.success) {
            showToast('Geslo ponastavljeno', 'success');
        } else {
            showToast(res?.error || 'Napaka', 'error');
        }
    }

    // ===== Offline detection =====
    window.addEventListener('online', function() { document.getElementById('offlineBanner').classList.remove('visible'); });
    window.addEventListener('offline', function() { document.getElementById('offlineBanner').classList.add('visible'); });

    // ===== PWA install =====
    let deferredPrompt = null;
    window.addEventListener('beforeinstallprompt', function(e) { e.preventDefault(); deferredPrompt = e; });

    // ===== Init =====
    document.addEventListener('DOMContentLoaded', function() {
        // Set avatar initials from email
        var avatarEl = document.getElementById('settingsAvatar');
        var emailEl = document.querySelector('.settings-user-email');
        if (avatarEl && emailEl) {
            var email = emailEl.textContent.trim();
            avatarEl.textContent = email ? email.charAt(0).toUpperCase() : '?';
        }
        initSettings();
        refreshStats();
        updateScanCounter();
        loadScanHistory();
        loadPersons();
        initRfidReader();
        initSSE();

        // Person search - addEventListener instead of inline oninput
        var psi = document.getElementById('personSearchInput');
        if (psi) {
            psi.addEventListener('input', function() { onPersonSearch(); });
            psi.addEventListener('keyup', function() { onPersonSearch(); });
            psi.addEventListener('change', function() { onPersonSearch(); });
        }

        // Hide scan badge on scanner tab click
        document.querySelector('.tab[data-tab="scanner"]').addEventListener('click', function() {
            document.getElementById('scanBadge').style.display = 'none';
        });

        // Force-update service worker: unregister old, register new
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.getRegistrations().then(function(regs) {
                regs.forEach(function(r) { r.unregister(); });
            }).then(function() {
                caches.keys().then(function(names) {
                    names.forEach(function(n) { caches.delete(n); });
                });
                navigator.serviceWorker.register('/sw.js?v=19').catch(function() {});
            });
        }
    });
    </script>
</body>
</html>
"""

    html = html.replace('__ADMIN_DISPLAY__', admin_display)
    html = html.replace('__USER_EMAIL__', user_email)
    html = html.replace('__USER_ROLE__', user_role)
    return html
