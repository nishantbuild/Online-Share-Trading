import { api } from "./api.js";
import { renderDonutChart, renderPriceChart } from "./charts.js";

const state = {
  userId: 1,
  userName: "Rahul Sharma (Demo)",
  userRole: "USER",
  page: "dashboard",
  selectedStockId: 1,
  timeframe: "1M",
  chartMode: "area",
  cashBalance: 100000.0,
  autoTickTimer: null,
  tradeModal: { stock: null, mode: "BUY", ownedQty: 0 },
  exploreFilter: { search: "", sector: "ALL", sort_by: "symbol" },
  txFilter: { type: "", symbol: "" },
};

const formatINR = (num) => {
  const n = Number(num || 0);
  const abs = Math.abs(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return n < 0 ? `-₹${abs}` : `₹${abs}`;
};

const formatPct = (num) => {
  const n = Number(num || 0);
  return `${n >= 0 ? "+" : ""}${n.toFixed(2)}%`;
};

const pnlClass = (num) => (Number(num) >= 0 ? "pos" : "neg");

function toast(msg, kind = "ok") {
  const stack = document.getElementById("toast-stack");
  const el = document.createElement("div");
  el.className = `toast ${kind === "err" ? "toast-err" : "toast-ok"}`;
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3800);
}

function setActiveNav(page) {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === page || (page === "details" && btn.dataset.page === "explore"));
  });
}

function updateUserChrome() {
  document.getElementById("sidebar-cash").textContent = formatINR(state.cashBalance);
  document.getElementById("user-chip-name").textContent = state.userName;
  document.getElementById("user-avatar").textContent = (state.userName || "U")[0].toUpperCase();
}

async function refreshTicker() {
  try {
    const dash = await api.getDashboard(state.userId);
    state.cashBalance = dash.summary.cash_balance;
    updateUserChrome();
    const strip = document.getElementById("topbar-ticker");
    strip.innerHTML = dash.indices
      .map(
        (idx) => `
        <span class="ticker-item">
          <strong>${idx.name}</strong>
          <span class="tabular">${Number(idx.value).toLocaleString("en-IN")}</span>
          <span class="tabular ${pnlClass(idx.change)}">${formatPct(idx.change_percent)}</span>
        </span>
      `
      )
      .join("");
  } catch {
    // non-fatal ticker refresh
  }
}

async function navigate(page, stockId = null) {
  state.page = page;
  if (stockId) state.selectedStockId = stockId;
  setActiveNav(page);
  document.getElementById("sidebar").classList.remove("open");
  await renderCurrentPage();
}

async function renderCurrentPage() {
  const root = document.getElementById("app-content");
  root.innerHTML = `<div class="loading-state">Loading ${state.page}...</div>`;
  try {
    if (state.page === "dashboard") await renderDashboard(root);
    else if (state.page === "explore") await renderExplore(root);
    else if (state.page === "details") await renderStockDetails(root, state.selectedStockId);
    else if (state.page === "portfolio") await renderPortfolio(root);
    else if (state.page === "watchlist") await renderWatchlist(root);
    else if (state.page === "transactions") await renderTransactions(root);
    else if (state.page === "profile") await renderProfile(root);
    else if (state.page === "admin") await renderAdmin(root);
  } catch (err) {
    root.innerHTML = `<div class="card"><div class="error-banner">${err.message}</div></div>`;
  }
}

// 1. DASHBOARD
async function renderDashboard(root) {
  const data = await api.getDashboard(state.userId);
  const s = data.summary;
  state.cashBalance = s.cash_balance;
  updateUserChrome();

  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Investor Dashboard</h1>
        <p class="muted">Real-time simulated equity overview for ${state.userName}</p>
      </div>
      <div style="display:flex;gap:8px;">
        <button class="btn btn-primary btn-sm" id="dash-go-explore">Explore & Trade Stocks</button>
      </div>
    </div>

    <div class="kpi-grid">
      <div class="card">
        <div class="kpi-label">Available Virtual Cash</div>
        <div class="kpi-value">${formatINR(s.cash_balance)}</div>
        <div class="kpi-sub muted">Ready for instant virtual orders</div>
      </div>
      <div class="card">
        <div class="kpi-label">Current Portfolio Value</div>
        <div class="kpi-value">${formatINR(s.portfolio_value)}</div>
        <div class="kpi-sub muted">Invested: ${formatINR(s.total_invested)} (${s.holdings_count} stocks)</div>
      </div>
      <div class="card">
        <div class="kpi-label">Total Unrealized P&amp;L</div>
        <div class="kpi-value ${pnlClass(s.unrealized_pnl)}">${formatINR(s.unrealized_pnl)}</div>
        <div class="kpi-sub ${pnlClass(s.unrealized_pnl_percent)}">${formatPct(s.unrealized_pnl_percent)} overall return</div>
      </div>
      <div class="card">
        <div class="kpi-label">Total Account Equity</div>
        <div class="kpi-value">${formatINR(s.total_equity)}</div>
        <div class="kpi-sub ${pnlClass(s.day_pnl)}">Day P&amp;L: ${formatINR(s.day_pnl)}</div>
      </div>
    </div>

    <div class="grid-even">
      <div class="card">
        <div class="section-head">
          <span class="section-title">Top Gainers (Simulated)</span>
          <span class="badge badge-buy">Bullish</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Action</th></tr></thead>
            <tbody>
              ${data.top_gainers
                .map(
                  (st) => `
                <tr>
                  <td><span class="stock-sym" data-stock="${st.id}">${st.symbol}</span><div class="muted">${st.sector}</div></td>
                  <td class="tabular">${formatINR(st.current_price)}</td>
                  <td class="tabular ${pnlClass(st.change_percent)}">${formatPct(st.change_percent)}</td>
                  <td><button class="btn btn-buy btn-sm" data-buy="${st.id}">Buy</button></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="section-head">
          <span class="section-title">Top Losers (Simulated)</span>
          <span class="badge badge-sell">Watch</span>
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Symbol</th><th>Price</th><th>Change</th><th>Action</th></tr></thead>
            <tbody>
              ${data.top_losers
                .map(
                  (st) => `
                <tr>
                  <td><span class="stock-sym" data-stock="${st.id}">${st.symbol}</span><div class="muted">${st.sector}</div></td>
                  <td class="tabular">${formatINR(st.current_price)}</td>
                  <td class="tabular ${pnlClass(st.change_percent)}">${formatPct(st.change_percent)}</td>
                  <td><button class="btn btn-buy btn-sm" data-buy="${st.id}">Buy</button></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="section-head">
        <span class="section-title">Recently Traded Stocks</span>
        <button class="btn btn-outline btn-sm" id="dash-all-tx">View Full Ledger</button>
      </div>
      ${
        data.recent_transactions.length === 0
          ? `<div class="empty-state">No transactions recorded yet. Place your first simulated BUY order!</div>`
          : `<div class="table-wrap">
              <table>
                <thead><tr><th>Date &amp; Time</th><th>Symbol</th><th>Type</th><th>Qty</th><th>Price</th><th>Total</th></tr></thead>
                <tbody>
                  ${data.recent_transactions
                    .map(
                      (t) => `
                    <tr>
                      <td class="muted">${t.created_at}</td>
                      <td><span class="stock-sym" data-stock="${t.stock_id}">${t.symbol}</span></td>
                      <td><span class="badge ${t.transaction_type === "BUY" ? "badge-buy" : "badge-sell"}">${t.transaction_type}</span></td>
                      <td class="tabular">${t.quantity}</td>
                      <td class="tabular">${formatINR(t.price_per_share)}</td>
                      <td class="tabular"><strong>${formatINR(t.total_amount)}</strong></td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;

  root.querySelector("#dash-go-explore").onclick = () => navigate("explore");
  root.querySelector("#dash-all-tx").onclick = () => navigate("transactions");
  bindStockLinks(root);
}

// 2. EXPLORE STOCKS
async function renderExplore(root) {
  const [res, wl] = await Promise.all([api.getStocks(state.exploreFilter), api.getWatchlist(state.userId)]);
  const watchedIds = new Set(wl.items.map((i) => i.id));

  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Explore Stock Market</h1>
        <p class="muted">Browse simulated NSE equities, inspect interactive charts, and trade virtual shares</p>
      </div>
      <span class="badge badge-neutral">${res.count} Active Stocks</span>
    </div>

    <div class="card">
      <div class="toolbar">
        <input type="text" id="exp-search" placeholder="Search symbol or company (e.g. TCS, Reliance)..." value="${state.exploreFilter.search}" style="flex:1;min-width:220px;" />
        <select id="exp-sector">
          <option value="ALL">All Sectors</option>
          ${res.sectors.map((sec) => `<option value="${sec}" ${state.exploreFilter.sector === sec ? "selected" : ""}>${sec}</option>`).join("")}
        </select>
        <select id="exp-sort">
          <option value="symbol" ${state.exploreFilter.sort_by === "symbol" ? "selected" : ""}>Sort: Symbol (A-Z)</option>
          <option value="price_desc" ${state.exploreFilter.sort_by === "price_desc" ? "selected" : ""}>Price: High to Low</option>
          <option value="price_asc" ${state.exploreFilter.sort_by === "price_asc" ? "selected" : ""}>Price: Low to High</option>
          <option value="change_desc" ${state.exploreFilter.sort_by === "change_desc" ? "selected" : ""}>Top Gainers First</option>
          <option value="change_asc" ${state.exploreFilter.sort_by === "change_asc" ? "selected" : ""}>Top Losers First</option>
        </select>
      </div>

      ${
        res.stocks.length === 0
          ? `<div class="empty-state">No stocks match your search criteria.</div>`
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Stock</th><th>Sector</th><th>Price</th><th>Day Change</th>
                    <th>Volume</th><th>Market Cap (Cr)</th><th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  ${res.stocks
                    .map(
                      (st) => `
                    <tr>
                      <td>
                        <span class="stock-sym" data-stock="${st.id}">${st.symbol}</span>
                        <div class="muted">${st.company_name}</div>
                      </td>
                      <td><span class="badge badge-neutral">${st.sector}</span></td>
                      <td class="tabular"><strong>${formatINR(st.current_price)}</strong></td>
                      <td class="tabular ${pnlClass(st.change)}">${formatINR(st.change)} (${formatPct(st.change_percent)})</td>
                      <td class="tabular muted">${Number(st.volume).toLocaleString("en-IN")}</td>
                      <td class="tabular muted">₹${Number(st.market_cap_cr).toLocaleString("en-IN")}</td>
                      <td style="white-space:nowrap;">
                        <button class="btn btn-buy btn-sm" data-buy="${st.id}">Buy</button>
                        <button class="btn btn-outline btn-sm" data-stock="${st.id}">Chart</button>
                        <button class="btn btn-soft btn-sm" data-wl="${st.id}" data-in="${watchedIds.has(st.id) ? "1" : "0"}">
                          ${watchedIds.has(st.id) ? "★ Watched" : "☆ Watch"}
                        </button>
                      </td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;

  const searchInp = root.querySelector("#exp-search");
  searchInp.oninput = (e) => {
    state.exploreFilter.search = e.target.value;
    clearTimeout(searchInp._t);
    searchInp._t = setTimeout(() => renderExplore(root), 180);
  };
  root.querySelector("#exp-sector").onchange = (e) => {
    state.exploreFilter.sector = e.target.value;
    renderExplore(root);
  };
  root.querySelector("#exp-sort").onchange = (e) => {
    state.exploreFilter.sort_by = e.target.value;
    renderExplore(root);
  };
  bindStockLinks(root);
  bindWatchlistButtons(root, () => renderExplore(root));
}

// 3. STOCK DETAILS & INTERACTIVE CHART
async function renderStockDetails(root, stockId) {
  const [st, chartRes] = await Promise.all([
    api.getStockDetails(stockId, state.userId),
    api.getStockChart(stockId, state.timeframe),
  ]);

  root.innerHTML = `
    <div class="page-header">
      <div>
        <button class="btn btn-outline btn-sm" id="det-back" style="margin-bottom:8px;">&larr; Back to Explore</button>
        <h1 class="page-title">${st.symbol} — ${st.company_name}</h1>
        <p class="muted">${st.sector} &bull; P/E: ${st.pe_ratio} &bull; Market Cap: ₹${Number(st.market_cap_cr).toLocaleString("en-IN")} Cr</p>
      </div>
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <div style="text-align:right;margin-right:8px;">
          <div class="kpi-value tabular">${formatINR(st.current_price)}</div>
          <div class="tabular ${pnlClass(st.change)}">${formatINR(st.change)} (${formatPct(st.change_percent)})</div>
        </div>
        <button class="btn btn-buy" id="det-buy">Buy ${st.symbol}</button>
        ${st.owned_quantity > 0 ? `<button class="btn btn-sell" id="det-sell">Sell (${st.owned_quantity} owned)</button>` : ""}
        <button class="btn btn-outline" id="det-wl">${st.in_watchlist ? "★ In Watchlist" : "☆ Add to Watchlist"}</button>
      </div>
    </div>

    <div class="card" style="margin-bottom:18px;">
      <div class="section-head" style="flex-wrap:wrap;">
        <span class="section-title">Interactive Price Chart (${state.timeframe})</span>
        <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
          <div class="chart-mode-pills">
            <button class="pill-btn ${state.chartMode === "area" ? "active" : ""}" data-mode="area">Area</button>
            <button class="pill-btn ${state.chartMode === "candle" ? "active" : ""}" data-mode="candle">Candles</button>
          </div>
          <div class="timeframe-pills">
            ${["1D", "1W", "1M", "6M", "1Y"].map((tf) => `<button class="pill-btn ${state.timeframe === tf ? "active" : ""}" data-tf="${tf}">${tf}</button>`).join("")}
          </div>
        </div>
      </div>
      <div class="chart-box" id="det-chart-box"></div>
    </div>

    <div class="grid-even">
      <div class="card">
        <div class="section-head"><span class="section-title">Market Fundamentals</span></div>
        <table>
          <tbody>
            <tr><td class="muted">Open Price</td><td class="tabular"><strong>${formatINR(st.open_price)}</strong></td><td class="muted">Previous Close</td><td class="tabular"><strong>${formatINR(st.previous_close)}</strong></td></tr>
            <tr><td class="muted">Day High</td><td class="tabular">${formatINR(st.day_high)}</td><td class="muted">Day Low</td><td class="tabular">${formatINR(st.day_low)}</td></tr>
            <tr><td class="muted">52W High</td><td class="tabular">${formatINR(st.week_52_high)}</td><td class="muted">52W Low</td><td class="tabular">${formatINR(st.week_52_low)}</td></tr>
            <tr><td class="muted">Volume</td><td class="tabular">${Number(st.volume).toLocaleString("en-IN")}</td><td class="muted">Your Holding</td><td class="tabular"><strong>${st.owned_quantity} shares</strong></td></tr>
          </tbody>
        </table>
      </div>
      <div class="card">
        <div class="section-head"><span class="section-title">Company Overview</span></div>
        <p style="font-size:0.92rem;color:var(--muted);line-height:1.6;">${st.description}</p>
        ${
          st.owned_quantity > 0
            ? `<div style="margin-top:14px;padding:10px 12px;background:var(--primary-soft);border-radius:8px;font-size:0.86rem;">
                 <strong>Your Position:</strong> ${st.owned_quantity} shares @ Avg ${formatINR(st.average_buy_price)}
               </div>`
            : ""
        }
      </div>
    </div>
  `;

  renderPriceChart(root.querySelector("#det-chart-box"), chartRes.series, state.chartMode, formatINR);

  root.querySelector("#det-back").onclick = () => navigate("explore");
  root.querySelector("#det-buy").onclick = () => openTradeModal(st, "BUY", st.owned_quantity);
  if (st.owned_quantity > 0) {
    root.querySelector("#det-sell").onclick = () => openTradeModal(st, "SELL", st.owned_quantity);
  }
  root.querySelector("#det-wl").onclick = async () => {
    try {
      if (st.in_watchlist) {
        await api.removeWatchlist(state.userId, st.id);
        toast(`Removed ${st.symbol} from watchlist`);
      } else {
        await api.addWatchlist(state.userId, st.id);
        toast(`Added ${st.symbol} to watchlist`);
      }
      renderStockDetails(root, stockId);
    } catch (e) {
      toast(e.message, "err");
    }
  };
  root.querySelectorAll("[data-tf]").forEach((b) => {
    b.onclick = () => {
      state.timeframe = b.dataset.tf;
      renderStockDetails(root, stockId);
    };
  });
  root.querySelectorAll("[data-mode]").forEach((b) => {
    b.onclick = () => {
      state.chartMode = b.dataset.mode;
      renderStockDetails(root, stockId);
    };
  });
}

// 4. PORTFOLIO
async function renderPortfolio(root) {
  const pf = await api.getPortfolio(state.userId);
  state.cashBalance = pf.cash_balance;
  updateUserChrome();

  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">${pf.portfolio_name}</h1>
        <p class="muted">Live holdings valuation, average purchase cost, and unrealized P&amp;L</p>
      </div>
      <button class="btn btn-primary btn-sm" id="pf-add-more">+ Buy More Shares</button>
    </div>

    <div class="kpi-grid">
      <div class="card"><div class="kpi-label">Invested Amount</div><div class="kpi-value">${formatINR(pf.total_invested)}</div></div>
      <div class="card"><div class="kpi-label">Current Market Value</div><div class="kpi-value">${formatINR(pf.portfolio_value)}</div></div>
      <div class="card">
        <div class="kpi-label">Unrealized P&amp;L</div>
        <div class="kpi-value ${pnlClass(pf.unrealized_pnl)}">${formatINR(pf.unrealized_pnl)}</div>
        <div class="kpi-sub ${pnlClass(pf.unrealized_pnl_percent)}">${formatPct(pf.unrealized_pnl_percent)}</div>
      </div>
      <div class="card"><div class="kpi-label">Available Cash</div><div class="kpi-value">${formatINR(pf.cash_balance)}</div></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <div class="section-head"><span class="section-title">Owned Share Holdings</span></div>
        ${
          pf.holdings.length === 0
            ? `<div class="empty-state">Your portfolio is empty. Explore stocks to make your first virtual investment!</div>`
            : `<div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Stock</th><th>Qty</th><th>Avg Buy</th><th>LTP</th>
                      <th>Current Val</th><th>Unrealized P&amp;L</th><th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${pf.holdings
                      .map(
                        (h) => `
                      <tr>
                        <td><span class="stock-sym" data-stock="${h.stock_id}">${h.symbol}</span><div class="muted">${h.sector}</div></td>
                        <td class="tabular"><strong>${h.quantity}</strong></td>
                        <td class="tabular">${formatINR(h.average_buy_price)}</td>
                        <td class="tabular">${formatINR(h.current_price)}</td>
                        <td class="tabular"><strong>${formatINR(h.current_value)}</strong></td>
                        <td class="tabular ${pnlClass(h.unrealized_pnl)}">
                          ${formatINR(h.unrealized_pnl)}<div>(${formatPct(h.unrealized_pnl_percent)})</div>
                        </td>
                        <td style="white-space:nowrap;">
                          <button class="btn btn-buy btn-sm" data-buy="${h.stock_id}">Buy</button>
                          <button class="btn btn-sell btn-sm" data-sell="${h.stock_id}">Sell</button>
                        </td>
                      </tr>`
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>`
        }
      </div>

      <div class="card">
        <div class="section-head"><span class="section-title">Sector Allocation</span></div>
        <div id="pf-donut"></div>
      </div>
    </div>
  `;

  renderDonutChart(root.querySelector("#pf-donut"), pf.sector_allocation, formatINR);
  root.querySelector("#pf-add-more").onclick = () => navigate("explore");
  bindStockLinks(root);
}

// 5. WATCHLIST
async function renderWatchlist(root) {
  const wl = await api.getWatchlist(state.userId);
  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">${wl.watchlist_name}</h1>
        <p class="muted">Track priority stocks and execute instant virtual orders</p>
      </div>
      <button class="btn btn-primary btn-sm" id="wl-explore">+ Add Stocks from Market</button>
    </div>

    <div class="card">
      ${
        wl.items.length === 0
          ? `<div class="empty-state">Your watchlist is empty. Star stocks from Explore Stocks to track them here.</div>`
          : `<div class="table-wrap">
              <table>
                <thead><tr><th>Symbol</th><th>Sector</th><th>Price</th><th>Day Change</th><th>52W Range</th><th>Actions</th></tr></thead>
                <tbody>
                  ${wl.items
                    .map(
                      (st) => `
                    <tr>
                      <td><span class="stock-sym" data-stock="${st.id}">${st.symbol}</span><div class="muted">${st.company_name}</div></td>
                      <td><span class="badge badge-neutral">${st.sector}</span></td>
                      <td class="tabular"><strong>${formatINR(st.current_price)}</strong></td>
                      <td class="tabular ${pnlClass(st.change)}">${formatINR(st.change)} (${formatPct(st.change_percent)})</td>
                      <td class="tabular muted">${formatINR(st.week_52_low)} – ${formatINR(st.week_52_high)}</td>
                      <td style="white-space:nowrap;">
                        <button class="btn btn-buy btn-sm" data-buy="${st.id}">Buy</button>
                        <button class="btn btn-outline btn-sm" data-stock="${st.id}">Chart</button>
                        <button class="btn btn-sell btn-sm" data-rm-wl="${st.id}">Remove</button>
                      </td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;

  root.querySelector("#wl-explore").onclick = () => navigate("explore");
  root.querySelectorAll("[data-rm-wl]").forEach((b) => {
    b.onclick = async () => {
      try {
        await api.removeWatchlist(state.userId, Number(b.dataset.rmWl));
        toast("Stock removed from watchlist");
        renderWatchlist(root);
      } catch (e) {
        toast(e.message, "err");
      }
    };
  });
  bindStockLinks(root);
}

// 6. TRANSACTION HISTORY
async function renderTransactions(root) {
  const res = await api.getTransactions(state.userId, state.txFilter.type, state.txFilter.symbol);
  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Order &amp; Transaction History</h1>
        <p class="muted">Complete audit trail of all simulated BUY and SELL executions</p>
      </div>
      <a class="btn btn-outline btn-sm" href="/api/transactions/${state.userId}/export" target="_blank">Export CSV</a>
    </div>

    <div class="card">
      <div class="toolbar">
        <select id="tx-type">
          <option value="" ${state.txFilter.type === "" ? "selected" : ""}>All Types (BUY &amp; SELL)</option>
          <option value="BUY" ${state.txFilter.type === "BUY" ? "selected" : ""}>BUY Only</option>
          <option value="SELL" ${state.txFilter.type === "SELL" ? "selected" : ""}>SELL Only</option>
        </select>
        <input type="text" id="tx-sym" placeholder="Filter by stock symbol..." value="${state.txFilter.symbol}" />
        <span class="muted">${res.count} records</span>
      </div>

      ${
        res.transactions.length === 0
          ? `<div class="empty-state">No matching transactions found.</div>`
          : `<div class="table-wrap">
              <table>
                <thead>
                  <tr><th>ID</th><th>Timestamp</th><th>Stock</th><th>Type</th><th>Qty</th><th>Exec Price</th><th>Total Amount</th><th>Status</th></tr>
                </thead>
                <tbody>
                  ${res.transactions
                    .map(
                      (t) => `
                    <tr>
                      <td class="muted">#${t.id}</td>
                      <td class="muted">${t.created_at}</td>
                      <td><span class="stock-sym" data-stock="${t.stock_id}">${t.symbol}</span><div class="muted">${t.company_name}</div></td>
                      <td><span class="badge ${t.transaction_type === "BUY" ? "badge-buy" : "badge-sell"}">${t.transaction_type}</span></td>
                      <td class="tabular">${t.quantity}</td>
                      <td class="tabular">${formatINR(t.price_per_share)}</td>
                      <td class="tabular"><strong>${formatINR(t.total_amount)}</strong></td>
                      <td><span class="badge badge-buy">${t.status}</span></td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>`
      }
    </div>
  `;

  root.querySelector("#tx-type").onchange = (e) => {
    state.txFilter.type = e.target.value;
    renderTransactions(root);
  };
  const symInp = root.querySelector("#tx-sym");
  symInp.oninput = (e) => {
    state.txFilter.symbol = e.target.value;
    clearTimeout(symInp._t);
    symInp._t = setTimeout(() => renderTransactions(root), 200);
  };
  bindStockLinks(root);
}

// 7. USER PROFILE
async function renderProfile(root) {
  const res = await api.getUserProfile(state.userId);
  const u = res.user;
  const w = res.wallet;

  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">User Profile &amp; Account</h1>
        <p class="muted">Manage profile details and review virtual trading account metrics</p>
      </div>
    </div>

    <div class="grid-even">
      <div class="card">
        <div class="section-head"><span class="section-title">Edit Profile Details</span></div>
        <form id="prof-form" style="display:flex;flex-direction:column;gap:12px;">
          <div class="form-group"><label>Full Name</label><input type="text" id="pf-name" value="${u.full_name}" required /></div>
          <div class="form-group"><label>Email (Account ID)</label><input type="email" value="${u.email}" disabled /></div>
          <div class="form-group"><label>Phone Number</label><input type="text" id="pf-phone" value="${u.phone || ""}" /></div>
          <div class="form-group">
            <label>Risk Profile</label>
            <select id="pf-risk">
              ${["Conservative", "Moderate", "Aggressive"].map((r) => `<option value="${r}" ${u.risk_profile === r ? "selected" : ""}>${r}</option>`).join("")}
            </select>
          </div>
          <button type="submit" class="btn btn-primary">Save Profile Changes</button>
        </form>
      </div>

      <div class="card">
        <div class="section-head"><span class="section-title">Virtual Trading Account Summary</span></div>
        <table>
          <tbody>
            <tr><td class="muted">Account Role</td><td><span class="badge badge-neutral">${u.role}</span></td></tr>
            <tr><td class="muted">Member Since</td><td>${u.created_at}</td></tr>
            <tr><td class="muted">Initial Virtual Grant</td><td class="tabular"><strong>${formatINR(w.initial_balance)}</strong></td></tr>
            <tr><td class="muted">Current Cash Balance</td><td class="tabular pos">${formatINR(w.balance)}</td></tr>
            <tr><td class="muted">Total Executed Trades</td><td class="tabular">${res.transaction_count}</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  `;

  root.querySelector("#prof-form").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const upd = await api.updateUserProfile(state.userId, {
        full_name: root.querySelector("#pf-name").value,
        phone: root.querySelector("#pf-phone").value,
        risk_profile: root.querySelector("#pf-risk").value,
      });
      state.userName = upd.user.full_name;
      updateUserChrome();
      toast("Profile updated successfully");
    } catch (err) {
      toast(err.message, "err");
    }
  };
}

// 8. ADMIN DASHBOARD
async function renderAdmin(root) {
  const data = await api.getAdminOverview();
  const k = data.kpis;

  root.innerHTML = `
    <div class="page-header">
      <div>
        <h1 class="page-title">Admin Management Console</h1>
        <p class="muted">Platform transaction statistics, registered users, and stock listing controls</p>
      </div>
      <span class="badge badge-neutral">Admin View</span>
    </div>

    <div class="kpi-grid">
      <div class="card"><div class="kpi-label">Registered Users</div><div class="kpi-value">${k.total_users}</div></div>
      <div class="card"><div class="kpi-label">Active Listed Stocks</div><div class="kpi-value">${k.active_stocks} / ${k.total_stocks}</div></div>
      <div class="card"><div class="kpi-label">Total Platform Orders</div><div class="kpi-value">${k.total_transactions}</div><div class="kpi-sub muted">${k.buy_orders} BUY / ${k.sell_orders} SELL</div></div>
      <div class="card"><div class="kpi-label">Total Traded Volume</div><div class="kpi-value">${formatINR(k.total_traded_volume)}</div></div>
    </div>

    <div class="grid-even">
      <div class="card">
        <div class="section-head"><span class="section-title">Add New Simulated Stock Listing</span></div>
        <form id="adm-add-stock" style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
          <div class="form-group"><label>Symbol</label><input type="text" id="as-sym" placeholder="e.g. ZOMATO" required /></div>
          <div class="form-group"><label>Sector</label><input type="text" id="as-sec" placeholder="e.g. Consumer Tech" required /></div>
          <div class="form-group" style="grid-column:span 2;"><label>Company Name</label><input type="text" id="as-name" placeholder="e.g. Zomato Ltd." required /></div>
          <div class="form-group"><label>Initial Price (₹)</label><input type="number" step="0.01" min="1" id="as-price" placeholder="245.50" required /></div>
          <div class="form-group"><label>P/E Ratio</label><input type="number" step="0.1" min="0" id="as-pe" value="35.0" /></div>
          <div style="grid-column:span 2;"><button type="submit" class="btn btn-primary btn-block">Add Stock to Exchange</button></div>
        </form>
      </div>

      <div class="card">
        <div class="section-head"><span class="section-title">Registered Platform Users</span></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>User</th><th>Role</th><th>Cash</th><th>Equity</th><th>Trades</th></tr></thead>
            <tbody>
              ${data.users
                .map(
                  (u) => `
                <tr>
                  <td class="muted">#${u.id}</td>
                  <td><strong>${u.full_name}</strong><div class="muted">${u.email}</div></td>
                  <td><span class="badge badge-neutral">${u.role}</span></td>
                  <td class="tabular">${formatINR(u.cash_balance)}</td>
                  <td class="tabular"><strong>${formatINR(u.total_equity)}</strong></td>
                  <td class="tabular">${u.transaction_count}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="section-head"><span class="section-title">Stock Listings Administration</span></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Symbol</th><th>Company</th><th>Sector</th><th>Price (₹)</th><th>Status</th><th>Quick Update</th></tr></thead>
          <tbody>
            ${data.stocks
              .map(
                (st) => `
              <tr>
                <td><strong>${st.symbol}</strong></td>
                <td>${st.company_name}</td>
                <td>${st.sector}</td>
                <td><input type="number" step="0.05" min="1" value="${st.current_price}" id="adm-p-${st.id}" style="width:110px;" /></td>
                <td><span class="badge ${st.is_active ? "badge-buy" : "badge-sell"}">${st.is_active ? "ACTIVE" : "SUSPENDED"}</span></td>
                <td style="white-space:nowrap;">
                  <button class="btn btn-soft btn-sm" data-adm-save="${st.id}">Save Price</button>
                  <button class="btn btn-outline btn-sm" data-adm-toggle="${st.id}" data-act="${st.is_active ? "1" : "0"}">
                    ${st.is_active ? "Suspend" : "Activate"}
                  </button>
                </td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;

  root.querySelector("#adm-add-stock").onsubmit = async (e) => {
    e.preventDefault();
    try {
      await api.adminCreateStock({
        symbol: root.querySelector("#as-sym").value,
        sector: root.querySelector("#as-sec").value,
        company_name: root.querySelector("#as-name").value,
        current_price: Number(root.querySelector("#as-price").value),
        pe_ratio: Number(root.querySelector("#as-pe").value),
      });
      toast("New simulated stock listing added!");
      renderAdmin(root);
    } catch (err) {
      toast(err.message, "err");
    }
  };

  root.querySelectorAll("[data-adm-save]").forEach((b) => {
    b.onclick = async () => {
      const sid = Number(b.dataset.admSave);
      const price = Number(root.querySelector(`#adm-p-${sid}`).value);
      try {
        await api.adminUpdateStock(sid, { current_price: price });
        toast("Stock price updated");
        renderAdmin(root);
      } catch (err) {
        toast(err.message, "err");
      }
    };
  });

  root.querySelectorAll("[data-adm-toggle]").forEach((b) => {
    b.onclick = async () => {
      const sid = Number(b.dataset.admToggle);
      const active = b.dataset.act !== "1";
      try {
        await api.adminUpdateStock(sid, { is_active: active });
        toast(`Stock ${active ? "activated" : "suspended"}`);
        renderAdmin(root);
      } catch (err) {
        toast(err.message, "err");
      }
    };
  });
}

// --- Shared Interactive Bindings ---
function bindStockLinks(root) {
  root.querySelectorAll("[data-stock]").forEach((el) => {
    el.onclick = () => navigate("details", Number(el.dataset.stock));
  });
  root.querySelectorAll("[data-buy]").forEach((el) => {
    el.onclick = async () => {
      const det = await api.getStockDetails(Number(el.dataset.buy), state.userId);
      openTradeModal(det, "BUY", det.owned_quantity);
    };
  });
  root.querySelectorAll("[data-sell]").forEach((el) => {
    el.onclick = async () => {
      const det = await api.getStockDetails(Number(el.dataset.sell), state.userId);
      openTradeModal(det, "SELL", det.owned_quantity);
    };
  });
}

function bindWatchlistButtons(root, onDone) {
  root.querySelectorAll("[data-wl]").forEach((btn) => {
    btn.onclick = async () => {
      const sid = Number(btn.dataset.wl);
      const inWl = btn.dataset.in === "1";
      try {
        if (inWl) {
          await api.removeWatchlist(state.userId, sid);
          toast("Removed from watchlist");
        } else {
          await api.addWatchlist(state.userId, sid);
          toast("Added to watchlist");
        }
        onDone();
      } catch (err) {
        toast(err.message, "err");
      }
    };
  });
}

// --- Trade Modal Logic ---
function openTradeModal(stock, mode = "BUY", ownedQty = 0) {
  state.tradeModal = { stock, mode, ownedQty };
  document.getElementById("tm-qty").value = 1;
  document.getElementById("tm-error").classList.add("hidden");
  document.getElementById("trade-modal").classList.remove("hidden");
  syncTradeModalUI();
}

function syncTradeModalUI() {
  const { stock, mode, ownedQty } = state.tradeModal;
  if (!stock) return;
  const qty = Math.max(0, parseInt(document.getElementById("tm-qty").value || "0", 10));
  const price = Number(stock.current_price);
  const total = qty * price;
  const postCash = mode === "BUY" ? state.cashBalance - total : state.cashBalance + total;

  document.getElementById("tm-title").textContent = `${mode} ${stock.symbol}`;
  document.getElementById("tm-sub").textContent = `${stock.symbol} — ${stock.company_name}`;
  document.getElementById("tm-price").textContent = formatINR(price);
  document.getElementById("tm-cash").textContent = formatINR(state.cashBalance);
  document.getElementById("tm-owned").textContent = String(ownedQty);
  document.getElementById("tm-total").textContent = formatINR(total);
  document.getElementById("tm-post-cash").textContent = formatINR(postCash);

  const buyTab = document.getElementById("tm-tab-buy");
  const sellTab = document.getElementById("tm-tab-sell");
  buyTab.className = `trade-tab ${mode === "BUY" ? "active-buy" : ""}`;
  sellTab.className = `trade-tab ${mode === "SELL" ? "active-sell" : ""}`;

  const submitBtn = document.getElementById("tm-submit");
  submitBtn.className = `btn ${mode === "BUY" ? "btn-buy" : "btn-sell"}`;
  submitBtn.textContent = `Confirm ${mode} Order`;
}

function setupModalsAndChrome() {
  document.querySelectorAll(".nav-item").forEach((b) => {
    b.onclick = () => navigate(b.dataset.page);
  });

  document.getElementById("btn-menu-toggle").onclick = () => {
    document.getElementById("sidebar").classList.toggle("open");
  };

  document.getElementById("btn-theme-toggle").onclick = () => {
    const html = document.documentElement;
    html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
  };

  document.getElementById("btn-sim-tick").onclick = async () => {
    await api.simulateTick();
    toast("Market prices ticked (simulated)");
    await refreshTicker();
    await renderCurrentPage();
  };

  document.getElementById("chk-auto-tick").onchange = (e) => {
    if (e.target.checked) {
      state.autoTickTimer = setInterval(async () => {
        await api.simulateTick();
        await refreshTicker();
        if (state.page === "dashboard" || state.page === "portfolio" || state.page === "watchlist") {
          await renderCurrentPage();
        }
      }, 6000);
      toast("Live market simulation enabled (6s)");
    } else {
      clearInterval(state.autoTickTimer);
      state.autoTickTimer = null;
      toast("Live simulation paused");
    }
  };

  document.getElementById("btn-reset-demo").onclick = async () => {
    try {
      const res = await api.resetDemo();
      state.userId = 1;
      state.userName = "Rahul Sharma (Demo)";
      state.userRole = "USER";
      toast(res.message);
      await refreshTicker();
      await renderCurrentPage();
    } catch (e) {
      toast(e.message, "err");
    }
  };

  // Trade Modal bindings
  const closeTm = () => document.getElementById("trade-modal").classList.add("hidden");
  document.getElementById("tm-close").onclick = closeTm;
  document.getElementById("tm-cancel").onclick = closeTm;
  document.getElementById("tm-tab-buy").onclick = () => {
    state.tradeModal.mode = "BUY";
    syncTradeModalUI();
  };
  document.getElementById("tm-tab-sell").onclick = () => {
    state.tradeModal.mode = "SELL";
    syncTradeModalUI();
  };
  document.getElementById("tm-qty").oninput = syncTradeModalUI;

  document.getElementById("tm-form").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("tm-error");
    errEl.classList.add("hidden");
    const qty = parseInt(document.getElementById("tm-qty").value, 10);
    const { stock, mode } = state.tradeModal;
    try {
      const payload = { user_id: state.userId, stock_id: stock.id, quantity: qty };
      const res = mode === "BUY" ? await api.buyShares(payload) : await api.sellShares(payload);
      state.cashBalance = res.new_wallet_balance;
      updateUserChrome();
      closeTm();
      toast(res.message);
      await refreshTicker();
      await renderCurrentPage();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };

  // Auth / Switcher Modal bindings
  const authModal = document.getElementById("auth-modal");
  document.getElementById("btn-auth-modal").onclick = () => authModal.classList.remove("hidden");
  document.getElementById("am-close").onclick = () => authModal.classList.add("hidden");

  document.getElementById("btn-switch-demo").onclick = async () => {
    state.userId = 1;
    state.userName = "Rahul Sharma (Demo)";
    state.userRole = "USER";
    authModal.classList.add("hidden");
    toast("Switched to Demo Investor (Rahul Sharma)");
    await refreshTicker();
    await navigate("dashboard");
  };

  document.getElementById("btn-switch-admin").onclick = async () => {
    state.userId = 2;
    state.userName = "Dr. Ananya Verma (Admin)";
    state.userRole = "ADMIN";
    authModal.classList.add("hidden");
    toast("Switched to Admin Persona");
    await refreshTicker();
    await navigate("admin");
  };

  document.querySelectorAll(".auth-tab").forEach((t) => {
    t.onclick = () => {
      document.querySelectorAll(".auth-tab").forEach((x) => x.classList.remove("active"));
      t.classList.add("active");
      const isLogin = t.dataset.auth === "login";
      document.getElementById("auth-login-form").classList.toggle("hidden", !isLogin);
      document.getElementById("auth-register-form").classList.toggle("hidden", isLogin);
    };
  });

  document.getElementById("auth-login-form").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("login-error");
    errEl.classList.add("hidden");
    try {
      const res = await api.login(
        document.getElementById("login-email").value,
        document.getElementById("login-password").value
      );
      state.userId = res.user.id;
      state.userName = res.user.full_name;
      state.userRole = res.user.role;
      authModal.classList.add("hidden");
      toast(`Signed in as ${res.user.full_name}`);
      await refreshTicker();
      await navigate("dashboard");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };

  document.getElementById("auth-register-form").onsubmit = async (e) => {
    e.preventDefault();
    const errEl = document.getElementById("reg-error");
    errEl.classList.add("hidden");
    try {
      const res = await api.register({
        full_name: document.getElementById("reg-name").value,
        email: document.getElementById("reg-email").value,
        password: document.getElementById("reg-password").value,
        risk_profile: document.getElementById("reg-risk").value,
      });
      state.userId = res.user.id;
      state.userName = res.user.full_name;
      state.userRole = res.user.role;
      authModal.classList.add("hidden");
      toast(res.message);
      await refreshTicker();
      await navigate("dashboard");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.classList.remove("hidden");
    }
  };
}

// Bootstrap
(async function init() {
  setupModalsAndChrome();
  await refreshTicker();
  await renderCurrentPage();
})();
