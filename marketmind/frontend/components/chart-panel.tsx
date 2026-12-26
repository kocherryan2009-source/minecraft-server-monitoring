"use client";

import { ChartCandlestick, ChartLine } from "lucide-react";
import dynamic from "next/dynamic";
import { type ReactNode, useState } from "react";

import type { ChartStyle } from "@/components/price-chart";
import { ErrorNotice, Loading, Segmented } from "@/components/ui";
import { assetApiPath } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import type { AssetClass, BarsResponse, ChartRange } from "@/lib/types";

const PriceChart = dynamic(() => import("@/components/price-chart").then((m) => m.PriceChart), {
  ssr: false,
  loading: () => <Loading className="h-96" />,
});

const RANGES = (["1M", "3M", "6M", "1Y", "ALL"] as const).map((value) => ({
  value,
  label: value === "ALL" ? "All" : value,
}));

const STYLES = [
  { value: "candles", label: <ChartCandlestick size={15} />, title: "Candlesticks" },
  { value: "line", label: <ChartLine size={15} />, title: "Line" },
] as const;

export function ChartPanel({
  assetId,
  assetClass,
  header,
  footer,
  height = 400,
}: {
  assetId: string;
  assetClass: AssetClass;
  header: ReactNode;
  footer?: ReactNode;
  height?: number;
}) {
  const [range, setRange] = useState<ChartRange>("6M");
  const [style, setStyle] = useState<ChartStyle>("candles");
  const { data, error, mutate } = useApi<BarsResponse>(`${assetApiPath(assetId)}/bars?range=${range}`);
  // While another asset loads, SWR still returns the previous one. Do not show it as this asset.
  const bars = data?.asset_id === assetId ? data.bars : undefined;

  return (
    <section className="border-line bg-surface min-w-0 rounded-lg border">
      <div className="border-line flex flex-wrap items-center justify-between gap-3 border-b px-4 py-3">
        {header}
        <div className="flex gap-2">
          <Segmented label="Chart type" options={STYLES} value={style} onChange={setStyle} />
          <Segmented label="Time range" options={RANGES} value={range} onChange={setRange} />
        </div>
      </div>
      {error ? (
        <ErrorNotice error={error} onRetry={() => mutate()} />
      ) : bars ? (
        <PriceChart bars={bars} assetClass={assetClass} style={style} height={height} />
      ) : (
        <Loading className="h-96" />
      )}
      {footer && <div className="border-line border-t px-4 py-2.5">{footer}</div>}
    </section>
  );
}
