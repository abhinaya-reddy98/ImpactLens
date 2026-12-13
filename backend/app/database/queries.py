"""Run the named queries stored in sql/analytics_queries.sql."""
import re
from functools import lru_cache

import pandas as pd
from sqlalchemy import Engine, text

from app.config import ROOT_DIR

QUERY_FILE = ROOT_DIR / "sql" / "analytics_queries.sql"


@lru_cache
def load_queries() -> dict[str, str]:
    parts = re.split(r"^-- name: (\w+)\s*$", QUERY_FILE.read_text(), flags=re.MULTILINE)
    return {name: body.strip().rstrip(";") for name, body in zip(parts[1::2], parts[2::2])}


def run_query(engine: Engine, name: str, **params) -> pd.DataFrame:
    """Execute a named query with bound (injection-safe) parameters."""
    with engine.connect() as conn:
        result = conn.execute(text(load_queries()[name]), params)
        return pd.DataFrame(result.fetchall(), columns=list(result.keys()))
