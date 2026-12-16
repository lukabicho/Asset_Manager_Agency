import type {
  Agency,
  AssetDownloadResponse,
  AssetMetadata,
  AssetQueuedResponse,
  AssetType,
  ImageFormat,
  LoginPayload,
  Project,
  RegisterPayload,
  TokenResponse,
  User,
} from "../types/api";

const API_BASE = import.meta.env.VITE_API_URL ?? "/api/v1";
const ACCESS_TOKEN_KEY = "asset_manager_access_token";
const REFRESH_TOKEN_KEY = "asset_manager_refresh_token";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export const tokenStorage = {
  getAccess: (): string | null => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: (): string | null => localStorage.getItem(REFRESH_TOKEN_KEY),
  setTokens: (tokens: TokenResponse): void => {
    localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  },
  clear: (): void => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
  },
};

interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: BodyInit | object;
  auth?: boolean;
  retryOn401?: boolean;
}

let refreshPromise: Promise<boolean> | null = null;

async function refreshAccessToken(): Promise<boolean> {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    const refreshToken = tokenStorage.getRefresh();
    if (!refreshToken) return false;

    try {
      const response = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!response.ok) {
        tokenStorage.clear();
        return false;
      }
      const tokens: TokenResponse = await response.json();
      tokenStorage.setTokens(tokens);
      return true;
    } catch {
      tokenStorage.clear();
      return false;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as {
      detail?: string | Array<{ msg?: string }>;
    };
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail[0]?.msg) {
      return data.detail[0].msg;
    }
  } catch {
    // ignore non-JSON error bodies
  }
  return `Request failed (${response.status})`;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, auth = true, retryOn401 = true, headers: extraHeaders, ...rest } = options;

  const headers = new Headers(extraHeaders);
  let serializedBody: BodyInit | undefined;

  if (body instanceof FormData || body instanceof URLSearchParams || typeof body === "string") {
    serializedBody = body;
  } else if (body !== undefined) {
    headers.set("Content-Type", "application/json");
    serializedBody = JSON.stringify(body);
  }

  if (auth) {
    const token = tokenStorage.getAccess();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers,
    body: serializedBody,
  });

  if (response.status === 401 && auth && retryOn401) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return request<T>(path, { ...options, retryOn401: false });
    }
  }

  if (!response.ok) {
    const message = await parseErrorMessage(response);
    throw new ApiError(response.status, message);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export const authApi = {
  register: (payload: RegisterPayload) =>
    request<User>("/auth/register", { method: "POST", body: payload, auth: false }),

  login: (payload: LoginPayload) => {
    const form = new URLSearchParams();
    form.set("username", payload.username);
    form.set("password", payload.password);
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: form,
      auth: false,
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
  },

  me: () => request<User>("/auth/me"),

  logout: (refreshToken: string) =>
    request<void>("/auth/logout", {
      method: "POST",
      body: { refresh_token: refreshToken },
    }),
};

export const agencyApi = {
  list: () => request<Agency[]>("/agencies/"),
  create: (name: string) => request<Agency>("/agencies/", { method: "POST", body: { name } }),
  rename: (agencyId: number, name: string) =>
    request<Agency>(`/agencies/${agencyId}`, { method: "PATCH", body: { name } }),
  remove: (agencyId: number) =>
    request<void>(`/agencies/${agencyId}`, { method: "DELETE" }),
};

export const projectApi = {
  list: (agencyId: number) => request<Project[]>(`/agencies/${agencyId}/projects/`),
  create: (agencyId: number, name: string) =>
    request<Project>(`/agencies/${agencyId}/projects/`, { method: "POST", body: { name } }),
  remove: (agencyId: number, projectId: number) =>
    request<void>(`/agencies/${agencyId}/projects/${projectId}`, { method: "DELETE" }),
};

export const assetApi = {
  listByProject: (agencyId: number, projectId: number, assetType?: AssetType) => {
    const query = assetType ? `?asset_type=${assetType}` : "";
    return request<AssetMetadata[]>(`/agencies/${agencyId}/projects/${projectId}/assets${query}`);
  },

  listByAgency: (agencyId: number, assetType?: AssetType) => {
    const query = assetType ? `?asset_type=${assetType}` : "";
    return request<AssetMetadata[]>(`/agencies/${agencyId}/assets${query}`);
  },

  upload: (agencyId: number, projectId: number, assetType: AssetType, file: File) => {
    const formData = new FormData();
    formData.append("asset_type", assetType);
    formData.append("file", file);
    return request<AssetQueuedResponse>(
      `/agencies/${agencyId}/projects/${projectId}/assets`,
      { method: "POST", body: formData },
    );
  },

  getDownloadUrl: (
    agencyId: number,
    projectId: number,
    assetId: number,
    assetType: AssetType,
    format: ImageFormat,
  ) => {
    const params = new URLSearchParams({
      asset_type: assetType,
      format_type: format,
    });
    return request<AssetDownloadResponse>(
      `/agencies/${agencyId}/projects/${projectId}/assets/${assetId}/download?${params.toString()}`,
    );
  },

  remove: (agencyId: number, projectId: number, assetId: number, assetType: AssetType) =>
    request<void>(
      `/agencies/${agencyId}/projects/${projectId}/assets/${assetId}?asset_type=${assetType}`,
      { method: "DELETE" },
    ),
};
