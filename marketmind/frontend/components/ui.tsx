import type { ReactNode } from "react";

import type { ApiError } from "@/lib/api";
import { direction, formatPercent } from "@/lib/format";

export function Panel({
  title,
  aside,
  children,
  className = "",
}: {
  title?: string;
  aside?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={`border-line bg-surface min-w-0 rounded-lg border ${className}`}>
      {title && (
        <header className="border-line flex min-h-11 items-center justify-between gap-3 border-b px-4 py-2">
          <h2 className="text-sm font-semibold">{title}</h2>
          {aside}
        </header>
      )}
      {children}
    </section>
  );
}

const DIRECTION_TEXT = { up: "text-up", down: "text-down", flat: "text-ink-2" };

export function directionClass(value: number | null, digits = 2): string {
  return DIRECTION_TEXT[direction(value, digits)];
}

export function Percent({ value, className = "" }: { value: number | null; className?: string }) {
  return <span className={`${directionClass(value)} ${className}`}>{formatPercent(value)}</span>;
}

export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: readonly { value: T; label: ReactNode; title?: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div role="group" aria-label={label} className="bg-canvas border-line flex rounded-md border p-0.5">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          title={option.title}
          aria-label={option.title}
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
          className={`flex h-7 min-w-8 items-center justify-center rounded px-2.5 text-xs font-medium whitespace-nowrap transition-colors ${
            option.value === value ? "bg-raised text-ink" : "text-ink-3 hover:text-ink"
          }`}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

export function ErrorNotice({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  return (
    <div role="alert" className="border-down/40 bg-down/5 m-4 rounded-md border p-3">
      <p>{error.message}</p>
      {error.details.length > 0 && (
        <ul className="text-ink-2 mt-2 space-y-0.5 text-xs">
          {error.details.map((detail) => (
            <li key={detail}>{detail}</li>
          ))}
        </ul>
      )}
      {onRetry && (
        <button type="button" onClick={onRetry} className="button-quiet mt-3">
          Try again
        </button>
      )}
    </div>
  );
}

export function Loading({ className = "h-40" }: { className?: string }) {
  return (
    <div role="status" className={`text-ink-3 grid place-items-center text-xs ${className}`}>
      Loading…
    </div>
  );
}

export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="text-ink-2 max-w-md px-4 py-6 leading-relaxed">{children}</div>;
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="mb-4 flex min-h-9 flex-wrap items-center justify-between gap-x-6 gap-y-3">
      <h1 className="text-lg font-semibold">{title}</h1>
      {children}
    </div>
  );
}
