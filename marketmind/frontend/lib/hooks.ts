import { useState } from "react";
import useSWR, { useSWRConfig } from "swr";

import { api, ApiError, postJson } from "@/lib/api";

export function useApi<T>(path: string | null) {
  return useSWR<T, ApiError>(path, api, { keepPreviousData: true });
}

/** Reload everything on screen after local data changed. */
export function useRefreshAll() {
  const { mutate } = useSWRConfig();
  return () => mutate((key) => typeof key === "string" && key.startsWith("/api/"));
}

/** Run a change, expose its pending and error state, then refresh the page's data. */
export function useAction() {
  const refreshAll = useRefreshAll();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function run<T>(action: () => Promise<T>): Promise<T | undefined> {
    setPending(true);
    setError(null);
    try {
      const result = await action();
      await refreshAll();
      return result;
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught
          : new ApiError("Something went wrong. Try again.", 0, "unexpected"),
      );
      return undefined;
    } finally {
      setPending(false);
    }
  }

  return { run, pending, error, clearError: () => setError(null) };
}

export function setWatched(assetId: string, watched: boolean): Promise<void> {
  return watched
    ? postJson("/api/watchlist", { asset_id: assetId })
    : api<void>(`/api/watchlist/${encodeURIComponent(assetId)}`, { method: "DELETE" });
}
