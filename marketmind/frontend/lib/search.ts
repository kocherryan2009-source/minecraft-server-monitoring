import type { AssetSummary } from "@/lib/types";

const LIMIT = 8;

/** Symbol matches first, then name matches. */
export function searchAssets(assets: AssetSummary[], query: string): AssetSummary[] {
  const text = query.trim().toLowerCase();
  if (!text) return [];
  const rank = (asset: AssetSummary) => {
    const symbol = asset.symbol.toLowerCase();
    if (symbol === text) return 0;
    if (symbol.startsWith(text)) return 1;
    if (asset.name.toLowerCase().includes(text) || symbol.includes(text)) return 2;
    return 3;
  };
  return assets
    .map((asset) => ({ asset, rank: rank(asset) }))
    .filter((match) => match.rank < 3)
    .sort((a, b) => a.rank - b.rank)
    .slice(0, LIMIT)
    .map((match) => match.asset);
}
