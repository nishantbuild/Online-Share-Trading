"""OSTS Backend Configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATABASE_DIR = BASE_DIR / "database"
FRONTEND_DIR = BASE_DIR / "frontend"

_DATA_DIR = os.getenv("DATA_DIR")
_DEFAULT_DB = (Path(_DATA_DIR) / "osts.db") if _DATA_DIR else (DATABASE_DIR / "osts.db")
DB_PATH = Path(os.getenv("OSTS_DB_PATH", str(_DEFAULT_DB)))
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
SEED_PATH = DATABASE_DIR / "seed.sql"

PORT = int(os.getenv("PORT", os.getenv("OSTS_PORT", "8000")))
HOST = os.getenv("OSTS_HOST", "0.0.0.0" if os.getenv("PORT") else "127.0.0.1")
STARTING_VIRTUAL_BALANCE = float(os.getenv("OSTS_STARTING_BALANCE", "100000.00"))
CORS_ORIGINS = os.getenv("OSTS_CORS_ORIGINS", "*").split(",")
