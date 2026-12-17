#!/usr/bin/env python3
"""
即時金融看板後端伺服器 (Python 3 標準函式庫，無需額外安裝套件)
資料來源：
- 國際報價 (布蘭特原油 BZ=F、美元/台幣 TWD=X)：CNBC 即時報價 API
- 台股個股 (上市/上櫃/ETF)：台灣證券交易所 MIS 即時行情 API (mis.twse.com.tw)
提供：
- 靜態網頁檔案服務 (index.html, style.css, app.js)
- /api/quotes?symbols=BZ=F,TWD=X,2330.TW,... 批次即時報價 API
- /api/search?q=... 台股代號 / 名稱搜尋 API
- /api/catalog 內建熱門台股清單 API
"""

import calendar
import concurrent.futures
import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PORT = int(os.environ.get("PORT", "8765"))

# 內建熱門台股與 ETF 清單（繁體中文名稱、代號、市場別）
TW_STOCK_CATALOG = [
    {"code": "2330", "symbol": "2330.TW", "name": "台積電", "market": "上市", "sector": "半導體"},
    {"code": "2317", "symbol": "2317.TW", "name": "鴻海", "market": "上市", "sector": "電子代工"},
    {"code": "2454", "symbol": "2454.TW", "name": "聯發科", "market": "上市", "sector": "半導體"},
    {"code": "2308", "symbol": "2308.TW", "name": "台達電", "market": "上市", "sector": "電子零組件"},
    {"code": "2382", "symbol": "2382.TW", "name": "廣達", "market": "上市", "sector": "AI伺服器"},
    {"code": "2881", "symbol": "2881.TW", "name": "富邦金", "market": "上市", "sector": "金融"},
    {"code": "2882", "symbol": "2882.TW", "name": "國泰金", "market": "上市", "sector": "金融"},
    {"code": "2891", "symbol": "2891.TW", "name": "中信金", "market": "上市", "sector": "金融"},
    {"code": "2886", "symbol": "2886.TW", "name": "兆豐金", "market": "上市", "sector": "金融"},
    {"code": "2884", "symbol": "2884.TW", "name": "玉山金", "market": "上市", "sector": "金融"},
    {"code": "2412", "symbol": "2412.TW", "name": "中華電", "market": "上市", "sector": "電信"},
    {"code": "3711", "symbol": "3711.TW", "name": "日月光投控", "market": "上市", "sector": "半導體"},
    {"code": "2303", "symbol": "2303.TW", "name": "聯電", "market": "上市", "sector": "半導體"},
    {"code": "2357", "symbol": "2357.TW", "name": "華碩", "market": "上市", "sector": "電腦"},
    {"code": "3231", "symbol": "3231.TW", "name": "緯創", "market": "上市", "sector": "AI伺服器"},
    {"code": "6669", "symbol": "6669.TW", "name": "緯穎", "market": "上市", "sector": "AI伺服器"},
    {"code": "2345", "symbol": "2345.TW", "name": "智邦", "market": "上市", "sector": "網通"},
    {"code": "2376", "symbol": "2376.TW", "name": "技嘉", "market": "上市", "sector": "AI伺服器"},
    {"code": "3008", "symbol": "3008.TW", "name": "大立光", "market": "上市", "sector": "光學"},
    {"code": "3034", "symbol": "3034.TW", "name": "聯詠", "market": "上市", "sector": "半導體"},
    {"code": "2379", "symbol": "2379.TW", "name": "瑞昱", "market": "上市", "sector": "半導體"},
    {"code": "2327", "symbol": "2327.TW", "name": "國巨", "market": "上市", "sector": "被動元件"},
    {"code": "2301", "symbol": "2301.TW", "name": "光寶科", "market": "上市", "sector": "電子"},
    {"code": "2395", "symbol": "2395.TW", "name": "研華", "market": "上市", "sector": "工業電腦"},
    {"code": "2603", "symbol": "2603.TW", "name": "長榮", "market": "上市", "sector": "航運"},
    {"code": "2609", "symbol": "2609.TW", "name": "陽明", "market": "上市", "sector": "航運"},
    {"code": "2615", "symbol": "2615.TW", "name": "萬海", "market": "上市", "sector": "航運"},
    {"code": "2618", "symbol": "2618.TW", "name": "長榮航", "market": "上市", "sector": "航空"},
    {"code": "2610", "symbol": "2610.TW", "name": "華航", "market": "上市", "sector": "航空"},
    {"code": "2002", "symbol": "2002.TW", "name": "中鋼", "market": "上市", "sector": "鋼鐵"},
    {"code": "1301", "symbol": "1301.TW", "name": "台塑", "market": "上市", "sector": "塑化"},
    {"code": "1303", "symbol": "1303.TW", "name": "南亞", "market": "上市", "sector": "塑化"},
    {"code": "6505", "symbol": "6505.TW", "name": "台塑化", "market": "上市", "sector": "油電燃氣"},
    {"code": "1216", "symbol": "1216.TW", "name": "統一", "market": "上市", "sector": "食品"},
    {"code": "2912", "symbol": "2912.TW", "name": "統一超", "market": "上市", "sector": "零售"},
    {"code": "2207", "symbol": "2207.TW", "name": "和泰車", "market": "上市", "sector": "汽車"},
    {"code": "1519", "symbol": "1519.TW", "name": "華城", "market": "上市", "sector": "重電"},
    {"code": "1513", "symbol": "1513.TW", "name": "中興電", "market": "上市", "sector": "重電"},
    {"code": "3017", "symbol": "3017.TW", "name": "奇鋐", "market": "上市", "sector": "散熱"},
    {"code": "3324", "symbol": "3324.TWO", "name": "雙鴻", "market": "上櫃", "sector": "散熱"},
    {"code": "8069", "symbol": "8069.TWO", "name": "元太", "market": "上櫃", "sector": "電子紙"},
    {"code": "6488", "symbol": "6488.TWO", "name": "環球晶", "market": "上櫃", "sector": "半導體"},
    {"code": "5274", "symbol": "5274.TWO", "name": "信驊", "market": "上櫃", "sector": "半導體"},
    {"code": "3529", "symbol": "3529.TWO", "name": "力旺", "market": "上櫃", "sector": "半導體"},
    {"code": "0050", "symbol": "0050.TW", "name": "元大台灣50", "market": "ETF", "sector": "市值型"},
    {"code": "0056", "symbol": "0056.TW", "name": "元大高股息", "market": "ETF", "sector": "高股息"},
    {"code": "00878", "symbol": "00878.TW", "name": "國泰永續高股息", "market": "ETF", "sector": "高股息"},
    {"code": "00919", "symbol": "00919.TW", "name": "群益台灣精選高息", "market": "ETF", "sector": "高股息"},
    {"code": "00929", "symbol": "00929.TW", "name": "復華台灣科技優息", "market": "ETF", "sector": "高股息"},
    {"code": "006208", "symbol": "006208.TW", "name": "富邦台50", "market": "ETF", "sector": "市值型"},
    {"code": "00713", "symbol": "00713.TW", "name": "元大台灣高息低波", "market": "ETF", "sector": "高股息"},
    {"code": "00940", "symbol": "00940.TW", "name": "元大台灣價值高息", "market": "ETF", "sector": "高股息"},
]

CATALOG_BY_SYMBOL = {item["symbol"]: item for item in TW_STOCK_CATALOG}
CATALOG_BY_CODE = {item["code"]: item for item in TW_STOCK_CATALOG}
CATALOG_CACHE_FILE = os.path.join(BASE_DIR, "tw_stocks_cache_v2.json")
_CATALOG_LOCK = threading.Lock()
FULL_CATALOG = list(TW_STOCK_CATALOG)

# 台灣證交所 / 櫃買中心官方產業別代碼對照表
TW_INDUSTRY_CODE_MAP = {
    "01": "水泥", "02": "食品", "03": "塑化", "04": "紡織",
    "05": "電機機械", "06": "電器電纜", "08": "玻璃陶瓷", "09": "造紙",
    "10": "鋼鐵", "11": "橡膠", "12": "汽車", "14": "營建",
    "15": "航運", "16": "觀光餐旅", "17": "金融", "18": "貿易百貨",
    "20": "其他", "21": "化學", "22": "生技醫療", "23": "油電燃氣",
    "24": "半導體", "25": "電腦週邊", "26": "光電", "27": "網通",
    "28": "電子零組件", "29": "電子通路", "30": "資訊服務", "31": "其他電子",
    "32": "文創", "33": "農業科技", "34": "電子商務", "35": "綠能環保",
    "36": "數位雲端", "37": "運動休閒", "38": "居家生活",
}

# 熱門細分題材分類（散裝、貨櫃、航空、重電、散熱、AI伺服器、記憶體、矽光子、軍工、CoWoS）
SUB_SECTOR_OVERRIDES = {
    # 散裝航運
    "2605": "散裝", "2606": "散裝", "2612": "散裝", "2637": "散裝",
    "5608": "散裝", "2601": "散裝", "2641": "散裝", "2617": "散裝",
    # 貨櫃航運
    "2603": "貨櫃", "2609": "貨櫃", "2615": "貨櫃",
    # 航空
    "2618": "航空", "2610": "航空", "2645": "航空", "2646": "航空", "6757": "航空",
    # AI 伺服器
    "2382": "AI伺服器", "3231": "AI伺服器", "6669": "AI伺服器", "2376": "AI伺服器", "2356": "AI伺服器",
    # 重電
    "1519": "重電", "1513": "重電", "1503": "重電", "1504": "重電", "1514": "重電",
    # 散熱
    "3017": "散熱", "3324": "散熱", "2421": "散熱", "3653": "散熱", "3483": "散熱",
    # 記憶體
    "2408": "記憶體", "2344": "記憶體", "2337": "記憶體", "8299": "記憶體", "3260": "記憶體", "4967": "記憶體",
    # 矽光子
    "3363": "矽光子", "3163": "矽光子", "3450": "矽光子", "4979": "矽光子", "6442": "矽光子", "4908": "矽光子",
    # CoWoS / 設備
    "3131": "設備", "3583": "設備", "6187": "設備", "2467": "設備", "6640": "設備",
    # 軍工
    "2634": "軍工", "8033": "軍工", "2208": "軍工", "6753": "軍工", "5222": "軍工",
}

# 快取與走勢點記錄
_CACHE_LOCK = threading.Lock()
_QUOTE_CACHE = {}
_LAST_GOOD_QUOTE = {}
_ORDERBOOK_CACHE = {}
_FUNDAMENTALS_CACHE = {}
_TECHNICAL_CACHE = {}
_STOCK_CHIPS_CACHE = {}
_SBL_ALL_CACHE = {"fetched_at": 0.0, "date": "", "map": {}}
_INSTITUTIONAL_CACHE = {"fetched_at": 0.0, "data": None}
_MOMENTUM_CACHE = {"fetched_at": 0.0, "data": None}
_MOMENTUM_BUILD_LOCK = threading.Lock()
MARGIN_HISTORY_CACHE_FILE = os.path.join(BASE_DIR, "margin_20d_cache.json")
_INTRADAY_CACHE = {}
_TOP_VOLUME_CACHE = {"fetched_at": 0.0, "items": []}
_SPARKLINE_HISTORY = {}
_TWSE_BACKOFF_UNTIL = 0.0
_YAHOO_TW_BACKOFF_UNTIL = 0.0
CACHE_TTL_SEC = 0.75
TWSE_CACHE_TTL_SEC = 0.95
INTRADAY_CACHE_TTL_SEC = 30.0

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

# TWSE 憑證在部分 macOS Python 環境可能缺少根憑證，因此為 MIS/CNBC 建立相容 SSL Context
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def _is_valid_tw_stock_or_etf(code: str) -> bool:
    """過濾權證等衍生性商品，保留一般上市/上櫃個股 (4碼) 與 ETF (00開頭)"""
    c = (code or "").strip().upper()
    if not c:
        return False
    if len(c) == 4 and c.isdigit():
        return True
    if c.startswith("00") and 4 <= len(c) <= 6 and c.isalnum():
        return True
    return False


def _merge_catalog_items(extra_items):
    global FULL_CATALOG
    with _CATALOG_LOCK:
        seen = {item["code"] for item in TW_STOCK_CATALOG}
        merged = list(TW_STOCK_CATALOG)
        for item in extra_items:
            code = item.get("code", "").strip().upper()
            if not code or code in seen:
                continue
            seen.add(code)
            merged.append(item)
            CATALOG_BY_CODE[code] = item
            CATALOG_BY_SYMBOL[item["symbol"]] = item
        FULL_CATALOG = merged


def load_full_tw_catalog():
    """從本地快取或證交所 / 櫃買中心 OpenAPI 載入全台股上市、上櫃與 ETF 完整清單"""
    # 1. 先嘗試讀取 24 小時內的本地快取
    try:
        if os.path.exists(CATALOG_CACHE_FILE):
            age = time.time() - os.path.getmtime(CATALOG_CACHE_FILE)
            if age < 86400:
                with open(CATALOG_CACHE_FILE, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                if isinstance(cached, list) and len(cached) > 500:
                    _merge_catalog_items(cached)
                    print(f"已從本地快取載入 {len(FULL_CATALOG)} 檔台股與 ETF 清單", flush=True)
                    return
    except Exception:
        pass

    # 2. 先抓取官方上市/上櫃公司產業別代碼表
    industry_by_code = {}
    try:
        ind_twse = _http_get_json("https://openapi.twse.com.tw/v1/opendata/t187ap03_L", timeout=10.0)
        if isinstance(ind_twse, list):
            for row in ind_twse:
                c = str(row.get("公司代號", "")).strip().upper()
                ic = str(row.get("產業別", "")).strip().zfill(2)
                if c and ic in TW_INDUSTRY_CODE_MAP:
                    industry_by_code[c] = TW_INDUSTRY_CODE_MAP[ic]
    except Exception:
        pass

    try:
        ind_tpex = _http_get_json("https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O", timeout=10.0)
        if isinstance(ind_tpex, list):
            for row in ind_tpex:
                c = str(row.get("SecuritiesCompanyCode", "")).strip().upper()
                ic = str(row.get("SecuritiesIndustryCode", "")).strip().zfill(2)
                if c and ic in TW_INDUSTRY_CODE_MAP:
                    industry_by_code[c] = TW_INDUSTRY_CODE_MAP[ic]
    except Exception:
        pass

    # 3. 從官方 OpenAPI 抓取最新全市場清單並套用產業分類
    fetched = []
    try:
        twse_data = _http_get_json("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_AVG_ALL", timeout=10.0)
        if isinstance(twse_data, list):
            for row in twse_data:
                code = str(row.get("Code", "")).strip().upper()
                name = str(row.get("Name", "")).strip()
                if not name or not _is_valid_tw_stock_or_etf(code):
                    continue
                market = "ETF" if code.startswith("00") else "上市"
                sector = (
                    SUB_SECTOR_OVERRIDES.get(code)
                    or ("ETF" if market == "ETF" else industry_by_code.get(code, "上市"))
                )
                fetched.append({
                    "code": code,
                    "symbol": f"{code}.TW",
                    "name": name,
                    "market": market,
                    "sector": sector,
                })
    except Exception as exc:
        print(f"載入 TWSE 全市場清單失敗：{exc}", flush=True)

    try:
        tpex_data = _http_get_json("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_quotes", timeout=10.0)
        if isinstance(tpex_data, list):
            for row in tpex_data:
                code = str(row.get("SecuritiesCompanyCode", "")).strip().upper()
                name = str(row.get("CompanyName", "")).strip()
                if not name or not _is_valid_tw_stock_or_etf(code):
                    continue
                market = "ETF" if code.startswith("00") else "上櫃"
                sector = (
                    SUB_SECTOR_OVERRIDES.get(code)
                    or ("ETF" if market == "ETF" else industry_by_code.get(code, "上櫃"))
                )
                fetched.append({
                    "code": code,
                    "symbol": f"{code}.TWO",
                    "name": name,
                    "market": market,
                    "sector": sector,
                })
    except Exception as exc:
        print(f"載入 TPEx 全市場清單失敗：{exc}", flush=True)

    # 同步修正內建熱門清單的細分分類（如 2603 貨櫃）
    for item in TW_STOCK_CATALOG:
        c = item["code"]
        if c in SUB_SECTOR_OVERRIDES:
            item["sector"] = SUB_SECTOR_OVERRIDES[c]
        elif c in industry_by_code and item.get("sector") in ("", "上市個股", "上櫃個股"):
            item["sector"] = industry_by_code[c]

    if fetched:
        _merge_catalog_items(fetched)
        try:
            with open(CATALOG_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump(fetched, f, ensure_ascii=False)
        except Exception:
            pass
        print(f"已從官方 OpenAPI 載入 {len(FULL_CATALOG)} 檔台股與 ETF 清單", flush=True)


def _safe_float(val, default=None):
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", "").replace("%", "").replace("+", "")
    if not s or s in ("-", "--", "UNCH", "N/A", "null"):
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _http_get_json(url: str, timeout: float = 4.5):
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _update_sparkline(symbol: str, price: float, prev_close=None, open_p=None, low_p=None, high_p=None):
    with _CACHE_LOCK:
        hist = _SPARKLINE_HISTORY.get(symbol)
        if not hist:
            # 以昨收 / 開盤 / 低 / 高 / 現價建立初始走勢點
            seed = []
            for p in (prev_close, open_p, low_p, high_p, price):
                if p is not None and p > 0:
                    seed.append(round(float(p), 4))
            if len(seed) < 2:
                seed = [round(price, 4), round(price, 4)]
            hist = seed
        else:
            rounded = round(float(price), 4)
            if hist[-1] != rounded or len(hist) < 8:
                hist.append(rounded)
            if len(hist) > 48:
                hist = hist[-48:]
        _SPARKLINE_HISTORY[symbol] = hist
        return list(hist)


def fetch_cnbc_macros(requested_macros):
    """透過 CNBC 批次取得小納指、黃金、布蘭特原油、匯率與亞洲五大股市 (香港/中國/韓國/日本/越南)"""
    cnbc_map = {
        "NQ=F": "@ND.1",
        "GC=F": "@GC.1",
        "BZ=F": "@LCO.1",
        "TWD=X": "TWD=",
        "BTC-USD": "BTC.CM=",
        "^HSI": ".HSI",
        "000001.SS": ".SSEC",
        "^KS11": ".KS11",
        "^N225": ".N225",
        "^VNINDEX": ".VNI",
        "^DJI": ".DJI",
        "^IXIC": ".IXIC",
        "^SOX": ".SOX",
    }
    macro_names = {
        "NQ=F": "小納指期貨",
        "GC=F": "黃金期貨",
        "BZ=F": "布蘭特原油期貨",
        "TWD=X": "美金匯率",
        "BTC-USD": "比特幣",
        "^HSI": "香港恆生指數",
        "000001.SS": "中國上證指數",
        "^KS11": "韓國 KOSPI",
        "^N225": "日本日經 225",
        "^VNINDEX": "越南胡志明指數",
        "^DJI": "道瓊指數",
        "^IXIC": "納斯達克",
        "^SOX": "費城半導體",
    }
    reverse_map = {v: k for k, v in cnbc_map.items()}
    cnbc_syms = [cnbc_map[s] for s in requested_macros if s in cnbc_map]
    if not cnbc_syms:
        return {}

    joined = urllib.parse.quote("|".join(cnbc_syms), safe="")
    url = (
        f"https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
        f"?symbols={joined}&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json"
    )
    out = {}
    try:
        data = _http_get_json(url, timeout=4.5)
        quotes = data.get("FormattedQuoteResult", {}).get("FormattedQuote", [])
        if isinstance(quotes, dict):
            quotes = [quotes]

        for q in quotes:
            cnbc_sym = q.get("symbol", "")
            orig_sym = reverse_map.get(cnbc_sym)
            if not orig_sym:
                continue

            price = _safe_float(q.get("last"))
            if price is None:
                continue

            prev_close = _safe_float(q.get("previous_day_closing"), price)
            change = _safe_float(q.get("change"))
            if change is None:
                change = 0.0 if str(q.get("change", "")).upper() == "UNCH" else (price - prev_close)
            change_pct = _safe_float(q.get("change_pct"))
            if change_pct is None:
                change_pct = (change / prev_close * 100.0) if prev_close else 0.0

            open_p = _safe_float(q.get("open"))
            high_p = _safe_float(q.get("high"))
            low_p = _safe_float(q.get("low"))
            if open_p == 0:
                open_p = prev_close
            if high_p == 0:
                high_p = max(price, prev_close)
            if low_p == 0:
                low_p = min(price, prev_close)

            raw_status = str(q.get("curmktstatus", "")).upper()
            market_state = "REGULAR" if "REG" in raw_status else ("CLOSED" if raw_status else "REGULAR")

            sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)

            out[orig_sym] = {
                "symbol": orig_sym,
                "code": orig_sym,
                "name": macro_names.get(orig_sym, orig_sym),
                "market": "國際",
                "price": price,
                "previousClose": prev_close,
                "change": change,
                "changePercent": change_pct,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "volume": None,
                "currency": "TWD" if orig_sym == "TWD=X" else "USD",
                "marketState": market_state,
                "timestamp": int(time.time()),
                "sparkline": sparkline,
                "source": "CNBC",
                "ok": True,
            }
    except Exception as exc:
        for sym in requested_macros:
            out[sym] = {"symbol": sym, "ok": False, "error": str(exc)}

    return out


def _chunked(seq, size):
    for i in range(0, len(seq), size):
        yield seq[i:i + size]


def fetch_cnbc_tw_fallback(requested_stocks):
    """當證交所 MIS 暫時限流或連線中斷時，透過 CNBC 分批並行取得台股上市與加權指數報價"""
    if not requested_stocks:
        return {}

    def _fetch_chunk(chunk):
        cnbc_to_orig = {}
        cnbc_syms = []
        for raw in chunk:
            sym = raw.strip().upper()
            if sym == "^TWII":
                cnbc_syms.append(".TWII")
                cnbc_to_orig[".TWII"] = raw
            else:
                code = sym.replace(".TWO", "").replace(".TW", "")
                cnbc_sym = f"{code}-TW"
                cnbc_syms.append(cnbc_sym)
                cnbc_to_orig[cnbc_sym] = raw

        joined = urllib.parse.quote("|".join(cnbc_syms), safe="")
        url = (
            f"https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
            f"?symbols={joined}&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json"
        )
        chunk_out = {}
        try:
            data = _http_get_json(url, timeout=4.5)
            quotes = data.get("FormattedQuoteResult", {}).get("FormattedQuote", [])
            if isinstance(quotes, dict):
                quotes = [quotes]

            for q in quotes:
                cnbc_sym = q.get("symbol", "")
                orig_req = cnbc_to_orig.get(cnbc_sym)
                if not orig_req:
                    continue

                price = _safe_float(q.get("last"))
                if price is None:
                    continue

                prev_close = _safe_float(q.get("previous_day_closing"), price)
                change = _safe_float(q.get("change"))
                if change is None:
                    change = 0.0 if str(q.get("change", "")).upper() == "UNCH" else (price - prev_close)
                change_pct = _safe_float(q.get("change_pct"))
                if change_pct is None:
                    change_pct = (change / prev_close * 100.0) if prev_close else 0.0

                open_p = _safe_float(q.get("open"), prev_close)
                high_p = _safe_float(q.get("high"), max(price, prev_close))
                low_p = _safe_float(q.get("low"), min(price, prev_close))
                volume = _safe_float(q.get("volume"))

                is_taiex = orig_req.strip().upper() == "^TWII"
                code = "T00" if is_taiex else orig_req.strip().upper().replace(".TWO", "").replace(".TW", "")
                info = CATALOG_BY_CODE.get(code)
                canonical_sym = "^TWII" if is_taiex else (info["symbol"] if info else f"{code}.TW")
                name = "台灣加權指數" if is_taiex else ((info["name"] if info else None) or q.get("name") or code)
                market_label = (
                    "大盤指數"
                    if is_taiex
                    else (info["market"] if info else ("ETF" if code.startswith("00") else "上市"))
                )
                raw_status = str(q.get("curmktstatus", "")).upper()
                market_state = "REGULAR" if "REG" in raw_status else "CLOSED"
                sparkline = _update_sparkline(canonical_sym, price, prev_close, open_p, low_p, high_p)

                chunk_out[orig_req] = {
                    "symbol": orig_req,
                    "canonicalSymbol": canonical_sym,
                    "code": code,
                    "name": name,
                    "market": market_label,
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "volume": int(volume) if volume is not None else None,
                    "currency": "TWD",
                    "marketState": market_state,
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "CNBC",
                    "ok": True,
                }
        except Exception:
            pass
        return chunk_out

    chunks = list(_chunked(requested_stocks, 30))
    if len(chunks) == 1:
        return _fetch_chunk(chunks[0])

    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(chunks))) as pool:
        for res in pool.map(_fetch_chunk, chunks):
            out.update(res)
    return out


def fetch_cnyes_tw_stocks(requested_stocks):
    """透過鉅亨網 Anue 即時行情 API 批次並行取得台股上市 / 上櫃 / ETF 與加權指數即時盤中價格（零延遲、無高頻斷線）"""
    if not requested_stocks:
        return {}

    def _fetch_chunk(chunk):
        cnyes_to_orig = {}
        cnyes_syms = []
        for raw in chunk:
            sym = raw.strip().upper()
            if sym == "^TWII":
                csym = "TWS:TSE01:INDEX"
            elif sym == "^TWOII":
                csym = "TWS:OTC01:INDEX"
            elif sym == "TXF=F":
                csym = "TWF:TXF:FUTURES"
            else:
                code = sym.replace(".TWO", "").replace(".TW", "")
                csym = f"TWS:{code}:STOCK"
            cnyes_to_orig[csym] = raw
            cnyes_syms.append(csym)

        joined = urllib.parse.quote(",".join(cnyes_syms), safe=",:")
        url = f"https://ws.api.cnyes.com/ws/api/v1/quote/quotes/{joined}"
        chunk_out = {}
        try:
            data = _http_get_json(url, timeout=4.0)
            rows = data.get("data") or []
            if not isinstance(rows, list):
                return chunk_out

            for row in rows:
                csym = str(row.get("0", "")).strip()
                orig_req = cnyes_to_orig.get(csym)
                if not orig_req:
                    continue

                price = _safe_float(row.get("6"))
                prev_close = _safe_float(row.get("21"))
                if price is None:
                    price = prev_close
                if price is None:
                    continue
                if prev_close is None:
                    prev_close = price

                change = _safe_float(row.get("11"), price - prev_close)
                change_pct = _safe_float(row.get("56"), (change / prev_close * 100.0) if prev_close else 0.0)
                open_p = _safe_float(row.get("19"), prev_close)
                high_p = _safe_float(row.get("12"), max(price, prev_close))
                low_p = _safe_float(row.get("13"), min(price, prev_close))
                limit_up = _safe_float(row.get("75"))
                limit_down = _safe_float(row.get("76"))
                is_limit_up = bool(limit_up and limit_up > 0 and price >= limit_up - 1e-6)
                is_limit_down = bool(limit_down and limit_down > 0 and price <= limit_down + 1e-6)
                vol_lots = _safe_float(row.get("800001"))
                if vol_lots is None:
                    vol_lots = _safe_float(row.get("200013"))
                turnover_raw = _safe_float(row.get("200067"))
                turnover_billion = round(turnover_raw / 1e8, 2) if (turnover_raw is not None and turnover_raw > 0) else None
                is_taiex = (csym == "TWS:TSE01:INDEX")
                is_otc_idx = (csym == "TWS:OTC01:INDEX")
                is_txf = (csym == "TWF:TXF:FUTURES")
                is_index = is_taiex or is_otc_idx or is_txf
                volume_shares = None if is_index else (int(round(vol_lots * 1000)) if vol_lots is not None else None)

                code = (
                    "T00" if is_taiex
                    else ("O00" if is_otc_idx else ("TXF" if is_txf else str(row.get("200010") or orig_req.replace(".TWO", "").replace(".TW", "")).strip().upper()))
                )
                info = CATALOG_BY_CODE.get(code)
                canonical_sym = "^TWII" if is_taiex else ("^TWOII" if is_otc_idx else ("TXF=F" if is_txf else (info["symbol"] if info else orig_req)))
                name = (
                    "台灣加權指數" if is_taiex
                    else ("上櫃指數 OTC" if is_otc_idx else ("台指期" if is_txf else ((info["name"] if info else None) or row.get("200009") or code)))
                )
                market_label = (
                    "大盤指數"
                    if is_taiex
                    else (
                        "櫃買指數"
                        if is_otc_idx
                        else (
                            "台指期貨"
                            if is_txf
                            else (
                                info["market"]
                                if info
                                else ("ETF" if (code.startswith("00") or row.get("200061") == "ETF") else "上市")
                            )
                        )
                    )
                )

                trade_ts = int(_safe_float(row.get("200007"), time.time()))
                is_open_session = bool(row.get("800008"))
                market_state = "REGULAR" if is_open_session else "CLOSED"
                sparkline = _update_sparkline(canonical_sym, price, prev_close, open_p, low_p, high_p)

                chunk_out[orig_req] = {
                    "symbol": orig_req,
                    "canonicalSymbol": canonical_sym,
                    "code": code,
                    "name": name,
                    "market": market_label,
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "limitUp": limit_up,
                    "limitDown": limit_down,
                    "isLimitUp": is_limit_up,
                    "isLimitDown": is_limit_down,
                    "volume": volume_shares,
                    "turnoverBillion": turnover_billion,
                    "currency": "TWD",
                    "marketState": market_state,
                    "tradeTimestamp": trade_ts,
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "鉅亨即時",
                    "ok": True,
                }
        except Exception:
            pass
        return chunk_out

    chunks = list(_chunked(requested_stocks, 35))
    if len(chunks) == 1:
        return _fetch_chunk(chunks[0])

    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(chunks))) as pool:
        for res in pool.map(_fetch_chunk, chunks):
            out.update(res)
    return out


def _parse_iso_utc_ts(iso_str) -> int:
    """將 2026-12-08T02:22:26Z 轉為 Unix timestamp (秒)"""
    if not iso_str:
        return int(time.time())
    try:
        s = str(iso_str).strip()
        if s.endswith("Z"):
            s = s[:-1]
        if "." in s:
            s = s.split(".")[0]
        tm = time.strptime(s, "%Y-%m-%dT%H:%M:%S")
        return int(calendar.timegm(tm))
    except Exception:
        return int(time.time())


def _get_tw_session_phase():
    """依台北時間 (UTC+8) 判斷台股交易時段：PRE_TRIAL(08:30-09:00)、OPEN(09:00-13:25)、CLOSE_TRIAL(13:25-13:30)、CLOSED"""
    tw_tm = time.gmtime(time.time() + 8 * 3600)
    if tw_tm.tm_wday >= 5:
        return "CLOSED"
    hhmm = tw_tm.tm_hour * 100 + tw_tm.tm_min
    if 830 <= hhmm < 900:
        return "PRE_TRIAL"
    if 900 <= hhmm < 1325:
        return "OPEN"
    if 1325 <= hhmm < 1330:
        return "CLOSE_TRIAL"
    return "CLOSED"


def fetch_yahoo_tw_stocks(requested_stocks):
    """透過 Yahoo 股市（精誠 Systex 同源即時行情）批次取得台股上市 / 上櫃 / ETF、加權 / 上櫃指數與 08:30-09:00 盤前試搓價（延遲僅 1-2 秒）"""
    global _YAHOO_TW_BACKOFF_UNTIL
    if not requested_stocks or time.time() < _YAHOO_TW_BACKOFF_UNTIL:
        return {}

    phase = _get_tw_session_phase()
    is_trial_window = phase in ("PRE_TRIAL", "CLOSE_TRIAL")

    def _rv(field, default=None):
        if isinstance(field, dict):
            return _safe_float(field.get("raw"), default)
        return _safe_float(field, default)

    def _fetch_chunk(chunk):
        global _YAHOO_TW_BACKOFF_UNTIL
        query_to_orig = {}
        query_syms = []
        for raw in chunk:
            sym = raw.strip().upper()
            if sym in ("^TWII", "^TWOII"):
                qsym = sym
            elif sym == "TXF=F":
                continue
            else:
                code = sym.replace(".TWO", "").replace(".TW", "")
                info = CATALOG_BY_CODE.get(code)
                if sym.endswith(".TW") or sym.endswith(".TWO"):
                    qsym = sym
                elif info:
                    qsym = info["symbol"]
                else:
                    qsym = f"{code}.TW"
            query_to_orig[qsym] = raw
            query_syms.append(qsym)

        if not query_syms:
            return {}

        joined = urllib.parse.quote(",".join(query_syms), safe=",")
        url = (
            "https://tw.stock.yahoo.com/_td-stock/api/resource/StockServices.stockList;"
            f"fields=avgPrice;symbols={joined}"
        )
        chunk_out = {}
        try:
            data = _http_get_json(url, timeout=4.5)
            if not isinstance(data, list):
                return chunk_out

            for item in data:
                qsym = str(item.get("symbol", "")).strip().upper()
                orig_req = query_to_orig.get(qsym)
                if not orig_req:
                    continue

                prev_close = _rv(item.get("regularMarketPreviousClose"))
                price = _rv(item.get("price"))
                bid_p = _rv(item.get("bid"))
                ask_p = _rv(item.get("ask"))

                # 08:30-09:00 盤前試搓或 13:25-13:30 尾盤試搓：若尚未正式成交，優先採用試搓價 / 委買價
                if price is None:
                    price = bid_p if bid_p is not None else (ask_p if ask_p is not None else prev_close)
                if price is None:
                    continue
                if prev_close is None:
                    prev_close = price

                change = _rv(item.get("change"), price - prev_close)
                change_pct = _rv(item.get("changePercent"), (change / prev_close * 100.0) if prev_close else 0.0)
                open_p = _rv(item.get("regularMarketOpen"), prev_close)
                high_p = _rv(item.get("regularMarketDayHigh"), max(price, prev_close))
                low_p = _rv(item.get("regularMarketDayLow"), min(price, prev_close))
                limit_up = _rv(item.get("limitUpPrice"))
                limit_down = _rv(item.get("limitDownPrice"))
                is_limit_up = bool(item.get("limitUp")) or bool(limit_up and limit_up > 0 and price >= limit_up - 1e-6)
                is_limit_down = bool(item.get("limitDown")) or bool(limit_down and limit_down > 0 and price <= limit_down + 1e-6)

                vol_raw = _rv(item.get("volume"))
                vol_k = _rv(item.get("volumeK"))
                single_vol_k = _rv(item.get("singleVolumeK"))
                turnover_m = _rv(item.get("turnoverM"))
                turnover_billion = round(turnover_m / 100.0, 2) if (turnover_m is not None and turnover_m > 0) else None

                is_taiex = (qsym == "^TWII")
                is_otc_idx = (qsym == "^TWOII")
                is_index = is_taiex or is_otc_idx
                volume_shares = None if is_index else (
                    int(round(vol_k * 1000)) if vol_k is not None else (int(vol_raw) if vol_raw is not None else None)
                )

                code = "T00" if is_taiex else ("O00" if is_otc_idx else qsym.replace(".TWO", "").replace(".TW", ""))
                info = CATALOG_BY_CODE.get(code)
                name = (
                    "台灣加權指數" if is_taiex
                    else ("上櫃指數 OTC" if is_otc_idx else ((info["name"] if info else None) or item.get("symbolName") or code))
                )
                market_label = (
                    "大盤指數" if is_taiex
                    else (
                        "櫃買指數" if is_otc_idx
                        else (
                            info["market"] if info
                            else ("ETF" if code.startswith("00") else ("上櫃" if qsym.endswith(".TWO") else "上市"))
                        )
                    )
                )

                raw_status = str(item.get("marketStatus", "")).lower()
                is_trial = is_trial_window and not is_index
                if is_trial:
                    market_state = "TRIAL"
                elif raw_status == "open":
                    market_state = "REGULAR"
                elif raw_status == "close":
                    market_state = "CLOSED"
                else:
                    market_state = "REGULAR"

                trade_ts = _parse_iso_utc_ts(item.get("regularMarketTime"))
                sparkline = _update_sparkline(qsym, price, prev_close, open_p, low_p, high_p)

                # 判斷最新成交為外盤買入 (buy: ↑) 或內盤賣出 (sell: ↓)
                trade_side = "flat"
                if not is_index:
                    if ask_p is not None and ask_p > 0 and price >= ask_p - 1e-6:
                        trade_side = "buy"
                    elif bid_p is not None and bid_p > 0 and price <= bid_p + 1e-6:
                        trade_side = "sell"
                    else:
                        with _CACHE_LOCK:
                            prev_q = _LAST_GOOD_QUOTE.get(orig_req)
                        if prev_q and prev_q.get("price") is not None:
                            if price > prev_q["price"]:
                                trade_side = "buy"
                            elif price < prev_q["price"]:
                                trade_side = "sell"
                            else:
                                trade_side = prev_q.get("tradeSide", "flat")

                sector_label = (
                    SUB_SECTOR_OVERRIDES.get(code)
                    or (info.get("sector") if info else None)
                    or (str(item.get("sectorName") or "").replace("業", "").replace("工業", "") or market_label)
                )

                chunk_out[orig_req] = {
                    "symbol": orig_req,
                    "canonicalSymbol": qsym,
                    "code": code,
                    "name": name,
                    "market": market_label,
                    "sector": sector_label,
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "limitUp": limit_up,
                    "limitDown": limit_down,
                    "isLimitUp": is_limit_up,
                    "isLimitDown": is_limit_down,
                    "isTrialMatch": is_trial,
                    "trialLabel": "盤前試搓" if phase == "PRE_TRIAL" else ("尾盤試搓" if phase == "CLOSE_TRIAL" else ""),
                    "trialVolumeLots": int(round(single_vol_k)) if (is_trial and single_vol_k is not None) else None,
                    "tradeSide": trade_side,
                    "singleVolumeLots": int(round(single_vol_k)) if single_vol_k is not None else None,
                    "volume": volume_shares,
                    "turnoverBillion": turnover_billion,
                    "currency": "TWD",
                    "marketState": market_state,
                    "tradeTimestamp": trade_ts,
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "Yahoo即時(精誠)",
                    "ok": True,
                }
        except Exception as exc:
            if "999" in str(exc) or "429" in str(exc):
                _YAHOO_TW_BACKOFF_UNTIL = time.time() + 20.0
        return chunk_out

    chunks = list(_chunked(requested_stocks, 35))
    if len(chunks) == 1:
        return _fetch_chunk(chunks[0])

    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(chunks))) as pool:
        for res in pool.map(_fetch_chunk, chunks):
            out.update(res)
    return out


def fetch_twse_trial_overlay(requested_stocks):
    """盤前 08:30-09:00 與尾盤 13:25-13:30 試搓期間，優先嘗試證交所官方 MIS 取得最精準試搓價 (pz) 與試搓量 (ps)"""
    global _TWSE_BACKOFF_UNTIL
    if not requested_stocks or time.time() < _TWSE_BACKOFF_UNTIL:
        return {}
    phase = _get_tw_session_phase()
    if phase not in ("PRE_TRIAL", "CLOSE_TRIAL"):
        return {}

    ex_channels = []
    req_by_code = {}
    for raw in requested_stocks[:30]:
        sym = raw.strip().upper()
        if sym in ("^TWII", "^TWOII", "TXF=F"):
            continue
        code = sym.replace(".TWO", "").replace(".TW", "")
        info = CATALOG_BY_CODE.get(code)
        req_by_code[code] = raw
        if sym.endswith(".TWO") or (info and info["market"] == "上櫃"):
            ex_channels.append(f"otc_{code}.tw")
        else:
            ex_channels.append(f"tse_{code}.tw")

    if not ex_channels:
        return {}

    out = {}
    try:
        url = (
            "https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
            f"?ex_ch={urllib.parse.quote('|'.join(ex_channels), safe='|')}&json=1&delay=0"
        )
        data = _http_get_json(url, timeout=3.5)
        for m in (data.get("msgArray") or []):
            code = str(m.get("c", "")).strip().upper()
            orig_req = req_by_code.get(code)
            if not orig_req:
                continue
            pz = _safe_float(m.get("pz"))
            z = _safe_float(m.get("z"))
            prev_close = _safe_float(m.get("y"))
            trial_price = pz if (pz is not None and pz > 0) else z
            if trial_price is None or trial_price <= 0:
                continue
            if prev_close is None or prev_close <= 0:
                prev_close = trial_price
            ps = _safe_float(m.get("ps"))
            limit_up = _safe_float(m.get("u"))
            limit_down = _safe_float(m.get("w"))
            change = trial_price - prev_close
            change_pct = (change / prev_close * 100.0) if prev_close else 0.0
            info = CATALOG_BY_CODE.get(code)
            out[orig_req] = {
                "symbol": orig_req,
                "canonicalSymbol": info["symbol"] if info else orig_req,
                "code": code,
                "name": (info["name"] if info else None) or m.get("n") or code,
                "market": info["market"] if info else ("上櫃" if m.get("ex") == "otc" else "上市"),
                "price": trial_price,
                "previousClose": prev_close,
                "change": change,
                "changePercent": change_pct,
                "open": _safe_float(m.get("o"), trial_price),
                "high": _safe_float(m.get("h"), trial_price),
                "low": _safe_float(m.get("l"), trial_price),
                "limitUp": limit_up,
                "limitDown": limit_down,
                "isLimitUp": bool(limit_up and limit_up > 0 and trial_price >= limit_up - 1e-6),
                "isLimitDown": bool(limit_down and limit_down > 0 and trial_price <= limit_down + 1e-6),
                "isTrialMatch": True,
                "trialLabel": "盤前試搓" if phase == "PRE_TRIAL" else "尾盤試搓",
                "trialVolumeLots": int(round(ps)) if ps is not None else None,
                "volume": int(round(ps * 1000)) if ps is not None else None,
                "currency": "TWD",
                "marketState": "TRIAL",
                "tradeTimestamp": int(time.time()),
                "timestamp": int(time.time()),
                "sparkline": _update_sparkline(info["symbol"] if info else orig_req, trial_price, prev_close),
                "source": "證交所試搓",
                "ok": True,
            }
    except Exception:
        _TWSE_BACKOFF_UNTIL = time.time() + 20.0
    return out


def fetch_taifex_txf():
    """透過台灣期交所官方 MIS API 自動切換「日盤 (08:45-14:59)」與「夜盤 (15:00-08:44)」，隨時取得 0 秒延遲最新台指期近月報價"""
    tw_tm = time.gmtime(time.time() + 8 * 3600)
    hhmm = tw_tm.tm_hour * 100 + tw_tm.tm_min
    is_day_window = (845 <= hhmm < 1500)
    order = [("0", "日盤"), ("1", "夜盤")] if is_day_window else [("1", "夜盤"), ("0", "日盤")]

    for mtype, session_name in order:
        try:
            req = urllib.request.Request(
                "https://mis.taifex.com.tw/futures/api/getQuoteList",
                data=json.dumps({
                    "MarketType": mtype,
                    "SymbolType": "F",
                    "KindID": "1",
                    "CID": "TXF",
                    "ExpireMonth": "",
                    "RowSize": "全部",
                    "PageNo": "",
                    "SortColumn": "",
                    "AscDesc": "A",
                }).encode("utf-8"),
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3.0, context=SSL_CTX) as resp:
                td = json.loads(resp.read().decode("utf-8", errors="replace"))
            qlist = (td.get("RtData") or {}).get("QuoteList") or []
            # 挑選第一個單月期貨契約（日盤為 -F、夜盤為 -M，跳過現貨 TXF-S 與跨月價差）
            front = None
            for q in qlist:
                sid = str(q.get("SymbolID", ""))
                if (sid.endswith("-F") or sid.endswith("-M")) and "/" not in sid and not sid.startswith("TXF-S"):
                    p = _safe_float(q.get("CLastPrice"))
                    if p is not None and p > 0:
                        front = q
                        break
            if not front:
                continue

            price = _safe_float(front.get("CLastPrice"))
            prev_close = _safe_float(front.get("CRefPrice"), price)
            change = _safe_float(front.get("CDiff"), price - prev_close)
            change_pct = _safe_float(front.get("CDiffRate"), (change / prev_close * 100.0) if prev_close else 0.0)
            open_p = _safe_float(front.get("COpenPrice"), prev_close)
            high_p = _safe_float(front.get("CHighPrice"), max(price, prev_close))
            low_p = _safe_float(front.get("CLowPrice"), min(price, prev_close))
            sparkline = _update_sparkline(f"TXF=F_{mtype}", price, prev_close, open_p, low_p, high_p)

            return {
                "TXF=F": {
                    "symbol": "TXF=F",
                    "canonicalSymbol": "TXF=F",
                    "code": "TXF",
                    "name": f"台指期{session_name}",
                    "sessionTag": "台指夜" if mtype == "1" else "台指期",
                    "market": f"台指期{session_name}",
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "volume": None,
                    "currency": "TWD",
                    "marketState": "REGULAR",
                    "tradeTimestamp": int(time.time()),
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": f"期交所{session_name}MIS",
                    "ok": True,
                }
            }
        except Exception:
            continue
    return {}


def fetch_twse_stocks(requested_stocks):
    """極速即時引擎：台指期優先期交所官方MIS；台股盤中優先 Yahoo精誠(1-2秒延遲)，盤前08:30-09:00整合試搓價"""
    if not requested_stocks:
        return {}

    out = {}
    phase = _get_tw_session_phase()

    # 1. 台指期優先由期交所官方 MIS 取得（0 秒延遲），失敗退回鉅亨
    txf_reqs = [r for r in requested_stocks if r.strip().upper() == "TXF=F"]
    non_txf = [r for r in requested_stocks if r.strip().upper() != "TXF=F"]

    if txf_reqs:
        txf_res = fetch_taifex_txf()
        if txf_res:
            out.update(txf_res)
        else:
            out.update(fetch_cnyes_tw_stocks(txf_reqs))

    # 2. 若在 08:30-09:00 盤前試搓或 13:25-13:30 尾盤試搓，優先嘗試證交所官方試搓 (pz/ps)
    if non_txf and phase in ("PRE_TRIAL", "CLOSE_TRIAL"):
        trial_res = fetch_twse_trial_overlay(non_txf)
        out.update(trial_res)

    # 3. 主力：Yahoo 股市（精誠 Systex 同源，盤中僅 1-2 秒延遲，且支援 08:30-09:00 盤前試搓價）
    need_yahoo = [r for r in non_txf if r not in out]
    if need_yahoo:
        out.update(fetch_yahoo_tw_stocks(need_yahoo))

    # 4. 備援 1：若有未命中（例如 Yahoo 暫時退避），交由鉅亨網補齊
    missing = [r for r in requested_stocks if r not in out]
    if missing:
        out.update(fetch_cnyes_tw_stocks(missing))

    # 5. 備援 2：最後仍缺漏者交由 CNBC 補齊
    missing = [r for r in requested_stocks if r not in out]
    if missing:
        out.update(fetch_cnbc_tw_fallback(missing))

    for raw in requested_stocks:
        if raw not in out:
            out[raw] = {"symbol": raw, "ok": False, "error": "暫無法取得報價"}

    return out


ASIA_SYMBOLS_SET = {"^HSI", "000001.SS", "^KS11", "^N225", "^VNINDEX"}
US_SYMBOLS_SET = {"^DJI", "^IXIC", "^SOX"}

ASIA_META = {
    "^HSI": {"name": "香港恆生指數", "em": "100.HSI", "tv": "HSI:HSI"},
    "000001.SS": {"name": "中國上證指數", "em": "1.000001", "tv": "SSE:000001"},
    "^KS11": {"name": "韓國 KOSPI", "em": "100.KS11", "tv": "KRX:KOSPI"},
    "^N225": {"name": "日本日經 225", "em": "100.N225", "tv": "TVC:NI225"},
    "^VNINDEX": {"name": "越南胡志明指數", "em": "100.VNINDEX", "tv": "HOSE:VNINDEX"},
}


def _get_asia_market_state(sym: str) -> str:
    """依台灣時間 (UTC+8) 精準判斷亞洲五大股市目前是否為正規盤中交易時段"""
    tw_tm = time.gmtime(time.time() + 8 * 3600)
    if tw_tm.tm_wday >= 5:
        return "CLOSED"
    hhmm = tw_tm.tm_hour * 100 + tw_tm.tm_min
    if sym == "^N225":
        return "REGULAR" if (800 <= hhmm <= 1030 or 1130 <= hhmm <= 1430) else "CLOSED"
    if sym == "^KS11":
        return "REGULAR" if (800 <= hhmm <= 1430) else "CLOSED"
    if sym == "^HSI":
        return "REGULAR" if (930 <= hhmm <= 1200 or 1300 <= hhmm <= 1600) else "CLOSED"
    if sym == "000001.SS":
        return "REGULAR" if (930 <= hhmm <= 1130 or 1300 <= hhmm <= 1500) else "CLOSED"
    if sym == "^VNINDEX":
        return "REGULAR" if (1000 <= hhmm <= 1230 or 1400 <= hhmm <= 1545) else "CLOSED"
    return "CLOSED"


def fetch_asia_markets(requested_asia):
    """零延遲亞洲五大股市引擎：
    1. 優先 TradingView Global Scanner，且僅採納 mode == 'streaming' 的真正 0 秒即時標的（港股 HSI:HSI / 韓股 KRX:KOSPI / 日經 TVC:NI225），自動跳過 15 分鐘延遲的 SSE/HOSE
    2. 次優先新浪即時行情（sh000001 上證 0 秒即時、rt_hkHSI / b_KOSPI / b_NKY / b_VNINDEX，本機與 Render 雲端皆不擋 IP）
    3. 最後備援東方財富 / CNBC"""
    if not requested_asia:
        return {}

    out = {}

    # 1. 主來源：TradingView Global Scanner（僅取 streaming 零延遲標的：HSI / KOSPI / NI225）
    try:
        tv_to_orig = {
            ASIA_META[s]["tv"]: s
            for s in requested_asia
            if s in ASIA_META and s in ("^HSI", "^KS11", "^N225")
        }
        if tv_to_orig:
            req = urllib.request.Request(
                "https://scanner.tradingview.com/global/scan",
                data=json.dumps({
                    "symbols": {"tickers": list(tv_to_orig.keys())},
                    "columns": ["close", "change", "change_abs", "open", "high", "low", "update_mode"],
                }).encode("utf-8"),
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3.0, context=SSL_CTX) as resp:
                td = json.loads(resp.read().decode("utf-8", errors="replace"))
            for row in td.get("data") or []:
                orig_sym = tv_to_orig.get(row.get("s"))
                vals = row.get("d") or []
                if not orig_sym or len(vals) < 7 or vals[0] is None:
                    continue
                if str(vals[6] or "") != "streaming":
                    continue
                price = float(vals[0])
                change_pct = float(vals[1] or 0.0)
                change = float(vals[2] or 0.0)
                prev_close = price - change
                open_p = float(vals[3] or prev_close)
                high_p = float(vals[4] or max(price, prev_close))
                low_p = float(vals[5] or min(price, prev_close))
                sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)
                out[orig_sym] = {
                    "symbol": orig_sym,
                    "code": orig_sym,
                    "name": ASIA_META[orig_sym]["name"],
                    "market": "亞洲股市",
                    "price": round(price, 2),
                    "previousClose": round(prev_close, 2),
                    "change": round(change, 2),
                    "changePercent": round(change_pct, 2),
                    "open": round(open_p, 2),
                    "high": round(high_p, 2),
                    "low": round(low_p, 2),
                    "volume": None,
                    "currency": "PTS",
                    "marketState": _get_asia_market_state(orig_sym),
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "TradingView即時",
                    "ok": True,
                }
    except Exception:
        pass

    # 2. 零延遲補齊（上證 000001.SS 主力 + Render 雲端五國全即時）：新浪即時行情
    missing = [s for s in requested_asia if s not in out]
    if missing:
        sina_asia_map = {
            "^HSI": "rt_hkHSI",
            "000001.SS": "sh000001",
            "^KS11": "b_KOSPI",
            "^N225": "b_NKY",
            "^VNINDEX": "b_VNINDEX",
        }
        req_keys = [sina_asia_map[s] for s in missing if s in sina_asia_map]
        key_to_orig = {sina_asia_map[s]: s for s in missing if s in sina_asia_map}
        if req_keys:
            try:
                url = f"https://hq.sinajs.cn/list={','.join(req_keys)}"
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": USER_AGENT, "Referer": "https://finance.sina.com.cn/"},
                )
                with urllib.request.urlopen(req, timeout=3.5, context=SSL_CTX) as resp:
                    raw_text = resp.read().decode("gbk", errors="ignore")
                for line in raw_text.splitlines():
                    if "hq_str_" not in line or '="' not in line:
                        continue
                    skey = line.split("hq_str_", 1)[1].split("=", 1)[0].strip()
                    orig_sym = key_to_orig.get(skey)
                    if not orig_sym:
                        continue
                    payload = line.split('="', 1)[1].rsplit('"', 1)[0]
                    parts = payload.split(",")
                    price = prev_close = open_p = high_p = low_p = change = change_pct = None

                    if skey == "sh000001" and len(parts) >= 6:
                        open_p = _safe_float(parts[1])
                        prev_close = _safe_float(parts[2])
                        price = _safe_float(parts[3])
                        high_p = _safe_float(parts[4])
                        low_p = _safe_float(parts[5])
                    elif skey == "rt_hkHSI" and len(parts) >= 9:
                        open_p = _safe_float(parts[2])
                        prev_close = _safe_float(parts[3])
                        high_p = _safe_float(parts[4])
                        low_p = _safe_float(parts[5])
                        price = _safe_float(parts[6])
                        change = _safe_float(parts[7])
                        change_pct = _safe_float(parts[8])
                    elif skey in ("b_KOSPI", "b_NKY", "b_VNINDEX") and len(parts) >= 4:
                        price = _safe_float(parts[1])
                        change = _safe_float(parts[2])
                        change_pct = _safe_float(parts[3])
                        if len(parts) >= 12:
                            open_p = _safe_float(parts[8])
                            prev_close = _safe_float(parts[9])
                            high_p = _safe_float(parts[10])
                            low_p = _safe_float(parts[11])
                        elif price is not None and change is not None:
                            prev_close = price - change

                    if price is None or price <= 0:
                        continue
                    if prev_close is None or prev_close <= 0:
                        prev_close = (price - change) if change is not None else price
                    if change is None:
                        change = price - prev_close
                    if change_pct is None:
                        change_pct = (change / prev_close * 100.0) if prev_close else 0.0
                    if open_p is None or open_p <= 0:
                        open_p = prev_close
                    if high_p is None or high_p <= 0:
                        high_p = max(price, prev_close)
                    if low_p is None or low_p <= 0:
                        low_p = min(price, prev_close)

                    sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)
                    out[orig_sym] = {
                        "symbol": orig_sym,
                        "code": orig_sym,
                        "name": ASIA_META[orig_sym]["name"],
                        "market": "亞洲股市",
                        "price": round(price, 2),
                        "previousClose": round(prev_close, 2),
                        "change": round(change, 2),
                        "changePercent": round(change_pct, 2),
                        "open": round(open_p, 2),
                        "high": round(high_p, 2),
                        "low": round(low_p, 2),
                        "volume": None,
                        "currency": "PTS",
                        "marketState": _get_asia_market_state(orig_sym),
                        "timestamp": int(time.time()),
                        "sparkline": sparkline,
                        "source": "Sina即時",
                        "ok": True,
                    }
            except Exception:
                pass

    # 3. 備援 1：東方財富即時推播
    missing = [s for s in requested_asia if s not in out]
    if missing:
        try:
            secids = []
            code_to_orig = {}
            for sym in missing:
                meta = ASIA_META.get(sym)
                if not meta:
                    continue
                secids.append(meta["em"])
                code_to_orig[meta["em"].split(".", 1)[1]] = sym

            if secids:
                url = (
                    "https://push2.eastmoney.com/api/qt/ulist.np/get"
                    f"?fltt=2&fields=f2,f3,f4,f12,f14,f15,f16,f17,f18&secids={','.join(secids)}"
                )
                d = _http_get_json(url, timeout=3.0)
                for it in (d.get("data") or {}).get("diff") or []:
                    f12 = str(it.get("f12", "")).strip()
                    orig_sym = code_to_orig.get(f12)
                    if not orig_sym:
                        continue
                    price = _safe_float(it.get("f2"))
                    prev_close = _safe_float(it.get("f18"))
                    if price is None:
                        price = prev_close
                    if price is None:
                        continue
                    if prev_close is None:
                        prev_close = price
                    change = _safe_float(it.get("f4"), price - prev_close)
                    change_pct = _safe_float(it.get("f3"), (change / prev_close * 100.0) if prev_close else 0.0)
                    open_p = _safe_float(it.get("f17"), prev_close)
                    high_p = _safe_float(it.get("f15"), max(price, prev_close))
                    low_p = _safe_float(it.get("f16"), min(price, prev_close))
                    sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)

                    out[orig_sym] = {
                        "symbol": orig_sym,
                        "code": orig_sym,
                        "name": ASIA_META[orig_sym]["name"],
                        "market": "亞洲股市",
                        "price": round(price, 2),
                        "previousClose": round(prev_close, 2),
                        "change": round(change, 2),
                        "changePercent": round(change_pct, 2),
                        "open": round(open_p, 2) if open_p is not None else round(prev_close, 2),
                        "high": round(high_p, 2) if high_p is not None else round(price, 2),
                        "low": round(low_p, 2) if low_p is not None else round(price, 2),
                        "volume": None,
                        "currency": "PTS",
                        "marketState": _get_asia_market_state(orig_sym),
                        "timestamp": int(time.time()),
                        "sparkline": sparkline,
                        "source": "EastMoney即時",
                        "ok": True,
                    }
        except Exception:
            pass

    # 3. 備援 2：CNBC
    missing = [s for s in requested_asia if s not in out]
    if missing:
        out.update(fetch_cnbc_macros(missing))

    return out


def fetch_tradingview_usdtwd():
    """極速精準美金匯率引擎：
    1. 優先新浪全球外匯即期 (fx_susdtwd，0.26s、貼近台北外匯實盤、完整開高低昨收，本機與 Render 雲端皆不擋)
    2. 備援 1：CNBC 即時匯率 (TWD=)
    3. 備援 2：TradingView FX_IDC:USDTWD"""
    # 1. 主來源：新浪全球銀行間即期匯率 (fx_susdtwd)
    try:
        req = urllib.request.Request(
            "https://hq.sinajs.cn/list=fx_susdtwd",
            headers={
                "User-Agent": USER_AGENT,
                "Referer": "https://finance.sina.com.cn/",
            },
        )
        with urllib.request.urlopen(req, timeout=3.5, context=SSL_CTX) as resp:
            raw_text = resp.read().decode("gbk", errors="ignore").strip()
        if '="' in raw_text:
            payload = raw_text.split('="', 1)[1].rsplit('"', 1)[0]
            parts = payload.split(",")
            if len(parts) >= 12:
                price = _safe_float(parts[1])
                if price is not None and price > 0:
                    prev_close = _safe_float(parts[3], price)
                    open_p = _safe_float(parts[5], prev_close)
                    high_p = _safe_float(parts[6], max(price, prev_close))
                    low_p = _safe_float(parts[7], min(price, prev_close))
                    change = _safe_float(parts[11], price - prev_close)
                    change_pct = _safe_float(parts[10], (change / prev_close * 100.0) if prev_close else 0.0)
                    if open_p == 0:
                        open_p = prev_close
                    if high_p == 0:
                        high_p = max(price, prev_close)
                    if low_p == 0:
                        low_p = min(price, prev_close)

                    trade_ts = int(time.time())
                    try:
                        t_str = parts[0].strip()
                        d_str = parts[17].strip() if len(parts) > 17 else ""
                        if d_str and t_str and len(d_str) == 10 and len(t_str) == 8:
                            tm = time.strptime(f"{d_str} {t_str}", "%Y-%m-%d %H:%M:%S")
                            trade_ts = int(calendar.timegm(tm)) - 8 * 3600
                    except Exception:
                        pass

                    sparkline = _update_sparkline("TWD=X", price, prev_close, open_p, low_p, high_p)
                    return {
                        "TWD=X": {
                            "symbol": "TWD=X",
                            "code": "TWD=X",
                            "name": "美金匯率",
                            "market": "國際",
                            "price": round(price, 3),
                            "previousClose": round(prev_close, 3),
                            "change": round(change, 3),
                            "changePercent": round(change_pct, 2),
                            "open": round(open_p, 3),
                            "high": round(high_p, 3),
                            "low": round(low_p, 3),
                            "volume": None,
                            "currency": "TWD",
                            "marketState": "REGULAR",
                            "tradeTimestamp": trade_ts,
                            "timestamp": int(time.time()),
                            "sparkline": sparkline,
                            "source": "Sina即期匯率",
                            "ok": True,
                        }
                    }
    except Exception:
        pass

    # 2. 備援 1：CNBC 即時匯率 (TWD=)
    cnbc_res = fetch_cnbc_macros(["TWD=X"])
    if cnbc_res.get("TWD=X", {}).get("ok"):
        return cnbc_res

    # 3. 備援 2：TradingView FX_IDC:USDTWD
    try:
        req = urllib.request.Request(
            "https://scanner.tradingview.com/forex/scan",
            data=json.dumps({
                "symbols": {"tickers": ["FX_IDC:USDTWD"]},
                "columns": ["close", "change", "change_abs", "open", "high", "low"],
            }).encode("utf-8"),
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=4.0, context=SSL_CTX) as resp:
            d = json.loads(resp.read().decode("utf-8", errors="replace"))
        rows = d.get("data") or []
        if not rows or not rows[0].get("d"):
            raise ValueError("Empty TradingView FX response")
        vals = rows[0]["d"]
        price = _safe_float(vals[0])
        if price is None:
            raise ValueError("Missing FX price")
        change_pct = _safe_float(vals[1], 0.0)
        change = _safe_float(vals[2], 0.0)
        prev_close = round(price - change, 4)
        open_p = _safe_float(vals[3], prev_close)
        high_p = _safe_float(vals[4], max(price, prev_close))
        low_p = _safe_float(vals[5], min(price, prev_close))
        sparkline = _update_sparkline("TWD=X", price, prev_close, open_p, low_p, high_p)
        return {
            "TWD=X": {
                "symbol": "TWD=X",
                "code": "TWD=X",
                "name": "美金匯率",
                "market": "國際",
                "price": round(price, 3),
                "previousClose": round(prev_close, 3),
                "change": round(change, 3),
                "changePercent": round(change_pct, 2),
                "open": round(open_p, 3),
                "high": round(high_p, 3),
                "low": round(low_p, 3),
                "volume": None,
                "currency": "TWD",
                "marketState": "REGULAR",
                "timestamp": int(time.time()),
                "sparkline": sparkline,
                "source": "TradingView FX_IDC",
                "ok": True,
            }
        }
    except Exception:
        return cnbc_res


def fetch_sina_futures(requested_futures):
    """零延遲國際期貨報價引擎：
    - 小納指 (NQ=F) / 黃金 (GC=F)：優先新浪全球期貨即時串流 (0-1 秒延遲)，失敗退回 CNBC
    - 布蘭特原油 (BZ=F)：優先 TradingView TVC:UKOIL (streaming 0 秒即時，與 ICE 近月契約一致)，備援 CNBC @LCO.1（避免新浪 hf_OIL 提早換月造成價差斷層）"""
    if not requested_futures:
        return {}

    sina_map = {
        "NQ=F": ("hf_NQ", "小納斯達克 100 期貨", "CME 期貨"),
        "GC=F": ("hf_GC", "黃金期貨", "COMEX 期貨"),
    }

    out = {}

    # 布蘭特原油 (BZ=F) 優先 TradingView TVC:UKOIL (streaming 0 秒即時，與 CNBC @LCO.1 近月完全同價位)
    if "BZ=F" in requested_futures:
        try:
            req = urllib.request.Request(
                "https://scanner.tradingview.com/global/scan",
                data=json.dumps({
                    "symbols": {"tickers": ["TVC:UKOIL"]},
                    "columns": ["close", "change", "change_abs", "open", "high", "low", "update_mode"],
                }).encode("utf-8"),
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=3.0, context=SSL_CTX) as resp:
                td = json.loads(resp.read().decode("utf-8", errors="replace"))
            rows = td.get("data") or []
            if rows and len(rows[0].get("d") or []) >= 7 and rows[0]["d"][0] is not None:
                vals = rows[0]["d"]
                price = float(vals[0])
                change_pct = float(vals[1] or 0.0)
                change = float(vals[2] or 0.0)
                prev_close = price - change
                open_p = float(vals[3] or prev_close)
                high_p = float(vals[4] or max(price, prev_close))
                low_p = float(vals[5] or min(price, prev_close))
                sparkline = _update_sparkline("BZ=F", price, prev_close, open_p, low_p, high_p)
                out["BZ=F"] = {
                    "symbol": "BZ=F",
                    "code": "BZ=F",
                    "name": "布蘭特原油",
                    "market": "國際",
                    "price": round(price, 2),
                    "previousClose": round(prev_close, 2),
                    "change": round(change, 2),
                    "changePercent": round(change_pct, 2),
                    "open": round(open_p, 2),
                    "high": round(high_p, 2),
                    "low": round(low_p, 2),
                    "volume": None,
                    "currency": "USD",
                    "marketState": "REGULAR",
                    "tradeTimestamp": int(time.time()),
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "TradingView即時(UKOIL)",
                    "ok": True,
                }
        except Exception:
            pass

    req_keys = []
    sina_to_orig = {}
    for sym in requested_futures:
        if sym in sina_map:
            skey = sina_map[sym][0]
            req_keys.append(skey)
            sina_to_orig[skey] = sym
    if req_keys:
        try:
            url = f"https://hq.sinajs.cn/list={','.join(req_keys)}"
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Referer": "https://finance.sina.com.cn/",
                },
            )
            with urllib.request.urlopen(req, timeout=3.5, context=SSL_CTX) as resp:
                raw_text = resp.read().decode("gbk", errors="ignore")

            for line in raw_text.splitlines():
                if "hq_str_" not in line or '="' not in line:
                    continue
                skey = line.split("hq_str_", 1)[1].split("=", 1)[0].strip()
                orig_sym = sina_to_orig.get(skey)
                if not orig_sym:
                    continue
                payload = line.split('="', 1)[1].rsplit('"', 1)[0]
                parts = payload.split(",")
                if len(parts) < 9:
                    continue

                price = _safe_float(parts[0])
                if price is None or price <= 0:
                    continue
                high_p = _safe_float(parts[4], price)
                low_p = _safe_float(parts[5], price)
                prev_close = _safe_float(parts[7], price)
                open_p = _safe_float(parts[8], prev_close)
                if high_p == 0:
                    high_p = max(price, prev_close)
                if low_p == 0:
                    low_p = min(price, prev_close)
                if open_p == 0:
                    open_p = prev_close

                change = price - prev_close
                change_pct = (change / prev_close * 100.0) if prev_close else 0.0

                trade_ts = int(time.time())
                try:
                    t_str = parts[6].strip()
                    d_str = parts[12].strip() if len(parts) > 12 else ""
                    if d_str and t_str and len(d_str) == 10 and len(t_str) == 8:
                        tm = time.strptime(f"{d_str} {t_str}", "%Y-%m-%d %H:%M:%S")
                        trade_ts = int(calendar.timegm(tm)) - 8 * 3600
                except Exception:
                    pass

                sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)
                out[orig_sym] = {
                    "symbol": orig_sym,
                    "code": orig_sym,
                    "name": sina_map[orig_sym][1],
                    "market": "國際",
                    "price": round(price, 2),
                    "previousClose": round(prev_close, 2),
                    "change": round(change, 2),
                    "changePercent": round(change_pct, 2),
                    "open": round(open_p, 2),
                    "high": round(high_p, 2),
                    "low": round(low_p, 2),
                    "volume": None,
                    "currency": "USD",
                    "marketState": "REGULAR",
                    "tradeTimestamp": trade_ts,
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": f"Sina即時({sina_map[orig_sym][2]})",
                    "ok": True,
                }
        except Exception:
            pass

    missing = [s for s in requested_futures if s not in out]
    if missing:
        out.update(fetch_cnbc_macros(missing))
    return out


def fetch_binance_btc():
    """優先透過 Binance 24/7 即時取得 BTCUSDT 報價，若失敗則自動退回 CNBC"""
    try:
        url = "https://api.binance.com/api/v3/ticker/24hr?symbol=BTCUSDT"
        d = _http_get_json(url, timeout=3.5)
        price = _safe_float(d.get("lastPrice"))
        if price is None:
            raise ValueError("Missing lastPrice")
        prev_close = _safe_float(d.get("prevClosePrice"), price)
        open_p = _safe_float(d.get("openPrice"), prev_close)
        high_p = _safe_float(d.get("highPrice"), max(price, prev_close))
        low_p = _safe_float(d.get("lowPrice"), min(price, prev_close))
        change = _safe_float(d.get("priceChange"), price - prev_close)
        change_pct = _safe_float(d.get("priceChangePercent"), (change / prev_close * 100.0) if prev_close else 0.0)
        sparkline = _update_sparkline("BTC-USD", price, prev_close, open_p, low_p, high_p)
        return {
            "BTC-USD": {
                "symbol": "BTC-USD",
                "code": "BTC",
                "name": "比特幣",
                "market": "加密貨幣",
                "price": price,
                "previousClose": prev_close,
                "change": change,
                "changePercent": change_pct,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "volume": _safe_float(d.get("volume")),
                "currency": "USD",
                "marketState": "REGULAR",
                "timestamp": int(time.time()),
                "sparkline": sparkline,
                "source": "Binance",
                "ok": True,
            }
        }
    except Exception:
        return fetch_cnbc_macros(["BTC-USD"])


def fetch_orderbook(raw_symbol: str):
    """取得台股個股即時五檔委買/委賣明細（優先使用 Yahoo 精誠 1-2 秒同源即時五檔，鉅亨作為備援）"""
    global _YAHOO_TW_BACKOFF_UNTIL
    sym = raw_symbol.strip().upper()
    if not sym:
        return {"ok": False, "error": "Invalid symbol"}

    code = sym.replace(".TWO", "").replace(".TW", "")
    info = CATALOG_BY_CODE.get(code)
    cache_key = code

    now = time.time()
    with _CACHE_LOCK:
        cached = _ORDERBOOK_CACHE.get(cache_key)
        if cached and (now - cached["fetched_at"]) < 0.85:
            return cached["data"]

    # 1. 主來源：Yahoo 股市（精誠 Systex 同源，1-2 秒即時五檔，與三竹同步跳動）
    if now >= _YAHOO_TW_BACKOFF_UNTIL:
        candidates = [info["symbol"]] if info else ([sym] if (sym.endswith(".TW") or sym.endswith(".TWO")) else [f"{code}.TW", f"{code}.TWO"])
        for cand in candidates:
            url = (
                "https://tw.stock.yahoo.com/_td-stock/api/resource/StockServices.stockList;"
                f"fields=avgPrice%2Corderbook;symbols={urllib.parse.quote(cand, safe='')}"
            )
            try:
                data = _http_get_json(url, timeout=4.0)
                if not isinstance(data, list) or not data:
                    continue
                item = data[0]

                def _rv(field, default=None):
                    if isinstance(field, dict):
                        return _safe_float(field.get("raw"), default)
                    return _safe_float(field, default)

                prev_close = _rv(item.get("regularMarketPreviousClose"))
                price = _rv(item.get("price"))
                if price is None:
                    price = _rv(item.get("bid"), prev_close)
                if price is None:
                    continue
                if prev_close is None:
                    prev_close = price

                change = _rv(item.get("change"), price - prev_close)
                change_pct = _rv(item.get("changePercent"), (change / prev_close * 100.0) if prev_close else 0.0)
                open_p = _rv(item.get("regularMarketOpen"), prev_close)
                high_p = _rv(item.get("regularMarketDayHigh"), max(price, prev_close))
                low_p = _rv(item.get("regularMarketDayLow"), min(price, prev_close))
                avg_p = _rv(item.get("avgPrice"))
                limit_up = _rv(item.get("limitUpPrice"))
                limit_down = _rv(item.get("limitDownPrice"))
                vol_k = _rv(item.get("volumeK"))
                single_vol_k = _rv(item.get("singleVolumeK"))
                vol_raw = _rv(item.get("volume"))
                volume_lots = int(round(vol_k)) if vol_k is not None else (int(round(vol_raw / 1000.0)) if vol_raw is not None else None)
                single_vol_lots = int(round(single_vol_k)) if single_vol_k is not None else None

                raw_ob = item.get("orderbook") or []
                levels = []
                total_bid = 0
                total_ask = 0
                for i in range(5):
                    row = raw_ob[i] if i < len(raw_ob) else {}
                    bid_p = _safe_float(row.get("bid"))
                    ask_p = _safe_float(row.get("ask"))
                    bid_v = int(row.get("bidVolK") or 0) if row.get("bidVolK") is not None else (
                        int(round((row.get("bidVol") or 0) / 1000.0)) if row.get("bidVol") else 0
                    )
                    ask_v = int(row.get("askVolK") or 0) if row.get("askVolK") is not None else (
                        int(round((row.get("askVol") or 0) / 1000.0)) if row.get("askVol") else 0
                    )
                    total_bid += bid_v
                    total_ask += ask_v
                    levels.append({
                        "level": i + 1,
                        "bid": bid_p,
                        "bidVol": bid_v,
                        "ask": ask_p,
                        "askVol": ask_v,
                    })

                market_label = (
                    info["market"]
                    if info
                    else ("ETF" if code.startswith("00") else ("上櫃" if cand.endswith(".TWO") else "上市"))
                )
                name = (info["name"] if info else None) or item.get("symbolName") or code

                result = {
                    "ok": True,
                    "symbol": cand,
                    "code": code,
                    "name": name,
                    "market": market_label,
                    "sector": SUB_SECTOR_OVERRIDES.get(code) or (info.get("sector") if info else None) or market_label,
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "avgPrice": avg_p,
                    "limitUp": limit_up,
                    "limitDown": limit_down,
                    "volumeLots": volume_lots,
                    "singleVolumeLots": single_vol_lots,
                    "marketStatus": item.get("marketStatus", ""),
                    "orderbook": levels,
                    "totalBidVol": total_bid,
                    "totalAskVol": total_ask,
                    "tradeTimestamp": _parse_iso_utc_ts(item.get("regularMarketTime")),
                    "timestamp": int(time.time()),
                    "source": "Yahoo精誠即時五檔",
                }
                with _CACHE_LOCK:
                    _ORDERBOOK_CACHE[cache_key] = {"fetched_at": time.time(), "data": result}
                return result
            except Exception as exc:
                if "999" in str(exc) or "429" in str(exc):
                    _YAHOO_TW_BACKOFF_UNTIL = time.time() + 20.0
                    break

    # 2. 備援：鉅亨網 Anue 五檔 (?column=F,G,H,I,J,K,B)
    try:
        csym = f"TWS:{code}:STOCK"
        url = f"https://ws.api.cnyes.com/ws/api/v1/quote/quotes/{urllib.parse.quote(csym, safe=':')}?column=F,G,H,I,J,K,B"
        data = _http_get_json(url, timeout=4.0)
        rows = data.get("data") or []
        if isinstance(rows, list) and rows:
            row = rows[0]
            price = _safe_float(row.get("6"))
            prev_close = _safe_float(row.get("21"))
            if price is None:
                price = prev_close
            if price is not None:
                if prev_close is None:
                    prev_close = price
                change = _safe_float(row.get("11"), price - prev_close)
                change_pct = _safe_float(row.get("56"), (change / prev_close * 100.0) if prev_close else 0.0)
                open_p = _safe_float(row.get("19"), prev_close)
                high_p = _safe_float(row.get("12"), max(price, prev_close))
                low_p = _safe_float(row.get("13"), min(price, prev_close))
                limit_up = _safe_float(row.get("75"))
                limit_down = _safe_float(row.get("76"))
                vol_lots = _safe_float(row.get("800001"))
                if vol_lots is None:
                    vol_lots = _safe_float(row.get("200013"))
                turnover = _safe_float(row.get("200067"))
                avg_p = (
                    round(turnover / (vol_lots * 1000.0), 2)
                    if (turnover and vol_lots and vol_lots > 0)
                    else None
                )

                bid_p_keys = ["436", "437", "438", "439", "440"]
                bid_v_keys = ["200014", "200015", "200016", "200017", "200018"]
                ask_p_keys = ["441", "442", "443", "444", "445"]
                ask_v_keys = ["200019", "200020", "200021", "200022", "200023"]

                market_label = (
                    info["market"]
                    if info
                    else ("ETF" if (code.startswith("00") or row.get("200061") == "ETF") else ("上櫃" if sym.endswith(".TWO") else "上市"))
                )

                raw_bids = [int(_safe_float(row.get(k), 0)) for k in bid_v_keys]
                raw_asks = [int(_safe_float(row.get(k), 0)) for k in ask_v_keys]
                nonzero_vols = [v for v in (raw_bids + raw_asks) if v > 0]
                is_in_shares = bool(
                    nonzero_vols
                    and (
                        market_label == "上櫃"
                        or sym.endswith(".TWO")
                        or all(v >= 1000 and v % 1000 == 0 for v in nonzero_vols)
                    )
                )

                levels = []
                total_bid = 0
                total_ask = 0
                for i in range(5):
                    bp = _safe_float(row.get(bid_p_keys[i]))
                    ap = _safe_float(row.get(ask_p_keys[i]))
                    bv = int(round(raw_bids[i] / 1000.0)) if is_in_shares else raw_bids[i]
                    av = int(round(raw_asks[i] / 1000.0)) if is_in_shares else raw_asks[i]
                    total_bid += bv
                    total_ask += av
                    levels.append({
                        "level": i + 1,
                        "bid": bp,
                        "bidVol": bv,
                        "ask": ap,
                        "askVol": av,
                    })

                name = (info["name"] if info else None) or row.get("200009") or code
                canonical_sym = info["symbol"] if info else sym

                result = {
                    "ok": True,
                    "symbol": canonical_sym,
                    "code": code,
                    "name": name,
                    "market": market_label,
                    "price": price,
                    "previousClose": prev_close,
                    "change": change,
                    "changePercent": change_pct,
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "avgPrice": avg_p,
                    "limitUp": limit_up,
                    "limitDown": limit_down,
                    "volumeLots": int(round(vol_lots)) if vol_lots is not None else None,
                    "marketStatus": "open" if row.get("800008") else "close",
                    "orderbook": levels,
                    "totalBidVol": total_bid,
                    "totalAskVol": total_ask,
                    "timestamp": int(time.time()),
                    "source": "鉅亨即時五檔",
                }
                with _CACHE_LOCK:
                    _ORDERBOOK_CACHE[cache_key] = {"fetched_at": time.time(), "data": result}
                return result
    except Exception as exc:
        return {"ok": False, "symbol": raw_symbol, "error": str(exc)}

    return {"ok": False, "symbol": raw_symbol, "error": "查無五檔資料"}


def _downsample(points, max_pts=64):
    if len(points) <= max_pts:
        return points
    step = (len(points) - 1) / float(max_pts - 1)
    sampled = [points[int(round(i * step))] for i in range(max_pts - 1)]
    sampled.append(points[-1])
    return sampled


def _fmt_tw_hhmm(ts_sec: float) -> str:
    try:
        tm = time.gmtime(float(ts_sec) + 8 * 3600)
        return f"{tm.tm_hour:02d}:{tm.tm_min:02d}"
    except Exception:
        return ""


def fetch_intraday_series(raw_symbol: str):
    """取得各商品「當日開盤後」的真實分時走勢曲線（每點包含時間 t 與數值 v，供滑鼠懸停檢視）"""
    sym = raw_symbol.strip().upper()
    if not sym:
        return []

    now = time.time()
    with _CACHE_LOCK:
        cached = _INTRADAY_CACHE.get(sym)
        if cached and (now - cached["fetched_at"]) < INTRADAY_CACHE_TTL_SEC:
            return list(cached["points"])

    points = []
    try:
        if sym == "BTC-USD":
            tw_tm = time.gmtime(now + 8 * 3600)
            today_start_utc = int(calendar.timegm((tw_tm.tm_year, tw_tm.tm_mon, tw_tm.tm_mday, 0, 0, 0, 0, 0, 0))) - 8 * 3600
            url = f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=5m&startTime={today_start_utc * 1000}&limit=300"
            rows = _http_get_json(url, timeout=4.5)
            if isinstance(rows, list):
                for r in rows:
                    if len(r) > 4:
                        points.append({"t": _fmt_tw_hhmm(float(r[0]) / 1000.0), "v": round(float(r[4]), 2)})
        elif sym in ASIA_SYMBOLS_SET:
            try:
                secid = ASIA_META[sym]["em"]
                url = (
                    "https://push2.eastmoney.com/api/qt/stock/trends2/get"
                    f"?secid={secid}&fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13&fields2=f51,f52,f53,f54,f55,f56,f57,f58"
                )
                d = _http_get_json(url, timeout=4.5)
                trends = (d.get("data") or {}).get("trends") or []
                if trends:
                    last_date = str(trends[-1]).split(",")[0].split(" ")[0]
                    for line in trends:
                        parts = str(line).split(",")
                        if len(parts) >= 3 and parts[0].startswith(last_date):
                            v = _safe_float(parts[2])
                            if v is not None:
                                hhmm = parts[0].split(" ")[1][:5] if " " in parts[0] else ""
                                points.append({"t": hhmm, "v": round(v, 2)})
            except Exception:
                pass
            if len(points) < 2:
                cnbc_map = {"^HSI": ".HSI", "000001.SS": ".SSEC", "^KS11": ".KS11", "^N225": ".N225", "^VNINDEX": ".VNI"}
                csym = urllib.parse.quote(cnbc_map[sym], safe="")
                url = f"https://ts-api.cnbc.com/harmony/app/charts/1D.json?symbol={csym}"
                data = _http_get_json(url, timeout=4.5)
                bars = data.get("barData", {}).get("priceBars") or []
                if bars:
                    # 亞洲股市必須以「台灣時間 (UTC+8) 日期」切分最新單一交易日，避免 CNBC 美東時間換日把前日午後與今日早盤混在一起
                    bars_with_tw_date = []
                    for b in bars:
                        ms = _safe_float(b.get("tradeTimeinMills"))
                        if not ms:
                            continue
                        tm8 = time.gmtime(ms / 1000.0 + 8 * 3600)
                        d8 = f"{tm8.tm_year:04d}-{tm8.tm_mon:02d}-{tm8.tm_mday:02d}"
                        bars_with_tw_date.append((d8, b))
                    if bars_with_tw_date:
                        latest_d8 = max(x[0] for x in bars_with_tw_date)
                        bars = [b for d8, b in bars_with_tw_date if d8 == latest_d8]
                for b in bars:
                    v = _safe_float(b.get("close"))
                    if v is not None:
                        ms = _safe_float(b.get("tradeTimeinMills"))
                        t_lbl = _fmt_tw_hhmm(ms / 1000.0) if ms else ""
                        points.append({"t": t_lbl, "v": round(v, 2)})
                if len(points) == 1:
                    points.append(points[0])
        elif sym in ("NQ=F", "GC=F", "BZ=F", "TWD=X", "^DJI", "^IXIC", "^SOX"):
            cnbc_map = {
                "NQ=F": "@ND.1",
                "GC=F": "@GC.1",
                "BZ=F": "@LCO.1",
                "TWD=X": "TWD=",
                "^DJI": ".DJI",
                "^IXIC": ".IXIC",
                "^SOX": ".SOX",
            }
            csym = urllib.parse.quote(cnbc_map[sym], safe="")
            url = f"https://ts-api.cnbc.com/harmony/app/charts/1D.json?symbol={csym}"
            data = _http_get_json(url, timeout=4.5)
            bars = data.get("barData", {}).get("priceBars") or []
            decimals = 4 if sym == "TWD=X" else 2
            # 1. 美股三大指數（道瓊 / 納斯達克 / 費城半導體）：嚴格只取「最新單一交易日 09:30-16:00 美東盤中」走勢，排除前日與盤前盤後
            if sym in US_SYMBOLS_SET and bars:
                us_dates = sorted({str(b.get("tradeTime", ""))[:8] for b in bars if len(str(b.get("tradeTime", ""))) >= 12})
                if us_dates:
                    latest_us_date = us_dates[-1]
                    reg_bars = [
                        b for b in bars
                        if str(b.get("tradeTime", "")).startswith(latest_us_date)
                        and "0930" <= str(b.get("tradeTime", ""))[8:12] <= "1600"
                    ]
                    if reg_bars:
                        bars = reg_bars
            # 2. 國際期貨（小納指 NQ=F、黃金 GC=F、布蘭特原油 BZ=F）：偵測收盤後重新開盤的 30 分鐘以上休盤斷點，自動刪除前一日全部內容
            elif sym in ("NQ=F", "GC=F", "BZ=F") and len(bars) >= 2:
                last_break_idx = 0
                for i in range(1, len(bars)):
                    t_prev = _safe_float(bars[i - 1].get("tradeTimeinMills"), 0.0)
                    t_curr = _safe_float(bars[i].get("tradeTimeinMills"), 0.0)
                    if t_curr - t_prev >= 30 * 60 * 1000:
                        last_break_idx = i
                if last_break_idx > 0:
                    bars = bars[last_break_idx:]
            # 3. 美金匯率（TWD=X）：以最新紐約 17:00 換日線或 30 分鐘以上休盤斷點切分，僅保留最新交易日走勢
            elif sym == "TWD=X" and len(bars) >= 2:
                cut_idx = 0
                for i in range(1, len(bars)):
                    t_prev = _safe_float(bars[i - 1].get("tradeTimeinMills"), 0.0)
                    t_curr = _safe_float(bars[i].get("tradeTimeinMills"), 0.0)
                    tt_prev = str(bars[i - 1].get("tradeTime", ""))
                    tt_curr = str(bars[i].get("tradeTime", ""))
                    if t_curr - t_prev >= 30 * 60 * 1000:
                        cut_idx = i
                    elif len(tt_prev) >= 12 and len(tt_curr) >= 12 and tt_prev[8:12] < "1700" <= tt_curr[8:12]:
                        cut_idx = i
                if cut_idx > 0:
                    bars = bars[cut_idx:]
            for b in bars:
                v = _safe_float(b.get("close"))
                if v is not None:
                    ms = _safe_float(b.get("tradeTimeinMills"))
                    t_lbl = _fmt_tw_hhmm(ms / 1000.0) if ms else ""
                    points.append({"t": t_lbl, "v": round(v, decimals)})
            if len(points) == 1:
                points.append(points[0])
        else:
            if sym == "^TWII":
                csym = "TWS:TSE01:INDEX"
                open_hhmm = 900
            elif sym == "^TWOII":
                csym = "TWS:OTC01:INDEX"
                open_hhmm = 900
            elif sym == "TXF=F":
                csym = "TWF:TXF:FUTURES"
                open_hhmm = 845
            else:
                code = sym.replace(".TWO", "").replace(".TW", "")
                csym = f"TWS:{code}:STOCK"
                open_hhmm = 900

            ts_now = int(now)
            ts_start = ts_now - 86400 * 3
            url = (
                f"https://ws.api.cnyes.com/ws/api/v1/charting/history"
                f"?symbol={urllib.parse.quote(csym, safe=':')}&resolution=1&from={ts_now}&to={ts_start}&quote=1"
            )
            data = _http_get_json(url, timeout=4.5)
            d_obj = data.get("data") or {}
            closes = d_obj.get("c") or []
            times = d_obj.get("t") or []
            if isinstance(closes, list) and closes and len(closes) == len(times):
                pairs = [(int(t), float(c)) for t, c in zip(reversed(times), reversed(closes)) if c is not None and t is not None]
                if pairs:
                    if sym == "TXF=F":
                        # 台指期日盤 (08:45-13:45) / 夜盤 (15:00-05:00) 以 30 分鐘以上休盤斷點自動切開，開新盤就清空上一盤
                        last_break_idx = 0
                        for i in range(1, len(pairs)):
                            if pairs[i][0] - pairs[i - 1][0] >= 1800:
                                last_break_idx = i
                        filtered = [
                            {"t": _fmt_tw_hhmm(t_sec), "v": round(c_val, 2)}
                            for t_sec, c_val in pairs[last_break_idx:]
                        ]
                    else:
                        latest_tm = time.gmtime(pairs[-1][0] + 8 * 3600)
                        latest_ymd = (latest_tm.tm_year, latest_tm.tm_mon, latest_tm.tm_mday)
                        filtered = []
                        for t_sec, c_val in pairs:
                            tm = time.gmtime(t_sec + 8 * 3600)
                            if (tm.tm_year, tm.tm_mon, tm.tm_mday) == latest_ymd:
                                hhmm = tm.tm_hour * 100 + tm.tm_min
                                if hhmm >= open_hhmm:
                                    filtered.append({"t": f"{tm.tm_hour:02d}:{tm.tm_min:02d}", "v": round(c_val, 2)})
                    if len(filtered) >= 2:
                        points = filtered
                    elif len(filtered) == 1:
                        points = [filtered[0], filtered[0]]
    except Exception:
        pass

    if len(points) >= 2:
        points = _downsample(points, 64)
        with _CACHE_LOCK:
            _INTRADAY_CACHE[sym] = {"fetched_at": time.time(), "points": list(points)}
            _SPARKLINE_HISTORY[sym] = [p["v"] for p in points]
        return points

    with _CACHE_LOCK:
        fallback_vals = list(_SPARKLINE_HISTORY.get(sym, []))
        return [{"t": "", "v": v} for v in fallback_vals]


def fetch_batch_intraday(symbols):
    if not symbols:
        return {}
    out = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(symbols))) as pool:
        futs = {pool.submit(fetch_intraday_series, s): s for s in symbols}
        for fut in concurrent.futures.as_completed(futs):
            orig = futs[fut]
            try:
                out[orig] = fut.result()
            except Exception:
                out[orig] = []
    return out


def fetch_top_volume_100(limit: int = 100):
    """取得台股當日成交量前 100 檔（包含上市、上櫃與 ETF），優先 Yahoo 股市即時排行（雲端與本機皆不擋 IP），備援 TradingView / WantGoo"""
    now = time.time()
    with _CACHE_LOCK:
        if _TOP_VOLUME_CACHE["items"] and (now - _TOP_VOLUME_CACHE["fetched_at"]) < 4.0:
            return {
                "ok": True,
                "count": len(_TOP_VOLUME_CACHE["items"][:limit]),
                "items": _TOP_VOLUME_CACHE["items"][:limit],
                "source": _TOP_VOLUME_CACHE.get("source", "Yahoo 股市即時排行"),
            }

    with _CATALOG_LOCK:
        cat_map = dict(CATALOG_BY_CODE)

    # 1. 主來源：Yahoo 股市即時成交量排行（上市 TAI + 上櫃 TWO 並行抓取，0.75s，含精誠漲跌停標記，雲端不擋 IP）
    try:
        def _fetch_yahoo_rank_exch(exch):
            url = f"https://tw.stock.yahoo.com/rank/volume?exchange={exch}"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=8.0, context=SSL_CTX) as resp:
                html = resp.read().decode("utf-8", errors="replace")
            dec = json.JSONDecoder()
            pos = 0
            best = []
            while True:
                idx = html.find('"list":[{"change"', pos)
                if idx == -1:
                    idx = html.find('"list":[', pos)
                if idx == -1:
                    break
                arr_start = html.find("[", idx)
                try:
                    obj, _ = dec.raw_decode(html, arr_start)
                    if isinstance(obj, list) and len(obj) > len(best) and obj and isinstance(obj[0], dict) and "volK" in obj[0]:
                        best = obj
                except Exception:
                    pass
                pos = idx + 8
            return best

        raw_list = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            for part in pool.map(_fetch_yahoo_rank_exch, ["TAI", "TWO"]):
                if part:
                    raw_list.extend(part)

        rows = []
        seen_codes = set()
        for r in raw_list:
            sym_raw = str(r.get("symbol") or "").strip().upper()
            code = sym_raw.replace(".TWO", "").replace(".TW", "")
            if not code or code in seen_codes or not _is_valid_tw_stock_or_etf(code):
                continue
            seen_codes.add(code)

            vol_k = _safe_float(r.get("volK"), 0.0)
            if not vol_k or vol_k <= 0:
                continue
            price = _safe_float(r.get("price"))
            prev_close = _safe_float(r.get("previousClose"))
            if price is None or price <= 0:
                price = prev_close
            if price is None:
                continue
            if prev_close is None or prev_close <= 0:
                prev_close = price

            change = _safe_float(r.get("change"), price - prev_close)
            pct_str = str(r.get("changePercent") or "").replace("%", "").replace("+", "").strip()
            change_pct = _safe_float(pct_str, (change / prev_close * 100.0) if prev_close else 0.0)
            open_p = _safe_float(r.get("regularMarketOpen") or r.get("open"), prev_close)
            high_p = _safe_float(r.get("regularMarketDayHigh") or r.get("dayHigh"), max(price, prev_close))
            low_p = _safe_float(r.get("regularMarketDayLow") or r.get("dayLow"), min(price, prev_close))
            turnover_k = _safe_float(r.get("turnoverK"), 0.0)
            amt_m = round((turnover_k or 0.0) / 1000.0, 2)

            info = cat_map.get(code)
            if info:
                sym = info["symbol"]
                name = info["name"]
                market = info["market"]
                sector = SUB_SECTOR_OVERRIDES.get(code) or info.get("sector") or market
            else:
                sym = sym_raw if (sym_raw.endswith(".TW") or sym_raw.endswith(".TWO")) else f"{code}.TW"
                name = str(r.get("symbolName") or r.get("name") or code)
                market = "ETF" if code.startswith("00") else ("上櫃" if sym.endswith(".TWO") else "上市")
                sector = SUB_SECTOR_OVERRIDES.get(code) or market

            rows.append({
                "code": code,
                "symbol": sym,
                "name": name,
                "market": market,
                "sector": sector,
                "price": round(price, 2),
                "previousClose": round(prev_close, 2),
                "change": round(change, 2),
                "changePercent": round(change_pct, 2),
                "open": round(open_p, 2) if open_p is not None else round(prev_close, 2),
                "high": round(high_p, 2) if high_p is not None else round(price, 2),
                "low": round(low_p, 2) if low_p is not None else round(price, 2),
                "limitUp": None,
                "limitDown": None,
                "isLimitUp": bool(r.get("limitUp")),
                "isLimitDown": bool(r.get("limitDown")),
                "volumeLots": int(round(vol_k)),
                "amountMillion": amt_m,
                "ok": True,
            })

        if rows:
            rows.sort(key=lambda x: x["volumeLots"], reverse=True)
            top_items = rows[:max(limit, 100)]
            for idx, item in enumerate(top_items, 1):
                item["rank"] = idx

            with _CACHE_LOCK:
                _TOP_VOLUME_CACHE["fetched_at"] = time.time()
                _TOP_VOLUME_CACHE["items"] = top_items
                _TOP_VOLUME_CACHE["source"] = "Yahoo 股市即時排行"

            return {
                "ok": True,
                "count": len(top_items[:limit]),
                "items": top_items[:limit],
                "serverTime": int(time.time() * 1000),
                "source": "Yahoo 股市即時排行",
            }
    except Exception:
        pass

    # 2. 備援來源 1：TradingView Taiwan Scanner
    try:
        payload = json.dumps({
            "filter": [{"left": "exchange", "operation": "in_range", "right": ["TWSE", "TPEX"]}],
            "options": {"lang": "zh_TW"},
            "markets": ["taiwan"],
            "symbols": {"query": {"types": []}, "tickers": []},
            "columns": ["name", "description", "close", "change", "change_abs", "volume", "open", "high", "low", "exchange", "type"],
            "sort": {"sortBy": "volume", "sortOrder": "desc"},
            "range": [0, max(140, limit + 40)],
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://scanner.tradingview.com/taiwan/scan",
            data=payload,
            headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=6.0, context=SSL_CTX) as resp:
            tv = json.loads(resp.read().decode("utf-8", errors="replace"))

        rows = []
        for entry in tv.get("data") or []:
            vals = entry.get("d") or []
            if len(vals) < 11:
                continue
            code = str(vals[0] or "").strip().upper()
            if not _is_valid_tw_stock_or_etf(code):
                continue
            info = cat_map.get(code)
            vol_shares = _safe_float(vals[5], 0.0)
            if not vol_shares or vol_shares <= 0:
                continue
            vol_lots = int(round(vol_shares / 1000.0))
            if vol_lots <= 0:
                continue

            price = _safe_float(vals[2])
            if price is None or price <= 0:
                continue
            change_pct = _safe_float(vals[3], 0.0)
            change = _safe_float(vals[4], 0.0)
            prev_close = round(price - change, 2) if change is not None else price
            open_p = _safe_float(vals[6], prev_close)
            high_p = _safe_float(vals[7], max(price, prev_close))
            low_p = _safe_float(vals[8], min(price, prev_close))
            exch = str(vals[9] or "").upper()
            tv_type = str(vals[10] or "").lower()

            if info:
                sym = info["symbol"]
                name = info["name"]
                market = info["market"]
                sector = SUB_SECTOR_OVERRIDES.get(code) or info.get("sector") or market
            else:
                sym = f"{code}.TWO" if exch == "TPEX" else f"{code}.TW"
                name = str(vals[1] or code)
                market = "ETF" if (code.startswith("00") or tv_type == "fund") else ("上櫃" if exch == "TPEX" else "上市")
                sector = SUB_SECTOR_OVERRIDES.get(code) or market

            # 台股非 ETF 漲跌停判斷（±9.6% 以上且收在當日最高／最低）
            is_etf = (market == "ETF" or code.startswith("00"))
            is_limit_up = bool((not is_etf) and change_pct >= 9.6 and high_p and price >= high_p - 1e-6)
            is_limit_down = bool((not is_etf) and change_pct <= -9.6 and low_p and price <= low_p + 1e-6)
            amt_m = round((vol_shares * price) / 1e6, 2)

            rows.append({
                "code": code,
                "symbol": sym,
                "name": name,
                "market": market,
                "sector": sector,
                "price": round(price, 2),
                "previousClose": round(prev_close, 2),
                "change": round(change, 2),
                "changePercent": round(change_pct, 2),
                "open": round(open_p, 2) if open_p is not None else round(prev_close, 2),
                "high": round(high_p, 2) if high_p is not None else round(price, 2),
                "low": round(low_p, 2) if low_p is not None else round(price, 2),
                "limitUp": None,
                "limitDown": None,
                "isLimitUp": is_limit_up,
                "isLimitDown": is_limit_down,
                "volumeLots": vol_lots,
                "amountMillion": amt_m,
                "ok": True,
            })

        if rows:
            rows.sort(key=lambda x: x["volumeLots"], reverse=True)
            top_items = rows[:max(limit, 100)]
            for idx, item in enumerate(top_items, 1):
                item["rank"] = idx

            with _CACHE_LOCK:
                _TOP_VOLUME_CACHE["fetched_at"] = time.time()
                _TOP_VOLUME_CACHE["items"] = top_items
                _TOP_VOLUME_CACHE["source"] = "TradingView 台股即時"

            return {
                "ok": True,
                "count": len(top_items[:limit]),
                "items": top_items[:limit],
                "serverTime": int(time.time() * 1000),
                "source": "TradingView 台股即時",
            }
    except Exception:
        pass

    # 2. 備援來源：WantGoo 全市場即時報價
    try:
        url = "https://www.wantgoo.com/investrue/all-quote-info"
        data = _http_get_json(url, timeout=6.0)
        if not isinstance(data, list):
            raise ValueError("Invalid response format")

        rows = []
        for r in data:
            code = str(r.get("id", "")).strip().upper()
            info = cat_map.get(code)
            if not info:
                continue
            vol_lots = _safe_float(r.get("volume"), 0.0)
            if vol_lots is None or vol_lots <= 0:
                continue

            price = _safe_float(r.get("close"))
            prev_close = _safe_float(r.get("flat"))
            if price is None or price <= 0:
                price = prev_close
            if price is None:
                continue
            if prev_close is None or prev_close <= 0:
                prev_close = price

            change = price - prev_close
            change_pct = (change / prev_close * 100.0) if prev_close else 0.0
            open_p = _safe_float(r.get("open"), prev_close)
            high_p = _safe_float(r.get("high"), max(price, prev_close))
            low_p = _safe_float(r.get("low"), min(price, prev_close))
            limit_up = _safe_float(r.get("ceil"))
            limit_down = _safe_float(r.get("floor"))
            is_limit_up = bool(limit_up and limit_up > 0 and price >= limit_up - 1e-6)
            is_limit_down = bool(limit_down and limit_down > 0 and price <= limit_down + 1e-6)
            amt_m = _safe_float(r.get("millionAmount"), 0.0)

            rows.append({
                "code": code,
                "symbol": info["symbol"],
                "name": info["name"],
                "market": info["market"],
                "sector": SUB_SECTOR_OVERRIDES.get(code) or info.get("sector") or info["market"],
                "price": price,
                "previousClose": prev_close,
                "change": change,
                "changePercent": change_pct,
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "limitUp": limit_up,
                "limitDown": limit_down,
                "isLimitUp": is_limit_up,
                "isLimitDown": is_limit_down,
                "volumeLots": int(round(vol_lots)),
                "amountMillion": round(amt_m, 2) if amt_m is not None else 0.0,
                "ok": True,
            })

        rows.sort(key=lambda x: x["volumeLots"], reverse=True)
        top_items = rows[:max(limit, 100)]
        for idx, item in enumerate(top_items, 1):
            item["rank"] = idx

        with _CACHE_LOCK:
            _TOP_VOLUME_CACHE["fetched_at"] = time.time()
            _TOP_VOLUME_CACHE["items"] = top_items
            _TOP_VOLUME_CACHE["source"] = "WantGoo 即時全市場"

        return {
            "ok": True,
            "count": len(top_items[:limit]),
            "items": top_items[:limit],
            "serverTime": int(time.time() * 1000),
            "source": "WantGoo 即時全市場",
        }
    except Exception as exc:
        with _CACHE_LOCK:
            if _TOP_VOLUME_CACHE["items"]:
                return {"ok": True, "count": len(_TOP_VOLUME_CACHE["items"][:limit]), "items": _TOP_VOLUME_CACHE["items"][:limit], "source": "快取"}
        return {"ok": False, "error": str(exc), "items": []}


def _date_to_quarter(date_str: str) -> str:
    """將 YYYY-MM-DD 轉為 2026 Q3 格式"""
    try:
        parts = str(date_str).split("-")
        year = parts[0]
        month = int(parts[1])
        q = (month - 1) // 3 + 1
        return f"{year} Q{q}"
    except Exception:
        return str(date_str)


def fetch_fundamentals(raw_symbol: str):
    """透過 FinMind 取得台股近 8 季 EPS 與近 12 個月月營收（含 MoM / YoY），快取 6 小時"""
    sym = raw_symbol.strip().upper()
    if not sym:
        return {"ok": False, "error": "Invalid symbol"}

    code = sym.replace(".TWO", "").replace(".TW", "")
    now = time.time()
    with _CACHE_LOCK:
        cached = _FUNDAMENTALS_CACHE.get(code)
        if cached and (now - cached["fetched_at"]) < 21600:
            return cached["data"]

    info = CATALOG_BY_CODE.get(code)
    if code.startswith("00") or (info and info.get("market") == "ETF"):
        res = {
            "ok": True,
            "code": code,
            "isEtf": True,
            "eps": [],
            "ttmEps": None,
            "revenues": [],
            "message": "ETF 無企業季報 EPS 與月營收資料",
        }
        with _CACHE_LOCK:
            _FUNDAMENTALS_CACHE[code] = {"fetched_at": now, "data": res}
        return res

    # 往回抓 3 年半，確保可算出近 8 季的 YoY 與近 12 個月的 YoY
    start_year = time.localtime(now).tm_year - 3
    eps_start = f"{start_year}-01-01"
    rev_start = f"{start_year + 1}-01-01"

    def _get_eps():
        url = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockFinancialStatements&data_id={urllib.parse.quote(code)}&start_date={eps_start}"
        )
        d = _http_get_json(url, timeout=7.0)
        all_rows = d.get("data") or []
        by_date = {}
        rev_by_date = {}
        gp_by_date = {}
        for r in all_rows:
            dt = str(r.get("date", ""))
            rtype = r.get("type")
            val = r.get("value")
            if not dt or val is None:
                continue
            if rtype == "EPS":
                by_date[dt] = float(val)
            elif rtype == "Revenue":
                rev_by_date[dt] = float(val)
            elif rtype == "GrossProfit":
                gp_by_date[dt] = float(val)

        sorted_dates = sorted(by_date.keys())
        by_yq = {}
        items = []
        for dt in sorted_dates:
            val = by_date[dt]
            q_label = _date_to_quarter(dt)
            by_yq[q_label] = val
            q_rev = rev_by_date.get(dt)
            q_gp = gp_by_date.get(dt)
            gross_margin = round((q_gp / q_rev) * 100.0, 2) if (q_rev and q_rev != 0 and q_gp is not None) else None
            items.append({"date": dt, "quarter": q_label, "eps": round(val, 2), "grossMargin": gross_margin})

        # 計算 QoQ 與 YoY
        for i, item in enumerate(items):
            prev_q = items[i - 1]["eps"] if i > 0 else None
            if prev_q is not None and abs(prev_q) > 1e-6:
                item["qoq"] = round(((item["eps"] - prev_q) / abs(prev_q)) * 100.0, 2)
            else:
                item["qoq"] = None
            try:
                y_str, q_str = item["quarter"].split(" ")
                prev_y_key = f"{int(y_str) - 1} {q_str}"
                prev_y = by_yq.get(prev_y_key)
                if prev_y is not None and abs(prev_y) > 1e-6:
                    item["yoy"] = round(((item["eps"] - prev_y) / abs(prev_y)) * 100.0, 2)
                else:
                    item["yoy"] = None
            except Exception:
                item["yoy"] = None

        last8 = items[-8:]
        ttm = round(sum(x["eps"] for x in items[-4:]), 2) if len(items) >= 4 else None
        return last8, ttm

    def _get_rev():
        url = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockMonthRevenue&data_id={urllib.parse.quote(code)}&start_date={rev_start}"
        )
        d = _http_get_json(url, timeout=7.0)
        rows = d.get("data") or []
        by_ym = {}
        for r in rows:
            y = r.get("revenue_year")
            m = r.get("revenue_month")
            rev = _safe_float(r.get("revenue"))
            if y and m and rev is not None:
                by_ym[(int(y), int(m))] = rev

        sorted_ym = sorted(by_ym.keys())
        items = []
        for idx, (y, m) in enumerate(sorted_ym):
            rev = by_ym[(y, m)]
            prev_m_rev = by_ym[sorted_ym[idx - 1]] if idx > 0 else None
            prev_y_rev = by_ym.get((y - 1, m))
            mom = round(((rev - prev_m_rev) / prev_m_rev) * 100.0, 2) if (prev_m_rev and prev_m_rev > 0) else None
            yoy = round(((rev - prev_y_rev) / prev_y_rev) * 100.0, 2) if (prev_y_rev and prev_y_rev > 0) else None
            items.append({
                "ym": f"{y}/{m:02d}",
                "revenue": rev,
                "revenueBillion": round(rev / 1e8, 2),
                "mom": mom,
                "yoy": yoy,
            })
        return items[-12:]

    eps_list, ttm_eps, rev_list = [], None, []
    err_msg = None
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_eps = pool.submit(_get_eps)
        f_rev = pool.submit(_get_rev)
        try:
            eps_list, ttm_eps = f_eps.result()
        except Exception as exc:
            err_msg = str(exc)
        try:
            rev_list = f_rev.result()
        except Exception as exc:
            err_msg = err_msg or str(exc)

    res = {
        "ok": True,
        "code": code,
        "isEtf": False,
        "eps": eps_list,
        "ttmEps": ttm_eps,
        "revenues": rev_list,
        "error": err_msg if (not eps_list and not rev_list) else None,
        "source": "FinMind 財報資料庫",
    }
    if eps_list or rev_list:
        with _CACHE_LOCK:
            _FUNDAMENTALS_CACHE[code] = {"fetched_at": time.time(), "data": res}
    return res


def _load_sbl_all_map():
    """載入全台股（上市 TWSE TWT93U + 上櫃 TPEx）借券賣出與餘額對照表（張），快取 30 分鐘"""
    now = time.time()
    with _CACHE_LOCK:
        if _SBL_ALL_CACHE["map"] and (now - _SBL_ALL_CACHE["fetched_at"]) < 1800:
            return _SBL_ALL_CACHE["date"], _SBL_ALL_CACHE["map"]

    sbl_map = {}
    latest_date = ""

    def _parse_rows(rows, raw_date):
        nonlocal latest_date
        if raw_date and len(str(raw_date)) == 8:
            fmt = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
            if fmt > latest_date:
                latest_date = fmt
        for row in rows:
            if not isinstance(row, list) or len(row) < 13:
                continue
            code = str(row[0]).strip().upper()
            if not code:
                continue
            prev_bal = _safe_float(row[8], 0.0)
            sell_vol = _safe_float(row[9], 0.0)
            ret_vol = _safe_float(row[10], 0.0)
            cur_bal = _safe_float(row[12], 0.0)
            sbl_map[code] = {
                "prevBalance": int(round(prev_bal / 1000.0)),
                "sell": int(round(sell_vol / 1000.0)),
                "return": int(round(ret_vol / 1000.0)),
                "balance": int(round(cur_bal / 1000.0)),
                "diff": int(round((cur_bal - prev_bal) / 1000.0)),
            }

    def _fetch_twse_sbl():
        try:
            d = _http_get_json("https://www.twse.com.tw/rwd/zh/marginTrading/TWT93U?response=json", timeout=7.0)
            if d.get("stat") == "OK" and isinstance(d.get("data"), list):
                return d["data"], d.get("date", "")
        except Exception:
            pass
        return [], ""

    def _fetch_tpex_sbl():
        try:
            d = _http_get_json("https://www.tpex.org.tw/www/zh-tw/margin/sbl?response=json", timeout=7.0)
            tables = d.get("tables") or []
            if tables and isinstance(tables[0].get("data"), list):
                return tables[0]["data"], d.get("date", "")
        except Exception:
            pass
        return [], ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_fetch_twse_sbl)
        f2 = pool.submit(_fetch_tpex_sbl)
        r1, dt1 = f1.result()
        r2, dt2 = f2.result()
        _parse_rows(r1, dt1)
        _parse_rows(r2, dt2)

    if sbl_map:
        with _CACHE_LOCK:
            _SBL_ALL_CACHE["fetched_at"] = time.time()
            _SBL_ALL_CACHE["date"] = latest_date
            _SBL_ALL_CACHE["map"] = sbl_map
    return latest_date, sbl_map


def fetch_technical_analysis(raw_symbol: str, period: str = "D"):
    """計算個股與所有國際/大盤指標之 日K / 週K / 月K 線、均線 (MA5/10/20/60)、KD(9,3,3)、RSI(6,12)、MACD(12,26,9) 與綜合多空評等，快取 5 分鐘"""
    sym = raw_symbol.strip().upper()
    if not sym:
        return {"ok": False, "error": "Invalid symbol"}

    p = str(period or "D").strip().upper()
    if p not in ("D", "W", "M"):
        p = "D"

    code = sym.replace(".TWO", "").replace(".TW", "")
    cache_key = f"{sym}:{p}"
    now = time.time()
    with _CACHE_LOCK:
        cached = _TECHNICAL_CACHE.get(cache_key)
        if cached and (now - cached["fetched_at"]) < 300:
            return cached["data"]

    cnbc_tech_map = {
        "NQ=F": "@ND.1",
        "GC=F": "@GC.1",
        "BZ=F": "@LCO.1",
        "TWD=X": "TWD=",
        "^DJI": ".DJI",
        "^IXIC": ".IXIC",
        "^SOX": ".SOX",
        "^HSI": ".HSI",
        "000001.SS": ".SSEC",
        "^KS11": ".KS11",
        "^N225": ".N225",
        "^VNINDEX": ".VNI",
    }

    decimals = 3 if sym == "TWD=X" else 2
    period_label = {"D": "日K", "W": "週K", "M": "月K"}[p]
    source_label = f"技術分析({period_label})"

    try:
        bars = []

        # 1. 比特幣 BTC-USD：Binance 官方 K 線 (1d / 1w / 1M)
        if sym == "BTC-USD":
            iv = {"D": "1d", "W": "1w", "M": "1M"}[p]
            url = f"https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval={iv}&limit=120"
            raw_k = _http_get_json(url, timeout=6.0)
            for k in (raw_k or []):
                if not isinstance(k, list) or len(k) < 6:
                    continue
                tm = time.gmtime(int(k[0]) / 1000.0 + 8 * 3600)
                o_v, h_v, l_v, c_v = float(k[1]), float(k[2]), float(k[3]), float(k[4])
                bars.append({
                    "date": f"{tm.tm_year:04d}-{tm.tm_mon:02d}-{tm.tm_mday:02d}",
                    "o": o_v,
                    "h": max(o_v, h_v, l_v, c_v),
                    "l": min(o_v, h_v, l_v, c_v),
                    "c": c_v,
                    "v": float(k[5]),
                })
            source_label = f"Binance {period_label}"

        # 2. 國際期貨 / 匯率 / 美股 / 亞洲五大股市：CNBC 歷史 K 線 (1Y=日K, 5Y=週K, 5Y彙整=月K)
        elif sym in cnbc_tech_map:
            rng = "1Y" if p == "D" else "5Y"
            csym = urllib.parse.quote(cnbc_tech_map[sym], safe="")
            url = f"https://ts-api.cnbc.com/harmony/app/charts/{rng}.json?symbol={csym}"
            d = _http_get_json(url, timeout=7.0)
            raw_bars = (d.get("barData") or {}).get("priceBars") or []
            parsed = []
            for rb in raw_bars:
                c_v = _safe_float(rb.get("close"))
                if c_v is None:
                    continue
                o_v = _safe_float(rb.get("open"), c_v)
                h_v = _safe_float(rb.get("high"), c_v)
                l_v = _safe_float(rb.get("low"), c_v)
                v_v = _safe_float(rb.get("volume"), 0.0) or 0.0
                tt = str(rb.get("tradeTime") or "")
                if len(tt) >= 8:
                    dt_str = f"{tt[:4]}-{tt[4:6]}-{tt[6:8]}"
                else:
                    ms = _safe_float(rb.get("tradeTimeinMills"), 0.0)
                    tm = time.gmtime(ms / 1000.0 + 8 * 3600)
                    dt_str = f"{tm.tm_year:04d}-{tm.tm_mon:02d}-{tm.tm_mday:02d}"
                parsed.append({
                    "date": dt_str,
                    "o": o_v,
                    "h": max(o_v, h_v, l_v, c_v),
                    "l": min(o_v, h_v, l_v, c_v),
                    "c": c_v,
                    "v": v_v,
                })
            if p == "M":
                by_ym = {}
                for b in parsed:
                    ym = b["date"][:7]
                    if ym not in by_ym:
                        by_ym[ym] = {
                            "date": ym + "-01",
                            "o": b["o"],
                            "h": b["h"],
                            "l": b["l"],
                            "c": b["c"],
                            "v": b["v"],
                        }
                    else:
                        cur = by_ym[ym]
                        cur["h"] = max(cur["h"], b["h"])
                        cur["l"] = min(cur["l"], b["l"])
                        cur["c"] = b["c"]
                        cur["v"] += b["v"]
                bars = [by_ym[k] for k in sorted(by_ym.keys())]
            else:
                bars = parsed
            source_label = f"CNBC {period_label}"

        # 3. 台股個股、加權指數 (^TWII)、上櫃指數 (^TWOII)、台指期 (TXF=F)：鉅亨網原生 D / W / M
        else:
            if sym == "^TWII":
                csym = "TWS:TSE01:INDEX"
            elif sym == "^TWOII":
                csym = "TWS:OTC01:INDEX"
            elif sym == "TXF=F":
                csym = "TWF:TXF:FUTURES"
            else:
                csym = f"TWS:{code}:STOCK"

            ts_now = int(now)
            lookback_days = {"D": 420, "W": 1800, "M": 5500}[p]
            ts_start = ts_now - 86400 * lookback_days
            url = (
                f"https://ws.api.cnyes.com/ws/api/v1/charting/history"
                f"?symbol={urllib.parse.quote(csym, safe=':')}&resolution={p}&from={ts_now}&to={ts_start}"
            )
            d = _http_get_json(url, timeout=6.0)
            data = d.get("data") or {}
            ts_arr = data.get("t") or []
            o_arr = data.get("o") or []
            h_arr = data.get("h") or []
            l_arr = data.get("l") or []
            c_arr = data.get("c") or []
            v_arr = data.get("v") or []

            n = min(len(ts_arr), len(o_arr), len(h_arr), len(l_arr), len(c_arr), len(v_arr))
            for i in range(n - 1, -1, -1):
                if c_arr[i] is None:
                    continue
                tm = time.gmtime(int(ts_arr[i]) + 8 * 3600)
                o_v = float(o_arr[i] if o_arr[i] is not None else c_arr[i])
                h_v = float(h_arr[i] if h_arr[i] is not None else c_arr[i])
                l_v = float(l_arr[i] if l_arr[i] is not None else c_arr[i])
                c_v = float(c_arr[i])
                bars.append({
                    "date": f"{tm.tm_year:04d}-{tm.tm_mon:02d}-{tm.tm_mday:02d}",
                    "o": o_v,
                    "h": max(o_v, h_v, l_v, c_v),
                    "l": min(o_v, h_v, l_v, c_v),
                    "c": c_v,
                    "v": float(v_arr[i] if v_arr[i] is not None else 0.0),
                })
            source_label = f"鉅亨 {period_label}"

        if len(bars) < 5:
            return {"ok": False, "error": f"歷史 {period_label} 線資料不足"}

        closes = [b["c"] for b in bars]
        highs = [b["h"] for b in bars]
        lows = [b["l"] for b in bars]
        total_len = len(bars)

        def _sma_series(vals, period):
            out = [None] * len(vals)
            if len(vals) < period:
                return out
            s = sum(vals[:period])
            out[period - 1] = round(s / period, 2)
            for i in range(period, len(vals)):
                s += vals[i] - vals[i - period]
                out[i] = round(s / period, 2)
            return out

        def _ema_series(vals, period):
            if not vals:
                return []
            k = 2.0 / (period + 1.0)
            out = [vals[0]]
            for i in range(1, len(vals)):
                out.append(vals[i] * k + out[-1] * (1.0 - k))
            return out

        ma5_s = _sma_series(closes, 5)
        ma10_s = _sma_series(closes, 10)
        ma20_s = _sma_series(closes, 20)
        ma60_s = _sma_series(closes, 60)

        # KD (9, 3, 3)
        k_val, d_val = 50.0, 50.0
        prev_k, prev_d = 50.0, 50.0
        for i in range(total_len):
            win_start = max(0, i - 8)
            hh = max(highs[win_start:i + 1])
            ll = min(lows[win_start:i + 1])
            rsv = ((closes[i] - ll) / (hh - ll) * 100.0) if (hh > ll) else 50.0
            prev_k, prev_d = k_val, d_val
            k_val = (2.0 / 3.0) * k_val + (1.0 / 3.0) * rsv
            d_val = (2.0 / 3.0) * d_val + (1.0 / 3.0) * k_val

        # RSI (Wilder's smoothing)
        def _calc_rsi(vals, period):
            if len(vals) <= period:
                return None
            gains, losses = [], []
            for i in range(1, period + 1):
                diff = vals[i] - vals[i - 1]
                gains.append(max(diff, 0.0))
                losses.append(max(-diff, 0.0))
            avg_g = sum(gains) / period
            avg_l = sum(losses) / period
            for i in range(period + 1, len(vals)):
                diff = vals[i] - vals[i - 1]
                avg_g = (avg_g * (period - 1) + max(diff, 0.0)) / period
                avg_l = (avg_l * (period - 1) + max(-diff, 0.0)) / period
            if avg_l == 0:
                return 100.0
            rs = avg_g / avg_l
            return round(100.0 - (100.0 / (1.0 + rs)), 2)

        rsi6 = _calc_rsi(closes, 6)
        rsi12 = _calc_rsi(closes, 12)

        # MACD (12, 26, 9)
        ema12 = _ema_series(closes, 12)
        ema26 = _ema_series(closes, 26)
        dif_s = [a - b for a, b in zip(ema12, ema26)]
        dea_s = _ema_series(dif_s, 9)
        dif_val = round(dif_s[-1], 2)
        dea_val = round(dea_s[-1], 2)
        osc_val = round(dif_s[-1] - dea_s[-1], 2)

        last_c = closes[-1]

        def _ma_obj(val):
            if val is None or val == 0:
                return {"value": None, "bias": None, "above": None}
            return {
                "value": val,
                "bias": round(((last_c - val) / val) * 100.0, 2),
                "above": last_c >= val,
            }

        ma_info = {
            "ma5": _ma_obj(ma5_s[-1]),
            "ma10": _ma_obj(ma10_s[-1]),
            "ma20": _ma_obj(ma20_s[-1]),
            "ma60": _ma_obj(ma60_s[-1]),
        }

        # 綜合技術評分 (-5 ~ +5)
        score = 0
        if ma_info["ma5"]["above"] is True:
            score += 1
        elif ma_info["ma5"]["above"] is False:
            score -= 1
        if ma_info["ma20"]["above"] is True:
            score += 1
        elif ma_info["ma20"]["above"] is False:
            score -= 1
        if ma_info["ma60"]["above"] is True:
            score += 1
        elif ma_info["ma60"]["above"] is False:
            score -= 1
        score += 1 if k_val > d_val else -1
        score += 1 if osc_val > 0 else -1

        if score >= 4:
            summary_label, summary_tone = "偏多強勢", "up"
        elif score >= 1:
            summary_label, summary_tone = "中性偏多", "up"
        elif score <= -4:
            summary_label, summary_tone = "偏空弱勢", "down"
        elif score <= -1:
            summary_label, summary_tone = "中性偏空", "down"
        else:
            summary_label, summary_tone = "多空整理", "flat"

        kd_signal = "黃金交叉" if (prev_k <= prev_d and k_val > d_val) else (
            "死亡交叉" if (prev_k >= prev_d and k_val < d_val) else (
                "高檔超買" if k_val >= 80 else ("低檔超賣" if k_val <= 20 else ("多方" if k_val > d_val else "空方"))
            )
        )

        # 最多回傳近 260 根 K 線與 MA5 / MA20，供前端拖曳往前檢視歷史走勢
        chart_bars = []
        start_idx = max(0, total_len - 260)
        for i in range(start_idx, total_len):
            b = bars[i]
            if p == "M":
                dt_lbl = b["date"][:7]
            elif p == "W":
                dt_lbl = b["date"][2:]
            else:
                dt_lbl = b["date"][5:]
            chart_bars.append({
                "date": dt_lbl,
                "o": round(b["o"], decimals),
                "h": round(b["h"], decimals),
                "l": round(b["l"], decimals),
                "c": round(b["c"], decimals),
                "v": int(round(b["v"])),
                "ma5": round(ma5_s[i], decimals) if ma5_s[i] is not None else None,
                "ma20": round(ma20_s[i], decimals) if ma20_s[i] is not None else None,
            })

        res = {
            "ok": True,
            "symbol": sym,
            "code": code,
            "period": p,
            "periodLabel": period_label,
            "decimals": decimals,
            "date": bars[-1]["date"][:7] if p == "M" else bars[-1]["date"],
            "close": round(last_c, decimals),
            "summary": {"label": summary_label, "tone": summary_tone, "score": score},
            "ma": ma_info,
            "kd": {"k": round(k_val, 2), "d": round(d_val, 2), "signal": kd_signal},
            "rsi": {"rsi6": rsi6, "rsi12": rsi12},
            "macd": {"dif": dif_val, "dea": dea_val, "osc": osc_val},
            "candles": chart_bars,
            "source": source_label,
        }
        with _CACHE_LOCK:
            _TECHNICAL_CACHE[cache_key] = {"fetched_at": time.time(), "data": res}
        return res
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def fetch_stock_chips(raw_symbol: str):
    """取得個股三大法人買賣超（張）、融資融券增減與餘額（張）、借券賣出與餘量（張），快取 10 分鐘"""
    sym = raw_symbol.strip().upper()
    if not sym:
        return {"ok": False, "error": "Invalid symbol"}

    code = sym.replace(".TWO", "").replace(".TW", "")
    now = time.time()
    with _CACHE_LOCK:
        cached = _STOCK_CHIPS_CACHE.get(code)
        if cached and (now - cached["fetched_at"]) < 600:
            return cached["data"]

    start_ts = now - 25 * 86400
    lt = time.localtime(start_ts)
    start_date = f"{lt.tm_year:04d}-{lt.tm_mon:02d}-{lt.tm_mday:02d}"

    def _get_inst():
        url = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockInstitutionalInvestorsBuySell&data_id={urllib.parse.quote(code)}&start_date={start_date}"
        )
        d = _http_get_json(url, timeout=7.0)
        by_date = {}
        for r in (d.get("data") or []):
            dt = str(r.get("date", ""))
            name = str(r.get("name", ""))
            net_shares = _safe_float(r.get("buy"), 0.0) - _safe_float(r.get("sell"), 0.0)
            if not dt:
                continue
            b = by_date.setdefault(dt, {"foreign": 0.0, "trust": 0.0, "dealer": 0.0})
            if name in ("Foreign_Investor", "Foreign_Dealer_Self"):
                b["foreign"] += net_shares
            elif name == "Investment_Trust":
                b["trust"] += net_shares
            elif name in ("Dealer_self", "Dealer_Hedging"):
                b["dealer"] += net_shares

        hist = []
        for dt in sorted(by_date.keys())[-5:]:
            b = by_date[dt]
            f_lots = int(round(b["foreign"] / 1000.0))
            t_lots = int(round(b["trust"] / 1000.0))
            d_lots = int(round(b["dealer"] / 1000.0))
            hist.append({
                "date": dt,
                "foreign": f_lots,
                "trust": t_lots,
                "dealer": d_lots,
                "total": f_lots + t_lots + d_lots,
            })
        return hist

    def _get_margin():
        url = (
            "https://api.finmindtrade.com/api/v4/data"
            f"?dataset=TaiwanStockMarginPurchaseShortSale&data_id={urllib.parse.quote(code)}&start_date={start_date}"
        )
        d = _http_get_json(url, timeout=7.0)
        hist = []
        for r in (d.get("data") or [])[-5:]:
            dt = str(r.get("date", ""))
            m_today = int(_safe_float(r.get("MarginPurchaseTodayBalance"), 0))
            m_yest = int(_safe_float(r.get("MarginPurchaseYesterdayBalance"), 0))
            s_today = int(_safe_float(r.get("ShortSaleTodayBalance"), 0))
            s_yest = int(_safe_float(r.get("ShortSaleYesterdayBalance"), 0))
            hist.append({
                "date": dt,
                "marginBalance": m_today,
                "marginDiff": m_today - m_yest,
                "shortBalance": s_today,
                "shortDiff": s_today - s_yest,
            })
        return hist

    inst_hist, margin_hist, sbl_date, sbl_info = [], [], "", None
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        f_inst = pool.submit(_get_inst)
        f_margin = pool.submit(_get_margin)
        f_sbl = pool.submit(_load_sbl_all_map)
        try:
            inst_hist = f_inst.result()
        except Exception:
            pass
        try:
            margin_hist = f_margin.result()
        except Exception:
            pass
        try:
            sbl_date, sbl_map = f_sbl.result()
            sbl_info = sbl_map.get(code)
        except Exception:
            pass

    res = {
        "ok": True,
        "code": code,
        "instLatest": inst_hist[-1] if inst_hist else None,
        "instHistory": list(reversed(inst_hist)),
        "marginLatest": margin_hist[-1] if margin_hist else None,
        "marginHistory": list(reversed(margin_hist)),
        "sblDate": sbl_date,
        "sbl": sbl_info,
        "source": "FinMind / TWSE / TPEx",
    }
    if inst_hist or margin_hist or sbl_info:
        with _CACHE_LOCK:
            _STOCK_CHIPS_CACHE[code] = {"fetched_at": time.time(), "data": res}
    return res


def fetch_institutional_data():
    """取得三大法人現貨買賣超（億元）與台指期未平倉口數（含近 5 日趨勢），快取 5 分鐘"""
    now = time.time()
    with _CACHE_LOCK:
        if _INSTITUTIONAL_CACHE["data"] and (now - _INSTITUTIONAL_CACHE["fetched_at"]) < 300:
            return _INSTITUTIONAL_CACHE["data"]

    start_ts = now - 25 * 86400
    lt = time.localtime(start_ts)
    start_date = f"{lt.tm_year:04d}-{lt.tm_mon:02d}-{lt.tm_mday:02d}"

    def _get_spot():
        # 1. 先抓 FinMind 近多日資料做歷史趨勢
        by_date = {}
        try:
            u = f"https://api.finmindtrade.com/api/v4/data?dataset=TaiwanStockTotalInstitutionalInvestors&start_date={start_date}"
            d = _http_get_json(u, timeout=7.0)
            for r in (d.get("data") or []):
                dt = str(r.get("date", ""))
                name = str(r.get("name", ""))
                buy = _safe_float(r.get("buy"), 0.0)
                sell = _safe_float(r.get("sell"), 0.0)
                if not dt:
                    continue
                bucket = by_date.setdefault(dt, {
                    "foreign_buy": 0.0, "foreign_sell": 0.0,
                    "trust_buy": 0.0, "trust_sell": 0.0,
                    "dealer_buy": 0.0, "dealer_sell": 0.0,
                })
                if name in ("Foreign_Investor", "Foreign_Dealer_Self"):
                    bucket["foreign_buy"] += buy
                    bucket["foreign_sell"] += sell
                elif name == "Investment_Trust":
                    bucket["trust_buy"] += buy
                    bucket["trust_sell"] += sell
                elif name in ("Dealer_self", "Dealer_Hedging"):
                    bucket["dealer_buy"] += buy
                    bucket["dealer_sell"] += sell
        except Exception:
            pass

        # 2. 直接由 TWSE 官方 BFI82U 補齊近 6 個交易日（完全不依賴 FinMind，雲端也不會被限流）
        def _fetch_twse_bfi82u_day(day_yyyymmdd):
            try:
                u = (
                    f"https://www.twse.com.tw/rwd/zh/fund/BFI82U?type=day&dayDate={day_yyyymmdd}&response=json"
                    if day_yyyymmdd
                    else "https://www.twse.com.tw/rwd/zh/fund/BFI82U?response=json"
                )
                d_twse = _http_get_json(u, timeout=6.0)
                raw_date = str(d_twse.get("date", ""))
                if d_twse.get("stat") == "OK" and len(raw_date) == 8 and d_twse.get("data"):
                    dt_fmt = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:8]}"
                    bucket = {
                        "foreign_buy": 0.0, "foreign_sell": 0.0,
                        "trust_buy": 0.0, "trust_sell": 0.0,
                        "dealer_buy": 0.0, "dealer_sell": 0.0,
                    }
                    for row in d_twse["data"]:
                        label = str(row[0])
                        b = _safe_float(row[1], 0.0)
                        s = _safe_float(row[2], 0.0)
                        if "外資" in label:
                            bucket["foreign_buy"] += b
                            bucket["foreign_sell"] += s
                        elif "投信" in label:
                            bucket["trust_buy"] += b
                            bucket["trust_sell"] += s
                        elif "自營商" in label:
                            bucket["dealer_buy"] += b
                            bucket["dealer_sell"] += s
                    return dt_fmt, bucket
            except Exception:
                pass
            return None, None

        latest_pair = _fetch_twse_bfi82u_day("")
        if latest_pair[0]:
            by_date[latest_pair[0]] = latest_pair[1]

        if len(by_date) < 6:
            tw_base = time.time() + 8 * 3600
            cand_days = []
            for offset in range(0, 14):
                tm = time.gmtime(tw_base - offset * 86400)
                if tm.tm_wday >= 5:
                    continue
                ds = time.strftime("%Y%m%d", tm)
                fmt = f"{ds[:4]}-{ds[4:6]}-{ds[6:8]}"
                if fmt not in by_date:
                    cand_days.append(ds)
                if len(cand_days) >= 8:
                    break
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p_spot:
                for dt_fmt, bucket in p_spot.map(_fetch_twse_bfi82u_day, cand_days):
                    if dt_fmt and bucket:
                        by_date[dt_fmt] = bucket

        dates = sorted(by_date.keys())
        history = []
        for dt in dates:
            b = by_date[dt]
            f_net = round((b["foreign_buy"] - b["foreign_sell"]) / 1e8, 2)
            t_net = round((b["trust_buy"] - b["trust_sell"]) / 1e8, 2)
            d_net = round((b["dealer_buy"] - b["dealer_sell"]) / 1e8, 2)
            tot_net = round(f_net + t_net + d_net, 2)
            prev = history[-1] if history else None
            history.append({
                "date": dt,
                "foreign": {
                    "buy": round(b["foreign_buy"] / 1e8, 2),
                    "sell": round(b["foreign_sell"] / 1e8, 2),
                    "net": f_net,
                    "diff": round(f_net - prev["foreign"]["net"], 2) if prev else None,
                },
                "trust": {
                    "buy": round(b["trust_buy"] / 1e8, 2),
                    "sell": round(b["trust_sell"] / 1e8, 2),
                    "net": t_net,
                    "diff": round(t_net - prev["trust"]["net"], 2) if prev else None,
                },
                "dealer": {
                    "buy": round(b["dealer_buy"] / 1e8, 2),
                    "sell": round(b["dealer_sell"] / 1e8, 2),
                    "net": d_net,
                    "diff": round(d_net - prev["dealer"]["net"], 2) if prev else None,
                },
                "total": {
                    "buy": round((b["foreign_buy"] + b["trust_buy"] + b["dealer_buy"]) / 1e8, 2),
                    "sell": round((b["foreign_sell"] + b["trust_sell"] + b["dealer_sell"]) / 1e8, 2),
                    "net": tot_net,
                    "diff": round(tot_net - prev["total"]["net"], 2) if prev else None,
                },
            })
        return history[-5:]

    def _get_futures():
        by_date = {}

        # 1. 優先直接向台灣期交所官方 futContractsDate 取得近 6 個交易日台指期未平倉（不受雲端 IP 限流）
        def _fetch_taifex_oi_day(ymd_slash):
            try:
                u = (
                    "https://www.taifex.com.tw/cht/3/futContractsDate"
                    f"?queryType=1&goDay=&doQuery=1&dateaddcnt=&queryDate={urllib.parse.quote(ymd_slash, safe='')}&commodityId=TXF"
                )
                req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=7.0, context=SSL_CTX) as resp:
                    html = resp.read().decode("utf-8", errors="replace")
                rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S | re.I)
                bucket = {}
                for row in rows:
                    cells = [
                        re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", c))
                        for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S | re.I)
                    ]
                    if len(cells) < 12:
                        continue
                    joined = "".join(cells[:3])
                    if "期貨小計" in joined or "合計" in joined:
                        break
                    long_oi = _parse_int_str(cells[-6])
                    short_oi = _parse_int_str(cells[-4])
                    net_oi = _parse_int_str(cells[-2])
                    if "自營商" in joined and "dealer" not in bucket:
                        bucket["dealer"] = {"long": long_oi, "short": short_oi, "net": net_oi}
                    elif "投信" in joined and "trust" not in bucket:
                        bucket["trust"] = {"long": long_oi, "short": short_oi, "net": net_oi}
                    elif "外資" in joined and "foreign" not in bucket:
                        bucket["foreign"] = {"long": long_oi, "short": short_oi, "net": net_oi}
                    if len(bucket) == 3:
                        break
                if len(bucket) == 3:
                    return ymd_slash.replace("/", "-"), bucket
            except Exception:
                pass
            return None, None

        tw_base = time.time() + 8 * 3600
        cand_slashes = []
        for offset in range(0, 12):
            tm = time.gmtime(tw_base - offset * 86400)
            if tm.tm_wday >= 5:
                continue
            cand_slashes.append(time.strftime("%Y/%m/%d", tm))
            if len(cand_slashes) >= 8:
                break

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p_fut:
            for dt_fmt, bucket in p_fut.map(_fetch_taifex_oi_day, cand_slashes):
                if dt_fmt and bucket:
                    by_date[dt_fmt] = bucket

        # 2. 備援：若期交所官方頁面未滿 5 日，再由 FinMind 補齊
        if len(by_date) < 5:
            try:
                u = f"https://api.finmindtrade.com/api/v4/data?dataset=TaiwanFuturesInstitutionalInvestors&data_id=TX&start_date={start_date}"
                d = _http_get_json(u, timeout=7.0)
                for r in (d.get("data") or []):
                    dt = str(r.get("date", ""))
                    if not dt or dt in by_date:
                        continue
                    inv = str(r.get("institutional_investors", ""))
                    long_oi = int(_safe_float(r.get("long_open_interest_balance_volume"), 0))
                    short_oi = int(_safe_float(r.get("short_open_interest_balance_volume"), 0))
                    net_oi = long_oi - short_oi
                    bucket = by_date.setdefault(dt, {})
                    if "外資" in inv:
                        bucket["foreign"] = {"long": long_oi, "short": short_oi, "net": net_oi}
                    elif "投信" in inv:
                        bucket["trust"] = {"long": long_oi, "short": short_oi, "net": net_oi}
                    elif "自營商" in inv:
                        bucket["dealer"] = {"long": long_oi, "short": short_oi, "net": net_oi}
            except Exception:
                pass

        dates = sorted(by_date.keys())
        history = []
        for idx, dt in enumerate(dates):
            b = by_date[dt]
            f = b.get("foreign", {"long": 0, "short": 0, "net": 0})
            t = b.get("trust", {"long": 0, "short": 0, "net": 0})
            dl = b.get("dealer", {"long": 0, "short": 0, "net": 0})
            tot = {
                "long": f["long"] + t["long"] + dl["long"],
                "short": f["short"] + t["short"] + dl["short"],
                "net": f["net"] + t["net"] + dl["net"],
            }
            prev = history[-1] if history else None
            entry = {
                "date": dt,
                "foreign": {**f, "diff": (f["net"] - prev["foreign"]["net"]) if prev else None},
                "trust": {**t, "diff": (t["net"] - prev["trust"]["net"]) if prev else None},
                "dealer": {**dl, "diff": (dl["net"] - prev["dealer"]["net"]) if prev else None},
                "total": {**tot, "diff": (tot["net"] - prev["total"]["net"]) if prev else None},
            }
            history.append(entry)
        return history[-5:]

    spot_hist, fut_hist = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(_get_spot)
        f2 = pool.submit(_get_futures)
        try:
            spot_hist = f1.result()
        except Exception:
            pass
        try:
            fut_hist = f2.result()
        except Exception:
            pass

    res = {
        "ok": True,
        "spotLatest": spot_hist[-1] if spot_hist else None,
        "spotHistory": list(reversed(spot_hist)),
        "futuresLatest": fut_hist[-1] if fut_hist else None,
        "futuresHistory": list(reversed(fut_hist)),
        "source": "TWSE / FinMind",
        "timestamp": int(time.time()),
    }
    if spot_hist or fut_hist:
        with _CACHE_LOCK:
            _INSTITUTIONAL_CACHE["fetched_at"] = time.time()
            _INSTITUTIONAL_CACHE["data"] = res
    return res


def _parse_int_str(v):
    try:
        s = str(v).replace(",", "").strip()
        if not s or s in ("-", "--", "N/A"):
            return 0
        return int(round(float(s)))
    except Exception:
        return 0


def _fetch_margin_day(yyyymmdd: str):
    """抓單一交易日上市 (TWSE MI_MARGN) + 上櫃 (TPEx margin/balance) 全部個股融資增減與餘額（張）"""
    day_map = {}

    def _get_twse():
        try:
            url = f"https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN?response=json&date={yyyymmdd}&selectType=ALL"
            d = _http_get_json(url, timeout=7.0)
            if d.get("stat") != "OK":
                return {}
            tables = d.get("tables") or []
            if len(tables) < 2:
                return {}
            rows = tables[1].get("data") or []
            res = {}
            for r in rows:
                if not isinstance(r, list) or len(r) < 7:
                    continue
                code = str(r[0]).strip().upper()
                if not _is_valid_tw_stock_or_etf(code):
                    continue
                prev_bal = _parse_int_str(r[5])
                cur_bal = _parse_int_str(r[6])
                res[code] = [cur_bal - prev_bal, cur_bal]
            return res
        except Exception:
            return {}

    def _get_tpex():
        try:
            ds = f"{yyyymmdd[:4]}/{yyyymmdd[4:6]}/{yyyymmdd[6:8]}"
            url = f"https://www.tpex.org.tw/www/zh-tw/margin/balance?date={ds}&response=json"
            d = _http_get_json(url, timeout=7.0)
            tables = d.get("tables") or []
            if not tables:
                return {}
            rows = tables[0].get("data") or []
            res = {}
            for r in rows:
                if not isinstance(r, list) or len(r) < 7:
                    continue
                code = str(r[0]).strip().upper()
                if not _is_valid_tw_stock_or_etf(code):
                    continue
                prev_bal = _parse_int_str(r[2])
                cur_bal = _parse_int_str(r[6])
                res[code] = [cur_bal - prev_bal, cur_bal]
            return res
        except Exception:
            return {}

    twse_res = _get_twse()
    if not twse_res:
        return None
    day_map.update(twse_res)
    tpex_res = _get_tpex()
    day_map.update(tpex_res)
    return day_map


def fetch_momentum_margin():
    """動能交易篩選：全市場融資增加量「近 3 個交易日平均」大於「近 20 個交易日平均」50% 以上之個股"""
    now = time.time()
    with _CACHE_LOCK:
        if _MOMENTUM_CACHE["data"] and (now - _MOMENTUM_CACHE["fetched_at"]) < 60:
            return _MOMENTUM_CACHE["data"]

    with _MOMENTUM_BUILD_LOCK:
        # 二次檢查避免重複建置
        with _CACHE_LOCK:
            if _MOMENTUM_CACHE["data"] and (time.time() - _MOMENTUM_CACHE["fetched_at"]) < 60:
                return _MOMENTUM_CACHE["data"]

        # 1. 取得最新官方融資交易日
        latest_date = ""
        try:
            d0 = _http_get_json(
                "https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN?response=json&selectType=ALL",
                timeout=7.0,
            )
            if d0.get("stat") == "OK" and d0.get("date"):
                latest_date = str(d0["date"]).strip()
        except Exception:
            pass

        # 2. 載入本地磁碟 20 日融資快取
        disk_by_date = {}
        try:
            if os.path.exists(MARGIN_HISTORY_CACHE_FILE):
                with open(MARGIN_HISTORY_CACHE_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict) and isinstance(raw.get("byDate"), dict):
                    disk_by_date = raw["byDate"]
        except Exception:
            disk_by_date = {}

        if not latest_date:
            if disk_by_date:
                latest_date = sorted(disk_by_date.keys())[-1]
            else:
                tw_tm = time.gmtime(time.time() + 8 * 3600)
                latest_date = time.strftime("%Y%m%d", tw_tm)

        # 3. 檢查是否需要補齊近 20 個交易日
        valid_dates = sorted([d for d in disk_by_date.keys() if d <= latest_date and disk_by_date.get(d)])
        need_fetch = (latest_date not in disk_by_date) or (len(valid_dates) < 20)

        if need_fetch:
            # 產生從 latest_date 往前推 36 天內的平日候選清單
            base_ts = int(calendar.timegm(time.strptime(latest_date, "%Y%m%d")))
            candidates = []
            for offset in range(0, 38):
                tm = time.gmtime(base_ts - offset * 86400)
                if tm.tm_wday >= 5:
                    continue
                ds = time.strftime("%Y%m%d", tm)
                if ds not in disk_by_date:
                    candidates.append(ds)

            # 分批抓取直到湊滿 20 個有效交易日（每批 4 執行緒避免交易所限流）
            batch_size = 5
            idx = 0
            while idx < len(candidates):
                valid_dates = sorted([d for d in disk_by_date.keys() if d <= latest_date and disk_by_date.get(d)])
                if len(valid_dates) >= 20 and latest_date in disk_by_date:
                    break
                chunk = candidates[idx:idx + batch_size]
                idx += batch_size
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    fmap = {pool.submit(_fetch_margin_day, ds): ds for ds in chunk}
                    for fut in concurrent.futures.as_completed(fmap):
                        ds = fmap[fut]
                        try:
                            res = fut.result()
                            if res:
                                disk_by_date[ds] = res
                        except Exception:
                            pass

            # 僅保留最近 22 個交易日並寫回磁碟
            keep_dates = sorted(disk_by_date.keys())[-22:]
            disk_by_date = {d: disk_by_date[d] for d in keep_dates}
            try:
                with open(MARGIN_HISTORY_CACHE_FILE, "w", encoding="utf-8") as f:
                    json.dump({"updatedAt": int(time.time()), "byDate": disk_by_date}, f, ensure_ascii=False)
            except Exception:
                pass

        dates = sorted([d for d in disk_by_date.keys() if d <= latest_date and disk_by_date.get(d)])[-20:]
        if len(dates) < 5:
            return {"ok": False, "error": "暫無法取得近 20 日融資資料", "items": []}

        # 4. 篩選：融資增加量近 3 個交易日平均 > 近 20 個交易日平均 50% 以上
        all_codes = set()
        for d in dates[-3:]:
            all_codes.update(disk_by_date[d].keys())

        n_days = len(dates)
        matched = []
        for code in all_codes:
            info = CATALOG_BY_CODE.get(code)
            # 動能交易篩選剔除 ETF（00 開頭或市場別為 ETF）
            if code.startswith("00") or (info and info.get("market") == "ETF"):
                continue
            diffs = []
            for d in dates:
                rec = disk_by_date[d].get(code)
                diffs.append(rec[0] if rec else 0)
            avg3 = sum(diffs[-3:]) / 3.0
            avg20 = sum(diffs) / float(n_days)
            # 嚴格校正條件：
            # 1. 近 3 日平均融資增加 >= 30 張，且最新單日為淨增加 (> 0)
            # 2. 近 20 日平均融資增加 >= 10 張（避免分母趨近於 0 產生數千%異常暴衝假訊號）
            # 3. 近 3 日平均大於近 20 日平均 50% 以上 (avg3 >= avg20 * 1.5)
            if avg3 < 30.0 or avg20 < 10.0 or diffs[-1] <= 0:
                continue
            if avg3 < avg20 * 1.5:
                continue

            growth_pct = ((avg3 - avg20) / avg20) * 100.0
            ratio = avg3 / avg20
            latest_rec = disk_by_date[dates[-1]].get(code) or [0, 0]
            sym = info["symbol"] if info else f"{code}.TW"
            market_label = info["market"] if info else "上市"
            sector = SUB_SECTOR_OVERRIDES.get(code) or (info.get("sector") if info else None) or market_label

            matched.append({
                "code": code,
                "symbol": sym,
                "name": info["name"] if info else code,
                "market": market_label,
                "sector": sector,
                "avg3": round(avg3, 1),
                "avg20": round(avg20, 1),
                "growthPct": round(growth_pct, 1),
                "ratio": round(ratio, 2),
                "sum3": int(sum(diffs[-3:])),
                "latestDiff": int(diffs[-1]),
                "balance": int(latest_rec[1]),
                "price": None,
                "change": None,
                "changePercent": None,
                "isLimitUp": False,
                "isLimitDown": False,
            })

        # 依近 3 日融資平均增加量由大到小排序，保留前 100 檔
        matched.sort(key=lambda x: (x["avg3"], x["growthPct"]), reverse=True)
        top_items = matched[:100]

        # 5. 補上即時現價與漲跌幅
        if top_items:
            syms = [it["symbol"] for it in top_items]
            live_map = fetch_yahoo_tw_stocks(syms)
            for it in top_items:
                q = live_map.get(it["symbol"])
                if q and q.get("ok"):
                    it["price"] = q.get("price")
                    it["change"] = q.get("change")
                    it["changePercent"] = q.get("changePercent")
                    it["isLimitUp"] = bool(q.get("isLimitUp"))
                    it["isLimitDown"] = bool(q.get("isLimitDown"))
                    if q.get("name") and it["name"] == it["code"]:
                        it["name"] = q["name"]

        fmt_latest = f"{dates[-1][:4]}-{dates[-1][4:6]}-{dates[-1][6:8]}" if len(dates[-1]) == 8 else dates[-1]
        fmt_start = f"{dates[0][:4]}-{dates[0][4:6]}-{dates[0][6:8]}" if len(dates[0]) == 8 else dates[0]

        res = {
            "ok": True,
            "latestDate": fmt_latest,
            "startDate": fmt_start,
            "tradingDays": n_days,
            "totalMatched": len(matched),
            "items": top_items,
            "source": "TWSE / TPEx 融資餘額",
            "timestamp": int(time.time()),
        }
        with _CACHE_LOCK:
            _MOMENTUM_CACHE["fetched_at"] = time.time()
            _MOMENTUM_CACHE["data"] = res
        return res


def fetch_us_markets(requested_us):
    """美股三大指數極速 0 秒即時引擎（道瓊 ^DJI / 納斯達克 ^IXIC / 費城半導體 ^SOX）：
    1. 優先 CNBC 美國原生即時行情（實測 0 秒延遲、0.35s 批次）
    2. 備援新浪美股即時行情（gb_dji / gb_ixic / gb_sox）"""
    if not requested_us:
        return {}

    out = fetch_cnbc_macros(requested_us)
    missing = [s for s in requested_us if not out.get(s, {}).get("ok")]
    if not missing:
        return out

    sina_us_map = {
        "^DJI": ("gb_dji", "道瓊指數"),
        "^IXIC": ("gb_ixic", "納斯達克"),
        "^SOX": ("gb_sox", "費城半導體"),
    }
    req_keys = [sina_us_map[s][0] for s in missing if s in sina_us_map]
    key_to_orig = {sina_us_map[s][0]: s for s in missing if s in sina_us_map}
    if req_keys:
        try:
            url = f"https://hq.sinajs.cn/list={','.join(req_keys)}"
            req = urllib.request.Request(
                url,
                headers={"User-Agent": USER_AGENT, "Referer": "https://finance.sina.com.cn/"},
            )
            with urllib.request.urlopen(req, timeout=3.5, context=SSL_CTX) as resp:
                raw_text = resp.read().decode("gbk", errors="ignore")
            for line in raw_text.splitlines():
                if "hq_str_" not in line or '="' not in line:
                    continue
                skey = line.split("hq_str_", 1)[1].split("=", 1)[0].strip()
                orig_sym = key_to_orig.get(skey)
                if not orig_sym:
                    continue
                payload = line.split('="', 1)[1].rsplit('"', 1)[0]
                parts = payload.split(",")
                if len(parts) < 8:
                    continue
                price = _safe_float(parts[1])
                if price is None or price <= 0:
                    continue
                change_pct = _safe_float(parts[2], 0.0)
                change = _safe_float(parts[4], 0.0)
                prev_close = price - change
                open_p = _safe_float(parts[5], prev_close)
                high_p = _safe_float(parts[6], max(price, prev_close))
                low_p = _safe_float(parts[7], min(price, prev_close))
                sparkline = _update_sparkline(orig_sym, price, prev_close, open_p, low_p, high_p)
                out[orig_sym] = {
                    "symbol": orig_sym,
                    "code": orig_sym,
                    "name": sina_us_map[orig_sym][1],
                    "market": "美股市場",
                    "price": round(price, 2),
                    "previousClose": round(prev_close, 2),
                    "change": round(change, 2),
                    "changePercent": round(change_pct, 2),
                    "open": round(open_p, 2),
                    "high": round(high_p, 2),
                    "low": round(low_p, 2),
                    "volume": None,
                    "currency": "USD",
                    "marketState": "REGULAR",
                    "timestamp": int(time.time()),
                    "sparkline": sparkline,
                    "source": "Sina美股即時",
                    "ok": True,
                }
        except Exception:
            pass
    return out


def fetch_batch_quotes(symbols):
    now = time.time()
    result = {}
    to_fetch_macros = []
    to_fetch_asia = []
    to_fetch_us = []
    to_fetch_tw = []
    need_btc = False
    need_fx = False

    with _CACHE_LOCK:
        for sym in symbols:
            cached = _QUOTE_CACHE.get(sym)
            is_tw = sym not in ("BTC-USD", "NQ=F", "GC=F", "BZ=F", "TWD=X") and sym not in ASIA_SYMBOLS_SET and sym not in US_SYMBOLS_SET
            ttl = TWSE_CACHE_TTL_SEC if is_tw else CACHE_TTL_SEC
            if cached and (now - cached["fetched_at"]) < ttl:
                result[sym] = cached["data"]
            elif sym == "BTC-USD":
                need_btc = True
            elif sym == "TWD=X":
                need_fx = True
            elif sym in ASIA_SYMBOLS_SET:
                to_fetch_asia.append(sym)
            elif sym in US_SYMBOLS_SET:
                to_fetch_us.append(sym)
            elif sym in ("NQ=F", "GC=F", "BZ=F"):
                to_fetch_macros.append(sym)
            else:
                to_fetch_tw.append(sym)

    if to_fetch_macros or to_fetch_asia or to_fetch_us or to_fetch_tw or need_btc or need_fx:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            futs = []
            if to_fetch_macros:
                futs.append(pool.submit(fetch_sina_futures, to_fetch_macros))
            if to_fetch_asia:
                futs.append(pool.submit(fetch_asia_markets, to_fetch_asia))
            if to_fetch_us:
                futs.append(pool.submit(fetch_us_markets, to_fetch_us))
            if need_btc:
                futs.append(pool.submit(fetch_binance_btc))
            if need_fx:
                futs.append(pool.submit(fetch_tradingview_usdtwd))
            if to_fetch_tw:
                futs.append(pool.submit(fetch_twse_stocks, to_fetch_tw))

            for fut in concurrent.futures.as_completed(futs):
                batch = fut.result()
                for sym, q in batch.items():
                    if q.get("ok"):
                        with _CACHE_LOCK:
                            prev_good = _LAST_GOOD_QUOTE.get(sym)
                            # 防倒退機制：若新報價的成交時間戳明顯舊於上次有效報價，保留較新那筆
                            new_ts = q.get("tradeTimestamp")
                            old_ts = prev_good.get("tradeTimestamp") if prev_good else None
                            if prev_good and new_ts and old_ts and new_ts < old_ts:
                                q = prev_good
                            else:
                                _LAST_GOOD_QUOTE[sym] = q
                            _QUOTE_CACHE[sym] = {"fetched_at": time.time(), "data": q}
                        result[sym] = q
                    else:
                        with _CACHE_LOCK:
                            last_good = _LAST_GOOD_QUOTE.get(sym)
                        result[sym] = last_good if last_good else q

    return result


def search_stocks(query: str):
    q = query.strip()
    with _CATALOG_LOCK:
        source_list = list(FULL_CATALOG)

    if not q:
        return source_list[:20]

    q_norm = q.replace("臺", "台").upper()
    q_upper = q.upper()
    exact_matches = []
    prefix_matches = []
    partial_matches = []
    seen = set()

    for item in source_list:
        code_u = item["code"].upper()
        name_n = item["name"].replace("臺", "台").upper()
        sec_n = item.get("sector", "").replace("臺", "台").upper()
        if code_u == q_norm or name_n == q_norm:
            exact_matches.append(item)
            seen.add(item["symbol"])
        elif code_u.startswith(q_norm) or name_n.startswith(q_norm):
            prefix_matches.append(item)
            seen.add(item["symbol"])
        elif (
            q_norm in code_u
            or q_norm in name_n
            or q_norm in sec_n
            or q_upper in item["symbol"].upper()
        ):
            partial_matches.append(item)
            seen.add(item["symbol"])

    matches = exact_matches + prefix_matches + partial_matches

    if q_upper.replace("L", "").replace("R", "").isalnum() and q_upper[0].isdigit():
        tw_sym = f"{q_upper}.TW"
        two_sym = f"{q_upper}.TWO"
        if tw_sym not in seen and two_sym not in seen:
            matches.append({
                "code": q_upper,
                "symbol": tw_sym,
                "name": f"台股代號 {q_upper} (上市)",
                "market": "上市",
                "sector": "自訂代號",
            })
            matches.append({
                "code": q_upper,
                "symbol": two_sym,
                "name": f"台股代號 {q_upper} (上櫃)",
                "market": "上櫃",
                "sector": "自訂代號",
            })

    return matches[:25]


class MarketRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def log_message(self, format, *args):
        if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)

    def end_headers(self):
        # 確保 index.html / style.css / app.js 每次更新都能即時生效，避免瀏覽器快取舊版 JS
        if not any(h[0].lower() == "cache-control" for h in getattr(self, "_headers_buffer_check", [])):
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        super().end_headers()

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)

        if parsed.path == "/healthz":
            self._send_json({"ok": True})
            return

        if parsed.path == "/api/quotes":
            params = urllib.parse.parse_qs(parsed.query)
            raw_list = params.get("symbols", [""])[0]
            symbols = [s.strip() for s in raw_list.split(",") if s.strip()][:110]
            quotes = fetch_batch_quotes(symbols) if symbols else {}
            self._send_json({
                "ok": True,
                "serverTime": int(time.time() * 1000),
                "quotes": quotes,
            })
            return

        if parsed.path == "/api/technical":
            params = urllib.parse.parse_qs(parsed.query)
            sym = params.get("symbol", [""])[0]
            period = params.get("period", ["D"])[0]
            self._send_json(fetch_technical_analysis(sym, period))
            return

        if parsed.path == "/api/stock-chips":
            params = urllib.parse.parse_qs(parsed.query)
            sym = params.get("symbol", [""])[0]
            self._send_json(fetch_stock_chips(sym))
            return

        if parsed.path == "/api/institutional":
            self._send_json(fetch_institutional_data())
            return

        if parsed.path == "/api/momentum-margin":
            self._send_json(fetch_momentum_margin())
            return

        if parsed.path == "/api/top-volume":
            params = urllib.parse.parse_qs(parsed.query)
            try:
                limit = min(150, max(10, int(params.get("limit", ["100"])[0])))
            except ValueError:
                limit = 100
            self._send_json(fetch_top_volume_100(limit))
            return

        if parsed.path == "/api/intraday":
            params = urllib.parse.parse_qs(parsed.query)
            raw_list = params.get("symbols", [""])[0]
            symbols = [s.strip() for s in raw_list.split(",") if s.strip()][:60]
            series = fetch_batch_intraday(symbols) if symbols else {}
            self._send_json({"ok": True, "series": series})
            return

        if parsed.path == "/api/fundamentals":
            params = urllib.parse.parse_qs(parsed.query)
            sym = params.get("symbol", [""])[0]
            self._send_json(fetch_fundamentals(sym))
            return

        if parsed.path == "/api/orderbook":
            params = urllib.parse.parse_qs(parsed.query)
            sym = params.get("symbol", [""])[0]
            self._send_json(fetch_orderbook(sym))
            return

        if parsed.path == "/api/search":
            params = urllib.parse.parse_qs(parsed.query)
            q = params.get("q", [""])[0]
            self._send_json({"ok": True, "results": search_stocks(q)})
            return

        if parsed.path == "/api/catalog":
            with _CATALOG_LOCK:
                data = list(FULL_CATALOG)
            self._send_json({"ok": True, "count": len(data), "catalog": data})
            return

        return super().do_GET()


def main():
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    # 背景載入全台股上市/上櫃完整清單（2,000+ 檔）並預熱動能交易 20 日融資快取
    def _warmup():
        load_full_tw_catalog()
        try:
            fetch_momentum_margin()
        except Exception:
            pass

    threading.Thread(target=_warmup, daemon=True).start()

    host = os.environ.get("HOST") or ("0.0.0.0" if os.environ.get("PORT") else "127.0.0.1")
    server = ThreadingHTTPServer((host, port), MarketRequestHandler)
    print(f"即時金融看板伺服器已啟動：http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n伺服器已停止。", flush=True)
        server.server_close()


if __name__ == "__main__":
    main()
