
import { Loader2, Search } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { API, useLive } from "./live";

interface Row {
  id: number;
  name?: string;
  brand?: string;
  category?: string;
  price?: number;
  rating?: number;
  customer_name?: string;
  city?: string;
  payment_method?: string;
  amount?: number;
}

interface Result {
  rows: Row[];
  ms: number;
  engine_ms: number;
  incident_id: number | null;
}

type Query = { preset: string } | { q: string };

const PRESETS = [
  ["phones", "Smartphones under ₹15,000"],
  ["track", "Track Order #84920"],
  ["upi", "UPI Orders in Delhi NCR"],
  ["audio", "Top Rated Audio & Wearables"],
];

const inr = (n = 0) => "₹" + n.toLocaleString("en-IN");

export default function Store() {
  const live = useLive();

  const [text, setText] = useState("");
  const [query, setQuery] = useState<Query>({ q: "" });
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const latest = useRef(0);

  async function run(next: Query) {
    const ticket = ++latest.current;

    setQuery(next);
    setBusy(true);
    setError("");

    try {
      const params = new URLSearchParams(next);
      const res = await fetch(`${API}/api/search?${params}`);

      if (!res.ok) {
        throw new Error(`Search failed: ${res.status}`);
      }

      const data: Result = await res.json();

      if (ticket === latest.current) {
        setResult(data);
      }
    } catch {
      if (ticket === latest.current) {
        setError("Search is unreachable. Please try again.");
      }
    }

    if (ticket === latest.current) {
      setBusy(false);
    }
  }

  useEffect(() => {
    run({ q: "" });
  }, []);

  const incident = live?.incidents.find(
      (i) => i.id === result?.incident_id
  );

  const waiting =
      incident?.status === "PENDING" ||
      incident?.status === "APPLYING";

  const wasWaiting = useRef(false);

  useEffect(() => {
    if (wasWaiting.current && !waiting) {
      run(query);
    }

    wasWaiting.current = !!waiting;
  }, [waiting]);

  function handleSearch(value: string) {
    setText(value);
    run({ q: value });
  }

  return (
      <main className="mx-auto max-w-5xl px-4 py-8">
        <header className="flex items-baseline justify-between">
          <h1 className="text-3xl font-semibold tracking-tight">
            Quackit
          </h1>

          {result && (
              <span
                  className={`font-mono text-sm ${
                      result.ms > 400 ? "text-bad" : "text-ok"
                  }`}
              >
            {Math.round(result.ms).toLocaleString("en-IN")}ms
            <span className="text-zinc-500">
              {" "}
              (engine {result.engine_ms}ms)
            </span>
          </span>
          )}
        </header>

        <label className="card mt-6 flex items-center gap-3">
          <Search size={18} />

          <input
              className="w-full bg-transparent outline-none"
              placeholder="Search products by name, brand or category"
              value={text}
              onChange={(e) => handleSearch(e.target.value)}
          />
        </label>

        <div className="mt-3 flex flex-wrap gap-2">
          {PRESETS.map(([key, label]) => (
              <button
                  key={key}
                  className="btn"
                  onClick={() => {
                    setText("");
                    run({ preset: key });
                  }}
              >
                {label}
              </button>
          ))}
        </div>

        {error && <p className="mt-4 text-bad">{error}</p>}

        {busy && (
            <p className="mt-4 text-zinc-500">
              Searching...
            </p>
        )}

        <ul className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {result?.rows.map((r) => (
              <li key={r.id} className="card">
                <p className="font-semibold">
                  {r.name ?? `Order #${r.id}`}
                </p>

                <p className="text-sm text-zinc-500">
                  {r.name
                      ? `${r.brand ?? "Brand unavailable"}${
                          r.category ? ` • ${r.category}` : ""
                      }${
                          r.rating != null ? ` • Rated ${r.rating}` : ""
                      }`
                      : `${r.customer_name ?? ""}, ${r.city ?? ""}, ${
                          r.payment_method ?? ""
                      }`}
                </p>

                <p className="mt-2 font-mono">
                  {inr(r.price ?? r.amount)}
                </p>
              </li>
          ))}
        </ul>

        {!busy && result?.rows.length === 0 && (
            <p className="mt-6 text-zinc-500">
              No matches found. Try another product or brand.
            </p>
        )}

        {waiting && incident?.risk === "HIGH" && (
            <div
                role="status"
                className="fixed inset-0 grid place-content-center justify-items-center gap-4 bg-base/95 p-6 text-center"
            >
              <Loader2 className="text-warn motion-safe:animate-spin" />

              <p>
                Optimizing search performance for your request,
                please wait...
              </p>

              <button
                  className="btn"
                  onClick={() => {
                    setResult(null);
                    run({ q: text });
                  }}
              >
                Back to store
              </button>
            </div>
        )}
      </main>
  );
}
