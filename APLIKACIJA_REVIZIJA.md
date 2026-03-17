# RFID Scanner v7.4.0 - Celovita revizija aplikacije

**Datum:** 2026-02-24
**Aplikacija:** Lindstrom RFID Label Scanner
**Stack:** FastAPI 0.109.0, Python 3.11, PostgreSQL, OpenAI GPT-4o Vision, Tesseract OCR, Docker
**Velikost kode:** ~3,800 vrstic Python + ~1,168 vrstic inline HTML/CSS/JS

---

## KAZALO

1. [Povzetek za vodstvo](#1-povzetek-za-vodstvo)
2. [Sysadmin & DevOps](#2-sysadmin--devops)
3. [Varnostni pregled (Pentest)](#3-varnostni-pregled-pentest)
4. [Senior Fullstack Developer](#4-senior-fullstack-developer)
5. [Workflow & UX mojster](#5-workflow--ux-mojster)
6. [Prioritetni akcijski nacrt](#6-prioritetni-akcijski-nacrt)

---

## 1. Povzetek za vodstvo

### Kaj dela prav

Aplikacija je za interni business tool **nadpovprecno dobro zastavljena**. Kljucne mocne strani:

- **Pameten OCR pipeline**: 3-stopenjski iskalni algoritem (tocno ujemanje RFID -> iskanje po sifri artikla + RFID sufiks -> sufiks fallback) s tezenim ocenjevanjem
- **Real-time sinhronizacija**: PG LISTEN/NOTIFY event bus za cross-worker SSE events - elegantna resitev brez Redis-a
- **Varnostni temelji**: bcrypt hashing, rate limiting, security headerji, CSP, prepared statements, non-root Docker
- **Docker produkcija**: Multi-stage build, health checks, resource limiti, log rotacija

### Kriticne ugotovitve

| # | Ugotovitev | Resnost |
|---|-----------|---------|
| 1 | .env s pravimi credentials (OpenAI API kljuc, DB geslo) na disku | KRITICNO |
| 2 | Vsak prijavljen uporabnik lahko IZBRISE VSE PODATKE | KRITICNO |
| 3 | Geslo "Prijava123" deljeno med obema uporabnikoma | VISOKO |
| 4 | Deploy rollback ne dela (pozene isto pokvarjeno sliko) | VISOKO |
| 5 | Monitor skripta nikoli ne poslje alarmov | VISOKO |
| 6 | Frontend je 1169-vrsticni Python string (neodrzljivo) | VISOKO |
| 7 | Sinhrona baza blokira async event loop | VISOKO |
| 8 | Testi so pomanjkljivi in en test je pokvarjen | VISOKO |

---

## 2. Sysadmin & DevOps

### 2.1 Docker konfiguracija

**Dobro:**
- Multi-stage build (builder + runtime) zmanjsa koncno sliko
- Non-root `appuser` z `/sbin/nologin`
- `--chown=appuser:appuser` pri COPY
- Port vezan na `127.0.0.1:6232` (ni izpostavljen navzven)
- Resource limiti: `mem_limit: 1536m`, `cpus: 2.0`
- Log rotacija: json-file 10m/3 datoteke

**Pomanjkljivosti:**

| Problem | Datoteka | Vrstica | Resnost |
|---------|----------|---------|---------|
| Base image ni pinnan na tocno verzijo (npr. `python:3.11.8-slim-bookworm`) | Dockerfile | 4, 14 | Srednje |
| `libtesseract-dev` v runtime (nepotrebna, +20-30MB) | Dockerfile | 20 | Nizko |
| Manjka `PYTHONUNBUFFERED=1` - logi se pufrirajo | Dockerfile | - | Srednje |
| Health check z Python interpreterjem namesto curl/wget | Dockerfile | 48-49 | Nizko |
| Podvojen health check (Dockerfile + docker-compose) | oba | - | Info |
| Manjka `read_only: true`, `no-new-privileges`, `pids_limit` | docker-compose.yml | - | Srednje |

### 2.2 Memory budget - TESEN

```
Container limit:        1536 MB
4 Python workerji:      4 x 150-300 MB = 600-1200 MB
OCR procesiranje:       Tesseract porabi 50-200 MB na sliko
Ce 2 workerja hkrati OCR: ~1400 MB
Preostali overhead:     ~136 MB
```

**Priporocilo:** Zmanjsaj workerje na 2 ali povecaj `mem_limit` na 2048m.

### 2.3 Connection pool

```python
# database.py:27
ThreadedConnectionPool(5, 15, DATABASE_URL)
```

4 workerji x 15 conn = **60 DB povezav** + 4 PG LISTEN = **64 skupaj**. PostgreSQL privzeto: 100 max. Ta kontejner porabi 64%.

**Priporocilo:** Zmanjsaj na `ThreadedConnectionPool(2, 8)` = max 36 povezav.

### 2.4 Deploy skripta - ROLLBACK NE DELA

```bash
# deploy.sh:48-54 - Rollback logika je napacna:
docker stop "$CONTAINER" 2>/dev/null
docker rm "$CONTAINER" 2>/dev/null
docker compose up -d  # <-- POZENE ISTO POKVARJENO SLIKO!
```

`docker compose up -d` zopet pozene novo (pokvarjeno) sliko, ker je `docker compose build` ze posodobil lokalni image tag. Prav tako: trditev o "zero-downtime" v komentarju je neresnicna - `docker compose up -d` ima downtime med stop in start.

### 2.5 Monitoring - NEMA ALARMOV

```bash
# monitor.sh - ALERTS spremenljivka se nikamor ne poslje:
ALERTS=""
ALERTS="${ALERTS}CRITICAL: Container..."
# ... KONEC SCRIPTA. Ni email-a, ni Slack-a, NICESAR.
```

Monitor preverja container, health, disk - ampak ce odkrije problem, zapise samo v log. **Nihce ne bo obvescen.**

Dodatno manjkajo preverbe za:
- Porabo pomnilnika kontejnerja
- Stevilo odprtih DB povezav
- Certifikat SSL veljavnost
- Odzivni cas health endpointa
- Container restart count
- Backup uspesnost

### 2.6 Backup - SAMO LOKALNO

```bash
# backup.sh - pg_dump + gzip, 30-dnevna retencija
# AMPAK: vse na istem strezzzu!
```

**Ni offsite/remote backup-a.** Ce odpove disk ali streznik, so backup-i IZGUBLJENI skupaj s podatki.

Dodatno: backup .env kopije nimajo omejenih pravic (berljive za vse uporabnike).

### 2.7 CI/CD

**Dobro:** GitHub Actions s Postgres service containerjem, ruff lint.

**Manjka:**
- Security scanning (`pip audit`, `trivy`, `bandit`)
- Docker build test v CI
- `--select I` (import sorting) in `--select S` (security checks) za ruff

---

## 3. Varnostni pregled (Pentest)

### KRITICNO

#### CRIT-01: Credentials v .env datoteki

```
DATABASE_URL=<SET_IN_ENV_VARS>
OPENAI_API_KEY=<SET_IN_ENV_VARS>
PASSWORD_SALT=<USE_RANDOM_64_CHAR_STRING>
DEFAULT_USER_PASSWORD=<USE_STRONG_PASSWORD>
DEFAULT_USER_PASSWORD_2=<USE_STRONG_PASSWORD>
```

- OpenAI API kljuc omogoca neomejeno porabo pod racunom lastnika
- DB geslo daje poln dostop do vseh podatkov
- Oba uporabnika imata ISTO slabo geslo
- PASSWORD_SALT je uganljiv (ime aplikacije + leto)

**Priporocilo:** Takoj rotiraj OpenAI kljuc in DB geslo. Uporabi Docker secrets ali Vault.

#### CRIT-02: Vsak prijavljen uporabnik lahko unicci vse podatke

```python
# data_mgmt.py - NICENA avtorizacijskih preverjanj:
@router.post("/clear-all")
async def clear_all():
    # Vsakdo, ki je prijavljen, lahko izvede to
    cur.execute("DELETE FROM rfid_scanner.scan_log")
    cur.execute("DELETE FROM rfid_scanner.garments")
```

Brez RBAC: vsak prijavljen uporabnik lahko:
- Izbrise VSE podatke (`/clear-all`)
- Ponastavi vsa skeniranja (`/reset-scans`)
- Izbrise revizijsko sled (`/clear-scan-log`)
- Zamenja vse podatke z novim Excel-om (`/upload-excel?mode=replace`)

### VISOKO

#### HIGH-01: Ni CSRF zasccite

Aplikacija uporablja cookie-based avtentikacijo + JSON POST endpointe brez CSRF tokenov. `SameSite=Lax` nudi delno zascito, ampak ne varuje pred same-site napadi.

#### HIGH-02: Login endpoint obvozi Pydantic validacijo

```python
# auth.py:114-124 - Rocno parsira JSON namesto Pydantic modela
data = await request.json()  # <-- Ni validacije!
email = data.get("email", "").strip().lower()
```

`LoginRequest` Pydantic model obstaja ampak se ne uporablja. Ni validacije tipa, dolzine, formata.

#### HIGH-03: Slab session management

- Seje trajajo 7 dni brez moznosti revokacije vseh sej
- Ni omejitve socasnih sej
- Ni invalidacije ob menjavi gesla (ker menjava gesla ne obstaja!)
- Session cache je per-worker - logout v enem workerju ne vpliva na ostale 3 za 60s

#### HIGH-04: Rate limiting IP problem

```python
# auth.py:117
client_ip = request.client.host  # <-- To je IP reverse proxy-ja!
```

Vsi uporabniki za NPM reverse proxyjem imajo isti IP. Rate limiting je prakticno neucinkovit.

### SREDNJE

| # | Ugotovitev | Datoteka |
|---|-----------|----------|
| MED-01 | CSP `unsafe-inline` za script in style | main.py:63-66 |
| MED-02 | File upload content-type check je obvozljiv | scanner.py:56 |
| MED-03 | Slike z osebnimi podatki poslane OpenAI (GDPR?) | ocr.py:386-407 |
| MED-04 | Predvidljiv PASSWORD_SALT za legacy PBKDF2 | .env:2 |

### POZITIVNE UGOTOVITVE

- SQL injection: VSE poizvedbe uporabljajo parameterized queries
- XSS: Frontend uporablja `textContent`/`createTextNode` (DOM-safe) - ni `innerHTML`
- Debug endpointi onemogoceni v produkciji
- Path traversal zasccita na debug-scan-img
- bcrypt z random salt (per-hash)
- Session tokeni: `secrets.token_hex(32)` (256-bit entropija)
- Cookie: `httponly=True, samesite="lax", secure=IS_PRODUCTION`

---

## 4. Senior Fullstack Developer

### 4.1 Struktura projekta

```
app/
  main.py          (188 vrstic) - App lifecycle, middleware
  config.py         (38 vrstic) - ENV config + Excel stili
  database.py      (318 vrstic) - Conn pool + auth + schema DDL  <-- GOD MODULE
  models.py         (46 vrstic) - Pydantic modeli
  errors.py         (31 vrstic) - Custom exception hierarhija
  events.py        (136 vrstic) - PG LISTEN/NOTIFY event bus
  frontend.py    (1,168 vrstic) - CELOTEN FRONTEND KOT STRING  <-- KRITICNO
  routes/
    auth.py        (169 vrstic) - Login, session cache, rate limit
    scanner.py     (515 vrstic) - Jedro skenerske logike
    excel.py       (139 vrstic) - Upload/download/stats
    data_mgmt.py    (71 vrstic) - Brisanje podatkov
    pwa.py          (93 vrstic) - PWA manifest, SW, ikona
    events.py       (52 vrstic) - SSE streaming
  services/
    ocr.py         (460 vrstic) - GPT-4o + Tesseract OCR
    excel_service.py (375 vrstic) - Excel parsing
```

### 4.2 Kriticni problemi kode

#### frontend.py - 1168 vrstic inline HTML/CSS/JS

To je **najvecji problem vzdrzevanja**:
- Ni syntax highlightinga ali IDE podpore za embeddiran JS/CSS
- Ni minifikacije ali bundlanja
- JavaScript uporablja `var` povsod namesto `let`/`const`
- Duplicirana logika: RFID reader flow in camera scan flow sta skoraj identicna ~50-vrsticna bloka
- Vsaka sprememba zahteva server restart

#### Sinhroni psycopg2 blokira event loop

Vsak DB klic (`db_query`, `db_execute`) je sinhroni in **blokira celoten worker** med DB round-tripom. S 4 workerji je to max 4 socasne DB poizvedbe. OCR servis pravilno uporablja `run_in_executor`, ampak DB klici - ki se zgodijo na vsak zahtevek - ne.

#### Pokvarjen test

```python
# test_database.py:10-13
class TestHashPassword:
    def test_consistent_hash(self):
        h1 = hash_password("test123")
        h2 = hash_password("test123")
        assert h1 == h2  # FAIL! bcrypt generira razlicen salt!
```

Z bcrypt vsak klic `hash_password` vrne drugacen hash. Test `test_returns_hex` prav tako ne uspe ker bcrypt hashi zacnejo z `$2b$`.

#### Nekonsistentno error handling

3 razlicni vzorci hkrati:
```python
return {"success": False, "error": "message"}  # scanner.py, excel.py
raise HTTPException(status_code=404)            # scanner.py debug
raise ValidationError("message")               # errors.py (redko)
```

#### Session cache ni multi-worker varen

`_session_cache` je per-process `OrderedDict`. Ob logout-u `invalidate_session_cache()` pocisti cache samo v 1 workerju - ostali 3 workerji sprejemajo invalidirani token se 60s.

#### PWA ikona generirana na vsak zahtevek

```python
# pwa.py:64-79 - OpenCV generira ikono na vsak GET /icon-192.png
img = np.zeros((192, 192, 4), dtype=np.uint8)
cv2.circle(img, (96, 96), 90, ...)
```

Staticen asset, ki bi moral biti generiran enkrat ob startu.

### 4.3 Kaj dela odlicno

1. **PG LISTEN/NOTIFY event bus** - elegantna resitev za cross-worker SSE brez dodatne infrastrukture
2. **3-stopenjski iskalni algoritem** s suffix-weighted scoring kompenzira GPT OCR napake
3. **Multi-pass Tesseract OCR** s 5 preprocessing varianti x 4 PSM modov
4. **Excel auto-column detection** s pattern-based heuristiko + header fallback
5. **Password hash upgrade path** iz PBKDF2 v bcrypt ob prijavi
6. **GPT-4o prompt engineering** - branje RFID od konca (zadnjih 6 znakov) za self-korekcijo

### 4.4 Testna pokritost

| Kaj je testirano | Kaj NI testirano |
|-------------------|------------------|
| Pydantic modeli (8 testov) | 0 API endpoint testov (17 rut brez testov) |
| OCR helpers: extract, levenshtein, normalize (13 testov) | 0 testov za iskalni algoritem (najpomembnejsa logika) |
| hash_password - POKVARJEN (3 testov) | 0 testov za Excel parsing |
| | 0 testov za event bus |
| | 0 testov za auth middleware |
| | 0 testov za blur detection |

### 4.5 Tehnicni dolg

| Obmocje | Nivo | Vpliv |
|---------|------|-------|
| `frontend.py` (1168 vrstic inline) | Kriticen | Neodrzljiv, brez toolinga |
| Sinhroni psycopg2 | Visok | Throughput bottleneck pod obremenitvijo |
| Pokvarjeni testi | Visok | Lazna samozavest, CI "uspe" s pokvarjenimi testi |
| Brez migracijskega sistema | Srednji | Tvegane spremembe sheme |
| database.py mesani concerns | Srednji | Tezko testirati |
| Session cache brez multi-worker | Srednji | Zastarele seje po odjavitvi |
| Nekonsistentno error handling | Srednji | Frontend mora obravnavati vec oblik odgovorov |

---

## 5. Workflow & UX mojster

### 5.1 Jedro workflow-a

**Scan flow (kamera):** Zajem slike -> Crop na vodilni okvir -> Blur detekcija -> GPT-4o Vision OCR -> 3-stopenjsko iskanje v DB -> Auto-potrditev ali rocna izbira -> Zvocna/vibracijska povratna informacija -> SSE broadcast

**Scan flow (RFID citalnik):** Bluetooth HID vhod -> Enter trigger -> Iskanje po RFID -> Auto-potrditev -> Status prikaz

**Excel flow:** Upload .xlsx -> Auto-zaznava stolpcev -> Replace/Append -> Statistika

### 5.2 Workflow vrzeli

| # | Vrzel | Vpliv |
|---|-------|-------|
| 1 | Ni "undo unknown" - neznanega ni mogoce reklasificirati | Edina moznost: izbrisi VSE neznane |
| 2 | Ni posameznega brisanja/urejanja v Pregledu | Samo bulk operacije |
| 3 | Ni koncepta "scan session/batch" | Ni grupiranja po seji ali dnevu |
| 4 | "Replace all" unicci in-progress skeniranja brez opozorila | Uporabnik B ne ve, da unicci delo uporabnika A |
| 5 | RFID citalnik ne uporablja sifra-first iskanja | Izgubi prednost 2. koraka algoritma |
| 6 | Ni detekcije duplikatov RFID znotraj Excel datoteke | Dva zapisa z istim RFID se oba vlozita |

### 5.3 UX mocne strani

- **Barvni sistem** je namensen in dosleden: zelena=skenirano, rdeca=neznano, oranzna=pozor, cijan=interaktivno
- **Zvocni signali** diferencirani po izidu: narascajoci toni za uspeh, padajoci za napako - izkuseni uporabniki delajo po zvoku brez gledanja
- **Scan overlay s countdown progress bar** nudi takojsnjo povratno informacijo brez ukrepanja
- **OCR zaupanje vizualizirano** s semaforskim barvnim sistemom (zelena >70%, oranzna 40-70%, rdeca <40%)

### 5.4 UX pomanjkljivosti

| # | Problem | Vpliv |
|---|---------|-------|
| 1 | Monolitni frontend v Python stringu | Ni IDE podpore, ni minifikacije, ni komponent |
| 2 | Rezultat skeniranja pod kamero (pod fold na manjsih telefonih) | Uporabniki morajo scrollati za rezultat |
| 3 | Rocno iskanje skrito za `<details>` collapsible | Mocna funkcionalnost praktlcno nevidna |
| 4 | Ni vizualne locitve med kamera in RFID modom | Uporabniki lahko pomotoma sprozijo napacen mod |
| 5 | OCR model opisi za uporabnike niso razumljivi | "Natancen, ~3s" vs "Hiter" ne pove dovolj |
| 6 | Ni loading skeleton na Pregled zavihku | Prazen zaslon med nalaganjem |

### 5.5 Robni primeri brez obravnave

| Robni primer | Posledica |
|--------------|-----------|
| Zavrnjena kamera dovoljenja | Crn kvadrat brez pojasnila |
| OpenAI API kljuc potece med sejo | Tiha degradacija na Tesseract brez obvestila |
| Socasni Excel upload z "replace" | Mozna race condition |
| Browser tab v ozadju | SSE se prekine, kamera se ne restarta |
| Mrezni izpad med multi-step scan flow | OCR uspe, confirm ne uspe -> neznani dodan kljub obstojeci ujemanju |
| RFID citalnik rapid-fire | 2. in 3. sken tiho zavrzena (ni cakalne vrste) |

### 5.6 Dostopnost - SLABO

- **Ni ARIA oznak ali vlog** - celotni UI uporablja `<div>` z `onclick`
- **Samo barvno kodiranje** - zelena/rdeca za status, problematicno za barvno slepe (~8% moskih)
- **Nizek kontrast** na utisnjenih besedilih (`opacity: 0.5-0.7`)
- **Ni navigacije s tipkovnico** - toggle stikala so `<div>` elementi
- **Toast obvestila** nimajo `role="alert"` ali `aria-live`

### 5.7 Manjkajoce funkcionalnosti z visokim vplivom

1. **Offline scan queue** (IndexedDB za shranjevanje skeniranj brez povezave)
2. **Batch scan mode** za RFID citalnik (backend `/batch-confirm` ze obstaja, frontend ga ne klice!)
3. **Filter po osebi** na Pregled zavihku
4. **Uporabnisko upravljanje UI** (trenutno samo prek env spremenljivk)
5. **Scan rate analytics** (podatki ze v `scan_log` tabeli)
6. **Per-garment undo** za neznane vnose
7. **Konfigurabilen auto-confirm prag** (trenutno hardcodiran `margin >= 6`)

---

## 6. Prioritetni akcijski nacrt

### TAKOJ (ta teden)

| # | Naloga | Resnost | Trud |
|---|--------|---------|------|
| 1 | Rotiraj OpenAI API kljuc in DB geslo | Kriticno | Nizek |
| 2 | Nastavi .env pravice na 600 | Kriticno | Nizek |
| 3 | Zamenjaj gesla uporabnikov (ne vec "Prijava123") | Kriticno | Nizek |
| 4 | Dodaj RBAC za destruktivne endpointe | Kriticno | Srednji |
| 5 | Popravi pokvarjen test (test_database.py) | Visoko | Nizek |

### NASLEDNJI SPRINT (2 tedna)

| # | Naloga | Resnost | Trud |
|---|--------|---------|------|
| 6 | Ovij DB klice v `run_in_executor` (ali migriraj na asyncpg) | Visoko | Srednji |
| 7 | Zmanjsaj connection pool na (2, 8) | Visoko | Nizek |
| 8 | Dodaj notifikacije v monitor.sh (email/Slack) | Visoko | Nizek |
| 9 | Popravi rollback v deploy.sh (tagaj sliko pred buildom) | Visoko | Nizek |
| 10 | Uporabi LoginRequest Pydantic model na /login | Visoko | Nizek |
| 11 | Popravi rate limiting za X-Forwarded-For | Srednje | Nizek |

### TA MESEC

| # | Naloga | Resnost | Trud |
|---|--------|---------|------|
| 12 | Izvleci frontend v staticne datoteke (HTML/JS/CSS) | Visoko | Visok |
| 13 | Normaliziraj error handling (AppError povsod) | Srednje | Srednji |
| 14 | Dodaj integracijske teste za /search, /confirm, /upload-excel | Visoko | Srednji |
| 15 | Razdeli database.py v module (pool, schema, auth_service) | Srednje | Srednji |
| 16 | Dodaj offsite backup (S3/rsync) | Visoko | Nizek |
| 17 | Cachaj PWA ikono (generiraj enkrat ob startu) | Nizko | Nizek |

### NASLEDNJI KVARTAL

| # | Naloga | Resnost | Trud |
|---|--------|---------|------|
| 18 | Adoptiraj Alembic za migracije sheme | Srednje | Srednji |
| 19 | CSRF zasccita (double-submit cookie) | Visoko | Srednji |
| 20 | Implementiraj offline scan queue | Visoko | Visok |
| 21 | Aktiviraj /batch-confirm na frontendu za RFID citalnik | Srednje | Srednji |
| 22 | Dodaj ARIA oznake za dostopnost | Nizko | Srednji |
| 23 | GDPR pregled za OpenAI data flow | Srednje | Nizek (proces) |
| 24 | Strukturirani JSON logging za produkcijo | Nizko | Nizek |
| 25 | Batch INSERT za Excel upload (executemany/COPY) | Nizko | Nizek |

---

## Priloga A: Arhitekturna shema

```
[Uporabnik / Telefon]
        |
    [HTTPS]
        |
[Nginx Proxy Manager] --- npm_network
        |
[lindstrom-label-scanner:8000] --- 127.0.0.1:6232
   |-- Uvicorn Worker 1 --|
   |-- Uvicorn Worker 2 --| -- ThreadedConnectionPool(5,15) vsak
   |-- Uvicorn Worker 3 --|
   |-- Uvicorn Worker 4 --|
        |                    |
   [OpenAI API]      [PostgreSQL / Supabase] --- sb_default
   (GPT-4o Vision)        |
                    [rfid_scanner schema]
                    |-- app_users
                    |-- sessions
                    |-- garments
                    |-- scan_log
                    |-- uploads
                    |-- login_attempts
```

## Priloga B: Datotecna struktura

```
label-scanner/
  app/
    __init__.py
    main.py              # FastAPI app, middleware, lifecycle
    config.py            # ENV config, Excel stili, pragovi
    database.py          # Conn pool, auth, schema DDL
    models.py            # Pydantic request modeli
    errors.py            # Custom exception hierarhija
    events.py            # PG LISTEN/NOTIFY event bus
    frontend.py          # CELOTEN HTML/CSS/JS (1168 vrstic!)
    routes/
      auth.py            # Login, logout, session cache, rate limit
      scanner.py         # Scan, search, confirm, undo, batch, history
      excel.py           # Upload, download, stats, review
      data_mgmt.py       # Clear unknowns/log/all, reset scans
      pwa.py             # Manifest, SW, icon, health
      events.py          # SSE streaming endpoint
    services/
      ocr.py             # GPT-4o Vision + Tesseract multi-pass
      excel_service.py   # Excel parsing, auto-column detection, export
  tests/
    conftest.py
    test_ocr.py          # 13 testov (OK)
    test_models.py       # 8 testov (OK)
    test_database.py     # 3 testi (POKVARJENI z bcrypt!)
  scripts/
    deploy.sh            # Deploy z napacnim rollbackom
    backup.sh            # Backup brez offsite kopije
    monitor.sh           # Monitor brez alarmov
  .github/workflows/
    ci.yml               # Test + lint (brez security scanninga)
  Dockerfile             # Multi-stage, non-root
  docker-compose.yml     # Produkcija z resource limiti
  requirements.txt       # Pinned verzije
  .env                   # PRAVI CREDENTIALS!
  .env.example           # Vzorcni primer
  .gitignore             # Pravilno izkljuci .env
  .dockerignore          # Izkljuci .env, teste, md
```

---

*Revizijo izvedli: Sysadmin, DevOps specialist, Senior Fullstack Developer, Pentester, Workflow & UX mojster*
*Generirano: 2026-02-24*
