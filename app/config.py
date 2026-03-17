import os
from pathlib import Path
from openpyxl.styles import Font, PatternFill

# ============================================================
# CONFIGURATION - All from environment, no hardcoded secrets
# ============================================================

ENVIRONMENT = os.environ.get("ENVIRONMENT", "production").lower()
IS_PRODUCTION = ENVIRONMENT == "production"

ALLOWED_ORIGINS = [
    o.strip() for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o.strip()
]

DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is required")

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

# OpenRouter API (Gemini, Claude, Qwen models)
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

PASSWORD_SALT = os.environ.get("PASSWORD_SALT", "")
if not PASSWORD_SALT:
    raise RuntimeError("PASSWORD_SALT environment variable is required")

DATA_DIR = Path("/app/data")
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Excel styles
GREEN_FILL = PatternFill(start_color="92D050", fill_type="solid")
RED_FILL = PatternFill(start_color="FF6B6B", fill_type="solid")
ORANGE_FILL = PatternFill(start_color="FFA502", fill_type="solid")
BLUE_FILL = PatternFill(start_color="4A90D9", fill_type="solid")
HEADER_FILL = PatternFill(start_color="0066CC", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF")

# Blur detection thresholds
BLUR_THRESHOLD_REJECT = 30
BLUR_THRESHOLD_SHARPEN = 80
