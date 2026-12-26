import { formatDate, QUALITY_LABELS } from "@/lib/format";
import type { DataQuality, Provenance } from "@/lib/types";

/** States what kind of data is shown. Amber means synthetic or outdated. */
export function QualityBadge({ quality, stale = false }: { quality: DataQuality; stale?: boolean }) {
  const caution = quality === "synthetic" || stale;
  return (
    <span
      className={`text-2xs inline-flex h-5 items-center rounded border px-1.5 font-medium whitespace-nowrap ${
        caution ? "border-caution/40 text-caution" : "border-line-strong text-ink-2"
      }`}
    >
      {QUALITY_LABELS[quality]}
      {stale && ", outdated"}
    </span>
  );
}

export function DataStamp({ provenance }: { provenance: Provenance }) {
  return (
    <span className="text-ink-3 inline-flex flex-wrap items-center gap-x-2 gap-y-1 text-xs">
      <QualityBadge quality={provenance.quality} stale={provenance.is_stale} />
      <span>
        {provenance.source_label}, close of {formatDate(provenance.as_of)}
      </span>
    </span>
  );
}
