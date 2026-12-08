"""Loads optional local .env without printing or logging the secret key."""
from pathlib import Path
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
except ImportError:
    pass
