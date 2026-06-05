import type { ApexSnapshot, Role } from "../types";

const TOKEN_KEY = "apex_token";

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

export interface Principal {
  username: string;
  role: Role;
  team: string | null;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...((init.headers as Record<string, string>) ?? {})
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(path, { ...init, headers });
  if (response.status === 401) {
    clearToken();
    throw new ApiError(401, "session expired, please sign in again");
  }
  if (!response.ok) {
    throw new ApiError(response.status, `request to ${path} failed with ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function login(username: string, password: string): Promise<Principal> {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ username, password })
  });
  if (!response.ok) {
    throw new ApiError(response.status, "invalid username or password");
  }
  const data = (await response.json()) as { access_token: string; role: Role; team: string | null };
  setToken(data.access_token);
  return { username, role: data.role, team: data.team };
}

export function fetchMe(): Promise<Principal> {
  return api<Principal>("/api/auth/me");
}

export function fetchSnapshot(): Promise<ApexSnapshot> {
  return api<ApexSnapshot>("/api/ui/snapshot");
}
