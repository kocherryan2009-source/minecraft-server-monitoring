# MarketMind

A local dashboard for financial market data. It shows prices, candlestick charts, returns and a
watchlist, and always states where a price comes from and how current it is.

This is Phase 1. Indicators, forecasts, news and backtesting are planned in [ROADMAP.md](ROADMAP.md).

| Data source | Label in the app | What it is |
| --- | --- | --- |
| Demo data | Synthetic | Generated prices for fictional instruments. Works offline. |
| CSV import | Historical | Daily price files you import. Stored in the local database. |
| Alpha Vantage (optional) | Delayed | Real end-of-day prices for stocks and ETFs. Needs a free key. |

## Set up on Windows

You need these programs. Check them in PowerShell:

```powershell
git --version
py --version      # 3.12 or newer
node --version    # 20.9 or newer
```

Missing ones can be installed with `winget install Git.Git`, `winget install Python.Python.3.13` and
`winget install OpenJS.NodeJS.LTS`. Open a new PowerShell window afterwards.

If you use [uv](https://docs.astral.sh/uv/), `py` may be missing. `start.ps1` then uses a Python 3.12 or
newer that uv has installed, preferably 3.13. `uv python install 3.13` adds one.

Get the code:

```powershell
git clone https://github.com/kocherryan2009-source/MarketMind.git
cd MarketMind
```

## Start

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

The first run installs everything into the project folder, which takes a few minutes. The script then
starts the backend and the frontend and opens <http://localhost:3000>. Press Ctrl+C to stop both.
It installs again only when a dependency file changed. Options: `-SetupOnly` installs without
starting, `-NoBrowser` does not open the browser.

The API documentation is at <http://localhost:8000/docs>. The database is created at
`backend\data\marketmind.db`.

### Start by hand

This does the same without the script. `npm.cmd` also works when PowerShell blocks scripts.

```powershell
# Once
cd backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
cd ..\frontend
npm.cmd ci

# Window 1, in backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Window 2, in frontend
npm.cmd run dev
```

## Load your own data

**CSV:** open Settings and choose a file. It needs the columns Date, Open, High, Low and Close;
Volume and Adj Close are optional. Dates are `YYYY-MM-DD` or `DD.MM.YYYY`. Dates with slashes such as
`03/04/2024` are refused because day and month cannot be told apart. One invalid row stops the whole
import, and the message names the line. A sample file is linked next to the import button.

**Alpha Vantage:** request a [free key](https://www.alphavantage.co/support/#api-key), set
`ALPHA_VANTAGE_API_KEY` in `backend\.env` and restart the backend. Then search for assets in Settings.
A free key allows 25 requests per day and returns the latest 100 trading days without split or
dividend adjustment. MarketMind stores each answer for 12 hours and counts requests, so browsing does
not use up the limit.

## Settings

All values are optional. See [`backend/.env.example`](backend/.env.example) and
[`frontend/.env.example`](frontend/.env.example).

`start.ps1` always uses ports 8000 and 3000. To use others, start by hand: run the backend with another `--port` and set
`BACKEND_URL` in `frontend\.env.local`. Restart `npm.cmd run dev`; for a production build, build again, because the
address is fixed at build time. If you change the frontend port, add its address to `CORS_ORIGINS`
in `backend\.env`, otherwise saving is refused.

## Checks

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .

cd ..\frontend
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

## Problems

| Symptom | Solution |
| --- | --- |
| "The MarketMind backend is not responding" | Start the app again and read the backend messages in the PowerShell window. |
| "This origin is not allowed" | Open the app at `localhost:3000`, or add your address to `CORS_ORIGINS`. |
| "Port 3000 is already in use" (or 8000) | MarketMind may already be running in another window. Stop it there. |
| `py` is not found | Use `start.ps1`, which also finds `python` and Python versions from uv. By hand, use `python`, or the path that `uv python find 3.13` prints. |
| You want to start over | Stop the backend and delete `backend\data`. This removes imports and the watchlist. |

## Disclaimer

MarketMind is for information and education only. It does not give investment advice, and past prices
do not predict future results. It has no login: run it on your own computer and do not put it on a
public server.

Charts use [Lightweight Charts](https://www.tradingview.com/lightweight-charts/) by TradingView. Its
license requires the attribution logo in the chart to stay visible. Check the terms of Alpha Vantage
before any commercial use of its data.
