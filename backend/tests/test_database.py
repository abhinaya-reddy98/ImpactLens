"""Schema, constraints, loader and SQL queries against a real PostgreSQL."""
import pytest
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.loader import load_csvs
from app.database.queries import load_queries, run_query
from app.models.orm import Base, Customer, EnergyConsumption

FILTERS = {"campaign_id": None, "region": None, "customer_segment": None}


def test_tables_match_orm_models(loaded_engine):
    with loaded_engine.connect() as conn:
        for name, table in Base.metadata.tables.items():
            columns = set(conn.execute(text(
                "SELECT column_name FROM information_schema.columns WHERE table_name=:t"),
                {"t": name}).scalars())
            assert columns == set(table.columns.keys()), name


def test_load_counts(loaded_engine, dataset):
    with Session(loaded_engine) as session:
        assert session.scalar(select(func.count()).select_from(Customer)) == len(dataset[0])
        assert session.scalar(select(func.count()).select_from(EnergyConsumption)) == len(dataset[2])


@pytest.mark.parametrize("sql", [
    "INSERT INTO customers VALUES ('Z1','a','b','c',0)",
    "INSERT INTO energy_consumption (customer_id, month, consumption_kwh) "
    "VALUES ('C00001','2030-01-01',-1)",
    "INSERT INTO energy_consumption (customer_id, month) VALUES ('NOBODY','2030-01-01')",
    "INSERT INTO energy_consumption (customer_id, month) VALUES ('C00001','2030-01-15')",
    "INSERT INTO campaign_participants (campaign_id, customer_id, is_participant) "
    "VALUES ('CMP01','C00001',false)",
    "UPDATE campaign_participants SET is_participant = NOT is_participant",
])
def test_constraints_reject_bad_rows(loaded_engine, sql):
    with pytest.raises(IntegrityError), loaded_engine.begin() as conn:
        conn.execute(text(sql))


def test_every_named_query_runs(loaded_engine):
    for name in load_queries():
        run_query(loaded_engine, name, **FILTERS)


def test_sql_before_after_agrees_with_pandas(loaded_engine, periods):
    frame = run_query(loaded_engine, "before_after_comparison")
    expected = (periods[periods["eligible"]]
                .groupby(["campaign_id", "is_participant"])[["pre_kwh", "post_kwh"]].mean())
    for r in frame.itertuples():
        assert r.avg_pre_kwh == pytest.approx(expected.loc[(r.campaign_id, r.is_participant), "pre_kwh"])
        assert r.avg_post_kwh == pytest.approx(expected.loc[(r.campaign_id, r.is_participant), "post_kwh"])


def test_filters_are_bound_parameters(loaded_engine):
    frame = run_query(loaded_engine, "monthly_trends",
                      **{**FILTERS, "region": "x' OR '1'='1"})
    assert frame.empty


def test_loader_requires_files(engine, tmp_path):
    with pytest.raises(FileNotFoundError):
        load_csvs(engine, tmp_path)
