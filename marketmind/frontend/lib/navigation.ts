import { CandlestickChart, LayoutDashboard, type LucideIcon, Settings, Star } from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Overview", href: "/", icon: LayoutDashboard },
  { label: "Markets", href: "/markets", icon: CandlestickChart },
  { label: "Watchlist", href: "/watchlist", icon: Star },
  { label: "Settings", href: "/settings", icon: Settings },
];

/** Not built yet. Move an entry to NAV_ITEMS once its page works. */
export const PLANNED_SECTIONS = [
  { label: "Market Scanner", phase: 2 },
  { label: "Predictions", phase: 3 },
  { label: "Backtesting", phase: 3 },
  { label: "News Intelligence", phase: 4 },
  { label: "AI Assistant", phase: 5 },
  { label: "Paper Trading", phase: 5 },
];

export function isActive(href: string, pathname: string): boolean {
  if (href === "/") return pathname === "/";
  // Asset pages are opened from the market list.
  return pathname.startsWith(href) || (href === "/markets" && pathname.startsWith("/assets"));
}
