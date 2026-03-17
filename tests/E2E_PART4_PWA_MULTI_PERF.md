# E2E Testni primeri - Del 4: PWA, Multi-User, Napake, Zmogljivost, Mobilno

**Aplikacija:** RFID Scanner v7.4.0 (Lindstrom)
**Datum:** 2026-02-24
**Avtor:** QA Engineer

---

## 1. PWA & OFFLINE (PWA-001 do PWA-010)

### PWA-001: Registracija ServiceWorkerja
- **ID:** PWA-001
- **Naziv:** Registracija SW ob prvem nalaganju
- **Opis:** Preveri, da se ServiceWorker (`/sw.js`) uspesno registrira ob prvem obisku aplikacije.
- **Koraki:**
  1. Odpri brskalnik in pobrisji vse podatke za stran (cache, SW, cookies).
  2. Navigiraj na `GET /` (glavna stran po prijavi).
  3. Odpri DevTools > Application > Service Workers.
  4. Preveri status registracije SW.
- **Pricakovan rezultat:** SW je registriran na `/sw.js`, status je `activated`, scope je `/`. V konzoli ni napake `SW reg failed`.
- **Prioriteta:** P0

### PWA-002: Predpomnjenje kljucnih virov ob namestitvi SW
- **ID:** PWA-002
- **Naziv:** Cache `rfid-scanner-v15` vsebuje kriticne vire
- **Opis:** Ob `install` dogodku SW predpomni `urlsToCache`: `/`, `/login`, `/manifest.json`, `/icon-192.png`.
- **Koraki:**
  1. Prijavi se v aplikacijo (POST `/login`).
  2. Pocakaj, da SW preide v stanje `activated`.
  3. Odpri DevTools > Application > Cache Storage > `rfid-scanner-v15`.
  4. Preveri seznam predpomnjenih virov.
- **Pricakovan rezultat:** Cache `rfid-scanner-v15` vsebuje tocno 4 vnose: `/`, `/login`, `/manifest.json`, `/icon-192.png`. Vsak vnos ima veljaven odgovor (status 200).
- **Prioriteta:** P0

### PWA-003: Brisanje starega cacha ob aktivaciji SW
- **ID:** PWA-003
- **Naziv:** Stari cache se izbrise ob aktivaciji nove verzije SW
- **Opis:** Ko se namesti nova verzija SW (npr. `rfid-scanner-v16`), se stari cache (`rfid-scanner-v15`) samodejno izbrise.
- **Koraki:**
  1. Simuliraj obstoj starega cacha z imenom `rfid-scanner-v14` (rocno dodaj preko DevTools ali skripta).
  2. Ponovno nalozi stran, da se aktivira trenutni SW (verzija `v15`).
  3. Preveri sezname cachev v DevTools > Cache Storage.
- **Pricakovan rezultat:** Po aktivaciji obstaja samo cache `rfid-scanner-v15`. Stari `rfid-scanner-v14` je izbrisan. Drugi neSW-jevi cachi niso prizadeti.
- **Prioriteta:** P1

### PWA-004: Offline prikaz glavne strani iz cacha
- **ID:** PWA-004
- **Naziv:** Aplikacija se nalozi offline iz cacha
- **Opis:** Ko ni omrezne povezave, SW vrne predpomnjeno razlicico strani `/`.
- **Koraki:**
  1. Prijavi se in pocakaj, da je SW aktiviran in cache napolnjen.
  2. V DevTools > Network odkljuci mrezno povezavo (Offline mode).
  3. Ponovno nalozi stran (`GET /`).
- **Pricakovan rezultat:** Stran se nalozi iz cacha - prikazje se HTML glavne aplikacije (zavihki Excel, Skener, Pregled). V zgornjem delu se prikaze rdeci `offline-banner` z napisom "Ni internetne povezave".
- **Prioriteta:** P0

### PWA-005: Offline banner ob izgubi povezave
- **ID:** PWA-005
- **Naziv:** Prikaz/skritje offline bannerja ob spremembi omrezja
- **Opis:** Element `#offlineBanner` se prikaze ob `offline` dogodku in skrije ob `online` dogodku brskalnika.
- **Koraki:**
  1. Na nalozeni strani odpri DevTools > Network.
  2. Preklopi v Offline nacin.
  3. Preveri prikaz bannerja.
  4. Preklopi nazaj v Online nacin.
  5. Preveri skritje bannerja.
- **Pricakovan rezultat:** Ob prehodu v offline se `#offlineBanner` dobi razred `visible` (rdec trak na vrhu z napisom "Ni internetne povezave"). Ob prehodu v online se razred `visible` odstrani in banner izgine.
- **Prioriteta:** P0

### PWA-006: SW preskok SSE streama
- **ID:** PWA-006
- **Naziv:** ServiceWorker ne predpomni SSE endpointa `/events/stream`
- **Opis:** SW ima pogoj `if (event.request.url.includes('/events/stream')) return;` - SSE zahtevki ne smejo iti skozi cache.
- **Koraki:**
  1. Prijavi se in preveri, da je SSE povezava vzpostavljena (EventSource na `/events/stream`).
  2. V DevTools > Network filtriraj zahtevke na `events/stream`.
  3. Preveri, da zahtevek ni serviran iz SW cacha (stolpec "Size" ne kaze "ServiceWorker").
  4. Pojdi offline in preveri obnasanje SSE.
- **Pricakovan rezultat:** SSE zahtevki vedno gredo neposredno na streznik, nikoli iz cacha. Offline SSE se preprosto prekine (ne vraca zastarelih podatkov).
- **Prioriteta:** P1

### PWA-007: POST zahtevki brez SW prestrezanja
- **ID:** PWA-007
- **Naziv:** SW ne prestreza POST zahtevkov
- **Opis:** SW ima pogoj `if (event.request.method !== 'GET') return;` - POST zahtevki (scan, confirm, upload) ne smejo biti predpomnjeni.
- **Koraki:**
  1. Prijavi se in nalozi Excel datoteko (POST `/upload-excel`).
  2. Izvedi skeniranje (POST `/scan`).
  3. V DevTools > Network preveri, da POST zahtevki niso oznaceni kot "ServiceWorker" v stolpcu virov.
  4. Pojdi offline in poskusi POST `/scan` - mora vrniti omrezno napako.
- **Pricakovan rezultat:** Noben POST zahtevek ni serviran iz SW cacha. Offline POST zahtevki takoj prejmejo napako (`fetch` reject), aplikacija prikaze toast "Napaka: ...".
- **Prioriteta:** P1

### PWA-008: PWA manifest in ikona
- **ID:** PWA-008
- **Naziv:** Manifest.json in ikona pravilno servirani
- **Opis:** Endpointa `GET /manifest.json` in `GET /icon-192.png` vrneta pravilne podatke za PWA instalacijo.
- **Koraki:**
  1. Odpri `GET /manifest.json` v brskalniku.
  2. Preveri polja: `name`, `short_name`, `start_url`, `display`, `icons`, `shortcuts`.
  3. Odpri `GET /icon-192.png` in preveri, da je slika pravilna velikost (192x192).
  4. V DevTools > Application > Manifest preveri, da ni opozoril.
- **Pricakovan rezultat:** Manifest vsebuje `name: "RFID Scanner"`, `short_name: "Scanner"`, `display: "standalone"`, `start_url: "/"`, `orientation: "portrait"`. Ikona je 192x192 PNG. Bliznjici ("Skener" -> `/?tab=scanner`, "Excel" -> `/?tab=excel`) so pravilne.
- **Prioriteta:** P1

### PWA-009: Namestitev PWA na napravo (Install prompt)
- **ID:** PWA-009
- **Naziv:** Brskalnik ponudi namestitev aplikacije
- **Opis:** Aplikacija izpolnjuje kriterije za PWA namestitev: ima manifest, SW, HTTPS, ikono.
- **Koraki:**
  1. Odpri aplikacijo v Chrome na Android napravi (ali Chrome Desktop z zastavico).
  2. Pocakaj, da se pojavi `beforeinstallprompt` dogodek ali ikona namestitve v naslovni vrstici.
  3. Klikni "Namesti" / "Add to Home Screen".
  4. Odpri nameeceno aplikacijo.
- **Pricakovan rezultat:** Brskalnik ponudi namestitev. Po namestitvi se aplikacija odpre v `standalone` nacinu (brez naslovne vrstice brskalnika). Barva statusne vrstice je `#0d1117`. Ikona na domaci strani je zelena krogla (192x192).
- **Prioriteta:** P2

### PWA-010: Health check endpoint
- **ID:** PWA-010
- **Naziv:** Health check vrne status baze in verzijo
- **Opis:** Endpoint `GET /health` (javno dostopen) vrne stanje aplikacije in podatkovne baze.
- **Koraki:**
  1. Posli `GET /health` brez avtentikacije.
  2. Preveri vsebino JSON odgovora.
  3. Ugasni bazo podatkov in ponovi zahtevek.
- **Pricakovan rezultat:** Ob zdravi bazi: `{"status": "healthy", "version": "7.4.0", "database": "connected", "timestamp": ...}` s HTTP 200. Ob nedosegljivi bazi: `{"status": "degraded", "database": "error"}` s HTTP 503.
- **Prioriteta:** P1

---

## 2. MULTI-USER (MU-001 do MU-010)

### MU-001: SSE povezava in registracija klienta
- **ID:** MU-001
- **Naziv:** SSE endpoint registrira in odjavi klienta
- **Opis:** Ob povezavi na `GET /events/stream` se klient registrira v `_client_queues`, ob prekinitvi se odjavi.
- **Koraki:**
  1. Prijavi se z uporabnikom A.
  2. Preveri `GET /events/status` - zabeleji stevilo klientov (N).
  3. Odpri drugo brskalnikovo okno z uporabnikom B in prijavi.
  4. Preveri `GET /events/status` ponovno.
  5. Zapri okno uporabnika B.
  6. Pocakaj 30 sekund in preveri `GET /events/status` ponovno.
- **Pricakovan rezultat:** Po prijavi B: stevilo klientov = N+1. Po zaprtju okna B: stevilo klientov se vrne na N. Endpoint `/events/status` vrne `{"clients": <stevilo>}`.
- **Prioriteta:** P0

### MU-002: SSE keepalive komentar
- **ID:** MU-002
- **Naziv:** SSE poslje keepalive po 25 sekundah neaktivnosti
- **Opis:** Ce 25 sekund ni nobenega dogodka, SSE poslje komentar `: keepalive\n\n` za preprecitev proxy timeout.
- **Koraki:**
  1. Prijavi se in odpri DevTools > Network > EventStream za `/events/stream`.
  2. Pocakaj 30 sekund brez skeniranja.
  3. Preveri prejete sporocila v SSE streamu.
- **Pricakovan rezultat:** Po priblizno 25 sekundah brskalnik prejme komentar keepalive. Povezava ostane odprta. Header `X-Accel-Buffering: no` preprecuje Nginx buffering.
- **Prioriteta:** P1

### MU-003: Socasno skeniranje dveh uporabnikov
- **ID:** MU-003
- **Naziv:** Dva uporabnika hkrati skenirata razlicna artikla
- **Opis:** Uporabnika A in B hkrati skenirata razlicne RFID nalepke; oba prejmeta SSE dogodke o potrditvi drugega.
- **Koraki:**
  1. Nalozi Excel z vsaj 10 artikli.
  2. Prijavi se z uporabnikom A na napravi 1 in z uporabnikom B na napravi 2.
  3. Hkrati posli POST `/confirm` z napravi 1 (garment_id=1) in z napravi 2 (garment_id=2).
  4. Preveri, da obe napravi prejmeta SSE dogodek `scan_confirmed`.
  5. Preveri `GET /stats` na obeh napravah.
- **Pricakovan rezultat:** Oba artikla sta oznacena kot `scanned`. Uporabnik A prejme toast "[B_ime] potrdil artikel" in obratno. Stevec skeniranih (`#scanCountBig`) se posodobi na obeh napravah. `GET /stats` vrne `green: 2`.
- **Prioriteta:** P0

### MU-004: Double-scan zascita med uporabniki
- **ID:** MU-004
- **Naziv:** Dva uporabnika hkrati potrdita isti artikel
- **Opis:** Ce uporabnika A in B skoraj hkrati kliceta POST `/confirm` za isti `garment_id`, samo en uspe (SQL pogoj `AND status != 'scanned'` + `rowcount` preverjanje).
- **Koraki:**
  1. Nalozi Excel z enim artiklom (garment_id=X).
  2. Hkrati (v 100ms razliki) posli POST `/confirm` z `garment_id=X` z obeh naprav.
  3. Preveri odgovora obeh zahtevkov.
  4. Preveri `GET /stats`.
- **Pricakovan rezultat:** En zahtevek vrne `{"success": true}`, drugi vrne `{"success": false, "already_scanned": true, "error": "Artikel je ze skeniran"}`. V bazi je artikel skeniran tocno enkrat. `GET /stats` vrne `green: 1`.
- **Prioriteta:** P0

### MU-005: SSE dogodek scan_undone propagacija
- **ID:** MU-005
- **Naziv:** Razveljavitev skeniranja se propagira vsem klientom
- **Opis:** Ko uporabnik A razveljavi skeniranje (POST `/undo`), uporabnik B prejme SSE dogodek `scan_undone`.
- **Koraki:**
  1. Uporabnik A potrdi artikel (POST `/confirm`).
  2. Preveri, da B prejme SSE `scan_confirmed`.
  3. Uporabnik A razveljavi (POST `/undo` z `garment_id`).
  4. Preveri, da B prejme SSE `scan_undone`.
- **Pricakovan rezultat:** Uporabnik B prejme SSE `{"type": "scan_undone", "garment_id": X, "by": "a@email.com", ...}`. Na napravi B se prikaze toast "[A_ime] razveljavil skeniranje" (vijolicna barva `#9b59b6`). Stevec se posodobi.
- **Prioriteta:** P1

### MU-006: SSE dogodek excel_uploaded propagacija
- **ID:** MU-006
- **Naziv:** Nalaganje Excela obvesti vse povezane klientte
- **Opis:** Ko uporabnik A nalozi Excel (POST `/upload-excel`), vsi SSE klienti prejmejo dogodek `excel_uploaded`.
- **Koraki:**
  1. Uporabnik B je prijavljen in ima odprto stran na zavihku Skener.
  2. Uporabnik A nalozi Excel datoteko (POST `/upload-excel?mode=replace`).
  3. Preveri SSE sporocilo na napravi B.
- **Pricakovan rezultat:** Uporabnik B prejme SSE `{"type": "excel_uploaded", "rows": N, "mode": "replace", ...}`. Na napravi B se pokaze toast "Excel nalozen (N vrstic)" (zelena barva). Statistika se samodejno osvezi (`refreshStats()` in `updateScanCounter()`).
- **Prioriteta:** P1

### MU-007: SSE dogodek data_changed za clear_all
- **ID:** MU-007
- **Naziv:** Brisanje vseh podatkov obvesti vse klientte
- **Opis:** Ko uporabnik A izbrise vse podatke (POST `/clear-all`), vsi drugi klienti prejmejo SSE `data_changed` z `action: clear_all`.
- **Koraki:**
  1. Nalozi Excel s podatki. Uporabnik B ima odprto stran.
  2. Uporabnik A klikne "Izbrisi vse podatke" in potrdi oba potrditvena dialoga (`confirm()`).
  3. Preveri SSE sporocilo in stanje na napravi B.
- **Pricakovan rezultat:** Uporabnik B prejme SSE `{"type": "data_changed", "action": "clear_all", ...}`. Toast "Vsi podatki izbrisani" (rdeca barva). Statistika se ponastavi na 0. `#noExcelMsg` se prikaze.
- **Prioriteta:** P1

### MU-008: Izolacija sej med uporabniki
- **ID:** MU-008
- **Naziv:** Pisskotki sej so izolirani med brskalniki
- **Opis:** Session token v cookie `session_token` je unikaten za vsakega uporabnika. Uporabnik A ne more dostopati do seje uporabnika B.
- **Koraki:**
  1. Prijavi se z uporabnikom A v brskalniku 1 - zabeleji cookie `session_token`.
  2. Prijavi se z uporabnikom B v brskalniku 2 - zabeleji cookie `session_token`.
  3. V brskalniku 1 zamenjaj cookie z vrednostjo iz brskalnika 2.
  4. Posli `GET /stats` v brskalniku 1.
- **Pricakovan rezultat:** Tokena sta razlicna. Po zamenjavi cookieja v brskalniku 1 se zahtevki izvedejo pod identiteto uporabnika B (`request.state.user` vsebuje podatke B). Operacije (scan, confirm) se belejijo pod B. Originalna seja A ni prizadeta.
- **Prioriteta:** P1

### MU-009: Socasna SSE ponovna povezava
- **ID:** MU-009
- **Naziv:** SSE reconnect z eksponentialnim backoffom
- **Opis:** Ko SSE povezava odpove, se klient samodejno ponovno poveze z narasajocim zamikom (1s, 2s, 4s, ... do 30s).
- **Koraki:**
  1. Prijavi se in preveri, da SSE teece (EventSource na `/events/stream`).
  2. Simuliraj prekinitev povezave (DevTools > Network Offline za 5 sekund).
  3. Ponovno vzpostavi povezavo.
  4. Preveri casovne zamike ponovnih poskusov v konzoli.
  5. Simuliraj daljsi izpad (60 sekund).
- **Pricakovan rezultat:** Po prvi prekinitvi: ponoven poskus po 1s. Naslednji: 2s, 4s, 8s, 16s, 30s (max). Po uspesni povezavi: `sseRetryDelay` se ponastavi na 1000. Po ponovni vzpostavitvi dogodki normalno tecejo.
- **Prioriteta:** P1

### MU-010: PG NOTIFY propagacija med workerji
- **ID:** MU-010
- **Naziv:** Dogodki se propagirajo cez vse Uvicorn workerje
- **Opis:** Vsak worker poganja svojo PG LISTEN nit na kanalu `scan_events`. Emit prek `pg_notify()` doseze vse workerje.
- **Koraki:**
  1. Zazeni aplikacijo z vec workerji: `uvicorn app.main:app --workers 4`.
  2. Prijavi se z 4 brskalniki (vsak potencialno na drugem workerju).
  3. V enem brskalniku potrdi artikel (POST `/confirm`).
  4. Preveri, da vsi 4 brskalniki prejmejo SSE dogodek.
- **Pricakovan rezultat:** Vsi 4 klienti (ne glede na worker) prejmejo SSE `scan_confirmed` v manj kot 2 sekundah. Vsak worker ima svojo nit `pg-listener` (daemon), ki poslusa na PG kanalu `scan_events`.
- **Prioriteta:** P0

---

## 3. ERROR HANDLING (ERR-001 do ERR-015)

### ERR-001: Napaka pri prijavi - napacno geslo
- **ID:** ERR-001
- **Naziv:** Prikaz napake ob napacnih prijavnih podatkih
- **Opis:** POST `/login` z napacnim geslom vrne napako in prikaze sporocilo v UI.
- **Koraki:**
  1. Odpri `GET /login`.
  2. Vnesi veljaven email in napacno geslo.
  3. Klikni gumb "Prijava" (`#loginBtn`).
- **Pricakovan rezultat:** Gumb prikazze "Preverjam..." med nalaganjem, nato se vrne na "Prijava". Element `#errorMsg` se prikaze z napisom "Napacna e-posta ali geslo" (rdece ozadje). Streznik vrne JSON `{"success": false, "error": "Napacna e-posta ali geslo"}`. Poskus se belezi v `rfid_scanner.login_attempts`.
- **Prioriteta:** P0

### ERR-002: Rate limiting prijave (brute-force zascita)
- **ID:** ERR-002
- **Naziv:** Blokada po 5 neuspesnih poskusih prijave
- **Opis:** Po 5 napacnih poskusih v 5 minutah z istega IP-ja se nadaljnji poskusi blokirajo (HTTP 429).
- **Koraki:**
  1. Posli 5x POST `/login` z napacnim geslom z istega IP.
  2. Posli 6. poskus z pravilnim geslom.
  3. Pocakaj 5 minut in poskusi znova.
- **Pricakovan rezultat:** Prvih 5 poskusov vrne 200 z `{"success": false}`. 6. poskus vrne HTTP 429 z `{"error": "Prevec poskusov. Pocakajte 5 minut."}`. Po 5 minutah se stanje ponastavi in prijava z pravilnimi podatki uspe.
- **Prioriteta:** P0

### ERR-003: Napaka ob praznem obrazcu prijave
- **ID:** ERR-003
- **Naziv:** Validacija praznih polj na login strani
- **Opis:** Klient prepreci posiljanje praznega email ali gesla se pred klicem API-ja.
- **Koraki:**
  1. Odpri `GET /login`.
  2. Pusti obe polji prazni in klikni "Prijava".
  3. Vnesi email brez gesla in klikni "Prijava".
  4. Vnesi geslo brez emaila in klikni "Prijava".
- **Pricakovan rezultat:** V vseh primerih se `#errorMsg` prikaze z napisom "Vnesi e-posto in geslo". Fetch klic na `/login` se NE izvede (klientska validacija v `doLogin()`).
- **Prioriteta:** P1

### ERR-004: Preusmeritev na login ob poteceni seji
- **ID:** ERR-004
- **Naziv:** 401 preusmeritev za nepooblascene zahtevke
- **Opis:** AuthMiddleware preveri `session_token` cookie. Ob neveljavnem tokenu se uporabnik preusmeri ali dobi 401.
- **Koraki:**
  1. Prijavi se uspesno.
  2. Izbrisi cookie `session_token` iz brskalnika.
  3. Poskusi dostopati do `GET /` (HTML zahtevek).
  4. Poskusi dostopati do `GET /stats` (JSON zahtevek z Accept: application/json).
- **Pricakovan rezultat:** HTML zahtevek: preusmeritev na `/login` (302 RedirectResponse). JSON zahtevek: HTTP 401 z `{"error": "Prijava je potrebna"}`. Fetch interceptor v JS ob statusu 401 naredi `window.location.href = '/login'`.
- **Prioriteta:** P0

### ERR-005: Slika prevelika za skeniranje (>10MB)
- **ID:** ERR-005
- **Naziv:** Zavrnitev prevelike slike na /scan
- **Opis:** POST `/scan` z datoteko vecjo od 10MB vrne napako brez OCR obdelave.
- **Koraki:**
  1. Pripravi JPEG sliko vecjo od 10MB.
  2. Posli POST `/scan` z datoteko.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Slika je prevelika (max 10MB).", "method": "rejected"}`. OCR se ne izvede. HTTP status 200 (napaka je v JSON, ne HTTP kodi).
- **Prioriteta:** P1

### ERR-006: Nepodprt format slike
- **ID:** ERR-006
- **Naziv:** Zavrnitev nepodprtega formata slike na /scan
- **Opis:** POST `/scan` z datoteko, ki ni JPEG/PNG/WebP, vrne napako.
- **Koraki:**
  1. Posli POST `/scan` z datoteko `test.gif` (content_type: `image/gif`).
  2. Posli POST `/scan` z datoteko `test.pdf` (content_type: `application/pdf`).
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Nepodprt format slike. Uporabite JPEG, PNG ali WebP.", "method": "rejected"}`.
- **Prioriteta:** P2

### ERR-007: Zamegljena slika - blur detekcija
- **ID:** ERR-007
- **Naziv:** Detekcija zamegljene slike pred OCR obdelavo
- **Opis:** POST `/scan` z zelo zamegljeno sliko vrne `blurry: true` brez klica OCR API-ja.
- **Koraki:**
  1. Poslikaj namerno zamegljeno RFID nalepko (premikanje med slikanjem).
  2. Posli sliko na POST `/scan`.
  3. Preveri prikaz v UI.
- **Pricakovan rezultat:** Odgovor vsebuje `{"blurry": true, "blur_score": <N>, "method": "blur_rejected"}`. UI prikaze vijolicni overlay z napisom "ZAMEGLJENA SLIKA" in "Slika ni dovolj ostra. Drzi telefon mirno in poskusi ponovno." Predvaja se `error` zvocni signal.
- **Prioriteta:** P1

### ERR-008: OCR ne zazna nobene kode
- **ID:** ERR-008
- **Naziv:** Prikaz sporocila ko OCR ne najde RFID podatkov
- **Opis:** Ce OCR vrne prazen rezultat (brez `serijska_rfid`, `sifra_artikla`, `koda_artikla`), se prikaze ustrezen UI.
- **Koraki:**
  1. Poslikaj naklcjucno povrsino brez RFID nalepke.
  2. Posli sliko na POST `/scan`.
  3. Preveri UI prikaz.
- **Pricakovan rezultat:** UI prikaze sivi okvir z "?" in "OCR ni zaznal nobene kode. Poskusi ponovno ali uporabi rocno iskanje." Predvaja se `error` zvocni signal. Rocno iskanje (`#manualSection`) postane vidno.
- **Prioriteta:** P1

### ERR-009: Omrezna napaka med skeniranjem (timeout)
- **ID:** ERR-009
- **Naziv:** Timeout pri /scan zahtevku po 30 sekundah
- **Opis:** Funkcija `fetchWithTimeout` prekine `/scan` zahtevek po 30000ms.
- **Koraki:**
  1. Upocasni omrezje na zelo pocasno povezavo (DevTools > Network > Slow 3G ali dlje).
  2. Poslikaj RFID nalepko in posli na skeniranje.
  3. Pocakaj, da pretece 30 sekund.
- **Pricakovan rezultat:** Po 30 sekundah se prikaze toast "Napaka: Cas je potekel (30s). Poskusi ponovno." (rdeca barva `#ff4757`). Predvaja se `error` zvocni signal. `#scanLoading` overlay se skrije. Kamera se povrne v zivo sliko.
- **Prioriteta:** P0

### ERR-010: Timeout pri /search in /confirm zahtevkih
- **ID:** ERR-010
- **Naziv:** Timeout pri iskanju (10s) in potrditvi (10s)
- **Opis:** Po uspesnem OCR se izvedeta klica `/search` (10s timeout) in `/confirm` (10s timeout).
- **Koraki:**
  1. Upocasni povezavo do podatkovne baze (simuliraj pocasen SQL).
  2. Poslikaj nalepko in pocakaj da OCR uspe.
  3. Preveri obnasanje ko `/search` ali `/confirm` ne odgovori v 10s.
- **Pricakovan rezultat:** Toast "Napaka: Cas je potekel (10s). Poskusi ponovno." se prikaze. Kamera se povrne. Scan overlay se zapre.
- **Prioriteta:** P1

### ERR-011: Iskanje brez iskalnega kriterija
- **ID:** ERR-011
- **Naziv:** POST /search brez query, sifra in koda vrne 400
- **Opis:** Endpoint `/search` zahteva vsaj enega od: `query`, `sifra_artikla`, `koda_artikla`.
- **Koraki:**
  1. Posli POST `/search` z `{"query": "", "sifra_artikla": "", "koda_artikla": ""}`.
- **Pricakovan rezultat:** HTTP 400 z `{"detail": "Vsaj en iskalni kriterij je potreben"}`.
- **Prioriteta:** P2

### ERR-012: Potrditev neobstojecega artikla
- **ID:** ERR-012
- **Naziv:** POST /confirm z neveljavnim garment_id
- **Opis:** Potrditev artikla, ki ne obstaja v bazi, vrne napako.
- **Koraki:**
  1. Posli POST `/confirm` z `{"garment_id": 999999}`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Artikel ne obstaja"}`. Baza se ne spremeni.
- **Prioriteta:** P1

### ERR-013: Nepodprt Excel format
- **ID:** ERR-013
- **Naziv:** Nalaganje ne-.xlsx datoteke na /upload-excel
- **Opis:** POST `/upload-excel` z datoteko, ki ni .xlsx, vrne napako.
- **Koraki:**
  1. Posli POST `/upload-excel` z datoteko `test.csv` (content_type: `text/csv`).
  2. Posli POST `/upload-excel` z datoteko `test.pdf`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Nepodprt format. Uporabite .xlsx datoteko."}`. Datoteka se ne shrani.
- **Prioriteta:** P1

### ERR-014: Prevelika Excel datoteka (>50MB)
- **ID:** ERR-014
- **Naziv:** Zavrnitev Excel datoteke vecje od 50MB
- **Opis:** POST `/upload-excel` z datoteko vecjo od MAX_EXCEL_SIZE (50MB) vrne napako.
- **Koraki:**
  1. Pripravi .xlsx datoteko vecjo od 50MB.
  2. Posli POST `/upload-excel`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Datoteka je prevelika (max 50MB)."}`. Zacasna datoteka se pocisti (unlink v `finally` bloku).
- **Prioriteta:** P2

### ERR-015: Globalni error handler za nepricakovane napake
- **ID:** ERR-015
- **Naziv:** Neobdelana izjema vrne 500 s prilagojenim sporocilom
- **Opis:** Globalni `unhandled_error_handler` ujame vse nepricakovane izjeme in vrne varno sporocilo.
- **Koraki:**
  1. Simuliraj strezniisko napako (npr. prekinitev povezave z bazo med zahtevkom).
  2. Preveri odgovor na klienta.
- **Pricakovan rezultat:** V produkciji: HTTP 500 z `{"success": false, "error": "Napaka streznika. Poskusite ponovno.", "code": "INTERNAL"}`. V razvoju: HTTP 500 z dejanskim opisom napake. V obeh primerih se napaka belezi z `logger.exception()`.
- **Prioriteta:** P0

---

## 4. PERFORMANCE (PERF-001 do PERF-010)

### PERF-001: Nalaganje velikega Excel-a (10.000+ vrstic)
- **ID:** PERF-001
- **Naziv:** Upload Excel z 10.000 vrsticami
- **Opis:** POST `/upload-excel` z veliko datoteko mora zakljuciti v razumnem casu.
- **Koraki:**
  1. Pripravi .xlsx datoteko z 10.000 vrsticami (GarmentsPerWearer format).
  2. Posli POST `/upload-excel?mode=replace`.
  3. Meri cas odgovora.
  4. Preveri `GET /stats` za pravilno stevilo.
- **Pricakovan rezultat:** Upload se zakljuci v manj kot 30 sekund. Odgovor vsebuje `total_rows: 10000`. `GET /stats` vrne `total: 10000, remaining: 10000`. Poraba RAM-a streznika ne preseeze 500MB.
- **Prioriteta:** P0

### PERF-002: Iskanje v veliki bazi (10.000 artiklov)
- **ID:** PERF-002
- **Naziv:** POST /search odzivni cas z 10.000 artikli
- **Opis:** Iskanje po RFID kodi v bazi z 10.000 zapisi mora biti hitro.
- **Koraki:**
  1. Nalozi Excel z 10.000 artikli.
  2. Posli 10x POST `/search` z razlicnimi RFID kodami.
  3. Meri porazdelitev odzivnih casov.
- **Pricakovan rezultat:** Povprecni odzivni cas `/search` je pod 200ms. P95 odzivni cas je pod 500ms. SQL poizvedbe z `LIKE` in `UPPER()` ne povzrocijo full table scan pri indeksiranih stolpcih.
- **Prioriteta:** P0

### PERF-003: Socasnih 10 skeniranj na sekundo
- **ID:** PERF-003
- **Naziv:** Obremenitev s 10 hkratnimi scan zahtevki
- **Opis:** 10 socasnih POST `/scan` zahtevkov ne povzroci degradacije.
- **Koraki:**
  1. Pripravi 10 razlicnih JPEG slik RFID nalepk.
  2. Hkrati posli 10 POST `/scan` zahtevkov (npr. z `ab` ali `locust`).
  3. Preveri, da vsi zahtevki prejmejo veljaven odgovor.
  4. Meri odzivne case.
- **Pricakovan rezultat:** Vsi zahtevki vrnejo JSON odgovor (ne 502/503). Odzivni casi so pod 15 sekund (OCR via GPT-4o). Noben zahtevek ne timeouta. RAM poraba ostane stabilna.
- **Prioriteta:** P1

### PERF-004: SSE s 50 povezanimi klienti
- **ID:** PERF-004
- **Naziv:** 50 hkratnih SSE povezav
- **Opis:** Server mora podpirati 50 socasnih SSE klientov brez degradacije.
- **Koraki:**
  1. Vzpostavi 50 SSE povezav na `/events/stream` (npr. s skriptom).
  2. Preveri `GET /events/status` - mora vrniti `{"clients": 50}`.
  3. Posli POST `/confirm` za artikel.
  4. Preveri, da vseh 50 klientov prejme dogodek.
  5. Meri cas propagacije.
- **Pricakovan rezultat:** Vseh 50 klientov prejme SSE dogodek v manj kot 2 sekundah. `asyncio.Queue(maxsize=50)` ne povzroci blokiranja. Poraba RAM-a na worker: pod 200MB. Keepalive komentarji se pravilno posiljajo vsem klientom.
- **Prioriteta:** P1

### PERF-005: Pregled strani s paginacijo (review)
- **ID:** PERF-005
- **Naziv:** GET /review odzivni cas z 5.000 skeniranimi artikli
- **Opis:** Paginiran pregled skeniranih/neznanih artiklov mora biti hiter.
- **Koraki:**
  1. Nalozi in skeniraj 5.000 artiklov.
  2. Posli `GET /review?page=1&per_page=50`.
  3. Posli `GET /review?page=100&per_page=50` (zadnja stran).
  4. Meri odzivne case.
- **Pricakovan rezultat:** Prva stran: pod 300ms. Zadnja stran (OFFSET 4950): pod 500ms. Odgovor vsebuje `green_total: 5000`, paginacija deluje pravilno.
- **Prioriteta:** P1

### PERF-006: Unscanned garments dropdown z 2.000 elementi
- **ID:** PERF-006
- **Naziv:** GET /unscanned-garments odziv in renderiranje
- **Opis:** Endpoint vrne do 2.000 neskeniranih artiklov; brskalnik jih mora hitro renderirati v `#dropdownList`.
- **Koraki:**
  1. Nalozi Excel z 2.000 artikli (noben ni skeniran).
  2. Odpri zavihek Skener in odpri "Rocno iskanje / popravek" (`#manualSection`).
  3. Meri cas od klika do prikaza seznama.
  4. Vnesi isklani niz v `#dropdownFilter` in meri cas filtriranja.
- **Pricakovan rezultat:** `GET /unscanned-garments` vrne odgovor v pod 500ms. Renderiranje 2.000 vrstic v DOM traja pod 1 sekundo. Filtriranje (klientsko z `Array.filter`) je takojsnje (<100ms). `LIMIT 2000` v SQL prepreci preobremenitev.
- **Prioriteta:** P2

### PERF-007: Nalaganje vec Excel datotek zapored
- **ID:** PERF-007
- **Naziv:** Upload 5 Excel datotek z nacinom append
- **Opis:** Uporabnik lahko izbere vec .xlsx datotek hkrati; prva gre v nacinu `excelUploadMode`, ostale v `append`.
- **Koraki:**
  1. Pripravi 5 .xlsx datotek, vsaka s 1.000 vrsticami.
  2. Izberi vseh 5 v `#excelInput` (multiple).
  3. Pocakaj na zakljucek nalaganja.
  4. Preveri `GET /stats`.
- **Pricakovan rezultat:** Vse datoteke se nalozijo zaporedno (for loop v JS). Skupni cas pod 60 sekund. Toast prikaze "Excel nalozen! 5000 novih vrstic iz 5 datotek." `GET /stats` vrne `total: 5000`. Duplikati se ustrezno preskocijo.
- **Prioriteta:** P2

### PERF-008: Session cache ucinkovitost
- **ID:** PERF-008
- **Naziv:** LRU session cache zmanjsa DB poizvedbe
- **Opis:** `_session_cache` (OrderedDict, max 200, TTL 60s) zmanjsa stevilo `get_session_user` DB klicev.
- **Koraki:**
  1. Prijavi se in zabeleji cas prvega zahtevka (cache miss - DB query).
  2. Posli 100 zaporednih zahtevkov v 30 sekundah (znotraj TTL).
  3. Preveri stevilo DB poizvedb za sejo (logiraj).
  4. Pocakaj 61 sekund in posli nov zahtevek.
- **Pricakovan rezultat:** Prvic: DB poizvedba. Naslednjih 99 zahtevkov: iz cacha (0 DB poizvedb za sejo). Po 61 sekundah: ponovna DB poizvedba (TTL potekel). Cache vsebuje max 200 vnosov (LRU eviction).
- **Prioriteta:** P2

### PERF-009: Strezniski zagonski cas
- **ID:** PERF-009
- **Naziv:** Cas od zagona do pripravljenosti aplikacije
- **Opis:** Startup sekvenca: `init_pool`, `init_openai`, `init_schema`, `init_default_user`, `cleanup_expired_sessions`, `cleanup_old_files`, `start_listener`.
- **Koraki:**
  1. Ustavi aplikacijo.
  2. Zazeni `uvicorn app.main:app` in meri cas do "Startup complete" loga.
  3. Takoj po zagonu posli `GET /health`.
- **Pricakovan rezultat:** Startup se zakljuci v manj kot 10 sekund. `GET /health` vrne `{"status": "healthy"}` takoj po zagonu. PG LISTEN nit je aktivna. Periodicno ciscenje sej je zagnano.
- **Prioriteta:** P2

### PERF-010: Batch confirm zmogljivost
- **ID:** PERF-010
- **Naziv:** POST /batch-confirm z 100 artikli
- **Opis:** Batch potrjevanje uporabi eno transakcijo za vec artiklov.
- **Koraki:**
  1. Nalozi Excel z 200 artikli.
  2. Posli POST `/batch-confirm` z `{"items": [...]}` za 100 artiklov.
  3. Meri cas odgovora.
  4. Preveri `GET /stats`.
- **Pricakovan rezultat:** Odgovor v pod 2 sekundah. `{"confirmed": 100}`. Vse spremembe v eni DB transakciji (atomarno). `GET /stats` vrne `green: 100, remaining: 100`. Ob napaki pri enem artiklu se ostali vseeno potrdijo (delni uspeh).
- **Prioriteta:** P1

---

## 5. MOBILE / RESPONSIVE (MOB-001 do MOB-010)

### MOB-001: Prikaz na majhnem zaslonu (375x667 - iPhone SE)
- **ID:** MOB-001
- **Naziv:** Razporeditev elementov na iPhone SE zaslonu
- **Opis:** Aplikacija se pravilno prikaze na 375px sirokem zaslonu. Zavihki, kamera, gumbi so dostopni.
- **Koraki:**
  1. Odpri aplikacijo v Chrome DevTools z naprave "iPhone SE" (375x667).
  2. Preveri zavihek Excel: gumbi "Zamenjaj vse" / "Dodaj k obstojecim" se prilagodijo.
  3. Preveri zavihek Skener: kamera, gumb SCAN, kontrole.
  4. Preveri zavihek Pregled: paginacija, elementi seznama.
- **Pricakovan rezultat:** Vsi elementi so vidni brez horizontalnega drsenja. Navigacijski zavihki (`.tabs`) so fiksni na dnu z `padding-bottom: var(--safe-bottom)`. `.camera-container` visina je `clamp(240px, ..., 440px)`. Gumb SCAN (`.btn-capture`, 72x72px) je centriran. `.stats-bar` se prelomi (`flex-wrap: wrap` pod 600px).
- **Prioriteta:** P0

### MOB-002: Prikaz na tablici (768x1024 - iPad)
- **ID:** MOB-002
- **Naziv:** Razporeditev na iPad zaslonu
- **Opis:** Na vecjem zaslonu se vsebina prilagodi z `max-width: 800px; margin: 0 auto`.
- **Koraki:**
  1. Odpri aplikacijo v Chrome DevTools z naprave "iPad" (768x1024).
  2. Preveri, da je vsebina centrirana in ne raztegnjena cez celoten zaslon.
  3. Preveri kamero, overlay-e, nastavitve panel.
- **Pricakovan rezultat:** `.tab-content` ima `max-width: 800px` in je centriran. Kamera zaseeda vec prostora (visji `clamp`). Match kartice (`match-info`) imajo vodoravno razporeditev (ne vertikalno). Settings panel (`.settings-panel`, 280px) se pravilno odpre z desne.
- **Prioriteta:** P1

### MOB-003: Dotik gumba SCAN z vizualnim odzivom
- **ID:** MOB-003
- **Naziv:** Touch feedback na SCAN gumbu
- **Opis:** Gumb `.btn-capture` ima `active` stanje s pomanjsanjem (scale) in okrepljenim sencenjem.
- **Koraki:**
  1. Odpri aplikacijo na mobilni napravi ali emulatorju.
  2. Tapni gumb SCAN (`#captureBtn`).
  3. Opazuj vizualni odziv med dotikom.
- **Pricakovan rezultat:** Ob dotiku: `transform: scale(0.92)` in `box-shadow: 0 0 30px rgba(0,212,255,0.5)`. Gumb reagira brez zakasnitve (` -webkit-tap-highlight-color: transparent` na zavihkih). Po dotiku se zgrabi slika iz kamere in zacne OCR obdelava.
- **Prioriteta:** P1

### MOB-004: Kamera z zadnjo leco (facingMode: environment)
- **ID:** MOB-004
- **Naziv:** Kamera se odpre z zadnjo leco na mobilni napravi
- **Opis:** `getUserMedia` zahteva `facingMode: 'environment'` za zadnjo kamero.
- **Koraki:**
  1. Odpri aplikacijo na mobilni napravi s sprednjo in zadnjo kamero.
  2. Dovoli dostop do kamere.
  3. Preveri, katera kamera je aktivna.
- **Pricakovan rezultat:** Aktivira se zadnja kamera (environment). Resolucija je do `1920x1080` (ideal). Video element (`#video`) zapolni `.camera-container` z `object-fit: cover`. Scan guide okvir (`.scan-guide`) je pravilno pozicioniran (25% od vrha, 8% od leve, 84% sirina, 50% visina).
- **Prioriteta:** P0

### MOB-005: Svetilka (torch) na mobilni napravi
- **ID:** MOB-005
- **Naziv:** Vklop/izklop bliskavice kamere
- **Opis:** Gumb `#torchBtn` se prikaze samo na napravah s podporo za `torch`. Preklapljanje s `track.applyConstraints`.
- **Koraki:**
  1. Odpri aplikacijo na telefonu z bliskavico.
  2. Pocakaj 1 sekundo (setTimeout v `checkTorchSupport`).
  3. Preveri, ali se prikaze gumb z bliskavico (`#torchBtn`).
  4. Tapni gumb - preveri, da se bliskavica vklopi.
  5. Tapni ponovno - preveri izklop.
- **Pricakovan rezultat:** Gumb se prikaze le, ce kamera podpira torch (`getCapabilities().torch === true`). Ob vklopu: gumb spremeni barvo na `#00c853` (zelena). Ob izklopu: barva nazaj na `#ffa502` (oranzna). Bliskavica sveti neprekinjeno med snemanjem.
- **Prioriteta:** P2

### MOB-006: Orientacija portrait in landscape
- **ID:** MOB-006
- **Naziv:** Aplikacija deluje v obeh orientacijah
- **Opis:** Manifest doloca `orientation: portrait`, vendar mora UI delovati tudi v landscape (ce uporabnik obrne napravo).
- **Koraki:**
  1. Odpri aplikacijo v portrait nacinu na telefonu.
  2. Obrni napravo v landscape.
  3. Preveri razporeditev: kamera, gumbi, zavihki, nastavitve.
  4. Izvedi skeniranje v landscape nacinu.
- **Pricakovan rezultat:** V portrait: normalna razporeditev. V landscape: kamera je nizja (clamp omeji visino), zavihki ostanejo na dnu, vsebina je scrollable. Skeniranje deluje normalno - slika se pravilno izreze iz video feedda glede na GUIDE koordinate.
- **Prioriteta:** P2

### MOB-007: Safe area insets (iPhone z notch)
- **ID:** MOB-007
- **Naziv:** Upostevanje safe-area-inset na iPhone X+
- **Opis:** CSS spremenljivka `--safe-bottom: env(safe-area-inset-bottom, 0px)` zagotavlja, da navigacija ni prekrita z home indikatorjem.
- **Koraki:**
  1. Odpri aplikacijo na iPhone X ali novejsem (ali emulator z notch).
  2. Preveri spodnji del - zavihki ne smejo biti prekriti.
  3. Preveri zgornji del - toast sporocila upostevajo `env(safe-area-inset-top, 12px)`.
- **Pricakovan rezultat:** Navigacijski zavihki (`.tabs`) imajo `padding: 4px 0 var(--safe-bottom) 0` - dodaten prostor na dnu. Toast container (`.toast-container`) ima `top: env(safe-area-inset-top, 12px)`. Vsebina (`padding-bottom: 80px`) ne prekriva zavihkov. Meta tag `apple-mobile-web-app-status-bar-style: black-translucent` je prisoten.
- **Prioriteta:** P1

### MOB-008: WakeLock za preprecitev izklopa zaslona
- **ID:** MOB-008
- **Naziv:** Screen WakeLock aktiven med skeniranjem
- **Opis:** Na zavihku Skener se zahteva `navigator.wakeLock.request('screen')` za preprecitev izklopa zaslona.
- **Koraki:**
  1. Odpri zavihek Skener.
  2. Preveri, da je WakeLock aktiven (DevTools ali logiranje `wakeLockSentinel`).
  3. Preklopi na zavihek Excel.
  4. Preveri, da se WakeLock sprosti (`releaseWakeLock()`).
  5. Preklopi nazaj na Skener.
- **Pricakovan rezultat:** Ob prikazu Skener zavihka: `requestWakeLock()` se klice, `wakeLockSentinel !== null`. Ob prehodu na Excel/Pregled: `releaseWakeLock()` se klice, `wakeLockSentinel = null`. Zaslon ne ugasne med aktivnim skeniranjem.
- **Prioriteta:** P1

### MOB-009: Vibracija in zvok ob skeniranju
- **ID:** MOB-009
- **Naziv:** Hapticni in zvocni feedback na mobilni napravi
- **Opis:** Funkcija `playBeep()` predvaja zvok (AudioContext) in vibrira (navigator.vibrate) glede na tip rezultata.
- **Koraki:**
  1. Preveri, da sta nastavitvi "Zvok" (`#toggleSound`) in "Vibracija" (`#toggleVibration`) vklopljeni.
  2. Skeniraj nalepko, ki se uspesno potrdi (success).
  3. Skeniraj nalepko, ki je ze skenirana (warning).
  4. Skeniraj nalepko brez zadetka (error).
  5. Izkljuci zvok v nastavitvah in ponovi.
- **Pricakovan rezultat:** Success: kratka vibracija (100ms), dvotoncni zvok (660Hz -> 880Hz). Warning: dvojna vibracija ([100,50,100]ms), padajoci zvok (440Hz -> 330Hz). Error: dolga dvojna vibracija ([200,100,200]ms), globok zvok (330Hz -> 200Hz). Z izklopljenim zvokom: brez AudioContext klicev, vibracija se ohranja ce je vklopljena. Nastavitve se hranijo v `localStorage` (kljuci: `sound`, `vibration`).
- **Prioriteta:** P1

### MOB-010: Nastavitve panel na mobilnem zaslonu
- **ID:** MOB-010
- **Naziv:** Hamburger meni in nastavitve panel na dotik
- **Opis:** Klik na hamburger ikono (`.hamburger`) odpre `.settings-panel` z animacijo z desne (right: -300px -> 0). Overlay `.settings-overlay` zakrije ozadje.
- **Koraki:**
  1. Tapni hamburger ikono (zgornji desni kot, `&#9776;`).
  2. Preveri, da se panel odpre z animacijo.
  3. Preveri vsebino: Zvok toggle, Vibracija toggle, RFID citalnik toggle, OCR Model izbira (GPT-4o/4o-mini/4.1-mini/4.1), Odjava gumb.
  4. Tapni overlay (zunaj panela) za zaprtje.
  5. Odpri panel in tapni X gumb (`.settings-close`) za zaprtje.
- **Pricakovan rezultat:** Panel (280px siroko) se odpre z `transition: right 0.3s`. Overlay (`.settings-overlay`) se prikaze s polprozornim ozadjem. Klik na overlay pokliece `toggleSettings()` in zapre panel. OCR model izbira: izbrani model dobi razred `selected` in modro obrobo, `localStorage` kljuc `ocrModel` se posodobi. Odjava gumb poslje POST `/logout` in preusmeri na `/login`.
- **Prioriteta:** P1
