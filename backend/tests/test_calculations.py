import numpy as np
import pandas as pd
import pytest

from app.analytics import calculations as calc
from app.analytics import did
from app.analytics.preparation import build_customer_periods
from conftest import make_periods


def test_absolute_and_percentage_savings():
    assert calc.absolute_savings(500, 450) == 50
    assert calc.percentage_savings(500, 450) == pytest.approx(10.0)
    assert calc.percentage_savings(400, 440) == pytest.approx(-10.0)


@pytest.mark.parametrize("pre,post", [(0, 10), (-5, 1), (None, 1), (10, None)])
def test_percentage_savings_undefined(pre, post):
    assert calc.percentage_savings(pre, post) is None


@pytest.mark.parametrize("args,expected", [
    ((500, 450, 500, 500), -50),   # saving
    ((500, 560, 500, 600), -40),   # both rose (season) but participants rose less
    ((500, 480, 500, 450), 30),    # both fell but participants fell less: adverse
    ((500, 500, 500, 500), 0),
])
def test_did_known_values(args, expected):
    assert calc.difference_in_differences(*args) == expected


def test_evaluate_known_cohort():
    result = did.evaluate(make_periods([(100, 90), (200, 190)], [(100, 104), (200, 204)]))
    assert result["did_kwh"] == pytest.approx(-14)
    assert result["savings_kwh"] == pytest.approx(14)
    assert result["savings_pct"] == pytest.approx(100 * 14 / 154)  # counterfactual 150 + 4
    assert result["total_savings_kwh"] == pytest.approx(14 * 12)
    assert result["treatment"]["raw_savings_pct"] == pytest.approx(100 * 10 / 150)


def test_did_matches_independent_regression(periods):
    """The DiD must equal the interaction term of y ~ treat + post + treat*post."""
    cohort = periods[(periods["campaign_id"] == "CMP02") & periods["eligible"]]
    treat = np.tile(cohort["is_participant"].to_numpy(float), 2)
    post = np.repeat([0.0, 1.0], len(cohort))
    y = np.concatenate([cohort["pre_kwh"], cohort["post_kwh"]])
    X = np.column_stack([np.ones_like(y), treat, post, treat * post])
    coefficient = np.linalg.lstsq(X, y, rcond=None)[0][3]
    assert did.evaluate(cohort)["did_kwh"] == pytest.approx(coefficient)


def test_estimates_recover_planted_effects():
    """On the full dataset, estimates should be close to the generator's true effects."""
    import generate_data
    customers, campaigns, records = generate_data.generate()
    info = customers.merge(campaigns[["campaign_id", "start_date"]], on="campaign_id")
    info["is_participant"] = info["participation_status"].astype(bool)
    frame = build_customer_periods(records[["customer_id", "month", "consumption_kwh"]], info)
    results = did.evaluate_campaigns(frame, list(campaigns["campaign_id"]))
    assert results["CMP01"]["savings_pct"] < 2
    assert 5 < results["CMP02"]["savings_pct"] < 9
    assert 7 < results["CMP03"]["savings_pct"] < 12
    assert results["CMP01"]["verdict"] == "Inconclusive"
    assert results["CMP03"]["verdict"] == "Effective"


def test_periods_split_on_start_date_and_skip_missing():
    consumption = pd.DataFrame({
        "customer_id": ["A"] * 5,
        "month": ["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01", "2025-05-01"],
        "consumption_kwh": [100, None, 300, 50, 70]})
    customers = pd.DataFrame({"customer_id": ["A", "B"], "start_date": ["2025-04-01"] * 2})
    out = build_customer_periods(consumption, customers).set_index("customer_id")
    assert out.loc["A", "pre_kwh"] == 200 and out.loc["A", "post_kwh"] == 60
    assert out.loc["A", "n_pre"] == 2 and bool(out.loc["A", "eligible"])
    assert not out.loc["B", "eligible"]


def test_empty_control_group_gives_no_estimate():
    result = did.evaluate(make_periods([(100, 90), (110, 95)], []))
    assert result["did_kwh"] is None and result["p_value"] is None
    assert did.classify(result)[0] == "Insufficient data"
