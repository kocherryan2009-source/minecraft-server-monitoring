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

Get the code:

```powershell
git clone --branch claude/project-thread-qz57ju https://github.com/kocherryan2009-source/minecraft-server-monitoring.git
cd minecraft-server-monitoring\marketmind
```

Install the backend and the frontend once:

```powershell
cd backend
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env

cd ..\frontend
npm.cmd ci
cd ..
```

These commands do not activate the virtual environment and use `npm.cmd`, so they also work when
PowerShell blocks scripts.

## Start

Use two PowerShell windows, both opened in the `marketmind` folder.

Window 1, backend:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Window 2, frontend:

```powershell
cd frontend
npm.cmd run dev
```

Open <http://localhost:3000>. The API documentation is at <http://localhost:8000/docs>.
Press Ctrl+C in each window to stop. The database is created at `backend\data\marketmind.db`.

For a faster frontend without live reload, use `npm.cmd run build` and then `npm.cmd run start`.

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

If port 8000 is taken, start the backend with another `--port` and set `BACKEND_URL` in
`frontend\.env.local`. Restart `npm.cmd run dev`; for a production build, build again, because the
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
| "The MarketMind backend is not responding" | Start the backend in window 1 and check that it uses port 8000. |
| "This origin is not allowed" | Open the app at `localhost:3000`, or add your address to `CORS_ORIGINS`. |
| `py` is not found | Use `python` instead, or reinstall Python with the launcher. |
| You want to start over | Stop the backend and delete `backend\data`. This removes imports and the watchlist. |

## Disclaimer

MarketMind is for information and education only. It does not give investment advice, and past prices
do not predict future results. It has no login: run it on your own computer and do not put it on a
public server.

Charts use [Lightweight Charts](https://www.tradingview.com/lightweight-charts/) by TradingView. Its
license requires the attribution logo in the chart to stay visible. Check the terms of Alpha Vantage
before any commercial use of its data.
