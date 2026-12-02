"""One-command launcher for Online Share Trading System (OSTS)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))

import uvicorn
from app.config import HOST, PORT
from app.database import init_db


if __name__ == "__main__":
    init_db()
    print("=" * 68)
    print("  Online Share Trading System (OSTS) — Academic Virtual Trading Demo")
    print(f"  Running at: http://{HOST}:{PORT}")
    print(f"  API Docs  : http://{HOST}:{PORT}/docs")
    print("  Disclaimer: Educational simulation only. Virtual INR currency only.")
    print("=" * 68)
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=False)
