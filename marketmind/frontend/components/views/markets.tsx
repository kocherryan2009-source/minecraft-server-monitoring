"use client";

import { useState } from "react";

import { AssetTable } from "@/components/asset-table";
import { EmptyState, ErrorNotice, Loading, PageHeader, Panel } from "@/components/ui";
import { ASSET_CLASS_LABELS } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import type { AssetClass, AssetSummary } from "@/lib/types";

const CLASSES = Object.keys(ASSET_CLASS_LABELS) as AssetClass[];

export function MarketsView() {
  const [assetClass, setAssetClass] = useState<AssetClass | "all">("all");
  const [source, setSource] = useState("all");
  const { data, error, mutate } = useApi<AssetSummary[]>("/api/assets");

  if (error) return <ErrorNotice error={error} onRetry={() => mutate()} />;
  if (!data) return <Loading className="h-[60vh]" />;

  const sources = [
    ...new Map(data.map((a) => [a.provenance.source, a.provenance.source_label])).entries(),
  ];
  const visible = data.filter(
    (asset) =>
      (assetClass === "all" || asset.asset_class === assetClass) &&
      (source === "all" || asset.provenance.source === source),
  );

  return (
    <>
      <PageHeader title="Markets">
        <div className="flex gap-2">
          <select
            aria-label="Asset class"
            value={assetClass}
            onChange={(event) => setAssetClass(event.target.value as AssetClass | "all")}
            className="field w-auto"
          >
            <option value="all">All asset classes</option>
            {CLASSES.map((value) => (
              <option key={value} value={value}>
                {ASSET_CLASS_LABELS[value]}
              </option>
            ))}
          </select>
          <select
            aria-label="Data source"
            value={source}
            onChange={(event) => setSource(event.target.value)}
            className="field w-auto"
          >
            <option value="all">All sources</option>
            {sources.map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </div>
      </PageHeader>
      <Panel>
        {visible.length > 0 ? (
          <AssetTable assets={visible} showSource />
        ) : (
          <EmptyState>No asset matches these filters.</EmptyState>
        )}
      </Panel>
    </>
  );
}
