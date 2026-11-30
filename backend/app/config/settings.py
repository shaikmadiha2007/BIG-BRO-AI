"""Central settings. Everything has a safe default so the app starts with NO .env file."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]          # backend/
ROOT_DIR = BASE_DIR.parent                              # project root


def _load_dotenv():
    """Tiny .env loader (no third-party deps). Missing file is fine."""
    for p in (BASE_DIR / ".env", ROOT_DIR / ".env"):
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "3000"))
DB_PATH = os.getenv("DB_PATH", str(ROOT_DIR / "database" / "bigbro.db"))
DATA_DIR = BASE_DIR / "app" / "data"
FRONTEND_PUBLIC = Path(os.getenv("FRONTEND_PUBLIC", str(ROOT_DIR / "frontend" / "public")))
FRONTEND_SRC = Path(os.getenv("FRONTEND_SRC", str(ROOT_DIR / "frontend" / "src")))

# Optional. Empty => app still works (rule-based assistant), Gemini just shows "key not set".
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
