"use client";

import { Trash2 } from "lucide-react";
import Link from "next/link";
import { type FormEvent, useRef, useState } from "react";

import { ErrorNotice, Panel } from "@/components/ui";
import { api, assetHref } from "@/lib/api";
import { ASSET_CLASS_LABELS, formatDate, formatDateTime } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import type { CsvDataset, ImportResult } from "@/lib/types";

/** Suggest a symbol from a file name such as "aapl_daily.csv". */
function symbolFromFilename(filename: string): string {
  const stem = filename.replace(/\.[^.]*$/, "").split(/[_\s]/)[0] ?? "";
  return stem.toUpperCase().replace(/[^A-Z0-9^.=-]/g, "").slice(0, 20);
}

export function CsvPanel() {
  const form = useRef<HTMLFormElement>(null);
  const [symbol, setSymbol] = useState("");
  const [result, setResult] = useState<ImportResult | null>(null);
  const upload = useAction();
  const mustReplace = upload.error?.code === "conflict";

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const body = new FormData(event.currentTarget);
    body.set("symbol", symbol.trim());
    if (mustReplace) body.set("replace", "true");
    setResult(null);
    const imported = await upload.run(() =>
      api<ImportResult>("/api/imports/csv", { method: "POST", body }),
    );
    if (!imported) return;
    setResult(imported);
    setSymbol("");
    form.current?.reset();
  }

  return (
    <Panel title="Import historical prices from CSV">
      <form ref={form} onSubmit={submit} onChange={upload.clearError} className="grid gap-4 p-4 sm:grid-cols-2">
        <label className="space-y-1.5 sm:col-span-2">
          <span className="text-ink-2 text-xs">CSV file with daily prices, up to 5 MB</span>
          <input
            type="file"
            name="file"
            accept=".csv,text/csv"
            required
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file && !symbol) setSymbol(symbolFromFilename(file.name));
            }}
            className="field file:bg-raised file:text-ink h-auto p-1.5 file:mr-3 file:h-7 file:rounded file:border-0 file:px-3 file:text-xs"
          />
        </label>
        <label className="space-y-1.5">
          <span className="text-ink-2 text-xs">Symbol</span>
          <input
            name="symbol"
            required
            maxLength={20}
            pattern="[A-Z0-9^][A-Z0-9^.=\-]*"
            title="Letters, digits and ^ . = -"
            value={symbol}
            onChange={(event) => setSymbol(event.target.value.toUpperCase())}
            className="field"
          />
        </label>
        <label className="space-y-1.5">
          <span className="text-ink-2 text-xs">Name</span>
          <input name="name" required maxLength={120} className="field" />
        </label>
        <label className="space-y-1.5">
          <span className="text-ink-2 text-xs">Asset class</span>
          <select name="asset_class" className="field">
            {Object.entries(ASSET_CLASS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1.5">
          <span className="text-ink-2 text-xs">Currency</span>
          <input
            name="currency"
            required
            defaultValue="USD"
            pattern="[A-Z]{3}"
            maxLength={3}
            title="Three capital letters, such as USD"
            className="field"
          />
        </label>
        <div className="flex flex-wrap items-center gap-4 sm:col-span-2">
          <button type="submit" disabled={upload.pending} className="button">
            {upload.pending ? "Importing…" : mustReplace ? "Replace existing data" : "Import"}
          </button>
          <a href="/synthetic-sample.csv" download className="text-ink-2 hover:text-ink text-xs underline">
            Download a sample file
          </a>
        </div>
      </form>

      {upload.error && <ErrorNotice error={upload.error} />}
      {result && (
        <p role="status" className="border-line border-t px-4 py-3">
          Imported {result.rows.toLocaleString("en-US")} days, {formatDate(result.first_date)} to{" "}
          {formatDate(result.last_date)}
          {result.skipped_rows > 0 && `, and skipped ${result.skipped_rows} without prices`}.{" "}
          <Link href={assetHref(result.asset_id)} className="underline">
            Open the asset
          </Link>
        </p>
      )}
      <p className="text-ink-3 border-line border-t px-4 py-3 text-xs leading-relaxed">
        Needs the columns Date, Open, High, Low and Close. Volume and Adj Close are optional. Dates
        are YYYY-MM-DD or DD.MM.YYYY. With a complete Adj Close column, all prices are adjusted for
        splits and dividends.
      </p>
      <ImportedFiles />
    </Panel>
  );
}

function ImportedFiles() {
  const { data } = useApi<CsvDataset[]>("/api/imports/csv");
  const remove = useAction();
  const [confirming, setConfirming] = useState<string | null>(null);
  if (!data?.length) return null;
  return (
    <>
      <ul className="border-line divide-line/70 divide-y border-t">
        {data.map((dataset) => (
          <li key={dataset.symbol} className="flex items-center justify-between gap-3 px-4 py-2">
            <div className="min-w-0">
              <Link href={assetHref(`csv:${dataset.symbol}`)} className="font-medium hover:underline">
                {dataset.symbol}
              </Link>
              <p className="text-ink-3 truncate text-xs">
                {dataset.filename}, imported {formatDateTime(dataset.imported_at)}
              </p>
            </div>
            {confirming === dataset.symbol ? (
              <div className="flex gap-2">
                <button type="button" onClick={() => setConfirming(null)} className="button-quiet">
                  Keep
                </button>
                <button
                  type="button"
                  disabled={remove.pending}
                  onClick={async () => {
                    await remove.run(() =>
                      api<void>(`/api/imports/csv/${encodeURIComponent(dataset.symbol)}`, {
                        method: "DELETE",
                      }),
                    );
                    setConfirming(null);
                  }}
                  className="button-quiet text-down"
                >
                  Delete data
                </button>
              </div>
            ) : (
              <button
                type="button"
                aria-label={`Delete ${dataset.symbol}`}
                onClick={() => setConfirming(dataset.symbol)}
                className="text-ink-3 hover:text-ink grid size-8 place-items-center"
              >
                <Trash2 size={15} />
              </button>
            )}
          </li>
        ))}
      </ul>
      {remove.error && <ErrorNotice error={remove.error} />}
    </>
  );
}
