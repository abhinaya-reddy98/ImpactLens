"""Shared fixtures. Database tests use TEST_DATABASE_URL and skip if unreachable."""
import os

import pandas as pd
import pytest
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

import generate_data
from app.analytics.preparation import build_customer_periods
from app.api.deps import engine_dep
from app.config import ROOT_DIR
from app.database.loader import init_schema, load_csvs
from app.main import app
from app.services import data_service


@pytest.fixture(scope="session")
def dataset():
    return generate_data.generate(n_customers=1500, seed=7)


@pytest.fixture(scope="session")
def periods(dataset):
    customers, campaigns, records = dataset
    info = customers.merge(campaigns[["campaign_id", "start_date"]], on="campaign_id")
    info["is_participant"] = info["participation_status"].astype(bool)
    return build_customer_periods(records[["customer_id", "month", "consumption_kwh"]], info)


@pytest.fixture(scope="session")
def engine():
    url = (os.environ.get("TEST_DATABASE_URL")
           or dotenv_values(ROOT_DIR / ".env").get("TEST_DATABASE_URL")
           or "postgresql+psycopg://localhost:5432/impactlens_test")
    if not make_url(url).database.endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a database ending in '_test' (it is wiped).")
    eng = create_engine(url, connect_args={"connect_timeout": 3})
    try:
        eng.connect().close()
    except OperationalError as exc:
        pytest.skip(f"PostgreSQL test database unavailable: {exc.orig}")
    yield eng
    eng.dispose()


@pytest.fixture(scope="session")
def loaded_engine(engine, tmp_path_factory):
    folder = tmp_path_factory.mktemp("data")
    generate_data.write_csv(folder, n_customers=1500, seed=7)
    init_schema(engine)
    load_csvs(engine, folder)
    data_service.clear_cache()
    return engine


@pytest.fixture(scope="session")
def client(loaded_engine):
    app.dependency_overrides[engine_dep] = lambda: loaded_engine
    with TestClient(app) as test_client:
        assert test_client.post("/api/analytics/run-segmentation").status_code == 200
        yield test_client
    app.dependency_overrides.clear()


def make_periods(treatment, control, campaign="X"):
    """Build a periods frame from [(pre, post), ...] lists for known-answer tests."""
    rows = []
    for flag, pairs in ((True, treatment), (False, control)):
        for pre, post in pairs:
            rows.append({"customer_id": f"{campaign}{len(rows)}", "campaign_id": campaign,
                         "is_participant": flag, "eligible": True, "pre_kwh": float(pre),
                         "post_kwh": float(post), "delta_kwh": float(post - pre), "n_post": 6,
                         "customer_segment": "A"})
    return pd.DataFrame(rows)
