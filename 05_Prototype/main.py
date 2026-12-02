"""Top-level entry point for Embarko & cloud Python deployments."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

import uvicorn
from app.database import init_db
from app.main import app


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", os.environ.get("OSTS_PORT", "8000")))
    uvicorn.run(app, host="0.0.0.0", port=port)
