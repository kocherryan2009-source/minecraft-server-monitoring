import type { AssetSummary } from "@/lib/types";

export type SortKey = "symbol" | "asset_class" | "last" | "change_pct" | "change_1m_pct" | "volume";

/** Missing values always come last, whichever direction is chosen. */
export function sortAssets(
  assets: AssetSummary[],
  key: SortKey,
  descending: boolean,
): AssetSummary[] {
  const sign = descending ? -1 : 1;
  return [...assets].sort((a, b) => {
    const left = a[key];
    const right = b[key];
    if (left === null || right === null) return Number(left === null) - Number(right === null);
    if (typeof left === "string" || typeof right === "string") {
      return sign * String(left).localeCompare(String(right)) || a.symbol.localeCompare(b.symbol);
    }
    return sign * (left - right);
  });
}

export function largestMoves(assets: AssetSummary[], count: number): AssetSummary[] {
  return [...assets]
    .sort((a, b) => Math.abs(b.change_pct) - Math.abs(a.change_pct))
    .slice(0, count);
}
