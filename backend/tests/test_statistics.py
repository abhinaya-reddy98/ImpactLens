import numpy as np
import pytest
from scipy import stats

from app.analytics import did
from app.analytics import statistics as st
from conftest import make_periods


def test_describe_known_values():
    d = st.describe([2, 4, 4, 4, 5, 5, 7, 9])
    assert d["mean"] == 5 and d["median"] == 4.5
    assert d["std"] == pytest.approx(np.sqrt(32 / 7))
    half = stats.t.ppf(0.975, 7) * d["std"] / np.sqrt(8)
    assert d["ci_low"] == pytest.approx(5 - half) and d["ci_high"] == pytest.approx(5 + half)


@pytest.mark.parametrize("values", [[], [np.nan], [3]])
def test_describe_small_samples(values):
    assert st.describe(values)["ci_low"] is None


def test_welch_matches_scipy():
    rng = np.random.default_rng(0)
    a, b = rng.normal(5, 2, 80), rng.normal(4, 6, 120)
    ours, ref = st.welch_difference(a, b), stats.ttest_ind(a, b, equal_var=False)
    assert ours["p_value"] == pytest.approx(ref.pvalue)
    ci = ref.confidence_interval()
    assert (ours["ci_low"], ours["ci_high"]) == pytest.approx((ci.low, ci.high))


def test_paired_tests_detect_shift():
    pre = np.arange(100, 140, dtype=float)
    post = pre - 5 + np.tile([0.5, -0.5], 20)
    out = st.paired_tests(pre, post)
    assert out["mean_change"] == pytest.approx(-5)
    assert out["paired_t_p_value"] < 1e-6 and out["wilcoxon_p_value"] < 1e-6


def test_identical_values_do_not_crash():
    assert st.paired_tests([1, 1, 1], [1, 1, 1])["paired_t_p_value"] is None
    assert st.welch_difference([1, 1], [1, 1])["p_value"] is None


def test_holm_adjustment():
    assert st.holm_adjust([0.01, 0.04, 0.03, None]) == [
        pytest.approx(0.03), pytest.approx(0.06), pytest.approx(0.06), None]


def test_significant_is_not_the_same_as_practical():
    rng = np.random.default_rng(3)
    base = rng.normal(500, 50, 4000)
    treatment = [(x, x - 3 + rng.normal(0, 5)) for x in base[:2000]]   # 0.6% saving
    control = [(x, x + rng.normal(0, 5)) for x in base[2000:]]
    result = did.evaluate(make_periods(treatment, control))
    assert result["p_value"] < 0.001
    assert did.classify(result)[0] == "Significant but small"


def test_adverse_verdict():
    rng = np.random.default_rng(4)
    result = did.evaluate(make_periods(
        [(500, 540 + rng.normal(0, 5)) for _ in range(50)],
        [(500, 500 + rng.normal(0, 5)) for _ in range(50)]))
    assert did.classify(result)[0] == "Adverse"


def test_parallel_trend_check(dataset, periods):
    records = dataset[2][["customer_id", "month", "consumption_kwh"]]
    out = did.pre_trend_check(records, periods[periods["campaign_id"] == "CMP02"])
    assert 0 <= out["p_value"] <= 1


def test_segment_effects_flag_small_groups(periods):
    small = periods[periods["campaign_id"] == "CMP01"].head(20)
    assert all(not r["sufficient_data"] and r["savings_kwh"] is None
               for r in did.segment_effects(small))


def test_pooled_segments_are_positive_overall(periods):
    rows = did.pooled_segment_effects(periods)
    assert len(rows) == 5 and sum(r["savings_kwh"] > 0 for r in rows if r["sufficient_data"]) >= 3
