import re

COLUMNS = {
    "products": {"name", "brand", "category", "price", "rating"},
    "orders": {"customer_name", "customer_email", "product_id", "city", "payment_method", "amount"},
}
# fullmatch on these two shapes is the allowlist; stacked statements and comments cannot match
CREATE = re.compile(
    r"CREATE\s+INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?idx_\w+\s+ON\s+(products|orders)\s*"
    r"\(\s*(\w+(?:\s*,\s*\w+)*)\s*\)\s*;?", re.I)
DROP = re.compile(r"DROP\s+INDEX\s+(?:IF\s+EXISTS\s+)?idx_\w+\s*;?", re.I)
FORBIDDEN = re.compile(r"\b(DROP\s+TABLE|DELETE|UPDATE|TRUNCATE|INSERT|ALTER)\b", re.I)


def parse_create(sql: str) -> tuple[str, list[str]] | None:
    m = CREATE.fullmatch(sql.strip())
    if not m:
        return None
    table, cols = m[1].lower(), [c.strip().lower() for c in m[2].split(",")]
    return (table, cols) if set(cols) <= COLUMNS[table] else None


def violation(sql: str) -> str | None:
    if FORBIDDEN.search(sql):
        return "Destructive keyword"
    if parse_create(sql) or DROP.fullmatch(sql.strip()):
        return None
    return "Not an allowlisted index statement"


def fingerprint(sql: str) -> str:
    # literals collapse to ? so that bursts with different values share one key
    sql = re.sub(r"'(?:[^']|'')*'", "?", sql)
    sql = re.sub(r"\b\d+(?:\.\d+)?\b", "?", sql)
    return re.sub(r"\s+", " ", sql).strip().lower()
