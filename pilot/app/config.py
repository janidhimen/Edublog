"""Settings, read from environment variables (and an optional .env file)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            if value.strip():
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load_dotenv(ROOT / ".env")

MODEL = os.environ.get("AI_MODEL", "claude-opus-5-6")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
CLASS_CODE = os.environ.get("CLASS_CODE", "")
PER_STUDENT = int(os.environ.get("MAX_QUESTIONS_PER_STUDENT_PER_DAY", "30"))
PER_DAY = int(os.environ.get("MAX_QUESTIONS_TOTAL_PER_DAY", "400"))
CHECK_EVERY_HOURS = float(os.environ.get("CHECK_EVERY_HOURS", "24"))
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT / "data"))
CONTENT_DIR = ROOT / "content"
