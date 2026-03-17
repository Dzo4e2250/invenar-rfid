# E2E Testni primeri - Del 3: Statistika, Pregled, Izvoz, Upravljanje podatkov

**Aplikacija:** RFID Scanner (Lindstrom)
**Verzija dokumenta:** 1.0
**Datum:** 2026-02-24
**Avtor:** QA (avtomatizirano)

---

## 1. STATISTIKA & NADZORNA PLOSCA (STAT-001 do STAT-015)

Vsi testi se nanasajo na zavihek "Excel", endpoint `GET /stats` in frontend elemente
`#excelStats`, `#statTotal`, `#statGreen`, `#statRed`, `#statRemaining`,
`#progressGreen`, `#progressRed`, `#progressText`, `#mismatchAlert`.

---

### STAT-001: Prikaz statistike po nalaganju Excel datoteke
**Prioriteta:** P0
**Opis:** Po uspesnem nalaganju Excel datoteke se prikazejo stevci v stats-bar.
**Koraki:**
1. Odpri zavihek "Excel".
2. Nalozi veljavno `.xlsx` datoteko z npr. 100 vrsticami (mode=replace).
3. Pocakaj na toast "Excel nalozen! 100 novih vrstic."
4. Preveri prikaz sekcije `#excelStats`.
**Pricakovan rezultat:** Element `#excelStats` je viden (`display:block`). Element `#noExcelMsg` je skrit. `#statTotal` prikazuje 100, `#statGreen` prikazuje 0, `#statRed` prikazuje 0, `#statRemaining` prikazuje 100.

---

### STAT-002: Statistika - stevec "Skupaj" (total) pravilno odraza bazo
**Prioriteta:** P0
**Opis:** Stevec "Skupaj" ustreza vrednosti `total` iz `GET /stats`.
**Koraki:**
1. Nalozi Excel s 50 vrsticami.
2. Poklici `GET /stats` in preveri polje `total`.
3. Preveri prikaz `#statTotal` na UI.
**Pricakovan rezultat:** `GET /stats` vrne `{"total": 50, ...}`. Na UI je `#statTotal` enak 50.

---

### STAT-003: Stevec "Skenirano" (green) se posodobi po potrditvi skeniranja
**Prioriteta:** P0
**Opis:** Ko se garment potrdi (status = 'scanned'), se `#statGreen` poveca za 1.
**Koraki:**
1. Nalozi Excel s 10 vrsticami (vsi status 'unscanned').
2. Izvedi skeniranje enega artikla in potrdi (POST /confirm).
3. Pocakaj na SSE event `scan_confirmed` ali osvezi stats.
4. Preveri `#statGreen`.
**Pricakovan rezultat:** `#statGreen` prikazuje 1. `#statRemaining` prikazuje 9. `GET /stats` vrne `green: 1`.

---

### STAT-004: Stevec "Neznano" (red) se posodobi po dodajanju neznanega
**Prioriteta:** P0
**Opis:** Ko se doda neznani artikel (POST /add-unknown), se `#statRed` in `#unknownCount` posodobita.
**Koraki:**
1. Nalozi Excel z 10 vrsticami.
2. Skeniraj RFID kodo, ki ne obstaja v bazi (npr. via RFID citalnik).
3. Pocakaj na toast "Ni zadetka - dodano kot neznano".
4. Preveri `#statRed` in `#unknownCount`.
**Pricakovan rezultat:** `#statRed` in `#unknownCount` oba prikazujeta 1. `GET /stats` vrne `red: 1`.

---

### STAT-005: Stevec "Ostalo" (remaining) se pravilno zmanjsuje
**Prioriteta:** P0
**Opis:** Stevec remaining = total - green - red se pravilno zmanjsuje po skeniranju.
**Koraki:**
1. Nalozi Excel s 20 vrsticami (remaining = 20).
2. Potrdi 5 artiklov (POST /confirm za vsak artikel).
3. Dodaj 2 neznana artikla (POST /add-unknown).
4. Preveri `#statRemaining`.
**Pricakovan rezultat:** `GET /stats` vrne `remaining: 13` (20 - 5 - 2 unknown = 13 unscanned... neznani se dodajo, remaining je se vedno 13 od originalnih). Dejansko: remaining = COUNT WHERE status='unscanned' = 15, ker unknown ni unscanned. `#statRemaining` prikazuje 15.

---

### STAT-006: Progress bar - zeleni del prikazuje procent skeniranih
**Prioriteta:** P1
**Opis:** Element `#progressGreen` ima width enak `(green/total*100)%`.
**Koraki:**
1. Nalozi Excel z 10 vrsticami.
2. Potrdi 3 artikle.
3. Preveri `#progressGreen` style.width.
**Pricakovan rezultat:** `#progressGreen` ima `width: 30%`. `#progressText` prikazuje "30% skenirano".

---

### STAT-007: Progress bar - rdeci del prikazuje procent neznanih
**Prioriteta:** P1
**Opis:** Element `#progressRed` ima width enak `(red/total*100)%`.
**Koraki:**
1. Nalozi Excel z 20 vrsticami.
2. Dodaj 4 neznane artikle.
3. Preveri `#progressRed` style.width.
**Pricakovan rezultat:** `#progressRed` ima `width: 20%`.

---

### STAT-008: Mismatch alert - prikaz opozorila ob neujemanju OCR/Excel
**Prioriteta:** P0
**Opis:** Ko `GET /stats` vrne `mismatches > 0`, se prikaze `#mismatchAlert` z rumenim ozadjem.
**Koraki:**
1. Nalozi Excel z 10 vrsticami.
2. Potrdi artikel s POST /confirm, kjer `ocr_rfid` se razlikuje od `rfid_code` v bazi (case-insensitive primerjava `UPPER(ocr_rfid) != UPPER(rfid_code)`).
3. Osvezi statistiko (refreshStats).
4. Preveri `#mismatchAlert` vidnost.
**Pricakovan rezultat:** `#mismatchAlert` je viden (`display: block`). `#mismatchText` prikazuje "1 neujemanj OCR / Excel".

---

### STAT-009: Mismatch alert - skrit ko ni neujemanj
**Prioriteta:** P1
**Opis:** Ko je `mismatches == 0`, je `#mismatchAlert` skrit.
**Koraki:**
1. Nalozi Excel z 5 vrsticami.
2. Potrdi vse artikle s pravilnim OCR (ocr_rfid == rfid_code).
3. Preveri `#mismatchAlert`.
**Pricakovan rezultat:** `#mismatchAlert` ima `display: none`.

---

### STAT-010: SSE real-time posodobitev statistike ob skeniranju drugega uporabnika
**Prioriteta:** P0
**Opis:** Ko drug uporabnik potrdi skeniranje, SSE event `scan_confirmed` sprozi `updateScanCounter()`.
**Koraki:**
1. Uporabnik A odpre aplikacijo in nalozi Excel.
2. Uporabnik B na drugi napravi potrdi skeniranje artikla.
3. Preveri, da se na napravi A pojavi toast (npr. "user potrdil artikel").
4. Preveri, da se `#scanCountBig` posodobi.
**Pricakovan rezultat:** Na napravi A se prikaze toast z imenom uporabnika B. `#scanCountBig` se posodobi brez rocnega osvezeveanja.

---

### STAT-011: SSE real-time posodobitev ob `data_changed` eventu
**Prioriteta:** P1
**Opis:** SSE event `data_changed` sprozi `refreshStats()`, `updateScanCounter()` in `loadScanHistory()`.
**Koraki:**
1. Uporabnik A ima odprto aplikacijo z nalozenimi podatki.
2. Uporabnik B izvede `POST /clear-unknowns`.
3. Na napravi A preveri, da se SSE event `data_changed` (action: clear_unknowns) obdela.
**Pricakovan rezultat:** Na napravi A se prikaze toast "Neznani vnosi izbrisani". Statistike se samodejno osvezijo.

---

### STAT-012: SSE real-time posodobitev ob `excel_uploaded` eventu
**Prioriteta:** P1
**Opis:** SSE event `excel_uploaded` sprozi `refreshStats()` in prikazuje toast.
**Koraki:**
1. Uporabnik A ima odprto aplikacijo.
2. Uporabnik B nalozi Excel datoteko z 200 vrsticami.
3. Na napravi A preveri SSE odziv.
**Pricakovan rezultat:** Na napravi A se prikaze toast "Excel nalozen (200 vrstic)". Statistike se samodejno osvezijo.

---

### STAT-013: Statistika - prazna baza (loaded: false)
**Prioriteta:** P1
**Opis:** Ko baza nima podatkov, `GET /stats` vrne `loaded: false` in prikaze se `#noExcelMsg`.
**Koraki:**
1. Izbrisi vse podatke (POST /clear-all).
2. Odpri zavihek Excel.
3. Preveri `GET /stats` in UI elemente.
**Pricakovan rezultat:** `GET /stats` vrne `{"total":0,"green":0,"red":0,"remaining":0,"mismatches":0,"loaded":false}`. `#excelStats` je skrit. `#noExcelMsg` je viden z besedilom "Nalozi GarmentsPerWearer Excel datoteko za zacetek dela."

---

### STAT-014: SSE reconnect po prekinitvi povezave
**Prioriteta:** P2
**Opis:** SSE se po prekinitvi samodejno ponovno poveze z eksponentnim cakanjem (1s, 2s, 4s... do 30s).
**Koraki:**
1. Odpri aplikacijo in preveri da je SSE povezan (`/events/stream`).
2. Simuliraj prekinitev omrezne povezave (offline nacin).
3. Pocakaj na `evtSrc.onerror` dogodek.
4. Ponovno vzpostavi povezavo.
**Pricakovan rezultat:** SSE se ponovno poveze. `sseRetryDelay` narasca: 1000 -> 2000 -> 4000 itd., max 30000ms. Po uspesni ponovni povezavi se `sseRetryDelay` ponastavi na 1000.

---

### STAT-015: Statistika - konsistentnost zeleno + rdece + ostalo = skupaj
**Prioriteta:** P0
**Opis:** Vsota `green + red + remaining` mora vedno biti enaka `total` (za originalne garmente).
**Koraki:**
1. Nalozi Excel z 50 vrsticami.
2. Potrdi 15 artiklov, dodaj 5 neznanih.
3. Poklici `GET /stats`.
4. Preveri, da `green + red + remaining == total`.
**Pricakovan rezultat:** Opomba: neznani (unknown) se dodajo kot novi zapisi, zato total naraste. `green(15) + red(5) + remaining(35) = total(55)`. Vsi stevci so nenegativni.

---

## 2. PREGLED / INVENTURA (REV-001 do REV-020)

Vsi testi se nanasajo na zavihek "Pregled skeniranih" (review-tab),
endpoint `GET /review?page=X&per_page=Y` in frontend funkcijo `loadReview(page)`.

---

### REV-001: Prikaz zelenih (skeniranih) vrstic v pregledu
**Prioriteta:** P0
**Opis:** Po skeniranju artiklov se ti prikazejo v sekciji "Skenirano (zeleno)" z RFID kodo, osebo in ID-jem.
**Koraki:**
1. Nalozi Excel z 10 vrsticami in potrdi 3 artikle.
2. Odpri zavihek "Pregled skeniranih".
3. Klikni gumb "Osvezi".
4. Preveri vsebino `#reviewContent`.
**Pricakovan rezultat:** Prikaze se naslov "Skenirano (zeleno): 3". Za vsak artikel: element `.review-item.green` z `ri-rfid` (RFID koda), `ri-name` (oseba), `badge-row` (IDxx).

---

### REV-002: Prikaz rdecih (neznanih) vrstic v pregledu
**Prioriteta:** P0
**Opis:** Neznani artikli se prikazejo v sekciji "Neznano (rdece)".
**Koraki:**
1. Nalozi Excel in dodaj 2 neznana artikla.
2. Odpri zavihek "Pregled skeniranih" in osvezi.
**Pricakovan rezultat:** Prikaze se naslov "Neznano (rdece): 2". Za vsak vnos: element `.review-item.red` z `ri-rfid` in `ri-name`.

---

### REV-003: Privzeta paginacija - stran 1, 50 vnosov na stran
**Prioriteta:** P0
**Opis:** Privzeti parametri so `page=1, per_page=50`.
**Koraki:**
1. Nalozi Excel z 80 vrsticami in potrdi vseh 80.
2. Odpri pregled.
3. Preveri klic na `GET /review?page=1&per_page=50`.
**Pricakovan rezultat:** Odgovor vsebuje `page: 1, per_page: 50`. Polje `green` vsebuje 50 vnosov. `green_total` je 80. Prikazejo se navigacijski gumbi.

---

### REV-004: Navigacija na naslednjo stran
**Prioriteta:** P0
**Opis:** Klik na gumb "Naslednja" nalozi naslednjo stran.
**Koraki:**
1. Nalozi Excel z 80 skeniranimi vrsticami.
2. Odpri pregled (stran 1 od 2).
3. Klikni gumb "Naslednja".
**Pricakovan rezultat:** Klic na `GET /review?page=2&per_page=50`. Prikaze se preostalih 30 vnosov. Gumb "Prejsnja" je viden. Gumb "Naslednja" ni viden (ker je zadnja stran).

---

### REV-005: Navigacija na prejsnjo stran
**Prioriteta:** P1
**Opis:** Klik na gumb "Prejsnja" nalozi prejsnjo stran.
**Koraki:**
1. Na pregledu pojdi na stran 2.
2. Klikni gumb "Prejsnja".
**Pricakovan rezultat:** Klic na `GET /review?page=1&per_page=50`. Prikazana je stran 1. Gumb "Prejsnja" ni viden (ker smo na prvi strani).

---

### REV-006: Oznaka strani v naslovu zelene sekcije
**Prioriteta:** P1
**Opis:** Naslov zelene sekcije vkljucuje stevilko strani v formatu "Skenirano (zeleno): X (stran Y/Z)".
**Koraki:**
1. Nalozi 80 skeniranih artiklov.
2. Odpri pregled.
**Pricakovan rezultat:** Naslov: "Skenirano (zeleno): 80 (stran 1/2)". Na strani 2: "Skenirano (zeleno): 80 (stran 2/2)".

---

### REV-007: Prikaz neujemanja (mismatch) v zeleni vrstici
**Prioriteta:** P0
**Opis:** Ce `ocr_rfid != rfid_code` (case-insensitive), se vrstica oznaci z oranznim robom in prikazom OCR vrednosti.
**Koraki:**
1. Nalozi Excel z vrstico RFID "AABB00CC11DD22EE".
2. Potrdi artikel z OCR vrednostjo "AABB00CC11DD22FF" (razlika v zadnjem znaku).
3. Odpri pregled.
**Pricakovan rezultat:** Vrstica ima `borderLeft: 4px solid #ffa502` in `background: rgba(255,165,2,0.1)`. Dodan je span z besedilom "OCR: AABB00CC11DD22FF". Polje `mismatch: true` v JSON odgovoru.

---

### REV-008: Opozorilni banner za neujemanja na vrhu pregleda
**Prioriteta:** P0
**Opis:** Ko `data.mismatches > 0`, se na vrhu pregleda prikaze oranzni opozorilni div.
**Koraki:**
1. Ustvari vsaj 1 mismatch (OCR != Excel RFID).
2. Odpri pregled.
**Pricakovan rezultat:** Prikaze se div z besedilom "OPOZORILO: 1 neujemanj OCR / Excel" in opisom "Oranzno oznacene vrstice imajo razliko med OCR prebranim in originalnim podatkom."

---

### REV-009: Pregled brez podatkov - prazna baza
**Prioriteta:** P1
**Opis:** Ko v bazi ni podatkov, se prikaze poziv za nalaganje Excel datoteke.
**Koraki:**
1. Izbrisi vse podatke.
2. Odpri zavihek "Pregled skeniranih".
**Pricakovan rezultat:** `GET /review` vrne `loaded: false`. V `#reviewContent` se prikaze div z class `no-excel-msg` in besedilom "Nalozi Excel datoteko v zavihku Excel."

---

### REV-010: Pregled brez skeniranj - podatki nalozeni, nic skeniranega
**Prioriteta:** P1
**Opis:** Ko so podatki nalozeni, a ni skeniranj, se prikaze sporocilo "Se ni skeniranih vrstic."
**Koraki:**
1. Nalozi Excel z 10 vrsticami (nobena skenirana).
2. Odpri pregled.
**Pricakovan rezultat:** V `#reviewContent` se prikaze div z class `empty-state` in besedilom "Se ni skeniranih vrstic."

---

### REV-011: Sortiranje zelenih vrstic po scanned_at DESC
**Prioriteta:** P1
**Opis:** Zelene vrstice so sortirane po casu skeniranja, najnovejse najprej.
**Koraki:**
1. Nalozi Excel in potrdi artikle A (ob 10:00), B (ob 10:05), C (ob 10:10).
2. Odpri pregled.
**Pricakovan rezultat:** Vrstni red v sekciji zelenih: C, B, A (najnovejsi najprej). SQL: `ORDER BY scanned_at DESC`.

---

### REV-012: Sortiranje rdecih vrstic po scanned_at DESC
**Prioriteta:** P2
**Opis:** Rdece (neznane) vrstice so prav tako sortirane po casu vnosa, najnovejse najprej.
**Koraki:**
1. Dodaj neznane artikle X (ob 10:00), Y (ob 10:05).
2. Odpri pregled.
**Pricakovan rezultat:** Vrstni red v sekciji rdecih: Y, X.

---

### REV-013: Validacija parametra page (minimalna vrednost 1)
**Prioriteta:** P2
**Opis:** Endpoint zavrne zahtevo z `page < 1`.
**Koraki:**
1. Poklici `GET /review?page=0&per_page=50`.
**Pricakovan rezultat:** HTTP 422 Validation Error. Parameter `page` ima `ge=1`.

---

### REV-014: Validacija parametra per_page (razpon 10-200)
**Prioriteta:** P2
**Opis:** Endpoint zavrne zahtevo z `per_page` izven dovoljenega razpona.
**Koraki:**
1. Poklici `GET /review?page=1&per_page=5`.
2. Poklici `GET /review?page=1&per_page=250`.
**Pricakovan rezultat:** Oba klica vrneta HTTP 422 Validation Error. Parameter `per_page` ima `ge=10, le=200`.

---

### REV-015: Zelena vrstica prikazuje article_num ko je na voljo
**Prioriteta:** P2
**Opis:** V JSON odgovoru `green[]` je vkljuceno polje `article_num`.
**Koraki:**
1. Nalozi Excel z artikli, ki imajo article_num (npr. "1L7323").
2. Potrdi enega in odpri pregled.
**Pricakovan rezultat:** V JSON odgovoru vsak zeleni vnos vsebuje `article_num: "1L7323"`.

---

### REV-016: Racunanje skupnih strani iz max(green_total, red_total)
**Prioriteta:** P1
**Opis:** Skupno stevilo strani je `ceil(max(green_total, red_total) / per_page)`.
**Koraki:**
1. Nalozi Excel, potrdi 30 artiklov in dodaj 70 neznanih.
2. Odpri pregled s per_page=50.
**Pricakovan rezultat:** `totalPages = ceil(max(30, 70) / 50) = 2`. Navigacija prikazuje "Stran 1 od 2".

---

### REV-017: Review - mismatch polje v zeleni vrstici (tocno primerjanje)
**Prioriteta:** P0
**Opis:** Mismatch se racuna z `UPPER(ocr_rfid) != UPPER(rfid_code)`. Case-insensitive.
**Koraki:**
1. Nalozi vrstico z RFID "aabb00cc".
2. Potrdi z OCR "AABB00CC".
3. Preveri mismatch v pregledu.
**Pricakovan rezultat:** `mismatch: false`, ker je UPPER("aabb00cc") == UPPER("AABB00CC"). Vrstica nima oranznega roba.

---

### REV-018: Review - prikaz se osvezi po Excel uploadu
**Prioriteta:** P1
**Opis:** Po nalaganju Excel datoteke se pregled samodejno osvezi.
**Koraki:**
1. Odpri pregled (prazen).
2. V drugem zavihku nalozi Excel z 50 vrsticami.
3. Opazuj frontend kodo: `if (typeof loadReview === 'function') loadReview(1)`.
**Pricakovan rezultat:** Po uspesnem uploadu se `loadReview(1)` poklice avtomatsko. Pregled se posodobi na stran 1 z novimi podatki.

---

### REV-019: Review - pravilno stevilo mismatches v odgovoru
**Prioriteta:** P0
**Opis:** Polje `mismatches` v odgovoru `GET /review` tocno odraza stevilo vrstic z `status='scanned'` in `UPPER(ocr_rfid) != UPPER(rfid_code)`.
**Koraki:**
1. Nalozi Excel z 10 vrsticami.
2. Potrdi 5 artiklov, od teh 2 z napacnim OCR.
3. Poklici `GET /review`.
**Pricakovan rezultat:** Odgovor vsebuje `mismatches: 2`.

---

### REV-020: Review - gumb "Osvezi" na vrhu zavihka Pregled
**Prioriteta:** P2
**Opis:** Gumb "Osvezi" (`btn-secondary`, `onclick="loadReview()"`) ponovno nalozi pregled na trenutni strani.
**Koraki:**
1. Odpri pregled s podatki.
2. Drug uporabnik doda skeniranja.
3. Klikni gumb "Osvezi".
**Pricakovan rezultat:** Klic na `loadReview()` brez parametra (uporabi trenutno stran `reviewPage`). Podatki se posodobijo.

---

## 3. EXCEL IZVOZ (EXP-001 do EXP-015)

Testi se nanasajo na endpointa `GET /download-excel` in `GET /archive-session`,
servis `generate_export()` in `_build_export_workbook()` v `services/excel_service.py`,
ter frontend funkciji `downloadExcel()` in `archiveSession()`.

---

### EXP-001: Prenos Excel izvoza - uspesen download
**Prioriteta:** P0
**Opis:** Klik na gumb "Prenesi Excel" sproži prenos .xlsx datoteke.
**Koraki:**
1. Nalozi Excel z 10 vrsticami in potrdi 5 artiklov.
2. Odpri sekcijo "Upravljanje podatkov" v zavihku Excel.
3. Klikni gumb "Prenesi Excel".
**Pricakovan rezultat:** Brskalnik prenese datoteko z imenom `RFID_Scanner_YYYYMMDD_HHMM.xlsx`. HTTP odgovor ima `Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`.

---

### EXP-002: Arhiviranje seje - uspesen download
**Prioriteta:** P0
**Opis:** Klik na gumb "Arhiviraj Excel" sproži prenos arhivske datoteke.
**Koraki:**
1. Nalozi Excel z 10 vrsticami.
2. Klikni gumb "Arhiviraj Excel".
**Pricakovan rezultat:** Brskalnik prenese datoteko z imenom `RFID_Arhiv_YYYYMMDD_HHMM.xlsx`.

---

### EXP-003: Izvoz brez podatkov - napaka 404
**Prioriteta:** P0
**Opis:** Ko v bazi ni podatkov, `GET /download-excel` vrne 404.
**Koraki:**
1. Izbrisi vse podatke (POST /clear-all).
2. Poklici `GET /download-excel`.
**Pricakovan rezultat:** HTTP 404 z detail: "Ni podatkov za izvoz".

---

### EXP-004: Arhiv brez podatkov - napaka 404
**Prioriteta:** P1
**Opis:** Ko v bazi ni podatkov, `GET /archive-session` vrne 404.
**Koraki:**
1. Izbrisi vse podatke.
2. Poklici `GET /archive-session`.
**Pricakovan rezultat:** HTTP 404 z detail: "Ni podatkov za arhiviranje".

---

### EXP-005: Glave stolpcev v izvozu
**Prioriteta:** P0
**Opis:** Izvozena datoteka ima pravilne glave stolpcev v vrstici 1.
**Koraki:**
1. Nalozi Excel z 5 vrsticami in prenesi izvoz.
2. Odpri preneseno datoteko in preveri vrstico 1.
**Pricakovan rezultat:** Glave stolpcev (A1-L1): "ID", "RFID koda (Excel)", "OCR prebrano", "Ujemanje", "Analiza", "Oseba", "Artikel", "Art.Nr", "Vel.", "Stranka", "Status", "Skenirano". Stil glav: font bold bel (#FFFFFF), ozadje modro (#0066CC), poravnava na sredino.

---

### EXP-006: Zamrznjena vrstica - freeze panes na A2
**Prioriteta:** P2
**Opis:** Izvozena datoteka ima zamrznjene vrstice (`freeze_panes = 'A2'`).
**Koraki:**
1. Prenesi izvoz in odpri v Excelu.
2. Pomakni se navzdol skozi podatke.
**Pricakovan rezultat:** Vrstica z glavami (vrstica 1) ostane vidna med pomikanjem.

---

### EXP-007: Zelena barva za skenirane vrstice
**Prioriteta:** P1
**Opis:** Vrstice s statusom 'scanned' imajo zeleno ozadje (#92D050).
**Koraki:**
1. Nalozi Excel, potrdi 3 artikle in prenesi izvoz.
2. Preveri ozadje vrstic za skenirane artikle.
**Pricakovan rezultat:** Celice v vrsticah s statusom 'scanned' imajo `PatternFill(start_color="92D050")`.

---

### EXP-008: Rdeca barva za neznane vrstice
**Prioriteta:** P1
**Opis:** Vrstice s statusom 'unknown' imajo rdece ozadje (#FF6B6B).
**Koraki:**
1. Nalozi Excel, dodaj 2 neznana artikla in prenesi izvoz.
2. Preveri ozadje neznanih vrstic.
**Pricakovan rezultat:** Celice v vrsticah s statusom 'unknown' imajo `PatternFill(start_color="FF6B6B")`.

---

### EXP-009: Analiza ujemanja RFID - popolno ujemanje (100%)
**Prioriteta:** P0
**Opis:** Ko je OCR == Excel RFID, stolpec "Ujemanje" prikazuje "100%" in "Analiza" prikazuje "Popolno ujemanje".
**Koraki:**
1. Nalozi vrstico z RFID "AABB00CC11DD22EE".
2. Potrdi z OCR "AABB00CC11DD22EE".
3. Prenesi izvoz in preveri stolpca D (Ujemanje) in E (Analiza).
**Pricakovan rezultat:** Stolpec D: "100%". Stolpec E: "Popolno ujemanje".

---

### EXP-010: Analiza ujemanja - samo nicle se razlikujejo (OK)
**Prioriteta:** P1
**Opis:** Ko se razlikujejo samo znaki "0", analiza vrne "OK" z opisom.
**Koraki:**
1. Nalozi vrstico RFID "AABB00CC11DD22EE".
2. Potrdi z OCR "AABBCC11DD22EE" (odstranjene nicle).
3. Prenesi izvoz.
**Pricakovan rezultat:** Stolpec D: "OK". Stolpec E vsebuje "Samo nicle" in stevilo razlicnih znakov.

---

### EXP-011: Analiza ujemanja - NAPAKA pri velikih razlikah
**Prioriteta:** P0
**Opis:** Ko je ujemanje zadnjih znakov < 3, analiza vrne "NAPAKA?" in vrstice RFID stolpcev so rdece.
**Koraki:**
1. Nalozi vrstico RFID "AABB00CC11DD22EE".
2. Potrdi z popolnoma drugacnim OCR "1122334455667788".
3. Prenesi izvoz.
**Pricakovan rezultat:** Stolpec D: "NAPAKA?". Celice v stolpcih B, C, D, E te vrstice imajo rdece ozadje (`RED_FILL`).

---

### EXP-012: Analiza ujemanja - PREVERI pri delnem ujemanju
**Prioriteta:** P1
**Opis:** Ko zadnjih 3-5 znakov ustreza, analiza vrne "PREVERI" in stolpci B-E imajo oranzno ozadje.
**Koraki:**
1. Nalozi vrstico RFID "AABB00CC11DD22EE".
2. Potrdi z OCR ki ima zadnje 4 znake enake, a predhodne razlicne.
3. Prenesi izvoz.
**Pricakovan rezultat:** Stolpec D: "PREVERI". Celice v stolpcih B, C, D, E imajo oranzno ozadje (`ORANGE_FILL`, #FFA502).

---

### EXP-013: Sirine stolpcev v izvozu
**Prioriteta:** P2
**Opis:** Stolpci imajo nastavljene sirine po EXPORT_WIDTHS: [6, 30, 30, 14, 28, 22, 28, 10, 6, 12, 12, 20].
**Koraki:**
1. Prenesi izvoz in odpri datoteko.
2. Preveri sirine stolpcev.
**Pricakovan rezultat:** Stolpec A (ID): sirina 6. Stolpec B (RFID koda): sirina 30. Itd. po EXPORT_WIDTHS.

---

### EXP-014: Obrobe celic v izvozu
**Prioriteta:** P3
**Opis:** Vse celice (glave in podatki) imajo tanke obrobe na vseh straneh.
**Koraki:**
1. Prenesi izvoz.
2. Preveri stil obrob celic.
**Pricakovan rezultat:** Vsaka celica ima `Border(left=thin, right=thin, top=thin, bottom=thin)`.

---

### EXP-015: Ujemanje po zadnjih 6 znakih - prikaz kot 100% v izvozu
**Prioriteta:** P1
**Opis:** Ko je `match_status == "OK"` in zadnjih 6+ znakov ustreza, se v izvozu `display_ocr` nastavi na `db_rfid` (avtoritativna vrednost) in status se spremeni v "100%".
**Koraki:**
1. Nalozi vrstico RFID "00AABB00CC11DD22".
2. Potrdi z OCR "XXAABB00CC11DD22" (prvih 2 znaka razlicna, zadnjih 14 enakih >= 6).
3. Prenesi izvoz.
**Pricakovan rezultat:** Stolpec C (OCR prebrano) prikazuje DB RFID kodo "00AABB00CC11DD22" (ne dejansko OCR prebrano). Stolpec D: "100%". Stolpec E: "Ujemanje po zadnjih 6 znakih (unikatne)".

---

## 4. UPRAVLJANJE PODATKOV (DMGT-001 do DMGT-015)

Testi se nanasajo na sekcijo "Upravljanje podatkov" (`<details class="danger-zone">`),
endpointe v `routes/data_mgmt.py` (`POST /clear-unknowns`, `POST /clear-scan-log`,
`POST /reset-scans`, `POST /clear-all`) in potrditvene dialoge v frontendu.

---

### DMGT-001: Izbrisi neznane - potrditveni dialog
**Prioriteta:** P0
**Opis:** Klik na "Izbrisi neznane" prikaze confirm dialog z stevilom neznanih vnosov.
**Koraki:**
1. Nalozi Excel in dodaj 3 neznane artikle.
2. Odpri "Upravljanje podatkov".
3. Klikni gumb "Izbrisi neznane (3)".
**Pricakovan rezultat:** Prikaze se confirm dialog: "Izbrisati 3 neznanih vnosov? To dejanje ni mozno razveljaviti!"

---

### DMGT-002: Izbrisi neznane - potrditev in izvedba
**Prioriteta:** P0
**Opis:** Potrditev dialoga poklice `POST /clear-unknowns` in izbrise vse vrstice s statusom 'unknown'.
**Koraki:**
1. Dodaj 3 neznane artikle.
2. Klikni "Izbrisi neznane" in potrdi.
3. Preveri odgovor in UI.
**Pricakovan rezultat:** `POST /clear-unknowns` vrne `{"success": true, "deleted": 3}`. Toast: "Izbrisanih 3 neznanih vnosov" (zelena). SSE event `data_changed` z `action: "clear_unknowns"`. Statistika se osvezi - `#statRed` = 0.

---

### DMGT-003: Izbrisi neznane - preklic dialoga
**Prioriteta:** P1
**Opis:** Preklic confirm dialoga ne izvede brisanja.
**Koraki:**
1. Dodaj 2 neznana artikla.
2. Klikni "Izbrisi neznane" in klikni "Preklici" v dialogu.
**Pricakovan rezultat:** `POST /clear-unknowns` se NE poklice. Podatki ostanejo nespremenjeni. `#statRed` ostane 2.

---

### DMGT-004: Ponastavi skeniranja - potrditveni dialog
**Prioriteta:** P0
**Opis:** Klik na "Ponastavi skeniranja" prikaze confirm dialog z opozorilom.
**Koraki:**
1. Nalozi Excel in potrdi 5 artiklov.
2. Klikni "Ponastavi skeniranja".
**Pricakovan rezultat:** Confirm dialog z besedilom: "Ponastaviti vsa skeniranja? Vsi zeleni vnosi bodo postali nepreiskani. Zgodovina skeniranj bo pociscena. To dejanje ni mozno razveljaviti!"

---

### DMGT-005: Ponastavi skeniranja - izvedba
**Prioriteta:** P0
**Opis:** `POST /reset-scans` nastavi status 'scanned' -> 'unscanned', scanned_at = NULL, in izbrise scan_log.
**Koraki:**
1. Nalozi Excel z 10 vrsticami, potrdi 5 artiklov.
2. Klikni "Ponastavi skeniranja" in potrdi.
3. Preveri odgovor in bazo.
**Pricakovan rezultat:** `POST /reset-scans` vrne `{"success": true, "reset": 5}`. Toast: "Ponastavljenih 5 skeniranj" (oranzna, #ffa502). V bazi: vseh 10 vrstic ima status 'unscanned', scanned_at = NULL. Tabela `scan_log` je prazna. SSE event `data_changed` z `action: "reset_scans"`. Statistika: green=0, remaining=10.

---

### DMGT-006: Ponastavi skeniranja - neznani artikli ostanejo
**Prioriteta:** P1
**Opis:** Reset scans ne vpliva na vrstice s statusom 'unknown' - samo 'scanned' postanejo 'unscanned'.
**Koraki:**
1. Nalozi Excel z 10 vrsticami, potrdi 5, dodaj 2 neznana.
2. Izvedi "Ponastavi skeniranja".
3. Preveri bazo.
**Pricakovan rezultat:** SQL: `UPDATE ... SET status='unscanned' WHERE status='scanned'`. 2 neznana artikla ostanejo z `status='unknown'`. 5 potrjenih se ponastavijo na 'unscanned'. `reset: 5`.

---

### DMGT-007: Pocisti zgodovino - potrditveni dialog
**Prioriteta:** P1
**Opis:** Klik na "Pocisti zgodovino" prikaze confirm dialog.
**Koraki:**
1. Izvedi nekaj skeniranj, da se napolni scan_log.
2. Klikni "Pocisti zgodovino".
**Pricakovan rezultat:** Confirm dialog: "Pocistiti celotno zgodovino skeniranj?"

---

### DMGT-008: Pocisti zgodovino - izvedba
**Prioriteta:** P1
**Opis:** `POST /clear-scan-log` izbrise vse zapise iz tabele `rfid_scanner.scan_log`.
**Koraki:**
1. Izvedi 5 skeniranj.
2. Klikni "Pocisti zgodovino" in potrdi.
**Pricakovan rezultat:** `POST /clear-scan-log` vrne `{"success": true, "deleted": 5}`. Toast: "Zgodovina pociscena (5 vnosov)" (siva, #4a4a6a). `loadScanHistory()` se poklice - zgodovina je prazna. Garments ostanejo nespremenjeni (status se ne spremeni).

---

### DMGT-009: Izbrisi vse podatke - dvojni potrditveni dialog
**Prioriteta:** P0
**Opis:** "Izbrisi vse podatke" zahteva DVA confirm dialoga pred izvedbo.
**Koraki:**
1. Nalozi Excel z 20 vrsticami, potrdi 10, dodaj 3 neznane.
2. Klikni gumb "Izbrisi vse podatke" (rdec gumb, background: #cc0000).
3. Opazuj zaporedje dialogov.
**Pricakovan rezultat:** Prvi dialog: "POZOR: Izbrisati VSE podatke? To vkljucuje vse nalozene garmente, skeniranja in neznane vnose. To dejanje NI mozno razveljaviti!" Drugi dialog (po potrditvi prvega): "Ali ste PREPRICANI? Vsi podatki bodo trajno izbrisani."

---

### DMGT-010: Izbrisi vse podatke - izvedba po dvojni potrditvi
**Prioriteta:** P0
**Opis:** Po obeh potrditvah se poklice `POST /clear-all`, ki izbrise scan_log in garments.
**Koraki:**
1. Nalozi Excel z 20 vrsticami.
2. Klikni "Izbrisi vse podatke" in potrdi oba dialoga.
**Pricakovan rezultat:** `POST /clear-all` vrne `{"success": true, "deleted": 20}`. Toast: "Vsi podatki izbrisani (20)" (rdeca, #cc0000). V bazi: tabeli `scan_log` in `garments` sta prazni. SSE event `data_changed` z `action: "clear_all"`. Statistika: total=0, loaded=false. `#excelStats` skrit, `#noExcelMsg` viden.

---

### DMGT-011: Izbrisi vse podatke - preklic prvega dialoga
**Prioriteta:** P1
**Opis:** Preklic prvega confirm dialoga prepreci brisanje.
**Koraki:**
1. Klikni "Izbrisi vse podatke" in klikni "Preklici" na prvem dialogu.
**Pricakovan rezultat:** Drugi dialog se NE prikaze. `POST /clear-all` se NE poklice. Podatki nespremenjeni.

---

### DMGT-012: Izbrisi vse podatke - preklic drugega dialoga
**Prioriteta:** P1
**Opis:** Preklic drugega confirm dialoga prepreci brisanje.
**Koraki:**
1. Klikni "Izbrisi vse podatke", potrdi prvi dialog, klikni "Preklici" na drugem.
**Pricakovan rezultat:** `POST /clear-all` se NE poklice. Podatki nespremenjeni.

---

### DMGT-013: Napaka pri brisanju neznanih - prikaz toast napake
**Prioriteta:** P2
**Opis:** Ce `POST /clear-unknowns` vrne napako, se prikaze rdec toast.
**Koraki:**
1. Simuliraj napako baze (npr. nedosegljiva baza).
2. Klikni "Izbrisi neznane" in potrdi.
**Pricakovan rezultat:** Backend vrne `{"success": false, "error": "Napaka pri brisanju neznanih artiklov."}`. Toast: "Napaka: Napaka pri brisanju neznanih artiklov." (rdeca, #ff4757).

---

### DMGT-014: Napaka pri ponastavitvi skeniranj - prikaz toast napake
**Prioriteta:** P2
**Opis:** Ce `POST /reset-scans` vrne napako, se prikaze rdec toast.
**Koraki:**
1. Simuliraj napako baze.
2. Klikni "Ponastavi skeniranja" in potrdi.
**Pricakovan rezultat:** Backend vrne `{"success": false, "error": "Napaka pri ponastavitvi skeniranj."}`. Toast: "Napaka: Napaka pri ponastavitvi skeniranj." (rdeca, #ff4757).

---

### DMGT-015: Atomarna transakcija pri reset-scans
**Prioriteta:** P0
**Opis:** `POST /reset-scans` izvede UPDATE in DELETE v eni transakciji (`autocommit=False`). Ce ena operacija ne uspe, se vse razveljavi.
**Koraki:**
1. Nalozi Excel z 10 vrsticami, potrdi 5 artiklov.
2. Simuliraj napako pri `DELETE FROM scan_log` (npr. constraint violation).
3. Preveri stanje baze.
**Pricakovan rezultat:** Ce transakcija ne uspe, se izvede rollback. Status garmentov ostane 'scanned' (UPDATE se razveljavi). Scan_log ostane nespremenjen. Backend vrne `{"success": false, "error": "Napaka pri ponastavitvi skeniranj."}`.

---

## Povzetek testnih primerov

| Sekcija                  | ID-ji             | Stevilo | P0 | P1 | P2 | P3 |
|--------------------------|-------------------|---------|----|----|----|-----|
| Statistika & Nadzorna    | STAT-001 - 015    | 15      | 6  | 5  | 2  | 0   |
| Pregled / Inventura      | REV-001 - 020     | 20      | 5  | 8  | 5  | 0   |
| Excel Izvoz              | EXP-001 - 015     | 15      | 4  | 5  | 3  | 1   |
| Upravljanje podatkov     | DMGT-001 - 015    | 15      | 5  | 5  | 3  | 0   |
| **SKUPAJ**               |                   | **65**  | **20** | **23** | **13** | **1** |
