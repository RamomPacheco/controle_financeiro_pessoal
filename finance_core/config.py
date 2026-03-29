from pathlib import Path

from dotenv import load_dotenv
import os

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = PROJECT_ROOT / "data" / "finance.db"

_raw_db = Path(os.getenv("FINANCE_DB_PATH", str(DEFAULT_DB))).expanduser()
FINANCE_DB_PATH = _raw_db if _raw_db.is_absolute() else PROJECT_ROOT / _raw_db
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

CURRENCY_SYMBOL = "R$"
