"use client";

import { Star } from "lucide-react";

import { setWatched, useAction } from "@/lib/hooks";
import type { AssetSummary } from "@/lib/types";

export function WatchButton({ asset, labelled = false }: { asset: AssetSummary; labelled?: boolean }) {
  const { run, pending, error } = useAction();
  const watched = asset.in_watchlist;
  const label = watched ? "Remove from watchlist" : "Add to watchlist";

  return (
    <button
      type="button"
      aria-label={`${label}: ${asset.symbol}`}
      title={error?.message ?? label}
      disabled={pending}
      onClick={() => run(() => setWatched(asset.id, !watched))}
      className={
        labelled
          ? "button-quiet"
          : "text-ink-3 hover:text-ink relative z-10 grid size-8 place-items-center rounded"
      }
    >
      <Star size={15} className={watched ? "fill-ink text-ink" : error ? "text-down" : ""} />
      {labelled && (error ? "Could not save. Try again" : watched ? "Watching" : "Watch")}
    </button>
  );
}
