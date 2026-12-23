
import asyncio
import os
import random
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import ai_agent
import db
from guardrails import fingerprint, parse_create, violation

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
SIM_MS = float(os.getenv("SIM_SCAN_MS", "1300"))
BUDGET, COOLDOWN = 3, 30

PRESETS: dict = {}
incidents: dict[int, dict] = {}
cache: dict[str, tuple[float, int]] = {}
guard_log: deque = deque(maxlen=20)
history: deque = deque(maxlen=60)
clients: set[WebSocket] = set()
tasks: set = set()
state = {"autopilot": True, "seq": 0}
conn = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global conn
    conn = db.seed()

    email = conn.execute(
        "SELECT customer_email FROM orders WHERE id=84920"
    ).fetchone()[0]

    PRESETS.update({
        "phones": (
            "SELECT * FROM products WHERE category='Smartphones' "
            "AND price<15000 ORDER BY price LIMIT 24",
            "products",
            ["category", "price"]
        ),
        "track": (
            f"SELECT * FROM orders WHERE customer_email='{email}' LIMIT 24",
            "orders",
            ["customer_email"]
        ),
        "upi": (
            "SELECT * FROM orders WHERE city='Delhi NCR' "
            "AND payment_method='UPI' ORDER BY id DESC LIMIT 24",
            "orders",
            ["city", "payment_method"]
        ),
        "audio": (
            "SELECT * FROM products WHERE category='Audio & Wearables' "
            "AND rating>=4.5 ORDER BY rating DESC LIMIT 24",
            "products",
            ["category", "rating"]
        ),
    })

    yield
    conn.close()


app = FastAPI(title="StarkOps", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://starkops-1.onrender.com"
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)


def index_count(table: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM sqlite_master "
        "WHERE type='index' AND tbl_name=? AND name LIKE 'idx_%'",
        (table,)
    ).fetchone()[0]


def write_latency() -> float:
    start = time.perf_counter()

    conn.execute(
        "INSERT INTO orders(customer_name,customer_email,product_id,city,"
        "payment_method,amount) "
        "VALUES('probe','probe',1,'Pune','UPI',1)"
    )

    conn.rollback()
    engine = (time.perf_counter() - start) * 1000

    return round(
        engine + 4 + 1.8 * (
            index_count("orders") + index_count("products")
        ),
        2
    )


def snapshot() -> dict:
    reads = [h["read"] for h in history][-20:]

    saved = sum(
        (i["before"] - i["after"]) / 1000 * 100_000 * 0.05
        for i in incidents.values()
        if i["status"] in ("AUTO-HEALED", "OPTIMIZED")
    )

    return {
        "autopilot": state["autopilot"],
        "incidents": list(incidents.values())[::-1],
        "log": list(guard_log),
        "history": list(history),
        "kpi": {
            "read": round(sum(reads) / len(reads), 1) if reads else 0,
            "write": write_latency(),
            "budget": max(
                index_count("orders"),
                index_count("products")
            ),
            "saved": round(saved)
        }
    }


async def broadcast():
    data = snapshot()

    for ws in list(clients):
        try:
            await ws.send_json(data)
        except Exception:
            clients.discard(ws)


def spawn(coro):
    task = asyncio.create_task(coro)
    tasks.add(task)
    task.add_done_callback(tasks.discard)


def block(sql: str, reason: str):
    guard_log.appendleft({
        "time": time.strftime("%H:%M:%S"),
        "sql": sql[:300],
        "reason": reason
    })


def plan_of(sql: str) -> str:
    return " | ".join(
        r[3] for r in conn.execute("EXPLAIN QUERY PLAN " + sql)
    )


async def measure(sql: str, cols: list[str]):
    plan = plan_of(sql)

    start = time.perf_counter()
    rows = [dict(r) for r in conn.execute(sql)]
    engine = (time.perf_counter() - start) * 1000

    # 100k rows fit in page cache, so disk I/O is simulated
    # when the plan does not seek on every filter column.
    indexed = all(
        any(f"{c}{op}" in plan for op in "=<>")
        for c in cols
    )

    penalty = (
        0 if indexed or not SIM_MS
        else SIM_MS + random.uniform(-60, 60)
    )

    await asyncio.sleep(penalty / 1000)
    total = round(engine + penalty, 1)

    history.append({
        "t": time.strftime("%H:%M:%S"),
        "read": total,
        "write": write_latency()
    })

    return total, round(engine, 1), rows, plan


def risk_of(table: str, cols: list[str]) -> str:
    return (
        "LOW"
        if len(cols) == 1 and index_count(table) < BUDGET
        else "HIGH"
    )


def record(key: str, latency: float, plan: str) -> int:
    sql, table, cols = PRESETS[key]
    fp, now = fingerprint(sql), time.time()

    if fp in cache:
        seen, iid = cache[fp]

        if (
            incidents[iid]["status"] in ("PENDING", "APPLYING")
            or now - seen < COOLDOWN
        ):
            incidents[iid]["hits"] += 1
            return iid

    state["seq"] += 1
    iid = state["seq"]

    fix = ai_agent.fallback(sql, table, cols)

    incidents[iid] = {
        "id": iid,
        "key": key,
        "fingerprint": fp,
        "raw": sql,
        "plan": plan,
        "table": table,
        "diagnosis": fix["diagnosis"],
        "fix": fix["sql"],
        "patch": fix["patch"],
        "source": fix["source"],
        "risk": risk_of(table, cols),
        "status": "PENDING",
        "hits": 1,
        "before": latency,
        "after": 0,
        "index": ""
    }

    cache[fp] = (now, iid)
    spawn(triage(iid))

    return iid


async def triage(iid: int):
    inc = incidents[iid]
    ai = await ai_agent.diagnose(inc["raw"], inc["plan"])

    if ai and inc["status"] == "PENDING":
        parsed = parse_create(ai["sql"])

        if (
            violation(ai["sql"])
            or not parsed
            or parsed[0] != inc["table"]
        ):
            block(
                ai["sql"],
                violation(ai["sql"]) or "Wrong table or statement type"
            )
        else:
            table, cols = parsed

            inc.update(
                diagnosis=ai["diagnosis"],
                patch=ai["patch"],
                source="gemini",
                risk=risk_of(table, cols),
                fix=(
                    f"CREATE INDEX idx_{table}_{'_'.join(cols)} "
                    f"ON {table}({', '.join(cols)})"
                )
            )

        await broadcast()

    await asyncio.sleep(0.8)

    if (
        state["autopilot"]
        and inc["risk"] == "LOW"
        and inc["status"] == "PENDING"
    ):
        await apply(inc, "AUTO-HEALED")


async def apply(inc: dict, success: str):
    if inc["status"] != "PENDING":
        return

    sql, table, cols = PRESETS[inc["key"]]

    reason = violation(inc["fix"]) or (
        f"Index budget {BUDGET} reached"
        if index_count(table) >= BUDGET
        else None
    )

    if reason:
        block(inc["fix"], reason)
        inc["status"] = "FAILED"
        return await broadcast()

    inc["status"] = "APPLYING"
    name = inc["fix"].split()[2]

    try:
        conn.execute(inc["fix"])
        conn.commit()
    except Exception as exc:
        block(inc["fix"], str(exc))
        inc["status"] = "FAILED"
        return await broadcast()

    after = (await measure(sql, cols))[0]

    inc.update(
        after=after,
        index=name,
        status=success
    )

    if after > inc["before"] * 0.6:
        conn.execute(f"DROP INDEX IF EXISTS {name}")
        conn.commit()
        inc["status"] = "ROLLED_BACK"

    await broadcast()


@app.get("/api/search")
async def search(preset: str = "", q: str = ""):
    if preset:
        if preset not in PRESETS:
            raise HTTPException(404, "Unknown preset")

        sql, _, cols = PRESETS[preset]

        latency, engine, rows, plan = await measure(sql, cols)
        iid = record(preset, latency, plan) if latency > 400 else None

    else:
        # Search across product name, brand and category.
        search_term = q.strip()
        pattern = f"%{search_term}%"

        start = time.perf_counter()

        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT *
                FROM products
                WHERE name LIKE ?
                   OR brand LIKE ?
                   OR category LIKE ?
                LIMIT 24
                """,
                (pattern, pattern, pattern)
            )
        ]

        latency = engine = round(
            (time.perf_counter() - start) * 1000,
            1
        )
        iid = None

        history.append({
            "t": time.strftime("%H:%M:%S"),
            "read": latency,
            "write": write_latency()
        })

    await broadcast()

    return {
        "rows": rows,
        "ms": latency,
        "engine_ms": engine,
        "incident_id": iid
    }


@app.post("/api/spike")
async def spike():
    for key in ("upi", "phones", "audio", "track"):
        sql, _, cols = PRESETS[key]
        plan = plan_of(sql)

        if not all(
            any(f"{c}{op}" in plan for op in "=<>")
            for c in cols
        ):
            await asyncio.gather(
                *(search(preset=key) for _ in range(10))
            )

            return {
                "message": (
                    f"10 '{key}' queries sent; "
                    "deduplicated by fingerprint"
                )
            }

    return {
        "message": "All presets are indexed. Roll back an index to replay."
    }


class Toggle(BaseModel):
    enabled: bool


class Statement(BaseModel):
    sql: str


@app.post("/api/autopilot")
async def autopilot(body: Toggle):
    state["autopilot"] = body.enabled

    for inc in incidents.values():
        if (
            body.enabled
            and inc["status"] == "PENDING"
            and inc["risk"] == "LOW"
        ):
            spawn(apply(inc, "AUTO-HEALED"))

    await broadcast()

    return {"ok": True}


@app.post("/api/guardrail")
async def guardrail(body: Statement):
    reason = violation(body.sql)

    if reason:
        block(body.sql, reason)
        await broadcast()

    return {
        "allowed": not reason,
        "reason": reason
    }


@app.post("/api/incidents/{iid}/{action}")
async def act(iid: int, action: str):
    inc = incidents.get(iid)

    if not inc:
        raise HTTPException(404, "Unknown incident")

    if action == "accept" and inc["status"] == "PENDING":
        await apply(inc, "OPTIMIZED")

    elif action == "ignore" and inc["status"] == "PENDING":
        inc["status"] = "IGNORED"

    elif (
        action == "rollback"
        and inc["status"] in ("AUTO-HEALED", "OPTIMIZED")
    ):
        drop = f"DROP INDEX IF EXISTS {inc['index']}"

        if violation(drop):
            raise HTTPException(400, "Blocked")

        conn.execute(drop)
        conn.commit()

        inc["status"] = "REVERTED"
        cache.pop(inc["fingerprint"], None)

    else:
        raise HTTPException(
            409,
            "Action not valid for this incident"
        )

    await broadcast()

    return {"status": inc["status"]}


@app.websocket("/ws")
async def socket(ws: WebSocket):
    await ws.accept()
    clients.add(ws)

    try:
        await ws.send_json(snapshot())

        while True:
            await ws.receive_text()

    except WebSocketDisconnect:
        clients.discard(ws)
