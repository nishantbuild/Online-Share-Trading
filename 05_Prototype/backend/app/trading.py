"""Atomic Virtual Trading Engine (BUY & SELL) with strict ACID guarantees."""
import sqlite3
from fastapi import HTTPException


def execute_buy_order(conn: sqlite3.Connection, user_id: int, stock_id: int, quantity: int, notes: str = "") -> dict:
    """Execute a simulated BUY order atomically inside a SQLite BEGIN IMMEDIATE transaction."""
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be a positive integer.")

    conn.execute("BEGIN IMMEDIATE")
    try:
        user = conn.execute("SELECT id, full_name FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User account not found.")

        stock = conn.execute(
            "SELECT id, symbol, company_name, current_price, is_active FROM stocks WHERE id = ?",
            (stock_id,),
        ).fetchone()
        if not stock:
            raise HTTPException(status_code=404, detail="Stock not found.")
        if stock["is_active"] != 1:
            raise HTTPException(status_code=400, detail=f"Stock {stock['symbol']} is currently suspended by Admin.")

        wallet = conn.execute("SELECT id, balance FROM virtual_wallets WHERE user_id = ?", (user_id,)).fetchone()
        if not wallet:
            raise HTTPException(status_code=404, detail="Virtual wallet not found.")

        portfolio = conn.execute("SELECT id FROM portfolios WHERE user_id = ?", (user_id,)).fetchone()
        if not portfolio:
            raise HTTPException(status_code=404, detail="Portfolio not found.")

        price = round(float(stock["current_price"]), 2)
        total_amount = round(price * quantity, 2)
        available_balance = round(float(wallet["balance"]), 2)

        if available_balance < total_amount:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient virtual wallet balance. Required: ₹{total_amount:,.2f}, Available: ₹{available_balance:,.2f}.",
            )

        new_balance = round(available_balance - total_amount, 2)
        conn.execute(
            "UPDATE virtual_wallets SET balance = ?, updated_at = datetime('now') WHERE user_id = ?",
            (new_balance, user_id),
        )

        holding = conn.execute(
            "SELECT id, quantity, average_buy_price FROM portfolio_holdings WHERE portfolio_id = ? AND stock_id = ?",
            (portfolio["id"], stock_id),
        ).fetchone()

        if holding:
            old_qty = int(holding["quantity"])
            old_avg = float(holding["average_buy_price"])
            new_qty = old_qty + quantity
            new_avg = round(((old_qty * old_avg) + total_amount) / new_qty, 2)
            conn.execute(
                """UPDATE portfolio_holdings
                   SET quantity = ?, average_buy_price = ?, updated_at = datetime('now')
                   WHERE id = ?""",
                (new_qty, new_avg, holding["id"]),
            )
        else:
            new_qty = quantity
            new_avg = price
            conn.execute(
                """INSERT INTO portfolio_holdings (portfolio_id, stock_id, quantity, average_buy_price)
                   VALUES (?, ?, ?, ?)""",
                (portfolio["id"], stock_id, new_qty, new_avg),
            )

        cur = conn.execute(
            """INSERT INTO transactions
               (user_id, stock_id, transaction_type, quantity, price_per_share, total_amount, status, notes)
               VALUES (?, ?, 'BUY', ?, ?, ?, 'COMPLETED', ?)""",
            (user_id, stock_id, quantity, price, total_amount, notes or "Market Buy (Virtual)"),
        )
        tx_id = cur.lastrowid

        # Bump simulated stock volume
        conn.execute(
            "UPDATE stocks SET volume = volume + ?, updated_at = datetime('now') WHERE id = ?",
            (quantity, stock_id),
        )

        conn.commit()
        tx_row = conn.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        return {
            "status": "COMPLETED",
            "message": f"Successfully bought {quantity} shares of {stock['symbol']} at ₹{price:,.2f}.",
            "transaction": dict(tx_row) | {"symbol": stock["symbol"], "company_name": stock["company_name"]},
            "new_wallet_balance": new_balance,
            "holding": {
                "stock_id": stock_id,
                "symbol": stock["symbol"],
                "quantity": new_qty,
                "average_buy_price": new_avg,
            },
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Trading engine failure: {exc}")


def execute_sell_order(conn: sqlite3.Connection, user_id: int, stock_id: int, quantity: int, notes: str = "") -> dict:
    """Execute a simulated SELL order atomically inside a SQLite BEGIN IMMEDIATE transaction."""
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be a positive integer.")

    conn.execute("BEGIN IMMEDIATE")
    try:
        user = conn.execute("SELECT id, full_name FROM users WHERE id = ?", (user_id,)).fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User account not found.")

        stock = conn.execute(
            "SELECT id, symbol, company_name, current_price, is_active FROM stocks WHERE id = ?",
            (stock_id,),
        ).fetchone()
        if not stock:
            raise HTTPException(status_code=404, detail="Stock not found.")
        if stock["is_active"] != 1:
            raise HTTPException(status_code=400, detail=f"Stock {stock['symbol']} is currently suspended by Admin.")

        wallet = conn.execute("SELECT id, balance FROM virtual_wallets WHERE user_id = ?", (user_id,)).fetchone()
        portfolio = conn.execute("SELECT id FROM portfolios WHERE user_id = ?", (user_id,)).fetchone()
        if not wallet or not portfolio:
            raise HTTPException(status_code=404, detail="Wallet or portfolio not found.")

        holding = conn.execute(
            "SELECT id, quantity, average_buy_price FROM portfolio_holdings WHERE portfolio_id = ? AND stock_id = ?",
            (portfolio["id"], stock_id),
        ).fetchone()

        if not holding:
            raise HTTPException(status_code=400, detail=f"You do not own any shares of {stock['symbol']}.")

        owned_qty = int(holding["quantity"])
        if quantity > owned_qty:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot sell {quantity} shares of {stock['symbol']}. You only own {owned_qty} shares.",
            )

        price = round(float(stock["current_price"]), 2)
        total_amount = round(price * quantity, 2)
        new_balance = round(float(wallet["balance"]) + total_amount, 2)

        conn.execute(
            "UPDATE virtual_wallets SET balance = ?, updated_at = datetime('now') WHERE user_id = ?",
            (new_balance, user_id),
        )

        remaining_qty = owned_qty - quantity
        if remaining_qty == 0:
            conn.execute("DELETE FROM portfolio_holdings WHERE id = ?", (holding["id"],))
        else:
            conn.execute(
                "UPDATE portfolio_holdings SET quantity = ?, updated_at = datetime('now') WHERE id = ?",
                (remaining_qty, holding["id"]),
            )

        cur = conn.execute(
            """INSERT INTO transactions
               (user_id, stock_id, transaction_type, quantity, price_per_share, total_amount, status, notes)
               VALUES (?, ?, 'SELL', ?, ?, ?, 'COMPLETED', ?)""",
            (user_id, stock_id, quantity, price, total_amount, notes or "Market Sell (Virtual)"),
        )
        tx_id = cur.lastrowid

        conn.execute(
            "UPDATE stocks SET volume = volume + ?, updated_at = datetime('now') WHERE id = ?",
            (quantity, stock_id),
        )

        conn.commit()
        tx_row = conn.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,)).fetchone()
        return {
            "status": "COMPLETED",
            "message": f"Successfully sold {quantity} shares of {stock['symbol']} at ₹{price:,.2f}.",
            "transaction": dict(tx_row) | {"symbol": stock["symbol"], "company_name": stock["company_name"]},
            "new_wallet_balance": new_balance,
            "holding": {
                "stock_id": stock_id,
                "symbol": stock["symbol"],
                "quantity": remaining_qty,
                "average_buy_price": float(holding["average_buy_price"]) if remaining_qty > 0 else 0.0,
            },
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception as exc:
        conn.rollback()
        raise HTTPException(status_code=500, detail=f"Trading engine failure: {exc}")
