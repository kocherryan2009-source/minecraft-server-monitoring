"use client";

import Link from "next/link";
import type { ReactNode } from "react";

import { ChartPanel } from "@/components/chart-panel";
import { DataStamp } from "@/components/quality-badge";
import { Quote } from "@/components/quote";
import { ErrorNotice, Loading, Panel, Percent } from "@/components/ui";
import { WatchButton } from "@/components/watch-button";
import { assetApiPath } from "@/lib/api";
import {
  ADJUSTMENT_LABELS,
  ASSET_CLASS_LABELS,
  formatDate,
  formatDateTime,
  formatPrice,
  formatVolume,
  QUALITY_LABELS,
} from "@/lib/format";
import { useApi } from "@/lib/hooks";
import type { AssetDetail, BarsResponse } from "@/lib/types";

const RECENT_SESSIONS = 10;

export function AssetView({ id }: { id: string }) {
  const { data, error, mutate } = useApi<AssetDetail>(assetApiPath(id));
  const asset = data?.id === id ? data : undefined;

  if (error) {
    return (
      <>
        <ErrorNotice error={error} onRetry={error.status === 404 ? undefined : () => mutate()} />
        <Link href="/markets" className="button-quiet ml-4">
          Back to markets
        </Link>
      </>
    );
  }
  if (!asset) return <Loading className="h-[60vh]" />;

  const price = (value: number) => formatPrice(value, asset.asset_class);
  const { provenance } = asset;
  return (
    <>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-lg font-semibold">
            {asset.symbol} <span className="text-ink-2 font-normal">{asset.name}</span>
          </h1>
          <div className="mt-1">
            <Quote asset={asset} large />
          </div>
        </div>
        <WatchButton asset={asset} labelled />
      </div>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0 space-y-4">
          <ChartPanel
            assetId={asset.id}
            assetClass={asset.asset_class}
            height={460}
            header={<DataStamp provenance={provenance} />}
          />
          <RecentSessions asset={asset} />
        </div>

        <div className="grid content-start gap-4 md:grid-cols-2 xl:grid-cols-1">
          <Panel title="Performance">
            <dl className="grid grid-cols-3 gap-y-4 p-4">
              {asset.performance.map(({ label, change_pct }) => (
                <div key={label}>
                  <dt className="text-ink-3 text-xs">{label}</dt>
                  <dd className="mt-0.5">
                    <Percent value={change_pct} />
                  </dd>
                </div>
              ))}
            </dl>
          </Panel>

          <Panel title="Key figures">
            <div className="px-4 pt-4">
              <YearRange asset={asset} />
            </div>
            <Facts>
              <Fact label="Open">{price(asset.open)}</Fact>
              <Fact label="High">{price(asset.high)}</Fact>
              <Fact label="Low">{price(asset.low)}</Fact>
              <Fact label="Previous close">{price(asset.previous_close)}</Fact>
              <Fact label="Volume">{formatVolume(asset.volume)}</Fact>
              <Fact label="Average volume, 30 sessions">
                {formatVolume(asset.average_volume_30d)}
              </Fact>
            </Facts>
          </Panel>

          <Panel title="About this data">
            <Facts>
              <Fact label="Source">{provenance.source_label}</Fact>
              <Fact label="Type">{QUALITY_LABELS[provenance.quality]}, daily</Fact>
              <Fact label="Asset class">{ASSET_CLASS_LABELS[asset.asset_class]}</Fact>
              <Fact label="Latest price">{formatDate(provenance.as_of)}</Fact>
              <Fact label="History">
                {asset.bar_count.toLocaleString("en-US")} sessions since {formatDate(asset.first_date)}
              </Fact>
              {provenance.retrieved_at && (
                <Fact label="Retrieved">{formatDateTime(provenance.retrieved_at)}</Fact>
              )}
              <Fact label="Adjustment">{ADJUSTMENT_LABELS[provenance.adjustment]}</Fact>
            </Facts>
            <div className="text-ink-2 border-line space-y-2 border-t px-4 py-3 text-xs leading-relaxed">
              {provenance.notes.map((note) => (
                <p key={note}>{note}</p>
              ))}
            </div>
          </Panel>
        </div>
      </div>
    </>
  );
}

/** Where the last close sits between the lowest and highest price of the past year. */
function YearRange({ asset }: { asset: AssetDetail }) {
  const { low_52w: low, high_52w: high, last } = asset;
  const position = high > low ? ((last - low) / (high - low)) * 100 : 50;
  return (
    <div>
      <p className="text-ink-3 text-xs">52-week range</p>
      <div className="bg-line-strong relative mt-3 h-0.5 rounded" aria-hidden>
        <span
          className="bg-ink ring-surface absolute -top-1 size-2.5 -translate-x-1/2 rounded-full ring-2"
          style={{ left: `${position}%` }}
        />
      </div>
      <p className="mt-2.5 flex justify-between">
        <span>
          <span className="sr-only">Low </span>
          {formatPrice(low, asset.asset_class)}
        </span>
        <span>
          <span className="sr-only">High </span>
          {formatPrice(high, asset.asset_class)}
        </span>
      </p>
    </div>
  );
}

function RecentSessions({ asset }: { asset: AssetDetail }) {
  const { data } = useApi<BarsResponse>(`${assetApiPath(asset.id)}/bars?range=1M`);
  if (data?.asset_id !== asset.id) return null;
  const sessions = data.bars
    .map((bar, i) => {
      const previous = data.bars[i - 1];
      return { ...bar, change: previous ? (bar.close / previous.close - 1) * 100 : null };
    })
    .slice(-RECENT_SESSIONS)
    .reverse();
  return (
    <Panel title="Recent sessions">
      <div className="overflow-x-auto">
        <table className="w-full text-right">
          <thead>
            <tr className="border-line text-ink-3 border-b text-xs">
              {["Date", "Open", "High", "Low", "Close", "Change", "Volume"].map((label) => (
                <th key={label} scope="col" className="px-4 py-2 font-medium first:text-left">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sessions.map((bar) => (
              <tr key={bar.date} className="border-line/70 border-b last:border-0">
                <td className="px-4 py-1.5 text-left whitespace-nowrap">{formatDate(bar.date)}</td>
                {[bar.open, bar.high, bar.low].map((value, i) => (
                  <td key={i} className="text-ink-2 px-4">
                    {formatPrice(value, asset.asset_class)}
                  </td>
                ))}
                <td className="px-4">{formatPrice(bar.close, asset.asset_class)}</td>
                <td className="px-4">
                  <Percent value={bar.change} />
                </td>
                <td className="text-ink-2 px-4">{formatVolume(bar.volume)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Panel>
  );
}

function Facts({ children }: { children: ReactNode }) {
  return <dl className="space-y-2 p-4">{children}</dl>;
}

function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="text-ink-3">{label}</dt>
      <dd className="text-right">{children}</dd>
    </div>
  );
}
