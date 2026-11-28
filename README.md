# TradeSim India — BSE / NSE / MCX Paper Trading

A responsive, local-first paper trading web app for practicing Indian equities and commodity futures. Built with **FastAPI**, vanilla JavaScript, and **SQLite**.

> **Important:** This repository is a paper-trading simulator. It does not connect to a broker, does not send real orders, and does not provide live exchange prices. The included market watch uses clearly labeled simulated prices. Replace the demo quote adapter with a licensed data source before using live market data.

## Features

- Market watch grouped by **BSE**, **NSE**, and **MCX**
- Simulated price ticks, refreshed every 3 seconds
- Paper market BUY / SELL orders with instant simulated fills
- ₹10,00,000 starting virtual cash
- Holdings, average cost, market value, and unrealized P&L
- Order history stored in SQLite
- Insufficient-cash and insufficient-quantity checks
- Reset paper account
- Responsive desktop and mobile interface
- Docker support and health endpoint

## Quick start

Requires Python 3.10+.

```bash
git clone https://github.com/YOUR_USERNAME/india-paper-trading.git
cd india-paper-trading

python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

API docs: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/health

## Docker

```bash
docker build -t tradesim-india .
docker run --rm -p 8000:8000 -v tradesim-data:/app tradesim-india
```

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/quotes?exchange=NSE` | Simulated quotes; `ALL`, `BSE`, `NSE`, `MCX` |
| GET | `/api/dashboard` | Cash, equity, holdings, recent orders |
| POST | `/api/order` | Place a paper order |
| GET | `/api/orders` | Recent order history |
| POST | `/api/reset` | Reset cash, holdings, and order history |
| GET | `/health` | Health status |

Example order:

```json
{
  "exchange": "NSE",
  "symbol": "RELIANCE",
  "side": "BUY",
  "quantity": 2
}
```

## Add real market data (optional)

The demo `update_quotes()` function in `app/main.py` generates random simulated ticks. To show live/near-live data, integrate a provider or broker API that you are authorized to use, then update the quote cache with that provider's data.

- Respect exchange and provider licensing, redistribution rules, rate limits, and market-data entitlements.
- Do not scrape exchange websites or expose API credentials in frontend JavaScript.
- Keep paper order execution separate from market-data ingestion.
- For MCX futures, use the exact contract symbol, expiry, lot size, and tick size from your provider. The included MCX symbols are educational placeholders, not tradeable contract identifiers.

## Suggested GitHub setup

1. Create a new GitHub repository named `india-paper-trading`.
2. Upload/push this project folder.
3. Keep `paper_trading.db` out of Git (already covered by `.gitignore`).
4. Add screenshots to a `screenshots/` folder and update this README.
5. For public deployment, add authentication, HTTPS, rate limiting, and per-user database isolation first. The demo is designed for local learning, not multi-user production.

## Disclaimer

Educational software only. Simulated prices and fills may differ materially from actual market conditions. This is not investment advice. No real money is involved.


## Enable live market prices (Upstox)

This version includes an Upstox LTP V3 adapter. It polls the Upstox quote endpoint every 3 seconds from the backend. Your access token stays server-side; the app still sends only paper orders to its own local simulator.

1. Obtain an active Upstox developer access token with market-data permission.
2. Copy `.env.example` to `.env`.
3. Set `QUOTE_PROVIDER=upstox`, `UPSTOX_ACCESS_TOKEN`, and `UPSTOX_INSTRUMENT_KEYS`.
4. Add exact provider instrument keys matching the app's exchange:symbol IDs. Use the correct MCX contract and expiry.

Example:

```env
QUOTE_PROVIDER=upstox
UPSTOX_ACCESS_TOKEN=YOUR_ACCESS_TOKEN
UPSTOX_INSTRUMENT_KEYS={"NSE:RELIANCE":"NSE_EQ|YOUR_INSTRUMENT_KEY","BSE:RELIANCE":"BSE_EQ|YOUR_INSTRUMENT_KEY","MCX:GOLD":"MCX_FO|YOUR_GOLD_CONTRACT_KEY"}
```

Only mapped instruments receive live updates. Unmapped instruments retain their last/demo price and should not be treated as live. The API supports up to 500 instrument keys per request. This adapter uses REST snapshots, not a tick-by-tick WebSocket feed.

Official documentation: https://upstox.com/developer/api-documentation/ltp-v3/

Never commit `.env` or expose the access token in browser JavaScript. Respect provider/exchange licensing, rate limits, and data entitlements.


## Zerodha Kite Connect live prices

The app supports Zerodha Kite Connect LTP snapshots in paper mode. Set `QUOTE_PROVIDER=zerodha` in `.env`, then provide your API key, a valid access token, and exact exchange/tradingsymbol mappings:

```env
QUOTE_PROVIDER=zerodha
ZERODHA_API_KEY=YOUR_KITE_API_KEY
ZERODHA_ACCESS_TOKEN=YOUR_KITE_ACCESS_TOKEN
ZERODHA_INSTRUMENTS={"NSE:RELIANCE":"NSE:RELIANCE","BSE:RELIANCE":"BSE:RELIANCE","MCX:GOLD":"MCX:EXACT_CURRENT_GOLD_FUTURES_SYMBOL"}
```

The demo app's `MCX:GOLD` is only a display alias. Map it to the actual MCX futures trading symbol for the chosen expiry (as listed by Kite). Add one mapping per watchlist instrument. Only mapped instruments receive live quotes; unmapped rows must be considered demo/stale.

The adapter calls Kite's `/quote/ltp` REST endpoint and refreshes when the dashboard polls. This is a quote snapshot, not tick-by-tick WebSocket streaming. For continuous live ticks, the next upgrade should use Kite Connect WebSocket streaming. Kite Connect live market data requires the appropriate paid Connect subscription/data entitlement; the free Personal plan does not include live market data. No Zerodha orders are sent: paper fills remain simulated.

Official docs:
- [Kite market quotes](https://kite.trade/docs/connect/v3/market-quotes/)
- [Kite Connect pricing and API access](https://zerodha.com/products/api/)

Never commit `.env` or expose credentials in frontend code.


## Android APK

This repository includes an Android WebView app and GitHub Actions APK build. Follow [ANDROID-APK-GUIDE.md](ANDROID-APK-GUIDE.md) to configure your deployed backend URL and build/download the APK from a mobile phone.
