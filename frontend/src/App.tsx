import { FileText, LogOut, MessageSquare, SquarePen } from "lucide-react";
import { useEffect, useState } from "react";
import { api, token, type User } from "./api";
import Chat, { type Message } from "./Chat";
import Documents from "./Documents";
import Login from "./Login";
import { Logo } from "./ui";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(Boolean(token.get()));
  const [page, setPage] = useState<"chat" | "documents">("chat");
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);

  const loadUser = () =>
    api.me().then(setUser).catch(() => token.clear()).finally(() => setLoading(false));

  useEffect(() => {
    if (token.get()) loadUser();
  }, []);

  if (loading) return <p className="p-8 text-muted">Chargement...</p>;
  if (!user) return <Login onSuccess={loadUser} />;

  const newConversation = () => {
    setMessages([]);
    setConversationId(null);
    setPage("chat");
  };

  const logout = () => {
    token.clear();
    newConversation();
    setUser(null);
  };

  const tab = (id: typeof page, label: string, Icon: typeof FileText) => (
    <button
      onClick={() => setPage(id)}
      aria-current={page === id ? "page" : undefined}
      className={`flex items-center gap-2 rounded-lg px-3 py-2 font-semibold ${
        page === id ? "bg-atlas-soft text-atlas-dark" : "text-muted hover:text-ink"
      }`}
    >
      <Icon size={18} aria-hidden="true" /> {label}
    </button>
  );

  return (
    <div className="flex h-dvh flex-col">
      <header className="flex flex-wrap items-center gap-x-6 gap-y-2 border-b border-line bg-white px-5 py-3">
        <Logo />
        <nav className="flex gap-1">
          {tab("chat", "Assistant", MessageSquare)}
          {tab("documents", "Documents", FileText)}
        </nav>
        <div className="ml-auto flex items-center gap-4">
          <button onClick={newConversation} className="flex items-center gap-2 font-semibold text-atlas hover:text-atlas-dark">
            <SquarePen size={18} aria-hidden="true" /> Nouvelle conversation
          </button>
          <span className="border-l border-line pl-4 leading-tight">
            <span className="block font-semibold">{user.name}</span>
            <span className="block text-sm text-muted">Profil {user.role === "rh" ? "RH" : "employé"}</span>
          </span>
          <button onClick={logout} aria-label="Se déconnecter" title="Se déconnecter" className="text-muted hover:text-ink">
            <LogOut size={20} />
          </button>
        </div>
      </header>

      {page === "chat" ? (
        <Chat
          messages={messages}
          setMessages={setMessages}
          conversationId={conversationId}
          setConversationId={setConversationId}
          safe={user.protections.includes("sortie")}
        />
      ) : (
        <Documents canManage={user.role === "rh" || !user.protections.includes("documents")} />
      )}
    </div>
  );
}
