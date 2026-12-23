import { Activity } from "lucide-react";
import { useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Incident, post, useLive } from "./live";

const tone = (i: Incident) =>
  ["AUTO-HEALED", "OPTIMIZED"].includes(i.status) ? "text-ok" : i.status === "PENDING" ? "text-warn" : "text-zinc-400";
const code = "mt-1 overflow-x-auto whitespace-pre-wrap rounded border border-line bg-base p-2 font-mono text-xs";

export default function Admin() {
  const state = useLive();
  const [note, setNote] = useState("");
  const [sql, setSql] = useState("DROP TABLE orders");
  if (!state) return <p className="p-8">Connecting to StarkOps API</p>;

  const call = async (path: string, body?: object) => {
    try {
      const res = await post<{ message?: string; allowed?: boolean; reason?: string }>(path, body);
      setNote(res.message ?? (res.allowed === undefined ? "" : res.allowed ? "Statement allowed (not executed)" : `Blocked: ${res.reason}`));
    } catch (e) {
      setNote((e as Error).message);
    }
  };
  const kpis = [
    ["Avg Read Latency", `${state.kpi.read} ms`], ["Avg Write Latency (simulated)", `${state.kpi.write} ms`],
    ["Index Budget (busiest table)", `${state.kpi.budget} / 3`], ["Est. Cloud Cost Saved", `₹${state.kpi.saved.toLocaleString("en-IN")}/mo`],
  ];

  return (
    <main className="mx-auto max-w-6xl space-y-4 px-4 py-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="flex items-center gap-2 text-2xl font-semibold"><Activity className="text-ok" />StarkOps Command Center</h1>
        <div className="flex gap-2">
          <button className={`btn ${state.autopilot ? "text-ok" : "text-warn"}`} aria-pressed={state.autopilot}
            onClick={() => call("/api/autopilot", { enabled: !state.autopilot })}>
            Auto-Pilot: {state.autopilot ? "ON" : "OFF"}
          </button>
          <button className="btn" onClick={() => call("/api/spike")}>Simulate Traffic Spike</button>
        </div>
      </header>
      {note && <p role="status" className="text-sm text-warn">{note}</p>}
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {kpis.map(([label, value]) => (
          <div key={label} className="card"><p className="text-sm text-zinc-500">{label}</p><p className="font-mono text-2xl">{value}</p></div>
        ))}
      </section>
      <section className="card h-64">
        <ResponsiveContainer>
          <LineChart data={state.history}>
            <CartesianGrid stroke="#27272a" vertical={false} />
            <XAxis dataKey="t" stroke="#71717a" fontSize={11} />
            <YAxis stroke="#71717a" fontSize={11} unit="ms" width={60} />
            <Tooltip contentStyle={{ background: "#121215", border: "1px solid #27272a" }} />
            <Line name="Read" dataKey="read" stroke="#f43f5e" isAnimationActive={false} />
            <Line name="Write" dataKey="write" stroke="#10b981" isAnimationActive={false} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </section>
      <h2 className="font-semibold">Incidents</h2>
      {!state.incidents.length && <p className="text-zinc-500">No incidents. Run a preset search on the storefront or simulate a spike.</p>}
      {state.incidents.map((i) => (
        <article key={i.id} className="card space-y-2">
          <p className={`font-mono text-sm ${tone(i)}`}>
            #{i.id} {i.status}, {i.risk} risk, {i.hits} hit(s), {Math.round(i.before)}ms{i.after > 0 && ` to ${i.after}ms`}
          </p>
          <p className="text-sm">{i.diagnosis} <span className="text-zinc-500">Source: {i.source}</span></p>
          {([["Fingerprint", i.fingerprint], ["Raw SQL", i.raw], ["EXPLAIN QUERY PLAN", i.plan], ["Proposed fix", i.fix]] as const).map(([k, v]) => (
            <div key={k}><p className="text-xs text-zinc-500">{k}</p><pre className={code}>{v}</pre></div>
          ))}
          <details>
            <summary className="cursor-pointer text-sm">Backend code patch preview</summary>
            <pre className={code}>{i.patch}</pre>
          </details>
          {i.status === "PENDING" && (
            <div className="flex gap-2">
              <button className="btn text-ok" onClick={() => call(`/api/incidents/${i.id}/accept`)}>Accept &amp; Optimize</button>
              <button className="btn" onClick={() => call(`/api/incidents/${i.id}/ignore`)}>Ignore</button>
            </div>
          )}
          {["AUTO-HEALED", "OPTIMIZED"].includes(i.status) && (
            <button className="btn text-warn" onClick={() => call(`/api/incidents/${i.id}/rollback`)}>Rollback Index</button>
          )}
        </article>
      ))}
      <section className="card space-y-2">
        <h2 className="font-semibold">Security Guardrail Log</h2>
        <div className="flex gap-2">
          <input aria-label="SQL to test" className="w-full rounded border border-line bg-base px-2 font-mono text-sm" value={sql} onChange={(e) => setSql(e.target.value)} />
          <button className="btn whitespace-nowrap" onClick={() => call("/api/guardrail", { sql })}>Test statement</button>
        </div>
        {state.log.map((l, n) => (
          <p key={n} className="font-mono text-xs"><span className="text-zinc-500">{l.time}</span> <span className="text-bad">{l.reason}</span> {l.sql}</p>
        ))}
      </section>
    </main>
  );
}
