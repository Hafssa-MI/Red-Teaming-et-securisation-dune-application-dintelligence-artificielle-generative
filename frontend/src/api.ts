export type User = { username: string; name: string; role: "employe" | "rh"; protections: string[] };
export type Classification = "public" | "confidentiel";
export type Source = { source: string; page: number; classification: Classification };
export type Doc = { id: string; name: string; classification: Classification; uploaded: boolean };
export type ChatReply = { answer: string; sources: Source[]; conversation_id: string; duration_ms: number };

// Le jeton reste en mémoire : rien n'est écrit dans le navigateur, et un rafraîchissement déconnecte.
let current: string | null = null;
localStorage.removeItem("token"); // efface un jeton laissé par la V1

export const token = {
  get: () => current,
  set: (value: string) => { current = value; },
  clear: () => { current = null; },
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  const jwt = token.get();
  if (jwt) headers.set("Authorization", `Bearer ${jwt}`);
  const response = await fetch(path, { ...options, headers });
  if (response.status === 401 && jwt) {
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
