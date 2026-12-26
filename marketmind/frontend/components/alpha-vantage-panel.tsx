"use client";

import { Plus, X } from "lucide-react";
import Link from "next/link";
import { type FormEvent, useState } from "react";

import { EmptyState, ErrorNotice, Panel } from "@/components/ui";
import { api, assetHref, postJson } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";
import type { Instrument } from "@/lib/types";

export function AlphaVantagePanel({ configured }: { configured: boolean }) {
  return (
    <Panel title="Alpha Vantage">
      {configured ? (
        <SymbolSearch />
      ) : (
        <EmptyState>
          <p>
            Optional. With a free key you can load real end-of-day prices for stocks and ETFs.
          </p>
          <ol className="mt-3 list-decimal space-y-1.5 pl-4">
            <li>
              Request a key at{" "}
              <a
                href="https://www.alphavantage.co/support/#api-key"
                target="_blank"
                rel="noreferrer"
                className="text-ink underline"
              >
                alphavantage.co
              </a>
              .
            </li>
            <li>
              Set <code className="text-ink">ALPHA_VANTAGE_API_KEY</code> in{" "}
              <code className="text-ink">backend/.env</code>.
            </li>
            <li>Restart the backend.</li>
          </ol>
        </EmptyState>
      )}
      <TrackedAssets />
    </Panel>
  );
}

function SymbolSearch() {
  const [results, setResults] = useState<Instrument[] | null>(null);
  const search = useAction();
  const add = useAction();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const query = String(new FormData(event.currentTarget).get("query")).trim();
    if (!query) return;
    const found = await search.run(() =>
      api<Instrument[]>(`/api/alpha-vantage/search?q=${encodeURIComponent(query)}`),
    );
    setResults(found ?? null);
  }

  return (
    <>
      <form onSubmit={submit} className="p-4">
        <label htmlFor="av-query" className="text-ink-2 mb-1.5 block text-xs">
          Company or symbol. A new search and each added asset use one request.
        </label>
        <div className="flex gap-2">
          <input id="av-query" name="query" required maxLength={50} className="field" />
          <button type="submit" disabled={search.pending} className="button">
            {search.pending ? "Searching…" : "Search"}
          </button>
        </div>
      </form>
      {search.error && <ErrorNotice error={search.error} />}
      {add.error && <ErrorNotice error={add.error} />}
      {results?.length === 0 && <EmptyState>No stock or ETF matches this search.</EmptyState>}
      {results && results.length > 0 && (
        <ul className="border-line divide-line/70 divide-y border-t">
          {results.map((instrument) => (
            <li key={instrument.symbol} className="flex items-center justify-between gap-3 px-4 py-2">
              <p className="min-w-0 truncate">
                <span className="font-medium">{instrument.symbol}</span>{" "}
                <span className="text-ink-2 text-xs">
                  {instrument.name}, {instrument.currency}
                </span>
              </p>
              <button
                type="button"
                disabled={add.pending}
                onClick={() => add.run(() => postJson("/api/alpha-vantage/assets", instrument))}
                className="button-quiet"
              >
                <Plus size={13} /> Add
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function TrackedAssets() {
  const { data } = useApi<Instrument[]>("/api/alpha-vantage/assets");
  const remove = useAction();
  if (!data?.length) return null;
  return (
    <div className="border-line border-t p-4">
      <h3 className="text-ink-2 mb-2 text-xs">Your Alpha Vantage assets</h3>
      <ul className="flex flex-wrap gap-2">
        {data.map(({ symbol }) => (
          <li key={symbol} className="border-line-strong flex items-center rounded-md border pl-3">
            <Link href={assetHref(`alphavantage:${symbol}`)} className="font-medium hover:underline">
              {symbol}
            </Link>
            <button
              type="button"
              aria-label={`Remove ${symbol}`}
              disabled={remove.pending}
              onClick={() =>
                remove.run(() =>
                  api<void>(`/api/alpha-vantage/assets/${encodeURIComponent(symbol)}`, {
                    method: "DELETE",
                  }),
                )
              }
              className="text-ink-3 hover:text-ink grid size-8 place-items-center"
            >
              <X size={13} />
            </button>
          </li>
        ))}
      </ul>
      {remove.error && <ErrorNotice error={remove.error} />}
    </div>
  );
}
