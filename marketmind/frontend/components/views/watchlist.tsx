"use client";

import Link from "next/link";

import { AssetTable } from "@/components/asset-table";
import { EmptyState, ErrorNotice, Loading, PageHeader, Panel } from "@/components/ui";
import { useApi } from "@/lib/hooks";
import type { AssetSummary } from "@/lib/types";

export function WatchlistView() {
  const { data, error, mutate } = useApi<AssetSummary[]>("/api/watchlist");
  return (
    <>
      <PageHeader title="Watchlist" />
      <Panel>
        {error ? (
          <ErrorNotice error={error} onRetry={() => mutate()} />
        ) : !data ? (
          <Loading />
        ) : data.length > 0 ? (
          <AssetTable assets={data} showSource />
        ) : (
          <EmptyState>
            <p className="mb-4">
              Your watchlist is empty. Use the star next to an asset to follow it here and on the
              overview.
            </p>
            <Link href="/markets" className="button">
              Browse markets
            </Link>
          </EmptyState>
        )}
      </Panel>
    </>
  );
}
