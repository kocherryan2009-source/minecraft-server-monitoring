"use client";

import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";

import { QualityBadge } from "@/components/quality-badge";
import { assetHref } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { searchAssets } from "@/lib/search";
import type { AssetSummary } from "@/lib/types";

export function AssetSearch() {
  const router = useRouter();
  const listId = useId();
  const input = useRef<HTMLInputElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const { data } = useApi<AssetSummary[]>(open ? "/api/assets" : null);
  const results = searchAssets(data ?? [], query);
  const showList = open && query.trim() !== "" && data !== undefined;

  useEffect(() => {
    function focusSearch(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        input.current?.focus();
      }
    }
    window.addEventListener("keydown", focusSearch);
    return () => window.removeEventListener("keydown", focusSearch);
  }, []);

  function choose(asset: AssetSummary | undefined) {
    if (!asset) return;
    setQuery("");
    setOpen(false);
    input.current?.blur();
    router.push(assetHref(asset.id));
  }

  function handleKey(event: React.KeyboardEvent) {
    if (event.key === "Escape") input.current?.blur();
    if (event.key === "Enter") choose(results[active]);
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    const step = event.key === "ArrowDown" ? 1 : -1;
    setActive((index) => Math.max(0, Math.min(results.length - 1, index + step)));
  }

  return (
    <div className="relative w-full max-w-sm">
      <Search size={15} className="text-ink-3 pointer-events-none absolute top-2.5 left-3" />
      <input
        ref={input}
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          setActive(0);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKey}
        role="combobox"
        aria-label="Search assets"
        aria-expanded={showList}
        aria-controls={listId}
        aria-activedescendant={showList && results[active] ? `${listId}-${active}` : undefined}
        placeholder="Search symbol or name"
        autoComplete="off"
        spellCheck={false}
        className="field bg-surface border-line pl-9"
      />
      <kbd className="text-ink-3 text-2xs pointer-events-none absolute top-2.5 right-3 hidden font-sans sm:block">
        Ctrl K
      </kbd>
      <ul
        id={listId}
        role="listbox"
        aria-label="Search results"
        hidden={!showList}
        className="border-line-strong bg-raised absolute top-11 z-30 w-full overflow-hidden rounded-md border py-1 shadow-xl shadow-black/50"
      >
        {results.map((asset, index) => (
          <li
            key={asset.id}
            id={`${listId}-${index}`}
            role="option"
            aria-selected={index === active}
            // Keep the focus in the input, otherwise the list closes before the click.
            onMouseDown={(event) => event.preventDefault()}
            onClick={() => choose(asset)}
            onMouseEnter={() => setActive(index)}
            className={`flex cursor-pointer items-center gap-3 px-3 py-2 ${index === active ? "bg-line" : ""}`}
          >
            <span className="font-medium">{asset.symbol}</span>
            <span className="text-ink-2 min-w-0 flex-1 truncate text-xs">{asset.name}</span>
            <QualityBadge quality={asset.provenance.quality} />
          </li>
        ))}
        {results.length === 0 && (
          <li className="text-ink-2 px-3 py-2 text-xs">No asset matches “{query.trim()}”.</li>
        )}
      </ul>
    </div>
  );
}
