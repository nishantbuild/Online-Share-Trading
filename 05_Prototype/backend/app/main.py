"""Online Share Trading System (OSTS) — FastAPI REST API & Static Frontend Server."""
import csv
import io
import random
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .config import CORS_ORIGINS, FRONTEND_DIR, STARTING_VIRTUAL_BALANCE
from .database import get_connection, init_db, populate_stock_market_data, reset_demo_user
from .market_sim import TIMEFRAME_SPECS, compute_simulated_indices, generate_ohlcv_series
from .schemas import (
    AdminStockCreateRequest,
    AdminStockUpdateRequest,
    TradeOrderRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    WatchlistToggleRequest,
)
from .security import hash_password, verify_password
from .trading import execute_buy_order, execute_sell_order


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Online Share Trading System (OSTS) API",
    description="Academic Virtual Stock Trading Simulation Platform (Educational Use Only — No Real Money).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def enrich_stock(row) -> dict:
    s = dict(row)
    prev = float(s["previous_close"])
    curr = float(s["current_price"])
    change = round(curr - prev, 2)
    change_pct = round((change / prev) * 100.0, 2) if prev > 0 else 0.0
    s["change"] = change
    s["change_percent"] = change_pct
    s["is_active"] = bool(s["is_active"])
    return s


def compute_portfolio_payload(conn, user_id: int) -> dict:
    user = conn.execute("SELECT id, full_name, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    wallet = conn.execute("SELECT balance, initial_balance, updated_at FROM virtual_wallets WHERE user_id = ?", (user_id,)).fetchone()
    portfolio = conn.execute("SELECT id, name FROM portfolios WHERE user_id = ?", (user_id,)).fetchone()
    if not wallet or not portfolio:
        raise HTTPException(status_code=404, detail="Wallet or portfolio missing.")

    rows = conn.execute(
        """SELECT ph.id, ph.stock_id, ph.quantity, ph.average_buy_price, ph.updated_at,
                  s.symbol, s.company_name, s.sector, s.current_price, s.previous_close
           FROM portfolio_holdings ph
           JOIN stocks s ON s.id = ph.stock_id
           WHERE ph.portfolio_id = ?
           ORDER BY (ph.quantity * s.current_price) DESC""",
        (portfolio["id"],),
    ).fetchall()

    holdings = []
    total_invested = 0.0
    total_current = 0.0
    day_pnl_total = 0.0
    sector_map: dict[str, float] = {}

    for r in rows:
        qty = int(r["quantity"])
        avg_p = round(float(r["average_buy_price"]), 2)
        cmp = round(float(r["current_price"]), 2)
        prev = round(float(r["previous_close"]), 2)
        invested = round(qty * avg_p, 2)
        current_val = round(qty * cmp, 2)
        pnl = round(current_val - invested, 2)
        pnl_pct = round((pnl / invested) * 100.0, 2) if invested > 0 else 0.0
        day_pnl = round((cmp - prev) * qty, 2)

        total_invested += invested
        total_current += current_val
        day_pnl_total += day_pnl
        sector_map[r["sector"]] = round(sector_map.get(r["sector"], 0.0) + current_val, 2)

        holdings.append({
            "stock_id": r["stock_id"],
            "symbol": r["symbol"],
            "company_name": r["company_name"],
            "sector": r["sector"],
            "quantity": qty,
            "average_buy_price": avg_p,
            "current_price": cmp,
            "invested_value": invested,
            "current_value": current_val,
            "unrealized_pnl": pnl,
            "unrealized_pnl_percent": pnl_pct,
            "day_pnl": day_pnl,
        })

    total_invested = round(total_invested, 2)
    total_current = round(total_current, 2)
    unrealized_pnl = round(total_current - total_invested, 2)
    unrealized_pnl_pct = round((unrealized_pnl / total_invested) * 100.0, 2) if total_invested > 0 else 0.0
    cash_balance = round(float(wallet["balance"]), 2)
    total_equity = round(cash_balance + total_current, 2)

    allocation = [
        {
            "sector": sec,
            "value": val,
            "percentage": round((val / total_current) * 100.0, 2) if total_current > 0 else 0.0,
        }
        for sec, val in sorted(sector_map.items(), key=lambda x: x[1], reverse=True)
    ]

    return {
        "user_id": user_id,
        "portfolio_name": portfolio["name"],
        "cash_balance": cash_balance,
        "initial_balance": round(float(wallet["initial_balance"]), 2),
        "total_invested": total_invested,
        "portfolio_value": total_current,
        "total_equity": total_equity,
        "unrealized_pnl": unrealized_pnl,
        "unrealized_pnl_percent": unrealized_pnl_pct,
        "day_pnl": round(day_pnl_total, 2),
        "holdings": holdings,
        "sector_allocation": allocation,
    }


def require_admin(conn, x_role: Optional[str], admin_user_id: Optional[int] = None):
    if x_role and x_role.upper() == "ADMIN":
        return
    if admin_user_id is not None:
        u = conn.execute("SELECT role FROM users WHERE id = ?", (admin_user_id,)).fetchone()
        if u and u["role"] == "ADMIN":
            return
    raise HTTPException(status_code=403, detail="Admin role privileges required.")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "OSTS FastAPI Simulation Backend", "disclaimer": "Educational Simulation Only"}


# --- Auth Endpoints (FR-01, FR-02, FR-03) ---
@app.post("/api/auth/register", status_code=201)
def register_user(payload: UserRegisterRequest):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (payload.email,)).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")

        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            """INSERT INTO users (full_name, email, password_hash, phone, role, risk_profile)
               VALUES (?, ?, ?, ?, 'USER', ?)""",
            (payload.full_name.strip(), payload.email, hash_password(payload.password), payload.phone.strip(), payload.risk_profile),
        )
        new_uid = cur.lastrowid
        conn.execute(
            "INSERT INTO virtual_wallets (user_id, balance, initial_balance) VALUES (?, ?, ?)",
            (new_uid, STARTING_VIRTUAL_BALANCE, STARTING_VIRTUAL_BALANCE),
        )
        conn.execute("INSERT INTO portfolios (user_id, name) VALUES (?, ?)", (new_uid, f"{payload.full_name.split()[0]}'s Portfolio"))
        conn.execute("INSERT INTO watchlists (user_id, name) VALUES (?, ?)", (new_uid, "My Watchlist"))
        conn.commit()

        user = conn.execute(
            "SELECT id, full_name, email, phone, role, risk_profile, created_at FROM users WHERE id = ?",
            (new_uid,),
        ).fetchone()
        return {"message": "Registration successful. ₹1,00,000.00 virtual balance credited.", "user": dict(user)}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        conn.close()


@app.post("/api/auth/login")
def login_user(payload: UserLoginRequest):
    conn = get_connection()
    try:
        u = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email.strip().lower(),)).fetchone()
        if not u or not verify_password(payload.password, u["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid email or password.")
        return {
            "message": "Login successful.",
            "user": {
                "id": u["id"],
                "full_name": u["full_name"],
                "email": u["email"],
                "phone": u["phone"],
                "role": u["role"],
                "risk_profile": u["risk_profile"],
                "created_at": u["created_at"],
            },
        }
    finally:
        conn.close()


# --- Dashboard & Market Overview (FR-04 .. FR-07) ---
@app.get("/api/dashboard/{user_id}")
def get_dashboard(user_id: int):
    conn = get_connection()
    try:
        portfolio_data = compute_portfolio_payload(conn, user_id)
        stock_rows = conn.execute("SELECT * FROM stocks WHERE is_active = 1 ORDER BY symbol ASC").fetchall()
        stocks = [enrich_stock(r) for r in stock_rows]
        indices = compute_simulated_indices(stocks)

        sorted_by_pct = sorted(stocks, key=lambda x: x["change_percent"], reverse=True)
        top_gainers = sorted_by_pct[:4]
        top_losers = sorted(stocks, key=lambda x: x["change_percent"])[:4]

        recent_txs = [
            dict(r)
            for r in conn.execute(
                """SELECT t.*, s.symbol, s.company_name
                   FROM transactions t
                   JOIN stocks s ON s.id = t.stock_id
                   WHERE t.user_id = ?
                   ORDER BY t.created_at DESC, t.id DESC
                   LIMIT 5""",
                (user_id,),
            ).fetchall()
        ]

        return {
            "summary": {
                "cash_balance": portfolio_data["cash_balance"],
                "total_invested": portfolio_data["total_invested"],
                "portfolio_value": portfolio_data["portfolio_value"],
                "total_equity": portfolio_data["total_equity"],
                "unrealized_pnl": portfolio_data["unrealized_pnl"],
                "unrealized_pnl_percent": portfolio_data["unrealized_pnl_percent"],
                "day_pnl": portfolio_data["day_pnl"],
                "holdings_count": len(portfolio_data["holdings"]),
            },
            "indices": indices,
            "top_gainers": top_gainers,
            "top_losers": top_losers,
            "recent_transactions": recent_txs,
            "holdings_preview": portfolio_data["holdings"][:5],
        }
    finally:
        conn.close()


@app.get("/api/market/overview")
def get_market_overview():
    conn = get_connection()
    try:
        stocks = [enrich_stock(r) for r in conn.execute("SELECT * FROM stocks WHERE is_active = 1").fetchall()]
        return {
            "indices": compute_simulated_indices(stocks),
            "gainers": sorted(stocks, key=lambda x: x["change_percent"], reverse=True)[:5],
            "losers": sorted(stocks, key=lambda x: x["change_percent"])[:5],
            "active_count": len(stocks),
        }
    finally:
        conn.close()


@app.post("/api/market/tick")
def simulate_market_tick():
    """Simulate a realistic intraday market price tick across all active stocks."""
    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute("SELECT id, current_price, day_high, day_low, week_52_high, week_52_low, volume FROM stocks WHERE is_active = 1").fetchall()
        updated = []
        for r in rows:
            pct = random.uniform(-0.018, 0.018)
            new_p = round(max(10.0, float(r["current_price"]) * (1.0 + pct)), 2)
            day_h = max(float(r["day_high"]), new_p)
            day_l = min(float(r["day_low"]), new_p)
            w52_h = max(float(r["week_52_high"]), new_p)
            w52_l = min(float(r["week_52_low"]), new_p)
            new_vol = int(r["volume"]) + random.randint(1500, 28000)
            conn.execute(
                """UPDATE stocks
                   SET current_price = ?, day_high = ?, day_low = ?, week_52_high = ?, week_52_low = ?,
                       volume = ?, updated_at = datetime('now')
                   WHERE id = ?""",
                (new_p, round(day_h, 2), round(day_l, 2), round(w52_h, 2), round(w52_l, 2), new_vol, r["id"]),
            )
            # Update latest 1D candle close
            conn.execute(
                """UPDATE market_data SET close_price = ?, high_price = MAX(high_price, ?), low_price = MIN(low_price, ?)
                   WHERE id = (SELECT id FROM market_data WHERE stock_id = ? AND timeframe = '1D' ORDER BY id DESC LIMIT 1)""",
                (new_p, new_p, new_p, r["id"]),
            )
            updated.append({"stock_id": r["id"], "new_price": new_p})
        conn.commit()
        return {"message": f"Simulated market tick applied to {len(updated)} active stocks.", "updated_count": len(updated)}
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        conn.close()


# --- Stock Listing, Search, Details & Chart (FR-08 .. FR-11) ---
@app.get("/api/stocks")
def list_stocks(
    search: Optional[str] = Query(default=None),
    sector: Optional[str] = Query(default=None),
    sort_by: Optional[str] = Query(default="symbol"),
    include_inactive: bool = Query(default=False),
):
    conn = get_connection()
    try:
        query = "SELECT * FROM stocks WHERE 1=1"
        params = []
        if not include_inactive:
            query += " AND is_active = 1"
        if search and search.strip():
            term = f"%{search.strip().lower()}%"
            query += " AND (LOWER(symbol) LIKE ? OR LOWER(company_name) LIKE ?)"
            params.extend([term, term])
        if sector and sector.strip() and sector.strip().upper() != "ALL":
            query += " AND sector = ?"
            params.append(sector.strip())

        rows = [enrich_stock(r) for r in conn.execute(query, params).fetchall()]
        if sort_by == "price_desc":
            rows.sort(key=lambda x: x["current_price"], reverse=True)
        elif sort_by == "price_asc":
            rows.sort(key=lambda x: x["current_price"])
        elif sort_by == "change_desc":
            rows.sort(key=lambda x: x["change_percent"], reverse=True)
        elif sort_by == "change_asc":
            rows.sort(key=lambda x: x["change_percent"])
        else:
            rows.sort(key=lambda x: x["symbol"])

        sectors = sorted({r["sector"] for r in conn.execute("SELECT DISTINCT sector FROM stocks").fetchall()})
        return {"stocks": rows, "sectors": sectors, "count": len(rows)}
    finally:
        conn.close()


@app.get("/api/stocks/{stock_id}")
def get_stock_details(stock_id: int, user_id: int = Query(default=1)):
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM stocks WHERE id = ?", (stock_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Stock not found.")
        stock = enrich_stock(row)

        wl = conn.execute("SELECT id FROM watchlists WHERE user_id = ?", (user_id,)).fetchone()
        in_watchlist = False
        if wl:
            in_watchlist = (
                conn.execute(
                    "SELECT 1 FROM watchlist_items WHERE watchlist_id = ? AND stock_id = ?",
                    (wl["id"], stock_id),
                ).fetchone()
                is not None
            )

        pf = conn.execute("SELECT id FROM portfolios WHERE user_id = ?", (user_id,)).fetchone()
        owned_qty = 0
        avg_buy = 0.0
        if pf:
            h = conn.execute(
                "SELECT quantity, average_buy_price FROM portfolio_holdings WHERE portfolio_id = ? AND stock_id = ?",
                (pf["id"], stock_id),
            ).fetchone()
            if h:
                owned_qty = int(h["quantity"])
                avg_buy = float(h["average_buy_price"])

        stock["in_watchlist"] = in_watchlist
        stock["owned_quantity"] = owned_qty
        stock["average_buy_price"] = avg_buy
        return stock
    finally:
        conn.close()


@app.get("/api/stocks/{stock_id}/chart")
def get_stock_chart(stock_id: int, timeframe: str = Query(default="1M")):
    if timeframe not in TIMEFRAME_SPECS:
        raise HTTPException(status_code=400, detail=f"Invalid timeframe. Allowed: {', '.join(TIMEFRAME_SPECS.keys())}")
    conn = get_connection()
    try:
        stock = conn.execute("SELECT id, symbol, current_price FROM stocks WHERE id = ?", (stock_id,)).fetchone()
        if not stock:
            raise HTTPException(status_code=404, detail="Stock not found.")

        rows = conn.execute(
            """SELECT timestamp, open_price, high_price, low_price, close_price, volume
               FROM market_data WHERE stock_id = ? AND timeframe = ? ORDER BY id ASC""",
            (stock_id, timeframe),
        ).fetchall()

        if rows:
            series = [dict(r) for r in rows]
            series[-1]["close_price"] = round(float(stock["current_price"]), 2)
        else:
            series = generate_ohlcv_series(stock_id, float(stock["current_price"]), timeframe)

        return {"stock_id": stock_id, "symbol": stock["symbol"], "timeframe": timeframe, "series": series}
    finally:
        conn.close()


# --- Virtual Trading Engine (FR-13 .. FR-18) ---
@app.post("/api/trades/buy", status_code=201)
def buy_shares(payload: TradeOrderRequest):
    conn = get_connection()
    try:
        return execute_buy_order(conn, payload.user_id, payload.stock_id, payload.quantity, payload.notes or "")
    finally:
        conn.close()


@app.post("/api/trades/sell", status_code=201)
def sell_shares(payload: TradeOrderRequest):
    conn = get_connection()
    try:
        return execute_sell_order(conn, payload.user_id, payload.stock_id, payload.quantity, payload.notes or "")
    finally:
        conn.close()


# --- Portfolio (FR-19 .. FR-21) ---
@app.get("/api/portfolio/{user_id}")
def get_portfolio(user_id: int):
    conn = get_connection()
    try:
        return compute_portfolio_payload(conn, user_id)
    finally:
        conn.close()


# --- Watchlist (FR-22 .. FR-24) ---
@app.get("/api/watchlist/{user_id}")
def get_watchlist(user_id: int):
    conn = get_connection()
    try:
        wl = conn.execute("SELECT id, name FROM watchlists WHERE user_id = ?", (user_id,)).fetchone()
        if not wl:
            raise HTTPException(status_code=404, detail="Watchlist not found.")
        rows = conn.execute(
            """SELECT s.*, wi.added_at
               FROM watchlist_items wi
               JOIN stocks s ON s.id = wi.stock_id
               WHERE wi.watchlist_id = ?
               ORDER BY wi.added_at DESC, s.symbol ASC""",
            (wl["id"],),
        ).fetchall()
        items = [enrich_stock(r) | {"added_at": r["added_at"]} for r in rows]
        return {"watchlist_name": wl["name"], "items": items, "count": len(items)}
    finally:
        conn.close()


@app.post("/api/watchlist/add", status_code=201)
def add_to_watchlist(payload: WatchlistToggleRequest):
    conn = get_connection()
    try:
        wl = conn.execute("SELECT id FROM watchlists WHERE user_id = ?", (payload.user_id,)).fetchone()
        stock = conn.execute("SELECT id, symbol FROM stocks WHERE id = ?", (payload.stock_id,)).fetchone()
        if not wl or not stock:
            raise HTTPException(status_code=404, detail="Watchlist or stock not found.")

        existing = conn.execute(
            "SELECT id FROM watchlist_items WHERE watchlist_id = ? AND stock_id = ?",
            (wl["id"], payload.stock_id),
        ).fetchone()
        if existing:
            return {"message": f"{stock['symbol']} is already in your watchlist.", "already_present": True}

        conn.execute("INSERT INTO watchlist_items (watchlist_id, stock_id) VALUES (?, ?)", (wl["id"], payload.stock_id))
        conn.commit()
        return {"message": f"Added {stock['symbol']} to watchlist.", "already_present": False}
    finally:
        conn.close()


@app.delete("/api/watchlist/{user_id}/{stock_id}")
def remove_from_watchlist(user_id: int, stock_id: int):
    conn = get_connection()
    try:
        wl = conn.execute("SELECT id FROM watchlists WHERE user_id = ?", (user_id,)).fetchone()
        if not wl:
            raise HTTPException(status_code=404, detail="Watchlist not found.")
        cur = conn.execute(
            "DELETE FROM watchlist_items WHERE watchlist_id = ? AND stock_id = ?",
            (wl["id"], stock_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Stock not present in watchlist.")
        return {"message": "Removed stock from watchlist."}
    finally:
        conn.close()


# --- Transaction History & CSV Export (FR-25, FR-26) ---
@app.get("/api/transactions/{user_id}")
def list_transactions(
    user_id: int,
    tx_type: Optional[str] = Query(default=None),
    symbol: Optional[str] = Query(default=None),
):
    conn = get_connection()
    try:
        query = """
            SELECT t.*, s.symbol, s.company_name
            FROM transactions t
            JOIN stocks s ON s.id = t.stock_id
            WHERE t.user_id = ?
        """
        params: list = [user_id]
        if tx_type and tx_type.upper() in ("BUY", "SELL"):
            query += " AND t.transaction_type = ?"
            params.append(tx_type.upper())
        if symbol and symbol.strip():
            query += " AND LOWER(s.symbol) LIKE ?"
            params.append(f"%{symbol.strip().lower()}%")
        query += " ORDER BY t.created_at DESC, t.id DESC"
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
        return {"transactions": rows, "count": len(rows)}
    finally:
        conn.close()


@app.get("/api/transactions/{user_id}/export")
def export_transactions_csv(user_id: int):
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT t.id, t.created_at, s.symbol, s.company_name, t.transaction_type,
                      t.quantity, t.price_per_share, t.total_amount, t.status, t.notes
               FROM transactions t
               JOIN stocks s ON s.id = t.stock_id
               WHERE t.user_id = ?
               ORDER BY t.created_at DESC, t.id DESC""",
            (user_id,),
        ).fetchall()
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Transaction ID", "DateTime", "Symbol", "Company", "Type", "Quantity", "Price (INR)", "Total (INR)", "Status", "Notes"])
        for r in rows:
            writer.writerow([r["id"], r["created_at"], r["symbol"], r["company_name"], r["transaction_type"], r["quantity"], r["price_per_share"], r["total_amount"], r["status"], r["notes"]])
        buf.seek(0)
        return StreamingResponse(
            iter([buf.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=osts_transactions_user_{user_id}.csv"},
        )
    finally:
        conn.close()


# --- User Profile & Demo Reset (FR-27, FR-28) ---
@app.get("/api/users/{user_id}")
def get_user_profile(user_id: int):
    conn = get_connection()
    try:
        u = conn.execute(
            "SELECT id, full_name, email, phone, role, risk_profile, created_at, updated_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")
        wallet = conn.execute("SELECT balance, initial_balance, updated_at FROM virtual_wallets WHERE user_id = ?", (user_id,)).fetchone()
        tx_count = conn.execute("SELECT COUNT(*) FROM transactions WHERE user_id = ?", (user_id,)).fetchone()[0]
        return {"user": dict(u), "wallet": dict(wallet) if wallet else {}, "transaction_count": tx_count}
    finally:
        conn.close()


@app.put("/api/users/{user_id}")
def update_user_profile(user_id: int, payload: UserProfileUpdateRequest):
    conn = get_connection()
    try:
        existing = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="User not found.")
        conn.execute(
            """UPDATE users SET full_name = ?, phone = ?, risk_profile = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (payload.full_name.strip(), payload.phone.strip(), payload.risk_profile, user_id),
        )
        conn.commit()
        updated = conn.execute(
            "SELECT id, full_name, email, phone, role, risk_profile, created_at, updated_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return {"message": "Profile updated successfully.", "user": dict(updated)}
    finally:
        conn.close()


@app.post("/api/demo/reset")
def demo_reset():
    conn = get_connection()
    try:
        return reset_demo_user(conn)
    finally:
        conn.close()


# --- Admin Dashboard Endpoints (FR-29, FR-30) ---
@app.get("/api/admin/overview")
def admin_overview(x_role: Optional[str] = Header(default=None), admin_user_id: Optional[int] = Query(default=2)):
    conn = get_connection()
    try:
        require_admin(conn, x_role, admin_user_id)
        users_raw = conn.execute(
            """SELECT u.id, u.full_name, u.email, u.role, u.risk_profile, u.created_at, w.balance, w.initial_balance
               FROM users u
               LEFT JOIN virtual_wallets w ON w.user_id = u.id
               ORDER BY u.id ASC"""
        ).fetchall()

        users_out = []
        for u in users_raw:
            pf = compute_portfolio_payload(conn, u["id"])
            tx_cnt = conn.execute("SELECT COUNT(*) FROM transactions WHERE user_id = ?", (u["id"],)).fetchone()[0]
            users_out.append({
                "id": u["id"],
                "full_name": u["full_name"],
                "email": u["email"],
                "role": u["role"],
                "risk_profile": u["risk_profile"],
                "created_at": u["created_at"],
                "cash_balance": pf["cash_balance"],
                "portfolio_value": pf["portfolio_value"],
                "total_equity": pf["total_equity"],
                "transaction_count": tx_cnt,
            })

        stats_row = conn.execute(
            """SELECT COUNT(*) AS total_tx,
                      COALESCE(SUM(total_amount), 0) AS total_volume,
                      SUM(CASE WHEN transaction_type = 'BUY' THEN 1 ELSE 0 END) AS buy_count,
                      SUM(CASE WHEN transaction_type = 'SELL' THEN 1 ELSE 0 END) AS sell_count
               FROM transactions"""
        ).fetchone()
        total_stocks = conn.execute("SELECT COUNT(*) FROM stocks").fetchone()[0]
        active_stocks = conn.execute("SELECT COUNT(*) FROM stocks WHERE is_active = 1").fetchone()[0]

        return {
            "kpis": {
                "total_users": len(users_out),
                "total_stocks": total_stocks,
                "active_stocks": active_stocks,
                "total_transactions": int(stats_row["total_tx"] or 0),
                "total_traded_volume": round(float(stats_row["total_volume"] or 0.0), 2),
                "buy_orders": int(stats_row["buy_count"] or 0),
                "sell_orders": int(stats_row["sell_count"] or 0),
            },
            "users": users_out,
            "stocks": [enrich_stock(r) for r in conn.execute("SELECT * FROM stocks ORDER BY id ASC").fetchall()],
        }
    finally:
        conn.close()


@app.post("/api/admin/stocks", status_code=201)
def admin_create_stock(payload: AdminStockCreateRequest, x_role: Optional[str] = Header(default="ADMIN")):
    conn = get_connection()
    try:
        require_admin(conn, x_role, None)
        exists = conn.execute("SELECT id FROM stocks WHERE symbol = ?", (payload.symbol,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail=f"Stock symbol {payload.symbol} already exists.")

        p = round(float(payload.current_price), 2)
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute(
            """INSERT INTO stocks
               (symbol, company_name, sector, current_price, previous_close, open_price, day_high, day_low,
                week_52_high, week_52_low, volume, market_cap_cr, pe_ratio, description, is_active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)""",
            (
                payload.symbol,
                payload.company_name.strip(),
                payload.sector.strip(),
                p,
                p,
                p,
                round(p * 1.015, 2),
                round(p * 0.985, 2),
                round(p * 1.18, 2),
                round(p * 0.78, 2),
                payload.volume,
                payload.market_cap_cr,
                payload.pe_ratio,
                payload.description.strip(),
            ),
        )
        sid = cur.lastrowid
        populate_stock_market_data(conn, sid, p)
        conn.commit()
        created = conn.execute("SELECT * FROM stocks WHERE id = ?", (sid,)).fetchone()
        return {"message": f"Stock {payload.symbol} added successfully.", "stock": enrich_stock(created)}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        conn.close()


@app.put("/api/admin/stocks/{stock_id}")
def admin_update_stock(stock_id: int, payload: AdminStockUpdateRequest, x_role: Optional[str] = Header(default="ADMIN")):
    conn = get_connection()
    try:
        require_admin(conn, x_role, None)
        existing = conn.execute("SELECT * FROM stocks WHERE id = ?", (stock_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Stock not found.")

        new_name = payload.company_name.strip() if payload.company_name is not None else existing["company_name"]
        new_sector = payload.sector.strip() if payload.sector is not None else existing["sector"]
        new_price = round(float(payload.current_price), 2) if payload.current_price is not None else float(existing["current_price"])
        new_mcap = payload.market_cap_cr if payload.market_cap_cr is not None else existing["market_cap_cr"]
        new_pe = payload.pe_ratio if payload.pe_ratio is not None else existing["pe_ratio"]
        new_desc = payload.description.strip() if payload.description is not None else existing["description"]
        new_active = (1 if payload.is_active else 0) if payload.is_active is not None else existing["is_active"]

        day_h = max(float(existing["day_high"]), new_price)
        day_l = min(float(existing["day_low"]), new_price)
        w52_h = max(float(existing["week_52_high"]), new_price)
        w52_l = min(float(existing["week_52_low"]), new_price)

        conn.execute(
            """UPDATE stocks
               SET company_name = ?, sector = ?, current_price = ?, day_high = ?, day_low = ?,
                   week_52_high = ?, week_52_low = ?, market_cap_cr = ?, pe_ratio = ?,
                   description = ?, is_active = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (new_name, new_sector, new_price, day_h, day_l, w52_h, w52_l, new_mcap, new_pe, new_desc, new_active, stock_id),
        )
        conn.commit()
        updated = conn.execute("SELECT * FROM stocks WHERE id = ?", (stock_id,)).fetchone()
        return {"message": f"Updated {existing['symbol']}.", "stock": enrich_stock(updated)}
    finally:
        conn.close()


# --- Serve Static Frontend SPA ---
if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")

    @app.get("/")
    def serve_index():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
