(() => {
  const LEGACY_STORAGE_KEY = "market_dashboard_slots_v1";
  const GROUPS_STORAGE_KEY = "market_dashboard_groups_v2";
  const ACTIVE_GROUP_KEY = "market_dashboard_active_group_v2";
  const VIEW_MODE_KEY = "market_dashboard_view_mode_v2";
  const COLOR_MODE_KEY = "market_dashboard_color_mode_v1";

  const MACRO_POLL_INTERVAL_MS = 5000;
  const STOCK_POLL_INTERVAL_MS = 1000;
  const MACRO_SYMBOLS = ["^TWII", "^TWOII", "TXF=F", "NQ=F", "BTC-USD", "GC=F", "BZ=F", "TWD=X"];
  const ASIA_SYMBOLS = ["^HSI", "000001.SS", "^KS11", "^N225", "^VNINDEX"];
  const US_SYMBOLS = ["^DJI", "^IXIC", "^SOX"];
  const ASIA_OPEN_KEY = "market_dashboard_asia_open_v1";
  const US_OPEN_KEY = "market_dashboard_us_open_v1";
  const GROUP_COUNT = 5;
  const MAX_PER_GROUP = 100;

  const DEFAULT_GROUP_1_SLOTS = [
    { id: "slot-1", symbol: "2330.TW" },
    { id: "slot-2", symbol: "2317.TW" },
    { id: "slot-3", symbol: "2454.TW" },
    { id: "slot-4", symbol: "0050.TW" },
  ];

  const QUICK_PICKS = [
    { symbol: "2330.TW", label: "2330 台積電" },
    { symbol: "2317.TW", label: "2317 鴻海" },
    { symbol: "2454.TW", label: "2454 聯發科" },
    { symbol: "2382.TW", label: "2382 廣達" },
    { symbol: "2308.TW", label: "2308 台達電" },
    { symbol: "0050.TW", label: "0050 元大台灣50" },
    { symbol: "0056.TW", label: "0056 元大高股息" },
    { symbol: "00878.TW", label: "00878 國泰永續高股息" },
    { symbol: "2603.TW", label: "2603 長榮" },
    { symbol: "2605.TW", label: "2605 新興" },
    { symbol: "2881.TW", label: "2881 富邦金" },
  ];

  const FALLBACK_CATALOG = [
    { code: "2330", symbol: "2330.TW", name: "台積電", market: "上市", sector: "半導體" },
    { code: "2317", symbol: "2317.TW", name: "鴻海", market: "上市", sector: "電子代工" },
    { code: "2454", symbol: "2454.TW", name: "聯發科", market: "上市", sector: "半導體" },
    { code: "2308", symbol: "2308.TW", name: "台達電", market: "上市", sector: "電子零組件" },
    { code: "2382", symbol: "2382.TW", name: "廣達", market: "上市", sector: "AI伺服器" },
    { code: "0050", symbol: "0050.TW", name: "元大台灣50", market: "ETF", sector: "市值型" },
    { code: "0056", symbol: "0056.TW", name: "元大高股息", market: "ETF", sector: "高股息" },
    { code: "00878", symbol: "00878.TW", name: "國泰永續高股息", market: "ETF", sector: "高股息" },
    { code: "2603", symbol: "2603.TW", name: "長榮", market: "上市", sector: "航運" },
    { code: "2605", symbol: "2605.TW", name: "新興", market: "上市", sector: "航運" },
    { code: "2881", symbol: "2881.TW", name: "富邦金", market: "上市", sector: "金融" },
  ];

  // State
  let catalog = [...FALLBACK_CATALOG];
  let groups = loadGroups();
  let activeGroupIndex = loadActiveGroupIndex();
  let isVolumeRankMode = false;
  let isVolumeCollapsed = false;
  let isInstMode = false;
  let isInstCollapsed = false;
  let isMomentumMode = false;
  let isMomentumCollapsed = false;
  let momentumData = null;
  let isFetchingMomentum = false;
  let momentumSortBy = "avg3"; // "avg3" | "growth"
  let isAsiaOpen = localStorage.getItem(ASIA_OPEN_KEY) === "1";
  let isUsOpen = localStorage.getItem(US_OPEN_KEY) === "1";
  let institutionalData = null;
  let isFetchingInst = false;
  let topVolumeItems = [];
  let isFetchingTopVolume = false;
  let volumePollTimer = null;
  let viewMode = loadViewMode(); // "card" | "list"
  let quotesMap = {};
  let intradayMap = {};
  let prevPriceMap = {};
  let isAutoRefresh = true;
  let isSimMode = false;
  let isFetchingMacro = false;
  let isFetchingUs = false;
  let isFetchingStocks = false;
  let lastMacroTime = "--:--:--";
  let lastStockTime = "--:--:--";
  let tickCount = 0;
  let macroPollTimer = null;
  let usPollTimer = null;
  let stockPollTimer = null;
  let intradayPollTimer = null;
  let activeOrderbookSymbol = null;
  let activeModalTab = "orderbook"; // "orderbook" | "chips" | "eps" | "revenue"
  let orderbookTimer = null;
  let isFetchingOrderbook = false;
  let lastOrderbookData = null;
  let prevObBidVolByPrice = {};
  let prevObAskVolByPrice = {};
  let lastObBidDeltaByPrice = {};
  let lastObAskDeltaByPrice = {};
  let fundamentalsCache = {};
  let technicalCache = {};
  let inFlightTechKey = null;
  let activeTechPeriod = "D"; // "D" | "W" | "M"
  let isIndicatorModal = false;
  let stockChipsCache = {};
  let inFlightChipsSymbol = null;
  let draggedSlotId = null;
  let justDragged = false;

  // DOM refs
  const clockDisplay = document.getElementById("clockDisplay");
  const liveStatusPill = document.getElementById("liveStatusPill");
  const liveLabel = document.getElementById("liveLabel");
  const lastSyncText = document.getElementById("lastSyncText");
  const tickCounter = document.getElementById("tickCounter");
  const noticeBanner = document.getElementById("noticeBanner");
  const noticeText = document.getElementById("noticeText");
  const stockCountBadge = document.getElementById("stockCountBadge");
  const groupTabsBar = document.getElementById("groupTabsBar");
  const stocksGrid = document.getElementById("stocksGrid");
  const quickChipsEl = document.getElementById("quickChips");
  const searchInput = document.getElementById("stockSearchInput");
  const searchDropdown = document.getElementById("searchDropdown");
  const addStockBtn = document.getElementById("addStockBtn");
  const addBlankSlotBtn = document.getElementById("addBlankSlotBtn");
  const toggleViewBtn = document.getElementById("toggleViewBtn");
  const resetStocksBtn = document.getElementById("resetStocksBtn");
  const toggleAutoBtn = document.getElementById("toggleAutoBtn");
  const autoBtnIcon = document.getElementById("autoBtnIcon");
  const autoBtnText = document.getElementById("autoBtnText");
  const toggleColorBtn = document.getElementById("toggleColorBtn");
  const colorModeText = document.getElementById("colorModeText");
  const toggleSimBtn = document.getElementById("toggleSimBtn");
  const simBtnText = document.getElementById("simBtnText");
  const toggleAsiaBtn = document.getElementById("toggleAsiaBtn");
  const asiaToggleArrow = document.getElementById("asiaToggleArrow");
  const asiaSection = document.getElementById("asiaSection");
  const toggleUsBtn = document.getElementById("toggleUsBtn");
  const usToggleArrow = document.getElementById("usToggleArrow");
  const usSection = document.getElementById("usSection");

  // 五檔彈窗 DOM refs
  const orderbookModal = document.getElementById("orderbookModal");
  const obCloseBtn = document.getElementById("obCloseBtn");
  const obCode = document.getElementById("obCode");
  const obTitle = document.getElementById("obTitle");
  const obMarket = document.getElementById("obMarket");
  const obPrice = document.getElementById("obPrice");
  const obChange = document.getElementById("obChange");
  const obLimitUp = document.getElementById("obLimitUp");
  const obLimitDown = document.getElementById("obLimitDown");
  const obOpen = document.getElementById("obOpen");
  const obHigh = document.getElementById("obHigh");
  const obLow = document.getElementById("obLow");
  const obPrev = document.getElementById("obPrev");
  const obAvg = document.getElementById("obAvg");
  const obVol = document.getElementById("obVol");
  const obSingleVol = document.getElementById("obSingleVol");
  const obRows = document.getElementById("obRows");
  const obTotalBid = document.getElementById("obTotalBid");
  const obTotalAsk = document.getElementById("obTotalAsk");
  const obRatioBid = document.getElementById("obRatioBid");
  const obRatioAsk = document.getElementById("obRatioAsk");
  const obStatusText = document.getElementById("obStatusText");
  const obUpdatedAt = document.getElementById("obUpdatedAt");
  const obTabs = document.getElementById("obTabs");
  const obPanelOrderbook = document.getElementById("obPanelOrderbook");
  const obPanelTech = document.getElementById("obPanelTech");
  const obPanelChips = document.getElementById("obPanelChips");
  const obPanelEps = document.getElementById("obPanelEps");
  const obPanelRevenue = document.getElementById("obPanelRevenue");

  function uid() {
    return "slot-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 6);
  }

  function buildDefaultGroups(initialGroup1Slots) {
    const names = ["群組 1", "群組 2", "群組 3", "群組 4", "群組 5"];
    return names.map((name, idx) => ({
      id: `group-${idx + 1}`,
      name,
      slots: idx === 0 ? initialGroup1Slots : [],
    }));
  }

  function loadGroups() {
    try {
      const raw = localStorage.getItem(GROUPS_STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed) && parsed.length === GROUP_COUNT) {
          return parsed.map((g, idx) => ({
            id: g.id || `group-${idx + 1}`,
            name: g.name || `群組 ${idx + 1}`,
            slots: Array.isArray(g.slots) ? g.slots.slice(0, MAX_PER_GROUP) : [],
          }));
        }
      }
      // 遷移舊版單一群組資料至群組 1
      const legacy = localStorage.getItem(LEGACY_STORAGE_KEY);
      if (legacy) {
        const parsedLegacy = JSON.parse(legacy);
        if (Array.isArray(parsedLegacy) && parsedLegacy.length > 0) {
          return buildDefaultGroups(parsedLegacy.slice(0, MAX_PER_GROUP));
        }
      }
    } catch (_) {
      // ignore storage errors
    }
    return buildDefaultGroups(DEFAULT_GROUP_1_SLOTS.map((s) => ({ ...s })));
  }

  function saveGroups() {
    try {
      localStorage.setItem(GROUPS_STORAGE_KEY, JSON.stringify(groups));
    } catch (_) {}
  }

  function loadActiveGroupIndex() {
    try {
      const idx = parseInt(localStorage.getItem(ACTIVE_GROUP_KEY) || "0", 10);
      if (!Number.isNaN(idx) && idx >= 0 && idx < GROUP_COUNT) return idx;
    } catch (_) {}
    return 0;
  }

  function saveActiveGroupIndex() {
    try {
      localStorage.setItem(ACTIVE_GROUP_KEY, String(activeGroupIndex));
    } catch (_) {}
  }

  function loadViewMode() {
    try {
      const v = localStorage.getItem(VIEW_MODE_KEY);
      if (v === "list" || v === "card") return v;
    } catch (_) {}
    return "card";
  }

  function saveViewMode() {
    try {
      localStorage.setItem(VIEW_MODE_KEY, viewMode);
    } catch (_) {}
  }

  function getActiveGroup() {
    return groups[activeGroupIndex] || groups[0];
  }

  function getActiveSlots() {
    return getActiveGroup().slots;
  }

  function normZh(str) {
    return String(str || "").trim().replace(/臺/g, "台").toUpperCase();
  }

  function normalizeInputSymbol(raw) {
    const trimmed = (raw || "").trim();
    if (!trimmed) return "";
    const text = normZh(trimmed);
    const exact = catalog.find(
      (c) =>
        normZh(c.symbol) === text ||
        normZh(c.code) === text ||
        normZh(c.name) === text
    );
    if (exact) return exact.symbol;
    if (text.endsWith(".TW") || text.endsWith(".TWO")) return text;
    if (/^[0-9][0-9A-Z]{2,6}$/.test(text)) return `${text}.TW`;
    // 支援中文簡稱／前綴模糊比對（例如輸入「台積」、「台企銀」、「台灣高鐵」）
    const prefix = catalog.find((c) => normZh(c.name).startsWith(text));
    if (prefix) return prefix.symbol;
    const partial = catalog.find((c) => normZh(c.name).includes(text));
    if (partial) return partial.symbol;
    return "";
  }

  function formatTime(date = new Date()) {
    return date.toLocaleTimeString("zh-TW", {
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  function formatTradeTime(tsSec) {
    if (!tsSec || Number.isNaN(Number(tsSec))) return "";
    const d = new Date(Number(tsSec) * 1000);
    return d.toLocaleTimeString("zh-TW", {
      timeZone: "Asia/Taipei",
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  }

  function formatNum(val, decimals = 2) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "--";
    return Number(val).toLocaleString("en-US", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  function formatVolume(vol) {
    if (vol === null || vol === undefined || Number.isNaN(Number(vol))) return "--";
    const n = Number(vol);
    const lots = Math.round(n / 1000);
    return `${lots.toLocaleString("en-US")} 張`;
  }

  function getDecimals(symbol) {
    if (symbol === "TWD=X") return 3;
    if (symbol === "TXF=F") return 0;
    return 2;
  }

  function marketStateLabel(state) {
    const map = {
      REGULAR: "盤中交易",
      TRIAL: "盤前試搓",
      PRE: "盤前",
      POST: "盤後",
      CLOSED: "已收盤",
      PREPRE: "未開盤",
      POSTPOST: "盤後休市",
    };
    return map[state] || (state ? state : "最新報價");
  }

  function normalizePoints(rawPoints) {
    if (!Array.isArray(rawPoints)) return [];
    return rawPoints
      .map((p) => {
        if (typeof p === "number") return { t: "", v: p };
        if (p && typeof p === "object" && p.v !== undefined && p.v !== null) {
          return { t: p.t || "", v: Number(p.v) };
        }
        return null;
      })
      .filter((p) => p && !Number.isNaN(p.v));
  }

  function buildIntradayChartSVG(rawPoints, trend, prevClose, opts = {}) {
    const pts = normalizePoints(rawPoints);
    if (pts.length < 2) {
      return "";
    }
    const points = pts.map((p) => p.v);
    const w = opts.width || 340;
    const h = opts.height || 80;
    const compact = !!opts.compact;
    const padX = compact ? 2 : 4;
    const padY = compact ? 4 : 8;

    const allVals = [...points];
    if (prevClose !== null && prevClose !== undefined && !Number.isNaN(Number(prevClose))) {
      allVals.push(Number(prevClose));
    }
    const min = Math.min(...allVals);
    const max = Math.max(...allVals);
    const range = max - min || (Math.abs(max) * 0.01 || 1);

    const toY = (val) => h - padY - ((val - min) / range) * (h - padY * 2);

    const coords = points.map((p, idx) => {
      const x = padX + (idx / (points.length - 1)) * (w - padX * 2);
      const y = toY(p);
      return [x, y];
    });

    // 使用精準折線路徑，確保每個時間點座標與滑鼠十字準線 100% 重合
    let linePath = `M ${coords[0][0].toFixed(2)},${coords[0][1].toFixed(2)}`;
    for (let i = 1; i < coords.length; i++) {
      const curr = coords[i];
      linePath += ` L ${curr[0].toFixed(2)},${curr[1].toFixed(2)}`;
    }
    const last = coords[coords.length - 1];

    const areaPath =
      `${linePath} L ${last[0].toFixed(1)},${h} L ${coords[0][0].toFixed(1)},${h} Z`;

    const colorVar = trend > 0 ? "var(--up)" : trend < 0 ? "var(--down)" : "var(--flat)";
    const gradId = "g" + Math.random().toString(36).slice(2, 8);

    // 昨收平盤參考虛線
    let refLineSvg = "";
    if (prevClose !== null && prevClose !== undefined && !Number.isNaN(Number(prevClose))) {
      const refY = toY(Number(prevClose));
      refLineSvg = `
        <line x1="${padX}" y1="${refY.toFixed(1)}" x2="${w - padX}" y2="${refY.toFixed(1)}"
              stroke="rgba(148,163,184,0.38)" stroke-width="1" stroke-dasharray="3 3" />
      `;
    }

    // 即時端點光暈圓點
    const endDotSvg = compact
      ? ""
      : `
        <circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="4.5" fill="${colorVar}" fill-opacity="0.25" />
        <circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="2.4" fill="${colorVar}" />
      `;

    return `
      <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"
           data-w="${w}" data-h="${h}" data-padx="${padX}" data-pady="${padY}" data-min="${min}" data-range="${range}">
        <defs>
          <linearGradient id="${gradId}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="${colorVar}" stop-opacity="0.32" />
            <stop offset="100%" stop-color="${colorVar}" stop-opacity="0.01" />
          </linearGradient>
        </defs>
        ${refLineSvg}
        <path d="${areaPath}" fill="url(#${gradId})" />
        <path d="${linePath}" fill="none" stroke="${colorVar}" stroke-width="${compact ? 1.5 : 2}" stroke-linecap="round" stroke-linejoin="round" />
        ${endDotSvg}
      </svg>
    `;
  }

  function getCurvePoints(symbol, quote) {
    const base = normalizePoints(intradayMap[symbol]);
    if (base.length >= 2) {
      if (quote && quote.price !== undefined && base[base.length - 1].v !== quote.price) {
        const nowHHMM = formatTime().slice(0, 5);
        return [...base.slice(-63), { t: nowHHMM, v: Number(quote.price) }];
      }
      return base;
    }
    return normalizePoints((quote && quote.sparkline) || []);
  }

  // 全域單一浮動線圖 Tooltip + 滑鼠十字準線互動
  let chartTooltipEl = null;
  function ensureChartTooltip() {
    if (!chartTooltipEl) {
      chartTooltipEl = document.createElement("div");
      chartTooltipEl.className = "chart-tooltip mono hidden";
      document.body.appendChild(chartTooltipEl);
    }
    return chartTooltipEl;
  }

  function clearChartHover(box) {
    if (box) {
      box.querySelectorAll(".chart-hover-line, .chart-hover-dot").forEach((el) => el.remove());
    }
    if (chartTooltipEl) chartTooltipEl.classList.add("hidden");
  }

  function bindChartHoverDelegation() {
    document.addEventListener("mousemove", (e) => {
      const box = e.target.closest(".intraday-chart-box, .stock-chart-box");
      if (!box) {
        if (chartTooltipEl && !chartTooltipEl.classList.contains("hidden")) {
          document.querySelectorAll(".chart-hover-line, .chart-hover-dot").forEach((el) => el.remove());
          chartTooltipEl.classList.add("hidden");
        }
        return;
      }

      const card = box.closest("[data-symbol]");
      const sym = card ? card.dataset.symbol : "";
      if (!sym) return;

      const quote = quotesMap[sym];
      const pts = getCurvePoints(sym, quote);
      if (pts.length < 2) return;

      const svgEl = box.querySelector("svg");
      if (!svgEl) return;
      const boxRect = box.getBoundingClientRect();
      const svgRect = svgEl.getBoundingClientRect();
      if (svgRect.width <= 0 || svgRect.height <= 0) return;

      const w = Number(svgEl.dataset.w) || 340;
      const h = Number(svgEl.dataset.h) || 80;
      const padX = Number(svgEl.dataset.padx) || 4;
      const padY = Number(svgEl.dataset.pady) || 8;
      const usableW = Math.max(1, w - padX * 2);

      // 依 SVG 實際繪圖區域反推精確點位索引
      const svgX = ((e.clientX - svgRect.left) / svgRect.width) * w;
      const ratio = Math.max(0, Math.min(1, (svgX - padX) / usableW));
      const idx = Math.max(0, Math.min(pts.length - 1, Math.round(ratio * (pts.length - 1))));
      const pt = pts[idx];

      // 使用與 buildIntradayChartSVG 完全一致的 min / range / padY 座標公式
      const prevClose = quote && quote.previousClose !== undefined ? Number(quote.previousClose) : null;
      let min = Number(svgEl.dataset.min);
      let range = Number(svgEl.dataset.range);
      if (Number.isNaN(min) || Number.isNaN(range) || range <= 0) {
        const allVals = pts.map((p) => p.v);
        if (prevClose !== null && !Number.isNaN(prevClose)) allVals.push(prevClose);
        min = Math.min(...allVals);
        const max = Math.max(...allVals);
        range = max - min || (Math.abs(max) * 0.01 || 1);
      }

      const cxSvg = padX + (idx / (pts.length - 1)) * usableW;
      const cySvg = h - padY - ((pt.v - min) / range) * (h - padY * 2);
      const offsetX = svgRect.left - boxRect.left - box.clientLeft;
      const offsetY = svgRect.top - boxRect.top - box.clientTop;
      const dotLeftPx = offsetX + (cxSvg / w) * svgRect.width;
      const dotTopPx = offsetY + (cySvg / h) * svgRect.height;

      let line = box.querySelector(".chart-hover-line");
      if (!line) {
        line = document.createElement("div");
        line.className = "chart-hover-line";
        box.appendChild(line);
      }
      line.style.left = `${dotLeftPx.toFixed(1)}px`;

      let dot = box.querySelector(".chart-hover-dot");
      if (!dot) {
        dot = document.createElement("div");
        dot.className = "chart-hover-dot";
        box.appendChild(dot);
      }
      dot.style.left = `${dotLeftPx.toFixed(1)}px`;
      dot.style.top = `${dotTopPx.toFixed(1)}px`;

      const decimals = getDecimals(sym);
      let pctHtml = "";
      if (prevClose && prevClose > 0) {
        const diffPct = ((pt.v - prevClose) / prevClose) * 100;
        const cls = diffPct > 0 ? "is-up" : diffPct < 0 ? "is-down" : "";
        const sign = diffPct > 0 ? "+" : "";
        pctHtml = ` <span class="${cls}">(${sign}${diffPct.toFixed(2)}%)</span>`;
      }
      const timeTxt = pt.t ? `<span class="chart-tooltip-time">${pt.t}</span>` : "";
      const tip = ensureChartTooltip();
      tip.innerHTML = `${timeTxt}<span class="chart-tooltip-val">${formatNum(pt.v, decimals)}</span>${pctHtml}`;
      tip.classList.remove("hidden");

      const tipW = tip.offsetWidth || 140;
      const tipH = tip.offsetHeight || 28;
      const left = Math.min(window.innerWidth - tipW - 10, Math.max(10, e.clientX + 12));
      const top = Math.max(10, e.clientY - tipH - 12);
      tip.style.left = `${left}px`;
      tip.style.top = `${top}px`;
    });

    document.addEventListener("mouseout", (e) => {
      const box = e.target.closest(".intraday-chart-box, .stock-chart-box");
      if (box && (!e.relatedTarget || !box.contains(e.relatedTarget))) {
        clearChartHover(box);
      }
    });
  }

  function triggerFlash(el, newPrice, oldPrice) {
    if (!el || oldPrice === undefined || newPrice === oldPrice) return;
    el.classList.remove("flash-up", "flash-down");
    void el.offsetWidth;
    el.classList.add(newPrice > oldPrice ? "flash-up" : "flash-down");
  }

  function showNotice(msg) {
    if (!msg) {
      noticeBanner.classList.add("hidden");
      noticeText.textContent = "";
      return;
    }
    noticeText.textContent = msg;
    noticeBanner.classList.remove("hidden");
  }

  // 更新上方六大關鍵指標卡片
  function updateMacroCard(symbol, quote) {
    const card = document.getElementById(`card-${symbol}`);
    if (!card || !quote || !quote.ok) return;

    const decimals = getDecimals(symbol);
    const priceEl = document.getElementById(`price-${symbol}`);
    const changeEl = document.getElementById(`change-${symbol}`);
    const openEl = document.getElementById(`open-${symbol}`);
    const highEl = document.getElementById(`high-${symbol}`);
    const lowEl = document.getElementById(`low-${symbol}`);
    const prevEl = document.getElementById(`prev-${symbol}`);
    const sparkEl = document.getElementById(`spark-${symbol}`);

    const prevRendered = prevPriceMap[symbol];
    triggerFlash(card, quote.price, prevRendered);
    prevPriceMap[symbol] = quote.price;

    const trend = quote.change > 0 ? 1 : quote.change < 0 ? -1 : 0;
    const sign = quote.change > 0 ? "+" : "";
    const arrow = quote.change > 0 ? "▲" : quote.change < 0 ? "▼" : "—";

    if (priceEl) {
      priceEl.textContent = formatNum(quote.price, decimals);
      priceEl.classList.remove("is-up", "is-down");
      if (trend > 0) priceEl.classList.add("is-up");
      else if (trend < 0) priceEl.classList.add("is-down");
    }

    if (changeEl) {
      changeEl.textContent = `${arrow} ${sign}${formatNum(quote.change, decimals)} (${sign}${formatNum(quote.changePercent, 2)}%)`;
      changeEl.classList.remove("is-up", "is-down");
      if (trend > 0) changeEl.classList.add("is-up");
      else if (trend < 0) changeEl.classList.add("is-down");
    }

    if (openEl) openEl.textContent = formatNum(quote.open, decimals);
    if (highEl) highEl.textContent = formatNum(quote.high, decimals);
    if (lowEl) lowEl.textContent = formatNum(quote.low, decimals);
    if (prevEl) prevEl.textContent = formatNum(quote.previousClose, decimals);

    if (sparkEl) {
      const pts = getCurvePoints(symbol, quote);
      const isCompact = sparkEl.dataset.compact === "1";
      sparkEl.innerHTML = buildIntradayChartSVG(
        pts,
        trend,
        quote.previousClose,
        isCompact ? { width: 58, height: 28, compact: true } : { width: 340, height: 80 }
      );
    }

    if (symbol === "TXF=F" && quote.sessionTag) {
      const tagEl = card.querySelector(".tag-txf");
      if (tagEl) tagEl.textContent = quote.sessionTag;
    }

    if (symbol === "^TWII" || symbol === "^TWOII") {
      const turnEl = document.getElementById(`turnover-${symbol}`);
      if (turnEl && quote.turnoverBillion !== null && quote.turnoverBillion !== undefined) {
        turnEl.textContent = `${formatNum(quote.turnoverBillion, 2)}億`;
      }
    }

    if (
      symbol === "BZ=F" ||
      symbol === "^TWII" ||
      symbol === "^TWOII" ||
      symbol === "NQ=F" ||
      symbol === "GC=F" ||
      symbol === "BTC-USD" ||
      ASIA_SYMBOLS.includes(symbol) ||
      US_SYMBOLS.includes(symbol)
    ) {
      const stateEl = document.getElementById(`state-${symbol}`);
      if (stateEl) {
        const isLiveState = isSimMode || symbol === "BTC-USD" || quote.marketState === "REGULAR";
        stateEl.textContent = isSimMode
          ? "模擬即時"
          : (symbol === "BTC-USD" ? "24H 即時" : marketStateLabel(quote.marketState));
        stateEl.classList.toggle("is-live", isLiveState);
        stateEl.classList.toggle("is-closed", !isLiveState);
      }
    } else if (symbol === "TWD=X") {
      const invEl = document.getElementById("fxInverse");
      if (invEl && quote.price > 0) {
        invEl.textContent = `1 TWD ≈ ${(1 / quote.price).toFixed(4)} USD`;
      }
    }
  }

  // 渲染 5 個群組頁籤
  function renderGroupTabs() {
    groupTabsBar.innerHTML = "";
    groups.forEach((group, idx) => {
      const isActive = !isVolumeRankMode && !isInstMode && !isMomentumMode && idx === activeGroupIndex;
      const tab = document.createElement("div");
      tab.className = "group-tab" + (isActive ? " active" : "");
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-selected", String(isActive));

      const nameSpan = document.createElement("span");
      nameSpan.textContent = group.name;

      const countSpan = document.createElement("span");
      countSpan.className = "group-count mono";
      countSpan.textContent = `${group.slots.length}/${MAX_PER_GROUP}`;

      tab.appendChild(nameSpan);
      tab.appendChild(countSpan);

      if (isActive) {
        const renameBtn = document.createElement("button");
        renameBtn.type = "button";
        renameBtn.className = "group-rename-btn";
        renameBtn.title = "重新命名此群組";
        renameBtn.textContent = "✎";
        renameBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          const nextName = window.prompt("請輸入新的群組名稱：", group.name);
          if (nextName && nextName.trim()) {
            group.name = nextName.trim().slice(0, 16);
            saveGroups();
            renderGroupTabs();
          }
        });
        tab.appendChild(renameBtn);
      }

      tab.addEventListener("click", () => {
        if (!isVolumeRankMode && !isInstMode && !isMomentumMode && idx === activeGroupIndex) return;
        isVolumeRankMode = false;
        isInstMode = false;
        isMomentumMode = false;
        activeGroupIndex = idx;
        saveActiveGroupIndex();
        stopVolumePolling();
        renderGroupTabs();
        renderStocksGrid();
        fetchStockQuotes();
        fetchIntradayCurves();
      });

      groupTabsBar.appendChild(tab);
    });

    // 動能交易篩選頁籤（位在三大法人籌碼左側，可收合）
    const momTab = document.createElement("div");
    momTab.className = "group-tab momentum-tab" + (isMomentumMode ? " active" : "");
    momTab.setAttribute("role", "tab");
    momTab.setAttribute("aria-selected", String(isMomentumMode));
    const momCountText = momentumData && momentumData.ok ? `${momentumData.items.length} 檔` : "融資動能";
    momTab.innerHTML = `
      <span>⚡ 動能交易</span>
      <span class="group-count mono">${momCountText}</span>
    `;
    momTab.addEventListener("click", () => {
      if (isMomentumMode) {
        isMomentumCollapsed = !isMomentumCollapsed;
        renderMomentumView();
        return;
      }
      isMomentumMode = true;
      isInstMode = false;
      isVolumeRankMode = false;
      isMomentumCollapsed = false;
      stopVolumePolling();
      renderGroupTabs();
      renderStocksGrid();
      fetchMomentumData();
    });
    groupTabsBar.appendChild(momTab);

    // 三大法人買賣超與未平倉口數頁籤（位在當日成交量 Top 100 左側，可收合）
    const instTab = document.createElement("div");
    instTab.className = "group-tab inst-tab" + (isInstMode ? " active" : "");
    instTab.setAttribute("role", "tab");
    instTab.setAttribute("aria-selected", String(isInstMode));
    instTab.innerHTML = `
      <span>🏦 三大法人籌碼</span>
      <span class="group-count mono">買賣超 / 未平倉</span>
    `;
    instTab.addEventListener("click", () => {
      if (isInstMode) {
        isInstCollapsed = !isInstCollapsed;
        renderInstitutionalView();
        return;
      }
      isInstMode = true;
      isMomentumMode = false;
      isVolumeRankMode = false;
      isInstCollapsed = false;
      stopVolumePolling();
      renderGroupTabs();
      renderStocksGrid();
      fetchInstitutionalData();
    });
    groupTabsBar.appendChild(instTab);

    // 專用頁籤：當日成交量 Top 100（含 ETF，直式顯示）
    const volTab = document.createElement("div");
    volTab.className = "group-tab volume-tab" + (isVolumeRankMode ? " active" : "");
    volTab.setAttribute("role", "tab");
    volTab.setAttribute("aria-selected", String(isVolumeRankMode));
    volTab.innerHTML = `
      <span>🔥 當日成交量 Top 100</span>
      <span class="group-count mono">含 ETF</span>
    `;
    volTab.addEventListener("click", () => {
      if (isVolumeRankMode) {
        isVolumeCollapsed = !isVolumeCollapsed;
        renderVolumeTop100View();
        return;
      }
      isVolumeRankMode = true;
      isInstMode = false;
      isMomentumMode = false;
      isVolumeCollapsed = false;
      renderGroupTabs();
      renderStocksGrid();
      startVolumePolling();
    });
    groupTabsBar.appendChild(volTab);
  }

  // 渲染快速加入按鈕（針對目前群組）
  function renderQuickChips() {
    const activeSymbols = new Set(getActiveSlots().map((s) => s.symbol).filter(Boolean));
    quickChipsEl.innerHTML = `<span class="chips-label">快速加入「${getActiveGroup().name}」：</span>`;
    QUICK_PICKS.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn" + (activeSymbols.has(item.symbol) ? " added" : "");
      btn.textContent = activeSymbols.has(item.symbol) ? `✓ ${item.label}` : `+ ${item.label}`;
      btn.addEventListener("click", () => {
        if (!activeSymbols.has(item.symbol)) {
          addSlot(item.symbol);
        }
      });
      quickChipsEl.appendChild(btn);
    });
  }

  function getSectorTagClass(sector, market) {
    const s = sector || market || "";
    if (market === "ETF" || s.includes("ETF") || s.includes("高股息") || s.includes("市值")) return "tag-etf";
    if (/散裝|貨櫃|航運|航空/.test(s)) return "tag-sec-ship";
    if (/鋼鐵|塑化|水泥|重電|電機|電纜|油電|橡膠|營建|軍工/.test(s)) return "tag-sec-metal";
    if (/半導體|AI|散熱|記憶體|矽光子|設備|電腦|電子|光電|網通|資訊|數位/.test(s)) return "tag-sec-tech";
    if (/金融/.test(s)) return "tag-sec-fin";
    if (/生技|醫療|綠能|環保/.test(s)) return "tag-sec-bio";
    return "tag-sec-def";
  }

  function buildCatalogOptions(selectedSymbol) {
    let html = `<option value="">-- 熱門台股快速挑選 --</option>`;
    let found = false;
    catalog.slice(0, 55).forEach((item) => {
      const sel = item.symbol === selectedSymbol ? "selected" : "";
      if (sel) found = true;
      html += `<option value="${item.symbol}" ${sel}>${item.code} ${item.name} (${item.market})</option>`;
    });
    if (selectedSymbol && !found) {
      const info = catalog.find((c) => c.symbol === selectedSymbol);
      const label = info ? `${info.code} ${info.name} (${info.market})` : selectedSymbol;
      html += `<option value="${selectedSymbol}" selected>${label}</option>`;
    }
    return html;
  }

  // 綁定卡片或列表列的拖曳排序事件
  function attachDragHandlers(el, slotId) {
    el.draggable = true;

    el.addEventListener("dragstart", (e) => {
      if (e.target.closest("input, select, button")) {
        e.preventDefault();
        return;
      }
      draggedSlotId = slotId;
      justDragged = true;
      el.classList.add("is-dragging");
      if (e.dataTransfer) {
        e.dataTransfer.effectAllowed = "move";
        e.dataTransfer.setData("text/plain", slotId);
      }
    });

    el.addEventListener("dragover", (e) => {
      if (!draggedSlotId || draggedSlotId === slotId) return;
      e.preventDefault();
      if (e.dataTransfer) e.dataTransfer.dropEffect = "move";
      el.classList.add("drag-over");
    });

    el.addEventListener("dragleave", () => {
      el.classList.remove("drag-over");
    });

    el.addEventListener("drop", (e) => {
      e.preventDefault();
      el.classList.remove("drag-over");
      const fromId = draggedSlotId || (e.dataTransfer && e.dataTransfer.getData("text/plain"));
      if (!fromId || fromId === slotId) return;

      const slots = getActiveSlots();
      const fromIdx = slots.findIndex((s) => s.id === fromId);
      const toIdx = slots.findIndex((s) => s.id === slotId);
      if (fromIdx === -1 || toIdx === -1) return;

      const [moved] = slots.splice(fromIdx, 1);
      slots.splice(toIdx, 0, moved);
      saveGroups();
      renderStocksGrid();
    });

    el.addEventListener("dragend", () => {
      el.classList.remove("is-dragging");
      stocksGrid.querySelectorAll(".drag-over").forEach((n) => n.classList.remove("drag-over"));
      draggedSlotId = null;
      setTimeout(() => {
        justDragged = false;
      }, 140);
    });
  }

  // 渲染目前群組的個股（或動能交易 / 三大法人籌碼 / 當日成交量 Top 100）
  function renderStocksGrid() {
    if (isMomentumMode) {
      const cnt = momentumData && momentumData.ok ? momentumData.items.length : 0;
      stockCountBadge.textContent = cnt ? `融資動能符合 ${momentumData.totalMatched || cnt} 檔` : "動能交易 · 融資3日均 > 20日均 50%+";
      toggleViewBtn.classList.add("hidden");
      addBlankSlotBtn.classList.add("hidden");
      resetStocksBtn.classList.add("hidden");
      quickChipsEl.classList.add("hidden");
      stocksGrid.classList.add("list-view");
      renderGroupTabs();
      renderMomentumView();
      return;
    }

    if (isInstMode) {
      stockCountBadge.textContent = "三大法人買賣超 / 台指期未平倉";
      toggleViewBtn.classList.add("hidden");
      addBlankSlotBtn.classList.add("hidden");
      resetStocksBtn.classList.add("hidden");
      quickChipsEl.classList.add("hidden");
      stocksGrid.classList.add("list-view");
      renderGroupTabs();
      renderInstitutionalView();
      return;
    }

    if (isVolumeRankMode) {
      stockCountBadge.textContent = `成交量前 ${topVolumeItems.length || 100} 檔（含 ETF）`;
      toggleViewBtn.classList.add("hidden");
      addBlankSlotBtn.classList.add("hidden");
      resetStocksBtn.classList.add("hidden");
      quickChipsEl.classList.add("hidden");
      stocksGrid.classList.add("list-view");
      renderGroupTabs();
      renderVolumeTop100View();
      return;
    }

    toggleViewBtn.classList.remove("hidden");
    addBlankSlotBtn.classList.remove("hidden");
    resetStocksBtn.classList.remove("hidden");
    quickChipsEl.classList.remove("hidden");

    const slots = getActiveSlots();
    const filledCount = slots.filter((s) => s.symbol).length;
    stockCountBadge.textContent = `${filledCount} / ${MAX_PER_GROUP} 檔`;
    toggleViewBtn.textContent = viewMode === "card" ? "列表檢視" : "卡片檢視";
    stocksGrid.classList.toggle("list-view", viewMode === "list");
    stocksGrid.innerHTML = "";

    renderGroupTabs();
    renderQuickChips();

    if (viewMode === "list") {
      renderListView(slots);
      return;
    }

    if (slots.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-group-box";
      empty.innerHTML = `
        <div style="font-size:1rem;font-weight:600;margin-bottom:6px">「${getActiveGroup().name}」目前尚無自選股</div>
        <div style="font-size:0.84rem;color:var(--text-muted)">可在上方搜尋框輸入單一或多檔代號（例如 <code>2330 2605 0050</code>），或點擊下方快速加入，每組最多可選 ${MAX_PER_GROUP} 檔。</div>
      `;
      stocksGrid.appendChild(empty);
    }

    slots.forEach((slot) => {
      const card = document.createElement("article");
      card.className = "card stock-card" + (slot.symbol ? "" : " blank-slot-card");
      card.dataset.slotId = slot.id;
      if (slot.symbol) card.dataset.symbol = slot.symbol;

      if (!slot.symbol) {
        card.innerHTML = `
          <div class="stock-card-header" style="margin-bottom:0">
            <span class="blank-slot-title">自訂台股欄位</span>
            <button class="icon-btn danger" type="button" data-action="remove" title="移除此欄位">✕</button>
          </div>
          <select class="slot-select" data-action="pick-select">
            ${buildCatalogOptions("")}
          </select>
          <div class="blank-input-row">
            <input type="text" placeholder="輸入任一代號或名稱 (如 2605、新興)" data-action="custom-input" />
            <button class="add-btn" type="button" data-action="custom-apply" style="padding:7px 12px">套用</button>
          </div>
        `;
      } else {
        const info = catalog.find((c) => c.symbol === slot.symbol);
        const code = info ? info.code : slot.symbol.replace(/\.TWO?$/, "");
        const name = info ? info.name : slot.symbol;
        const market = info ? info.market : (slot.symbol.endsWith(".TWO") ? "上櫃" : "上市");
        const sector = (info && info.sector) ? info.sector : market;
        const tagClass = getSectorTagClass(sector, market);

        card.innerHTML = `
          <div>
            <div class="stock-card-header">
              <div>
                <div class="stock-title-row">
                  <span class="drag-handle" title="按住拖曳調整順序">⋮⋮</span>
                  <span class="stock-code mono" data-field="code">${code}</span>
                  <span class="stock-name" data-field="name">${name}</span>
                  <span class="asset-tag ${tagClass}" data-field="market" title="${market}">${sector}</span>
                  <span class="limit-lamp hidden" data-field="lamp"></span>
                </div>
              </div>
              <div class="card-actions">
                <button class="icon-btn" type="button" data-action="toggle-switch" title="更換此欄位的個股">⇄</button>
                <button class="icon-btn danger" type="button" data-action="remove" title="移除此欄位">✕</button>
              </div>
            </div>

            <div class="slot-selector-row hidden" data-role="switcher" style="flex-direction:column;align-items:stretch">
              <div class="blank-input-row">
                <input type="text" placeholder="輸入任一台股代號或名稱 (如 2605、新興)" data-action="custom-input" />
                <button class="add-btn" type="button" data-action="custom-apply" style="padding:6px 10px">更換</button>
              </div>
              <select class="slot-select" data-action="pick-select">
                ${buildCatalogOptions(slot.symbol)}
              </select>
            </div>

            <div class="stock-price-block" style="margin-bottom:6px">
              <div class="stock-price-wrap">
                <div class="stock-price mono"><span data-field="tick-arrow"></span><span data-field="price">--.--</span></div>
                <div class="stock-trade-time-stack">
                  <b class="mono" data-field="trade-time">--:--:--</b>
                  <span>最後成交時間</span>
                </div>
              </div>
              <span class="change-pill mono" data-field="change">載入中...</span>
            </div>

            <div class="stock-chart-box" data-field="spark"></div>
          </div>

          <div class="stock-stats">
            <div class="stat-item">
              <span class="stat-label">開盤</span>
              <span class="stat-val mono" data-field="open">--</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">最高</span>
              <span class="stat-val mono" data-field="high">--</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">最低</span>
              <span class="stat-val mono" data-field="low">--</span>
            </div>
            <div class="stat-item">
              <span class="stat-label">總量 / 單量</span>
              <span class="stat-val mono" data-field="volume">--</span>
              <span class="single-vol-sub mono" data-field="single-vol">單 --</span>
            </div>
          </div>
        `;
      }

      const removeBtn = card.querySelector('[data-action="remove"]');
      if (removeBtn) removeBtn.addEventListener("click", () => removeSlot(slot.id));

      const switchBtn = card.querySelector('[data-action="toggle-switch"]');
      const switcherRow = card.querySelector('[data-role="switcher"]');
      if (switchBtn && switcherRow) {
        switchBtn.addEventListener("click", () => switcherRow.classList.toggle("hidden"));
      }

      const selectEl = card.querySelector('[data-action="pick-select"]');
      if (selectEl) {
        selectEl.addEventListener("change", (e) => {
          const sym = e.target.value;
          if (sym) updateSlotSymbol(slot.id, sym);
        });
      }

      const customInput = card.querySelector('[data-action="custom-input"]');
      const customApply = card.querySelector('[data-action="custom-apply"]');
      if (customInput && customApply) {
        const applyCustom = () => {
          const sym = normalizeInputSymbol(customInput.value);
          if (sym) updateSlotSymbol(slot.id, sym);
        };
        customApply.addEventListener("click", applyCustom);
        customInput.addEventListener("keydown", (e) => {
          if (e.isComposing || e.keyCode === 229) return;
          if (e.key === "Enter") applyCustom();
        });
      }

      if (slot.symbol) {
        card.addEventListener("click", (e) => {
          if (justDragged) return;
          if (e.target.closest("button, select, input, [data-role='switcher']")) return;
          openOrderbookModal(slot.symbol);
        });
      }

      attachDragHandlers(card, slot.id);
      stocksGrid.appendChild(card);

      if (slot.symbol && quotesMap[slot.symbol]) {
        updateStockCardDom(card, quotesMap[slot.symbol], false);
      }
    });

    if (slots.length < MAX_PER_GROUP) {
      const addCard = document.createElement("button");
      addCard.type = "button";
      addCard.className = "add-slot-card";
      addCard.innerHTML = `
        <div class="add-slot-plus">+</div>
        <div style="font-weight:600;font-size:0.92rem">新增台股自選欄位</div>
        <div style="font-size:0.78rem;color:var(--text-muted)">本組尚可新增 ${MAX_PER_GROUP - slots.length} 檔</div>
      `;
      addCard.addEventListener("click", () => addSlot(""));
      stocksGrid.appendChild(addCard);
    }
  }

  // 渲染「三大法人買賣超與台指期未平倉口數」（支援收合 / 展開）
  function formatSignedNum(val, decimals = 2, suffix = "") {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "--";
    const n = Number(val);
    const sign = n > 0 ? "+" : "";
    const cls = n > 0 ? "is-up" : n < 0 ? "is-down" : "";
    return `<span class="${cls}">${sign}${formatNum(n, decimals)}${suffix}</span>`;
  }

  function renderInstitutionalView() {
    stocksGrid.innerHTML = "";
    const wrap = document.createElement("div");
    wrap.className = "stock-table-wrap";

    const spotLatest = institutionalData && institutionalData.spotLatest;
    const futLatest = institutionalData && institutionalData.futuresLatest;
    const spotSummaryTag = spotLatest
      ? `<span class="badge-subtle mono">現貨合計 ${formatSignedNum(spotLatest.total.net, 2, "億")}</span>`
      : "";
    const futSummaryTag = futLatest
      ? `<span class="badge-subtle mono">外資期貨淨口數 ${formatSignedNum(futLatest.foreign.net, 0, "口")}（較昨日 ${formatSignedNum(futLatest.foreign.diff, 0, "口")}）</span>`
      : "";

    const panelHeader = document.createElement("div");
    panelHeader.className = "vol-panel-header" + (isInstCollapsed ? " collapsed" : "");
    panelHeader.innerHTML = `
      <div class="vol-panel-title">
        <span>🏦 三大法人買賣超與台指期未平倉口數</span>
        ${spotSummaryTag}
        ${futSummaryTag}
      </div>
      <button type="button" class="vol-collapse-btn" id="instCollapseBtn">
        <span>${isInstCollapsed ? "▼ 展開籌碼" : "▲ 收合籌碼"}</span>
      </button>
    `;
    panelHeader.querySelector("#instCollapseBtn").addEventListener("click", () => {
      isInstCollapsed = !isInstCollapsed;
      renderInstitutionalView();
    });
    wrap.appendChild(panelHeader);

    if (isInstCollapsed) {
      stocksGrid.appendChild(wrap);
      return;
    }

    if (!institutionalData) {
      const loading = document.createElement("div");
      loading.className = "ob-loading";
      loading.textContent = "正在載入三大法人現貨買賣超與台指期未平倉口數...";
      wrap.appendChild(loading);
      stocksGrid.appendChild(wrap);
      return;
    }

    const grid = document.createElement("div");
    grid.className = "inst-grid";

    // 左卡：三大法人現貨買賣超（億元）
    const spotCard = document.createElement("div");
    spotCard.className = "inst-card";
    if (spotLatest) {
      const spotHistRows = (institutionalData.spotHistory || [])
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.date}</td>
            <td class="num mono">${formatSignedNum(r.foreign.net, 2)}</td>
            <td class="num mono">${formatSignedNum(r.trust.net, 2)}</td>
            <td class="num mono">${formatSignedNum(r.dealer.net, 2)}</td>
            <td class="num mono" style="font-weight:700">${formatSignedNum(r.total.net, 2)}</td>
          </tr>
        `
        )
        .join("");

      spotCard.innerHTML = `
        <div class="inst-card-head">
          <h3>三大法人現貨買賣超（億元）</h3>
          <span class="badge-subtle mono">${spotLatest.date}</span>
        </div>
        <div class="inst-kpi-row">
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">外資及陸資</span>
            <span class="inst-kpi-val mono">${formatSignedNum(spotLatest.foreign.net, 2, "億")}</span>
            <span class="inst-kpi-sub mono">買 ${formatNum(spotLatest.foreign.buy, 1)} / 賣 ${formatNum(spotLatest.foreign.sell, 1)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">投信</span>
            <span class="inst-kpi-val mono">${formatSignedNum(spotLatest.trust.net, 2, "億")}</span>
            <span class="inst-kpi-sub mono">買 ${formatNum(spotLatest.trust.buy, 1)} / 賣 ${formatNum(spotLatest.trust.sell, 1)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">自營商</span>
            <span class="inst-kpi-val mono">${formatSignedNum(spotLatest.dealer.net, 2, "億")}</span>
            <span class="inst-kpi-sub mono">買 ${formatNum(spotLatest.dealer.buy, 1)} / 賣 ${formatNum(spotLatest.dealer.sell, 1)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">三大法人合計</span>
            <span class="inst-kpi-val mono">${formatSignedNum(spotLatest.total.net, 2, "億")}</span>
            <span class="inst-kpi-sub mono">買 ${formatNum(spotLatest.total.buy, 1)} / 賣 ${formatNum(spotLatest.total.sell, 1)}</span>
          </div>
        </div>
        <table class="fund-table">
          <thead>
            <tr>
              <th>日期</th>
              <th class="num">外資 (億)</th>
              <th class="num">投信 (億)</th>
              <th class="num">自營商 (億)</th>
              <th class="num">合計 (億)</th>
            </tr>
          </thead>
          <tbody>${spotHistRows}</tbody>
        </table>
      `;
    } else {
      spotCard.innerHTML = `<div class="ob-loading">暫無三大法人現貨買賣超資料</div>`;
    }
    grid.appendChild(spotCard);

    // 右卡：台指期三大法人未平倉口數
    const futCard = document.createElement("div");
    futCard.className = "inst-card";
    if (futLatest) {
      const futHistRows = (institutionalData.futuresHistory || [])
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.date}</td>
            <td class="num mono">${formatSignedNum(r.foreign.net, 0)}</td>
            <td class="num mono">${formatSignedNum(r.foreign.diff, 0)}</td>
            <td class="num mono">${formatSignedNum(r.trust.net, 0)}</td>
            <td class="num mono">${formatSignedNum(r.dealer.net, 0)}</td>
            <td class="num mono" style="font-weight:700">${formatSignedNum(r.total.diff, 0)}</td>
          </tr>
        `
        )
        .join("");

      futCard.innerHTML = `
        <div class="inst-card-head">
          <h3>台指期未平倉口數（TX）</h3>
          <span class="badge-subtle mono">${futLatest.date}</span>
        </div>
        <div class="inst-kpi-row">
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">外資淨未平倉</span>
            <span class="inst-kpi-val mono">${formatSignedNum(futLatest.foreign.net, 0, "口")}</span>
            <span class="inst-kpi-sub mono">較昨日 ${formatSignedNum(futLatest.foreign.diff, 0, "口")}</span>
            <span class="inst-kpi-sub mono">多 ${formatNum(futLatest.foreign.long, 0)} / 空 ${formatNum(futLatest.foreign.short, 0)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">投信淨未平倉</span>
            <span class="inst-kpi-val mono">${formatSignedNum(futLatest.trust.net, 0, "口")}</span>
            <span class="inst-kpi-sub mono">較昨日 ${formatSignedNum(futLatest.trust.diff, 0, "口")}</span>
            <span class="inst-kpi-sub mono">多 ${formatNum(futLatest.trust.long, 0)} / 空 ${formatNum(futLatest.trust.short, 0)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">自營商淨未平倉</span>
            <span class="inst-kpi-val mono">${formatSignedNum(futLatest.dealer.net, 0, "口")}</span>
            <span class="inst-kpi-sub mono">較昨日 ${formatSignedNum(futLatest.dealer.diff, 0, "口")}</span>
            <span class="inst-kpi-sub mono">多 ${formatNum(futLatest.dealer.long, 0)} / 空 ${formatNum(futLatest.dealer.short, 0)}</span>
          </div>
          <div class="inst-kpi">
            <span class="inst-kpi-lbl">三大法人合計</span>
            <span class="inst-kpi-val mono">${formatSignedNum(futLatest.total.net, 0, "口")}</span>
            <span class="inst-kpi-sub mono">較昨日 ${formatSignedNum(futLatest.total.diff, 0, "口")}</span>
            <span class="inst-kpi-sub mono">多 ${formatNum(futLatest.total.long, 0)} / 空 ${formatNum(futLatest.total.short, 0)}</span>
          </div>
        </div>
        <table class="fund-table">
          <thead>
            <tr>
              <th>日期</th>
              <th class="num">外資淨口數</th>
              <th class="num">外資較昨日</th>
              <th class="num">投信淨口數</th>
              <th class="num">自營商淨口數</th>
              <th class="num">合計較昨日</th>
            </tr>
          </thead>
          <tbody>${futHistRows}</tbody>
        </table>
      `;
    } else {
      futCard.innerHTML = `<div class="ob-loading">暫無台指期未平倉口數資料</div>`;
    }
    grid.appendChild(futCard);

    wrap.appendChild(grid);
    stocksGrid.appendChild(wrap);
  }

  // 渲染「動能交易」篩選面板（融資增加量近 3 日平均 > 近 20 日平均 50% 以上，支援收合與排序）
  function renderMomentumView() {
    stocksGrid.innerHTML = "";
    const wrap = document.createElement("div");
    wrap.className = "stock-table-wrap";

    const activeGroup = getActiveGroup();
    const savedSet = new Set(activeGroup.slots.map((s) => s.symbol));
    const items = (momentumData && momentumData.ok && Array.isArray(momentumData.items)) ? [...momentumData.items] : [];
    const dateBadge = momentumData && momentumData.latestDate
      ? `<span class="badge-subtle mono">統計至 ${momentumData.latestDate}（近 ${momentumData.tradingDays || 20} 交易日）</span>`
      : "";
    const countBadge = momentumData && momentumData.ok
      ? `<span class="badge-subtle mono">符合 ${momentumData.totalMatched || items.length} 檔（顯示前 ${items.length} 檔）</span>`
      : "";

    const panelHeader = document.createElement("div");
    panelHeader.className = "vol-panel-header" + (isMomentumCollapsed ? " collapsed" : "");
    panelHeader.innerHTML = `
      <div class="vol-panel-title">
        <span>⚡ 動能交易 · 個股融資 3 日均增 &gt; 20 日均增 50%+（不含 ETF）</span>
        ${dateBadge}
        ${countBadge}
      </div>
      <div class="momentum-header-actions">
        <button type="button" class="vol-collapse-btn" id="momSortBtn" title="切換排序依據">
          <span>排序：${momentumSortBy === "avg3" ? "近3日均增 ▼" : "放大增幅% ▼"}</span>
        </button>
        <button type="button" class="vol-collapse-btn" id="momCollapseBtn">
          <span>${isMomentumCollapsed ? "▼ 展開動能" : "▲ 收合動能"}</span>
        </button>
      </div>
    `;
    panelHeader.querySelector("#momSortBtn").addEventListener("click", () => {
      momentumSortBy = momentumSortBy === "avg3" ? "growth" : "avg3";
      renderMomentumView();
    });
    panelHeader.querySelector("#momCollapseBtn").addEventListener("click", () => {
      isMomentumCollapsed = !isMomentumCollapsed;
      renderMomentumView();
    });
    wrap.appendChild(panelHeader);

    if (isMomentumCollapsed) {
      stocksGrid.appendChild(wrap);
      return;
    }

    if (!momentumData) {
      const loading = document.createElement("div");
      loading.className = "ob-loading";
      loading.textContent = "正在掃描全市場近 20 個交易日融資增減資料（首次載入約需數秒，完成後自動快取）...";
      wrap.appendChild(loading);
      stocksGrid.appendChild(wrap);
      return;
    }

    if (items.length === 0) {
      const empty = document.createElement("div");
      empty.className = "ob-loading";
      empty.textContent = momentumData.error || "目前暫無符合條件之個股";
      wrap.appendChild(empty);
      stocksGrid.appendChild(wrap);
      return;
    }

    if (momentumSortBy === "growth") {
      items.sort((a, b) => (b.growthPct - a.growthPct) || (b.avg3 - a.avg3));
    } else {
      items.sort((a, b) => (b.avg3 - a.avg3) || (b.growthPct - a.growthPct));
    }

    const table = document.createElement("table");
    table.className = "stock-table";
    table.innerHTML = `
      <thead>
        <tr>
          <th>排名</th>
          <th>代號</th>
          <th>名稱</th>
          <th>族群</th>
          <th class="num">現價</th>
          <th class="num">漲跌幅</th>
          <th class="num">近3日均增 (張)</th>
          <th class="num">近20日均增 (張)</th>
          <th class="num">動能增幅</th>
          <th class="num">最新單日 (張)</th>
          <th class="num">融資餘額 (張)</th>
          <th class="num">加入「${activeGroup.name}」</th>
        </tr>
      </thead>
      <tbody></tbody>
    `;
    wrap.appendChild(table);

    const tbody = table.querySelector("tbody");
    items.forEach((item, idx) => {
      const tr = document.createElement("tr");
      tr.dataset.symbol = item.symbol;

      const hasPrice = item.price !== null && item.price !== undefined;
      const trend = item.change > 0 ? 1 : item.change < 0 ? -1 : 0;
      const trendCls = trend > 0 ? "is-up" : trend < 0 ? "is-down" : "";
      const sign = item.change > 0 ? "+" : "";
      const sector = item.sector || item.market;
      const tagClass = getSectorTagClass(sector, item.market);
      const isAdded = savedSet.has(item.symbol);
      const isLimitUp = !!item.isLimitUp;
      const isLimitDown = !!item.isLimitDown;
      if (isLimitUp) tr.classList.add("is-limit-up");
      else if (isLimitDown) tr.classList.add("is-limit-down");

      const lampHtml = isLimitUp
        ? `<span class="limit-lamp lamp-up" style="margin-left:6px"><span class="limit-lamp-dot"></span>漲停</span>`
        : isLimitDown
          ? `<span class="limit-lamp lamp-down" style="margin-left:6px"><span class="limit-lamp-dot"></span>跌停</span>`
          : "";

      tr.innerHTML = `
        <td><span class="rank-badge mono ${idx < 3 ? "top3" : ""}">${idx + 1}</span></td>
        <td class="mono" style="color:var(--accent);font-weight:700">${item.code}</td>
        <td style="font-weight:700">${item.name}${lampHtml}</td>
        <td><span class="asset-tag ${tagClass}">${sector}</span></td>
        <td class="num mono ${trendCls}" data-mom-price style="font-weight:700">${hasPrice ? formatNum(item.price, 2) : "--"}</td>
        <td class="num mono ${trendCls}" data-mom-chg>${hasPrice ? `${sign}${formatNum(item.changePercent, 2)}%` : "--"}</td>
        <td class="num mono is-up" style="font-weight:800">+${formatNum(item.avg3, 1)}</td>
        <td class="num mono" style="color:var(--text-secondary)">+${formatNum(item.avg20, 1)}</td>
        <td class="num mono"><span class="momentum-growth-pill">+${formatNum(item.growthPct, 0)}% (${formatNum(item.ratio, 2)}x)</span></td>
        <td class="num mono">${formatSignedNum(item.latestDiff, 0)}</td>
        <td class="num mono">${Number(item.balance || 0).toLocaleString("en-US")}</td>
        <td class="num">
          <button type="button" class="chip-btn ${isAdded ? "added" : ""}" data-mom-add="${item.symbol}">
            ${isAdded ? "✓ 已在組內" : "+ 加入"}
          </button>
        </td>
      `;

      tr.querySelector("[data-mom-add]").addEventListener("click", (e) => {
        e.stopPropagation();
        if (addSlot(item.symbol)) {
          renderMomentumView();
        }
      });

      tr.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        openOrderbookModal(item.symbol);
      });

      tbody.appendChild(tr);
    });

    stocksGrid.appendChild(wrap);
  }

  async function fetchMomentumData() {
    if (isFetchingMomentum) return;
    isFetchingMomentum = true;
    try {
      const resp = await fetch(`/api/momentum-margin?_t=${Date.now()}`, { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      momentumData = data;
      if (isMomentumMode) {
        renderGroupTabs();
        renderMomentumView();
        const cnt = data && data.ok ? data.items.length : 0;
        if (cnt) stockCountBadge.textContent = `融資動能符合 ${data.totalMatched || cnt} 檔`;
      }
    } catch (_) {
    } finally {
      isFetchingMomentum = false;
    }
  }

  async function fetchInstitutionalData() {
    if (isFetchingInst) return;
    isFetchingInst = true;
    try {
      const resp = await fetch(`/api/institutional?_t=${Date.now()}`, { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (data.ok) {
        institutionalData = data;
        if (isInstMode) renderInstitutionalView();
      }
    } catch (_) {
    } finally {
      isFetchingInst = false;
    }
  }

  // 渲染「當日成交量 Top 100（含 ETF）」直式表格
  function renderVolumeTop100View() {
    stocksGrid.innerHTML = "";
    if (!topVolumeItems || topVolumeItems.length === 0) {
      const loading = document.createElement("div");
      loading.className = "empty-group-box";
      loading.textContent = "正在載入全台股（含 ETF）當日成交量前 100 檔即時排行...";
      stocksGrid.appendChild(loading);
      return;
    }

    const maxVol = Math.max(1, topVolumeItems[0].volumeLots || 1);
    const activeGroup = getActiveGroup();
    const savedSet = new Set(activeGroup.slots.map((s) => s.symbol));
    const limitUpCount = topVolumeItems.filter((x) => x.isLimitUp).length;
    const limitDownCount = topVolumeItems.filter((x) => x.isLimitDown).length;

    const wrap = document.createElement("div");
    wrap.className = "stock-table-wrap";

    const panelHeader = document.createElement("div");
    panelHeader.className = "vol-panel-header" + (isVolumeCollapsed ? " collapsed" : "");
    panelHeader.innerHTML = `
      <div class="vol-panel-title">
        <span>🔥 當日成交量 Top ${topVolumeItems.length}（含 ETF）</span>
        ${limitUpCount > 0 ? `<span class="limit-lamp lamp-up"><span class="limit-lamp-dot"></span>漲停 ${limitUpCount} 檔</span>` : ""}
        ${limitDownCount > 0 ? `<span class="limit-lamp lamp-down"><span class="limit-lamp-dot"></span>跌停 ${limitDownCount} 檔</span>` : ""}
      </div>
      <button type="button" class="vol-collapse-btn" id="volCollapseBtn">
        <span>${isVolumeCollapsed ? "▼ 展開排行" : "▲ 收合排行"}</span>
      </button>
    `;
    panelHeader.querySelector("#volCollapseBtn").addEventListener("click", () => {
      isVolumeCollapsed = !isVolumeCollapsed;
      renderVolumeTop100View();
    });
    wrap.appendChild(panelHeader);

    if (isVolumeCollapsed) {
      stocksGrid.appendChild(wrap);
      return;
    }

    const table = document.createElement("table");
    table.className = "stock-table";
    table.innerHTML = `
        <thead>
          <tr>
            <th>排名</th>
            <th>代號</th>
            <th>名稱</th>
            <th>類別</th>
            <th class="num">成交價</th>
            <th class="num">漲跌 / 漲跌幅</th>
            <th class="num">當日成交量 (張)</th>
            <th class="num">成交金額 (億)</th>
            <th class="num">開盤</th>
            <th class="num">最高 / 最低</th>
            <th class="num">加入「${activeGroup.name}」</th>
          </tr>
        </thead>
        <tbody></tbody>
    `;
    wrap.appendChild(table);

    const tbody = table.querySelector("tbody");
    topVolumeItems.forEach((item) => {
      const tr = document.createElement("tr");
      tr.dataset.symbol = item.symbol;

      const trend = item.change > 0 ? 1 : item.change < 0 ? -1 : 0;
      const trendCls = trend > 0 ? "is-up" : trend < 0 ? "is-down" : "";
      const sign = item.change > 0 ? "+" : "";
      const arrow = item.change > 0 ? "▲" : item.change < 0 ? "▼" : "—";
      const sector = item.sector || item.market;
      const tagClass = getSectorTagClass(sector, item.market);
      const volPct = Math.min(100, Math.round((item.volumeLots / maxVol) * 100));
      const amtBillion = (Number(item.amountMillion || 0) / 100).toFixed(2);
      const isAdded = savedSet.has(item.symbol);
      const isLimitUp = !!item.isLimitUp;
      const isLimitDown = !!item.isLimitDown;
      if (isLimitUp) tr.classList.add("is-limit-up");
      else if (isLimitDown) tr.classList.add("is-limit-down");

      const lampHtml = isLimitUp
        ? `<span class="limit-lamp lamp-up" style="margin-left:6px"><span class="limit-lamp-dot"></span>漲停</span>`
        : isLimitDown
          ? `<span class="limit-lamp lamp-down" style="margin-left:6px"><span class="limit-lamp-dot"></span>跌停</span>`
          : "";
      const priceLimitCls = isLimitUp
        ? "price-limit-pill-up"
        : isLimitDown
          ? "price-limit-pill-down"
          : trendCls;

      tr.innerHTML = `
        <td><span class="rank-badge mono ${item.rank <= 3 ? "top3" : ""}">${item.rank}</span></td>
        <td class="mono stock-code">${item.code}</td>
        <td style="font-weight:600">${item.name}${lampHtml}</td>
        <td><span class="asset-tag ${tagClass}" title="${item.market}">${sector}</span></td>
        <td class="num mono" style="font-weight:700;font-size:0.96rem"><span class="${priceLimitCls}">${formatNum(item.price, 2)}</span></td>
        <td class="num"><span class="change-pill mono ${trendCls}">${arrow} ${sign}${formatNum(item.change, 2)} (${sign}${formatNum(item.changePercent, 2)}%)</span></td>
        <td class="num">
          <div class="vol-cell-wrap mono">
            <div class="vol-cell-bar" style="width:${volPct}%"></div>
            <span class="vol-cell-text">${Number(item.volumeLots).toLocaleString("en-US")} 張</span>
          </div>
        </td>
        <td class="num mono">${amtBillion} 億</td>
        <td class="num mono">${formatNum(item.open, 2)}</td>
        <td class="num mono">${formatNum(item.high, 1)} / ${formatNum(item.low, 1)}</td>
        <td class="num">
          <button class="chip-btn ${isAdded ? "added" : ""}" type="button" data-action="quick-add" style="padding:3px 9px">
            ${isAdded ? "✓ 已在組內" : "+ 加入"}
          </button>
        </td>
      `;

      const quickAddBtn = tr.querySelector('[data-action="quick-add"]');
      if (quickAddBtn) {
        quickAddBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          if (savedSet.has(item.symbol)) return;
          if (activeGroup.slots.length >= MAX_PER_GROUP) {
            showNotice(`「${activeGroup.name}」已達上限 ${MAX_PER_GROUP} 檔。`);
            return;
          }
          activeGroup.slots.push({ id: uid(), symbol: item.symbol });
          saveGroups();
          savedSet.add(item.symbol);
          quickAddBtn.classList.add("added");
          quickAddBtn.textContent = "✓ 已在組內";
          renderGroupTabs();
        });
      }

      tr.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        openOrderbookModal(item.symbol);
      });

      tbody.appendChild(tr);
    });

    stocksGrid.appendChild(wrap);
  }

  async function fetchTopVolume100() {
    if (!isVolumeRankMode || isFetchingTopVolume) return;
    isFetchingTopVolume = true;
    try {
      const resp = await fetch(`/api/top-volume?limit=100&_t=${Date.now()}`, { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (data.ok && Array.isArray(data.items)) {
        topVolumeItems = data.items;
        if (isVolumeRankMode) {
          stockCountBadge.textContent = `成交量前 ${topVolumeItems.length} 檔（含 ETF）`;
          renderVolumeTop100View();
          lastStockTime = formatTime();
          tickCount += 1;
          updateSyncDisplay();
        }
      }
    } catch (_) {
    } finally {
      isFetchingTopVolume = false;
    }
  }

  function startVolumePolling() {
    stopVolumePolling();
    fetchTopVolume100();
    volumePollTimer = setInterval(() => {
      if (isAutoRefresh && isVolumeRankMode) fetchTopVolume100();
    }, 2000);
  }

  function stopVolumePolling() {
    if (volumePollTimer) {
      clearInterval(volumePollTimer);
      volumePollTimer = null;
    }
  }

  function renderListView(slots) {
    if (slots.length === 0) {
      const empty = document.createElement("div");
      empty.className = "empty-group-box";
      empty.innerHTML = `
        <div style="font-size:1rem;font-weight:600;margin-bottom:6px">「${getActiveGroup().name}」目前尚無自選股</div>
        <div style="font-size:0.84rem;color:var(--text-muted)">在上方搜尋框可一次貼上多檔代號（例如 <code>2330 2317 2605 2603</code>），每組最多可選 ${MAX_PER_GROUP} 檔。</div>
      `;
      stocksGrid.appendChild(empty);
      return;
    }

    const wrap = document.createElement("div");
    wrap.className = "stock-table-wrap";
    wrap.innerHTML = `
      <table class="stock-table">
        <thead>
          <tr>
            <th>#</th>
            <th>代號</th>
            <th>名稱</th>
            <th>市場</th>
            <th>當日走勢</th>
            <th class="num">成交價</th>
            <th class="num">漲跌 / 漲跌幅</th>
            <th class="num">開盤</th>
            <th class="num">最高 / 最低</th>
            <th class="num">總量 / 單量</th>
            <th class="num">操作</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    `;

    const tbody = wrap.querySelector("tbody");
    slots.forEach((slot, index) => {
      const tr = document.createElement("tr");
      tr.dataset.slotId = slot.id;
      if (slot.symbol) tr.dataset.symbol = slot.symbol;

      if (!slot.symbol) {
        tr.innerHTML = `
          <td class="mono" style="color:var(--text-muted)"><span class="drag-handle" title="按住拖曳調整順序">⋮⋮</span> ${index + 1}</td>
          <td colspan="8">
            <div class="blank-input-row" style="max-width:360px">
              <input type="text" placeholder="輸入任一台股代號或名稱 (如 2605、新興)" data-action="custom-input" />
              <button class="add-btn" type="button" data-action="custom-apply" style="padding:5px 10px">套用</button>
            </div>
          </td>
          <td class="num"><button class="icon-btn danger" type="button" data-action="remove" title="移除">✕</button></td>
        `;
      } else {
        const info = catalog.find((c) => c.symbol === slot.symbol);
        const code = info ? info.code : slot.symbol.replace(/\.TWO?$/, "");
        const name = info ? info.name : slot.symbol;
        const market = info ? info.market : (slot.symbol.endsWith(".TWO") ? "上櫃" : "上市");
        const sector = (info && info.sector) ? info.sector : market;
        const tagClass = getSectorTagClass(sector, market);

        tr.innerHTML = `
          <td class="mono" style="color:var(--text-muted)"><span class="drag-handle" title="按住拖曳調整順序">⋮⋮</span> ${index + 1}</td>
          <td class="mono stock-code" data-field="code">${code}</td>
          <td style="font-weight:600"><span data-field="name">${name}</span> <span class="limit-lamp hidden" data-field="lamp" style="margin-left:6px"></span></td>
          <td><span class="asset-tag ${tagClass}" data-field="market" title="${market}">${sector}</span></td>
          <td><div class="list-spark" data-field="spark" data-compact="1"></div></td>
          <td class="num mono">
            <div class="list-price-wrap">
              <span style="font-weight:700;font-size:0.96rem"><span data-field="tick-arrow" style="margin-right:4px"></span><span data-field="price">--.--</span></span>
              <span class="stock-trade-time-stack">
                <b class="mono" data-field="trade-time">--:--:--</b>
                <span>最後成交時間</span>
              </span>
            </div>
          </td>
          <td class="num"><span class="change-pill mono" data-field="change">載入中...</span></td>
          <td class="num mono" data-field="open">--</td>
          <td class="num mono" data-field="hl">-- / --</td>
          <td class="num mono"><span data-field="volume">--</span> <span class="single-vol-sub" data-field="single-vol" style="margin-left:4px"></span></td>
          <td class="num"><button class="icon-btn danger" type="button" data-action="remove" title="移除">✕</button></td>
        `;
      }

      const removeBtn = tr.querySelector('[data-action="remove"]');
      if (removeBtn) removeBtn.addEventListener("click", () => removeSlot(slot.id));

      const customInput = tr.querySelector('[data-action="custom-input"]');
      const customApply = tr.querySelector('[data-action="custom-apply"]');
      if (customInput && customApply) {
        const applyCustom = () => {
          const sym = normalizeInputSymbol(customInput.value);
          if (sym) updateSlotSymbol(slot.id, sym);
        };
        customApply.addEventListener("click", applyCustom);
        customInput.addEventListener("keydown", (e) => {
          if (e.isComposing || e.keyCode === 229) return;
          if (e.key === "Enter") applyCustom();
        });
      }

      if (slot.symbol) {
        tr.addEventListener("click", (e) => {
          if (justDragged) return;
          if (e.target.closest("button, select, input")) return;
          openOrderbookModal(slot.symbol);
        });
      }

      attachDragHandlers(tr, slot.id);
      tbody.appendChild(tr);

      if (slot.symbol && quotesMap[slot.symbol]) {
        updateStockCardDom(tr, quotesMap[slot.symbol], false);
      }
    });

    stocksGrid.appendChild(wrap);
  }

  function updateStockCardDom(container, quote, allowFlash = true) {
    if (!container || !quote) return;
    const priceEl = container.querySelector('[data-field="price"]');
    const tradeTimeEl = container.querySelector('[data-field="trade-time"]');
    const tickArrowEl = container.querySelector('[data-field="tick-arrow"]');
    const changeEl = container.querySelector('[data-field="change"]');
    const stateEl = container.querySelector('[data-field="state"]');
    const openEl = container.querySelector('[data-field="open"]');
    const highEl = container.querySelector('[data-field="high"]');
    const lowEl = container.querySelector('[data-field="low"]');
    const hlEl = container.querySelector('[data-field="hl"]');
    const volEl = container.querySelector('[data-field="volume"]');
    const singleVolEl = container.querySelector('[data-field="single-vol"]');
    const sparkEl = container.querySelector('[data-field="spark"]');
    const nameEl = container.querySelector('[data-field="name"]');
    const marketEl = container.querySelector('[data-field="market"]');
    const lampEl = container.querySelector('[data-field="lamp"]');

    if (!quote.ok) {
      if (changeEl) changeEl.textContent = "查無報價或連線逾時";
      return;
    }

    const sym = quote.symbol;
    const prevP = prevPriceMap[sym];
    if (allowFlash) {
      triggerFlash(container, quote.price, prevP);
    }
    prevPriceMap[sym] = quote.price;

    if (tickArrowEl) {
      let side = quote.tradeSide || "flat";
      if (side === "flat" && prevP !== undefined) {
        if (quote.price > prevP) side = "buy";
        else if (quote.price < prevP) side = "sell";
      }
      if (side === "buy") {
        tickArrowEl.className = "tick-arrow buy";
        tickArrowEl.textContent = "↑";
        tickArrowEl.title = "外盤買入";
      } else if (side === "sell") {
        tickArrowEl.className = "tick-arrow sell";
        tickArrowEl.textContent = "↓";
        tickArrowEl.title = "內盤賣出";
      } else {
        tickArrowEl.className = "";
        tickArrowEl.textContent = "";
        tickArrowEl.title = "";
      }
    }

    if (nameEl && quote.name) nameEl.textContent = quote.name;
    if (marketEl) {
      const displaySector = quote.sector || quote.market;
      if (displaySector) {
        marketEl.textContent = displaySector;
        marketEl.className = "asset-tag " + getSectorTagClass(displaySector, quote.market);
      }
    }

    const isLimitUp = !!quote.isLimitUp;
    const isLimitDown = !!quote.isLimitDown;
    const isTrial = !!quote.isTrialMatch;
    container.classList.toggle("is-limit-up", isLimitUp);
    container.classList.toggle("is-limit-down", isLimitDown);

    if (lampEl) {
      if (isLimitUp) {
        lampEl.className = "limit-lamp lamp-up";
        lampEl.innerHTML = `<span class="limit-lamp-dot"></span>${isTrial ? "試搓漲停" : "漲停"}`;
      } else if (isLimitDown) {
        lampEl.className = "limit-lamp lamp-down";
        lampEl.innerHTML = `<span class="limit-lamp-dot"></span>${isTrial ? "試搓跌停" : "跌停"}`;
      } else if (isTrial) {
        lampEl.className = "limit-lamp lamp-trial";
        lampEl.innerHTML = `<span class="limit-lamp-dot"></span>${quote.trialLabel || "試搓"}`;
      } else {
        lampEl.className = "limit-lamp hidden";
        lampEl.innerHTML = "";
      }
    }

    const trend = quote.change > 0 ? 1 : quote.change < 0 ? -1 : 0;
    const sign = quote.change > 0 ? "+" : "";
    const arrow = quote.change > 0 ? "▲" : quote.change < 0 ? "▼" : "—";

    if (priceEl) {
      priceEl.textContent = formatNum(quote.price, 2);
      priceEl.classList.remove("is-up", "is-down", "price-limit-pill-up", "price-limit-pill-down");
      if (isLimitUp) priceEl.classList.add("price-limit-pill-up");
      else if (isLimitDown) priceEl.classList.add("price-limit-pill-down");
      else if (trend > 0) priceEl.classList.add("is-up");
      else if (trend < 0) priceEl.classList.add("is-down");
    }

    if (tradeTimeEl) {
      const tt = isSimMode ? formatTime() : formatTradeTime(quote.tradeTimestamp);
      tradeTimeEl.textContent = tt || "--:--:--";
    }

    if (changeEl) {
      changeEl.textContent = `${arrow} ${sign}${formatNum(quote.change, 2)} (${sign}${formatNum(quote.changePercent, 2)}%)`;
      changeEl.classList.remove("is-up", "is-down");
      if (trend > 0) changeEl.classList.add("is-up");
      else if (trend < 0) changeEl.classList.add("is-down");
    }

    if (stateEl) {
      stateEl.textContent = isSimMode ? "模擬跳動" : marketStateLabel(quote.marketState);
    }

    if (openEl) openEl.textContent = formatNum(quote.open, 2);
    if (highEl) {
      highEl.textContent = formatNum(quote.high, 2);
      const hitUp =
        quote.limitUp !== null &&
        quote.limitUp !== undefined &&
        quote.limitUp > 0 &&
        quote.high !== null &&
        quote.high !== undefined &&
        Number(quote.high) >= Number(quote.limitUp) - 0.001;
      highEl.classList.toggle("hl-limit-up", hitUp);
    }
    if (lowEl) {
      lowEl.textContent = formatNum(quote.low, 2);
      const hitDown =
        quote.limitDown !== null &&
        quote.limitDown !== undefined &&
        quote.limitDown > 0 &&
        quote.low !== null &&
        quote.low !== undefined &&
        Number(quote.low) <= Number(quote.limitDown) + 0.001;
      lowEl.classList.toggle("hl-limit-down", hitDown);
    }
    if (hlEl) hlEl.textContent = `${formatNum(quote.high, 1)} / ${formatNum(quote.low, 1)}`;
    if (volEl) volEl.textContent = formatVolume(quote.volume);
    if (singleVolEl) {
      const sv = quote.singleVolumeLots;
      singleVolEl.classList.remove("is-up", "is-down");
      if (sv !== null && sv !== undefined && !Number.isNaN(Number(sv))) {
        singleVolEl.textContent = `單 ${Number(sv).toLocaleString("en-US")}`;
        if (quote.tradeSide === "buy") singleVolEl.classList.add("is-up");
        else if (quote.tradeSide === "sell") singleVolEl.classList.add("is-down");
      } else {
        singleVolEl.textContent = "單 --";
      }
    }
    if (sparkEl) {
      const pts = getCurvePoints(sym, quote);
      const isCompact = sparkEl.dataset.compact === "1";
      sparkEl.innerHTML = buildIntradayChartSVG(
        pts,
        trend,
        quote.previousClose,
        isCompact ? { width: 108, height: 32, compact: true } : { width: 250, height: 44 }
      );
    }
  }

  function addSlot(symbol) {
    const slots = getActiveSlots();
    const clean = symbol ? normalizeInputSymbol(symbol) : "";

    if (clean && slots.some((s) => s.symbol === clean)) {
      const existing = stocksGrid.querySelector(`[data-symbol="${CSS.escape(clean)}"]`);
      if (existing) {
        existing.scrollIntoView({ behavior: "smooth", block: "center" });
        existing.classList.add("flash-up");
        setTimeout(() => existing.classList.remove("flash-up"), 700);
      }
      return false;
    }

    if (slots.length >= MAX_PER_GROUP) {
      showNotice(`「${getActiveGroup().name}」已達上限 ${MAX_PER_GROUP} 檔，請先移除部分個股或切換到其他群組。`);
      return false;
    }

    slots.push({ id: uid(), symbol: clean });
    saveGroups();
    renderStocksGrid();
    if (clean) {
      fetchStockQuotes();
      fetchIntradayCurves();
    }
    return true;
  }

  // 支援一次輸入多檔（空白、逗號或頓號分隔）
  function addMultipleFromInput(rawInput) {
    const tokens = (rawInput || "")
      .split(/[\s,，、;；]+/)
      .map((t) => t.trim())
      .filter(Boolean);
    if (tokens.length === 0) return;

    const slots = getActiveSlots();
    let added = 0;
    for (const token of tokens) {
      if (slots.length >= MAX_PER_GROUP) {
        showNotice(`「${getActiveGroup().name}」已達上限 ${MAX_PER_GROUP} 檔。`);
        break;
      }
      const clean = normalizeInputSymbol(token);
      if (clean && !slots.some((s) => s.symbol === clean)) {
        slots.push({ id: uid(), symbol: clean });
        added += 1;
      }
    }
    if (added > 0) {
      saveGroups();
      renderStocksGrid();
      fetchStockQuotes();
    }
  }

  function updateSlotSymbol(slotId, symbol) {
    const clean = normalizeInputSymbol(symbol);
    const slots = getActiveSlots();
    const target = slots.find((s) => s.id === slotId);
    if (!target || !clean) return;
    target.symbol = clean;
    saveGroups();
    renderStocksGrid();
    fetchStockQuotes();
  }

  function removeSlot(slotId) {
    const group = getActiveGroup();
    group.slots = group.slots.filter((s) => s.id !== slotId);
    saveGroups();
    renderStocksGrid();
  }

  function applySimulatedTicks(symbols) {
    const defaults = {
      "^TWII": { name: "台灣加權指數", price: 40963.46, step: 15.0 },
      "^TWOII": { name: "上櫃指數 OTC", price: 300.04, step: 0.45 },
      "TXF=F": { name: "台指期", price: 39477, step: 12.0 },
      "NQ=F": { name: "小納指期貨", price: 26925.0, step: 8.5 },
      "BTC-USD": { name: "比特幣", price: 44034.21, step: 25.0 },
      "GC=F": { name: "黃金期貨", price: 3820.1, step: 1.5 },
      "BZ=F": { name: "布蘭特原油期貨", price: 91.63, step: 0.08 },
      "TWD=X": { name: "美金匯率", price: 32.975, step: 0.015 },
      "2330.TW": { name: "台積電", price: 2260.0, step: 5.0 },
      "2317.TW": { name: "鴻海", price: 223.0, step: 0.5 },
      "2454.TW": { name: "聯發科", price: 3850.0, step: 5.0 },
      "0050.TW": { name: "元大台灣50", price: 96.4, step: 0.25 },
    };

    const result = {};
    symbols.forEach((sym) => {
      const existing = quotesMap[sym];
      const baseInfo = defaults[sym] || {
        name: catalog.find((c) => c.symbol === sym)?.name || sym,
        price: 100.0,
        step: 0.5,
      };
      const basePrice = existing && existing.ok ? existing.price : baseInfo.price;
      const prevClose = existing && existing.ok ? existing.previousClose : baseInfo.price * 0.995;
      const delta = (Math.random() - 0.49) * baseInfo.step * 2;
      const nextPrice = Math.max(0.01, Number((basePrice + delta).toFixed(sym === "TWD=X" ? 3 : 2)));
      const change = nextPrice - prevClose;
      const changePct = prevClose ? (change / prevClose) * 100 : 0;

      const prevSpark =
        existing && Array.isArray(existing.sparkline) && existing.sparkline.length > 0
          ? [...existing.sparkline.slice(-39), nextPrice]
          : [prevClose, basePrice, nextPrice];

      result[sym] = {
        ...(existing || {}),
        symbol: sym,
        name: (existing && existing.name) || baseInfo.name,
        market: (existing && existing.market) || (sym.endsWith(".TWO") ? "上櫃" : "上市"),
        price: nextPrice,
        previousClose: prevClose,
        change,
        changePercent: changePct,
        open: (existing && existing.open) || prevClose,
        high: Math.max((existing && existing.high) || nextPrice, nextPrice),
        low: Math.min((existing && existing.low) || nextPrice, nextPrice),
        volume: ((existing && existing.volume) || 12500000) + Math.floor(Math.random() * 50000),
        marketState: "REGULAR",
        sparkline: prevSpark,
        ok: true,
      };
    });
    return result;
  }

  function updateSyncDisplay() {
    lastSyncText.textContent = `指標：${lastMacroTime} · 個股：${lastStockTime}`;
    tickCounter.textContent = `已更新 ${tickCount} 次`;
  }

  function mergeQuotes(quotes) {
    Object.entries(quotes).forEach(([reqSym, q]) => {
      quotesMap[reqSym] = q;
      if (q && q.symbol && q.symbol !== reqSym) {
        quotesMap[q.symbol] = q;
      }
    });
  }

  function getActiveMacroSymbols() {
    let list = [...MACRO_SYMBOLS];
    if (isAsiaOpen) list = list.concat(ASIA_SYMBOLS);
    if (isUsOpen) list = list.concat(US_SYMBOLS);
    return list;
  }

  // 每 5 秒拉取上方關鍵指標（若展開亞洲市場則一併同步；美股市場獨立每 1 秒極速更新）
  async function fetchMacroQuotes() {
    if (isFetchingMacro) return;
    const targetMacros = isAsiaOpen ? [...MACRO_SYMBOLS, ...ASIA_SYMBOLS] : MACRO_SYMBOLS;

    if (isSimMode) {
      const simQuotes = applySimulatedTicks(targetMacros);
      mergeQuotes(simQuotes);
      targetMacros.forEach((sym) => updateMacroCard(sym, quotesMap[sym]));
      lastMacroTime = formatTime();
      tickCount += 1;
      updateSyncDisplay();
      return;
    }

    isFetchingMacro = true;
    try {
      const url = `/api/quotes?symbols=${encodeURIComponent(targetMacros.join(","))}&_t=${Date.now()}`;
      const resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (!data.ok) throw new Error("API error");

      const quotes = data.quotes || {};
      const okCount = Object.values(quotes).filter((q) => q && q.ok).length;

      if (okCount === 0) {
        liveStatusPill.classList.add("error");
        liveLabel.textContent = "無法取得外部報價";
        showNotice("目前無法連線至外部報價來源。你仍可點擊右上角「模擬跳動」預覽更新介面。");
      } else {
        liveStatusPill.classList.remove("error");
        liveLabel.textContent = isAutoRefresh ? "即時連線 · 指標5秒 / 個股1秒" : "已暫停自動更新";
        showNotice("");
      }

      mergeQuotes(quotes);
      targetMacros.forEach((sym) => updateMacroCard(sym, quotesMap[sym]));
      lastMacroTime = formatTime();
      tickCount += 1;
      updateSyncDisplay();
    } catch (err) {
      liveStatusPill.classList.add("error");
      liveLabel.textContent = "連線異常";
      showNotice(`關鍵指標更新失敗：${err.message}。請確認後端 server.py 正在執行。`);
    } finally {
      isFetchingMacro = false;
    }
  }

  // 每 1 秒拉取目前群組的台股自選個股（最多 100 檔）；動能交易模式則即時更新動能清單報價
  async function fetchStockQuotes() {
    if (isVolumeRankMode || isInstMode || isFetchingStocks) return;

    if (isMomentumMode) {
      if (isMomentumCollapsed || !momentumData || !momentumData.ok || !Array.isArray(momentumData.items) || momentumData.items.length === 0) {
        return;
      }
      const momSyms = momentumData.items.map((x) => x.symbol).filter(Boolean).slice(0, 80);
      if (momSyms.length === 0) return;
      isFetchingStocks = true;
      try {
        const url = `/api/quotes?symbols=${encodeURIComponent(momSyms.join(","))}&_t=${Date.now()}`;
        const resp = await fetch(url, { cache: "no-store" });
        if (!resp.ok) return;
        const data = await resp.json();
        if (!data.ok || !data.quotes) return;
        mergeQuotes(data.quotes);
        momentumData.items.forEach((it) => {
          const q = data.quotes[it.symbol];
          if (!q || !q.ok) return;
          it.price = q.price;
          it.change = q.change;
          it.changePercent = q.changePercent;
          it.isLimitUp = !!q.isLimitUp;
          it.isLimitDown = !!q.isLimitDown;
          const tr = stocksGrid.querySelector(`tr[data-symbol="${CSS.escape(it.symbol)}"]`);
          if (!tr) return;
          const trend = q.change > 0 ? 1 : q.change < 0 ? -1 : 0;
          const sign = q.change > 0 ? "+" : "";
          const pCell = tr.querySelector("[data-mom-price]");
          const cCell = tr.querySelector("[data-mom-chg]");
          if (pCell) {
            pCell.textContent = formatNum(q.price, 2);
            pCell.classList.remove("is-up", "is-down");
            if (trend > 0) pCell.classList.add("is-up");
            else if (trend < 0) pCell.classList.add("is-down");
          }
          if (cCell) {
            cCell.textContent = `${sign}${formatNum(q.changePercent, 2)}%`;
            cCell.classList.remove("is-up", "is-down");
            if (trend > 0) cCell.classList.add("is-up");
            else if (trend < 0) cCell.classList.add("is-down");
          }
          tr.classList.toggle("is-limit-up", !!q.isLimitUp);
          tr.classList.toggle("is-limit-down", !!q.isLimitDown);
        });
        lastStockTime = formatTime();
        updateSyncDisplay();
      } catch (_) {
      } finally {
        isFetchingStocks = false;
      }
      return;
    }

    const stockSymbols = getActiveSlots().map((s) => s.symbol).filter(Boolean);
    if (stockSymbols.length === 0) return;

    if (isSimMode) {
      const simQuotes = applySimulatedTicks(stockSymbols);
      mergeQuotes(simQuotes);
      const nodes = stocksGrid.querySelectorAll("[data-symbol]");
      nodes.forEach((node) => {
        const sym = node.dataset.symbol;
        if (quotesMap[sym]) updateStockCardDom(node, quotesMap[sym], true);
      });
      lastStockTime = formatTime();
      tickCount += 1;
      updateSyncDisplay();
      return;
    }

    isFetchingStocks = true;
    try {
      const url = `/api/quotes?symbols=${encodeURIComponent(stockSymbols.join(","))}&_t=${Date.now()}`;
      const resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (!data.ok) throw new Error("API error");

      const quotes = data.quotes || {};
      mergeQuotes(quotes);

      const nodes = stocksGrid.querySelectorAll("[data-symbol]");
      nodes.forEach((node) => {
        const sym = node.dataset.symbol;
        if (quotesMap[sym]) {
          updateStockCardDom(node, quotesMap[sym], true);
        }
      });

      lastStockTime = formatTime();
      tickCount += 1;
      updateSyncDisplay();
    } catch (err) {
      liveStatusPill.classList.add("error");
      liveLabel.textContent = "連線異常";
      showNotice(`個股報價更新失敗：${err.message}。請確認後端 server.py 正在執行。`);
    } finally {
      isFetchingStocks = false;
    }
  }

  // 拉取真實當日分時走勢曲線（每 30 秒同步一次，切換群組或新增個股時立即觸發）
  async function fetchIntradayCurves() {
    const stockSymbols = getActiveSlots().map((s) => s.symbol).filter(Boolean).slice(0, 50);
    const activeMacros = getActiveMacroSymbols();
    const allSyms = [...activeMacros, ...stockSymbols];
    if (allSyms.length === 0) return;

    try {
      const url = `/api/intraday?symbols=${encodeURIComponent(allSyms.join(","))}&_t=${Date.now()}`;
      const resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (!data.ok || !data.series) return;

      Object.entries(data.series).forEach(([sym, pts]) => {
        if (Array.isArray(pts) && pts.length >= 2) {
          intradayMap[sym] = pts;
        }
      });

      // 立即重繪目前已載入的曲線
      activeMacros.forEach((sym) => {
        if (quotesMap[sym]) updateMacroCard(sym, quotesMap[sym]);
      });
      const nodes = stocksGrid.querySelectorAll("[data-symbol]");
      nodes.forEach((node) => {
        const sym = node.dataset.symbol;
        if (quotesMap[sym]) updateStockCardDom(node, quotesMap[sym], false);
      });
    } catch (_) {}
  }

  // 美股三大指數獨立每 1 秒極速更新（道瓊 / 納斯達克 / 費城半導體，CNBC 0 秒延遲）
  async function fetchUsQuotes() {
    if (!isUsOpen || isFetchingUs) return;
    if (isSimMode) {
      const simQuotes = applySimulatedTicks(US_SYMBOLS);
      mergeQuotes(simQuotes);
      US_SYMBOLS.forEach((sym) => updateMacroCard(sym, quotesMap[sym]));
      return;
    }
    isFetchingUs = true;
    try {
      const url = `/api/quotes?symbols=${encodeURIComponent(US_SYMBOLS.join(","))}&_t=${Date.now()}`;
      const resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (!data.ok || !data.quotes) return;
      mergeQuotes(data.quotes);
      US_SYMBOLS.forEach((sym) => updateMacroCard(sym, quotesMap[sym]));
    } catch (_) {
    } finally {
      isFetchingUs = false;
    }
  }

  function fetchAllQuotes() {
    fetchMacroQuotes();
    fetchUsQuotes();
    fetchStockQuotes();
  }

  let searchReqSeq = 0;

  function showDropdownMatches(matches) {
    if (!matches || matches.length === 0) {
      searchDropdown.classList.add("hidden");
      return;
    }
    searchDropdown.innerHTML = "";
    matches.slice(0, 14).forEach((item) => {
      const row = document.createElement("div");
      row.className = "dropdown-item";
      row.setAttribute("role", "option");
      const sec = item.sector || item.market || "";
      row.innerHTML = `
        <div class="dropdown-left">
          <span class="dropdown-code mono">${item.code}</span>
          <span class="dropdown-name">${item.name}</span>
        </div>
        <span class="dropdown-meta">${item.market} · ${sec}</span>
      `;
      row.addEventListener("mousedown", (e) => {
        e.preventDefault();
        addSlot(item.symbol);
        searchInput.value = "";
        searchDropdown.classList.add("hidden");
      });
      searchDropdown.appendChild(row);
    });
    searchDropdown.classList.remove("hidden");
  }

  function renderSearchDropdown(query) {
    const q = (query || "").trim();
    // 若使用者輸入多個以空白/逗號隔開的代號，不干擾批次輸入
    if (/[\s,，、;；]/.test(q)) {
      searchDropdown.classList.add("hidden");
      return;
    }
    const qNorm = normZh(q);
    let matches = [];

    if (!q) {
      matches = catalog.slice(0, 15);
    } else {
      const exact = [];
      const prefix = [];
      const partial = [];
      for (let i = 0; i < catalog.length; i++) {
        const item = catalog[i];
        const codeU = normZh(item.code);
        const nameN = normZh(item.name);
        const secN = normZh(item.sector);
        if (codeU === qNorm || nameN === qNorm) {
          exact.push(item);
        } else if (codeU.startsWith(qNorm) || nameN.startsWith(qNorm)) {
          prefix.push(item);
        } else if (
          codeU.includes(qNorm) ||
          nameN.includes(qNorm) ||
          (secN && secN.includes(qNorm))
        ) {
          partial.push(item);
        }
      }
      matches = [...exact, ...prefix, ...partial];
    }

    if (q && /^[0-9][0-9A-Z]{2,6}$/.test(qNorm) && !matches.some((m) => normZh(m.code) === qNorm)) {
      matches = [
        ...matches,
        { code: qNorm, symbol: `${qNorm}.TW`, name: `直接查詢 ${qNorm} (上市)`, market: "上市", sector: "自訂" },
        { code: qNorm, symbol: `${qNorm}.TWO`, name: `直接查詢 ${qNorm} (上櫃)`, market: "上櫃", sector: "自訂" },
      ];
    }

    if (matches.length > 0) {
      showDropdownMatches(matches);
      return;
    }

    // 若本地目錄尚未完全載入或查無結果，向後端 /api/search 即時補查
    if (q) {
      const seq = ++searchReqSeq;
      fetch(`/api/search?q=${encodeURIComponent(q)}`)
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (seq !== searchReqSeq) return;
          if (data && data.ok && Array.isArray(data.results) && data.results.length > 0) {
            showDropdownMatches(data.results);
          } else {
            searchDropdown.classList.add("hidden");
          }
        })
        .catch(() => {});
    } else {
      searchDropdown.classList.add("hidden");
    }
  }

  // ==================== 三竹風格五檔報價彈窗 ====================
  function formatOrderbookPriceCell(price, prevClose, limitUp, limitDown, dayHigh, dayLow, side) {
    if (price === null || price === undefined || Number.isNaN(Number(price))) {
      return `<span style="color:var(--text-muted)">--</span>`;
    }
    const p = Number(price);
    const txt = formatNum(p, 2);

    // 三竹五檔慣例：委買價把 H/L 放數字左邊，委賣價把 H/L 放數字右邊
    let hlBadges = "";
    if (dayHigh !== null && dayHigh !== undefined && Number(dayHigh) > 0 && Math.abs(p - Number(dayHigh)) < 0.001) {
      hlBadges += `<span class="ob-hl-tag ob-hl-h" title="當日最高價">H</span>`;
    }
    if (dayLow !== null && dayLow !== undefined && Number(dayLow) > 0 && Math.abs(p - Number(dayLow)) < 0.001) {
      hlBadges += `<span class="ob-hl-tag ob-hl-l" title="當日最低價">L</span>`;
    }

    let priceSpan = "";
    if (limitUp !== null && limitUp !== undefined && Math.abs(p - limitUp) < 0.001) {
      priceSpan = `<span class="ob-price-badge-up">${txt}</span>`;
    } else if (limitDown !== null && limitDown !== undefined && Math.abs(p - limitDown) < 0.001) {
      priceSpan = `<span class="ob-price-badge-down">${txt}</span>`;
    } else {
      const cls = p > prevClose ? "is-up" : p < prevClose ? "is-down" : "";
      priceSpan = `<span class="${cls}">${txt}</span>`;
    }
    if (side === "bid") {
      return `<span class="ob-price-inner">${hlBadges}${priceSpan}</span>`;
    }
    return `<span class="ob-price-inner">${priceSpan}${hlBadges}</span>`;
  }

  function renderOrderbookModal(data) {
    if (!data || !data.ok) {
      obRows.innerHTML = `<div class="ob-loading">${(data && data.error) || "暫無五檔資料"}</div>`;
      return;
    }

    obCode.textContent = data.code || data.symbol;
    obTitle.textContent = data.name || data.symbol;
    const modalSector = data.sector || data.market || "上市";
    obMarket.textContent = modalSector;
    obMarket.className = "asset-tag " + getSectorTagClass(modalSector, data.market);

    const trend = data.change > 0 ? 1 : data.change < 0 ? -1 : 0;
    const sign = data.change > 0 ? "+" : "";
    const arrow = data.change > 0 ? "▲" : data.change < 0 ? "▼" : "—";

    obPrice.textContent = formatNum(data.price, 2);
    obPrice.classList.remove("is-up", "is-down");
    if (trend > 0) obPrice.classList.add("is-up");
    else if (trend < 0) obPrice.classList.add("is-down");
    const obTradeTimeEl = document.getElementById("obTradeTime");
    if (obTradeTimeEl) {
      obTradeTimeEl.textContent = (isSimMode ? formatTime() : formatTradeTime(data.tradeTimestamp)) || "--:--:--";
    }

    obChange.textContent = `${arrow} ${sign}${formatNum(data.change, 2)} (${sign}${formatNum(data.changePercent, 2)}%)`;
    obChange.classList.remove("is-up", "is-down");
    if (trend > 0) obChange.classList.add("is-up");
    else if (trend < 0) obChange.classList.add("is-down");

    obLimitUp.textContent = `漲停 ${formatNum(data.limitUp, 2)}`;
    obLimitDown.textContent = `跌停 ${formatNum(data.limitDown, 2)}`;
    obOpen.textContent = formatNum(data.open, 2);
    obHigh.textContent = formatNum(data.high, 2);
    obLow.textContent = formatNum(data.low, 2);

    const highHitLimitUp =
      data.limitUp !== null &&
      data.limitUp !== undefined &&
      data.limitUp > 0 &&
      data.high !== null &&
      data.high !== undefined &&
      Number(data.high) >= Number(data.limitUp) - 0.001;
    const lowHitLimitDown =
      data.limitDown !== null &&
      data.limitDown !== undefined &&
      data.limitDown > 0 &&
      data.low !== null &&
      data.low !== undefined &&
      Number(data.low) <= Number(data.limitDown) + 0.001;

    obHigh.classList.toggle("hl-limit-up", highHitLimitUp);
    obLow.classList.toggle("hl-limit-down", lowHitLimitDown);

    const priceHitUp =
      data.limitUp !== null &&
      data.limitUp !== undefined &&
      data.limitUp > 0 &&
      Number(data.price) >= Number(data.limitUp) - 0.001;
    const priceHitDown =
      data.limitDown !== null &&
      data.limitDown !== undefined &&
      data.limitDown > 0 &&
      Number(data.price) <= Number(data.limitDown) + 0.001;
    obPrice.classList.toggle("price-limit-pill-up", priceHitUp);
    obPrice.classList.toggle("price-limit-pill-down", priceHitDown);
    obPrev.textContent = formatNum(data.previousClose, 2);
    if (obAvg) {
      obAvg.textContent = data.avgPrice !== null && data.avgPrice !== undefined ? formatNum(data.avgPrice, 2) : "--";
    }
    obVol.textContent = data.volumeLots !== null && data.volumeLots !== undefined
      ? `${Number(data.volumeLots).toLocaleString("en-US")} 張`
      : "--";
    if (obSingleVol) {
      obSingleVol.textContent = data.singleVolumeLots !== null && data.singleVolumeLots !== undefined
        ? `${Number(data.singleVolumeLots).toLocaleString("en-US")} 張`
        : "--";
    }

    const levels = Array.isArray(data.orderbook) ? data.orderbook : [];
    const maxVol = Math.max(
      1,
      ...levels.map((r) => Math.max(r.bidVol || 0, r.askVol || 0))
    );

    const nextBidMap = {};
    const nextAskMap = {};
    const nowMs = Date.now();

    obRows.innerHTML = levels
      .map((row) => {
        const bidPct = Math.min(100, Math.round(((row.bidVol || 0) / maxVol) * 100));
        const askPct = Math.min(100, Math.round(((row.askVol || 0) / maxVol) * 100));
        const bidVolTxt = row.bidVol ? Number(row.bidVol).toLocaleString("en-US") : "--";
        const askVolTxt = row.askVol ? Number(row.askVol).toLocaleString("en-US") : "--";
        const bidPriceHtml = formatOrderbookPriceCell(row.bid, data.previousClose, data.limitUp, data.limitDown, data.high, data.low, "bid");
        const askPriceHtml = formatOrderbookPriceCell(row.ask, data.previousClose, data.limitUp, data.limitDown, data.high, data.low, "ask");

        // 三竹風格：以同價位比對前一秒委買／委賣張數增減 (+/-)
        const bpKey = row.bid !== null && row.bid !== undefined ? String(row.bid) : "";
        const apKey = row.ask !== null && row.ask !== undefined ? String(row.ask) : "";
        let bidDiff = 0;
        let askDiff = 0;
        let bidTickCls = "";
        let askTickCls = "";

        if (bpKey) {
          nextBidMap[bpKey] = row.bidVol || 0;
          if (prevObBidVolByPrice[bpKey] !== undefined) {
            bidDiff = (row.bidVol || 0) - prevObBidVolByPrice[bpKey];
            if (bidDiff !== 0) {
              lastObBidDeltaByPrice[bpKey] = { diff: bidDiff, ts: nowMs };
              bidTickCls = bidDiff > 0 ? "tick-pos" : "tick-neg";
            }
          }
        }
        if (apKey) {
          nextAskMap[apKey] = row.askVol || 0;
          if (prevObAskVolByPrice[apKey] !== undefined) {
            askDiff = (row.askVol || 0) - prevObAskVolByPrice[apKey];
            if (askDiff !== 0) {
              lastObAskDeltaByPrice[apKey] = { diff: askDiff, ts: nowMs };
              askTickCls = askDiff > 0 ? "tick-pos" : "tick-neg";
            }
          }
        }

        // 增減數字保留顯示 4 秒，方便肉眼判讀抽單或加掛
        const savedBid = bpKey ? lastObBidDeltaByPrice[bpKey] : null;
        const showBidDiff = savedBid && nowMs - savedBid.ts < 4000 ? savedBid.diff : 0;
        const savedAsk = apKey ? lastObAskDeltaByPrice[apKey] : null;
        const showAskDiff = savedAsk && nowMs - savedAsk.ts < 4000 ? savedAsk.diff : 0;

        const bidDeltaHtml =
          showBidDiff !== 0
            ? `<span class="ob-delta ${showBidDiff > 0 ? "pos" : "neg"}">${showBidDiff > 0 ? "+" : ""}${showBidDiff}</span>`
            : "";
        const askDeltaHtml =
          showAskDiff !== 0
            ? `<span class="ob-delta ${showAskDiff > 0 ? "pos" : "neg"}">${showAskDiff > 0 ? "+" : ""}${showAskDiff}</span>`
            : "";

        return `
          <div class="ob-row mono">
            <div class="ob-vol-cell ob-vol-bid ${bidTickCls}">
              <div class="ob-depth-bar ob-depth-bid" style="width:${bidPct}%"></div>
              ${bidDeltaHtml}
              <span class="ob-vol-num">${bidVolTxt}</span>
            </div>
            <div class="ob-price-cell ob-price-bid">${bidPriceHtml}</div>
            <div class="ob-price-cell ob-price-ask">${askPriceHtml}</div>
            <div class="ob-vol-cell ob-vol-ask ${askTickCls}">
              <div class="ob-depth-bar ob-depth-ask" style="width:${askPct}%"></div>
              <span class="ob-vol-num">${askVolTxt}</span>
              ${askDeltaHtml}
            </div>
          </div>
        `;
      })
      .join("");

    prevObBidVolByPrice = nextBidMap;
    prevObAskVolByPrice = nextAskMap;

    const totalBid = data.totalBidVol || 0;
    const totalAsk = data.totalAskVol || 0;
    const sum = totalBid + totalAsk;
    const bidShare = sum > 0 ? Math.round((totalBid / sum) * 100) : 50;
    const askShare = 100 - bidShare;

    obTotalBid.textContent = `委買總量 ${totalBid.toLocaleString("en-US")} 張 (${bidShare}%)`;
    obTotalAsk.textContent = `委賣總量 ${totalAsk.toLocaleString("en-US")} 張 (${askShare}%)`;
    obRatioBid.style.width = `${bidShare}%`;
    obRatioAsk.style.width = `${askShare}%`;

    obStatusText.textContent = isSimMode ? "模擬五檔跳動中" : `資料來源：${data.source || "Yahoo 股市"}`;
    obUpdatedAt.textContent = `更新：${formatTime()}`;
  }

  function applySimulatedOrderbook(base) {
    if (!base || !base.ok) return base;
    const cloned = JSON.parse(JSON.stringify(base));
    let totalBid = 0;
    let totalAsk = 0;
    cloned.orderbook = (cloned.orderbook || []).map((row) => {
      const nextBidV = Math.max(1, (row.bidVol || 20) + Math.floor((Math.random() - 0.5) * 30));
      const nextAskV = Math.max(1, (row.askVol || 20) + Math.floor((Math.random() - 0.5) * 30));
      totalBid += nextBidV;
      totalAsk += nextAskV;
      return { ...row, bidVol: nextBidV, askVol: nextAskV };
    });
    cloned.totalBidVol = totalBid;
    cloned.totalAskVol = totalAsk;
    return cloned;
  }

  async function fetchOrderbookNow() {
    if (!activeOrderbookSymbol || isFetchingOrderbook) return;
    if (isSimMode && lastOrderbookData && lastOrderbookData.symbol === activeOrderbookSymbol) {
      lastOrderbookData = applySimulatedOrderbook(lastOrderbookData);
      renderOrderbookModal(lastOrderbookData);
      return;
    }

    isFetchingOrderbook = true;
    try {
      const url = `/api/orderbook?symbol=${encodeURIComponent(activeOrderbookSymbol)}&_t=${Date.now()}`;
      const resp = await fetch(url, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (activeOrderbookSymbol) {
        if (data.ok) lastOrderbookData = data;
        renderOrderbookModal(data);
      }
    } catch (err) {
      if (activeOrderbookSymbol && !lastOrderbookData) {
        obRows.innerHTML = `<div class="ob-loading">五檔載入失敗：${err.message}</div>`;
      }
    } finally {
      isFetchingOrderbook = false;
    }
  }

  function formatPctCell(val) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) {
      return `<span style="color:var(--text-muted)">--</span>`;
    }
    const n = Number(val);
    const cls = n > 0 ? "is-up" : n < 0 ? "is-down" : "";
    const sign = n > 0 ? "+" : "";
    return `<span class="${cls}">${sign}${n.toFixed(2)}%</span>`;
  }

  function renderEpsPanel(data) {
    if (!data || !data.ok) {
      obPanelEps.innerHTML = `<div class="ob-loading">無法取得 EPS 資料</div>`;
      return;
    }
    if (data.isEtf || !data.eps || data.eps.length === 0) {
      obPanelEps.innerHTML = `<div class="ob-loading">${data.message || "此標的暫無近 8 季 EPS 資料"}</div>`;
      return;
    }

    const rows = data.eps;
    const maxAbs = Math.max(0.1, ...rows.map((r) => Math.abs(r.eps || 0)));
    const barsHtml = rows
      .map((r) => {
        const pct = Math.max(6, Math.round((Math.abs(r.eps) / maxAbs) * 100));
        const shortQ = r.quarter.replace(/^20/, "");
        return `
          <div class="fund-bar-col">
            <span class="fund-bar-val mono">${r.eps.toFixed(2)}</span>
            <div class="fund-bar-fill ${r.eps < 0 ? "neg" : ""}" style="height:${pct}%"></div>
            <span class="fund-bar-lbl mono">${shortQ}</span>
          </div>
        `;
      })
      .join("");

    const ttmText = data.ttmEps !== null && data.ttmEps !== undefined ? `${data.ttmEps.toFixed(2)} 元` : "--";
    const latest = rows[rows.length - 1];
    const latestGmText =
      latest.grossMargin !== null && latest.grossMargin !== undefined
        ? `${Number(latest.grossMargin).toFixed(2)}%`
        : "--";
    const tableRows = [...rows]
      .reverse()
      .map(
        (r) => {
          const gmTxt =
            r.grossMargin !== null && r.grossMargin !== undefined
              ? `${Number(r.grossMargin).toFixed(2)}%`
              : "--";
          return `
        <tr>
          <td class="mono" style="font-weight:600">${r.quarter}</td>
          <td class="num mono" style="font-weight:700">${r.eps.toFixed(2)} 元</td>
          <td class="num mono" style="color:var(--accent);font-weight:600">${gmTxt}</td>
          <td class="num mono">${formatPctCell(r.qoq)}</td>
          <td class="num mono">${formatPctCell(r.yoy)}</td>
        </tr>
      `;
        }
      )
      .join("");

    obPanelEps.innerHTML = `
      <div class="fund-summary-bar">
        <span>最新（${latest.quarter}）：<strong class="mono">${latest.eps.toFixed(2)} 元</strong> · 毛利率 <strong class="mono" style="color:var(--accent)">${latestGmText}</strong></span>
        <span>近 4 季累計：<strong class="mono" style="color:var(--accent)">${ttmText}</strong></span>
      </div>
      <div class="fund-bars">${barsHtml}</div>
      <table class="fund-table">
        <thead>
          <tr>
            <th>季度</th>
            <th class="num">單季 EPS</th>
            <th class="num">毛利率</th>
            <th class="num">季增率 QoQ</th>
            <th class="num">年增率 YoY</th>
          </tr>
        </thead>
        <tbody>${tableRows}</tbody>
      </table>
    `;
  }

  function renderRevenuePanel(data) {
    if (!data || !data.ok) {
      obPanelRevenue.innerHTML = `<div class="ob-loading">無法取得月營收資料</div>`;
      return;
    }
    if (data.isEtf || !data.revenues || data.revenues.length === 0) {
      obPanelRevenue.innerHTML = `<div class="ob-loading">${data.message || "此標的暫無月營收資料"}</div>`;
      return;
    }

    const rows = data.revenues;
    const maxRev = Math.max(0.01, ...rows.map((r) => r.revenueBillion || 0));
    const barsHtml = rows
      .map((r) => {
        const pct = Math.max(6, Math.round(((r.revenueBillion || 0) / maxRev) * 100));
        const shortM = r.ym.slice(2);
        return `
          <div class="fund-bar-col">
            <span class="fund-bar-val mono">${r.revenueBillion.toFixed(1)}</span>
            <div class="fund-bar-fill" style="height:${pct}%"></div>
            <span class="fund-bar-lbl mono">${shortM}</span>
          </div>
        `;
      })
      .join("");

    const latest = rows[rows.length - 1];
    const tableRows = [...rows]
      .reverse()
      .map(
        (r) => `
        <tr>
          <td class="mono" style="font-weight:600">${r.ym}</td>
          <td class="num mono" style="font-weight:700">${formatNum(r.revenueBillion, 2)} 億</td>
          <td class="num mono">${formatPctCell(r.mom)}</td>
          <td class="num mono">${formatPctCell(r.yoy)}</td>
        </tr>
      `
      )
      .join("");

    obPanelRevenue.innerHTML = `
      <div class="fund-summary-bar">
        <span>最新月營收（${latest.ym}）：<strong class="mono">${formatNum(latest.revenueBillion, 2)} 億</strong></span>
        <span>年增率 YoY：<strong class="mono">${formatPctCell(latest.yoy)}</strong></span>
      </div>
      <div class="fund-bars">${barsHtml}</div>
      <table class="fund-table">
        <thead>
          <tr>
            <th>月份</th>
            <th class="num">單月營收（億元）</th>
            <th class="num">月增率 MoM</th>
            <th class="num">年增率 YoY</th>
          </tr>
        </thead>
        <tbody>${tableRows}</tbody>
      </table>
    `;
  }

  async function loadFundamentalsForSymbol(symbol) {
    if (!symbol) return;
    if (fundamentalsCache[symbol]) {
      renderEpsPanel(fundamentalsCache[symbol]);
      renderRevenuePanel(fundamentalsCache[symbol]);
      return;
    }
    obPanelEps.innerHTML = `<div class="ob-loading">載入近 8 季 EPS 中...</div>`;
    obPanelRevenue.innerHTML = `<div class="ob-loading">載入近 12 個月營收中...</div>`;
    try {
      const resp = await fetch(`/api/fundamentals?symbol=${encodeURIComponent(symbol)}`);
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (data.ok) {
        fundamentalsCache[symbol] = data;
      }
      if (activeOrderbookSymbol === symbol) {
        renderEpsPanel(data);
        renderRevenuePanel(data);
      }
    } catch (err) {
      if (activeOrderbookSymbol === symbol) {
        obPanelEps.innerHTML = `<div class="ob-loading">EPS 載入失敗：${err.message}</div>`;
        obPanelRevenue.innerHTML = `<div class="ob-loading">月營收載入失敗：${err.message}</div>`;
      }
    }
  }

  function renderStockChipsPanel(data) {
    if (!data || !data.ok) {
      obPanelChips.innerHTML = `<div class="ob-loading">無法取得個股籌碼資料</div>`;
      return;
    }

    const inst = data.instLatest;
    const margin = data.marginLatest;
    const sbl = data.sbl;

    let html = "";

    // 1. 三大法人買賣超（張）
    html += `
      <div class="chips-section-title">
        <span>三大法人買賣超（張）</span>
        <span class="badge-subtle mono">${inst ? inst.date : "--"}</span>
      </div>
    `;
    if (inst) {
      const instRows = (data.instHistory || [])
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.date}</td>
            <td class="num mono">${formatSignedNum(r.foreign, 0)}</td>
            <td class="num mono">${formatSignedNum(r.trust, 0)}</td>
            <td class="num mono">${formatSignedNum(r.dealer, 0)}</td>
            <td class="num mono" style="font-weight:700">${formatSignedNum(r.total, 0)}</td>
          </tr>
        `
        )
        .join("");

      html += `
        <div class="chips-kpi-grid">
          <div class="chips-kpi">
            <span class="chips-kpi-lbl">外資</span>
            <span class="chips-kpi-val mono">${formatSignedNum(inst.foreign, 0, "張")}</span>
          </div>
          <div class="chips-kpi">
            <span class="chips-kpi-lbl">投信</span>
            <span class="chips-kpi-val mono">${formatSignedNum(inst.trust, 0, "張")}</span>
          </div>
          <div class="chips-kpi">
            <span class="chips-kpi-lbl">自營商</span>
            <span class="chips-kpi-val mono">${formatSignedNum(inst.dealer, 0, "張")}</span>
          </div>
          <div class="chips-kpi">
            <span class="chips-kpi-lbl">合計</span>
            <span class="chips-kpi-val mono">${formatSignedNum(inst.total, 0, "張")}</span>
          </div>
        </div>
        <table class="fund-table">
          <thead>
            <tr>
              <th>日期</th>
              <th class="num">外資</th>
              <th class="num">投信</th>
              <th class="num">自營商</th>
              <th class="num">合計 (張)</th>
            </tr>
          </thead>
          <tbody>${instRows}</tbody>
        </table>
      `;
    } else {
      html += `<div class="ob-loading" style="padding:12px 0">暫無三大法人買賣超資料</div>`;
    }

    // 2. 融資增減 / 融券增減 / 借券買賣餘量（張）
    const creditDate = (margin && margin.date) || data.sblDate || "--";
    html += `
      <div class="chips-section-title" style="margin-top:16px">
        <span>融資 / 融券增減 ＆ 借券賣出餘量（張）</span>
        <span class="badge-subtle mono">${creditDate}</span>
      </div>
      <div class="chips-kpi-grid">
        <div class="chips-kpi">
          <span class="chips-kpi-lbl">融資增減</span>
          <span class="chips-kpi-val mono">${margin ? formatSignedNum(margin.marginDiff, 0, "張") : "--"}</span>
          <span class="chips-kpi-sub mono">餘額 ${margin ? formatNum(margin.marginBalance, 0) + "張" : "--"}</span>
        </div>
        <div class="chips-kpi">
          <span class="chips-kpi-lbl">融券增減</span>
          <span class="chips-kpi-val mono">${margin ? formatSignedNum(margin.shortDiff, 0, "張") : "--"}</span>
          <span class="chips-kpi-sub mono">餘額 ${margin ? formatNum(margin.shortBalance, 0) + "張" : "--"}</span>
        </div>
        <div class="chips-kpi">
          <span class="chips-kpi-lbl">借券賣出 / 還券</span>
          <span class="chips-kpi-val mono">${sbl ? formatNum(sbl.sell, 0) + " / " + formatNum(sbl.return, 0) : "--"}</span>
          <span class="chips-kpi-sub mono">當日賣出 / 還券張數</span>
        </div>
        <div class="chips-kpi">
          <span class="chips-kpi-lbl">借券賣出餘量</span>
          <span class="chips-kpi-val mono">${sbl ? formatNum(sbl.balance, 0) + "張" : "--"}</span>
          <span class="chips-kpi-sub mono">增減 ${sbl ? formatSignedNum(sbl.diff, 0, "張") : "--"}</span>
        </div>
      </div>
    `;

    if (data.marginHistory && data.marginHistory.length > 0) {
      const mRows = data.marginHistory
        .map(
          (r) => `
          <tr>
            <td class="mono">${r.date}</td>
            <td class="num mono">${formatSignedNum(r.marginDiff, 0)}</td>
            <td class="num mono">${formatNum(r.marginBalance, 0)}</td>
            <td class="num mono">${formatSignedNum(r.shortDiff, 0)}</td>
            <td class="num mono">${formatNum(r.shortBalance, 0)}</td>
          </tr>
        `
        )
        .join("");

      html += `
        <table class="fund-table">
          <thead>
            <tr>
              <th>日期</th>
              <th class="num">融資增減</th>
              <th class="num">融資餘額</th>
              <th class="num">融券增減</th>
              <th class="num">融券餘額</th>
            </tr>
          </thead>
          <tbody>${mRows}</tbody>
        </table>
      `;
    }

    obPanelChips.innerHTML = html;
  }

  async function loadStockChipsForSymbol(symbol) {
    if (!symbol) return;
    if (stockChipsCache[symbol]) {
      renderStockChipsPanel(stockChipsCache[symbol]);
      return;
    }
    if (inFlightChipsSymbol === symbol) return;
    inFlightChipsSymbol = symbol;
    obPanelChips.innerHTML = `<div class="ob-loading">載入個股三大法人、資券與借券餘量中...</div>`;
    try {
      const resp = await fetch(`/api/stock-chips?symbol=${encodeURIComponent(symbol)}&_t=${Date.now()}`, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (data.ok) stockChipsCache[symbol] = data;
      if (activeOrderbookSymbol === symbol) {
        renderStockChipsPanel(data);
      }
    } catch (err) {
      if (activeOrderbookSymbol === symbol) {
        obPanelChips.innerHTML = `<div class="ob-loading">籌碼資料載入失敗：${err.message}</div>`;
      }
    } finally {
      if (inFlightChipsSymbol === symbol) inFlightChipsSymbol = null;
    }
  }

  function buildDailyKlineSVG(candles) {
    if (!Array.isArray(candles) || candles.length < 2) return { svg: "", meta: null };
    const w = 520;
    const h = 152;
    const priceH = 112;
    const volTop = 122;
    const volH = 24;
    const padX = 6;
    const padY = 6;

    const allP = [];
    let maxVol = 1;
    candles.forEach((b) => {
      allP.push(b.h, b.l);
      if (b.ma5 !== null && b.ma5 !== undefined) allP.push(b.ma5);
      if (b.ma20 !== null && b.ma20 !== undefined) allP.push(b.ma20);
      if (b.v > maxVol) maxVol = b.v;
    });
    const minP = Math.min(...allP);
    const maxP = Math.max(...allP);
    const rangeP = maxP - minP || 1;
    const toY = (val) => padY + (1 - (val - minP) / rangeP) * (priceH - padY * 2);

    const stepX = (w - padX * 2) / candles.length;
    const bodyW = Math.max(3, Math.min(8, stepX * 0.65));

    let candlesSvg = "";
    let volsSvg = "";
    const ma5Pts = [];
    const ma20Pts = [];

    candles.forEach((b, i) => {
      const cx = padX + i * stepX + stepX / 2;
      const isUp = b.c >= b.o;
      const color = isUp ? "var(--up)" : "var(--down)";
      const yH = toY(b.h);
      const yL = toY(b.l);
      const yO = toY(b.o);
      const yC = toY(b.c);
      const bodyTop = Math.min(yO, yC);
      const bodyHeight = Math.max(1.5, Math.abs(yC - yO));

      candlesSvg += `
        <line x1="${cx.toFixed(1)}" y1="${yH.toFixed(1)}" x2="${cx.toFixed(1)}" y2="${yL.toFixed(1)}" stroke="${color}" stroke-width="1" />
        <rect x="${(cx - bodyW / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${bodyW.toFixed(1)}" height="${bodyHeight.toFixed(1)}" fill="${color}" rx="0.8" />
      `;

      const vh = Math.max(1, (b.v / maxVol) * volH);
      volsSvg += `<rect x="${(cx - bodyW / 2).toFixed(1)}" y="${(volTop + volH - vh).toFixed(1)}" width="${bodyW.toFixed(1)}" height="${vh.toFixed(1)}" fill="${color}" fill-opacity="0.45" />`;

      if (b.ma5 !== null && b.ma5 !== undefined) ma5Pts.push(`${cx.toFixed(1)},${toY(b.ma5).toFixed(1)}`);
      if (b.ma20 !== null && b.ma20 !== undefined) ma20Pts.push(`${cx.toFixed(1)},${toY(b.ma20).toFixed(1)}`);
    });

    const ma5Svg = ma5Pts.length > 1 ? `<polyline points="${ma5Pts.join(" ")}" fill="none" stroke="#facc15" stroke-width="1.4" />` : "";
    const ma20Svg = ma20Pts.length > 1 ? `<polyline points="${ma20Pts.join(" ")}" fill="none" stroke="#38bdf8" stroke-width="1.4" />` : "";

    const svg = `
      <svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true">
        <line x1="0" y1="${priceH + 4}" x2="${w}" y2="${priceH + 4}" stroke="rgba(148,163,184,0.14)" stroke-width="1" />
        ${volsSvg}
        ${candlesSvg}
        ${ma20Svg}
        ${ma5Svg}
      </svg>
    `;
    return { svg, meta: { w, h, priceH, padX, padY, minP, maxP, rangeP, stepX } };
  }

  function formatKlineReadoutHtml(candles, idx, decimals = 2) {
    const b = candles[idx];
    if (!b) return "";
    const prevC = idx > 0 ? candles[idx - 1].c : b.o;
    const chg = b.c - prevC;
    const chgPct = prevC ? (chg / prevC) * 100 : 0;
    const cls = chg > 0 ? "is-up" : chg < 0 ? "is-down" : "";
    const sign = chg > 0 ? "+" : "";
    const volHtml = b.v && b.v > 0 ? `<span class="kr-item">量<b>${Math.round(b.v).toLocaleString("en-US")}</b></span>` : "";
    return `
      <span class="kr-date">${b.date}</span>
      <span class="kr-item">開<b>${formatNum(b.o, decimals)}</b></span>
      <span class="kr-item">高<b class="is-up">${formatNum(b.h, decimals)}</b></span>
      <span class="kr-item">低<b class="is-down">${formatNum(b.l, decimals)}</b></span>
      <span class="kr-item">收<b class="${cls}">${formatNum(b.c, decimals)} (${sign}${chgPct.toFixed(2)}%)</b></span>
      ${volHtml}
      ${b.ma5 !== null && b.ma5 !== undefined ? `<span class="kr-item" style="color:#facc15">MA5 <b>${formatNum(b.ma5, decimals)}</b></span>` : ""}
      ${b.ma20 !== null && b.ma20 !== undefined ? `<span class="kr-item" style="color:#38bdf8">MA20 <b>${formatNum(b.ma20, decimals)}</b></span>` : ""}
    `;
  }

  function setupInteractiveKline(wrap, readoutEl, rangeEl, resetBtn, allCandles, decimals = 2) {
    if (!wrap || !Array.isArray(allCandles) || allCandles.length < 2) return;

    const total = allCandles.length;
    let viewSize = Math.min(45, total);
    let viewEnd = total; // exclusive end index
    let currentSlice = [];
    let currentMeta = null;

    let isDragging = false;
    let dragStartX = 0;
    let dragStartEnd = viewEnd;

    const svgHolder = document.createElement("div");
    svgHolder.className = "kline-svg-holder";
    const crossV = document.createElement("div");
    crossV.className = "kline-cross-v hidden";
    const crossH = document.createElement("div");
    crossH.className = "kline-cross-h hidden";
    const crossDot = document.createElement("div");
    crossDot.className = "kline-cross-dot hidden";
    const priceTag = document.createElement("div");
    priceTag.className = "kline-price-tag mono hidden";
    const tooltip = document.createElement("div");
    tooltip.className = "kline-tooltip mono hidden";

    wrap.innerHTML = "";
    wrap.appendChild(svgHolder);
    wrap.appendChild(crossV);
    wrap.appendChild(crossH);
    wrap.appendChild(crossDot);
    wrap.appendChild(priceTag);
    wrap.appendChild(tooltip);

    const hideCrosshair = () => {
      crossV.classList.add("hidden");
      crossH.classList.add("hidden");
      crossDot.classList.add("hidden");
      priceTag.classList.add("hidden");
      tooltip.classList.add("hidden");
      if (readoutEl && currentSlice.length > 0) {
        readoutEl.innerHTML = formatKlineReadoutHtml(currentSlice, currentSlice.length - 1, decimals);
      }
    };

    const renderSlice = () => {
      viewSize = Math.max(Math.min(18, total), Math.min(Math.min(95, total), viewSize));
      viewEnd = Math.max(viewSize, Math.min(total, viewEnd));
      const viewStart = viewEnd - viewSize;
      currentSlice = allCandles.slice(viewStart, viewEnd);
      const { svg, meta } = buildDailyKlineSVG(currentSlice);
      currentMeta = meta;
      svgHolder.innerHTML = svg;

      if (readoutEl && currentSlice.length > 0) {
        readoutEl.innerHTML = formatKlineReadoutHtml(currentSlice, currentSlice.length - 1, decimals);
      }
      if (rangeEl && currentSlice.length > 0) {
        rangeEl.textContent = `${currentSlice[0].date} ~ ${currentSlice[currentSlice.length - 1].date}`;
      }
      if (resetBtn) {
        resetBtn.classList.toggle("hidden", viewEnd >= total);
      }
    };

    const updateHoverAtClientX = (clientX) => {
      if (isDragging || !currentMeta || currentSlice.length < 2) return;
      const svgEl = svgHolder.querySelector("svg");
      const svgRect = svgEl ? svgEl.getBoundingClientRect() : wrap.getBoundingClientRect();
      const wrapRect = wrap.getBoundingClientRect();
      const relX = Math.max(0, Math.min(svgRect.width, clientX - svgRect.left));
      const svgX = (relX / (svgRect.width || 1)) * currentMeta.w;
      const lastIdx = currentSlice.length - 1;
      const rawIdx = Math.floor((svgX - currentMeta.padX) / currentMeta.stepX);
      const idx = Math.max(0, Math.min(lastIdx, rawIdx));
      const b = currentSlice[idx];
      if (!b) return;

      const cxSvg = currentMeta.padX + idx * currentMeta.stepX + currentMeta.stepX / 2;
      const cySvg =
        currentMeta.padY +
        (1 - (b.c - currentMeta.minP) / currentMeta.rangeP) * (currentMeta.priceH - currentMeta.padY * 2);

      const leftPx = (svgRect.left - wrapRect.left - wrap.clientLeft) + (cxSvg / currentMeta.w) * svgRect.width;
      const topPx = (svgRect.top - wrapRect.top - wrap.clientTop) + (cySvg / currentMeta.h) * svgRect.height;

      crossV.style.left = `${leftPx}px`;
      crossH.style.top = `${topPx}px`;
      crossDot.style.left = `${leftPx}px`;
      crossDot.style.top = `${topPx}px`;
      priceTag.style.top = `${topPx}px`;
      priceTag.textContent = formatNum(b.c, decimals);

      const globalIdx = (viewEnd - currentSlice.length) + idx;
      const prevC = globalIdx > 0 ? allCandles[globalIdx - 1].c : b.o;
      const chg = b.c - prevC;
      const chgPct = prevC ? (chg / prevC) * 100 : 0;
      const cls = chg > 0 ? "is-up" : chg < 0 ? "is-down" : "";
      const sign = chg > 0 ? "+" : "";
      const isUpBar = b.c >= b.o;
      crossDot.style.background = isUpBar ? "var(--up)" : "var(--down)";

      tooltip.innerHTML = `
        <div class="kline-tooltip-head">
          <span style="color:var(--accent)">${b.date}</span>
          <span class="${cls}">${sign}${formatNum(chg, decimals)} (${sign}${chgPct.toFixed(2)}%)</span>
        </div>
        <div class="kline-tooltip-grid">
          <div class="kline-tooltip-row"><span>開</span><b>${formatNum(b.o, decimals)}</b></div>
          <div class="kline-tooltip-row"><span>收</span><b class="${cls}">${formatNum(b.c, decimals)}</b></div>
          <div class="kline-tooltip-row"><span>高</span><b class="is-up">${formatNum(b.h, decimals)}</b></div>
          <div class="kline-tooltip-row"><span>低</span><b class="is-down">${formatNum(b.l, decimals)}</b></div>
          <div class="kline-tooltip-row"><span>量</span><b>${b.v ? Math.round(b.v).toLocaleString("en-US") : "--"}</b></div>
          <div class="kline-tooltip-row"><span style="color:#facc15">MA5</span><b>${b.ma5 != null ? formatNum(b.ma5, decimals) : "--"}</b></div>
        </div>
      `;

      if (leftPx > wrapRect.width * 0.55) {
        tooltip.style.left = "10px";
        tooltip.style.right = "auto";
      } else {
        tooltip.style.left = "auto";
        tooltip.style.right = "48px";
      }

      crossV.classList.remove("hidden");
      crossH.classList.remove("hidden");
      crossDot.classList.remove("hidden");
      priceTag.classList.remove("hidden");
      tooltip.classList.remove("hidden");

      if (readoutEl) {
        readoutEl.innerHTML = formatKlineReadoutHtml(currentSlice, idx, decimals);
      }
    };

    // 滑鼠按住左右拖曳往前看歷史 K 線
    wrap.addEventListener("mousedown", (e) => {
      if (e.button !== 0 || total <= viewSize) return;
      isDragging = true;
      dragStartX = e.clientX;
      dragStartEnd = viewEnd;
      wrap.classList.add("is-panning");
      hideCrosshair();
      e.preventDefault();
    });

    const onWindowMouseMove = (e) => {
      if (!isDragging) return;
      const rect = wrap.getBoundingClientRect();
      const pxPerBar = Math.max(4, (rect.width || 480) / viewSize);
      const deltaBars = Math.round((e.clientX - dragStartX) / pxPerBar);
      const nextEnd = Math.max(viewSize, Math.min(total, dragStartEnd - deltaBars));
      if (nextEnd !== viewEnd) {
        viewEnd = nextEnd;
        renderSlice();
      }
    };

    const onWindowMouseUp = () => {
      if (!isDragging) return;
      isDragging = false;
      wrap.classList.remove("is-panning");
    };

    window.addEventListener("mousemove", onWindowMouseMove);
    window.addEventListener("mouseup", onWindowMouseUp);

    wrap.addEventListener("mousemove", (e) => {
      if (!isDragging) updateHoverAtClientX(e.clientX);
    });
    wrap.addEventListener("mouseleave", () => {
      if (!isDragging) hideCrosshair();
    });

    // 滾輪支援左右平移或縮放 K 線根數
    wrap.addEventListener("wheel", (e) => {
      if (total <= 18) return;
      e.preventDefault();
      if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) {
        const step = e.deltaX > 0 ? 3 : -3;
        viewEnd = Math.max(viewSize, Math.min(total, viewEnd + step));
      } else {
        const step = e.deltaY > 0 ? 5 : -5;
        viewSize = Math.max(Math.min(18, total), Math.min(Math.min(95, total), viewSize + step));
      }
      renderSlice();
      hideCrosshair();
    }, { passive: false });

    // 觸控拖曳往前滑動
    wrap.addEventListener("touchstart", (e) => {
      if (e.touches && e.touches[0] && total > viewSize) {
        isDragging = true;
        dragStartX = e.touches[0].clientX;
        dragStartEnd = viewEnd;
        hideCrosshair();
      }
    }, { passive: true });
    wrap.addEventListener("touchmove", (e) => {
      if (!e.touches || !e.touches[0]) return;
      if (isDragging) {
        const rect = wrap.getBoundingClientRect();
        const pxPerBar = Math.max(4, (rect.width || 480) / viewSize);
        const deltaBars = Math.round((e.touches[0].clientX - dragStartX) / pxPerBar);
        const nextEnd = Math.max(viewSize, Math.min(total, dragStartEnd - deltaBars));
        if (nextEnd !== viewEnd) {
          viewEnd = nextEnd;
          renderSlice();
        }
      } else {
        updateHoverAtClientX(e.touches[0].clientX);
      }
    }, { passive: true });
    wrap.addEventListener("touchend", () => {
      isDragging = false;
    });

    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        viewEnd = total;
        renderSlice();
      });
    }

    renderSlice();
  }

  function renderTechnicalPanel(data) {
    const period = (data && data.period) || activeTechPeriod || "D";
    const periodBarHtml = `
      <div class="tech-period-group" role="tablist" aria-label="K線週期">
        <button type="button" class="tech-period-btn ${period === "D" ? "active" : ""}" data-tech-period="D">日K</button>
        <button type="button" class="tech-period-btn ${period === "W" ? "active" : ""}" data-tech-period="W">週K</button>
        <button type="button" class="tech-period-btn ${period === "M" ? "active" : ""}" data-tech-period="M">月K</button>
      </div>
    `;

    const bindPeriodBtns = () => {
      obPanelTech.querySelectorAll("[data-tech-period]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const nextP = btn.dataset.techPeriod;
          if (!nextP || nextP === activeTechPeriod) return;
          activeTechPeriod = nextP;
          if (activeOrderbookSymbol) {
            loadTechnicalForSymbol(activeOrderbookSymbol, nextP);
          }
        });
      });
    };

    if (!data || !data.ok) {
      obPanelTech.innerHTML = `
        <div class="tech-legend" style="margin-bottom:10px">${periodBarHtml}</div>
        <div class="ob-loading">${(data && data.error) || "無法取得技術分析資料"}</div>
      `;
      bindPeriodBtns();
      return;
    }

    const decimals = data.decimals || 2;
    const sum = data.summary || { label: "整理", tone: "flat" };
    const toneCls = sum.tone === "up" ? "is-up" : sum.tone === "down" ? "is-down" : "";
    const ma = data.ma || {};
    const kd = data.kd || {};
    const rsi = data.rsi || {};
    const macd = data.macd || {};
    const unitLbl = period === "W" ? "週" : period === "M" ? "月" : "日";

    const renderMaCard = (label, obj) => {
      if (!obj || obj.value === null || obj.value === undefined) {
        return `<div class="chips-kpi"><span class="chips-kpi-lbl">${label}</span><span class="chips-kpi-val mono">--</span></div>`;
      }
      const cls = obj.above ? "is-up" : "is-down";
      const sign = obj.bias > 0 ? "+" : "";
      return `
        <div class="chips-kpi">
          <span class="chips-kpi-lbl">${label}</span>
          <span class="chips-kpi-val mono">${formatNum(obj.value, decimals)}</span>
          <span class="chips-kpi-sub mono ${cls}">${obj.above ? "站上" : "跌破"} ${sign}${obj.bias}%</span>
        </div>
      `;
    };

    const candles = data.candles || [];
    const kdTone = kd.k > kd.d ? "is-up" : "is-down";
    const macdTone = macd.osc > 0 ? "is-up" : "is-down";
    const initReadout = candles.length > 0 ? formatKlineReadoutHtml(candles, candles.length - 1, decimals) : "";

    obPanelTech.innerHTML = `
      <div class="fund-summary-bar">
        <span>技術面總評（${data.periodLabel || "日K"}）：<strong class="${toneCls}">${sum.label}</strong></span>
        <span class="mono" style="color:var(--text-secondary)">資料日：${data.date}</span>
      </div>
      <div class="tech-legend">
        ${periodBarHtml}
        <span><i class="tech-dot" style="background:#facc15"></i>MA5</span>
        <span><i class="tech-dot" style="background:#38bdf8"></i>MA20</span>
        <span class="mono" id="techKlineRange" style="margin-left:auto;color:var(--text-muted)">按住拖曳往前看歷史</span>
        <button type="button" class="tech-reset-btn hidden" id="techKlineResetBtn">回到最新 ⇥</button>
      </div>
      <div class="tech-kline-readout mono" id="techKlineReadout">${initReadout}</div>
      <div class="tech-kline-wrap" id="techKlineWrap" title="按住左右拖曳可往前檢視歷史 K 線，滾輪可縮放根數"></div>

      <div class="chips-kpi-grid">
        ${renderMaCard(`MA5 (5${unitLbl})`, ma.ma5)}
        ${renderMaCard(`MA10 (10${unitLbl})`, ma.ma10)}
        ${renderMaCard(`MA20 (20${unitLbl})`, ma.ma20)}
        ${renderMaCard(`MA60 (60${unitLbl})`, ma.ma60)}
      </div>

      <div class="tech-ind-grid">
        <div class="tech-ind-card">
          <div class="tech-ind-title"><span>KD (9,3,3)</span><strong class="${kdTone}">${kd.signal || "--"}</strong></div>
          <div class="tech-ind-val mono">K ${formatNum(kd.k, 1)} / D ${formatNum(kd.d, 1)}</div>
          <div class="tech-ind-sub">${kd.k >= 80 ? "留意高檔鈍化／回檔" : kd.k <= 20 ? "留意低檔反彈訊號" : "動能區間觀察"}</div>
        </div>
        <div class="tech-ind-card">
          <div class="tech-ind-title"><span>RSI 相對強弱</span><strong>${rsi.rsi6 >= 70 ? "偏熱" : rsi.rsi6 <= 30 ? "偏冷" : "中性"}</strong></div>
          <div class="tech-ind-val mono">6${unitLbl} ${formatNum(rsi.rsi6, 1)} / 12${unitLbl} ${formatNum(rsi.rsi12, 1)}</div>
          <div class="tech-ind-sub">短中期買賣力道指標</div>
        </div>
        <div class="tech-ind-card">
          <div class="tech-ind-title"><span>MACD (12,26,9)</span><strong class="${macdTone}">${macd.osc >= 0 ? "紅柱多方" : "綠柱空方"}</strong></div>
          <div class="tech-ind-val mono ${macdTone}">OSC ${macd.osc > 0 ? "+" : ""}${formatNum(macd.osc, 2)}</div>
          <div class="tech-ind-sub mono">DIF ${formatNum(macd.dif, 2)} / DEA ${formatNum(macd.dea, 2)}</div>
        </div>
      </div>
    `;

    bindPeriodBtns();
    setupInteractiveKline(
      obPanelTech.querySelector("#techKlineWrap"),
      obPanelTech.querySelector("#techKlineReadout"),
      obPanelTech.querySelector("#techKlineRange"),
      obPanelTech.querySelector("#techKlineResetBtn"),
      candles,
      decimals
    );
  }

  async function loadTechnicalForSymbol(symbol, period = activeTechPeriod) {
    if (!symbol) return;
    const p = period || "D";
    const key = `${symbol}:${p}`;
    if (technicalCache[key]) {
      renderTechnicalPanel(technicalCache[key]);
      return;
    }
    if (inFlightTechKey === key) return;
    inFlightTechKey = key;
    const pLbl = p === "W" ? "週" : p === "M" ? "月" : "日";
    obPanelTech.innerHTML = `<div class="ob-loading">計算${pLbl} K 線與技術指標（MA / KD / RSI / MACD）中...</div>`;
    try {
      const resp = await fetch(`/api/technical?symbol=${encodeURIComponent(symbol)}&period=${p}&_t=${Date.now()}`, { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (data.ok) technicalCache[key] = data;
      if (activeOrderbookSymbol === symbol && activeTechPeriod === p) {
        renderTechnicalPanel(data);
      }
    } catch (err) {
      if (activeOrderbookSymbol === symbol && activeTechPeriod === p) {
        obPanelTech.innerHTML = `<div class="ob-loading">技術分析載入失敗：${err.message}</div>`;
      }
    } finally {
      if (inFlightTechKey === key) inFlightTechKey = null;
    }
  }

  function setModalTab(tabName) {
    activeModalTab = tabName;
    obTabs.querySelectorAll(".ob-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.obTab === tabName);
    });
    obPanelOrderbook.classList.toggle("hidden", tabName !== "orderbook");
    obPanelTech.classList.toggle("hidden", tabName !== "tech");
    obPanelChips.classList.toggle("hidden", tabName !== "chips");
    obPanelEps.classList.toggle("hidden", tabName !== "eps");
    obPanelRevenue.classList.toggle("hidden", tabName !== "revenue");

    if (tabName === "tech" && activeOrderbookSymbol) {
      loadTechnicalForSymbol(activeOrderbookSymbol);
    } else if (tabName === "chips" && activeOrderbookSymbol) {
      loadStockChipsForSymbol(activeOrderbookSymbol);
    } else if ((tabName === "eps" || tabName === "revenue") && activeOrderbookSymbol) {
      loadFundamentalsForSymbol(activeOrderbookSymbol);
    }
  }

  function setModalModeUI(isIndicator) {
    isIndicatorModal = isIndicator;
    obTabs.querySelectorAll(".ob-tab").forEach((btn) => {
      const isTech = btn.dataset.obTab === "tech";
      btn.classList.toggle("hidden", isIndicator && !isTech);
    });
    const limitsRow = obLimitUp && obLimitUp.parentElement;
    if (limitsRow) limitsRow.classList.toggle("hidden", isIndicator);
    const liveBadge = orderbookModal.querySelector(".ob-live-badge");
    if (liveBadge) liveBadge.classList.toggle("hidden", isIndicator);
    const tradeStack = orderbookModal.querySelector(".ob-trade-time-stack");
    if (tradeStack) tradeStack.classList.toggle("hidden", isIndicator);
    const volStat = obVol && obVol.parentElement;
    if (volStat) volStat.classList.toggle("hidden", isIndicator);
    const singleStat = obSingleVol && obSingleVol.parentElement;
    if (singleStat) singleStat.classList.toggle("hidden", isIndicator);
  }

  function openIndicatorTechnicalModal(symbol) {
    if (!symbol) return;
    if (orderbookTimer) {
      clearInterval(orderbookTimer);
      orderbookTimer = null;
    }
    activeOrderbookSymbol = symbol;
    activeTechPeriod = "D";
    lastOrderbookData = null;
    setModalModeUI(true);

    const q = quotesMap[symbol] || {};
    const dec = getDecimals(symbol);
    obCode.textContent = symbol;
    obTitle.textContent = q.name || symbol;
    obMarket.textContent = q.market || "國際指標";
    obMarket.className = "asset-tag tag-fx";

    const trend = (q.change || 0) > 0 ? 1 : (q.change || 0) < 0 ? -1 : 0;
    const sign = (q.change || 0) > 0 ? "+" : "";
    const arrow = (q.change || 0) > 0 ? "▲" : (q.change || 0) < 0 ? "▼" : "—";
    obPrice.textContent = q.price !== undefined ? formatNum(q.price, dec) : "--.--";
    obPrice.classList.remove("is-up", "is-down", "price-limit-pill-up", "price-limit-pill-down");
    if (trend > 0) obPrice.classList.add("is-up");
    else if (trend < 0) obPrice.classList.add("is-down");

    obChange.textContent =
      q.change !== undefined
        ? `${arrow} ${sign}${formatNum(q.change, dec)} (${sign}${formatNum(q.changePercent, 2)}%)`
        : "--";
    obChange.classList.remove("is-up", "is-down");
    if (trend > 0) obChange.classList.add("is-up");
    else if (trend < 0) obChange.classList.add("is-down");

    obOpen.textContent = q.open !== undefined ? formatNum(q.open, dec) : "--";
    obHigh.textContent = q.high !== undefined ? formatNum(q.high, dec) : "--";
    obLow.textContent = q.low !== undefined ? formatNum(q.low, dec) : "--";
    obHigh.classList.remove("hl-limit-up");
    obLow.classList.remove("hl-limit-down");
    obPrev.textContent = q.previousClose !== undefined ? formatNum(q.previousClose, dec) : "--";

    orderbookModal.classList.remove("hidden");
    setModalTab("tech");
  }

  function openOrderbookModal(symbol) {
    activeOrderbookSymbol = symbol;
    activeTechPeriod = "D";
    lastOrderbookData = null;
    prevObBidVolByPrice = {};
    prevObAskVolByPrice = {};
    lastObBidDeltaByPrice = {};
    lastObAskDeltaByPrice = {};
    setModalModeUI(false);
    setModalTab("orderbook");

    const info = catalog.find((c) => c.symbol === symbol);
    obCode.textContent = info ? info.code : symbol.replace(/\.TWO?$/, "");
    obTitle.textContent = info ? info.name : symbol;
    obMarket.textContent = info ? info.market : (symbol.endsWith(".TWO") ? "上櫃" : "上市");
    obRows.innerHTML = `<div class="ob-loading">正在讀取即時五檔報價...</div>`;
    orderbookModal.classList.remove("hidden");

    // 預先背景載入技術分析、籌碼明細、近 8 季 EPS 與月營收，切換頁籤時秒開
    loadTechnicalForSymbol(symbol, "D");
    loadStockChipsForSymbol(symbol);
    loadFundamentalsForSymbol(symbol);

    if (orderbookTimer) clearInterval(orderbookTimer);
    fetchOrderbookNow();
    orderbookTimer = setInterval(() => {
      if (isAutoRefresh && activeOrderbookSymbol && !isIndicatorModal) {
        fetchOrderbookNow();
      }
    }, 1000);
  }

  function closeOrderbookModal() {
    activeOrderbookSymbol = null;
    lastOrderbookData = null;
    orderbookModal.classList.add("hidden");
    if (orderbookTimer) {
      clearInterval(orderbookTimer);
      orderbookTimer = null;
    }
  }

  function initControls() {
    const savedColor = localStorage.getItem(COLOR_MODE_KEY) || "tw";
    document.body.dataset.colorMode = savedColor;
    colorModeText.textContent = savedColor === "tw" ? "紅漲綠跌" : "綠漲紅跌";

    toggleColorBtn.addEventListener("click", () => {
      const next = document.body.dataset.colorMode === "tw" ? "intl" : "tw";
      document.body.dataset.colorMode = next;
      colorModeText.textContent = next === "tw" ? "紅漲綠跌" : "綠漲紅跌";
      try {
        localStorage.setItem(COLOR_MODE_KEY, next);
      } catch (_) {}
    });

    toggleAutoBtn.addEventListener("click", () => {
      isAutoRefresh = !isAutoRefresh;
      if (isAutoRefresh) {
        liveStatusPill.classList.remove("paused");
        liveLabel.textContent = isSimMode ? "模擬即時 · 指標5秒 / 個股1秒" : "即時連線 · 指標5秒 / 個股1秒";
        autoBtnIcon.textContent = "⏸";
        autoBtnText.textContent = "暫停";
        startPolling();
      } else {
        liveStatusPill.classList.add("paused");
        liveLabel.textContent = "已暫停更新";
        autoBtnIcon.textContent = "▶";
        autoBtnText.textContent = "繼續";
        stopPolling();
      }
    });

    toggleSimBtn.addEventListener("click", () => {
      isSimMode = !isSimMode;
      toggleSimBtn.classList.toggle("active", isSimMode);
      simBtnText.textContent = isSimMode ? "模擬跳動：開" : "模擬跳動：關";
      if (isSimMode) {
        liveStatusPill.classList.remove("error");
        liveLabel.textContent = isAutoRefresh ? "模擬即時 · 指標5秒 / 個股1秒" : "已暫停更新";
        showNotice("目前已開啟「模擬跳動」模式（上方指標每 5 秒、台股個股每 1 秒更新）。點擊按鈕即可切回真實報價。");
      } else {
        liveLabel.textContent = isAutoRefresh ? "即時連線 · 指標5秒 / 個股1秒" : "已暫停更新";
        showNotice("");
      }
      fetchAllQuotes();
    });

    toggleViewBtn.addEventListener("click", () => {
      viewMode = viewMode === "card" ? "list" : "card";
      saveViewMode();
      renderStocksGrid();
    });

    let isSearchComposing = false;
    searchInput.addEventListener("compositionstart", () => {
      isSearchComposing = true;
    });
    searchInput.addEventListener("compositionend", () => {
      isSearchComposing = false;
      renderSearchDropdown(searchInput.value);
    });
    searchInput.addEventListener("focus", () => renderSearchDropdown(searchInput.value));
    searchInput.addEventListener("input", () => {
      if (!isSearchComposing) renderSearchDropdown(searchInput.value);
    });
    searchInput.addEventListener("blur", () => {
      setTimeout(() => searchDropdown.classList.add("hidden"), 180);
    });
    searchInput.addEventListener("keydown", (e) => {
      // 中文注音／倉頡選字按 Enter 確認組字時，不要誤觸發提交與清空
      if (isSearchComposing || e.isComposing || e.keyCode === 229) return;
      if (e.key === "Enter") {
        e.preventDefault();
        addMultipleFromInput(searchInput.value);
        searchInput.value = "";
        searchDropdown.classList.add("hidden");
      }
    });

    addStockBtn.addEventListener("click", () => {
      if (searchInput.value.trim()) {
        addMultipleFromInput(searchInput.value);
        searchInput.value = "";
        searchDropdown.classList.add("hidden");
      } else {
        searchInput.focus();
        renderSearchDropdown("");
      }
    });

    addBlankSlotBtn.addEventListener("click", () => addSlot(""));

    resetStocksBtn.addEventListener("click", () => {
      const group = getActiveGroup();
      if (group.slots.length === 0) return;
      if (!window.confirm(`確定要清空「${group.name}」內的所有 ${group.slots.length} 檔自選股嗎？`)) return;
      group.slots = [];
      saveGroups();
      renderStocksGrid();
    });

    // 亞洲市場可收合按鈕
    const syncAsiaUI = () => {
      asiaSection.classList.toggle("hidden", !isAsiaOpen);
      toggleAsiaBtn.classList.toggle("active", isAsiaOpen);
      asiaToggleArrow.textContent = isAsiaOpen ? "▲ 收合" : "▼ 展開";
    };
    syncAsiaUI();
    toggleAsiaBtn.addEventListener("click", () => {
      isAsiaOpen = !isAsiaOpen;
      try {
        localStorage.setItem(ASIA_OPEN_KEY, isAsiaOpen ? "1" : "0");
      } catch (_) {}
      syncAsiaUI();
      if (isAsiaOpen) {
        fetchMacroQuotes();
        fetchIntradayCurves();
      }
    });

    // 美股市場可收合按鈕（道瓊指數 / 納斯達克 / 費城半導體）
    if (toggleUsBtn && usSection && usToggleArrow) {
      const syncUsUI = () => {
        usSection.classList.toggle("hidden", !isUsOpen);
        toggleUsBtn.classList.toggle("active", isUsOpen);
        usToggleArrow.textContent = isUsOpen ? "▲ 收合" : "▼ 展開";
      };
      syncUsUI();
      toggleUsBtn.addEventListener("click", () => {
        isUsOpen = !isUsOpen;
        try {
          localStorage.setItem(US_OPEN_KEY, isUsOpen ? "1" : "0");
        } catch (_) {}
        syncUsUI();
        if (isUsOpen) {
          fetchUsQuotes();
          fetchIntradayCurves();
        }
      });
    }

    // 所有國際指標、大盤指數、亞洲與美股卡片：點擊即可開啟 日/週/月 K 線技術分析視窗
    document.querySelectorAll(".macro-card[data-symbol], .mini-index-card[data-symbol]").forEach((cardEl) => {
      const sym = cardEl.dataset.symbol;
      if (!sym) return;
      if (!cardEl.getAttribute("title")) {
        cardEl.setAttribute("title", "點擊查看技術分析（日K / 週K / 月K）");
      }
      cardEl.addEventListener("click", (e) => {
        if (e.target.closest("button, a, input, select")) return;
        openIndicatorTechnicalModal(sym);
      });
    });

    // 五檔彈窗頁籤與關閉事件
    obTabs.querySelectorAll(".ob-tab").forEach((btn) => {
      btn.addEventListener("click", () => setModalTab(btn.dataset.obTab));
    });
    obCloseBtn.addEventListener("click", closeOrderbookModal);
    orderbookModal.addEventListener("click", (e) => {
      if (e.target === orderbookModal) closeOrderbookModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && activeOrderbookSymbol) closeOrderbookModal();
    });
  }

  function startPolling() {
    stopPolling();
    fetchAllQuotes();
    fetchIntradayCurves();
    macroPollTimer = setInterval(() => {
      if (isAutoRefresh && !document.hidden) fetchMacroQuotes();
    }, MACRO_POLL_INTERVAL_MS);
    usPollTimer = setInterval(() => {
      if (isAutoRefresh && !document.hidden && isUsOpen) fetchUsQuotes();
    }, 1000);
    stockPollTimer = setInterval(() => {
      if (isAutoRefresh && !document.hidden) fetchStockQuotes();
    }, STOCK_POLL_INTERVAL_MS);
    intradayPollTimer = setInterval(() => {
      if (isAutoRefresh && !document.hidden) fetchIntradayCurves();
    }, 30000);
  }

  function stopPolling() {
    if (macroPollTimer) {
      clearInterval(macroPollTimer);
      macroPollTimer = null;
    }
    if (usPollTimer) {
      clearInterval(usPollTimer);
      usPollTimer = null;
    }
    if (stockPollTimer) {
      clearInterval(stockPollTimer);
      stockPollTimer = null;
    }
    if (intradayPollTimer) {
      clearInterval(intradayPollTimer);
      intradayPollTimer = null;
    }
    stopVolumePolling();
  }

  async function loadCatalog(retriesLeft = 5) {
    try {
      const resp = await fetch(`/api/catalog?_t=${Date.now()}`, { cache: "no-store" });
      if (resp.ok) {
        const data = await resp.json();
        if (data.ok && Array.isArray(data.catalog) && data.catalog.length > 0) {
          catalog = data.catalog;
          if (retriesLeft > 0 && catalog.length < 200) {
            setTimeout(() => loadCatalog(retriesLeft - 1), 2500);
          }
        }
      }
    } catch (_) {
      if (retriesLeft > 0) {
        setTimeout(() => loadCatalog(retriesLeft - 1), 2500);
      }
    }
  }

  async function init() {
    clockDisplay.textContent = formatTime();
    setInterval(() => {
      clockDisplay.textContent = formatTime();
    }, 1000);

    await loadCatalog();
    initControls();
    bindChartHoverDelegation();
    renderStocksGrid();
    startPolling();

    // 切回分頁時立即同步最新報價，避免背景閒置浪費請求與限流
    document.addEventListener("visibilitychange", () => {
      if (!document.hidden && isAutoRefresh) {
        fetchAllQuotes();
        if (isVolumeRankMode) fetchTopVolume100();
        if (activeOrderbookSymbol) fetchOrderbookNow();
      }
    });
  }

  init();
})();
