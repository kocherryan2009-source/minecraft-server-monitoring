"use client";

import { ArrowDown, ArrowUp } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";

import { QualityBadge } from "@/components/quality-badge";
import { Sparkline } from "@/components/sparkline";
import { Percent } from "@/components/ui";
import { WatchButton } from "@/components/watch-button";
import { assetHref } from "@/lib/api";
import { ASSET_CLASS_LABELS, formatDate, formatPrice, formatVolume } from "@/lib/format";
import { sortAssets, type SortKey } from "@/lib/sort";
import type { AssetSummary } from "@/lib/types";

const COLUMNS: { key: SortKey; label: string; className: string }[] = [
  { key: "symbol", label: "Asset", className: "text-left" },
  { key: "asset_class", label: "Class", className: "hidden text-left lg:table-cell" },
  { key: "last", label: "Last close", className: "text-right" },
  { key: "change_pct", label: "1 day", className: "text-right" },
  { key: "change_1m_pct", label: "1 month", className: "hidden text-right sm:table-cell" },
  { key: "volume", label: "Volume", className: "hidden text-right md:table-cell" },
];

export function AssetTable({ assets, showSource = false }: { assets: AssetSummary[]; showSource?: boolean }) {
  // Without a chosen column the order of the backend is kept.
  const [sort, setSort] = useState<{ key: SortKey; descending: boolean } | null>(null);
  const rows = useMemo(
    () => (sort ? sortAssets(assets, sort.key, sort.descending) : assets),
    [assets, sort],
  );

  function toggle(key: SortKey) {
    setSort((current) =>
      current?.key === key
        ? { key, descending: !current.descending }
        : { key, descending: key !== "symbol" && key !== "asset_class" },
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse">
        <thead>
          <tr className="border-line text-ink-3 border-b text-xs">
            <th className="w-10">
              <span className="sr-only">Watchlist</span>
            </th>
            {COLUMNS.map((column) => (
              <th
                key={column.key}
                scope="col"
                aria-sort={
                  sort?.key !== column.key ? undefined : sort.descending ? "descending" : "ascending"
                }
                className={`px-3 py-2 font-medium ${column.className}`}
              >
                <button
                  type="button"
                  onClick={() => toggle(column.key)}
                  className="hover:text-ink inline-flex items-center gap-1 whitespace-nowrap"
                >
                  {column.label}
                  {sort?.key === column.key &&
                    (sort.descending ? <ArrowDown size={12} /> : <ArrowUp size={12} />)}
                </button>
              </th>
            ))}
            <th scope="col" className="hidden px-3 py-2 text-right font-medium xl:table-cell">
              30 closes
            </th>
            {showSource && (
              <th scope="col" className="hidden px-3 py-2 text-left font-medium md:table-cell">
                Data
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((asset) => (
            <tr
              key={asset.id}
              className="border-line/70 hover:bg-raised/60 relative border-b transition-colors last:border-0"
            >
              <td className="pl-2">
                <WatchButton asset={asset} />
              </td>
              <td className="max-w-0 min-w-32 px-3 py-2 sm:w-1/3">
                {/* The link covers the whole row. */}
                <Link href={assetHref(asset.id)} className="font-medium after:absolute after:inset-0">
                  {asset.symbol}
                </Link>
                {showSource && (
                  <span className="ml-2 md:hidden">
                    <QualityBadge
                      quality={asset.provenance.quality}
                      stale={asset.provenance.is_stale}
                    />
                  </span>
                )}
                <div className="text-ink-3 truncate text-xs">{asset.name}</div>
              </td>
              <td className="text-ink-2 hidden px-3 lg:table-cell">
                {ASSET_CLASS_LABELS[asset.asset_class]}
              </td>
              <td className="px-3 text-right whitespace-nowrap">
                {formatPrice(asset.last, asset.asset_class)}
                <span className="text-ink-3 ml-1.5 text-xs">{asset.currency}</span>
              </td>
              <td className="px-3 text-right">
                <Percent value={asset.change_pct} />
              </td>
              <td className="hidden px-3 text-right sm:table-cell">
                <Percent value={asset.change_1m_pct} />
              </td>
              <td className="text-ink-2 hidden px-3 text-right md:table-cell">
                {formatVolume(asset.volume)}
              </td>
              <td className="hidden px-3 text-right xl:table-cell">
                <Sparkline values={asset.sparkline} />
              </td>
              {showSource && (
                <td className="hidden px-3 whitespace-nowrap md:table-cell">
                  <QualityBadge
                    quality={asset.provenance.quality}
                    stale={asset.provenance.is_stale}
                  />
                  <span className="text-ink-3 ml-2 text-xs">
                    {formatDate(asset.provenance.as_of)}
                  </span>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
