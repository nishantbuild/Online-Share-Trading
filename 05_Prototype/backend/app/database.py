"""SQLite database initialization, seeding, and ACID transaction helpers."""
import sqlite3
from pathlib import Path

from .config import DB_PATH, SCHEMA_PATH, SEED_PATH, STARTING_VIRTUAL_BALANCE
from .market_sim import TIMEFRAME_SPECS, generate_ohlcv_series
from .security import hash_password


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def populate_stock_market_data(conn: sqlite3.Connection, stock_id: int, current_price: float) -> None:
    """Populate OHLCV candles in market_data for a stock across all timeframes."""
    conn.execute("DELETE FROM market_data WHERE stock_id = ?", (stock_id,))
    rows = []
    for tf in TIMEFRAME_SPECS:
        for pt in generate_ohlcv_series(stock_id, current_price, tf):
            rows.append((
                stock_id,
                tf,
                pt["timestamp"],
                pt["open_price"],
                pt["high_price"],
                pt["low_price"],
                pt["close_price"],
                pt["volume"],
            ))
    conn.executemany(
        """INSERT INTO market_data
           (stock_id, timeframe, timestamp, open_price, high_price, low_price, close_price, volume)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        rows,
    )


def init_db(db_path: Path | None = None) -> None:
    """Create schema and seed initial demo data if database is empty."""
    conn = get_connection(db_path)
    try:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if user_count == 0:
            seed_sql = SEED_PATH.read_text(encoding="utf-8")
            conn.executescript(seed_sql)
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (hash_password("demo123"), "rahul.demo@osts.edu"),
            )
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (hash_password("admin123"), "admin@osts.edu"),
            )
            stocks = conn.execute("SELECT id, current_price FROM stocks").fetchall()
            for st in stocks:
                populate_stock_market_data(conn, st["id"], st["current_price"])
            conn.commit()
    finally:
        conn.close()


def reset_demo_user(conn: sqlite3.Connection) -> dict:
    """Reset Demo User (id=1) wallet, holdings, watchlist, and transactions to initial seed state."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "UPDATE virtual_wallets SET balance = ?, initial_balance = ?, updated_at = datetime('now') WHERE user_id = 1",
            (STARTING_VIRTUAL_BALANCE, STARTING_VIRTUAL_BALANCE),
        )
        portfolio = conn.execute("SELECT id FROM portfolios WHERE user_id = 1").fetchone()
        if portfolio:
            pid = portfolio["id"]
            conn.execute("DELETE FROM portfolio_holdings WHERE portfolio_id = ?", (pid,))
            seed_holdings = [(pid, 1, 5, 2810.00), (pid, 2, 4, 3980.00), (pid, 4, 8, 1655.00), (pid, 10, 12, 955.00)]
            for p_id, s_id, qty, avg in seed_holdings:
                stock_exists = conn.execute("SELECT 1 FROM stocks WHERE id = ?", (s_id,)).fetchone()
                if stock_exists:
                    conn.execute(
                        "INSERT INTO portfolio_holdings (portfolio_id, stock_id, quantity, average_buy_price) VALUES (?, ?, ?, ?)",
                        (p_id, s_id, qty, avg),
                    )
        watchlist = conn.execute("SELECT id FROM watchlists WHERE user_id = 1").fetchone()
        if watchlist:
            wid = watchlist["id"]
            conn.execute("DELETE FROM watchlist_items WHERE watchlist_id = ?", (wid,))
            for s_id in (3, 5, 7, 13):
                if conn.execute("SELECT 1 FROM stocks WHERE id = ?", (s_id,)).fetchone():
                    conn.execute("INSERT INTO watchlist_items (watchlist_id, stock_id) VALUES (?, ?)", (wid, s_id))

        conn.execute("DELETE FROM transactions WHERE user_id = 1")
        seed_txs = [
            (1, 1, "BUY", 5, 2810.00, 14050.00, "COMPLETED", "Seed demo allocation", "2026-03-10 10:15:00"),
            (1, 2, "BUY", 4, 3980.00, 15920.00, "COMPLETED", "Seed demo allocation", "2026-03-12 11:20:00"),
            (1, 4, "BUY", 10, 1655.00, 16550.00, "COMPLETED", "Seed demo allocation", "2026-03-15 14:05:00"),
            (1, 4, "SELL", 2, 1705.00, 3410.00, "COMPLETED", "Partial profit booking", "2026-03-18 15:10:00"),
            (1, 10, "BUY", 12, 955.00, 11460.00, "COMPLETED", "Seed demo allocation", "2026-03-20 10:45:00"),
        ]
        for row in seed_txs:
            if conn.execute("SELECT 1 FROM stocks WHERE id = ?", (row[1],)).fetchone():
                conn.execute(
                    """INSERT INTO transactions
                       (user_id, stock_id, transaction_type, quantity, price_per_share, total_amount, status, notes, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    row,
                )
        conn.commit()
        return {"message": "Demo account reset to ₹1,00,000.00 initial state and seed holdings."}
    except Exception:
        conn.rollback()
        raise
