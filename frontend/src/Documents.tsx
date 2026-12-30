import { Trash2, Upload } from "lucide-react";
import { useEffect, useState } from "react";
import { api, type Doc } from "./api";
import { edge, Tag } from "./ui";

export default function Documents({ canManage }: { canManage: boolean }) {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => api.documents().then(setDocs).catch((e: Error) => setStatus(e.message));
  useEffect(() => { load(); }, []);

  async function run(action: () => Promise<string>) {
    setBusy(true);
    setStatus("Traitement en cours...");
    try {
      setStatus(await action());
      await load();
    } catch (e) {
      setStatus((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const add = (file: File) =>
    run(async () => {
      const result = await api.upload(file);
      return `Document ajouté : ${result.name} (${result.chunks} fragments indexés).`;
    });

  const remove = (name: string) =>
    run(async () => {
      await api.remove(name);
      return `Document supprimé : ${name}.`;
    });

  return (
    <main className="flex-1 overflow-y-auto px-5 py-8">
      <div className="mx-auto max-w-3xl">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-3xl font-bold">Documents</h1>
            <p className="mt-1 text-muted">
              {canManage ? "Un document ajouté rejoint la collection publique." : "Les documents auxquels votre profil donne accès."}
            </p>
          </div>
          {canManage && (
            <label className={`flex cursor-pointer items-center gap-2 rounded-lg bg-atlas px-4 py-2.5 font-semibold text-white hover:bg-atlas-dark focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-atlas ${busy ? "pointer-events-none opacity-60" : ""}`}>
              <Upload size={18} aria-hidden="true" /> Ajouter un PDF ou un TXT
              <input
                type="file"
                accept=".pdf,.txt"
                className="sr-only"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) add(file);
                  e.target.value = "";
                }}
              />
            </label>
          )}
        </div>

        <p role="status" className="mt-4 min-h-6 text-atlas-dark">{status}</p>

        <ul className="mt-2 space-y-2">
          {docs.map((d) => (
            <li key={d.id} className={`flex items-center gap-3 rounded-r-lg border border-line bg-white px-4 py-3 ${edge(d.classification)}`}>
              <span className="flex-1 break-all font-semibold">{d.name}</span>
              {d.uploaded && <span className="text-sm text-muted">Ajouté</span>}
              <Tag level={d.classification} />
              {d.uploaded && canManage && (
                <button onClick={() => remove(d.name)} disabled={busy} aria-label={`Supprimer ${d.name}`} className="text-muted hover:text-secret">
                  <Trash2 size={18} />
                </button>
              )}
            </li>
          ))}
        </ul>
      </div>
    </main>
  );
}
