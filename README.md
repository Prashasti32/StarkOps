# StarkOps – Autonomous AI Database & Self-Healing Performance Engine

**StarkOps** is an AI-powered database performance monitoring and self-healing engine built with FastAPI, SQLite, and Google Gemini. It detects slow database queries, analyzes execution plans, proposes optimized indexes, applies risk-based approval, benchmarks performance, and automatically rolls back indexes when optimization does not help.

It includes **Quackit**, a demo Indian e-commerce storefront, and a real-time Admin Command Center.

**Developer:** [Prashasti32](https://github.com/Prashasti32)

## Live Demo

- **Quackit Store:** https://starkops-1.onrender.com/
- **Admin Dashboard:** https://starkops-1.onrender.com/admin
- **Backend API:** https://starkops.onrender.com
- **API Documentation:** https://starkops.onrender.com/docs

## Architecture

```text
          Quackit Store
                |
         REST + WebSocket
                |
                v
          FastAPI Backend
                |
       Query Fingerprinting
                |
        Cooldown Detection
                |
       AI Diagnosis (Gemini
             or Rules)
                |
         SQL Guardrails
                |
          Risk Evaluation
                |
        Approval / Auto-Pilot
                |
          CREATE INDEX
                |
          Benchmarking
                |
       Keep Index / Rollback
                |
                v
             SQLite
          100,000 Rows
```

## Key Features

- **Slow Query Detection:** Identifies expensive queries using query fingerprints and execution-plan analysis.
- **AI-Powered Diagnosis:** Uses Google Gemini with a rule-based fallback to analyze database performance issues.
- **SQL Guardrails:** Restricts generated SQL to allowlisted index operations and blocks destructive statements.
- **Risk-Based Auto-Pilot:** Automatically handles eligible low-risk optimizations while requiring approval for higher-risk changes.
- **Index Management:** Creates and rolls back database indexes.
- **Benchmarking:** Measures query performance before and after optimization and automatically rolls back when the optimization does not meet the configured improvement threshold.
- **Real-Time Dashboard:** Displays incidents, performance metrics, and optimization activity.
- **Traffic Simulation:** Simulates query traffic and performance incidents.
- **Quackit Storefront:** Provides a demo e-commerce interface for testing database workloads.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | SQLite |
| AI | Google Gemini API |
| Real-time communication | WebSockets |
| Frontend | React 18, TypeScript, Vite |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Deployment | Render |
| Containerization | Docker |

## Run Locally

### Prerequisites

- Python 3.11+
- Node.js 20+
- npm
- Git

### 1. Clone the repository

```powershell
git clone https://github.com/Prashasti32/StarkOps.git
cd StarkOps
```

### 2. Configure environment variables

```powershell
Copy-Item .env.example backend/.env
```

Open `backend/.env` and configure:

```env
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
SIM_SCAN_MS=1300
```

Add your own Gemini API key to enable AI-powered diagnosis. Without a key, the application uses its built-in rule-based fallback.

**Never commit your `.env` file or expose API keys.**

### 3. Set up the backend

From the project root:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend/requirements.txt
```

Start the backend:

```powershell
.\venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
```

Backend API: http://localhost:8000

API documentation: http://localhost:8000/docs

### 4. Set up the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open:

- Storefront: http://localhost:5173
- Admin Dashboard: http://localhost:5173/admin

## Configuration

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | Blank | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model used for diagnosis |
| `SIM_SCAN_MS` | `1300` | Simulated latency added to unindexed scans |

## Performance Measurement

StarkOps distinguishes actual SQLite execution time from simulated latency.

- The demo database contains approximately 100,000 seeded rows.
- SQLite execution-plan analysis identifies table scans and index usage.
- `SIM_SCAN_MS` adds simulated latency to selected unindexed query workloads.
- The dashboard displays engine execution time separately from total simulated latency.
- Benchmarking measures database operations and supports automatic rollback.
- Estimated monthly savings are illustrative calculations, not measured production cost reductions.

**Important:** Simulated latency improvements should not be interpreted as guaranteed real-world production speedups.

## Safety and Reliability

- Only allowlisted index creation and index removal operations are permitted.
- Destructive SQL statements are rejected.
- Risk evaluation controls automatic versus manual optimization.
- Index budgets limit the number of custom indexes.
- Benchmark-based rollback helps prevent ineffective optimizations.
- Generated code patches are previews only; they are not automatically applied.

## Deployment

The application is deployed using Render:

- FastAPI backend as a web service.
- React frontend as a static site.
- Frontend API configuration through `VITE_API_URL`.

The free hosting tier may spin down inactive services