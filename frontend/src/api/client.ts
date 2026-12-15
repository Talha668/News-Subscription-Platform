import type { AuthResponse, User } from './types';

/* API base — override with VITE_API_BASE in .env.local, e.g.
   VITE_API_BASE=http://localhost:8000/api */
export const API_BASE = (import.meta.env.VITE_API_BASE ?? 'http://localhost:8000/api')
  .replace(/\/?$/, '/');

/* ===================== token store ===================== */
const KEY_ACCESS = 'access_token';
const KEY_REFRESH = 'refresh_token';
const KEY_USER = 'user';

export const tokenStore = {
  get access(): string | null { return localStorage.getItem(KEY_ACCESS); },
  get refresh(): string | null { return localStorage.getItem(KEY_REFRESH); },
  get user(): User | null {
    try { return JSON.parse(localStorage.getItem(KEY_USER) ?? 'null') as User | null; }
    catch { return null; }
  },
  save({ access, refresh, user }: Partial<AuthResponse>): void {
    if (access) localStorage.setItem(KEY_ACCESS, access);
    if (refresh) localStorage.setItem(KEY_REFRESH, refresh);
    if (user) localStorage.setItem(KEY_USER, JSON.stringify(user));
  },
  setUser(user: User): void { localStorage.setItem(KEY_USER, JSON.stringify(user)); },
  clear(): void {
    localStorage.removeItem(KEY_ACCESS);
    localStorage.removeItem(KEY_REFRESH);
    localStorage.removeItem(KEY_USER);
  },
};

/* Fired when the session ends (logout, or refresh failed on a 401) so the
   AuthProvider can reset its state. */
export const AUTH_CHANGED = 'newshub:auth-changed';
function notifyAuthChanged(): void {
  window.dispatchEvent(new Event(AUTH_CHANGED));
}

/* ===================== errors ===================== */
export class ApiError extends Error {
  status: number;
  data: unknown;
  constructor(message: string, status: number, data: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

/** Flattens DRF field errors ({email: ["..."]}) into one readable line. */
export function describeError(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.data && typeof err.data === 'object' && !Array.isArray(err.data)) {
      const entries = Object.entries(err.data as Record<string, unknown>);
      if (entries.length > 0 && !('error' in err.data) && !('detail' in err.data)) {
        return entries
          .map(([field, value]) =>
            `${field}: ${Array.isArray(value) ? value.join(', ') : String(value)}`)
          .join(' · ');
      }
    }
    return err.message;
  }
  return err instanceof Error ? err.message : 'Something went wrong';
}

/* ===================== fetch with one-shot token refresh ===================== */
let refreshing: Promise<string | null> | null = null;

function refreshAccessToken(): Promise<string | null> {
  refreshing ??= (async () => {
    const refresh = tokenStore.refresh;
    if (!refresh) return null;
    try {
      const res = await fetch(`${API_BASE}accounts/token/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
      });
      if (!res.ok) {
        tokenStore.clear();
        notifyAuthChanged();
        return null;
      }
      const data = (await res.json()) as { access: string; refresh?: string };
      tokenStore.save({ access: data.access, refresh: data.refresh });
      return data.access;
    } catch {
      return null;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

interface RequestOptions extends RequestInit {
  /** internal: marks a request that has already been replayed after refresh */
  _retried?: boolean;
}

export async function apiFetch(path: string, options: RequestOptions = {}): Promise<Response> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  const access = tokenStore.access;
  if (access) headers.Authorization = `Bearer ${access}`;

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  // Expired access token: try ONE refresh, then replay the original request.
  if (response.status === 401 && tokenStore.refresh && !options._retried) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      return apiFetch(path, {
        ...options,
        _retried: true,
        headers: { ...options.headers, Authorization: `Bearer ${newToken}` },
      });
    }
  }
  return response;
}

export async function jsonOrThrow<T>(response: Response): Promise<T> {
  const data: unknown = await response.json().catch(() => ({}));
  if (!response.ok) {
    const d = data as { error?: string; detail?: string };
    throw new ApiError(d.error || d.detail || `Request failed (${response.status})`,
      response.status, data);
  }
  return data as T;
}

/* Convenience wrappers used by the pages. */
export async function get<T>(path: string): Promise<T> {
  return jsonOrThrow<T>(await apiFetch(path));
}
export async function post<T>(path: string, body?: unknown): Promise<T> {
  return jsonOrThrow<T>(await apiFetch(path, {
    method: 'POST',
    body: body === undefined ? undefined : JSON.stringify(body),
  }));
}
