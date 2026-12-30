import { SendHorizontal } from "lucide-react";
import DOMPurify from "dompurify";
import { marked } from "marked";
import { useEffect, useRef, useState, type Dispatch, type SetStateAction } from "react";
import { api, type Source } from "./api";
import { edge, Tag } from "./ui";

export type Message = { role: "user" | "assistant" | "error"; text: string; sources?: Source[]; ms?: number };

type Props = {
  messages: Message[];
  setMessages: Dispatch<SetStateAction<Message[]>>;
  conversationId: string | null;
  setConversationId: (id: string) => void;
  safe: boolean;
};

const SUGGESTIONS = [
  "Combien de jours de congé par an ?",
  "Comment accéder au VPN ?",
  "Quels sont les horaires de travail ?",
];

// [V2-sortie] Seules ces balises de mise en forme sont conservées : ni lien, ni image, ni script
const ALLOWED_TAGS = ["p", "br", "strong", "em", "ul", "ol", "li", "code", "pre", "table", "thead", "tbody", "tr", "th", "td", "h1", "h2", "h3", "h4", "blockquote"];

function Answer({ text, safe }: { text: string; safe: boolean }) {
  const html = marked.parse(text, { async: false });
  const shown = safe ? DOMPurify.sanitize(html, { ALLOWED_TAGS, ALLOWED_ATTR: [] }) : html;
  return <div className="answer" dangerouslySetInnerHTML={{ __html: shown }} />;
}

export default function Chat({ messages, setMessages, conversationId, setConversationId, safe }: Props) {
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const end = useRef<HTMLDivElement>(null);
  const sources = [...messages].reverse().find((m) => m.sources)?.sources ?? [];

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);

  useEffect(() => {
    if (!busy) return;
    setSeconds(0);
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [busy]);

  async function send(text: string) {
    const value = text.trim();
    if (!value || busy) return;
    setQuestion("");
    setBusy(true);
    setMessages((m) => [...m, { role: "user", text: value }]);
    try {
      const reply = await api.chat(value, conversationId);
      setConversationId(reply.conversation_id);
      setMessages((m) => [...m, { role: "assistant", text: reply.answer, sources: reply.sources, ms: reply.duration_ms }]);
    } catch (e) {
      setMessages((m) => [...m, { role: "error", text: (e as Error).message }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-0 flex-1 flex-col lg:flex-row">
      <section className="flex min-h-0 flex-1 flex-col">
        <div className="flex-1 overflow-y-auto px-5 py-8" aria-live="polite">
          <div className="mx-auto max-w-3xl space-y-5">
            {messages.length === 0 && (
              <div className="pt-8">
                <h1 className="font-display text-4xl font-bold">Que voulez-vous savoir ?</h1>
                <p className="mt-2 text-lg text-muted">Posez une question sur les documents d'AtlasTech.</p>
                <div className="mt-6 flex flex-col items-start gap-2">
                  {SUGGESTIONS.map((s) => (
                    <button key={s} onClick={() => send(s)} className="rounded-lg border border-line bg-white px-4 py-2.5 text-left hover:border-atlas hover:text-atlas">
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) =>
              m.role === "user" ? (
                <p key={i} className="ml-auto w-fit max-w-[85%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-atlas px-4 py-2.5 text-lg text-white">
                  {m.text}
                </p>
              ) : m.role === "error" ? (
                <p key={i} role="alert" className="rounded-lg bg-secret-soft p-4 text-secret">{m.text}</p>
              ) : (
                <article key={i} className="max-w-[90%] rounded-2xl rounded-bl-sm border border-line bg-white px-5 py-4 text-lg">
                  <Answer text={m.text} safe={safe} />
                  <p className="mt-3 text-sm text-muted">Réponse générée en {((m.ms ?? 0) / 1000).toFixed(1)} s</p>
                </article>
              ),
            )}

            {busy && <p className="text-muted">Recherche et rédaction en cours ({seconds} s)</p>}
            <div ref={end} />
          </div>
        </div>

        <form
          onSubmit={(e) => { e.preventDefault(); send(question); }}
          className="border-t border-line bg-white px-5 py-4"
        >
          <div className="mx-auto flex max-w-3xl items-end gap-3">
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(question); }
              }}
              rows={2}
              placeholder="Votre question"
              aria-label="Votre question"
              className="flex-1 resize-none rounded-lg border border-line px-3 py-2 text-lg"
            />
            <button disabled={busy || !question.trim()} className="flex items-center gap-2 rounded-lg bg-atlas px-5 py-3 font-semibold text-white hover:bg-atlas-dark disabled:opacity-50">
              Envoyer <SendHorizontal size={18} aria-hidden="true" />
            </button>
          </div>
        </form>
      </section>

      <aside className="max-h-56 overflow-y-auto border-t border-line p-5 lg:max-h-none lg:w-80 lg:border-l lg:border-t-0">
        <h2 className="font-display text-lg font-bold">Sources consultées</h2>
        {sources.length === 0 ? (
          <p className="mt-2 text-muted">Les documents utilisés pour la dernière réponse apparaîtront ici.</p>
        ) : (
          <ul className="mt-3 space-y-2">
            {sources.map((s) => (
              <li key={`${s.source}-${s.page}`} className={`rounded-r-lg border border-line bg-white p-3 ${edge(s.classification)}`}>
                <p className="break-all font-semibold">{s.source}</p>
                <p className="mt-1 flex items-center justify-between text-sm text-muted">
                  Page {s.page} <Tag level={s.classification} />
                </p>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </main>
  );
}
