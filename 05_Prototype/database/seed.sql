-- Online Share Trading System (OSTS) — Initial Demo & Market Seed Data
-- Educational Simulation Only (Simulated Indian Equities & Virtual INR Currency)

INSERT OR IGNORE INTO users (id, full_name, email, password_hash, phone, role, risk_profile, created_at) VALUES
(1, 'Rahul Sharma (Demo)', 'rahul.demo@osts.edu', 'pbkdf2_sha256$osts_salt_2026$4e7c6a0952b63f2a5b6a3b0f4e1c2f7a0b9c4a6e3e9f8a0b2c3d4e5f6a7b8c9d', '+91-9876543210', 'USER', 'Moderate', '2026-01-15 09:30:00'),
(2, 'Dr. Ananya Verma (Admin)', 'admin@osts.edu', 'pbkdf2_sha256$osts_salt_2026$9c8b7a6f5e4d3c2b1a0f9e8d7c6b5a4f3e2d1c0b9a8f7e6d5c4b3a2f1e0d9c8b', '+91-9811223344', 'ADMIN', 'Conservative', '2026-01-12 09:00:00');

INSERT OR IGNORE INTO virtual_wallets (user_id, balance, initial_balance) VALUES
(1, 100000.00, 100000.00),
(2, 100000.00, 100000.00);

INSERT OR IGNORE INTO portfolios (id, user_id, name) VALUES
(1, 1, 'Demo Virtual Portfolio'),
(2, 2, 'Admin Sandbox Portfolio');

INSERT OR IGNORE INTO watchlists (id, user_id, name) VALUES
(1, 1, 'Core Large-Cap Watchlist'),
(2, 2, 'Admin Monitored Watchlist');

INSERT OR IGNORE INTO stocks (id, symbol, company_name, sector, current_price, previous_close, open_price, day_high, day_low, week_52_high, week_52_low, volume, market_cap_cr, pe_ratio, description, is_active) VALUES
(1, 'RELIANCE', 'Reliance Industries Ltd.', 'Energy', 2948.50, 2912.00, 2918.00, 2962.40, 2905.10, 3217.60, 2220.30, 6842150, 1994820.0, 28.4, 'Diversified conglomerate across energy, petrochemicals, retail, and digital telecommunications (simulated quote).', 1),
(2, 'TCS', 'Tata Consultancy Services Ltd.', 'IT Services', 4125.80, 4089.40, 4095.00, 4148.00, 4082.50, 4592.25, 3591.50, 2319400, 1492510.0, 31.2, 'Global IT services, consulting, and enterprise technology solutions provider (simulated quote).', 1),
(3, 'INFY', 'Infosys Ltd.', 'IT Services', 1842.30, 1861.10, 1859.00, 1867.40, 1834.00, 1991.45, 1358.35, 5120800, 764920.0, 27.6, 'Next-generation digital transformation, cloud, and consulting enterprise (simulated quote).', 1),
(4, 'HDFCBANK', 'HDFC Bank Ltd.', 'Banking & Finance', 1718.60, 1698.20, 1702.00, 1726.90, 1695.00, 1880.00, 1363.55, 11482900, 1309400.0, 19.8, 'Leading private sector banking and financial services institution (simulated quote).', 1),
(5, 'ICICIBANK', 'ICICI Bank Ltd.', 'Banking & Finance', 1284.40, 1269.80, 1272.00, 1291.75, 1265.20, 1362.35, 985.50, 9321450, 904120.0, 18.9, 'Universal private bank offering retail, corporate, and treasury services (simulated quote).', 1),
(6, 'SBIN', 'State Bank of India', 'Banking & Finance', 818.90, 824.50, 823.00, 829.40, 814.10, 912.00, 600.65, 14820300, 730850.0, 10.6, 'India largest public sector banking and financial conglomerate (simulated quote).', 1),
(7, 'BHARTIARTL', 'Bharti Airtel Ltd.', 'Telecom', 1624.75, 1599.00, 1604.00, 1635.20, 1598.10, 1779.00, 960.00, 4912300, 924610.0, 56.2, 'Integrated telecommunications operator spanning mobile, broadband, and enterprise connectivity (simulated quote).', 1),
(8, 'ITC', 'ITC Ltd.', 'FMCG', 488.20, 484.70, 485.00, 491.30, 482.80, 528.50, 399.35, 12940200, 610890.0, 28.9, 'Multi-business conglomerate with strong FMCG, hotels, paperboards, and agribusiness segments (simulated quote).', 1),
(9, 'LT', 'Larsen & Toubro Ltd.', 'Infrastructure', 3592.10, 3628.00, 3620.00, 3639.00, 3578.40, 3963.50, 3175.00, 1945200, 493840.0, 35.7, 'Engineering, procurement, construction, and heavy manufacturing leader (simulated quote).', 1),
(10, 'TATAMOTORS', 'Tata Motors Ltd.', 'Automobile', 936.50, 918.20, 920.50, 944.80, 915.00, 1179.00, 715.40, 16320100, 344720.0, 11.4, 'Global automotive manufacturer producing EVs, passenger cars, and commercial vehicles (simulated quote).', 1),
(11, 'WIPRO', 'Wipro Ltd.', 'IT Services', 562.40, 569.10, 568.00, 571.50, 559.20, 598.40, 412.20, 6421900, 294180.0, 24.5, 'Global technology services and digital business process engineering company (simulated quote).', 1),
(12, 'MARUTI', 'Maruti Suzuki India Ltd.', 'Automobile', 12410.00, 12285.00, 12300.00, 12495.00, 12240.00, 13680.00, 9832.00, 482100, 390140.0, 26.8, 'Largest domestic passenger vehicle manufacturer in India (simulated quote).', 1),
(13, 'SUNPHARMA', 'Sun Pharmaceutical Industries', 'Pharma', 1865.25, 1842.00, 1846.00, 1876.00, 1838.50, 1960.35, 1208.10, 2198400, 447530.0, 41.3, 'Specialty and generic pharmaceutical enterprise operating across global markets (simulated quote).', 1),
(14, 'ASIANPAINT', 'Asian Paints Ltd.', 'Consumer Durables', 2845.60, 2879.00, 2875.00, 2888.00, 2834.00, 3422.95, 2670.10, 1384900, 272940.0, 51.4, 'Leading decorative and industrial coatings manufacturer (simulated quote).', 1);

-- Pre-seeded Demo Holdings for Rahul Sharma (Portfolio ID 1)
INSERT OR IGNORE INTO portfolio_holdings (portfolio_id, stock_id, quantity, average_buy_price) VALUES
(1, 1, 5, 2810.00),
(1, 2, 4, 3980.00),
(1, 4, 8, 1655.00),
(1, 10, 12, 955.00);

-- Pre-seeded Watchlist Items for Demo User (Watchlist ID 1)
INSERT OR IGNORE INTO watchlist_items (watchlist_id, stock_id) VALUES
(1, 3),
(1, 5),
(1, 7),
(1, 13);

-- Pre-seeded Sample Transactions for Demo User (User ID 1)
INSERT OR IGNORE INTO transactions (id, user_id, stock_id, transaction_type, quantity, price_per_share, total_amount, status, notes, created_at) VALUES
(1, 1, 1, 'BUY', 5, 2810.00, 14050.00, 'COMPLETED', 'Seed demo allocation', '2026-03-10 10:15:00'),
(2, 1, 2, 'BUY', 4, 3980.00, 15920.00, 'COMPLETED', 'Seed demo allocation', '2026-03-12 11:20:00'),
(3, 1, 4, 'BUY', 10, 1655.00, 16550.00, 'COMPLETED', 'Seed demo allocation', '2026-03-15 14:05:00'),
(4, 1, 4, 'SELL', 2, 1705.00, 3410.00, 'COMPLETED', 'Partial profit booking', '2026-03-18 15:10:00'),
(5, 1, 10, 'BUY', 12, 955.00, 11460.00, 'COMPLETED', 'Seed demo allocation', '2026-03-20 10:45:00');
