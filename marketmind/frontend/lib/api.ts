export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly details: string[] = [],
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw unreachable();
  }
  if (response.status === 204) return undefined as T;

  const body: unknown = await response.json().catch(() => null);
  if (response.ok && body !== null) return body as T;

  const error = (body as { error?: { code: string; message: string; details: string[] } } | null)
    ?.error;
  // The backend always answers in JSON. Anything else comes from the proxy in front of it.
  if (!error) throw unreachable();
  throw new ApiError(error.message, response.status, error.code, error.details);
}

export function postJson(path: string, body: unknown): Promise<void> {
  return api<void>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

export function assetApiPath(id: string): string {
  return `/api/assets/${encodeURIComponent(id)}`;
}

export function assetHref(id: string): string {
  return `/assets/${encodeURIComponent(id)}`;
}

function unreachable(): ApiError {
  return new ApiError(
    "The MarketMind backend is not responding. Start it on port 8000, then try again.",
    0,
    "backend_unreachable",
  );
}
