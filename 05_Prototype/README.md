# Online Share Trading System (OSTS) — Full-Stack Academic Prototype

> **EDUCATIONAL SIMULATION DISCLAIMER:** This application is an academic Software Engineering Project-Based Learning (PBL) simulation. All stock quotes, market indices, virtual wallets (starting ₹1,00,000.00), and share transactions are simulated. **No real stock exchange connectivity or real monetary transactions occur.**

---

## Overview

OSTS is a responsive, zero-build, full-stack virtual stock trading platform modeled after modern Indian retail brokerage terminals (Zerodha Kite, Groww, and TradingView). It enables students and academic evaluators to explore simulated Indian equities, analyze interactive historical OHLCV charts, manage watchlists, execute atomic BUY/SELL share orders with virtual INR (₹), monitor portfolio unrealized P&L, audit transaction history, and administer stock listings.

## Technology Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn (ASGI), Pydantic v2
- **Database:** SQLite 3 (`database/osts.db`) with WAL mode, foreign key enforcement, and `BEGIN IMMEDIATE` ACID trading transactions
- **Frontend:** HTML5, CSS3 (Dark/Light themes, responsive sidebar & tabular numerals), Vanilla ES6+ SPA, Custom Interactive SVG Area/Candlestick & Donut Charts (100% offline-capable with zero external CDN dependencies)

*(Architecture Note: The Preferred React/Node stack was adapted to Python FastAPI + Zero-Build ES6 SPA because Node.js is absent in the target offline evaluation environment; REST API contracts remain clean JSON for seamless demonstration on any college computer with Python 3.)*

## Implemented Features

1. **Instant Demo Mode (`FR-01`):** Opens directly into Rahul Sharma's Demo Investor account with ₹1,00,000.00 available virtual cash, 4 seed holdings (`RELIANCE`, `TCS`, `HDFCBANK`, `TATAMOTORS`), watchlist, and transaction history.
2. **User Dashboard (`FR-04`..`FR-07`):** Virtual cash balance, invested value, portfolio market value, unrealized P&L (₹ and %), total account equity, simulated indices (`NIFTY 50`, `SENSEX`, `NIFTY BANK`, `NIFTY IT`), Top Gainers/Losers, and 5 most recent trades.
3. **Explore Stocks & Stock Details (`FR-08`..`FR-12`):** 14 preloaded NSE-inspired equities, instant search, sector filtering, sorting, company fundamentals (Open, High, Low, Prev Close, 52W High/Low, Volume, Market Cap, P/E), interactive Area/Candlestick SVG charts across `1D`, `1W`, `1M`, `6M`, `1Y` timeframes, and manual/live simulated market price tick engine.
4. **Atomic Virtual Trading Engine (`FR-13`..`FR-18`):** BUY/SELL order modal with live total & post-trade cash preview, strict server-side balance and owned-quantity validation, weighted average cost recalculation, and ACID `COMMIT`/`ROLLBACK` protection.
5. **Portfolio & Sector Analytics (`FR-19`..`FR-21`):** Holdings table with unrealized P&L and interactive SVG Sector Allocation Donut Chart.
6. **Watchlist (`FR-22`..`FR-24`):** Add/remove tracked equities with duplicate prevention and live simulated quotes.
7. **Transaction History & CSV Export (`FR-25`, `FR-26`):** Filterable BUY/SELL audit ledger and downloadable CSV export.
8. **User Profile, Auth & Demo Reset (`FR-02`, `FR-03`, `FR-27`, `FR-28`):** Profile updates, optional registration/login with PBKDF2-SHA256 password hashing, Demo/Admin persona switcher, and 1-click Demo Reset.
9. **Admin Desk (`FR-29`, `FR-30`):** Platform KPIs, registered user equity directory, adding new simulated stocks, updating stock prices, and suspending/activating listings.

## Quick Setup & Run Instructions

### 1. Prerequisites
- Python 3.10+
- Install backend dependencies (if not already installed globally):
  ```bash
  cd 05_Prototype/backend
  pip install -r requirements.txt
  ```

### 2. Configure Environment (Optional)
Copy `.env.example` to `.env` if you want to customize port or database path:
```bash
cp .env.example .env
```

### 3. Run the Application (One Command)
From `05_Prototype/`:
```bash
python3 run.py
```
On first launch, `database/osts.db` is automatically initialized from `database/schema.sql` and seeded from `database/seed.sql`.

- **Web Application:** http://127.0.0.1:8000
- **Interactive Swagger API Docs:** http://127.0.0.1:8000/docs

### 4. Demo Credentials (Optional Login / Persona Switcher)
- **Demo Investor (Default):** `rahul.demo@osts.edu` / `demo123`
- **Admin Persona:** `admin@osts.edu` / `admin123`

## Running Automated Tests
```bash
python3 -m unittest backend/tests/test_osts_api.py -v
```

## Screenshots

- Dashboard: `screenshots/01_dashboard.png`
- Explore Stocks: `screenshots/02_explore_stocks.png`
- Stock Details & Interactive Chart: `screenshots/03_stock_details_chart.png`
- Portfolio & Sector Allocation: `screenshots/04_portfolio_analytics.png`
- Admin Management Console: `screenshots/05_admin_desk.png`

## Deployment Instructions (Free Cloud Hosting)

To deploy to Render, Railway, or Fly.io:
1. Push `05_Prototype/` (or the full repository) to GitHub.
2. Create a Python Web Service with root directory `05_Prototype`.
3. **Build Command:** `pip install -r backend/requirements.txt`
4. **Start Command:** `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT` (with `PYTHONPATH=backend` or running `python3 run.py` with `OSTS_HOST=0.0.0.0` and `OSTS_PORT=$PORT`).
