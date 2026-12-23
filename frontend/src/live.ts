import { useEffect, useState } from "react";

export const API: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export interface Incident {
  id: number; key: string; fingerprint: string; raw: string; plan: string; table: string;
  diagnosis: string; fix: string; patch: string; source: string; risk: "LOW" | "HIGH";
  status: "PENDING" | "APPLYING" | "AUTO-HEALED" | "OPTIMIZED" | "IGNORED" | "ROLLED_BACK" | "REVERTED" | "FAILED";
  hits: number; before: number; after: number; index: string;
}
export interface State {
  autopilot: boolean;
  incidents: Incident[];
  log: { time: string; sql: string; reason: string }[];
  history: { t: string; read: number; write: number }[];
  kpi: { read: number; write: number; budget: number; saved: number };
}

export async function post<T>(path: string, body?: object): Promise<T> {
  const res = await fetch(API + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body),
  });
  if (!res.ok) throw new Error((await res.json()).detail);
  return res.json();
}

export function useLive(): State | null {
  const [state, setState] = useState<State | null>(null);
  useEffect(() => {
    let ws: WebSocket, timer: number, closed = false;
    const open = () => {
      ws = new WebSocket(API.replace(/^http/, "ws") + "/ws");
      ws.onmessage = (e) => setState(JSON.parse(e.data));
      ws.onclose = () => { if (!closed) timer = window.setTimeout(open, 1500); };
    };
    open();
    return () => { closed = true; clearTimeout(timer); ws.close(); };
  }, []);
  return state;
}
