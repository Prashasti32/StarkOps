# StarkOps

Self-healing SQLite performance engine: detects slow queries, proposes an index, gates it by risk, benchmarks it and rolls it back if it does not help.
Ships with Quackit, a demo Indian e-commerce storefront. By [Prashasti32](https://github.com/Prashasti32).

```
 Quackit (/)          Command Center (/admin)
      |    REST + WebSocket   |
      +-----------+-----------+
                  v
   FastAPI: fingerprint -> cooldown -> diagnose (Gemini | rules)
                  |
          SQL allowlist -> risk gate -> CREATE INDEX -> benchmark -> keep | drop
                  v
            SQLite (100,000 rows)
```

## Run locally (Python 3.11+, Node 20+)

```powershell
copy .env.example .env          # macOS/Linux: cp
cd backend
python -m venv venv
venv\Scripts\activate           # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --port 8000
```

Second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and http://localhost:5173/admin. Or run `docker compose up --build`.

## Configuration (`.env`)

| Key | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | blank | Blank uses the built-in rules |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Deprecated by Google; switch to `gemini-3.5-flash` if calls fail |
| `SIM_SCAN_MS` | `1300` | Simulated disk I/O added to unindexed scans |

## What is measured and what is modelled

- 100k rows fit in memory, so real scans take milliseconds. `SIM_SCAN_MS` adds latency when the query plan does not seek on every filter column. The UI shows engine time beside the total. At `0` no preset crosses the slow threshold.
- Write latency is a real rolled-back insert plus 4ms and 1.8ms per custom index.
- Cost saved assumes 100,000 calls a month per healed query at ₹0.05 per compute-second.
- Code patches are previews and are never applied.
- State is in memory and the database is reseeded on every start.
- There is no authentication. Do not expose this to a public network.
