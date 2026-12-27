import type { Classification } from "./api";

export function Logo({ light = false }: { light?: boolean }) {
  return (
    <span className={`flex items-center gap-2 font-display text-xl font-bold ${light ? "text-white" : "text-ink"}`}>
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
        <rect width="28" height="28" rx="7" fill={light ? "#fff" : "#1f4fd1"} />
        <path d="M5 21 12 8l4 7 2-3 5 9Z" fill={light ? "#1f4fd1" : "#fff"} />
      </svg>
      AtlasTech
    </span>
  );
}

export function Tag({ level }: { level: Classification }) {
  const style = level === "public" ? "bg-public-soft text-public" : "bg-secret-soft text-secret";
  return (
    <span className={`rounded px-2 py-0.5 text-sm font-semibold ${style}`}>
      {level === "public" ? "Public" : "Confidentiel"}
    </span>
  );
}

/** Bord coloré d'une fiche : le niveau de confidentialité se voit d'un coup d'œil. */
export const edge = (level: Classification) =>
  `border-l-4 ${level === "public" ? "border-l-public" : "border-l-secret"}`;
