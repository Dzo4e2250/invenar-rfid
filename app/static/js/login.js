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
