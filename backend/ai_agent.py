import asyncio
import json
import os
import re

POSTMORTEMS = [
    ("INC-101 festive sale: category price filter on products did full scan",
     "Composite index with equality column first, range column second."),
    ("INC-114 order tracking timeouts: orders lookup by customer_email scanned table",
     "Single-column index on the lookup column."),
    ("INC-127 payment dashboard stalls: orders filtered by city and payment_method",
     "Composite index on both filters; watch write latency."),
]


def tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z_]+", text.lower()))


def recall(sql: str) -> str:
    q = tokens(sql)
    title, fix = max(POSTMORTEMS, key=lambda p: len(q & tokens(p[0])) / len(q | tokens(p[0])))
    return f"{title.split(':')[0]}. {fix}"


def fallback(sql: str, table: str, cols: list[str]) -> dict:
    return {
        "diagnosis": f"No index covers {', '.join(cols)} on {table}, so rows are scanned. Similar: {recall(sql)}",
        "sql": f"CREATE INDEX idx_{table}_{'_'.join(cols)} ON {table}({', '.join(cols)})",
        "patch": f"--- a/repository.py\n+++ b/repository.py\n-SELECT * FROM {table} WHERE ...\n"
                 f"+SELECT id, {', '.join(cols)} FROM {table} WHERE ... LIMIT 24",
        "source": "rules",
    }


async def diagnose(sql: str, plan: str) -> dict | None:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    try:
        from google import genai

        prompt = (f"SQLite slow query: {sql}\nPlan: {plan}\nPast incident: {recall(sql)}\n"
                  'Reply with JSON keys "diagnosis", "sql" (one CREATE INDEX idx_... statement), "patch" (short diff).')
        client = genai.Client(api_key=key)
        res = await asyncio.wait_for(client.aio.models.generate_content(
            model=os.getenv("GEMINI_MODEL") or "gemini-2.5-flash", contents=prompt,
            config={"response_mime_type": "application/json"}), 8)
        data = json.loads(res.text)
        return {k: str(data[k]) for k in ("diagnosis", "sql", "patch")} | {"source": "gemini"}
    except Exception as exc:
        print(f"Gemini unavailable, using rules: {exc}")
        return None
