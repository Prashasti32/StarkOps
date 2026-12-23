
import re

COLUMNS = {
    "products": {"name", "brand", "category", "price", "rating"},
    "orders": {
        "id",
        "customer_name",
        "customer_email",
        "product_id",
        "city",
        "payment_method",
        "amount",
    },
}

CREATE = re.compile(
    r"CREATE\s+INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"idx_\w+\s+ON\s+(products|orders)\s*\((.*?)\)\s*;?",
    re.I | re.S,
)

DROP = re.compile(
    r"DROP\s+INDEX\s+(?:IF\s+EXISTS\s+)?idx_\w+\s*;?",
    re.I,
)

FORBIDDEN = re.compile(
    r"\b(DROP\s+TABLE|DELETE|UPDATE|TRUNCATE|INSERT|ALTER)\b",
    re.I,
)


def parse_create(sql: str) -> tuple[str, list[str]] | None:
    m = CREATE.fullmatch(sql.strip())

    if not m:
        return None

    table = m.group(1).lower()
    raw_cols = m.group(2).split(",")
    cols = []

    for item in raw_cols:
        col_match = re.fullmatch(
            r"\s*(\w+)(?:\s+(?:ASC|DESC))?\s*",
            item,
            re.I,
        )

        if not col_match:
            return None

        cols.append(col_match.group(1).lower())

    if not cols or len(cols) != len(set(cols)):
        return None

    if not set(cols) <= COLUMNS[table]:
        return None

    return table, cols


def violation(sql: str) -> str | None:
    if FORBIDDEN.search(sql):
        return "Destructive keyword"

    if parse_create(sql) or DROP.fullmatch(sql.strip()):
        return None

    return "Not an allowlisted index statement"


def fingerprint(sql: str) -> str:
    sql = re.sub(r"'(?:[^']|'')*'", "?", sql)
    sql = re.sub(r"\b\d+(?:\.\d+)?\b", "?", sql)
    return re.sub(r"\s+", " ", sql).strip().lower()
