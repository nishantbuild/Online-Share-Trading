/** OSTS REST API Client */
async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  getDashboard: (userId) => request(`/api/dashboard/${userId}`),
  getStocks: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.search) qs.set("search", params.search);
    if (params.sector) qs.set("sector", params.sector);
    if (params.sort_by) qs.set("sort_by", params.sort_by);
    return request(`/api/stocks?${qs.toString()}`);
  },
  getStockDetails: (stockId, userId) => request(`/api/stocks/${stockId}?user_id=${userId}`),
  getStockChart: (stockId, timeframe = "1M") => request(`/api/stocks/${stockId}/chart?timeframe=${timeframe}`),
  simulateTick: () => request("/api/market/tick", { method: "POST" }),
  buyShares: (payload) => request("/api/trades/buy", { method: "POST", body: JSON.stringify(payload) }),
  sellShares: (payload) => request("/api/trades/sell", { method: "POST", body: JSON.stringify(payload) }),
  getPortfolio: (userId) => request(`/api/portfolio/${userId}`),
  getWatchlist: (userId) => request(`/api/watchlist/${userId}`),
  addWatchlist: (userId, stockId) => request("/api/watchlist/add", { method: "POST", body: JSON.stringify({ user_id: userId, stock_id: stockId }) }),
  removeWatchlist: (userId, stockId) => request(`/api/watchlist/${userId}/${stockId}`, { method: "DELETE" }),
  getTransactions: (userId, txType = "", symbol = "") => {
    const qs = new URLSearchParams();
    if (txType) qs.set("tx_type", txType);
    if (symbol) qs.set("symbol", symbol);
    return request(`/api/transactions/${userId}?${qs.toString()}`);
  },
  getUserProfile: (userId) => request(`/api/users/${userId}`),
  updateUserProfile: (userId, payload) => request(`/api/users/${userId}`, { method: "PUT", body: JSON.stringify(payload) }),
  resetDemo: () => request("/api/demo/reset", { method: "POST" }),
  login: (email, password) => request("/api/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (payload) => request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  getAdminOverview: () => request("/api/admin/overview?admin_user_id=2", { headers: { "x-role": "ADMIN" } }),
  adminCreateStock: (payload) => request("/api/admin/stocks", { method: "POST", headers: { "x-role": "ADMIN" }, body: JSON.stringify(payload) }),
  adminUpdateStock: (stockId, payload) => request(`/api/admin/stocks/${stockId}`, { method: "PUT", headers: { "x-role": "ADMIN" }, body: JSON.stringify(payload) }),
};
