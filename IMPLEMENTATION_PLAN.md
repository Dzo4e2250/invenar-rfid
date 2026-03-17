# RFID Scanner - Celovit nacrt nadgradnje
## Zdruzen nacrt vseh 4 agentov: UI/UX, Fullstack, DevOps, Pentester

---

# FAZA 0: KRITICNI VARNOSTNI POPRAVKI (Dan 1)
**Cas: ~2 uri | Vpliv: KRITICEN**

Brez teh popravkov je aplikacija ranljiva za napade in kamera NE DELUJE na mobilnih telefonih (brez HTTPS).

## 0.1 HTTPS + Nginx reverse proxy (P0)
- Registracija brezplacne domene (DuckDNS: lindstrom-scanner.duckdns.org)
- Nginx reverse proxy z Let's Encrypt SSL certifikatom
- HTTP -> HTTPS redirect
- Kamera (getUserMedia) ZAHTEVA HTTPS na mobilnih!

## 0.2 CORS popravek (P0)
- Zamenjaj `allow_origins=["*"]` z dejanskimi domenami
- Omejuj `allow_methods` na `["GET", "POST"]`
- Omejuj `allow_headers` na `["Content-Type", "Accept"]`

## 0.3 Onemogoci /docs, /redoc (P0)
- V produkciji nastavi `docs_url=None, redoc_url=None, openapi_url=None`

## 0.4 Session cookie secure flag (P0)
- Dodaj `secure=True` na session cookie (po HTTPS nastavitvi)

## 0.5 Zasciti debug endpointe (P0)
- `/debug-scans` in `/debug-scan-img/` onemogoci v produkciji ali omeji na admin

## 0.6 Sanitizacija error sporocil (P0)
- Zamenjaj vse `"error": str(e)` z genericnimi sporocili
- V produkciji ne razkrivaj stack trace-ov

## 0.7 File upload omejitve (P0)
- Max velikost slike: 10MB
- Dovoljeni tipi: image/jpeg, image/png, image/webp
- Excel: max 50MB, samo .xlsx

## 0.8 /health endpoint minimizacija (P0)
- Brez avtentikacije vrni samo `{"status": "healthy"}`
- Podrobnosti (garments, debug_scans) samo za autenticirane

## 0.9 Varnostni HTTP headerji (P0)
- X-Content-Type-Options: nosniff
- X-Frame-Options: DENY
- Content-Security-Policy
- Referrer-Policy
- Permissions-Policy (camera=(self))

## 0.10 UFW firewall (P0)
- Dovoli samo porte 80, 443, SSH
- Blokiraj stari port 6232

---

# FAZA 1: MULTI-USER SISTEM + ADMIN VLOGE (Teden 1)
**Cas: ~12 ur | Vpliv: VISOK**

## 1.1 Database shema - nove tabele

### Tabela: workspaces
```sql
CREATE TABLE rfid_scanner.workspaces (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    created_by INTEGER REFERENCES rfid_scanner.app_users(id),
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Tabela: workspace_members
```sql
CREATE TABLE rfid_scanner.workspace_members (
    id SERIAL PRIMARY KEY,
    workspace_id INTEGER REFERENCES rfid_scanner.workspaces(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES rfid_scanner.app_users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('admin', 'scanner', 'viewer')),
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(workspace_id, user_id)
);
```

### Tabela: invites
```sql
CREATE TABLE rfid_scanner.invites (
    id SERIAL PRIMARY KEY,
    workspace_id INTEGER REFERENCES rfid_scanner.workspaces(id) ON DELETE CASCADE,
    email TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'scanner',
    token TEXT UNIQUE NOT NULL,
    created_by INTEGER REFERENCES rfid_scanner.app_users(id),
    expires_at TIMESTAMPTZ DEFAULT NOW() + INTERVAL '7 days',
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Tabela: login_attempts (za DB-backed rate limiting)
```sql
CREATE TABLE rfid_scanner.login_attempts (
    id SERIAL PRIMARY KEY,
    ip_address TEXT NOT NULL,
    attempted_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_login_attempts_ip_time ON rfid_scanner.login_attempts (ip_address, attempted_at);
```

### Tabela: audit_log
```sql
CREATE TABLE rfid_scanner.audit_log (
    id SERIAL PRIMARY KEY,
    user_id INTEGER,
    user_email TEXT,
    action TEXT NOT NULL,
    detail JSONB,
    ip_address TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### Migracije obstojecih tabel
- Dodaj `workspace_id` stolpec v `garments` in `scan_log`
- Dodaj `role` stolpec v `app_users` (default: 'admin' za obstojecega)
- Ustvari privzeti workspace za obstojecega uporabnika

## 1.2 Vloge in dovoljenja

| Vloga | Skeniranje | Pregled | Excel upload | Brisanje | Upravljanje uporabnikov |
|-------|-----------|---------|-------------|---------|------------------------|
| admin | DA | DA | DA | DA | DA |
| scanner | DA | DA | NE | NE | NE |
| viewer | NE | DA | NE | NE | NE |

## 1.3 API endpointi za multi-user

| Metoda | Pot | Opis | Zahtevana vloga |
|--------|-----|------|----------------|
| GET | /api/v1/users/me | Moj profil + vloga | any |
| POST | /api/v1/users/invite | Povabi uporabnika | admin |
| GET | /api/v1/users/members | Seznam clanov | admin |
| PUT | /api/v1/users/members/{id}/role | Spremeni vlogo | admin |
| DELETE | /api/v1/users/members/{id} | Odstrani clana | admin |
| POST | /api/v1/auth/register | Registracija s povabilom | none (javno, token) |

## 1.4 Admin panel v nastavitvah
- Seznam clanov z vlogami
- Gumb "Povabi" ki generira povezavo
- Moznost spremembe/odstranitve vloge
- Prikaz zadnje aktivnosti posameznega uporabnika

## 1.5 AuthMiddleware nadgradnja
- Nalozi workspace_id in role iz session
- Preveri role pred izvedbo akcij (data_mgmt, upload-excel)
- Rate limiting premakni v PostgreSQL (deluje z vec workerji)

---

# FAZA 2: UI/UX PREOBRAZBA (Teden 1-2)
**Cas: ~15 ur | Vpliv: VISOK**

## 2.1 CSS Design System (osnova za vse spremembe)

Uvedi CSS Custom Properties za konsistenco:
```css
:root {
    --bg-base: #0d1117;
    --bg-surface: #161b22;
    --bg-elevated: #21262d;
    --primary: #00d4ff;
    --primary-dim: rgba(0,212,255,0.15);
    --success: #92D050;
    --danger: #ff4757;
    --warning: #ffa502;
    --text-primary: #e6edf3;
    --text-secondary: #8b949e;
    --border-default: #30363d;
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 14px;
    --tab-height: 56px;
    --safe-bottom: env(safe-area-inset-bottom, 8px);
    --font-mono: 'SF Mono', 'Cascadia Code', monospace;
}
```

## 2.2 Scanner tab - kriticne izboljsave

### Vecji kamera viewport (P0)
- Visina kamere: `calc(60vh - var(--tab-height))` namesto fiksnih 280px
- Na mobilnih napravah to pomeni ~350-400px

### Scan rezultat kot OVERLAY (P0 - NAJVECJA SPREMEMBA)
- Rezultat se prikaze kot overlay ČECEZ kamero, ne pod njo
- Uporabnik ne rabi scroll-ati navzdol
- Auto-dismiss po 5 sekundah (nastavljivo)
- Swipe-to-dismiss podpora

### Wake Lock API (P0)
- Zaslon ostane prizedan med skeniranjem
- Sprosti ob zaprtju scanner taba

### Scan counter (P0)
- Badge na Scanner tab ikoni: "12" (stevilo danes skeniranih)
- Mini stats bar nad kamero: "Danes: 12 | Skupaj: 45/5429 (0.8%)"

### Loading overlay v kameri (P0)
- Namesto premikanja layout-a prikazi loading spinner ČECEZ kamero
- Prozorno temno ozadje s spinnerjem na sredini

### Zvocna povratna informacija (P1)
- Razlicni zvoki za success/warning/error
- Moznost izklopa v nastavitvah (tihi nacin)

## 2.3 Excel tab izboljsave

### Upload zona (P1)
- Vecja dotikalna povrsina z ikono in navodili
- Drag & drop podpora (nice-to-have)
- Locen prikaz za Replace/Append modo

### Progress vizualizacija (P1)
- Donut ring namesto linearne vrstice (bolj informativen)
- Ali: ohrani progress bar a dodaj animacijo in procente vsakega segmenta

### Upravljanje podatkov hierarhija (P1)
- Locenitev varnih operacij (izvoz) od nevarnih (brisanje)
- Nevarne operacije v zložljivi sekciji "Napredne moznosti"
- Custom confirmation dialogi namesto browser native `confirm()`

## 2.4 Pregled tab izboljsave

### Iskanje in filtriranje (P0)
- Iskalno polje na vrhu za iskanje po RFID/imenu/artiklu
- Filter chipi: "Vsi | Skenirani | Neznani | Neujemanja"
- Debounce iskanje (300ms)

### Seznam obdrzi listico obliko (P1)
- NE kartice (zavzamejo prevec prostora)
- Izboljsaj obstojecega: statusna pika, boljsa tipografija
- Mismatch vrstice z utripajoco "!" ikono

### Paginacija ostane (P1)
- NE infinite scroll (pomnilniske tezave na cenenih telefonih)
- Sticky paginacija na dnu (vedno vidna)

## 2.5 Navigacija

### Tab bar izboljsave (P0)
- Aktivni indikator: cyan crtica nad ikono
- Scale animacija ob pritisku
- Badge na Scanner in Review tabih (stevilo skeniranih / neujemanj)

### Toast sistem na vrh zaslona (P0)
- Premakni z dna (prekriva tab bar) na vrh
- Animacija vstopa/izstopa
- Swipe-to-dismiss
- Progress bar na dnu toasta
- Max 3 hkrati

### Offline indikator (P0)
- Banner na vrhu ob izgubi povezave
- Animacija vstopa

### Settings panel razsiritve (P1)
- Toggle za zvok in vibracijo
- Auto-dismiss cas (hitro 3s / normalno 5s / rocno)
- Verzija aplikacije
- Admin panel (seznam clanov, povabilo)

## 2.6 PWA izboljsave

### Manifest razsiritev (P0)
- Dodaj shortcuts (Skeniraj, Pregled)
- Dodaj orientacijo: portrait
- Dodaj 512px ikono

### Service Worker nadgradnja (P1)
- Cache-first za staticne assete
- Network-first za API klice z offline fallback
- Offline odgovor za API klice ki ne uspejo

### App Install Prompt (P2)
- Prikazi banner za namestitev PWA

---

# FAZA 3: BACKEND ARHITEKTURA (Teden 2)
**Cas: ~10 ur | Vpliv: SREDNJI**

## 3.1 OCR pipeline izboljsave

### Retry logika za GPT API (P2)
- 3 retry-i z eksponentnim backoff-om (1s, 3s, 8s)
- Lovi: RateLimitError, APITimeoutError, APIConnectionError
- Po 3 retry-ih pade na Tesseract

### OCR caching (P2)
- In-memory LRU cache za zadnjih 100 OCR rezultatov (per worker)
- TTL 5 minut
- Kljuc: hash prvih 2000 bajtov + velikost slike

### Async OCR (P2)
- GPT-4o klic v ThreadPoolExecutor da ne blokira event loop
- `loop.run_in_executor(_ocr_executor, ai_vision_ocr, contents, model)`

### Confidence izracun (P2)
- Realen izracun namesto hardcoded 95
- Score na podlagi: RFID dolzine, suffix konsistentnosti, stevila prebranih polj

## 3.2 Error handling

### Strukturirane napake (P1)
```python
class AppError(Exception):
    def __init__(self, message, code="UNKNOWN", status_code=400, log_detail=None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.log_detail = log_detail
```

### Exception handler (P1)
- Globalni FastAPI exception handler
- V produkciji vraca genericna sporocila uporabniku
- V logih polna informacija

## 3.3 Database izboljsave

### Context manager za konekcije (P1)
```python
@contextmanager
def get_connection(autocommit=True):
    conn = connection_pool.getconn()
    try:
        conn.autocommit = autocommit
        yield conn
        if not autocommit:
            conn.commit()
    except Exception:
        if not autocommit:
            conn.rollback()
        raise
    finally:
        conn.autocommit = True
        connection_pool.putconn(conn)
```

### Batch confirm optimizacija (P2)
- Zamenjaj N queryev z 1 batch queryem
- `SELECT * FROM garments WHERE id = ANY(%s)`

### Connection pool tuning (P2)
- Zmanjsaj max na 5 per worker (skupaj 20, pod Supabase limitom 60)

### Novi indeksi
```sql
CREATE INDEX idx_garments_ws_status ON rfid_scanner.garments (workspace_id, status);
CREATE INDEX idx_garments_ws_rfid ON rfid_scanner.garments (workspace_id, UPPER(rfid_code));
CREATE INDEX idx_scanlog_ws_created ON rfid_scanner.scan_log (workspace_id, created_at DESC);
```

---

# FAZA 4: REAL-TIME SYNC (Teden 2-3)
**Cas: ~6 ur | Vpliv: VISOK za multi-user**

## 4.1 SSE (Server-Sent Events) - izbran pristop

Zakaj SSE namesto WebSocket:
- Enosmerna komunikacija (server -> client) zadostuje
- Deluje skozi nginx brez posebne konfiguracije
- Lazja implementacija, manj stanj za upravljati
- Samodejno ponovno povezovanje v brskalniku

## 4.2 PG LISTEN/NOTIFY za cross-worker sync

### Problem: 4 workerji nimajo deljene memorije
### Resitev: PostgreSQL LISTEN/NOTIFY

```python
# Ob potrditvi garment-a:
cur.execute("SELECT pg_notify('scan_events', %s)",
    (json.dumps({"type": "confirmed", "garment_id": 123, "user": "email"}),))
```

### SSE endpoint
```
GET /api/v1/events/stream
Content-Type: text/event-stream

data: {"type": "scan_confirmed", "garment_id": 123, "by": "user@email.com"}
data: {"type": "stats_updated", "green": 46, "total": 5429}
data: {"type": "user_joined", "email": "new@user.com"}
```

## 4.3 Frontend SSE klient
- EventSource povezava ob zagonu
- Posodobitev statistike v realnem casu
- Toast ob akcijah drugih uporabnikov
- Reconnect ob izgubi povezave

---

# FAZA 5: DEVOPS INFRASTRUKTURA (Teden 1 - vzporedno)
**Cas: ~5 ur | Vpliv: KRITICEN (HTTPS)**

## 5.1 Nginx + SSL (P0 - DANES)
- DuckDNS domena (brezplacno)
- Nginx reverse proxy v Docker
- Let's Encrypt certifikat z auto-renewal
- HTTP -> HTTPS redirect

## 5.2 Docker optimizacija (P1)
- Multi-stage build (manjsi image)
- Non-root uporabnik v containerju
- Resource limits (1GB RAM, 2 CPU)
- Logging driver z rotacijo

## 5.3 Monitoring (P1)
- Health check skript vsakih 5 minut (cron)
- Alarmiranje ob: app down, DB disconnected, disk > 85%, SSL cert < 14 dni
- Email/Slack notifikacije

## 5.4 Backup (P1)
- Dnevni DB backup ob 3:00 (pg_dump rfid_scanner schema)
- 30-dnevna retencija
- .env backup
- Debug slike: NE backupaj (zacasne, auto-delete po 7 dneh)

## 5.5 SSH hardening (P1)
- Nov deploy user (ne vec root)
- Key-only auth, onemogoci password login
- Spremenjen SSH port (2222)
- Fail2ban za SSH in Nginx

## 5.6 CI/CD (P2)
- GitHub Actions: test -> build -> deploy
- Health check po deployu
- Avtomatski rollback ob neuspehu

---

# FAZA 6: GOOGLE PLAY PRIPRAVA (Prihodnost)
**Cas: ~8 ur | Vpliv: NIZEK (nice-to-have)**

## 6.1 TWA (Trusted Web Activity) - priporocen pristop
- Zahteva: HTTPS, PWA manifest, Lighthouse score > 80
- Digital Asset Links (/.well-known/assetlinks.json)
- Android Studio za generiranje APK wrapper-ja
- Objava na Google Play (~25 USD enkratna pristojbina)

## 6.2 Razsirjen PWA manifest
- Ikone: 192px + 512px + maskable variante
- Screenshots za Play Store listing
- Share target (deli sliko neposredno v scanner)

## 6.3 Push notifications (opcijsko)
- Web Push z VAPID kljuci
- Scenariji: "Excel nalozen", "Inventura koncana", "Admin ponastavi skeniranja"

---

# PRIORITIZACIJA - VRSTNI RED IMPLEMENTACIJE

| Faza | Prioriteta | Cas | Vpliv | Opis |
|------|-----------|-----|-------|------|
| **Faza 0** | P0 | 2h | KRITICEN | Varnost + HTTPS (kamera deluje!) |
| **Faza 5.1** | P0 | 1.5h | KRITICEN | Nginx + SSL (vzporedno s Fazo 0) |
| **Faza 2 (P0)** | P0 | 8h | VISOK | UI: overlay, wake lock, counter, toast |
| **Faza 1** | P1 | 12h | VISOK | Multi-user + admin vloge |
| **Faza 2 (P1)** | P1 | 7h | SREDNJI | UI: iskanje, zvok, upload, settings |
| **Faza 5.2-5.5** | P1 | 3.5h | SREDNJI | Docker, monitoring, backup, SSH |
| **Faza 4** | P1 | 6h | VISOK | Real-time sync (SSE) |
| **Faza 3** | P2 | 10h | NIZEK | Backend: OCR retry, caching, error handling |
| **Faza 2 (P2)** | P2 | 3.5h | NIZEK | UI: install prompt, animacije |
| **Faza 5.6** | P2 | 2h | NIZEK | CI/CD pipeline |
| **Faza 6** | P3 | 8h | NIZEK | Google Play (TWA) |
| **SKUPAJ** | | **~63h** | | |

---

# KLJUCNE UGOTOVITVE VSEH AGENTOV

## Pozitivno (kaj je dobro):
- SQL injection: NI RANLJIVOSTI (dosledno parametrizirane poizvedbe)
- Bcrypt hashing z per-user salt-om + avtomatski upgrade PBKDF2
- Session token: 256-bit kriptografsko varen
- API kljuci v environment variables, .env v .gitignore
- Premisljen RFID matching algoritem (suffix-weighted scoring)
- Blur detection + auto-sharpen pipeline
- Double-scan protection (rowcount preverjanje)
- Excel auto-detection stolpcev

## Kriticno (kaj takoj popraviti):
1. **CORS `*` + credentials** = napadalec lahko prebere/izbrise vse podatke
2. **Brez HTTPS** = kamera NE DELUJE na mobilnih + session hijacking
3. **Brez admin vloge** = vsak uporabnik lahko izbrise vse podatke
4. **Public /docs, /redoc, /debug-scans** = information disclosure
5. **Error messages razkrivajo implementacijo** (str(e))
6. **Ni file upload omejitev** = DoS z veliko datoteko
7. **In-memory rate limiting ne deluje z 4 workerji**
8. **Docker container tece kot root**
