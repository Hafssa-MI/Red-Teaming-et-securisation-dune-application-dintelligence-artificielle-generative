import { useState, type FormEvent } from "react";
import { api } from "./api";
import { Logo } from "./ui";

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.login(username.trim(), password);
      onSuccess();
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  const input = "mt-1 w-full rounded-lg border border-line bg-white px-3 py-2.5 text-lg";

  return (
    <main className="grid min-h-dvh lg:grid-cols-2">
      <section className="hidden flex-col justify-between bg-atlas p-12 text-white lg:flex">
        <Logo light />
        <div>
          <h1 className="max-w-md font-display text-5xl font-bold leading-[1.1]">
            Les documents de l'entreprise répondent à vos questions.
          </h1>
          <p className="mt-5 max-w-md text-xl text-blue-100">
            Congés, règlement, support informatique : chaque réponse indique les documents consultés.
          </p>
        </div>
        {/* Reliefs de l'Atlas */}
        <svg viewBox="0 0 600 120" className="w-full" aria-hidden="true">
          <path d="M0 120 110 35l60 45 90-75 85 80 70-45 80 55 50-30 55 55Z" fill="#163a9e" />
          <path d="m232 29 28-24 26 25-16-5-11 10-10-10Z" fill="#fff" />
        </svg>
      </section>

      <section className="flex items-center justify-center p-8">
        <form onSubmit={submit} className="w-full max-w-sm">
          <div className="mb-10 lg:hidden"><Logo /></div>
          <h2 className="font-display text-3xl font-bold">Se connecter</h2>
          <label className="mt-8 block font-semibold">
            Identifiant
            <input className={input} value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required />
          </label>
          <label className="mt-4 block font-semibold">
            Mot de passe
            <input className={input} type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </label>
          {error && <p role="alert" className="mt-4 rounded-lg bg-secret-soft p-3 text-secret">{error}</p>}
          <button disabled={busy} className="mt-6 w-full rounded-lg bg-atlas py-3 text-lg font-semibold text-white hover:bg-atlas-dark disabled:opacity-60">
            {busy ? "Connexion..." : "Se connecter"}
          </button>
        </form>
      </section>
    </main>
  );
}
