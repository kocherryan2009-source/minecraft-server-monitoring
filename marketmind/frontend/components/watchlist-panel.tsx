"use client";

import Link from "next/link";

import { QualityBadge } from "@/components/quality-badge";
import { EmptyState, ErrorNotice, Loading, Panel, Percent } from "@/components/ui";
import { formatPrice } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import type { AssetSummary } from "@/lib/types";

export function WatchlistPanel({
  selectedId,
  onSelect,
  className,
}: {
  selectedId?: string;
  onSelect: (asset: AssetSummary) => void;
  className?: string;
}) {
  const { data, error, mutate } = useApi<AssetSummary[]>("/api/watchlist");
  return (
    <Panel
      title="Watchlist"
      className={className}
      aside={
        <Link href="/watchlist" className="text-ink-2 hover:text-ink text-xs">
          Open
        </Link>
      }
    >
      {error ? (
        <ErrorNotice error={error} onRetry={() => mutate()} />
      ) : !data ? (
        <Loading />
      ) : data.length === 0 ? (
        <EmptyState>Nothing here yet. Use the star next to an asset to follow it.</EmptyState>
      ) : (
        <ul className="max-h-[28rem] overflow-y-auto py-1">
          {data.map((asset) => (
            <li key={asset.id}>
              <button
                type="button"
                aria-pressed={asset.id === selectedId}
                title={`Show ${asset.symbol} in the chart`}
                onClick={() => onSelect(asset)}
                className={`hover:bg-raised/60 grid w-full grid-cols-[minmax(0,1fr)_auto] gap-x-3 px-4 py-2 text-left transition-colors ${
                  asset.id === selectedId ? "bg-raised" : ""
                }`}
              >
                <span className="flex items-center gap-2 font-medium">
                  {asset.symbol}
                  <QualityBadge
                    quality={asset.provenance.quality}
                    stale={asset.provenance.is_stale}
                  />
                </span>
                <span className="text-right">{formatPrice(asset.last, asset.asset_class)}</span>
                <span className="text-ink-3 truncate text-xs">{asset.name}</span>
                <Percent value={asset.change_pct} className="text-right text-xs" />
              </button>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
