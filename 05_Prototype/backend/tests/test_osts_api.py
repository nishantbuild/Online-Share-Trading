"""Comprehensive Automated Integration & Functional Test Suite for OSTS."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

# Point DB to an isolated temp SQLite file before importing app modules
TMP_DB = Path(tempfile.gettempdir()) / "osts_test_suite.db"
if TMP_DB.exists():
    TMP_DB.unlink()
os.environ["OSTS_DB_PATH"] = str(TMP_DB)

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from app.database import init_db
from app.main import app


class TestOSTSEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db(TMP_DB)
        cls.client = TestClient(app)

    def test_01_health_and_frontend_served(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "ok")

        idx = self.client.get("/")
        self.assertEqual(idx.status_code, 200)
        self.assertIn("OSTS", idx.text)
        self.assertIn("EDUCATIONAL SIMULATION ONLY", idx.text)

    def test_02_demo_dashboard_and_initial_balance(self):
        r = self.client.get("/api/dashboard/1")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertAlmostEqual(body["summary"]["cash_balance"], 100000.00, places=2)
        self.assertGreater(body["summary"]["portfolio_value"], 0)
        self.assertEqual(len(body["indices"]), 4)
        self.assertGreaterEqual(len(body["recent_transactions"]), 1)

    def test_03_stock_listing_search_and_sector_filter(self):
        r = self.client.get("/api/stocks")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.json()["count"], 14)

        sr = self.client.get("/api/stocks?search=tcs")
        self.assertEqual(sr.status_code, 200)
        syms = [s["symbol"] for s in sr.json()["stocks"]]
        self.assertIn("TCS", syms)

        sec = self.client.get("/api/stocks?sector=IT%20Services")
        self.assertEqual(sec.status_code, 200)
        for st in sec.json()["stocks"]:
            self.assertEqual(st["sector"], "IT Services")

        # SQL injection resilience check
        sqli = self.client.get("/api/stocks?search=' OR '1'='1")
        self.assertEqual(sqli.status_code, 200)
        self.assertEqual(sqli.json()["count"], 0)

    def test_04_stock_details_and_charts_all_timeframes(self):
        det = self.client.get("/api/stocks/1?user_id=1")
        self.assertEqual(det.status_code, 200)
        self.assertEqual(det.json()["symbol"], "RELIANCE")

        for tf in ["1D", "1W", "1M", "6M", "1Y"]:
            ch = self.client.get(f"/api/stocks/1/chart?timeframe={tf}")
            self.assertEqual(ch.status_code, 200)
            self.assertGreater(len(ch.json()["series"]), 10)

        bad_tf = self.client.get("/api/stocks/1/chart?timeframe=5Y")
        self.assertEqual(bad_tf.status_code, 400)

    def test_05_buy_shares_valid_and_weighted_avg_update(self):
        before_pf = self.client.get("/api/portfolio/1").json()
        before_cash = before_pf["cash_balance"]
        stock = self.client.get("/api/stocks/8").json()  # ITC ~488.20
        qty = 10
        expected_cost = round(stock["current_price"] * qty, 2)

        res = self.client.post("/api/trades/buy", json={"user_id": 1, "stock_id": 8, "quantity": qty})
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertAlmostEqual(data["new_wallet_balance"], round(before_cash - expected_cost, 2), places=2)
        self.assertEqual(data["holding"]["quantity"], qty)

        # Buy 10 more and check holding increments to 20
        res2 = self.client.post("/api/trades/buy", json={"user_id": 1, "stock_id": 8, "quantity": qty})
        self.assertEqual(res2.status_code, 201)
        self.assertEqual(res2.json()["holding"]["quantity"], 20)

    def test_06_buy_insufficient_balance_and_invalid_quantity(self):
        before_cash = self.client.get("/api/portfolio/1").json()["cash_balance"]
        # MARUTI ~12,410 * 100 = 12,41,000 >> 1,00,000
        fail_bal = self.client.post("/api/trades/buy", json={"user_id": 1, "stock_id": 12, "quantity": 100})
        self.assertEqual(fail_bal.status_code, 400)
        self.assertIn("Insufficient virtual wallet balance", fail_bal.json()["detail"])

        after_cash = self.client.get("/api/portfolio/1").json()["cash_balance"]
        self.assertAlmostEqual(before_cash, after_cash, places=2)

        # Zero / negative quantity validation
        for bad_q in [0, -5]:
            r = self.client.post("/api/trades/buy", json={"user_id": 1, "stock_id": 8, "quantity": bad_q})
            self.assertEqual(r.status_code, 422)

    def test_07_sell_shares_valid_and_excess_quantity_rejected(self):
        before_cash = self.client.get("/api/portfolio/1").json()["cash_balance"]
        stock = self.client.get("/api/stocks/8").json()
        owned = stock["owned_quantity"]
        self.assertGreaterEqual(owned, 20)

        # Attempt selling more than owned
        excess = self.client.post("/api/trades/sell", json={"user_id": 1, "stock_id": 8, "quantity": owned + 5})
        self.assertEqual(excess.status_code, 400)
        self.assertIn("only own", excess.json()["detail"])

        # Valid partial sell of 5 shares
        sell_qty = 5
        res = self.client.post("/api/trades/sell", json={"user_id": 1, "stock_id": 8, "quantity": sell_qty})
        self.assertEqual(res.status_code, 201)
        expected_credit = round(stock["current_price"] * sell_qty, 2)
        self.assertAlmostEqual(res.json()["new_wallet_balance"], round(before_cash + expected_credit, 2), places=2)
        self.assertEqual(res.json()["holding"]["quantity"], owned - sell_qty)

        # Sell remaining shares cleanly removes holding
        rem_qty = owned - sell_qty
        res_all = self.client.post("/api/trades/sell", json={"user_id": 1, "stock_id": 8, "quantity": rem_qty})
        self.assertEqual(res_all.status_code, 201)
        self.assertEqual(res_all.json()["holding"]["quantity"], 0)

    def test_08_watchlist_add_duplicate_and_remove(self):
        add_r = self.client.post("/api/watchlist/add", json={"user_id": 1, "stock_id": 6})  # SBIN
        self.assertEqual(add_r.status_code, 201)
        self.assertFalse(add_r.json()["already_present"])

        dup_r = self.client.post("/api/watchlist/add", json={"user_id": 1, "stock_id": 6})
        self.assertEqual(dup_r.status_code, 201)
        self.assertTrue(dup_r.json()["already_present"])

        wl = self.client.get("/api/watchlist/1").json()
        self.assertIn("SBIN", [i["symbol"] for i in wl["items"]])

        rm = self.client.delete("/api/watchlist/1/6")
        self.assertEqual(rm.status_code, 200)

    def test_09_transaction_history_filters_and_csv_export(self):
        buys = self.client.get("/api/transactions/1?tx_type=BUY").json()
        self.assertTrue(all(t["transaction_type"] == "BUY" for t in buys["transactions"]))

        csv_r = self.client.get("/api/transactions/1/export")
        self.assertEqual(csv_r.status_code, 200)
        self.assertIn("Transaction ID,DateTime,Symbol", csv_r.text)

    def test_10_profile_update_auth_and_demo_reset(self):
        upd = self.client.put("/api/users/1", json={"full_name": "Rahul S. Tester", "phone": "+91-9000011111", "risk_profile": "Aggressive"})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["user"]["risk_profile"], "Aggressive")

        # Register new user & login
        reg = self.client.post("/api/auth/register", json={
            "full_name": "Priya Patel",
            "email": "priya.test@osts.edu",
            "password": "password123",
            "risk_profile": "Moderate",
        })
        self.assertEqual(reg.status_code, 201)
        new_uid = reg.json()["user"]["id"]
        self.assertAlmostEqual(self.client.get(f"/api/portfolio/{new_uid}").json()["cash_balance"], 100000.00, places=2)

        login_ok = self.client.post("/api/auth/login", json={"email": "priya.test@osts.edu", "password": "password123"})
        self.assertEqual(login_ok.status_code, 200)

        login_bad = self.client.post("/api/auth/login", json={"email": "priya.test@osts.edu", "password": "wrong"})
        self.assertEqual(login_bad.status_code, 401)

        # Demo reset restores ₹1,00,000.00
        rst = self.client.post("/api/demo/reset")
        self.assertEqual(rst.status_code, 200)
        self.assertAlmostEqual(self.client.get("/api/portfolio/1").json()["cash_balance"], 100000.00, places=2)

    def test_11_admin_overview_stock_crud_and_role_guard(self):
        unauth = self.client.get("/api/admin/overview?admin_user_id=1")
        self.assertEqual(unauth.status_code, 403)

        adm = self.client.get("/api/admin/overview?admin_user_id=2", headers={"x-role": "ADMIN"})
        self.assertEqual(adm.status_code, 200)
        self.assertGreaterEqual(adm.json()["kpis"]["total_users"], 2)

        created = self.client.post(
            "/api/admin/stocks",
            headers={"x-role": "ADMIN"},
            json={
                "symbol": "ZOMATO",
                "company_name": "Zomato Ltd.",
                "sector": "Consumer Tech",
                "current_price": 248.50,
            },
        )
        self.assertEqual(created.status_code, 201)
        z_id = created.json()["stock"]["id"]

        # Suspend stock and verify buy rejected
        susp = self.client.put(f"/api/admin/stocks/{z_id}", headers={"x-role": "ADMIN"}, json={"is_active": False})
        self.assertEqual(susp.status_code, 200)
        buy_susp = self.client.post("/api/trades/buy", json={"user_id": 1, "stock_id": z_id, "quantity": 1})
        self.assertEqual(buy_susp.status_code, 400)
        self.assertIn("suspended", buy_susp.json()["detail"])

    def test_12_market_tick_and_performance_sla(self):
        t0 = time.perf_counter()
        tick = self.client.post("/api/market/tick")
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.assertEqual(tick.status_code, 200)
        self.assertGreaterEqual(tick.json()["updated_count"], 14)
        self.assertLess(elapsed_ms, 500.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
