import base64
import hashlib
import logging
import json
import re
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import cv2
import pytesseract
from PIL import Image
from openai import OpenAI
from app.config import OPENAI_API_KEY, OPENROUTER_API_KEY, OPENROUTER_BASE_URL, BLUR_THRESHOLD_REJECT, BLUR_THRESHOLD_SHARPEN
from app.database import db_query

logger = logging.getLogger(__name__)

# ============================================================
# OPENAI CLIENT
# ============================================================

openai_client = None
openrouter_client = None

# Models that route through OpenRouter (not direct OpenAI)
OPENROUTER_MODELS = {
    "qwen/qwen3-vl-8b-instruct",
    "qwen/qwen2.5-vl-72b-instruct",
    "google/gemini-3.1-pro-preview",
    "google/gemini-3-pro-preview",
    "anthropic/claude-sonnet-4.6",
}

_ocr_executor = ThreadPoolExecutor(max_workers=5)

# LRU cache for OCR results: key=hash, value=(result, timestamp)
_ocr_cache = OrderedDict()
_OCR_CACHE_MAX = 100
_OCR_CACHE_TTL = 300  # 5 minutes

# Retry config for GPT API
_RETRY_DELAYS = [1.0, 3.0, 8.0]
_RETRYABLE_ERRORS = ("RateLimitError", "APITimeoutError", "APIConnectionError", "Timeout", "ConnectionError", "InternalServerError")


def init_openai():
    global openai_client, openrouter_client
    if OPENAI_API_KEY:
        openai_client = OpenAI(api_key=OPENAI_API_KEY, timeout=25.0)
        logger.info("OpenAI GPT Vision OCR enabled (25s timeout, 3 retries)")
    else:
        logger.warning("OPENAI_API_KEY not set - GPT models unavailable")
    if OPENROUTER_API_KEY:
        openrouter_client = OpenAI(
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL,
            timeout=30.0,
            default_headers={
                "HTTP-Referer": "https://lindstrom-scanner.app",
                "X-Title": "Lindstrom RFID Scanner",
            },
        )
        logger.info("OpenRouter multi-model OCR enabled (Qwen, Gemini, Claude, 30s timeout)")
    else:
        logger.warning("OPENROUTER_API_KEY not set - OpenRouter models (Gemini, Claude, Qwen) unavailable")
    if not openai_client and not openrouter_client:
        logger.warning("No AI OCR API keys set - using Tesseract OCR fallback")


# ============================================================
# BLUR DETECTION & AUTO-SHARPEN
# ============================================================

def detect_blur(image_bytes):
    """Detect image blur using Laplacian variance. Returns (score, is_ok, needs_sharpen)."""
    img_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)
    if img is None:
        return 0, False, False
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    score = cv2.Laplacian(gray, cv2.CV_64F).var()
    score = round(score, 1)
    if score < BLUR_THRESHOLD_REJECT:
        return score, False, False
    if score < BLUR_THRESHOLD_SHARPEN:
        return score, True, True
    return score, True, False


def auto_sharpen(image_bytes):
    """Sharpen a slightly blurry image. Returns sharpened JPEG bytes."""
    img_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)
    if img is None:
        return image_bytes
    gaussian = cv2.GaussianBlur(img, (0, 0), 3)
    sharpened = cv2.addWeighted(img, 1.5, gaussian, -0.5, 0)
    _, buf = cv2.imencode('.jpg', sharpened, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return bytes(buf)


# ============================================================
# IMAGE PREPROCESSING & MULTI-PASS OCR
# ============================================================

def preprocess_image(pil_img):
    img = np.array(pil_img)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY) if len(img.shape) == 3 else img
    variants = []
    kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
    variants.append(("sharp", cv2.filter2D(gray, -1, kernel)))
    variants.append(("adaptive", cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )))
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    variants.append(("clahe", clahe.apply(gray)))
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(("otsu", otsu))
    try:
        coords = np.column_stack(np.where(gray < 128))
        if len(coords) > 50:
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle
            if abs(angle) > 0.5 and abs(angle) < 15:
                h, w = gray.shape
                center = (w // 2, h // 2)
                M = cv2.getRotationMatrix2D(center, angle, 1.0)
                deskewed = cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                variants.append(("deskew", deskewed))
    except Exception:
        pass
    return variants


PSM_MODES = [6, 4, 11, 3]


def multi_pass_ocr(pil_img):
    variants = preprocess_image(pil_img)
    variants.insert(0, ("original", np.array(pil_img.convert('L'))))
    best_result = None
    best_score = 0
    for name, img_arr in variants:
        pil_variant = Image.fromarray(img_arr)
        for psm in PSM_MODES:
            config = f'--oem 3 --psm {psm}'
            try:
                data = pytesseract.image_to_data(pil_variant, config=config, output_type=pytesseract.Output.DICT)
                confs = [int(c) for c in data['conf'] if int(c) > 0]
                avg_conf = sum(confs) / len(confs) if confs else 0
                text = pytesseract.image_to_string(pil_variant, config=config)
                extracted = extract_label_data(text)
                fields_found = sum(1 for v in [
                    extracted['serijska_rfid'],
                    extracted['sifra_artikla'],
                    extracted['koda_artikla']
                ] if v)
                score = avg_conf * (1 + fields_found * 0.5)
                if score > best_score:
                    best_score = score
                    best_result = {
                        'text': text,
                        'extracted': extracted,
                        'confidence': round(avg_conf, 1),
                        'method': f'{name}_psm{psm}'
                    }
            except Exception:
                continue
    return best_result or {
        'text': '',
        'extracted': extract_label_data(''),
        'confidence': 0,
        'method': 'none'
    }


# ============================================================
# LEVENSHTEIN FUZZY MATCHING
# ============================================================

def levenshtein(s1, s2):
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        cur_row = [i + 1]
        for j, c2 in enumerate(s2):
            cur_row.append(min(prev_row[j + 1] + 1, cur_row[j] + 1, prev_row[j] + (c1 != c2)))
        prev_row = cur_row
    return prev_row[-1]


# ============================================================
# HELPERS
# ============================================================

def normalize_sifra(s: str) -> str:
    return re.sub(r'[\s\-]', '', s).upper()


def extract_label_data(text: str) -> dict:
    result = {
        "sifra_artikla": None,
        "stranka_lokacija": None,
        "koda_artikla": None,
        "velikost": None,
        "serijska_rfid": None,
        "raw_text": text
    }

    article_pattern = r'(\d{3}\s*\d{3}\s*\d{2}\s*-\s*\d)'
    article_match = re.search(article_pattern, text)
    if article_match:
        result["sifra_artikla"] = article_match.group(1).strip()

    customer_pattern = r'([A-Z\u010C\u0160\u017D\u0106\u0110][A-Z\u010C\u0160\u017D\u0106\u0110]+(?:\s+[A-Z\u010C\u0160\u017D\u0106\u0110]+)*(?:\s+\d+\.?)?)'
    lines = text.split('\n')
    for line in lines:
        customer_match = re.search(customer_pattern, line.strip())
        if customer_match:
            potential = customer_match.group(1).strip()
            if len(potential) > 3 and not potential.replace(' ', '').isdigit():
                if not re.match(r'^[A-F0-9]{20,}$', potential):
                    result["stranka_lokacija"] = potential
                    break

    product_pattern = r'\b([0-9][A-Z][0-9]{4})\b'
    product_match = re.search(product_pattern, text)
    if product_match:
        result["koda_artikla"] = product_match.group(1)

    size_pattern = r'\b(XXL|XL|L|M|S)\b'
    size_match = re.search(size_pattern, text)
    if size_match:
        result["velikost"] = size_match.group(1)

    serial_pattern = r'\b([A-F0-9]{20,})\b'
    serial_match = re.search(serial_pattern, text, re.IGNORECASE)
    if serial_match:
        result["serijska_rfid"] = serial_match.group(1).upper()

    return result


# ============================================================
# GPT-4o VISION OCR
# ============================================================

def get_known_rfids(limit=500):
    """Get list of unscanned RFID codes from database."""
    try:
        rows = db_query(
            "SELECT rfid_code FROM rfid_scanner.garments WHERE status = 'unscanned' AND rfid_code IS NOT NULL LIMIT %s",
            (limit,)
        )
        return [r["rfid_code"] for r in (rows or []) if r["rfid_code"]]
    except Exception:
        return []


def get_known_suffixes():
    """Get unique last-6-char RFID suffixes from unscanned garments for AI matching."""
    try:
        rows = db_query(
            "SELECT DISTINCT UPPER(RIGHT(rfid_code, 6)) as suffix FROM rfid_scanner.garments WHERE status = 'unscanned' AND rfid_code IS NOT NULL AND LENGTH(rfid_code) >= 6"
        )
        return [r["suffix"] for r in (rows or []) if r["suffix"]]
    except Exception:
        return []


def _resize_for_api(image_bytes, max_size=768):
    """Resize image to reduce base64 size for API call."""
    img_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)
    if img is None:
        return image_bytes
    h, w = img.shape[:2]
    if max(h, w) <= max_size:
        return image_bytes
    ratio = max_size / max(h, w)
    new_w, new_h = int(w * ratio), int(h * ratio)
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    _, buf = cv2.imencode('.jpg', resized, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return bytes(buf)


def _cache_key(image_bytes):
    """Generate cache key from first 2000 bytes + total size."""
    prefix = image_bytes[:2000]
    return hashlib.md5(prefix + str(len(image_bytes)).encode()).hexdigest()


def _cache_get(key):
    """Get cached OCR result if not expired."""
    if key in _ocr_cache:
        result, ts = _ocr_cache[key]
        if time.time() - ts < _OCR_CACHE_TTL:
            _ocr_cache.move_to_end(key)
            return result
        del _ocr_cache[key]
    return None


def _cache_put(key, result):
    """Store OCR result in cache."""
    _ocr_cache[key] = (result, time.time())
    while len(_ocr_cache) > _OCR_CACHE_MAX:
        _ocr_cache.popitem(last=False)


def _calculate_confidence(extracted):
    """Calculate real confidence score based on extracted fields quality."""
    score = 0
    rfid = extracted.get("serijska_rfid") or ""
    suffix = extracted.get("rfid_zadnjih6") or ""
    sifra = extracted.get("sifra_artikla") or ""
    koda = extracted.get("koda_artikla") or ""
    velikost = extracted.get("velikost") or ""

    # RFID field (max 50 points)
    if rfid:
        # Valid hex chars only
        if re.match(r'^[0-9A-F]+$', rfid, re.IGNORECASE):
            if len(rfid) >= 24:
                score += 40
            elif len(rfid) >= 16:
                score += 30
            elif len(rfid) >= 8:
                score += 20
            else:
                score += 10
        else:
            score += 5
        # Suffix consistency bonus
        if suffix and rfid.upper().endswith(suffix.upper()):
            score += 10

    # Article number (max 20 points)
    if sifra:
        if re.match(r'\d{3}\s*\d{3}\s*\d{2}', sifra):
            score += 20
        else:
            score += 10

    # Product code (max 10 points)
    if koda:
        if re.match(r'[0-9][A-Z][0-9]{4}', koda, re.IGNORECASE):
            score += 10
        else:
            score += 5

    # Size (max 10 points)
    if velikost:
        score += 10

    # Fields count bonus (max 10 points)
    field_count = sum(1 for v in [rfid, sifra, koda, velikost] if v)
    score += min(field_count * 3, 10)

    return min(score, 100)


def _get_client_for_model(model):
    """Return the appropriate OpenAI client for the given model."""
    if model in OPENROUTER_MODELS:
        return openrouter_client
    return openai_client


def _build_messages(model, img_base64):
    """Build API messages with optional known RFID suffixes for AI-assisted matching."""
    json_schema = """{
  "serijska_rfid": "CELOTNA hex koda (vsi znaki) ali null",
  "rfid_zadnjih6": "zadnjih 6 znakov RFID kode ali null",
  "sifra_artikla": "sifra ali null",
  "koda_artikla": "koda ali null",
  "velikost": "velikost ali null",
  "stranka_lokacija": "ime ali null"
}"""

    # Fetch known suffixes from DB for AI reference
    known_suffixes = get_known_suffixes()
    suffix_hint = ""
    if known_suffixes:
        # Send up to ~300 suffixes to keep tokens manageable
        sample = known_suffixes[:300]
        suffix_list = ", ".join(sample)
        suffix_hint = f"""

5. POMOC PRI BRANJU - SEZNAM VELJAVNIH RFID KONCNIC:
   Spodaj so zadnjih 6 znakov vseh RFID kod iz baze. Ko preberes zadnjih 6 znakov,
   PREVERI ali se ujemajo z eno od teh. Ce se tvoje branje razlikuje za 1-2 znaka
   od ene v seznamu, uporabi tisto iz seznama (ker je bolj verjetno pravilna).
   Ce ni ujemanja, vrni tocno kar vidis.
   VELJAVNE KONCNICE: [{suffix_list}]"""

    ocr_instructions = f"""Na sliki je nalepka na oblacilu s temi polji:

1. RFID KODA (hex niz, TOCNO 24 znakov 0-9 A-F):
   - Dolga koda npr. "301588F840000080033765AD" (vedno 24 znakov!)
   - KRITICNO - BERI OD DESNE PROTI LEVI:
     a) Najprej preberi ZADNJIH 6 znakov (od desne) - to so NAJPOMEMBNEJSI znaki!
     b) Zatem preberi preostale znake od zacetka (leve)
     c) Sestavi celotno kodo: [levi del] + [zadnjih 6]
   - Pazi na nicle (0) - ne izpusti jih, tudi na koncu!
   - Ce je koda daljsa ali krajsa od 24 znakov, prestej znake ponovno
   - Vrni v polje "serijska_rfid" celotno kodo (24 znakov)
   - V polje "rfid_zadnjih6" vrni SAMO zadnjih 6 znakov - TOCNO kot jih vidis na nalepki

2. SIFRA ARTIKLA (kratka koda, NI hex niz!):
   - Primer: "1L7323", "1L5329", "8101", "18436"
   - Obicajno poleg napisa "Art:" ali "Artikel:"
   - POMEMBNO: "301588F8..." NI sifra artikla! To je RFID koda - ne zamenjaj!
   - Sifra artikla je KRATKA (4-8 znakov), RFID koda je DOLGA (24 znakov)

3. VELIKOST: stevilka (48, 50, 52, 54, 56, 58) ali crke (S, M, L, XL), poleg "Vel:"

4. STRANKA/LOKACIJA: ime osebe, npr. "DOVNIK MIHAEL" {suffix_hint}"""

    user_text = "Preberi Lindstrom nalepko. RFID kodo preberi OD DESNE PROTI LEVI - najprej preberi ZADNJIH 6 znakov (rfid_zadnjih6), nato preostale od leve. Pazi na nicle (0)! Koda ima 24 hex znakov."
    if known_suffixes:
        user_text += " POMEMBNO: Preveri zadnjih 6 znakov s seznamom veljavnih koncnic v navodilih!"

    if model in OPENROUTER_MODELS:
        return [
            {"role": "system", "content": f"Si OCR sistem za Lindstrom nalepke na oblacilih.\n\n{ocr_instructions}\n\nVrni SAMO veljaven JSON:\n{json_schema}"},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_text + " Odgovori v JSON formatu."},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{img_base64}",
                        }
                    }
                ]
            }
        ]
    else:
        return [
            {"role": "system", "content": f"Si OCR sistem za Lindstrom nalepke na oblacilih.\n\n{ocr_instructions}\n\nVrni SAMO veljaven JSON:\n{json_schema}"},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_text},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{img_base64}",
                            "detail": "high"
                        }
                    }
                ]
            }
        ]


def ai_vision_ocr(image_bytes, model="gpt-4o"):
    """Use AI Vision to extract label data from image. Supports GPT and Qwen models."""
    client = _get_client_for_model(model)
    if not client:
        # Fallback: try the other client
        client = openrouter_client or openai_client
        if not client:
            return None
        # Switch model to match available client
        if client is openrouter_client and model not in OPENROUTER_MODELS:
            model = "qwen/qwen3-vl-8b-instruct"
        elif client is openai_client and model in OPENROUTER_MODELS:
            model = "gpt-4o"

    # Check cache first
    cache_key = _cache_key(image_bytes)
    cached = _cache_get(cache_key)
    if cached:
        logger.info("OCR cache hit for %s", cache_key[:8])
        return cached

    # Higher resolution for better OCR accuracy (especially hex codes)
    max_img_size = 1536 if model in OPENROUTER_MODELS else 768
    image_bytes = _resize_for_api(image_bytes, max_img_size)
    img_base64 = base64.b64encode(image_bytes).decode("utf-8")

    messages = _build_messages(model, img_base64)

    api_kwargs = {
        "model": model,
        "messages": messages,
        "max_tokens": 500,
        "temperature": 0.1,
    }
    # response_format only for direct OpenAI GPT models
    if model not in OPENROUTER_MODELS:
        api_kwargs["response_format"] = {"type": "json_object"}
    # OpenRouter: provider routing only for Qwen (other models have single providers)
    if model.startswith("qwen/"):
        api_kwargs["extra_body"] = {
            "provider": {
                "order": ["Together", "Fireworks", "DeepInfra"],
                "allow_fallbacks": True,
            }
        }

    last_error = None
    for attempt in range(len(_RETRY_DELAYS) + 1):
        try:
            if attempt > 0:
                delay = _RETRY_DELAYS[attempt - 1]
                logger.warning("OCR retry %d/%d after %.1fs (error: %s)", attempt, len(_RETRY_DELAYS), delay, last_error)
                time.sleep(delay)

            logger.info("%s: sending %d bytes image (attempt %d)", model, len(image_bytes), attempt + 1)
            response = client.chat.completions.create(**api_kwargs)

            content = response.choices[0].message.content

            # Extract JSON from response (Qwen may wrap it in markdown)
            json_str = content
            if "```json" in content:
                json_str = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                json_str = content.split("```")[1].split("```")[0].strip()

            data = json.loads(json_str)

            rfid_full = (data.get("serijska_rfid") or "").strip().upper()
            rfid_suffix = (data.get("rfid_zadnjih6") or "").strip().upper()
            sifra = data.get("sifra_artikla") or ""

            # Clean RFID: keep only hex chars
            rfid_full = re.sub(r'[^0-9A-F]', '', rfid_full)
            rfid_suffix = re.sub(r'[^0-9A-F]', '', rfid_suffix)

            # Suffix should be exactly 6 chars
            if len(rfid_suffix) > 6:
                rfid_suffix = rfid_suffix[-6:]

            # Check if suffix matches end of full RFID
            suffix_matches_full = rfid_suffix and rfid_full and rfid_full.endswith(rfid_suffix)

            if rfid_suffix and rfid_full and not suffix_matches_full:
                # Model read DIFFERENT labels - suffix and full RFID don't match!
                # Trust the SUFFIX (it's what user is pointing at) and fix the full RFID
                logger.warning("RFID CONFLICT: full='...%s' vs suffix='%s' - TWO labels in frame? Trusting suffix.",
                               rfid_full[-8:], rfid_suffix)
                # Keep suffix as-is, try to reconstruct full RFID using common prefix + suffix
                if len(rfid_full) >= 18:
                    # Replace end of full RFID with the trusted suffix
                    rfid_full = rfid_full[:len(rfid_full) - 6] + rfid_suffix
                    logger.info("RFID corrected to: ...%s", rfid_full[-8:])

            # Fix RFID length: must be exactly 24 hex chars
            if rfid_full:
                if len(rfid_full) > 24:
                    rfid_full = rfid_full[:24]
                elif len(rfid_full) < 24 and len(rfid_full) >= 20:
                    pad = 24 - len(rfid_full)
                    rfid_full = rfid_full[:-6] + ('0' * pad) + rfid_full[-6:]

            # Final suffix: always from the corrected full RFID
            if rfid_full and len(rfid_full) >= 6:
                rfid_suffix = rfid_full[-6:]

            # Fix sifra_artikla: reject if it looks like RFID (hex string 16+ chars)
            if sifra:
                clean_sifra = re.sub(r'[\s\-]', '', sifra)
                if re.match(r'^[0-9A-Fa-f]{12,}$', clean_sifra):
                    logger.warning("sifra_artikla looks like RFID, discarding: %s", sifra)
                    sifra = None

            extracted = {
                "serijska_rfid": rfid_full or None,
                "rfid_zadnjih6": rfid_suffix or None,
                "sifra_artikla": sifra or None,
                "koda_artikla": data.get("koda_artikla"),
                "velikost": data.get("velikost"),
                "stranka_lokacija": data.get("stranka_lokacija"),
                "raw_text": content
            }

            confidence = _calculate_confidence(extracted)

            result = {
                "extracted": extracted,
                "confidence": confidence,
                "method": model
            }

            _cache_put(cache_key, result)
            return result

        except Exception as e:
            error_type = type(e).__name__
            last_error = f"{error_type}: {e}"
            if error_type in _RETRYABLE_ERRORS or "timeout" in str(e).lower() or "rate" in str(e).lower():
                if attempt < len(_RETRY_DELAYS):
                    continue
            logger.error("OCR error [%s] (attempt %d, non-retryable): %s", model, attempt + 1, last_error)
            return None

    logger.error("OCR [%s] failed after %d retries: %s", model, len(_RETRY_DELAYS), last_error)
    return None


def _get_verify_model(primary_model):
    """Pick a different model/provider for verification pass.
    Strategy: always cross-verify with a model from a DIFFERENT provider.
    GPT → Gemini, Gemini → Claude, Claude → GPT, Qwen → Gemini, etc.
    """
    # Verification priority by provider (use strongest alternative)
    verify_chain = {
        # GPT models → verify with Gemini (Google)
        "gpt-4o": "google/gemini-3.1-pro-preview",
        "gpt-4o-mini": "google/gemini-3.1-pro-preview",
        "gpt-4.1": "google/gemini-3.1-pro-preview",
        "gpt-4.1-mini": "google/gemini-3.1-pro-preview",
        # Gemini → verify with Claude
        "google/gemini-3.1-pro-preview": "anthropic/claude-sonnet-4.6",
        "google/gemini-3-pro-preview": "anthropic/claude-sonnet-4.6",
        # Claude → verify with GPT
        "anthropic/claude-sonnet-4.6": "gpt-4o",
        # Qwen → verify with Gemini
        "qwen/qwen2.5-vl-72b-instruct": "google/gemini-3.1-pro-preview",
        "qwen/qwen3-vl-8b-instruct": "google/gemini-3.1-pro-preview",
    }

    verify_model = verify_chain.get(primary_model)
    if not verify_model:
        # Unknown model → try Gemini, then GPT
        if openrouter_client:
            return "google/gemini-3.1-pro-preview"
        if openai_client:
            return "gpt-4o"
        return None

    # Check if the client for verify model is available
    if verify_model in OPENROUTER_MODELS and openrouter_client:
        return verify_model
    elif verify_model not in OPENROUTER_MODELS and openai_client:
        return verify_model

    # Fallback: any available model from different provider
    if verify_model in OPENROUTER_MODELS and openai_client:
        return "gpt-4o"
    if verify_model not in OPENROUTER_MODELS and openrouter_client:
        return "google/gemini-3.1-pro-preview"

    return None


def _dual_pass_verify(image_bytes, model="gpt-4o", verify_model="off"):
    """Run OCR with optional cross-model verification of last 6 RFID chars."""
    # Pass 1: primary model
    result1 = ai_vision_ocr(image_bytes, model=model)
    if not result1:
        return None

    # If verification is OFF, return single-pass result immediately
    if verify_model == "off":
        result1["verified"] = False
        result1["verify_method"] = "single"
        return result1

    ext1 = result1.get("extracted") or {}
    suffix1 = (ext1.get("rfid_zadnjih6") or "").upper()
    rfid1 = (ext1.get("serijska_rfid") or "").upper()

    # If no RFID at all, no point in double-checking
    if not rfid1 and not suffix1:
        result1["verified"] = False
        result1["verify_method"] = "no_rfid"
        return result1

    # Pass 2: use user-selected verify model, or auto-pick
    if verify_model and verify_model != "auto":
        # User explicitly chose the verification model
        pass
    else:
        verify_model = _get_verify_model(model)
    if not verify_model:
        # Only one provider available → same-model verification as fallback
        logger.warning("No second LLM available, skipping cross-verification")
        result1["verified"] = False
        result1["verify_method"] = "single_provider"
        return result1

    logger.info("CROSS-VERIFY: pass1=%s suffix=%s → pass2=%s", model, suffix1 or rfid1[-6:], verify_model)

    # Invalidate cache (different model = different cache key anyway, but be safe)
    cache_key = _cache_key(image_bytes)
    if cache_key in _ocr_cache:
        del _ocr_cache[cache_key]

    result2 = ai_vision_ocr(image_bytes, model=verify_model)
    if not result2:
        result1["verified"] = False
        result1["verify_method"] = f"pass2_failed ({verify_model})"
        return result1

    ext2 = result2.get("extracted") or {}
    suffix2 = (ext2.get("rfid_zadnjih6") or "").upper()
    rfid2 = (ext2.get("serijska_rfid") or "").upper()

    # Compare last 6 chars from both models
    s1 = suffix1 or (rfid1[-6:] if len(rfid1) >= 6 else rfid1)
    s2 = suffix2 or (rfid2[-6:] if len(rfid2) >= 6 else rfid2)

    model1_short = model.split("/")[-1] if "/" in model else model
    model2_short = verify_model.split("/")[-1] if "/" in verify_model else verify_model

    if s1 and s2 and s1 == s2:
        # Both LLMs agree on last 6 chars → VERIFIED
        result1["verified"] = True
        result1["verify_method"] = f"{model1_short} + {model2_short}"
        logger.info("CROSS-VERIFIED: suffix=%s (%s + %s agree)", s1, model1_short, model2_short)
        return result1
    else:
        # LLMs disagree → NOT verified
        result1["verified"] = False
        result1["verify_method"] = f"{model1_short} vs {model2_short}"
        result1["pass1_suffix"] = s1
        result1["pass2_suffix"] = s2
        result1["pass1_model"] = model1_short
        result1["pass2_model"] = model2_short
        logger.warning("CROSS-VERIFY MISMATCH: %s=%s vs %s=%s", model1_short, s1, model2_short, s2)

        # Smart pick: if one suffix matches a known RFID in DB, prefer that one
        known_rfids = get_known_rfids(500)
        s1_in_db = any(r.upper().endswith(s1) for r in known_rfids) if s1 else False
        s2_in_db = any(r.upper().endswith(s2) for r in known_rfids) if s2 else False

        if s2_in_db and not s1_in_db:
            logger.info("DB-PICK: %s suffix %s found in DB, using pass2 result", model2_short, s2)
            result2["verified"] = False
            result2["verify_method"] = f"{model1_short} vs {model2_short} (DB: {model2_short})"
            result2["pass1_suffix"] = s1
            result2["pass2_suffix"] = s2
            result2["pass1_model"] = model1_short
            result2["pass2_model"] = model2_short
            return result2
        elif s1_in_db and not s2_in_db:
            logger.info("DB-PICK: %s suffix %s found in DB, keeping pass1 result", model1_short, s1)

        return result1


async def ai_vision_ocr_async(image_bytes, model="gpt-4o", verify_model="auto"):
    """Async wrapper: run dual-pass cross-model verified OCR in thread pool."""
    import asyncio
    import functools
    loop = asyncio.get_event_loop()
    fn = functools.partial(_dual_pass_verify, image_bytes, model=model, verify_model=verify_model)
    return await loop.run_in_executor(_ocr_executor, fn)
