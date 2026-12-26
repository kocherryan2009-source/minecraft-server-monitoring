"use client";

import Link from "next/link";
import { useState } from "react";

import { AssetTable } from "@/components/asset-table";
import { ChartPanel } from "@/components/chart-panel";
import { BreadthPanel, ClassPanel, type Period } from "@/components/market-summary";
import { DataStamp } from "@/components/quality-badge";
import { Quote } from "@/components/quote";
import { EmptyState, ErrorNotice, Loading, PageHeader, Panel, Segmented } from "@/components/ui";
import { WatchlistPanel } from "@/components/watchlist-panel";
import { assetHref } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { largestMoves } from "@/lib/sort";
import type { AssetSummary, MarketOverview } from "@/lib/types";

export function OverviewView() {
  const [source, setSource] = useState<string | null>(null);
  const [selected, setSelected] = useState<AssetSummary | null>(null);
  const [period, setPeriod] = useState<Period>("1D");
  const { data, error, mutate } = useApi<MarketOverview>(
    `/api/markets/overview${source ? `?source=${source}` : ""}`,
  );

  if (error) return <ErrorNotice error={error} onRetry={() => mutate()} />;
  if (!data) return <Loading className="h-[60vh]" />;

  const asset = selected ?? data.assets[0];
  return (
    <>
      <PageHeader title="Overview">
        <Segmented
          label="Data source"
          options={data.sources.map((s) => ({ value: s.id, label: `${s.label} (${s.asset_count})` }))}
          value={source ?? data.source}
          onChange={(value) => {
            setSource(value);
            setSelected(null);
          }}
        />
      </PageHeader>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="min-w-0 space-y-4">
          {asset ? (
            <ChartPanel
              assetId={asset.id}
              assetClass={asset.asset_class}
              header={
                <div>
                  <p className="text-ink-2 text-xs">
                    <Link href={assetHref(asset.id)} className="text-ink font-semibold hover:underline">
                      {asset.symbol}
                    </Link>{" "}
                    {asset.name}
                  </p>
                  <Quote asset={asset} />
                </div>
              }
              footer={<DataStamp provenance={asset.provenance} />}
            />
          ) : (
            <Panel>
              <EmptyState>
                This source has no assets yet. Add some in{" "}
                <Link href="/settings" className="text-ink underline">
                  Settings
                </Link>
                .
              </EmptyState>
            </Panel>
          )}
          {data.assets.length > 0 && (
            <Panel
              title="Largest moves, 1 day"
              aside={
                <Link href="/markets" className="text-ink-2 hover:text-ink text-xs">
                  All markets
                </Link>
              }
            >
              <AssetTable assets={largestMoves(data.assets, 8)} />
            </Panel>
          )}
        </div>

        <div className="grid content-start gap-4 md:grid-cols-2 xl:grid-cols-1">
          <WatchlistPanel
            selectedId={asset?.id}
            onSelect={setSelected}
            className="md:row-span-2 xl:row-span-1"
          />
          {data.assets.length > 0 && (
            <>
              <BreadthPanel overview={data} />
              <ClassPanel overview={data} period={period} onPeriodChange={setPeriod} />
            </>
          )}
        </div>
      </div>
    </>
  );
}
