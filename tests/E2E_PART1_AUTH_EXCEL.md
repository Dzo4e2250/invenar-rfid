# 1. AUTH - Avtentikacija (AUTH-001 do AUTH-020)

---

### AUTH-001
- **Naziv:** Uspesna prijava z veljavnimi podatki
- **Opis:** Uporabnik se prijavi z obstojecim e-postnim naslovom in pravilnim geslom.
- **Koraki:**
  1. Odpri brskalnik in navigiraj na `/login`.
  2. V polje `#email` vnesi veljaven e-postni naslov (npr. `user@example.com`).
  3. V polje `#password` vnesi pravilno geslo.
  4. Klikni gumb `#loginBtn` ("Prijava").
- **Pricakovan rezultat:** Streznik vrne JSON `{"success": true}`, brskalnik nastavi piskot `session_token` (httponly, samesite=lax, max_age=604800), uporabnik je preusmerjen na glavno stran (`/`). V tabeli `rfid_scanner.sessions` obstaja nov zapis s tokenom (64 hex znakov) in `expires_at` nastavljen na NOW() + 7 dni.
- **Prioriteta:** P0

---

### AUTH-002
- **Naziv:** Prijava z napacnim geslom
- **Opis:** Uporabnik vnese veljavno e-posto, a napacno geslo.
- **Koraki:**
  1. Odpri `/login`.
  2. V `#email` vnesi registrirano e-posto.
  3. V `#password` vnesi napacno geslo.
  4. Klikni `#loginBtn`.
- **Pricakovan rezultat:** Streznik vrne JSON `{"success": false, "error": "Napacna e-posta ali geslo"}`. Piskot `session_token` ni nastavljen. V tabeli `rfid_scanner.login_attempts` se pojavi nov zapis z IP naslovom uporabnika. Element `#error` prikaze sporocilo napake.
- **Prioriteta:** P0

---

### AUTH-003
- **Naziv:** Prijava z neobstojecim e-postnim naslovom
- **Opis:** Uporabnik vnese e-posto, ki ne obstaja v tabeli `rfid_scanner.app_users`.
- **Koraki:**
  1. Odpri `/login`.
  2. V `#email` vnesi `neobstaja@test.com`.
  3. V `#password` vnesi poljubno geslo.
  4. Klikni `#loginBtn`.
- **Pricakovan rezultat:** Odgovor: `{"success": false, "error": "Napacna e-posta ali geslo"}`. Zapis v `login_attempts` se kreira. Sporocilo napake ne razkrije ali e-posta obstaja ali ne (enako sporocilo kot pri napacnem geslu).
- **Prioriteta:** P0

---

### AUTH-004
- **Naziv:** Prijava s praznimi polji
- **Opis:** Uporabnik poskusi prijavo brez vnosa e-poste ali gesla.
- **Koraki:**
  1. Odpri `/login`.
  2. Pusti polje `#email` prazno.
  3. Pusti polje `#password` prazno.
  4. Klikni `#loginBtn`.
- **Pricakovan rezultat:** Frontend validacija prikaze sporocilo "Vnesi e-posto in geslo" v elementu `#error`. Ce se zahteva vseeno poslje na streznik, vrne `{"success": false, "error": "Vnesi e-posto in geslo"}`. Prijava ni izvedena.
- **Prioriteta:** P1

---

### AUTH-005
- **Naziv:** Prijava s praznim geslom in izpolnjeno e-posto
- **Opis:** Uporabnik vnese e-posto, geslo pusti prazno.
- **Koraki:**
  1. Odpri `/login`.
  2. V `#email` vnesi `user@example.com`.
  3. Polje `#password` pusti prazno.
  4. Klikni `#loginBtn`.
- **Pricakovan rezultat:** Frontend prikaze "Vnesi e-posto in geslo". Streznik vrne `{"success": false, "error": "Vnesi e-posto in geslo"}` ce se zahteva poslje.
- **Prioriteta:** P1

---

### AUTH-006
- **Naziv:** Rate limiting - blokada po 5 neuspelih poskusih
- **Opis:** Streznik blokira IP naslov po 5 neuspelih poskusih prijave v 5 minutah (MAX_LOGIN_ATTEMPTS=5, LOGIN_WINDOW=300s).
- **Koraki:**
  1. Odpri `/login`.
  2. 5-krat zaporedoma posiji POST `/login` z napacnim geslom z istega IP naslova.
  3. Posiji 6. poskus prijave (z veljavnimi ali neveljavnimi podatki).
- **Pricakovan rezultat:** Prvih 5 poskusov vrne `{"success": false, "error": "Napacna e-posta ali geslo"}`. Sesti poskus vrne HTTP 429 z `{"success": false, "error": "Prevec poskusov. Pocakajte 5 minut."}`. V tabeli `rfid_scanner.login_attempts` je 5 zapisov za ta IP naslov.
- **Prioriteta:** P0

---

### AUTH-007
- **Naziv:** Rate limiting - potek blokade po 5 minutah
- **Opis:** Po preteku 5-minutnega okna se stevec neuspelih poskusov ponastavi.
- **Koraki:**
  1. Sprozi rate limiting (5 neuspelih poskusov).
  2. Pocakaj 5 minut (ali simuliraj s premikanjem casovnih zapisov v bazi).
  3. Posiji nov poskus prijave z veljavnimi podatki.
- **Pricakovan rezultat:** Prijava uspe. Streznik ne vrne vec HTTP 429. Stari zapisi v `login_attempts` (starejsi od 1 ure) so izbrisani s ciscenjem (`DELETE ... WHERE attempted_at < NOW() - INTERVAL '1 hour'`).
- **Prioriteta:** P1

---

### AUTH-008
- **Naziv:** Uspesna odjava
- **Opis:** Prijavljeni uporabnik se odjavi.
- **Koraki:**
  1. Prijavi se z veljavnimi podatki.
  2. Posiji POST zahtevo na `/logout` s piskotom `session_token`.
- **Pricakovan rezultat:** Streznik izbrise sejo iz tabele `rfid_scanner.sessions`, odstrani `session_token` iz predpomnilnika (invalidate_session_cache), zbrise piskot `session_token` iz brskalnika (delete_cookie). Uporabnik je preusmerjen na `/login` (RedirectResponse).
- **Prioriteta:** P0

---

### AUTH-009
- **Naziv:** Dostop do zasticene poti brez prijave
- **Opis:** Neprijavljen uporabnik poskusa dostopati do zasticene poti.
- **Koraki:**
  1. Brez prijave (brez piskota `session_token`) navigiraj na `/` (glavna stran).
- **Pricakovan rezultat:** AuthMiddleware preusmeri uporabnika na `/login` (HTTP 302 RedirectResponse). Vsebina zasticene strani ni prikazana.
- **Prioriteta:** P0

---

### AUTH-010
- **Naziv:** Dostop do zasticene API poti brez prijave (JSON zahteva)
- **Opis:** Neprijavljen odjemalec poslje JSON zahtevo na zasticen endpoint.
- **Koraki:**
  1. Posiji GET zahtevo na `/stats` brez piskota, z glavo `Accept: application/json`.
- **Pricakovan rezultat:** Streznik vrne HTTP 401 z `{"error": "Prijava je potrebna"}` namesto preusmeritve. AuthMiddleware zazna JSON zahtevo prek `content-type` ali `accept` glave.
- **Prioriteta:** P0

---

### AUTH-011
- **Naziv:** Javne poti so dostopne brez prijave
- **Opis:** Poti v `PUBLIC_PATHS` morajo biti dostopne brez avtentikacije.
- **Koraki:**
  1. Brez prijave posiji GET zahteve na: `/login`, `/health`, `/favicon.ico`, `/manifest.json`, `/sw.js`, `/icon-192.png`.
- **Pricakovan rezultat:** Vse zahteve vrnejo uspesen odgovor (ne 401, ne preusmeritev na `/login`). Stran `/login` vrne HTML z login obrazcem.
- **Prioriteta:** P1

---

### AUTH-012
- **Naziv:** Neveljavni session token
- **Opis:** Uporabnik ima piskot z neveljavnim tokenom, ki ne obstaja v bazi.
- **Koraki:**
  1. Nastavi piskot `session_token` na nakljucno vrednost (npr. `abc123invalid`).
  2. Navigiraj na `/`.
- **Pricakovan rezultat:** AuthMiddleware ne najde uporabnika v predpomnilniku niti v bazi (`get_session_user` vrne None). Uporabnik je preusmerjen na `/login`.
- **Prioriteta:** P1

---

### AUTH-013
- **Naziv:** Potecena seja (token expired)
- **Opis:** Uporabnikov token v bazi ima `expires_at` v preteklosti.
- **Koraki:**
  1. Prijavi se uspesno.
  2. V bazi rocno nastavi `expires_at` na pretekli datum za ta token.
  3. Osvezi stran ali pocakaj da se predpomnilnik (SESSION_CACHE_TTL=60s) iztece.
  4. Navigiraj na `/`.
- **Pricakovan rezultat:** Poizvedba `get_session_user` vrne None, ker `expires_at > NOW()` ni izpolnjen. Uporabnik je preusmerjen na `/login`.
- **Prioriteta:** P1

---

### AUTH-014
- **Naziv:** Session predpomnilnik (cache hit)
- **Opis:** Preveri da se seja bere iz predpomnilnika namesto iz baze znotraj TTL okna.
- **Koraki:**
  1. Prijavi se uspesno.
  2. Posiji vec zaporednih zahtev na zasticen endpoint (npr. `/stats`) v roku 60 sekund.
- **Pricakovan rezultat:** Prva zahteva povzroci poizvedbo v bazi in shrani rezultat v `_session_cache` s TTL 60 sekund. Nadaljne zahteve berejo iz predpomnilnika (brez DB klica). Token se premakne na konec OrderedDict z `move_to_end`.
- **Prioriteta:** P2

---

### AUTH-015
- **Naziv:** Session predpomnilnik - izteceni vnos
- **Opis:** Po 60 sekundah se vnos iz predpomnilnika iztece in se ponovno preveri v bazi.
- **Koraki:**
  1. Prijavi se uspesno.
  2. Pocakaj vec kot 60 sekund (SESSION_CACHE_TTL).
  3. Posiji zahtevo na zasticen endpoint.
- **Pricakovan rezultat:** Predpomnilnik zazna da je `now >= expiry`, izbrise vnos iz `_session_cache`, poizve bazo. Ce je seja se veljavna, se uporabnik ponovno shrani v predpomnilnik.
- **Prioriteta:** P2

---

### AUTH-016
- **Naziv:** Session predpomnilnik - omejitev velikosti (LRU eviction)
- **Opis:** Predpomnilnik ima omejitev na 200 vnosov (_SESSION_CACHE_MAX=200).
- **Koraki:**
  1. Ustvari 201 razlicnih sej (201 razlicnih tokenov).
  2. Posiji zahteve z vsakim tokenom.
- **Pricakovan rezultat:** Ko predpomnilnik preseze 200 vnosov, se najstarejsi vnos (first item v OrderedDict) odstrani z `popitem(last=False)`. Predpomnilnik nikoli ne preseze 200 vnosov.
- **Prioriteta:** P3

---

### AUTH-017
- **Naziv:** E-posta je case-insensitive pri prijavi
- **Opis:** E-postni naslov se pretvori v male crke pred preverjanjem.
- **Koraki:**
  1. Registriraj uporabnika z e-posto `User@Example.com`.
  2. Prijavi se z e-posto `USER@EXAMPLE.COM`.
  3. Prijavi se z e-posto `user@example.com`.
- **Pricakovan rezultat:** Obe prijavi uspeta. Koda izvaja `email.strip().lower()` in poizvedba uporablja `LOWER(email) = %s`.
- **Prioriteta:** P1

---

### AUTH-018
- **Naziv:** Avtomaticna nadgradnja gesla iz PBKDF2 v bcrypt
- **Opis:** Ce ima uporabnik stari PBKDF2 hash, se ob uspesni prijavi nadgradi na bcrypt.
- **Koraki:**
  1. V bazi nastavi `password_hash` na PBKDF2 hash (brez predpone `$2b$`).
  2. Prijavi se z veljavnim geslom.
- **Pricakovan rezultat:** Prijava uspe. `verify_password` prepozna PBKDF2 hash in ga verificira. Nato se poklice `upgrade_password_hash`, ki posodobi hash v bazi na bcrypt format (zacne z `$2b$`). Ob naslednji prijavi se uporabi bcrypt verifikacija.
- **Prioriteta:** P2

---

### AUTH-019
- **Naziv:** Piskot session_token atributi
- **Opis:** Preveri da ima piskot pravilne varnostne atribute.
- **Koraki:**
  1. Prijavi se uspesno.
  2. Preglej piskot `session_token` v brskalniku (DevTools > Application > Cookies).
- **Pricakovan rezultat:** Piskot ima naslednje atribute: `httponly=True` (nedostopen iz JavaScript), `samesite=lax`, `max_age=604800` (7 dni). Atribut `secure=True` je nastavljen samo ce je `IS_PRODUCTION=True` (okolje ENVIRONMENT=production). V razvojnem okolju je `secure=False`.
- **Prioriteta:** P1

---

### AUTH-020
- **Naziv:** Enter tipka v login obrazcu
- **Opis:** Tipka Enter sprozji prijavo ali premik fokusa.
- **Koraki:**
  1. Odpri `/login`.
  2. V polju `#email` pritisni Enter.
  3. V polju `#password` pritisni Enter.
- **Pricakovan rezultat:** Pritisk Enter v polju `#email` premakne fokus na polje `#password` (event listener `keydown` klice `document.getElementById('password').focus()`). Pritisk Enter v polju `#password` poklice funkcijo `doLogin()` in sprozi prijavo.
- **Prioriteta:** P2

---

# 2. EXCEL UPLOAD - Nalaganje Excel datotek (EXCEL-001 do EXCEL-025)

---

### EXCEL-001
- **Naziv:** Uspesen upload ene .xlsx datoteke v nacinu "replace"
- **Opis:** Uporabnik nalozi veljavno .xlsx datoteko s RFID kodami v nacinu zamenjave.
- **Koraki:**
  1. Prijavi se v aplikacijo.
  2. Na zavihku z nastavitvami klikni gumb `#modeReplace` ("Zamenjaj vse").
  3. Klikni gumb "Nalozi Excel (.xlsx)" ki sprozi `document.getElementById('excelInput').click()`.
  4. Izberi veljavno .xlsx datoteko z vsaj 10 vrsticami, ki vsebuje stolpec s hex RFID kodami (16+ znakov).
- **Pricakovan rezultat:** POST `/upload-excel?mode=replace` vrne `{"success": true, "total_rows": N, "skipped": 0, "mode": "replace", "columns_detected": {...}}`. Vsi predhodni zapisi v `rfid_scanner.garments` so izbrisani (DELETE). Novi zapisi so vstavljeni s statusom `unscanned`. Toast prikaze "Excel nalozen! N novih vrstic". Statistika (`/stats`) se osvezi.
- **Prioriteta:** P0

---

### EXCEL-002
- **Naziv:** Uspesen upload ene .xlsx datoteke v nacinu "append"
- **Opis:** Uporabnik nalozi datoteko v nacinu dodajanja k obstojecim podatkom.
- **Koraki:**
  1. Najprej nalozi prvo datoteko v nacinu "replace" (za zacetne podatke).
  2. Klikni gumb `#modeAppend` ("Dodaj k obstojecim").
  3. Nalozi drugo .xlsx datoteko z razlicnimi RFID kodami.
- **Pricakovan rezultat:** POST `/upload-excel?mode=append` vrne `{"success": true, "total_rows": N, "skipped": 0, "mode": "append"}`. Obstojeci zapisi v `rfid_scanner.garments` niso izbrisani. Novi zapisi so dodani. Skupno stevilo v `/stats` je vsota obeh datotek.
- **Prioriteta:** P0

---

### EXCEL-003
- **Naziv:** Append nacin - preskakovanje duplikatov
- **Opis:** Pri nalaganju v nacinu "append" se duplikati (enaka RFID koda) preskocijo.
- **Koraki:**
  1. Nalozi datoteko A z RFID kodami [R1, R2, R3] v nacinu "replace".
  2. Nalozi datoteko B z RFID kodami [R2, R3, R4] v nacinu "append".
- **Pricakovan rezultat:** Odgovor za datoteko B: `{"success": true, "total_rows": 1, "skipped": 2, "mode": "append"}`. Samo R4 je dodan. R2 in R3 sta preskocena ker `UPPER(rfid_code)` ze obstaja v `existing_rfids`. Toast prikaze "1 novih vrstic. 2 duplikatov preskocenih."
- **Prioriteta:** P0

---

### EXCEL-004
- **Naziv:** Upload vec datotek hkrati
- **Opis:** Uporabnik izbere vec .xlsx datotek naenkrat v datotecnem dialogu.
- **Koraki:**
  1. Klikni "Nalozi Excel (.xlsx)".
  2. V datotecnem dialogu izberi 3 veljavne .xlsx datoteke (datoteka A, B, C).
  3. Potrdi izbiro.
- **Pricakovan rezultat:** Frontend procesira datoteke zaporedoma. Prva datoteka uporabi izbran `excelUploadMode` (replace ali append). Vse naslednje datoteke (B, C) se nalagajo v nacinu "append" ne glede na izbiro (`var mode = (i === 0) ? excelUploadMode : 'append'`). Toast prikaze skupno stevilo vrstic "iz 3 datotek". Statistika se osvezi.
- **Prioriteta:** P1

---

### EXCEL-005
- **Naziv:** Upload vec datotek - napaka pri eni datoteki
- **Opis:** Ena od vec izbranih datotek je neveljavna, ostale so veljavne.
- **Koraki:**
  1. Izberi 3 datoteke: A.xlsx (veljavna), B.txt (neveljavna), C.xlsx (veljavna).
  2. Potrdi izbiro.
- **Pricakovan rezultat:** A.xlsx in C.xlsx se uspesno nalozita. Za B.txt se napaka shrani v array `errors`. Toast prikaze stevilo uspesno nalozenih vrstic. Locen toast (rdec) prikaze "Napake: B.txt: ..." Obdelava se ne ustavi ob prvi napaki.
- **Prioriteta:** P1

---

### EXCEL-006
- **Naziv:** Zavrnitev napacnega formata datoteke (ne-Excel)
- **Opis:** Uporabnik poskusi naloziti datoteko, ki ni .xlsx format.
- **Koraki:**
  1. Nalozi datoteko s koncnico .csv ali .pdf ali .txt.
- **Pricakovan rezultat:** Streznik preveri `file.content_type` in ce ni v dovoljenih tipih (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, `application/vnd.ms-excel`, `application/octet-stream`) vrne `{"success": false, "error": "Nepodprt format. Uporabite .xlsx datoteko."}`.
- **Prioriteta:** P0

---

### EXCEL-007
- **Naziv:** Zavrnitev prevelike datoteke (nad 50MB)
- **Opis:** Uporabnik poskusi naloziti Excel datoteko vecjo od 50MB.
- **Koraki:**
  1. Pripravi .xlsx datoteko vecjo od 50MB (MAX_EXCEL_SIZE = 50 * 1024 * 1024).
  2. Nalozi datoteko prek `/upload-excel`.
- **Pricakovan rezultat:** Streznik prebere vsebino (`await file.read()`), preveri `len(contents) > MAX_EXCEL_SIZE` in vrne `{"success": false, "error": "Datoteka je prevelika (max 50MB)."}`. Zacasna datoteka se izbrise v `finally` bloku.
- **Prioriteta:** P1

---

### EXCEL-008
- **Naziv:** Samodejno zaznavanje RFID stolpca
- **Opis:** Sistem samodejno zazna stolpec z RFID kodami na podlagi vzorcev podatkov.
- **Koraki:**
  1. Nalozi .xlsx datoteko kjer so RFID kode v stolpcu C (npr. `301588F8A2B1C3D4`).
  2. Preveri odgovor.
- **Pricakovan rezultat:** Funkcija `_auto_detect_columns` skenira prvih 10 vrstic podatkov. Stolpec je zaznan kot RFID ce vsaj 70% vzorcev ustreza regex `^[0-9A-Fa-f]{16,}$` in obstajata vsaj 2 vzorca. Odgovor vsebuje `"columns_detected": {"rfid": 3}`.
- **Prioriteta:** P0

---

### EXCEL-009
- **Naziv:** Napaka - RFID stolpec ni zaznan
- **Opis:** Nalozena datoteka ne vsebuje stolpca s prepoznavnimi RFID kodami.
- **Koraki:**
  1. Nalozi .xlsx datoteko ki vsebuje samo besedilo in stevilke (brez hex RFID kod).
- **Pricakovan rezultat:** `_auto_detect_columns` vrne `rfid: None`. Funkcija `parse_upload` sprozi `ValueError` z besedilom "RFID stolpec ni bil zaznan v Excel datoteki. Preverite da Excel vsebuje stolpec s hex RFID kodami (npr. 301588F8...).". Endpoint vrne `{"success": false, "error": "RFID stolpec ni bil zaznan..."}`.
- **Prioriteta:** P0

---

### EXCEL-010
- **Naziv:** Samodejno zaznavanje stolpca z imeni oseb
- **Opis:** Sistem zazna stolpec z imeni na podlagi vzorca (besedilo s presledki, 5+ znakov).
- **Koraki:**
  1. Nalozi .xlsx datoteko kjer stolpec vsebuje imena (npr. "Janez Novak", "Ana Horvat").
- **Pricakovan rezultat:** Stolpec je zaznan ce vsaj 70% vzorcev vsebuje presledek, ima 5+ znakov, vsebuje crke, in ne ustreza RFID vzorcu. `columns_detected` vsebuje `"person": N`.
- **Prioriteta:** P1

---

### EXCEL-011
- **Naziv:** Samodejno zaznavanje stolpca z velikostmi
- **Opis:** Sistem zazna stolpec z velikostmi oblacil.
- **Koraki:**
  1. Nalozi .xlsx datoteko s stolpcem ki vsebuje velikosti (S, M, L, XL, XXL, 42, 128).
- **Pricakovan rezultat:** Stolpec je zaznan ce vsaj 60% vzorcev ustreza regex `^(XXS|XS|S|M|L|XL|XXL|XXXL|\d{2,3})$` (case insensitive). `columns_detected` vsebuje `"size": N`.
- **Prioriteta:** P2

---

### EXCEL-012
- **Naziv:** Samodejno zaznavanje stolpca s sifro artikla
- **Opis:** Sistem zazna stolpec s kodami artiklov (npr. 1L7323, 8502).
- **Koraki:**
  1. Nalozi .xlsx datoteko s stolpcem ki vsebuje kode artiklov.
- **Pricakovan rezultat:** Stolpec je zaznan ce vsaj 50% vzorcev ustreza regex `^[0-9][A-Z][0-9]{3,}$|^\d{4,6}$`. `columns_detected` vsebuje `"article_num": N`.
- **Prioriteta:** P2

---

### EXCEL-013
- **Naziv:** Header-based fallback za zaznavanje stolpcev
- **Opis:** Ce samodejno zaznavanje po podatkih ne uspe, sistem proba zaznati stolpce po imenu glave.
- **Koraki:**
  1. Nalozi .xlsx datoteko z glavo "RFID" v stolpcu A, toda podatki ne ustrezajo hex vzorcu (manj kot 70%).
  2. Preveri columns_detected.
- **Pricakovan rezultat:** Sistem pade na header-based fallback in prepozna stolpec RFID po glavi ki vsebuje kljucno besedo iz seznama: `['rfid', 'tag', 'chip', 'koda', 'serijska']`. Podobno za person: `['person', 'oseba', 'name', 'ime', 'wearer', 'nosilec']`.
- **Prioriteta:** P2

---

### EXCEL-014
- **Naziv:** Prazne vrstice se preskocijo
- **Opis:** Vrstice brez RFID kode se preskocijo pri uvozu.
- **Koraki:**
  1. Nalozi .xlsx datoteko z 10 vrsticami, od katerih imajo 3 prazno RFID celico.
- **Pricakovan rezultat:** `parse_upload` preveri `if not rfid_code or not str(rfid_code).strip(): continue`. Odgovor `total_rows` je 7, ne 10. Samo vrstice z neprazno RFID kodo se vstavijo v bazo.
- **Prioriteta:** P1

---

### EXCEL-015
- **Naziv:** Atomicna transakcija pri uvozu - rollback ob napaki
- **Opis:** Ce pride do napake med uvozom, se vse spremembe razveljavijo.
- **Koraki:**
  1. Nalozi .xlsx datoteko ki bo povzrocila napako med vstavljanjem (npr. pokvarjeni podatki v sredini datoteke).
- **Pricakovan rezultat:** Koda uporablja `conn.autocommit = False` in `conn.rollback()` v except bloku. Nobeden zapis ni vstavljen v `rfid_scanner.garments`. Tabela ostane v prejsnjem stanju. Endpoint vrne `{"success": false, "error": "Napaka pri nalaganju Excel datoteke. Preverite format."}`.
- **Prioriteta:** P1

---

### EXCEL-016
- **Naziv:** Replace nacin izbrise vse obstojece zapise
- **Opis:** V nacinu "replace" se vsi predhodni zapisi izbrisejo pred uvozom.
- **Koraki:**
  1. Nalozi datoteko A z 50 vrsticami v nacinu "replace".
  2. Preveri da `/stats` kaze total=50.
  3. Nalozi datoteko B z 30 vrsticami v nacinu "replace".
- **Pricakovan rezultat:** Po drugem uvozu `/stats` kaze total=30 (ne 80). Koda izvede `DELETE FROM rfid_scanner.garments` pred vstavljanjem. Vsi predhodni zapisi (vkljucno s skeniranimi) so izgubljeni.
- **Prioriteta:** P0

---

### EXCEL-017
- **Naziv:** Zacasna datoteka se po uvozu izbrise
- **Opis:** Po obdelavi se zacasna datoteka izbrise iz `DATA_DIR`.
- **Koraki:**
  1. Nalozi .xlsx datoteko.
  2. Preveri vsebino mape `/app/data/` po uvozu.
- **Pricakovan rezultat:** V `finally` bloku se poklice `tmp_path.unlink(missing_ok=True)`. Datoteka `upload_*.xlsx` ne obstaja vec v `DATA_DIR`. To velja tudi ce pride do napake med obdelavo.
- **Prioriteta:** P2

---

### EXCEL-018
- **Naziv:** Upload zapise se shrani v tabelo uploads
- **Opis:** Vsak uspesen upload se zabelefi v tabeli `rfid_scanner.uploads`.
- **Koraki:**
  1. Nalozi .xlsx datoteko z imenom "podatki_2024.xlsx" in 100 vrsticami.
  2. Preveri tabelo `rfid_scanner.uploads`.
- **Pricakovan rezultat:** V tabeli `uploads` obstaja nov zapis z `filename='podatki_2024.xlsx'` in `total_rows=100`. Casovni zig `created_at` je nastavljen na trenutni cas.
- **Prioriteta:** P2

---

### EXCEL-019
- **Naziv:** Surovi podatki se shranijo v raw_data (JSONB)
- **Opis:** Za vsako vrstico se shrani celotna vrstica v JSONB polju.
- **Koraki:**
  1. Nalozi .xlsx datoteko z 8 stolpci.
  2. Preveri polje `raw_data` zapisa v `rfid_scanner.garments`.
- **Pricakovan rezultat:** Polje `raw_data` vsebuje JSON objekt s kljuci stevil stolpcev (npr. `{"1": "vrednost1", "2": "vrednost2", ...}`) in `_source_file` z imenom izvirne datoteke. Shranjeni so vsi stolpci do stolpca 42 (max_column + 1, omejeno na 43).
- **Prioriteta:** P3

---

### EXCEL-020
- **Naziv:** Neveljavni mode parameter
- **Opis:** Endpoint zavrne neveljaven mode parameter.
- **Koraki:**
  1. Posiji POST `/upload-excel?mode=delete` z veljavno datoteko.
  2. Posiji POST `/upload-excel?mode=` z veljavno datoteko.
  3. Posiji POST `/upload-excel?mode=REPLACE` z veljavno datoteko.
- **Pricakovan rezultat:** Endpoint ima validacijo `regex="^(replace|append)$"`. Vse tri zahteve vrnejo HTTP 422 (Validation Error) ker vrednost ne ustreza regex vzorcu. Dovoljeni sta samo vrednosti "replace" in "append" (male crke).
- **Prioriteta:** P1

---

### EXCEL-021
- **Naziv:** RFID koda se shrani kot string (ne stevilka)
- **Opis:** Hex RFID kode se pravilno shranijo kot tekst, tudi ce Excel celica vsebuje stevilko.
- **Koraki:**
  1. Nalozi .xlsx datoteko kjer so RFID kode shranjene kot stevilke (ne tekst).
  2. Preveri `rfid_code` v tabeli `garments`.
- **Pricakovan rezultat:** Koda izvede `str(rfid_code).strip()` za pretvorbo v tekst. RFID koda je shranjena kot tekst v bazi, brez izgube vodilnih nicel ali pretvorbe v znanstveno notacijo.
- **Prioriteta:** P1

---

### EXCEL-022
- **Naziv:** Upload brez prijave
- **Opis:** Neprijavljen uporabnik poskusi naloziti Excel datoteko.
- **Koraki:**
  1. Brez prijave posiji POST `/upload-excel` z veljavno datoteko in glavo `Accept: application/json`.
- **Pricakovan rezultat:** AuthMiddleware prestreze zahtevo in vrne HTTP 401 `{"error": "Prijava je potrebna"}`. Datoteka ni obdelana, noben zapis ni spremenjen.
- **Prioriteta:** P0

---

### EXCEL-023
- **Naziv:** Upload prazne .xlsx datoteke (samo glava, brez podatkov)
- **Opis:** Uporabnik nalozi Excel datoteko ki vsebuje samo glavo brez podatkovnih vrstic.
- **Koraki:**
  1. Ustvari .xlsx datoteko z 1 vrstico (samo glava).
  2. Nalozi datoteko v nacinu "replace".
- **Pricakovan rezultat:** Ce glava ne vsebuje RFID vzorcev in ni podatkovnih vrstic za analizo, `_auto_detect_columns` ne bo zaznal nobenega stolpca (vzorci so prazni). Ce RFID stolpec ni zaznan, vrne napako "RFID stolpec ni bil zaznan...". Ce je RFID zaznan po glavi (fallback), potem `total_rows=0` ker ni podatkovnih vrstic.
- **Prioriteta:** P2

---

### EXCEL-024
- **Naziv:** Case-insensitive RFID primerjava pri duplikatih
- **Opis:** Duplikati se prepoznajo ne glede na velike/male crke RFID kode.
- **Koraki:**
  1. Nalozi datoteko A z RFID kodo `301588f8a2b1c3d4` v nacinu "replace".
  2. Nalozi datoteko B z RFID kodo `301588F8A2B1C3D4` v nacinu "append".
- **Pricakovan rezultat:** Datoteka B prikaze `skipped: 1` ker koda primerja `rfid_code.upper()` z mnozico `existing_rfids` ki vsebuje `UPPER(rfid_code)` iz baze. Duplikat je zaznan kljub razlicnim velikostim crk.
- **Prioriteta:** P1

---

### EXCEL-025
- **Naziv:** Vecje stevilo stolpcev (do 42)
- **Opis:** Sistem pravilno obdela Excel datoteko z velikim stevilom stolpcev.
- **Koraki:**
  1. Nalozi .xlsx datoteko z 42 stolpci (vkljucno z RFID stolpcem).
  2. Preveri da se podatki pravilno shranijo.
- **Pricakovan rezultat:** Samodejno zaznavanje skenira stolpce do stolpca 43 (`max_col = min(ws.max_column or 1, 43)`). Vsi stolpci do 42 so shranjeni v `raw_data` JSONB polju. Stolpci nad 42 so ignorirani. Zaznavanje stolpcev pravilno deluje kljub velikemu stevilu stolpcev.
- **Prioriteta:** P3
