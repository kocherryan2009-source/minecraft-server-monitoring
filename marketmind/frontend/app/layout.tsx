import "@fontsource-variable/ibm-plex-sans/index.css";
import "./globals.css";

import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import { Shell } from "@/components/shell";

export const metadata: Metadata = {
  title: { default: "MarketMind", template: "%s | MarketMind" },
  description: "Financial market intelligence dashboard",
};

export const viewport: Viewport = { themeColor: "#090a0c" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
