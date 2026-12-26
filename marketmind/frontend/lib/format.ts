import type { AssetClass, DataQuality, PriceAdjustment } from "@/lib/types";

const LOCALE = "en-US";

export const ASSET_CLASS_LABELS: Record<AssetClass, string> = {
  stock: "Stocks",
  etf: "ETFs",
  crypto: "Crypto",
  commodity: "Commodities",
  forex: "Forex",
  index: "Indices",
};

export const QUALITY_LABELS: Record<DataQuality, string> = {
  synthetic: "Synthetic",
  historical: "Historical",
  delayed: "Delayed",
  live: "Live",
};

export const ADJUSTMENT_LABELS: Record<PriceAdjustment, string> = {
  not_applicable: "Not applicable",
  adjusted: "Splits and dividends adjusted",
  unadjusted: "Not adjusted for splits or dividends",
  unknown: "Unknown",
};

export function priceDigits(value: number, assetClass: AssetClass): number {
  const size = Math.abs(value);
  if (assetClass === "forex") return size < 20 ? 5 : 3;
  if (size < 1) return 4;
  if (size < 20 && (assetClass === "crypto" || assetClass === "commodity")) return 4;
  return 2;
}

export function formatPrice(value: number, assetClass: AssetClass): string {
  const digits = priceDigits(value, assetClass);
  return value.toLocaleString(LOCALE, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/** Absolute change, with as many digits as the price it belongs to. */
export function formatChange(change: number, price: number, assetClass: AssetClass): string {
  return signed(change, priceDigits(price, assetClass));
}

export function formatPercent(value: number | null): string {
  return value === null ? "–" : `${signed(value, 2)}%`;
}

export function formatVolume(value: number | null): string {
  if (value === null) return "–";
  return value.toLocaleString(LOCALE, { notation: "compact", maximumFractionDigits: 1 });
}

/** Format a plain date (YYYY-MM-DD) without shifting it into another time zone. */
export function formatDate(isoDate: string): string {
  return new Date(`${isoDate}T00:00:00Z`).toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

export function formatDateTime(isoDateTime: string): string {
  return new Date(isoDateTime).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
}

/** Direction of a value as displayed, so "0.00%" is never coloured. */
export function direction(value: number | null, digits = 2): "up" | "down" | "flat" {
  const rounded = Number((value ?? 0).toFixed(digits));
  return rounded > 0 ? "up" : rounded < 0 ? "down" : "flat";
}

function signed(value: number, digits: number): string {
  const text = Math.abs(value).toLocaleString(LOCALE, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
  const sign = { up: "+", down: "\u2212", flat: "" }[direction(value, digits)];
  return sign + text;
}
