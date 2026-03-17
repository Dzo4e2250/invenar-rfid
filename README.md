# Lindstrom RFID Label Scanner

OCR aplikacija za skeniranje RFID nalepk oblacil, upravljanje inventarja in izvoz v Excel.

## Funkcionalnosti

- Skeniranje nalepk s kamero telefona (PWA)
- OCR z GPT-4o Vision + Tesseract fallback
- Nalaganje Excel datotek z oblacilnimi artikli (replace/append)
- RFID iskanje in ujemanje (exact, suffix, fuzzy)
- Avtomatska potrditev skeniranja
- Real-time sinhronizacija med uporabniki (SSE)
- Statistika in napredek skeniranja
- Izvoz rezultatov v Excel z barvnimi oznakami
- Vecuporabnisko delovanje z avtentikacijo

## Tehnoloski sklad

- **Backend:** Python 3.11, FastAPI, Uvicorn (4 workerji)
- **Baza:** PostgreSQL (Supabase)
- **OCR:** OpenAI GPT-4o Vision + Tesseract OCR (fallback)
- **Frontend:** Vanilla HTML/CSS/JS (PWA)
- **Infrastruktura:** Docker, Nginx Proxy Manager (SSL)

## Struktura

```
label-scanner/
├── app/
│   ├── main.py              # FastAPI app, middleware, lifecycle
│   ├── config.py            # Konfiguracija iz env spremenljivk
│   ├── database.py          # Connection pool, auth, schema
│   ├── frontend.py          # HTML/CSS/JS (SPA)
│   ├── models.py            # Pydantic modeli
│   ├── errors.py            # Custom error razredi
│   ├── events.py            # SSE event bus (PG LISTEN/NOTIFY)
│   ├── routes/
│   │   ├── auth.py          # Login, logout, session middleware
│   │   ├── scanner.py       # Scan, search, confirm, undo
│   │   ├── excel.py         # Upload, download, stats, review
│   │   ├── data_mgmt.py     # Clear, reset, archive
│   │   ├── events.py        # SSE stream endpoint
│   │   └── pwa.py           # Manifest, SW, health, ikona
│   └── services/
│       ├── ocr.py           # Blur detection, Tesseract, GPT Vision
│       └── excel_service.py # Parse, auto-detect, export
├── scripts/
│   ├── deploy.sh            # Zero-downtime deploy
│   ├── backup.sh            # Dnevni DB backup
│   └── monitor.sh           # Health monitoring
├── tests/
├── Dockerfile               # Multi-stage build, non-root user
├── docker-compose.yml
├── requirements.txt
└── .env                     # Konfiguracija (NI v git-u)
```

## Namestitev

```bash
# 1. Kloniraj ali kopiraj na streznik
cd /opt/rfid-scanner

# 2. Nastavi .env
cp .env.example .env
# Uredi .env z dejanskimi vrednostmi
chmod 600 .env

# 3. Zazeni
docker compose up -d --build

# 4. Odpri v brskalniku
# https://tvoj-server (prek Nginx Proxy Manager)
```

## Deploy

```bash
# Uporabi deploy skripto za zero-downtime deploy
./scripts/deploy.sh
```

## Backup

```bash
# Rocni backup
./scripts/backup.sh

# Nastavi avtomatski backup (cron)
crontab -e
# Dodaj: 0 3 * * * /opt/rfid-scanner/scripts/backup.sh
```

## API Endpoints

| Endpoint | Metoda | Opis |
|----------|--------|------|
| `/` | GET | Spletna aplikacija |
| `/login` | GET/POST | Prijava |
| `/logout` | POST | Odjava |
| `/upload-excel` | POST | Nalozi Excel datoteko |
| `/stats` | GET | Statistika skeniranja |
| `/scan` | POST | OCR skeniranje slike |
| `/search` | POST | Iskanje RFID kode v bazi |
| `/confirm` | POST | Potrditev skeniranja |
| `/undo` | POST | Razveljavitev skeniranja |
| `/review` | GET | Pregled artiklov (paginirano) |
| `/download-excel` | GET | Prenesi Excel z rezultati |
| `/unscanned-garments` | GET | Seznam neskeniranih za dropdown |
| `/events/stream` | GET | SSE real-time events |
| `/health` | GET | Health check (200/503) |

## Konfiguracija (.env)

| Spremenljivka | Opis |
|---------------|------|
| `DATABASE_URL` | PostgreSQL connection string |
| `OPENAI_API_KEY` | OpenAI API kljuc za GPT Vision |
| `PASSWORD_SALT` | Sol za legacy PBKDF2 (bcrypt je privzet) |
| `ENVIRONMENT` | `production` ali `development` |
| `ALLOWED_ORIGINS` | CORS whitelist (vejica-locene domene) |
| `DEFAULT_USER_EMAIL` | Email privzetega uporabnika |
| `DEFAULT_USER_PASSWORD` | Geslo privzetega uporabnika |

## Port

Aplikacija tece na portu **6232** (mapiran na 8000 v kontejnerju).
Dostop prek Nginx Proxy Manager z SSL terminacijo.
