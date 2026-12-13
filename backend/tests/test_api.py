import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.api.deps import engine_dep
from app.main import app

GET_ENDPOINTS = [
    "/health", "/api/customers", "/api/campaigns", "/api/filters",
    "/api/campaigns/CMP01/evaluation", "/api/campaigns/CMP01/comparison",
    "/api/analytics/overview", "/api/analytics/monthly-trends",
    "/api/analytics/customer-segments", "/api/analytics/campaign-ranking",
    "/api/analytics/insights", "/api/reports/campaign/CMP01", "/docs", "/openapi.json",
]


@pytest.mark.parametrize("url", GET_ENDPOINTS)
def test_get_endpoints_succeed(client, url):
    assert client.get(url).status_code == 200


def test_overview_is_consistent(client):
    body = client.get("/api/analytics/overview").json()
    assert body["total_customers"] == 1500 and body["total_campaigns"] == 5
    assert body["participation_rate_pct"] == pytest.approx(100 * body["participants"] / 1500)
    assert body["total_savings_kwh"] == pytest.approx(
        sum(c["total_savings_kwh"] for c in body["campaigns"]))


def test_filters_narrow_results(client):
    all_rows = client.get("/api/customers").json()["total"]
    north = client.get("/api/customers", params={"region": "North"}).json()
    assert 0 < north["total"] < all_rows
    assert {c["region"] for c in north["items"]} == {"North"}
    one = client.get("/api/analytics/overview",
                     params={"campaign_id": "CMP02", "region": "North"}).json()
    assert one["total_campaigns"] == 1 and one["total_customers"] < 1500 / 4


def test_pagination(client):
    first = client.get("/api/customers?page_size=5").json()["items"]
    second = client.get("/api/customers?page_size=5&page=2").json()["items"]
    assert len(first) == 5 and first[-1]["customer_id"] < second[0]["customer_id"]
    assert client.get("/api/customers?page=9999").json()["items"] == []


def test_comparison_did_matches_groups(client):
    body = client.get("/api/campaigns/CMP03/comparison").json()
    t, c = body["groups"]
    assert body["did_kwh"] == pytest.approx((t["post"] - t["pre"]) - (c["post"] - c["pre"]))
    assert len(body["monthly"]) == 12 and body["campaign_start_month"] == "2025-04"


@pytest.mark.parametrize("url", [
    "/api/campaigns/NOPE/evaluation", "/api/campaigns/NOPE/comparison",
    "/api/reports/campaign/NOPE", "/api/analytics/overview?campaign_id=NOPE",
    "/api/analytics/monthly-trends?campaign_id=NOPE",
    "/api/analytics/campaign-ranking?campaign_id=NOPE"])
def test_unknown_campaign_is_404(client, url):
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("url", [
    "/api/customers?page=0", "/api/customers?page_size=1000", "/api/customers?participant=maybe",
    "/api/analytics/overview?region=Atlantis", "/api/campaigns?customer_segment=Robots",
    "/api/reports/campaign/CMP01?format=pdf"])
def test_invalid_input_is_422(client, url):
    assert client.get(url).status_code == 422


@pytest.mark.parametrize("body", [{"n_clusters": 1}, {"n_clusters": "x"},
                                  {"random_state": -1}, {"surprise": 1}])
def test_invalid_segmentation_body(client, body):
    assert client.post("/api/analytics/run-segmentation", json=body).status_code == 422


def test_run_segmentation_and_read_back(client):
    result = client.post("/api/analytics/run-segmentation", json={"n_clusters": 4}).json()
    report = client.get("/api/analytics/customer-segments").json()
    assert sum(s["customers"] for s in report["behavioural_segments"]) == result["customers_segmented"]
    assert len(report["behavioural_segments"]) == 4
    assert len(report["profile_segments"]) == 5


def test_run_evaluation_persists(client):
    rows = client.post("/api/analytics/run-evaluation").json()
    assert len(rows) == 5 and all(r["verdict"] for r in rows)


def test_markdown_report_download(client):
    response = client.get("/api/reports/campaign/CMP02?format=markdown")
    assert response.headers["content-type"].startswith("text/markdown")
    assert "attachment" in response.headers["content-disposition"]
    assert "# Campaign report: Smart Thermostat Adoption" in response.text


def test_database_down_returns_503():
    broken = create_engine("postgresql+psycopg://nobody@127.0.0.1:1/none",
                           connect_args={"connect_timeout": 2})
    previous = app.dependency_overrides.get(engine_dep)
    app.dependency_overrides[engine_dep] = lambda: broken
    try:
        with TestClient(app) as test_client:
            assert test_client.get("/health").status_code == 503
            assert test_client.get("/api/analytics/overview").status_code == 503
    finally:
        if previous:
            app.dependency_overrides[engine_dep] = previous
        else:
            app.dependency_overrides.pop(engine_dep)
