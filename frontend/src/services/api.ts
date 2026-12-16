const apiUrl = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  constructor(
    readonly kind: "http" | "timeout" | "cancelled" | "network" | "invalid",
    readonly status?: number,
  ) {
    super(kind);
  }
}

type Options = Omit<RequestInit, "body"> & { json?: unknown };

export async function requestJson<T>(
  path: `/${string}`,
  decode: (data: unknown, status: number) => T,
  { json, signal, ...options }: Options = {},
  expectedErrors: number[] = [],
): Promise<T> {
  const timeout = AbortSignal.timeout(10000);
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (json !== undefined) headers.set("Content-Type", "application/json");
  try {
    const response = await fetch(apiUrl + path, {
      cache: "no-store",
      ...options,
      headers,
      body: JSON.stringify(json),
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    });
    if (!response.ok && !expectedErrors.includes(response.status)) {
      throw new ApiError("http", response.status);
    }
    const data: unknown = response.status === 204 ? undefined : await response.json();
    return decode(data, response.status);
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (signal?.aborted) throw new ApiError("cancelled");
    if (timeout.aborted) throw new ApiError("timeout");
    throw new ApiError(error instanceof SyntaxError ? "invalid" : "network");
  }
}

const healthPath = "/api/v1/health";

export function checkHealth(signal: AbortSignal) {
  return requestJson(healthPath, (data) => {
    if (data && typeof data === "object" && "status" in data && data.status === "ok"
        && "service" in data && data.service === "pusaka-dairy-api"
        && "version" in data && typeof data.version === "string") {
      return { version: data.version };
    }
    throw new ApiError("invalid");
  }, { signal });
}

export type DatabaseState = "ready" | "not_configured" | "unavailable";

export function checkDatabase(signal: AbortSignal) {
  return requestJson<DatabaseState>(`${healthPath}/ready`, (data, code) => {
    if (data && typeof data === "object" && "status" in data && "database" in data) {
      if (code === 200 && data.status === "ready" && data.database === "ready") return "ready";
      if (code === 503 && data.status === "not_ready" &&
          (data.database === "not_configured" || data.database === "unavailable")) {
        return data.database;
      }
    }
    throw new ApiError("invalid");
  }, { signal }, [503]);
}
