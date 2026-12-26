import { Panel, Percent, Segmented } from "@/components/ui";
import { ASSET_CLASS_LABELS } from "@/lib/format";
import type { MarketOverview } from "@/lib/types";

export function BreadthPanel({ overview }: { overview: MarketOverview }) {
  const { advancers, decliners, unchanged, outdated } = overview;
  return (
    <Panel title="Market breadth, 1 day">
      <div className="p-4">
        <div className="flex h-2 gap-0.5" aria-hidden>
          {advancers > 0 && <div className="bg-up-fill rounded-xs" style={{ flex: advancers }} />}
          {unchanged > 0 && <div className="bg-line-strong rounded-xs" style={{ flex: unchanged }} />}
          {decliners > 0 && <div className="bg-down-fill rounded-xs" style={{ flex: decliners }} />}
        </div>
        <p className="mt-2.5 flex justify-between gap-3">
          <span>{advancers} rising</span>
          {unchanged > 0 && <span className="text-ink-2">{unchanged} unchanged</span>}
          <span>{decliners} falling</span>
        </p>
        {outdated > 0 && (
          <p className="text-ink-3 mt-2 text-xs">
            {outdated} {outdated === 1 ? "asset is" : "assets are"} left out because the latest
            price is more than a week older than the newest one.
          </p>
        )}
      </div>
    </Panel>
  );
}

export type Period = "1D" | "1M";

export function ClassPanel({
  overview,
  period,
  onPeriodChange,
}: {
  overview: MarketOverview;
  period: Period;
  onPeriodChange: (period: Period) => void;
}) {
  const rows = overview.classes.map((row) => ({
    ...row,
    value: period === "1D" ? row.change_pct : row.change_1m_pct,
  }));
  const scale = Math.max(...rows.map((row) => Math.abs(row.value ?? 0)), 0.01);
  return (
    <Panel
      title="Asset classes"
      aside={
        <Segmented
          label="Period"
          options={[
            { value: "1D", label: "1D" },
            { value: "1M", label: "1M" },
          ]}
          value={period}
          onChange={onPeriodChange}
        />
      }
    >
      <ul className="space-y-3 p-4">
        {rows.map(({ asset_class, count, value }) => (
          <li key={asset_class} className="grid grid-cols-[6.5rem_1fr_4rem] items-center gap-2">
            <span>
              {ASSET_CLASS_LABELS[asset_class]} <span className="text-ink-3 text-xs">{count}</span>
            </span>
            <span className="relative h-2" aria-hidden>
              <span className="bg-line-strong absolute -inset-y-1 left-1/2 w-px" />
              {value !== null && (
                <span
                  className={`absolute inset-y-0 ${value < 0 ? "bg-down-fill rounded-l-xs" : "bg-up-fill rounded-r-xs"}`}
                  style={{
                    [value < 0 ? "right" : "left"]: "50%",
                    width: `${(Math.abs(value) / scale) * 50}%`,
                  }}
                />
              )}
            </span>
            <Percent value={value} className="text-right" />
          </li>
        ))}
      </ul>
      <p className="text-ink-3 px-4 pb-4 text-xs">
        Average change of the assets in each class, equally weighted.
      </p>
    </Panel>
  );
}
