"""Campaign evaluation: treatment vs control with Difference-in-Differences."""
import numpy as np
import pandas as pd
from scipy.stats import norm

from app.analytics import calculations as calc
from app.analytics import statistics as st

MIN_GROUP = 30                 # smallest group for which a verdict is given
PRACTICAL_THRESHOLD_PCT = 2.0  # savings below this are commercially marginal


def _group_summary(group: pd.DataFrame) -> dict:
    pre, post = st.describe(group["pre_kwh"]), st.describe(group["post_kwh"])
    has = pre["n"] > 0
    return {
        "customers": int(len(group)), "pre": pre, "post": post,
        "change_kwh": post["mean"] - pre["mean"] if has else None,
        "raw_savings_kwh": calc.absolute_savings(pre["mean"], post["mean"]) if has else None,
        "raw_savings_pct": calc.percentage_savings(pre["mean"], post["mean"]) if has else None,
    }


def evaluate(periods: pd.DataFrame) -> dict:
    """Evaluate one campaign cohort (rows from build_customer_periods)."""
    eligible = periods[periods["eligible"]]
    treatment = eligible[eligible["is_participant"]]
    control = eligible[~eligible["is_participant"]]
    t, c = _group_summary(treatment), _group_summary(control)

    did = savings = savings_pct = total = None
    ci_low = ci_high = None
    test = st.welch_difference(treatment["delta_kwh"], control["delta_kwh"])
    if len(treatment) and len(control):
        did = calc.difference_in_differences(t["pre"]["mean"], t["post"]["mean"],
                                             c["pre"]["mean"], c["post"]["mean"])
        savings = -did
        # what participants would have used had they changed like the control group
        counterfactual = t["pre"]["mean"] + c["change_kwh"]
        savings_pct = 100 * savings / counterfactual if counterfactual > 0 else None
        total = savings * float(treatment["n_post"].sum())
        if test["ci_low"] is not None:          # flip sign: DiD -> savings
            ci_low, ci_high = -test["ci_high"], -test["ci_low"]

    return {
        "n_treatment": int(len(treatment)), "n_control": int(len(control)),
        "n_excluded": int(len(periods) - len(eligible)),
        "treatment": t, "control": c,
        "did_kwh": did, "savings_kwh": savings, "savings_pct": savings_pct,
        "ci_low_kwh": ci_low, "ci_high_kwh": ci_high,
        "total_savings_kwh": total,
        "participant_post_months": int(treatment["n_post"].sum()),
        "p_value": test["p_value"], "p_value_adjusted": test["p_value"],
        "cohens_d": test["cohens_d"],
        "mann_whitney_p_value": st.mann_whitney_p(treatment["delta_kwh"], control["delta_kwh"]),
        "baseline_test": st.welch_difference(treatment["pre_kwh"], control["pre_kwh"]),
        "post_test": st.welch_difference(treatment["post_kwh"], control["post_kwh"]),
        "paired_treatment": st.paired_tests(treatment["pre_kwh"], treatment["post_kwh"]),
        "paired_control": st.paired_tests(control["pre_kwh"], control["post_kwh"]),
    }


def classify(result: dict) -> tuple[str, str]:
    """Return (verdict, plain-language explanation). Uses the adjusted p-value."""
    if (min(result["n_treatment"], result["n_control"]) < MIN_GROUP
            or result["p_value_adjusted"] is None):
        return ("Insufficient data",
                f"Fewer than {MIN_GROUP} customers in a group; no reliable conclusion.")
    pct, p = result["savings_pct"], result["p_value_adjusted"]
    if p >= st.ALPHA:
        return ("Inconclusive",
                "The difference from the control group could plausibly be chance.")
    if result["savings_kwh"] <= 0:
        return ("Adverse", "Participants used significantly more than comparable non-participants.")
    if pct < PRACTICAL_THRESHOLD_PCT:
        return ("Significant but small",
                f"A real effect, but below the {PRACTICAL_THRESHOLD_PCT:.0f}% practical threshold.")
    return ("Effective", "Savings are statistically significant and practically meaningful.")


def evaluate_campaigns(periods: pd.DataFrame, campaign_ids: list[str]) -> dict[str, dict]:
    """Evaluate each campaign, Holm-adjust the p-values across them, add verdicts."""
    results = {cid: evaluate(periods[periods["campaign_id"] == cid]) for cid in campaign_ids}
    adjusted = st.holm_adjust([results[c]["p_value"] for c in campaign_ids])
    for cid, p_adj in zip(campaign_ids, adjusted):
        results[cid]["p_value_adjusted"] = p_adj
        results[cid]["verdict"], results[cid]["explanation"] = classify(results[cid])
    return results


def segment_effects(periods: pd.DataFrame, by: str = "customer_segment",
                    min_group: int = MIN_GROUP) -> list[dict]:
    """DiD within each value of a pre-campaign attribute."""
    rows = []
    for name, group in periods.groupby(by, sort=True):
        r = evaluate(group)
        enough = min(r["n_treatment"], r["n_control"]) >= min_group
        rows.append({
            "segment": str(name), "n_treatment": r["n_treatment"], "n_control": r["n_control"],
            **{k: (r[k] if enough else None) for k in
               ("savings_kwh", "savings_pct", "ci_low_kwh", "ci_high_kwh", "p_value")},
            "sufficient_data": bool(enough),
        })
    return rows


def pre_trend_check(monthly: pd.DataFrame, periods: pd.DataFrame) -> dict:
    """Test the parallel-trends assumption using pre-campaign months only.

    Fits a slope (kWh per month) to each customer's pre-period readings and
    compares average slopes between treatment and control with Welch's test.
    """
    info = periods[["customer_id", "start_date", "is_participant"]]
    data = monthly.merge(info, on="customer_id").dropna(subset=["consumption_kwh"])
    data = data[pd.to_datetime(data["month"]) < pd.to_datetime(data["start_date"])]
    empty = {"slope_difference": None, "p_value": None, "looks_parallel": None}
    if data.empty:
        return empty
    month = pd.to_datetime(data["month"])
    data = data.assign(x=(month.dt.year * 12 + month.dt.month).astype(float),
                       y=data["consumption_kwh"].astype(float))
    ids = data.groupby("customer_id")
    dx = data["x"] - ids["x"].transform("mean")
    dy = data["y"] - ids["y"].transform("mean")
    num = (dx * dy).groupby(data["customer_id"]).sum()
    den = (dx * dx).groupby(data["customer_id"]).sum()
    slopes = (num / den.replace(0, np.nan)).dropna()
    flag = ids["is_participant"].first().loc[slopes.index].astype(bool)
    test = st.welch_difference(slopes[flag], slopes[~flag])
    if test["p_value"] is None:
        return empty
    return {"slope_difference": test["difference"], "p_value": test["p_value"],
            "looks_parallel": bool(test["p_value"] >= st.ALPHA)}


def pooled_segment_effects(periods: pd.DataFrame, by: str = "customer_segment") -> list[dict]:
    """Segment effect across campaigns, without mixing cohorts.

    DiD is computed inside each campaign x segment cell and the cells are then
    averaged, weighted by participants. Pooling raw rows would confound the
    result with campaigns' different start dates and enrolment rates.
    """
    rows = []
    for name, group in periods.groupby(by, sort=True):
        cells = []
        for _, cohort in group.groupby("campaign_id"):
            r = evaluate(cohort)
            if min(r["n_treatment"], r["n_control"]) >= 10 and r["ci_low_kwh"] is not None:
                se = st.welch_difference(
                    cohort[cohort["eligible"] & cohort["is_participant"]]["delta_kwh"],
                    cohort[cohort["eligible"] & ~cohort["is_participant"]]["delta_kwh"])["std_error"]
                if se is not None and r["savings_pct"] is not None:
                    cells.append((r, se))
        n_t = sum(c[0]["n_treatment"] for c in cells)
        n_c = sum(c[0]["n_control"] for c in cells)
        row = {"segment": str(name), "n_treatment": n_t, "n_control": n_c,
               "savings_kwh": None, "savings_pct": None, "ci_low_kwh": None,
               "ci_high_kwh": None, "p_value": None, "sufficient_data": False}
        if cells and min(n_t, n_c) >= MIN_GROUP:
            w = np.array([c[0]["n_treatment"] / n_t for c in cells])
            kwh = float(np.dot(w, [c[0]["savings_kwh"] for c in cells]))
            se = float(np.sqrt(np.dot(w ** 2, [c[1] ** 2 for c in cells])))
            row.update(savings_kwh=kwh,
                       savings_pct=float(np.dot(w, [c[0]["savings_pct"] for c in cells])),
                       ci_low_kwh=kwh - 1.96 * se, ci_high_kwh=kwh + 1.96 * se,
                       p_value=float(2 * norm.sf(abs(kwh / se))) if se > 0 else None,
                       sufficient_data=True)
        rows.append(row)
    return rows
