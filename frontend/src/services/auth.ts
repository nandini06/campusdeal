import type { components } from "./api.generated";

export type UserProfile = components["schemas"]["UserProfile"];
export type RegisterRequest = components["schemas"]["RegisterRequest"];
export type LoginRequest = components["schemas"]["LoginRequest"];
export type ProfileUpdate = components["schemas"]["ProfileUpdate"];

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

export async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/v1" + path, {
    ...options,
    credentials: "same-origin",
    headers: { ...(options.body && !(options.body instanceof FormData) ? { "Content-Type": "application/json" } : {}), ...options.headers },
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const detail = data?.detail;
    const message = typeof detail === "string" ? detail :
      Array.isArray(detail) ? detail.map((error) => {
        const field = String(error.loc?.at(-1) ?? "Input").replaceAll("_", " ");
        return field + ": " + String(error.msg);
      }).join(". ") : "Something went wrong. Please try again.";
    throw new ApiError(response.status, message);
  }
  return response.status === 204 ? undefined as T : await response.json() as T;
}

export const authApi = {
  me: (signal?: AbortSignal) => apiRequest<UserProfile>("/me", { signal }),
  register: (data: RegisterRequest) => apiRequest<UserProfile>("/auth/register", {
    method: "POST", body: JSON.stringify(data),
  }),
  login: (data: LoginRequest) => apiRequest<UserProfile>("/auth/login", {
    method: "POST", body: JSON.stringify(data),
  }),
  logout: () => apiRequest<void>("/auth/logout", { method: "POST" }),
  update: (data: ProfileUpdate) => apiRequest<UserProfile>("/me", {
    method: "PATCH", body: JSON.stringify(data),
  }),
};
