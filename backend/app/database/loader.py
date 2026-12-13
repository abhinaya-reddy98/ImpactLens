"""Create the schema and bulk-load the CSV files."""
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import Engine

from app.config import ROOT_DIR

logger = logging.getLogger(__name__)
SCHEMA_FILE = ROOT_DIR / "sql" / "schema.sql"


def init_schema(engine: Engine) -> None:
    """(Re)create all tables from sql/schema.sql. Destroys existing data."""
    script = SCHEMA_FILE.read_text()
    raw = engine.raw_connection()
    try:
        conn = raw.driver_connection
        conn.rollback()
        previous = conn.autocommit
        conn.autocommit = True          # the script manages its own transaction
        try:
            conn.execute(script)
        finally:
            conn.autocommit = previous
    finally:
        raw.close()


def _copy(cursor, table: str, frame: pd.DataFrame) -> None:
    columns = ", ".join(frame.columns)
    clean = frame.astype(object).where(frame.notna(), None)
    with cursor.copy(f"COPY {table} ({columns}) FROM STDIN") as copy:
        for row in clean.itertuples(index=False, name=None):
            copy.write_row(row)


def load_csvs(engine: Engine, data_dir: Path) -> dict[str, int]:
    """Replace database contents with the CSVs, in one transaction."""
    paths = {name: data_dir / f"{name}.csv"
             for name in ("customers", "campaigns", "energy_consumption")}
    missing = [str(p) for p in paths.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing data files: {', '.join(missing)}")

    customers = pd.read_csv(paths["customers"])
    campaigns = pd.read_csv(paths["campaigns"])
    records = pd.read_csv(paths["energy_consumption"],
                          usecols=["customer_id", "month", "consumption_kwh", "bill_amount"])

    participants = customers[["campaign_id", "customer_id"]].copy()
    participants["is_participant"] = customers["participation_status"].astype(bool)
    start = customers["campaign_id"].map(campaigns.set_index("campaign_id")["start_date"])
    participants["enrolled_date"] = start.where(participants["is_participant"])

    raw = engine.raw_connection()
    try:
        with raw.cursor() as cur:
            cur.execute("TRUNCATE campaign_evaluation_results, customer_segments, "
                        "energy_consumption, campaign_participants, campaigns, customers "
                        "RESTART IDENTITY")
            _copy(cur, "customers", customers[["customer_id", "customer_segment", "region",
                                               "household_type", "household_size"]])
            _copy(cur, "campaigns", campaigns)
            _copy(cur, "campaign_participants", participants)
            _copy(cur, "energy_consumption", records)
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()
    counts = {"customers": len(customers), "campaigns": len(campaigns),
              "energy_consumption": len(records)}
    logger.info("Loaded %s", counts)
    return counts
