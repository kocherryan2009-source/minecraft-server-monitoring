import { directionClass } from "@/components/ui";
import { formatChange, formatPercent, formatPrice, priceDigits } from "@/lib/format";
import type { AssetSummary } from "@/lib/types";

export function Quote({ asset, large = false }: { asset: AssetSummary; large?: boolean }) {
  const { last, change, change_pct, asset_class, currency } = asset;
  return (
    <p className="flex flex-wrap items-baseline gap-x-2.5">
      <span className={`font-semibold ${large ? "text-3xl tracking-tight" : "text-lg"}`}>
        {formatPrice(last, asset_class)}
      </span>
      <span className="text-ink-3 text-xs">{currency}</span>
      <span className={directionClass(change, priceDigits(last, asset_class))}>
        {formatChange(change, last, asset_class)} ({formatPercent(change_pct)})
      </span>
    </p>
  );
}
