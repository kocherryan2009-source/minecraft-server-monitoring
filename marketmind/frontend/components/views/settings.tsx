"use client";

import { AlphaVantagePanel } from "@/components/alpha-vantage-panel";
import { CsvPanel } from "@/components/csv-panel";
import { QualityBadge } from "@/components/quality-badge";
import { ErrorNotice, Loading, PageHeader, Panel } from "@/components/ui";
import { useApi } from "@/lib/hooks";
import type { SystemStatus } from "@/lib/types";

export function SettingsView() {
  const { data, error, mutate } = useApi<SystemStatus>("/api/system/status");
  if (error) return <ErrorNotice error={error} onRetry={() => mutate()} />;
  if (!data) return <Loading className="h-[60vh]" />;

  const alphaVantage = data.providers.find((provider) => provider.id === "alphavantage");
  return (
    <>
      <PageHeader title="Settings">
        <p className="text-ink-3 text-xs">
          Version {data.version}, {data.database} database
        </p>
      </PageHeader>
      <div className="grid items-start gap-4 xl:grid-cols-2">
        <Panel title="Data sources" className="xl:col-span-2">
          <ul className="divide-line divide-y md:grid md:grid-cols-3 md:divide-x md:divide-y-0">
            {data.providers.map((provider) => (
              <li key={provider.id} className="p-4">
                <p className="flex items-center gap-2 font-medium">
                  {provider.label}
                  <QualityBadge quality={provider.quality} />
                </p>
                <p className="text-ink-2 mt-1.5 text-xs leading-relaxed">{provider.description}</p>
                <p className="mt-2 text-xs">
                  {provider.configured ? "Ready" : "Not set up"}
                  {provider.configured && provider.requests_limit !== null && (
                    <span className="text-ink-2">
                      , {provider.requests_used} of {provider.requests_limit} requests used today
                    </span>
                  )}
                </p>
              </li>
            ))}
          </ul>
        </Panel>
        <CsvPanel />
        {alphaVantage && <AlphaVantagePanel configured={alphaVantage.configured} />}
      </div>
    </>
  );
}
