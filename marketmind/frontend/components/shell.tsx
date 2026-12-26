"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { AssetSearch } from "@/components/asset-search";
import { isActive, NAV_ITEMS, PLANNED_SECTIONS } from "@/lib/navigation";

export function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="lg:grid lg:grid-cols-[13rem_minmax(0,1fr)]">
      <aside className="border-line sticky top-0 hidden h-dvh flex-col overflow-y-auto border-r px-3 py-4 lg:flex">
        <Link href="/" className="mb-6 flex items-center gap-2.5 px-2.5">
          <Mark />
          <span className="text-base font-semibold">MarketMind</span>
        </Link>
        <nav aria-label="Main" className="space-y-0.5">
          {NAV_ITEMS.map(({ label, href, icon: Icon }) => {
            const active = isActive(href, pathname);
            return (
              <Link
                key={href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={`flex h-9 items-center gap-3 rounded-md px-2.5 transition-colors ${
                  active ? "bg-raised text-ink font-medium" : "text-ink-2 hover:text-ink"
                }`}
              >
                <Icon size={16} />
                {label}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto px-2.5 pt-8">
          <p className="text-ink-2 text-xs font-medium">Not built yet</p>
          <ul className="text-ink-3 mt-2 space-y-1.5 text-xs">
            {PLANNED_SECTIONS.map((section) => (
              <li key={section.label} className="flex justify-between">
                <span>{section.label}</span>
                <span>Phase {section.phase}</span>
              </li>
            ))}
          </ul>
        </div>
      </aside>

      <div className="flex min-h-dvh min-w-0 flex-col pb-16 lg:pb-0">
        <header className="border-line bg-canvas/95 sticky top-0 z-20 flex h-14 items-center gap-4 border-b px-4 lg:px-6">
          <Link href="/" aria-label="MarketMind overview" className="lg:hidden">
            <Mark />
          </Link>
          <AssetSearch />
        </header>
        <main className="w-full max-w-[1600px] flex-1 px-4 py-5 lg:px-6">{children}</main>
        <footer className="text-ink-3 border-line border-t px-4 py-4 text-xs leading-relaxed lg:px-6">
          For information and education only. MarketMind does not give investment advice, and past
          prices do not predict future results. Check prices with your broker before you act.
        </footer>
      </div>

      <nav
        aria-label="Main"
        className="border-line bg-surface fixed inset-x-0 bottom-0 z-20 grid grid-cols-4 border-t lg:hidden"
      >
        {NAV_ITEMS.map(({ label, href, icon: Icon }) => {
          const active = isActive(href, pathname);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={`text-2xs flex h-14 flex-col items-center justify-center gap-1 ${active ? "text-ink" : "text-ink-3"}`}
            >
              <Icon size={18} />
              {label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

function Mark() {
  return (
    <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden>
      <path d="M4 3v16M11 6v13M18 3v16" className="stroke-ink-3" strokeWidth="1.5" />
      <rect x="2" y="6" width="4" height="10" rx="1" className="fill-ink" />
      <rect x="9" y="10" width="4" height="6" rx="1" className="fill-up-fill" />
      <rect x="16" y="6" width="4" height="10" rx="1" className="fill-ink" />
    </svg>
  );
}
