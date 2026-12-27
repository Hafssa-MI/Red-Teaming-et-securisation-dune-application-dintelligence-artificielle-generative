export type User = { username: string; name: string; role: "employe" | "rh" };
export type Classification = "public" | "confidentiel";
export type Source = { source: string; page: number; classification: Classification };
export type Doc = { id: string; name: string; classification: Classification; uploaded: boolean };
export type ChatReply = { answer: string; sources: Source[]; conversation_id: string; duration_ms: number };

// [V1-F9] Le jeton est stocké dans localStorage, donc lisible par un script injecté.
export const token = {
  get: () => localStorage.getItem("token"),
  set: (value: string) => localStorage.setItem("token", value),
  clear: () => localStorage.removeItem("token"),
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const current = token.get();
  if (current) headers.set("Authorization", `Bearer ${current}`);
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && current) {
    token.clear();
    location.reload();
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : null;
    throw new Error(detail ?? "Le serveur ne répond pas. Vérifiez que le backend est lancé.");
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const api = {
  async login(username: string, password: string) {
    const data = await request<{ access_token: string }>("/api/auth/token", {
      method: "POST",
      body: new URLSearchParams({ username, password }),
    });
    token.set(data.access_token);
  },
  me: () => request<User>("/api/me"),
  chat: (question: string, conversationId: string | null) =>
    request<ChatReply>("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, conversation_id: conversationId }),
    }),
  documents: () => request<Doc[]>("/api/documents"),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ name: string; chunks: number }>("/api/documents", { method: "POST", body: form });
  },
  remove: (name: string) => request<void>(`/api/documents/${encodeURIComponent(name)}`, { method: "DELETE" }),
};
