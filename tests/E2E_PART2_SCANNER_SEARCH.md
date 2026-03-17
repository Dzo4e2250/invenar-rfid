# E2E Testi - Del 2: Skener, Iskanje in Potrditev

Aplikacija: **RFID Scanner (Lindstrom)**
Datum priprave: 2026-02-24
Okolje: Produkcija / Staging (Docker)
Predpogoj za vse teste: Uporabnik je prijavljen, nalozena je Excel datoteka z garment podatki (razen ce je drugace navedeno).

---

## 1. SCANNER / OCR (SCAN-001 do SCAN-030)

### SCAN-001: Zajem slike s kamero - uspesen OCR
- **Naziv:** Zajem slike prek kamere z uspesnim OCR branjem
- **Opis:** Preveri, da klik na gumb SCAN zajame sliko iz video predogleda, jo poslje na `/scan` in prikaze rezultat OCR.
- **Koraki:**
  1. Odpri zavihek "Skener" (klik na tab `scanner`).
  2. Pocakaj, da se kamera inicializira (`video#video` element prikazuje prenos).
  3. Postavi nalepko Lindstrom v okvir za skeniranje (`#scanGuide`).
  4. Klikni gumb SCAN (`#captureBtn`).
  5. Pocakaj, da se prikaze spinner (`#scanLoading.visible`) in nato rezultat.
- **Pricakovan rezultat:** Na `/scan` se poslje POST z `FormData` (file: scan.jpg, model: gpt-4o). Prikazan je rezultat v `#scanResult` z OCR zaupanjem (confidence bar) in metodo. Ce je najden zadetek, se izvede avtomatska potrditev ali prikaz rocnih zadetkov.
- **Prioriteta:** P0

### SCAN-002: Nalaganje slike iz galerije
- **Naziv:** OCR prek nalaganja slike iz naprave
- **Opis:** Preveri, da gumb "Slika" (`#uploadBtn`) odpre izbirnik datotek in obdela izbrano sliko.
- **Koraki:**
  1. Odpri zavihek "Skener".
  2. Klikni gumb "Slika" (`#uploadBtn`).
  3. Izberi JPEG sliko nalepke iz galerije (`#fileInput` accept="image/*").
  4. Pocakaj na obdelavo.
- **Pricakovan rezultat:** Izbrana slika se prikaze v `#preview`, zmanjsa na max 1024px (kvaliteta 0.8) in poslje na `/scan`. Prikazan je OCR rezultat.
- **Prioriteta:** P0

### SCAN-003: Zavrnitev prevelike slike (nad 10MB)
- **Naziv:** Omejitev velikosti slike na 10MB
- **Opis:** Preveri, da streznik zavrne sliko vecjo od `MAX_IMAGE_SIZE` (10MB).
- **Koraki:**
  1. Pripravi JPEG sliko vecjo od 10MB.
  2. Poslje jo na `POST /scan` kot `file` v FormData.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Slika je prevelika (max 10MB).", "method": "rejected"}`.
- **Prioriteta:** P1

### SCAN-004: Zavrnitev nepodprtega formata (BMP)
- **Naziv:** Zavrnitev formata BMP
- **Opis:** Preveri, da streznik zavrne datoteko formata, ki ni JPEG/PNG/WebP.
- **Koraki:**
  1. Pripravi BMP sliko nalepke.
  2. Poslje jo na `POST /scan` s `content_type: image/bmp`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Nepodprt format slike. Uporabite JPEG, PNG ali WebP.", "method": "rejected"}`.
- **Prioriteta:** P1

### SCAN-005: Zavrnitev nepodprtega formata (GIF)
- **Naziv:** Zavrnitev formata GIF
- **Opis:** Enako kot SCAN-004, vendar z GIF datoteko.
- **Koraki:**
  1. Pripravi GIF datoteko.
  2. Poslje jo na `POST /scan` s `content_type: image/gif`.
- **Pricakovan rezultat:** Odgovor vsebuje `"error": "Nepodprt format slike..."` in `"method": "rejected"`.
- **Prioriteta:** P2

### SCAN-006: Uspesno skeniranje JPEG slike
- **Naziv:** OCR uspesen za JPEG format
- **Opis:** Preveri, da se JPEG slika z jasno nalepko uspesno obdela.
- **Koraki:**
  1. Pripravi jasno JPEG sliko Lindstrom nalepke z RFID kodo in sifro artikla.
  2. Poslje jo na `POST /scan` (model=gpt-4o).
- **Pricakovan rezultat:** `{"success": true, "extracted": {"serijska_rfid": "...", "sifra_artikla": "...", ...}, "confidence": >50, "method": "gpt-4o"}`.
- **Prioriteta:** P0

### SCAN-007: Uspesno skeniranje PNG slike
- **Naziv:** OCR uspesen za PNG format
- **Opis:** Preveri, da se PNG slika uspesno obdela na `/scan`.
- **Koraki:**
  1. Pripravi jasno PNG sliko nalepke.
  2. Poslje jo na `POST /scan`.
- **Pricakovan rezultat:** `success: true` z izlusenimi podatki v `extracted`.
- **Prioriteta:** P1

### SCAN-008: Uspesno skeniranje WebP slike
- **Naziv:** OCR uspesen za WebP format
- **Opis:** Preveri, da se WebP slika uspesno obdela na `/scan`.
- **Koraki:**
  1. Pripravi jasno WebP sliko nalepke.
  2. Poslje jo na `POST /scan`.
- **Pricakovan rezultat:** `success: true` z izlusenimi podatki v `extracted`.
- **Prioriteta:** P1

### SCAN-009: Detekcija zamegljene slike - zavrnitev
- **Naziv:** Blur detekcija zavrne preostro zamegljeno sliko
- **Opis:** Preveri, da `detect_blur()` zavrne sliko z Laplacian variance pod `BLUR_THRESHOLD_REJECT` (30).
- **Koraki:**
  1. Pripravi mocno zamegljeno sliko (blur score < 30).
  2. Poslje jo na `POST /scan`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "blurry": true, "blur_score": <30, "error": "Slika je prevec zamegljena. Poskusi ponovno.", "method": "blur_rejected"}`.
- **Prioriteta:** P0

### SCAN-010: UI prikaz zamegljene slike
- **Naziv:** Prikaz sporocila "ZAMEGLJENA SLIKA" v UI
- **Opis:** Preveri, da se pri zavrnjeni zamegljeni sliki prikaze ustrezna kartica v UI.
- **Koraki:**
  1. Skeniraj mocno zamegljeno sliko prek gumba SCAN.
  2. Opazuj `#scanResult` element.
- **Pricakovan rezultat:** Prikazana je kartica z vijolicastim robom (`border: 3px solid #9b59b6`), naslovom "ZAMEGLJENA SLIKA" in navodilom "Drzi telefon mirno in poskusi ponovno." Predvaja se zvok napake (`playBeep('error')`).
- **Prioriteta:** P1

### SCAN-011: Avtomatsko ostrenje rahlo zamegljene slike
- **Naziv:** Auto-sharpen za sliko med pragoma 30-80
- **Opis:** Preveri, da se slika z blur_score med `BLUR_THRESHOLD_REJECT` (30) in `BLUR_THRESHOLD_SHARPEN` (80) samodejno izostri.
- **Koraki:**
  1. Pripravi sliko z blur_score priblizno 50 (med 30 in 80).
  2. Poslje jo na `POST /scan`.
- **Pricakovan rezultat:** `detect_blur` vrne `(~50, True, True)`. Slika se izostri z `auto_sharpen()` (Gaussian unsharp mask). OCR se izvede na izostreni sliki. V logu se pojavi "Auto-sharpened image".
- **Prioriteta:** P1

### SCAN-012: Jasna slika brez ostrenja
- **Naziv:** Slika z visokim blur_score se ne izostri
- **Opis:** Preveri, da se slika z blur_score nad 80 poslje direktno na OCR brez ostrenja.
- **Koraki:**
  1. Pripravi ostro sliko nalepke (blur_score > 80).
  2. Poslje jo na `POST /scan`.
- **Pricakovan rezultat:** `detect_blur` vrne `(>80, True, False)`. Slika se poslje na OCR brez klica `auto_sharpen()`.
- **Prioriteta:** P2

### SCAN-013: Izbira OCR modela GPT-4o
- **Naziv:** Skeniranje z modelom GPT-4o (privzeti)
- **Opis:** Preveri, da privzeti model GPT-4o deluje pravilno.
- **Koraki:**
  1. V nastavitvah (`#settingsPanel`) preveri, da je izbran "GPT-4o".
  2. Skeniraj nalepko.
  3. Preveri URL klica: `/scan?model=gpt-4o`.
- **Pricakovan rezultat:** V loading tekstu pise "OCR analiza (gpt-4o)...". Odgovor vsebuje `"method": "gpt-4o"`.
- **Prioriteta:** P0

### SCAN-014: Izbira OCR modela GPT-4o-mini
- **Naziv:** Skeniranje z modelom GPT-4o Mini
- **Opis:** Preveri, da je mozno preklopiti na hitrejsi model.
- **Koraki:**
  1. Odpri nastavitve (hamburger meni `&#9776;`).
  2. Izberi "GPT-4o Mini" (`selectModel('gpt-4o-mini', ...)`).
  3. Zapri nastavitve, skeniraj nalepko.
- **Pricakovan rezultat:** `localStorage.ocrModel` je `gpt-4o-mini`. Klic gre na `/scan?model=gpt-4o-mini`. Odgovor vsebuje `method: "gpt-4o-mini"`.
- **Prioriteta:** P1

### SCAN-015: Izbira OCR modela GPT-4.1-mini
- **Naziv:** Skeniranje z modelom GPT-4.1 Mini
- **Opis:** Preveri delovanje novejsega mini modela.
- **Koraki:**
  1. V nastavitvah izberi "GPT-4.1 Mini".
  2. Skeniraj nalepko.
- **Pricakovan rezultat:** Klic na `/scan?model=gpt-4.1-mini`. Odgovor vsebuje `method: "gpt-4.1-mini"`.
- **Prioriteta:** P2

### SCAN-016: Izbira OCR modela GPT-4.1
- **Naziv:** Skeniranje z modelom GPT-4.1
- **Opis:** Preveri delovanje najnovejsega modela.
- **Koraki:**
  1. V nastavitvah izberi "GPT-4.1".
  2. Skeniraj nalepko.
- **Pricakovan rezultat:** Klic na `/scan?model=gpt-4.1`. Odgovor vsebuje `method: "gpt-4.1"`.
- **Prioriteta:** P2

### SCAN-017: Neveljavni model se zamenja s privzetim
- **Naziv:** Fallback na gpt-4o pri neveljavnem modelu
- **Opis:** Preveri, da streznik ignorira neveljavni model in uporabi gpt-4o.
- **Koraki:**
  1. Poslje `POST /scan?model=invalid-model` z veljavno sliko.
- **Pricakovan rezultat:** Streznik preveri `ALLOWED_MODELS` = `{"gpt-4o", "gpt-4o-mini", "gpt-4.1-mini", "gpt-4.1"}`, zamenja z `gpt-4o` in uspesno obdela.
- **Prioriteta:** P2

### SCAN-018: Fallback na Tesseract OCR
- **Naziv:** Tesseract fallback ob nedostopnosti OpenAI
- **Opis:** Preveri, da se ob napaki GPT-4o Vision uporabi Tesseract multi-pass OCR.
- **Koraki:**
  1. Simuliraj napako OpenAI API (timeout ali napaka kljuca).
  2. Poslje sliko na `POST /scan`.
- **Pricakovan rezultat:** V logu: "GPT-4o Vision failed, falling back to Tesseract". Odgovor vsebuje `"method": "tesseract_fallback_..."`. Polja `extracted` so izpolnjena prek `multi_pass_ocr()`.
- **Prioriteta:** P1

### SCAN-019: Multi-pass OCR z vec predprocessingov
- **Naziv:** Tesseract multi-pass z razlicnimi preprocessingi
- **Opis:** Preveri, da Tesseract preizkusi vec variant slike (sharp, adaptive, clahe, otsu, deskew) in PSM nacini (6, 4, 11, 3).
- **Koraki:**
  1. Onemogoci OpenAI kljuc.
  2. Poslje sliko z rotiranim besedilom na `/scan`.
- **Pricakovan rezultat:** `multi_pass_ocr()` vrne najboljsi rezultat glede na `score = avg_conf * (1 + fields_found * 0.5)`. Metoda v odgovoru pove katera varianta/PSM je bila najboljsa (npr. `tesseract_fallback_deskew_psm6`).
- **Prioriteta:** P2

### SCAN-020: OCR cache - ponovni zajem iste slike
- **Naziv:** OCR cache vrne predpomnjeni rezultat
- **Opis:** Preveri, da se identifna slika vrne iz cache-a (`_ocr_cache`, TTL 300s, max 100).
- **Koraki:**
  1. Poslje isto sliko dvakrat na `POST /scan` v razmiku 10 sekund.
- **Pricakovan rezultat:** Drugi klic vrne rezultat iz predpomnilnika. V logu: "OCR cache hit for ...". Cas odgovora je bistveno krajsi.
- **Prioriteta:** P2

### SCAN-021: OCR retry logika ob RateLimitError
- **Naziv:** Ponovni poskus OCR ob omejitvi hitrosti API
- **Opis:** Preveri, da se ob `RateLimitError` izvedejo do 3 ponovni poskusi z zamiki (1s, 3s, 8s).
- **Koraki:**
  1. Simuliraj RateLimitError pri prvih 2 klicih OpenAI API.
  2. Na 3. poskus vrni uspesen odgovor.
- **Pricakovan rezultat:** V logu: "OCR retry 1/3 after 1.0s", "OCR retry 2/3 after 3.0s". Koncni odgovor je uspesen.
- **Prioriteta:** P2

### SCAN-022: OCR izvlecek RFID kode
- **Naziv:** Pravilno branje RFID hex kode iz nalepke
- **Opis:** Preveri, da GPT-4o prebere celotno RFID kodo (24+ hex znakov) in zadnjih 6 znakov posebej.
- **Koraki:**
  1. Poslje sliko nalepke z vidno RFID kodo npr. "301588F80000000000005D82D4".
- **Pricakovan rezultat:** `extracted.serijska_rfid` = "301588F80000000000005D82D4", `extracted.rfid_zadnjih6` = "5D82D4". Consistency check: celotna koda se konca s suffix-om.
- **Prioriteta:** P0

### SCAN-023: OCR izvlecek sifre artikla
- **Naziv:** Pravilno branje sifre artikla (format NNN NNN NN-N)
- **Opis:** Preveri, da OCR pravilno prebere sifro artikla.
- **Koraki:**
  1. Poslje sliko nalepke z vidno sifro artikla npr. "184 360 01-1".
- **Pricakovan rezultat:** `extracted.sifra_artikla` vsebuje prepoznano sifro. Regex vzorec `(\d{3}\s*\d{3}\s*\d{2}\s*-\s*\d)` jo ujame.
- **Prioriteta:** P0

### SCAN-024: OCR izvlecek velikosti
- **Naziv:** Pravilno branje velikosti oblacila
- **Opis:** Preveri, da OCR prebere velikost (S, M, L, XL, XXL ali stevilcno).
- **Koraki:**
  1. Poslje sliko nalepke z vidno velikostjo "XL".
- **Pricakovan rezultat:** `extracted.velikost` = "XL" ali ustrezna stevilka.
- **Prioriteta:** P1

### SCAN-025: OCR izvlecek kode artikla
- **Naziv:** Pravilno branje kode artikla (format NxNNNN)
- **Opis:** Preveri branje produktne kode.
- **Koraki:**
  1. Poslje sliko nalepke z vidno kodo artikla npr. "1A2345".
- **Pricakovan rezultat:** `extracted.koda_artikla` = "1A2345". Regex `[0-9][A-Z][0-9]{4}` jo ujame.
- **Prioriteta:** P1

### SCAN-026: OCR brez zaznanih podatkov
- **Naziv:** Prikaz "NI ZAZNANO" ko OCR ne prebere nobene kode
- **Opis:** Preveri obnasanje ko OCR ne najde nobene kode na sliki.
- **Koraki:**
  1. Poslje sliko brez nalepke (npr. prazna stena) na `POST /scan`.
  2. Opazuj UI.
- **Pricakovan rezultat:** Streznik vrne `success: true` z vsemi `extracted` polji `null`. UI prikazuje `showAutoResult('no-ocr', ...)` s sporocilom "OCR ni zaznal nobene kode. Poskusi ponovno ali uporabi rocno iskanje." Predvaja se zvok napake.
- **Prioriteta:** P1

### SCAN-027: Debug shranjevanje slike in rezultata
- **Naziv:** Shranjevanje debug slike in JSON v /app/data/scans
- **Opis:** Preveri, da se ob vsakem uspesnem skenu shranita slika (.jpg) in JSON (.json) v `SCAN_DEBUG_DIR`.
- **Koraki:**
  1. Poslje sliko na `POST /scan` v razvojnem okolju.
  2. Preveri vsebino `/app/data/scans/`.
- **Pricakovan rezultat:** Ustvarjena sta datoteka `{timestamp}_{rfid_last12}.jpg` in `{timestamp}_{rfid_last12}.json`. JSON vsebuje `method` in `extracted` polja.
- **Prioriteta:** P3

### SCAN-028: Koncna tocka debug-scans onemogocena v produkciji
- **Naziv:** /debug-scans vrne 404 v produkciji
- **Opis:** Preveri, da je debug endpoint zaklenjen v produkcijskem okolju.
- **Koraki:**
  1. Nastavi `ENVIRONMENT=production`.
  2. Klici `GET /debug-scans`.
- **Pricakovan rezultat:** HTTP 404 "Not found".
- **Prioriteta:** P1

### SCAN-029: Timeout pri OCR klicu (30s)
- **Naziv:** Prikaz sporocila ob preteku casa OCR klica
- **Opis:** Preveri, da `fetchWithTimeout` po 30 sekundah prekine klic in prikaze napako.
- **Koraki:**
  1. Simuliraj pocasen odziv streznika na `/scan` (> 30s).
  2. Skeniraj sliko prek UI.
- **Pricakovan rezultat:** Po 30 sekundah se prikaze toast z napako "Cas je potekel (30s). Poskusi ponovno." Spinner se skrije. Kamera se vrne v predogled.
- **Prioriteta:** P1

### SCAN-030: Izracun zaupanja (confidence) na podlagi izvlecenih polj
- **Naziv:** Pravilen izracun confidence glede na kvaliteto podatkov
- **Opis:** Preveri `_calculate_confidence()` logiko: RFID 24+ hex = 40 tock, sifra z regex = 20, koda = 10, velikost = 10, suffix bonus = 10, fields count bonus max 10.
- **Koraki:**
  1. Poslje sliko z vsemi polji (RFID 24 hex, sifra, koda, velikost, suffix ujemanje).
- **Pricakovan rezultat:** Confidence = 40 (RFID) + 10 (suffix) + 20 (sifra) + 10 (koda) + 10 (velikost) + 10 (4 polja * 3, max 10) = 100. Prikazan v UI kot zelena vrstica z "OCR zaupanje: 100%".
- **Prioriteta:** P2

---

## 2. SEARCH & MATCHING (SRCH-001 do SRCH-025)

### SRCH-001: Tocno ujemanje RFID kode
- **Naziv:** Iskanje z natancnim RFID ujemanjem
- **Opis:** Preveri, da `POST /search` z natancno RFID kodo vrne eksaktni zadetek (STEP 1 v kodi).
- **Koraki:**
  1. V bazo nalozi garment z RFID "301588F80000000000005D82D4".
  2. Poslje `POST /search` z `query: "301588F80000000000005D82D4"`.
- **Pricakovan rezultat:** `matches[0].match_method` = "exact_rfid", `matches[0].match_rfid` = true, `matches[0].auto_confirmable` = true. Max 5 rezultatov.
- **Prioriteta:** P0

### SRCH-002: Iskanje po sifri artikla (SIFRA-FIRST)
- **Naziv:** Iskanje prek sifre artikla z RFID disambiguacijo
- **Opis:** Preveri STEP 2 (sifra_first) iskanje - najprej najdi garmente z enako sifro, nato uporabi RFID suffix za razvrstitev.
- **Koraki:**
  1. V bazo nalozi 3 garmente z article_num "18436" in razlicnimi RFID kodami.
  2. Poslje `POST /search` z `sifra_artikla: "18436"` in `query` z RFID kodo, ki se ujema z enim od njih.
- **Pricakovan rezultat:** `matches` vsebuje vse 3 garmente, razvrscene po `rfid_score` (suffix * 3 + prefix). `match_method` = "sifra_first". Najboljsi zadetek je tisti z najdaljsim suffix ujemanjem.
- **Prioriteta:** P0

### SRCH-003: Suffix matching z rfid_suffix poljem
- **Naziv:** RFID suffix bonus pri iskanju
- **Opis:** Preveri, da dediciran `rfid_suffix` parameter doda bonus (`len * 5`) in omogoci auto-potrditev.
- **Koraki:**
  1. V bazo nalozi garment z RFID "...ABC123".
  2. Poslje `POST /search` z `sifra_artikla` in `rfid_suffix: "ABC123"`.
- **Pricakovan rezultat:** Garment dobi `sfx_bonus` = 30 (6 * 5). `auto_confirmable` = true ker je `sfx_bonus > 0`.
- **Prioriteta:** P0

### SRCH-004: Auto-confirm ko je samo en garment z isto sifro
- **Naziv:** Avtomatska potrditev pri enem samem zadetku za sifro
- **Opis:** Preveri, da je garment auto_confirmable ko je edini z dano sifro artikla.
- **Koraki:**
  1. V bazo nalozi natanko 1 garment z article_num "99999".
  2. Poslje `POST /search` z `sifra_artikla: "99999"`.
- **Pricakovan rezultat:** `matches` ima 1 element. `matches[0].auto_confirmable` = true (ker `len(matches) == 1`).
- **Prioriteta:** P1

### SRCH-005: Auto-confirm ob veliki razliki RFID score (margin >= 6)
- **Naziv:** Avtomatska potrditev ob jasnem RFID zmagovalcu
- **Opis:** Preveri, da se najboljsi zadetek oznaci kot auto_confirmable ko je razlika (margin) v rfid_score >= 6.
- **Koraki:**
  1. V bazo nalozi 3 garmente z isto sifro, razlicnimi RFID kodami.
  2. Poslje `POST /search` kjer RFID query mocno ujema s prvim (suffix 4+ znakov).
- **Pricakovan rezultat:** `matches[0].auto_confirmable` = true, ker je `margin = best_score - second_score >= 6`.
- **Prioriteta:** P1

### SRCH-006: Fallback SQL suffix matching (STEP 3)
- **Naziv:** Iskanje po zadnjih 6 RFID znakih v bazi
- **Opis:** Preveri STEP 3 - ko ni exact matcha in ni sifre, isce po `LIKE '%<zadnjih6>'`.
- **Koraki:**
  1. V bazo nalozi garment z RFID "301588F80000000000005D82D4".
  2. Poslje `POST /search` z `query: "XXXXXXXX0000005D82D4"` (napacen prefix, pravilen suffix), brez sifre.
- **Pricakovan rezultat:** STEP 1 ne najde exact matcha. STEP 2 preskoci (ni sifre). STEP 3 najde garment prek suffix LIKE vzorca. `match_method` = "rfid_suffix", `suffix_len` >= 3.
- **Prioriteta:** P1

### SRCH-007: Ni zadetkov - prazen rezultat
- **Naziv:** Iskanje brez zadetkov
- **Opis:** Preveri obnasanje ko nobena RFID koda ali sifra ne ustreza.
- **Koraki:**
  1. Poslje `POST /search` z `query: "FFFFFFFFFFFFFFFFFFFF"` (ne obstaja v bazi).
- **Pricakovan rezultat:** `{"matches": []}`. UI prikazuje "NI NAJDENO", koda se doda kot neznana prek `/add-unknown`.
- **Prioriteta:** P0

### SRCH-008: Iskanje brez Excel podatkov
- **Naziv:** Iskanje ko ni nalozenih garmentov
- **Opis:** Preveri, da se ob prazni bazi vrne sporocilo o manjkajocem Excelu.
- **Koraki:**
  1. Izbrisi vse podatke iz baze (tabela `rfid_scanner.garments` je prazna).
  2. Poslje `POST /search` z `query: "ABC123"`.
- **Pricakovan rezultat:** `{"matches": [], "no_excel": true, "message": "Ni nalozenih podatkov. Skenirani artikli bodo dodani kot novi vnosi."}`.
- **Prioriteta:** P1

### SRCH-009: Validacija - iskanje brez kriterijev
- **Naziv:** Zavrnitev iskanja brez iskalnih kriterijev
- **Opis:** Preveri, da `POST /search` z vsemi praznimi polji vrne napako 400.
- **Koraki:**
  1. Poslje `POST /search` z `query: ""`, `sifra_artikla: ""`, `koda_artikla: ""`.
- **Pricakovan rezultat:** HTTP 400: `"Vsaj en iskalni kriterij je potreben"`.
- **Prioriteta:** P1

### SRCH-010: Normalizacija sifre (presledki in vezaji)
- **Naziv:** Sifra "184 360 01-1" se ujema z "18436001-1"
- **Opis:** Preveri, da `normalize_sifra()` odstrani presledke in vezaje za primerjavo.
- **Koraki:**
  1. V bazo nalozi garment z article_num "184 360 01-1".
  2. Poslje `POST /search` z `sifra_artikla: "18436001-1"`.
- **Pricakovan rezultat:** `normalize_sifra` pretvori obe v "184360011" (upper, brez presledkov/vezajev). Zadetek je najden.
- **Prioriteta:** P1

### SRCH-011: Cross-verify sifra artikla
- **Naziv:** Navzkrizna preverba sifre artikla med OCR in bazo
- **Opis:** Preveri `_cross_verify()` za polje "sifra".
- **Koraki:**
  1. Najdi garment z article_num "18436".
  2. Klici iskanje z `sifra_artikla: "18436"`.
- **Pricakovan rezultat:** V `_cross_verify` se `normalize_sifra(art_num) == normalize_sifra(sifra_query)` ujema. "sifra" je v seznamu verified.
- **Prioriteta:** P2

### SRCH-012: Cross-verify koda artikla
- **Naziv:** Navzkrizna preverba kode artikla
- **Opis:** Preveri `_cross_verify()` za polje "koda".
- **Koraki:**
  1. Najdi garment z article_num "1A2345".
  2. Klici iskanje z `koda_artikla: "1A2345"`.
- **Pricakovan rezultat:** V `_cross_verify` se `art_num.strip().upper() == koda_query` ujema. "koda" je v seznamu verified.
- **Prioriteta:** P2

### SRCH-013: Cross-verify velikost
- **Naziv:** Navzkrizna preverba velikosti
- **Opis:** Preveri `_cross_verify()` za polje "velikost".
- **Koraki:**
  1. Najdi garment z size "XL".
  2. Klici iskanje z `velikost: "XL"`.
- **Pricakovan rezultat:** `vel_query == db_size` (oba upper). "velikost" je v seznamu verified.
- **Prioriteta:** P2

### SRCH-014: RFID match score - suffix utezitev 3x
- **Naziv:** Suffix ujemanje utezeno 3x vec kot prefix
- **Opis:** Preveri `_rfid_match_score()` logiko: `total = suffix_len * 3 + prefix_len`.
- **Koraki:**
  1. OCR RFID: "301588F800000000AAAA5D82D4", DB RFID: "301588F800000000BBBB5D82D4".
  2. Izracunaj score.
- **Pricakovan rezultat:** suffix_len = 6 (5D82D4), prefix_len = 16 (do AAAA/BBBB razlike). Score = 6*3 + 16 = 34.
- **Prioriteta:** P2

### SRCH-015: Rocno iskanje prek UI
- **Naziv:** Rocno iskanje prek vnosnih polj v UI
- **Opis:** Preveri `doManualSearch()` funkcijo iz `#manualSection`.
- **Koraki:**
  1. Odpri "Rocno iskanje / popravek" (`#manualSection` details element).
  2. Vnesi RFID kodo v `#searchInput` ali sifro v `#searchSifra`.
  3. Poslje iskanje.
- **Pricakovan rezultat:** Klice se `POST /search` z vnesenimi podatki. Rezultati se prikazejo v `#manualResults` kot `match-card` kartice z RFID, osebo, artiklom in gumbom "Potrdi".
- **Prioriteta:** P1

### SRCH-016: Filtriranje dropdown seznama neskeniranih
- **Naziv:** Filtriranje neskeniranih garmentov v dropdown
- **Opis:** Preveri `filterDropdown()` iskanje po imenu, sifri, zadnjih 6 RFID, artiklu, velikosti.
- **Koraki:**
  1. Odpri "Rocno iskanje" (details toggle nalozi `loadUnscannedDropdown()`).
  2. Vnesi del imena osebe v `#dropdownFilter`.
- **Pricakovan rezultat:** `allUnscannedGarments` se filtrira. Prikaze se samo garmente kjer `person`, `article_num`, `rfid_last6`, `article` ali `size` vsebuje iskalni niz. Prikaz v `#dropdownList`.
- **Prioriteta:** P1

### SRCH-017: Omejitev neskeniranih garmentov na 2000
- **Naziv:** Dropdown vrne max 2000 neskeniranih
- **Opis:** Preveri, da `GET /unscanned-garments` vrne max 2000 zapisov razvrscenih po oseba, sifra, id.
- **Koraki:**
  1. V bazo nalozi vec kot 2000 neskeniranih garmentov.
  2. Klici `GET /unscanned-garments`.
- **Pricakovan rezultat:** Vrnjenih je tocno 2000 garmentov. Razvrsceni so po `person, article_num, id`.
- **Prioriteta:** P3

### SRCH-018: Iskanje z RFID citalnikom (Bluetooth HID)
- **Naziv:** RFID skeniranje prek Bluetooth citalnika
- **Opis:** Preveri, da RFID citalnik v HID nacinu poslje kodo v `#readerInput` in prozori iskanje.
- **Koraki:**
  1. Vklopi "RFID citalnik" v nastavitvah (`toggleSetting('rfidReader', ...)`).
  2. Preveri, da se prikaze `#readerPanel` z vnosnim poljem.
  3. Simuliraj vnos RFID kode (min 6 znakov) in pritisk Enter v `#readerInput`.
- **Pricakovan rezultat:** `processReaderScan(code)` se klice. `#readerStatus` prikazuje "Iscem: {code}...". Izvede se `POST /search` z `query: rfidCode`. Glede na rezultat se prikaze potrditev, opozorilo "ze skenirano", ali "ni najdeno".
- **Prioriteta:** P0

### SRCH-019: RFID citalnik - prekratek vnos (< 6 znakov)
- **Naziv:** Zavrnitev prekratke RFID kode iz citalnika
- **Opis:** Preveri, da se kode krajse od 6 znakov ignorirajo.
- **Koraki:**
  1. Vklopi RFID citalnik.
  2. Vnesi "ABC" in pritisni Enter v `#readerInput`.
- **Pricakovan rezultat:** `processReaderScan` se NE klice (pogoj `code.length >= 6`). Ni odziva.
- **Prioriteta:** P2

### SRCH-020: RFID citalnik - ohranitev fokusa
- **Naziv:** Polje citalnika ohrani fokus po izgubi
- **Opis:** Preveri, da se `#readerInput` samodejno ponovno fokusira po 200ms.
- **Koraki:**
  1. Vklopi RFID citalnik.
  2. Klikni drugam na stran (blur event na `#readerInput`).
- **Pricakovan rezultat:** Po 200ms se fokus vrne na `#readerInput` (ko je `rfidReaderEnabled = true`).
- **Prioriteta:** P2

### SRCH-021: Iskanje s posebnimi znaki
- **Naziv:** Iskanje z vneseno posebno znacko (-, /, presledki)
- **Opis:** Preveri, da iskanje pravilno obravnava posebne znake v sifri.
- **Koraki:**
  1. Poslje `POST /search` z `sifra_artikla: "184-360-01"`.
- **Pricakovan rezultat:** `normalize_sifra` odstrani vezaje in presledke. Iskanje se izvede z normalizirano vrednostjo "18436001". Ce obstaja ujemanje, se vrne zadetek.
- **Prioriteta:** P1

### SRCH-022: Iskanje z malimi crkami
- **Naziv:** Case-insensitive iskanje
- **Opis:** Preveri, da se vsi iskalni parametri pretvorijo v velike crke.
- **Koraki:**
  1. Poslje `POST /search` z `query: "301588f80000000000005d82d4"` (male crke).
- **Pricakovan rezultat:** `query = data.query.strip().upper()` pretvori v "301588F80000000000005D82D4". Iskanje najde ujemanje enako kot z velikimi crkami.
- **Prioriteta:** P1

### SRCH-023: Omejitev rezultatov iskanja na 10
- **Naziv:** Max 10 zadetkov pri iskanju
- **Opis:** Preveri, da STEP 2 in STEP 3 vrneta max 10 zadetkov (`.matches[:10]`).
- **Koraki:**
  1. V bazo nalozi 20 garmentov z isto sifro artikla.
  2. Poslje `POST /search` z `sifra_artikla`.
- **Pricakovan rezultat:** `matches` vsebuje tocno 10 elementov, razvrscenih po `rfid_score` padajoce.
- **Prioriteta:** P2

### SRCH-024: Prikaz "ze skenirano" zadetka v UI
- **Naziv:** Opozorilo za ze skeniran garment v rezultatih iskanja
- **Opis:** Preveri, da se ze skenirani garment prikazejo z oznako in brez gumba "Potrdi".
- **Koraki:**
  1. V bazi oznaci garment kot scanned.
  2. Iskanje ga najde in vrne z `is_scanned: true`.
- **Pricakovan rezultat:** V `showManualResults` se kartica prikaze z razredom `already-green` in badge-em "ZE SKENIRANO". Gumb "Potrdi" ni prikazan (pogoj `!m.is_scanned`).
- **Prioriteta:** P1

### SRCH-025: Levenshtein razdalja za fuzzy matching
- **Naziv:** Fuzzy matching z Levenshtein razdaljo
- **Opis:** Preveri delovanje `levenshtein()` funkcije za priblizno ujemanje.
- **Koraki:**
  1. Izracunaj `levenshtein("301588F8", "301589F8")`.
  2. Izracunaj `levenshtein("ABC", "ABCD")`.
- **Pricakovan rezultat:** Primer 1 vrne 1 (ena zamenjava). Primer 2 vrne 1 (en vstavek). Funkcija pravilno izracuna minimalno stevilo operacij (vstavi, izbrisi, zamenjaj).
- **Prioriteta:** P3

---

## 3. SCAN CONFIRMATION (CONF-001 do CONF-020)

### CONF-001: Uspesna potrditev garment-a
- **Naziv:** Potrditev skena z veljavnim garment_id
- **Opis:** Preveri, da `POST /confirm` uspesno posodobi status garment-a na "scanned".
- **Koraki:**
  1. Pripravi neskeniran garment (status = 'unscanned') z id=42.
  2. Poslje `POST /confirm` z `{"garment_id": 42, "ocr_rfid": "301588F8..."}`.
- **Pricakovan rezultat:** Odgovor: `{"success": true, "id": 42, "db_rfid": "...", "db_person": "...", "db_article": "...", "db_article_num": "...", "db_size": "..."}`. V bazi: garment.status = "scanned", garment.scanned_at je nastavljen, garment.ocr_rfid je shranjen. V scan_log: nov vnos z action "confirmed".
- **Prioriteta:** P0

### CONF-002: Double-scan prevencija - ze skeniran garment
- **Naziv:** Zavrnitev potrditve ze skeniranega garment-a
- **Opis:** Preveri, da potrditev ze skeniranega garment-a vrne napako.
- **Koraki:**
  1. Garment z id=42 ima status = 'scanned'.
  2. Poslje `POST /confirm` z `{"garment_id": 42}`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "already_scanned": true, "error": "Artikel je ze skeniran"}`. Status v bazi se ne spremeni.
- **Prioriteta:** P0

### CONF-003: Prikaz "ZE SKENIRANO" v UI ob double-scan
- **Naziv:** UI prikaz opozorila ob dvojnem skenu
- **Opis:** Preveri, da se ob poskusu ponovnega skena prikaze oranzen opozorilni prikaz.
- **Koraki:**
  1. Skeniraj nalepko garment-a ki je ze skeniran.
  2. Opazuj UI odziv.
- **Pricakovan rezultat:** Prikazana je kartica z oranzhim robom (`border: 3px solid #ffa502`), naslovom "ZE SKENIRANO!", RFID kodo in imenom osebe. Toast: "POZOR: Ze skenirano!" (rdec). Zvok: `playBeep('warning')`.
- **Prioriteta:** P0

### CONF-004: Potrditev neobstojecega garment-a
- **Naziv:** Napaka pri potrditvi neobstojecega ID-ja
- **Opis:** Preveri, da `POST /confirm` z neobstojecim garment_id vrne napako.
- **Koraki:**
  1. Poslje `POST /confirm` z `{"garment_id": 999999}`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Artikel ne obstaja"}`.
- **Prioriteta:** P1

### CONF-005: Transactional double-scan prevencija (race condition)
- **Naziv:** Atomarna prevencija dvojne potrditve v transakciji
- **Opis:** Preveri, da `WHERE status != 'scanned'` v UPDATE stavku preprecuje race condition.
- **Koraki:**
  1. Poslje dva socasna `POST /confirm` zahtevka za isti garment_id.
- **Pricakovan rezultat:** Samo en zahtevek uspe (rowcount = 1). Drugi dobi `{"success": false, "already_scanned": true}` ker `cur.rowcount == 0` po UPDATE. Transakcija drugega se rollback-a.
- **Prioriteta:** P0

### CONF-006: Avtomatska potrditev ob auto_confirmable zadetku
- **Naziv:** Samodejna potrditev brez uporabniske interakcije
- **Opis:** Preveri, da se ob `auto_confirmable: true` zadetku samodejno klice `/confirm`.
- **Koraki:**
  1. Skeniraj nalepko, ki vrne exact RFID match ali sifra-first z visokim margin.
  2. Opazuj, da UI samodejno potrditev brez klika.
- **Pricakovan rezultat:** V `processImage` se ob `best.auto_confirmable` takoj poslje `POST /confirm`. Prikazano je zeleno sporocilo "POTRJENO" z vsemi podatki iz baze. Toast: "Potrjeno!". Zvok: `playBeep('success')`.
- **Prioriteta:** P0

### CONF-007: Rocna potrditev iz match rezultatov
- **Naziv:** Rocna potrditev prek gumba "Potrdi" v zadetkih
- **Opis:** Preveri `confirmManual()` funkcijo iz rocnega iskanja.
- **Koraki:**
  1. Iskanje vrne zadetke ki niso auto_confirmable.
  2. UI prikaze kartice z gumbom "Potrdi".
  3. Klikni "Potrdi" na zeleni kartici.
- **Pricakovan rezultat:** Gumb se onemogoci (`disabled`). Klice se `POST /confirm` z `garment_id`. Ob uspehu: gumb se spremeni v "Potrjeno!" z razredom `btn-secondary`. Toast: "Potrjeno! ID {id}". Zvok: `playBeep('success')`. `loadScanHistory()` in `updateScanCounter()` se osvezita.
- **Prioriteta:** P0

### CONF-008: Rocna potrditev iz dropdown seznama
- **Naziv:** Potrditev prek dropdown seznama neskeniranih
- **Opis:** Preveri potrditev iz `renderDropdown()` seznama.
- **Koraki:**
  1. Odpri "Rocno iskanje / popravek".
  2. Pocakaj na nalaganje dropdown seznama (`loadUnscannedDropdown()`).
  3. Najdi garment in klikni "Potrdi".
- **Pricakovan rezultat:** `confirmManual(g.id, btn)` se izvede. Po uspehu se garment odstrani iz `allUnscannedGarments` in dropdown se posodobi (`filterDropdown()`).
- **Prioriteta:** P1

### CONF-009: Undo (razveljavitev) zadnjega skena
- **Naziv:** Razveljavitev potrjenega skena
- **Opis:** Preveri, da `POST /undo` ponastavi garment status na "unscanned".
- **Koraki:**
  1. Potrdi garment (status postane "scanned").
  2. Klikni gumb "Razveljavi" (`btn-undo`) ki se prikaze pod kartico potrditve.
  3. Ali poslje `POST /undo` z `{"garment_id": 42}`.
- **Pricakovan rezultat:** Odgovor: `{"success": true, "id": 42}`. V bazi: garment.status = "unscanned", scanned_at = NULL. Nov vnos v scan_log z action "undo". UI: gumb se spremeni v "Razveljavljeno" z zmanjsano opacity. Toast: "Razveljavljeno! ID 42" (vijolicast). Zvok: `playBeep('warning')`.
- **Prioriteta:** P0

### CONF-010: Undo gumb izgine po 30 sekundah
- **Naziv:** Casovna omejitev gumba Razveljavi
- **Opis:** Preveri, da se gumb "Razveljavi" skrije po 30 sekundah.
- **Koraki:**
  1. Potrdi garment - prikaze se gumb "Razveljavi".
  2. Pocakaj 30 sekund brez klika.
- **Pricakovan rezultat:** `setTimeout` po 30000ms nastavi `undoBtn.style.display = 'none'`. Gumb ni vec viden.
- **Prioriteta:** P1

### CONF-011: Undo napaka - neobstojec garment
- **Naziv:** Napaka pri razveljavitvi neobstojecega garment-a
- **Opis:** Preveri obnasanje ob napaki pri undo.
- **Koraki:**
  1. Poslje `POST /undo` z `{"garment_id": 999999}`.
- **Pricakovan rezultat:** Transakcija se izvede (UPDATE ne najde vrstice, a ne vrze napake). Odgovor: `{"success": true}`. Ce pride do SQL napake: `{"success": false, "error": "Napaka pri razveljavitvi. Poskusite ponovno."}`.
- **Prioriteta:** P2

### CONF-012: Dodajanje neznane kode (add-unknown)
- **Naziv:** Dodajanje neznane RFID kode v bazo
- **Opis:** Preveri `POST /add-unknown` ko iskanje ne najde zadetka.
- **Koraki:**
  1. Skeniraj nalepko ki ne ustreza nobenemu garmentu.
  2. Sistem samodejno klice `/add-unknown` z OCR podatki.
- **Pricakovan rezultat:** Odgovor: `{"success": true, "id": <novi_id>}`. V bazi: nov garment s status "unknown", scanned_at = NOW(). V scan_log: action "added_unknown". UI: rdeca kartica "NI NAJDENO" z opisom "Dodano kot neznana koda (rdeca vrstica)".
- **Prioriteta:** P0

### CONF-013: Dodajanje neznane z vsemi OCR podatki
- **Naziv:** Neznani vnos ohrani OCR prebrane podatke
- **Opis:** Preveri, da se OCR podatki (sifra, velikost) shranijo pri dodajanju neznane kode.
- **Koraki:**
  1. OCR prebere RFID, sifro in velikost, a ne najde ujemanja.
  2. `/add-unknown` se klice z `rfid_code`, `article_num`, `size`.
- **Pricakovan rezultat:** V bazi: nov garment z `article_num` = OCR sifra, `size` = OCR velikost, `rfid_code` in `ocr_rfid` = prebrana RFID koda.
- **Prioriteta:** P1

### CONF-014: Batch potrditev vec garmentov hkrati
- **Naziv:** Paketna potrditev prek /batch-confirm
- **Opis:** Preveri `POST /batch-confirm` za potrditev vec garmentov naenkrat.
- **Koraki:**
  1. Pripravi 3 neskenirane garmente (id: 10, 11, 12).
  2. Poslje `POST /batch-confirm` z `{"items": [{"garment_id": 10, "ocr_rfid": "..."}, {"garment_id": 11, "ocr_rfid": "..."}, {"garment_id": 12, "ocr_rfid": "..."}]}`.
- **Pricakovan rezultat:** Odgovor: `{"results": [{"garment_id": 10, "success": true}, ...], "confirmed": 3}`. Vsi trije garment-i imajo status "scanned" v bazi. Tri vrstice v scan_log z action "confirmed".
- **Prioriteta:** P1

### CONF-015: Batch potrditev - prazen seznam
- **Naziv:** Zavrnitev praznega batch zahtevka
- **Opis:** Preveri, da prazen `items` seznam vrne napako.
- **Koraki:**
  1. Poslje `POST /batch-confirm` z `{"items": []}`.
- **Pricakovan rezultat:** HTTP 400: "No items provided".
- **Prioriteta:** P2

### CONF-016: Batch potrditev - delna uspesnost
- **Naziv:** Batch z nekaterimi ze skeniranimi
- **Opis:** Preveri, da batch obdela vsak garment neodvisno.
- **Koraki:**
  1. Garment 10 je ze skeniran, garment 11 in 12 sta neskeniranana.
  2. Poslje `POST /batch-confirm` z vsemi tremi.
- **Pricakovan rezultat:** Odgovor: `{"results": [{"garment_id": 10, "success": true}, {"garment_id": 11, "success": true}, {"garment_id": 12, "success": true}], "confirmed": 2}`. Garment 10 ze ima status scanned (UPDATE ne spremeni nic), a se ne obravnava kot napaka v batch-u. Garment 11 in 12 sta posodobljena.
- **Prioriteta:** P2

### CONF-017: Prikaz potrditve v overlay-ju
- **Naziv:** Samodejno prikazan overlay po potrditvi
- **Opis:** Preveri `showScanOverlay()` ob uspesni potrditvi.
- **Koraki:**
  1. Skeniraj in potrdi garment (auto ali rocno).
  2. Opazuj overlay `#scanOverlay`.
- **Pricakovan rezultat:** Overlay z razredom `visible` se prikaze za 2000ms (tip "confirmed"). Vsebuje klonirano kartico potrditve. Progress bar se zmanjsuje od 100% do 0% v 2s. Klik na overlay ga zapre (`dismissOverlay()`).
- **Prioriteta:** P1

### CONF-018: Scan history po potrditvi
- **Naziv:** Posodobitev zgodovine po potrditvi
- **Opis:** Preveri, da se `loadScanHistory()` klice po vsaki potrditvi/undo in prikazuje zadnjih 15 akcij.
- **Koraki:**
  1. Potrdi garment.
  2. Preveri `#historyList` v `#scanHistory`.
- **Pricakovan rezultat:** `GET /scan-history` vrne zadnjih 15 vnosov iz scan_log z `action`, `rfid_code`, `person`, `time_ago`. Prikazani so v `#historyList` z ikonami: potrjeno, neznano (X), razveljavljeno (pusuica).
- **Prioriteta:** P1

### CONF-019: Stevec skeniranj po potrditvi
- **Naziv:** Posodobitev stevca skeniranih po potrditvi
- **Opis:** Preveri, da se `updateScanCounter()` posodobi po vsaki akciji.
- **Koraki:**
  1. Zapomni si stevilo v `#scanCountBig`.
  2. Potrdi garment.
  3. Preveri stevilo v `#scanCountBig`.
- **Pricakovan rezultat:** `GET /stats` vrne posodobljene stevce. `#scanCountBig` se poveca za 1. `#miniRemaining` se zmanjsa za 1. Ce je rdecih > 0, se prikaze badge (`#scannerBadge`).
- **Prioriteta:** P1

### CONF-020: SSE real-time obvestilo ob potrditvi drugega uporabnika
- **Naziv:** Real-time posodobitev prek SSE ob potrditvi
- **Opis:** Preveri, da se ob potrditvi na drugem odjemalcu poslje SSE event.
- **Koraki:**
  1. Odpri aplikacijo na dveh napravah (Uporabnik A in B).
  2. Uporabnik A potrdi garment.
  3. Opazuj odziv na napravi Uporabnika B.
- **Pricakovan rezultat:** Streznik poklice `emit_event("scan_confirmed", ...)`. Na napravi B: `handleSSEvent` prejme event prek `EventSource('/events/stream')`. Klice se `updateScanCounter()`. Prikazan je toast: "{email} potrdil artikel" (modre barve).
- **Prioriteta:** P2
