import { afterEach, describe, expect, it, vi } from "vitest";

import { api, assetHref } from "@/lib/api";
import { direction, formatChange, formatDate, formatPercent, formatPrice, formatVolume } from "@/lib/format";
import { isActive } from "@/lib/navigation";
import { searchAssets } from "@/lib/search";
import { sortAssets } from "@/lib/sort";
import type { AssetSummary } from "@/lib/types";

function asset(symbol: string, values: Partial<AssetSummary> = {}): AssetSummary {
  return { symbol, name: symbol, volume: null, change_pct: 0, ...values } as AssetSummary;
}

describe("formatting", () => {
  it("uses digits that suit the asset", () => {
    expect(formatPrice(1234.5, "stock")).toBe("1,234.50");
    expect(formatPrice(1.0834, "forex")).toBe("1.08340");
    expect(formatPrice(156.2, "forex")).toBe("156.200");
    expect(formatPrice(0.1234, "crypto")).toBe("0.1234");
    expect(formatChange(-0.00123, 1.08, "forex")).toBe("\u22120.00123");
  });

  it("shows a sign, and none for a rounded zero", () => {
    expect(formatPercent(1.234)).toBe("+1.23%");
    expect(formatPercent(-1.236)).toBe("\u22121.24%");
    expect(formatPercent(-0.001)).toBe("0.00%");
    expect(direction(-0.001)).toBe("flat");
  });

  it("marks missing values instead of showing zero", () => {
    expect(formatPercent(null)).toBe("–");
    expect(formatVolume(null)).toBe("–");
    expect(formatVolume(41_250_000)).toBe("41.3M");
  });

  it("keeps the calendar day in every time zone", () => {
    expect(formatDate("2026-01-01")).toBe("1 Jan 2026");
  });
});

describe("asset lists", () => {
  it("sorts missing values last in both directions", () => {
    const list = [asset("A"), asset("B", { volume: 1 }), asset("C", { volume: 5 })];
    expect(sortAssets(list, "volume", true).map((a) => a.symbol)).toEqual(["C", "B", "A"]);
    expect(sortAssets(list, "volume", false).map((a) => a.symbol)).toEqual(["B", "C", "A"]);
  });

  it("ranks symbol matches above name matches", () => {
    const list = [asset("XYZ", { name: "Gold miner" }), asset("GOLDX"), asset("GOLD"), asset("OIL")];
    expect(searchAssets(list, " gold ").map((a) => a.symbol)).toEqual(["GOLD", "GOLDX", "XYZ"]);
    expect(searchAssets(list, "")).toEqual([]);
  });
});

describe("navigation", () => {
  it("encodes asset ids and highlights the right section", () => {
    expect(assetHref("csv:^GSPC")).toBe("/assets/csv%3A%5EGSPC");
    expect(isActive("/", "/markets")).toBe(false);
    expect(isActive("/markets", "/assets/demo%3AHLIX")).toBe(true);
  });
});

describe("api", () => {
  afterEach(() => vi.unstubAllGlobals());
  const answer = (response: Response) => vi.stubGlobal("fetch", async () => response);

  it("passes on the message of the backend", async () => {
    const error = { code: "conflict", message: "Already there.", details: ["x"] };
    answer(Response.json({ error }, { status: 409 }));
    await expect(api("/api/x")).rejects.toMatchObject({ ...error, status: 409 });
  });

  it("explains that the backend is down when the proxy answers", async () => {
    answer(new Response("Internal Server Error", { status: 500 }));
    await expect(api("/api/x")).rejects.toMatchObject({ code: "backend_unreachable" });
  });

  it("returns nothing for an empty response", async () => {
    answer(new Response(null, { status: 204 }));
    await expect(api("/api/x")).resolves.toBeUndefined();
  });
});
