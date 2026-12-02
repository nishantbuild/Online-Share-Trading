/** Interactive SVG Charts: Stock Area/Candlestick Chart & Portfolio Allocation Donut */

export function renderPriceChart(container, series, mode = "area", formatINR) {
  if (!series || series.length === 0) {
    container.innerHTML = `<div class="empty-state">No price history available.</div>`;
    return;
  }

  const W = 780;
  const H = 300;
  const pad = { top: 20, right: 64, bottom: 32, left: 16 };
  const plotW = W - pad.left - pad.right;
  const plotH = H - pad.top - pad.bottom;

  const lows = series.map((d) => Number(d.low_price));
  const highs = series.map((d) => Number(d.high_price));
  const closes = series.map((d) => Number(d.close_price));
  const minP = Math.min(...lows, ...closes) * 0.996;
  const maxP = Math.max(...highs, ...closes) * 1.004;
  const span = Math.max(0.01, maxP - minP);

  const xAt = (i) => pad.left + (series.length === 1 ? plotW / 2 : (i / (series.length - 1)) * plotW);
  const yAt = (p) => pad.top + ((maxP - p) / span) * plotH;

  const isUp = closes[closes.length - 1] >= closes[0];
  const strokeCol = isUp ? "#059669" : "#dc2626";
  const fillCol = isUp ? "rgba(5, 150, 105, 0.16)" : "rgba(220, 38, 38, 0.16)";

  // Grid lines & right axis labels
  let gridSvg = "";
  for (let g = 0; g <= 4; g++) {
    const val = maxP - (span * g) / 4;
    const y = pad.top + (plotH * g) / 4;
    gridSvg += `<line x1="${pad.left}" y1="${y}" x2="${W - pad.right}" y2="${y}" stroke="var(--border)" stroke-dasharray="3,3"/>`;
    gridSvg += `<text x="${W - pad.right + 6}" y="${y + 4}" font-size="11" fill="var(--muted)">${val.toFixed(1)}</text>`;
  }

  // X labels
  let xLabelsSvg = "";
  const labelSteps = Math.min(5, series.length);
  for (let s = 0; s < labelSteps; s++) {
    const idx = Math.round((s / Math.max(1, labelSteps - 1)) * (series.length - 1));
    xLabelsSvg += `<text x="${xAt(idx)}" y="${H - 8}" text-anchor="middle" font-size="10.5" fill="var(--muted)">${series[idx].timestamp}</text>`;
  }

  let bodySvg = "";
  if (mode === "candle") {
    const barW = Math.max(4, Math.min(14, plotW / series.length * 0.58));
    bodySvg = series
      .map((d, i) => {
        const cx = xAt(i);
        const bull = d.close_price >= d.open_price;
        const col = bull ? "#059669" : "#dc2626";
        const yHigh = yAt(d.high_price);
        const yLow = yAt(d.low_price);
        const yTop = yAt(Math.max(d.open_price, d.close_price));
        const yBot = yAt(Math.min(d.open_price, d.close_price));
        const bh = Math.max(2, yBot - yTop);
        return `
          <line x1="${cx}" y1="${yHigh}" x2="${cx}" y2="${yLow}" stroke="${col}" stroke-width="1.5"/>
          <rect x="${cx - barW / 2}" y="${yTop}" width="${barW}" height="${bh}" fill="${col}" rx="1"/>
        `;
      })
      .join("");
  } else {
    const pts = series.map((d, i) => `${xAt(i).toFixed(1)},${yAt(d.close_price).toFixed(1)}`);
    const areaPts = `${xAt(0).toFixed(1)},${pad.top + plotH} ${pts.join(" ")} ${xAt(series.length - 1).toFixed(1)},${pad.top + plotH}`;
    bodySvg = `
      <polygon points="${areaPts}" fill="${fillCol}"/>
      <polyline points="${pts.join(" ")}" fill="none" stroke="${strokeCol}" stroke-width="2.4" stroke-linejoin="round"/>
    `;
  }

  // Interactive hover targets
  const colW = plotW / Math.max(1, series.length);
  const hitRects = series
    .map((d, i) => {
      const cx = xAt(i);
      return `<rect class="chart-hit" data-idx="${i}" x="${cx - colW / 2}" y="${pad.top}" width="${colW}" height="${plotH}" fill="transparent"/>`;
    })
    .join("");

  container.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" width="100%" style="display:block;overflow:visible;">
      ${gridSvg}
      ${xLabelsSvg}
      ${bodySvg}
      <line id="ch-cross-x" x1="0" y1="${pad.top}" x2="0" y2="${pad.top + plotH}" stroke="var(--muted)" stroke-dasharray="3,3" style="display:none;"/>
      <circle id="ch-dot" cx="0" cy="0" r="4.5" fill="${strokeCol}" stroke="#fff" stroke-width="2" style="display:none;"/>
      ${hitRects}
    </svg>
    <div class="chart-tooltip hidden" id="ch-tip"></div>
  `;

  const tip = container.querySelector("#ch-tip");
  const crossX = container.querySelector("#ch-cross-x");
  const dot = container.querySelector("#ch-dot");

  container.querySelectorAll(".chart-hit").forEach((rect) => {
    rect.addEventListener("mouseenter", () => {
      const idx = Number(rect.dataset.idx);
      const d = series[idx];
      const cx = xAt(idx);
      const cy = yAt(d.close_price);
      crossX.setAttribute("x1", cx);
      crossX.setAttribute("x2", cx);
      crossX.style.display = "block";
      dot.setAttribute("cx", cx);
      dot.setAttribute("cy", cy);
      dot.style.display = "block";
      tip.innerHTML = `
        <div><strong>${d.timestamp}</strong></div>
        <div>O: ${formatINR(d.open_price)} | H: ${formatINR(d.high_price)}</div>
        <div>L: ${formatINR(d.low_price)} | C: <strong>${formatINR(d.close_price)}</strong></div>
        <div>Vol: ${Number(d.volume).toLocaleString("en-IN")}</div>
      `;
      tip.classList.remove("hidden");
      const leftPct = Math.min(72, Math.max(4, (cx / W) * 100));
      tip.style.left = `${leftPct}%`;
      tip.style.top = "8px";
    });
  });

  container.addEventListener("mouseleave", () => {
    crossX.style.display = "none";
    dot.style.display = "none";
    tip.classList.add("hidden");
  });
}

const PALETTE = ["#0f766e", "#2563eb", "#d97706", "#7c3aed", "#059669", "#dc2626", "#0891b2"];

export function renderDonutChart(container, allocation, formatINR) {
  if (!allocation || allocation.length === 0) {
    container.innerHTML = `<div class="empty-state">Buy shares to view sector allocation analytics.</div>`;
    return;
  }
  const total = allocation.reduce((acc, a) => acc + a.value, 0);
  const cx = 90, cy = 90, r = 68, circ = 2 * Math.PI * r;
  let offset = 0;

  const circles = allocation
    .map((item, idx) => {
      const frac = total > 0 ? item.value / total : 0;
      const dash = frac * circ;
      const col = PALETTE[idx % PALETTE.length];
      const el = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="transparent" stroke="${col}" stroke-width="22"
        stroke-dasharray="${dash.toFixed(2)} ${circ.toFixed(2)}" stroke-dashoffset="${(-offset).toFixed(2)}"
        transform="rotate(-90 ${cx} ${cy})"/>`;
      offset += dash;
      return el;
    })
    .join("");

  const legend = allocation
    .map((item, idx) => {
      const col = PALETTE[idx % PALETTE.length];
      return `
        <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.84rem;padding:4px 0;">
          <span style="display:flex;align-items:center;gap:8px;">
            <span style="width:10px;height:10px;border-radius:3px;background:${col};display:inline-block;"></span>
            <span>${item.sector}</span>
          </span>
          <span class="tabular"><strong>${item.percentage.toFixed(1)}%</strong> (${formatINR(item.value)})</span>
        </div>
      `;
    })
    .join("");

  container.innerHTML = `
    <div style="display:flex;align-items:center;gap:20px;flex-wrap:wrap;">
      <svg width="180" height="180" viewBox="0 0 180 180" style="flex-shrink:0;">
        ${circles}
        <text x="90" y="86" text-anchor="middle" font-size="11" fill="var(--muted)">Portfolio</text>
        <text x="90" y="104" text-anchor="middle" font-size="13" font-weight="bold" fill="var(--text)">${formatINR(total)}</text>
      </svg>
      <div style="flex:1;min-width:190px;">${legend}</div>
    </div>
  `;
}
