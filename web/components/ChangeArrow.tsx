/** A change as the home page writes it: an arrow for the direction, the amount, and "No change"
    when it rounds to nothing ("0 days", "0.0 points" read as errors). Shared by the market's
    figures and the region panel (critique 2026-12-03, N5), so the two read alike. The arrow
    is hidden from screen readers, which hear "up" or "down" before the amount instead. */
export function ChangeArrow({ text, year }: { text: string | null | undefined; year?: boolean }) {
  const change = (text ?? "").trim();
  if (!change) return <>—</>;
  if (!/^[+−-]/.test(change)) return <>No change</>;
  const up = change.startsWith("+");
  return <><span aria-hidden="true">{up ? "▲" : "▼"}</span><span className="visually-hidden">{up ? "up " : "down "}</span>{change.replace(/^[+−-]/, "")}{year && <small> in a year</small>}</>;
}
