# Roadmap

## Done: Phase 1, foundation

- [x] FastAPI backend, Next.js frontend, SQLite database
- [x] Data provider interface with demo data, CSV import and optional Alpha Vantage
- [x] Request cache, request limit handling, data validation, visible source and date
- [x] Overview, Markets, asset pages, Watchlist, Settings
- [x] Candlestick and line charts with volume
- [x] Tests, linting, Windows instructions
- [x] `start.ps1` installs and starts everything, checked on Windows 11 with Python 3.13 and Node 24

## Open from Phase 1

- [ ] Try Alpha Vantage with a real key (tested against simulated answers)
- [ ] Create the private GitHub repository `MarketMind` and push `main` to it

## Phase 2: technical analysis

- [ ] Volatility, RSI, MACD, SMA, EMA
- [ ] Market scanner
- [ ] MarketMind Score from 0 to 100 with visible factors

## Phase 3: forecasting

- [ ] Split and dividend adjustment for every source used in evaluation
- [ ] Baseline and statistical forecasts for 1, 7 and 30 trading days
- [ ] Scikit-learn models, walk-forward validation, backtesting with costs

## Phase 4: news

- [ ] News source, asset news, sentiment

## Phase 5: assistant and simulation

- [ ] AI assistant, paper trading, advanced analytics

## Phase 6: product

- [ ] Accounts, deployment, PostgreSQL with Alembic, subscriptions
- [ ] Data licenses that allow commercial use
