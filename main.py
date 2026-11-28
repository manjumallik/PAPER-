from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from pathlib import Path
import sqlite3, random, time, os, json
from threading import Lock
import requests
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE.parent / ".env")
DB_PATH = Path(__file__).resolve().parent.parent / "paper_trading.db"
app = FastAPI(title="India Paper Trading", version="1.0.0",
              description="BSE, NSE and MCX simulated paper trading. No real orders are sent.")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
db_lock = Lock()

# Demo instruments and indicative reference prices. Replace with a licensed data adapter.
INSTRUMENTS = [
    {"symbol":"RELIANCE","name":"Reliance Industries","exchange":"NSE","segment":"EQ","price":1450.0},
    {"symbol":"TCS","name":"Tata Consultancy Services","exchange":"NSE","segment":"EQ","price":3250.0},
    {"symbol":"HDFCBANK","name":"HDFC Bank","exchange":"NSE","segment":"EQ","price":1680.0},
    {"symbol":"INFY","name":"Infosys","exchange":"NSE","segment":"EQ","price":1540.0},
    {"symbol":"SBIN","name":"State Bank of India","exchange":"NSE","segment":"EQ","price":820.0},
    {"symbol":"RELIANCE","name":"Reliance Industries","exchange":"BSE","segment":"EQ","price":1451.0},
    {"symbol":"TCS","name":"Tata Consultancy Services","exchange":"BSE","segment":"EQ","price":3252.0},
    {"symbol":"GOLD","name":"Gold Futures (demo)","exchange":"MCX","segment":"FUT","price":71500.0},
    {"symbol":"SILVER","name":"Silver Futures (demo)","exchange":"MCX","segment":"FUT","price":83500.0},
    {"symbol":"CRUDEOIL","name":"Crude Oil Futures (demo)","exchange":"MCX","segment":"FUT","price":6200.0},
]
quotes = {f'{i["exchange"]}:{i["symbol"]}': dict(i, change=0.0, updated=time.time(), source="SIMULATED") for i in INSTRUMENTS}
quote_lock = Lock()

def connect():
    con = sqlite3.connect(DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS account (
          id INTEGER PRIMARY KEY CHECK(id=1), cash REAL NOT NULL, starting_cash REAL NOT NULL
        );
        INSERT OR IGNORE INTO account(id,cash,starting_cash) VALUES(1,1000000,1000000);
        CREATE TABLE IF NOT EXISTS orders (
          id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT DEFAULT CURRENT_TIMESTAMP,
          exchange TEXT NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
          quantity INTEGER NOT NULL, price REAL NOT NULL, value REAL NOT NULL,
          status TEXT NOT NULL DEFAULT 'FILLED'
        );
        CREATE TABLE IF NOT EXISTS holdings (
          exchange TEXT NOT NULL, symbol TEXT NOT NULL, quantity INTEGER NOT NULL,
          avg_price REAL NOT NULL, PRIMARY KEY(exchange,symbol)
        );
        """)
init_db()

class OrderRequest(BaseModel):
    exchange: str
    symbol: str
    side: str
    quantity: int = Field(gt=0, le=100000)


QUOTE_PROVIDER = os.getenv("QUOTE_PROVIDER", "simulated").strip().lower()
ZERODHA_API_KEY = os.getenv("ZERODHA_API_KEY", "").strip()
ZERODHA_ACCESS_TOKEN = os.getenv("ZERODHA_ACCESS_TOKEN", "").strip()
# Map app display IDs to exact Kite exchange:tradingsymbol keys.
# Example: {"NSE:RELIANCE":"NSE:RELIANCE","MCX:GOLD":"MCX:GOLDM26DECFUT"}
try:
    ZERODHA_INSTRUMENTS = json.loads(os.getenv("ZERODHA_INSTRUMENTS", "{}"))
except json.JSONDecodeError:
    ZERODHA_INSTRUMENTS = {}
UPSTOX_ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN", "").strip()
try:
    UPSTOX_INSTRUMENT_KEYS = json.loads(os.getenv("UPSTOX_INSTRUMENT_KEYS", "{}"))
except json.JSONDecodeError:
    UPSTOX_INSTRUMENT_KEYS = {}

def update_quotes():
    """Refresh cached quotes from Upstox or generate demo ticks."""
    if QUOTE_PROVIDER == "zerodha":
        if not ZERODHA_API_KEY or not ZERODHA_ACCESS_TOKEN:
            raise RuntimeError("Zerodha mode selected but ZERODHA_API_KEY or ZERODHA_ACCESS_TOKEN is missing.")
        mapped = []
        with quote_lock:
            for app_key, kite_key in ZERODHA_INSTRUMENTS.items():
                if app_key in quotes and isinstance(kite_key, str) and ":" in kite_key:
                    mapped.append((app_key, kite_key.strip()))
        if not mapped:
            raise RuntimeError("No valid ZERODHA_INSTRUMENTS configured.")
        params = [("i", kite_key) for _, kite_key in mapped]
        response = requests.get(
            "https://api.kite.trade/quote/ltp",
            params=params,
            headers={"X-Kite-Version": "3",
                     "Authorization": f"token {ZERODHA_API_KEY}:{ZERODHA_ACCESS_TOKEN}"},
            timeout=8,
        )
        response.raise_for_status()
        data = response.json().get("data", {})
        now = time.time()
        with quote_lock:
            for app_key, kite_key in mapped:
                item = data.get(kite_key)
                if item and item.get("last_price") is not None:
                    q = quotes[app_key]
                    old = q["price"]
                    q["price"] = float(item["last_price"])
                    q["change"] = round(q["price"] - old, 2)
                    q["updated"] = now
                    q["source"] = "ZERODHA LIVE"
        return

    if QUOTE_PROVIDER == "upstox":
        if not UPSTOX_ACCESS_TOKEN:
            raise RuntimeError("Upstox mode selected but UPSTOX_ACCESS_TOKEN is missing.")
        configured = []
        with quote_lock:
            for key, instrument_key in UPSTOX_INSTRUMENT_KEYS.items():
                if key in quotes and isinstance(instrument_key, str) and instrument_key.strip():
                    configured.append((key, instrument_key.strip()))
        if not configured:
            raise RuntimeError("No valid UPSTOX_INSTRUMENT_KEYS configured.")
        keys = ",".join(item[1] for item in configured)
        response = requests.get(
            "https://api.upstox.com/v3/market-quote/ltp",
            params={"instrument_key": keys},
            headers={"Accept": "application/json", "Authorization": f"Bearer {UPSTOX_ACCESS_TOKEN}"},
            timeout=8,
        )
        response.raise_for_status()
        data = response.json().get("data", {})
        now = time.time()
        with quote_lock:
            for key, instrument_key in configured:
                item = next((v for v in data.values()
                            if v.get("instrument_token") == instrument_key), None)
                if item and item.get("last_price") is not None:
                    q = quotes[key]
                    old = q["price"]
                    q["price"] = float(item["last_price"])
                    q["change"] = round(q["price"] - old, 2)
                    q["updated"] = now
                    q["source"] = "UPSTOX LIVE"
        return
    with quote_lock:
        for q in quotes.values():
            old = q["price"]
            q["price"] = round(max(old * 0.01, old * (1 + random.uniform(-0.0012, 0.0012))), 2)
            q["change"] = round(q["price"] - old, 2)
            q["updated"] = time.time()
            q["source"] = "SIMULATED"

def get_quote(exchange, symbol):
    with quote_lock:
        q = quotes.get(f"{exchange}:{symbol}")
        return dict(q) if q else None

def provider_status():
    if QUOTE_PROVIDER == "zerodha":
        configured = bool(ZERODHA_API_KEY and ZERODHA_ACCESS_TOKEN and ZERODHA_INSTRUMENTS)
        return {"provider":"Zerodha Kite Connect",
                "mode":"LIVE" if configured else "LIVE_NOT_CONFIGURED",
                "configured_instruments":len(ZERODHA_INSTRUMENTS),
                "message":"Kite Connect LTP snapshot" if configured else "Configure Kite API key, access token, and instrument mappings"}
    if QUOTE_PROVIDER == "upstox":
        configured = bool(UPSTOX_ACCESS_TOKEN and UPSTOX_INSTRUMENT_KEYS)
        return {"provider":"Upstox", "mode":"LIVE" if configured else "LIVE_NOT_CONFIGURED",
                "configured_instruments":len(UPSTOX_INSTRUMENT_KEYS),
                "message":"Upstox LTP V3" if configured else "Configure .env token and instrument keys"}
    return {"provider":"Simulated", "mode":"SIMULATED", "configured_instruments":len(quotes),
            "message":"Demo prices only; not live exchange data"}

@app.get("/api/quotes")
def api_quotes(exchange: str = "ALL"):
    try:
        update_quotes()
        status = provider_status()
        with quote_lock:
            rows = [dict(q) for q in quotes.values() if exchange == "ALL" or q["exchange"] == exchange.upper()]
        return {"mode":status["mode"], "provider":status["provider"], "quotes":rows, "updated_at":time.time()}
    except requests.RequestException as exc:
        raise HTTPException(502, f"Live market-data request failed: {exc}")
    except RuntimeError as exc:
        raise HTTPException(503, str(exc))

@app.get("/api/market-data/status")
def market_data_status():
    return provider_status()

@app.get("/api/dashboard")
def dashboard():
    with connect() as con:
        acct = con.execute("SELECT cash,starting_cash FROM account WHERE id=1").fetchone()
        holdings = con.execute("SELECT * FROM holdings WHERE quantity != 0").fetchall()
        orders = con.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 10").fetchall()
    holding_rows, market_value, unrealized = [], 0.0, 0.0
    for h in holdings:
        q = get_quote(h["exchange"], h["symbol"])
        ltp = q["price"] if q else h["avg_price"]
        mv = ltp * h["quantity"]
        pnl = (ltp - h["avg_price"]) * h["quantity"]
        market_value += mv
        unrealized += pnl
        holding_rows.append({**dict(h), "ltp":ltp, "market_value":round(mv,2), "pnl":round(pnl,2)})
    return {
        "cash":round(acct["cash"],2), "starting_cash":acct["starting_cash"],
        "market_value":round(market_value,2), "unrealized_pnl":round(unrealized,2),
        "equity":round(acct["cash"]+market_value,2),
        "holdings":holding_rows, "orders":[dict(o) for o in orders],
        "mode":"PAPER"
    }

@app.post("/api/order")
def place_order(order: OrderRequest):
    exchange, symbol, side = order.exchange.upper(), order.symbol.upper(), order.side.upper()
    if exchange not in {"BSE","NSE","MCX"}:
        raise HTTPException(400, "Exchange must be BSE, NSE or MCX.")
    if side not in {"BUY","SELL"}:
        raise HTTPException(400, "Side must be BUY or SELL.")
    q = get_quote(exchange, symbol)
    if not q:
        raise HTTPException(404, "Instrument not found in demo instrument list.")
    price, qty, value = q["price"], order.quantity, q["price"] * order.quantity
    with db_lock, connect() as con:
        acct = con.execute("SELECT cash FROM account WHERE id=1").fetchone()
        h = con.execute("SELECT quantity,avg_price FROM holdings WHERE exchange=? AND symbol=?",
                        (exchange,symbol)).fetchone()
        held = h["quantity"] if h else 0
        avg = h["avg_price"] if h else 0.0
        if side == "BUY":
            if acct["cash"] < value:
                raise HTTPException(400, f"Insufficient paper cash. Required ₹{value:,.2f}.")
            new_qty = held + qty
            new_avg = ((held * avg) + value) / new_qty
            con.execute("UPDATE account SET cash=cash-? WHERE id=1",(value,))
            con.execute("""INSERT INTO holdings(exchange,symbol,quantity,avg_price) VALUES(?,?,?,?)
                ON CONFLICT(exchange,symbol) DO UPDATE SET quantity=excluded.quantity,avg_price=excluded.avg_price""",
                (exchange,symbol,new_qty,new_avg))
        else:
            if held < qty:
                raise HTTPException(400, f"Not enough units to sell. Available: {held}.")
            new_qty = held - qty
            con.execute("UPDATE account SET cash=cash+? WHERE id=1",(value,))
            if new_qty == 0:
                con.execute("DELETE FROM holdings WHERE exchange=? AND symbol=?",(exchange,symbol))
            else:
                con.execute("UPDATE holdings SET quantity=? WHERE exchange=? AND symbol=?",(new_qty,exchange,symbol))
        con.execute("INSERT INTO orders(exchange,symbol,side,quantity,price,value) VALUES(?,?,?,?,?,?)",
                    (exchange,symbol,side,qty,price,value))
    return {"ok":True,"message":f"{side} {qty} {symbol} @ ₹{price:,.2f} (paper fill)","price":price}

@app.get("/api/orders")
def orders():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 100").fetchall()]

@app.post("/api/reset")
def reset_account():
    with db_lock, connect() as con:
        con.execute("UPDATE account SET cash=starting_cash WHERE id=1")
        con.execute("DELETE FROM orders")
        con.execute("DELETE FROM holdings")
    return {"ok":True,"message":"Paper account reset to ₹10,00,000."}

@app.get("/health")
def health():
    return {"status":"ok","mode":"paper"}
