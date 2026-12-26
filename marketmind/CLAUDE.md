# MarketMind

Local market data dashboard. FastAPI backend, Next.js frontend, SQLite. Phase status: `ROADMAP.md`.
Setup and Windows commands: `README.md`. `start.ps1` installs and starts everything on Windows. It must
stay ASCII and work in Windows PowerShell 5.1.

## Architecture

```
Browser -> Next.js :3000 -> (rewrite /api/*) -> FastAPI :8000 -> providers -> SQLite / external API
```

- `backend/app/providers/`: one file per data source, all implementing `base.MarketDataProvider`.
  `registry.py` finds them by id. To add a source, implement the class and register it in `main.py`.
- `backend/app/services/market.py`: every figure derived from bars (changes, returns, averages).
- `backend/app/services/csv_parser.py`: CSV text to validated bars. `providers/csv_import.py` stores them.
- `backend/app/api/`: thin routes. `schemas.py` is the API contract; `frontend/lib/types.ts` mirrors it.
- `frontend/components/views/`: one component per page. `components/`: shared parts. `lib/`: logic
  without React, tested in `tests/`.
- `frontend/app/globals.css`: design tokens. `price-chart.tsx` repeats some, because canvas cannot
  read CSS.

## Rules

- Never invent market prices. Every series carries a `Provenance` (source, quality, adjustment, date),
  and the UI shows it. Demo assets are fictional and labelled synthetic.
- Never average synthetic and real prices together. The overview covers one source at a time.
- Asset ids are `source:SYMBOL`, for example `csv:AAPL`, so sources never collide.
- List views call `get_bars(allow_fetch=False)` and must not spend an API quota.
- Both servers listen on 127.0.0.1 only, because the app has no login.
- API keys stay in `backend/.env`. Alpha Vantage puts the key in the URL: never log URLs, httpx
  exceptions or its message texts.
- Errors for users are `AppError` subclasses. Anything else becomes a generic 500.
- Unfinished sections stay in `PLANNED_SECTIONS` (`lib/navigation.ts`) and are not links.
- Green and red mean direction only, always with a sign or shape. Amber means synthetic or outdated.
- Keep `ROADMAP.md` current. Do not start the next phase without being asked.

## Decisions

- Daily bars only. Quotes are the latest close, not intraday prices.
- Alpha Vantage prices are unadjusted on the free plan. Backtesting (Phase 3) must adjust for splits
  and dividends first.
- Tables are created at startup. Add Alembic with the first schema change or the move to PostgreSQL.
- `next start` fixes `BACKEND_URL` at build time; `next dev` reads it at startup.
- ESLint stays on version 9 until the plugins of `eslint-config-next` support 10.

## Commands

Run in `backend/` with its virtual environment, and in `frontend/`.

```
uvicorn app.main:app --reload      npm run dev
pytest                             npm test
ruff check . && ruff format .      npm run lint && npm run typecheck && npm run build
```
