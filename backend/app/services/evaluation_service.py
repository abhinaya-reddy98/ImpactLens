"""Campaign evaluation, ranking, overview and insight use cases."""
import logging

import pandas as pd
from sqlalchemy import Engine, insert

from app.analytics import did
from app.analytics.insights import build_insights
from app.analytics.ranking import rank_campaigns
from app.database.queries import run_query
from app.models.orm import CampaignEvaluationResult
from app.services.data_service import Dataset, get_dataset

logger = logging.getLogger(__name__)


class CampaignNotFound(LookupError):
    def __init__(self, campaign_id: str):
        super().__init__(f"Campaign '{campaign_id}' was not found")


def require_campaign(dataset: Dataset, campaign_id: str) -> dict:
    match = dataset.campaigns[dataset.campaigns["campaign_id"] == campaign_id]
    if match.empty:
        raise CampaignNotFound(campaign_id)
    return match.iloc[0].to_dict()


def evaluate_all(dataset: Dataset, region=None, customer_segment=None) -> dict[str, dict]:
    periods = dataset.filtered(region, customer_segment)
    return did.evaluate_campaigns(periods, dataset.campaigns["campaign_id"].tolist())


def campaign_evaluation(engine: Engine, campaign_id: str, region=None,
                        customer_segment=None) -> dict:
    data = get_dataset(engine)
    campaign = require_campaign(data, campaign_id)
    result = evaluate_all(data, region, customer_segment)[campaign_id]
    cohort = data.filtered(region, customer_segment, campaign_id)
    return {
        "campaign": campaign,
        "evaluation": result,
        "segment_effects": did.segment_effects(cohort),
        "parallel_trends": did.pre_trend_check(data.consumption, cohort),
    }


def _monthly_groups(engine: Engine, **filters) -> list[dict]:
    frame = run_query(engine, "monthly_trends", **filters)
    rows = []
    for month, group in frame.groupby("month"):
        by_flag = {bool(r.is_participant): r for r in group.itertuples()}
        t, c = by_flag.get(True), by_flag.get(False)
        readings = int(group["readings"].sum())
        total = sum(r.avg_kwh * r.readings for r in group.itertuples() if r.readings)
        t_avg = None if t is None or not t.readings else float(t.avg_kwh)
        c_avg = None if c is None or not c.readings else float(c.avg_kwh)
        stamp = pd.Timestamp(month)
        rows.append({
            "month": stamp.strftime("%Y-%m"), "treatment": t_avg, "control": c_avg,
            "overall": total / readings if readings else None,
            "gap": t_avg - c_avg if t_avg is not None and c_avg is not None else None,
            "season": {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring",
                       5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer"}.get(stamp.month, "Autumn"),
            "readings": readings,
        })
    return rows


def monthly_trends(engine: Engine, campaign_id=None, region=None, customer_segment=None) -> dict:
    data = get_dataset(engine)
    start = None
    if campaign_id:
        start = require_campaign(data, campaign_id)["start_date"].strftime("%Y-%m")
    months = _monthly_groups(engine, campaign_id=campaign_id, region=region,
                             customer_segment=customer_segment)
    seasons = []
    for season in ("Winter", "Spring", "Summer", "Autumn"):
        values = [m for m in months if m["season"] == season and m["overall"] is not None]
        if values:
            seasons.append({"season": season,
                            "avg_kwh": sum(m["overall"] * m["readings"] for m in values)
                            / sum(m["readings"] for m in values)})
    return {"months": months, "seasons": seasons, "campaign_start_month": start}


def comparison(engine: Engine, campaign_id: str, region=None, customer_segment=None) -> dict:
    data = get_dataset(engine)
    campaign = require_campaign(data, campaign_id)
    r = evaluate_all(data, region, customer_segment)[campaign_id]
    trends = monthly_trends(engine, campaign_id, region, customer_segment)
    groups = [{"group": name, "pre": r[key]["pre"]["mean"], "post": r[key]["post"]["mean"],
               "customers": r[key]["customers"]}
              for name, key in (("Treatment", "treatment"), ("Control", "control"))]
    return {"campaign": campaign, "groups": groups, "did_kwh": r["did_kwh"],
            "savings_kwh": r["savings_kwh"], "verdict": r["verdict"],
            "monthly": trends["months"], "campaign_start_month": trends["campaign_start_month"]}


def campaign_list(engine: Engine, region=None, customer_segment=None) -> list[dict]:
    frame = run_query(engine, "participation_statistics", region=region,
                      customer_segment=customer_segment)
    return frame.to_dict("records")


def ranking(engine: Engine, campaign_id=None, region=None, customer_segment=None) -> list[dict]:
    """Rank all campaigns, then optionally keep one (its rank stays comparable)."""
    data = get_dataset(engine)
    if campaign_id:
        require_campaign(data, campaign_id)
    results = evaluate_all(data, region, customer_segment)
    stats = {r["campaign_id"]: r for r in campaign_list(engine, region, customer_segment)}
    rows = []
    for cid, r in results.items():
        effects = [s for s in did.segment_effects(data.filtered(region, customer_segment, cid))
                   if s["sufficient_data"]]
        rows.append({
            "campaign_id": cid, "campaign_name": stats[cid]["campaign_name"],
            "campaign_type": stats[cid]["campaign_type"],
            "participants": int(stats[cid]["participants"]),
            "participation_rate_pct": float(stats[cid]["participation_rate_pct"]),
            "n_treatment": r["n_treatment"], "n_control": r["n_control"],
            "pre_kwh": r["treatment"]["pre"]["mean"], "post_kwh": r["treatment"]["post"]["mean"],
            "control_pre_kwh": r["control"]["pre"]["mean"],
            "control_post_kwh": r["control"]["post"]["mean"],
            "raw_savings_pct": r["treatment"]["raw_savings_pct"],
            **{k: r[k] for k in ("did_kwh", "savings_kwh", "savings_pct", "ci_low_kwh",
                                 "ci_high_kwh", "p_value_adjusted", "total_savings_kwh",
                                 "participant_post_months", "verdict", "explanation")},
            "segment_consistency": (sum(s["savings_kwh"] > 0 for s in effects) / len(effects)
                                    if effects else None),
        })
    ranked = rank_campaigns(rows)
    return [r for r in ranked if not campaign_id or r["campaign_id"] == campaign_id]


def overview(engine: Engine, campaign_id=None, region=None, customer_segment=None) -> dict:
    data = get_dataset(engine)
    rows = ranking(engine, campaign_id, region, customer_segment)
    cohort = data.filtered(region, customer_segment, campaign_id)
    measured = [r for r in rows if r["savings_kwh"] is not None]
    weight = sum(r["n_treatment"] for r in measured)

    def weighted(key):
        return sum(r[key] * r["n_treatment"] for r in measured) / weight if weight else None

    verdicts: dict[str, int] = {}
    for r in rows:
        verdicts[r["verdict"]] = verdicts.get(r["verdict"], 0) + 1
    return {
        "total_customers": int(len(cohort)),
        "total_campaigns": len(rows),
        "participants": int(cohort["is_participant"].sum()),
        "participation_rate_pct": float(100 * cohort["is_participant"].mean()) if len(cohort) else 0.0,
        "avg_savings_kwh_per_month": weighted("savings_kwh"),
        "avg_savings_pct": weighted("savings_pct"),
        "total_savings_kwh": sum(r["total_savings_kwh"] for r in measured) if measured else None,
        "proven_savings_kwh": sum(r["total_savings_kwh"] for r in measured if r["proven_savings"]),
        "excluded_customers": int((~cohort["eligible"]).sum()),
        "verdict_counts": verdicts,
        "campaigns": rows,
    }


def insights(engine: Engine, campaign_id=None, region=None, customer_segment=None) -> dict:
    data = get_dataset(engine)
    rows = ranking(engine, campaign_id, region, customer_segment)
    segments = did.pooled_segment_effects(data.filtered(region, customer_segment, campaign_id))
    return {"insights": build_insights(rows, segments), "segment_response": segments}


def run_and_store(engine: Engine) -> list[dict]:
    """Evaluate every campaign on all customers and persist an audit record."""
    data = get_dataset(engine)
    results = evaluate_all(data)
    records = []
    for cid, r in results.items():
        records.append({
            "campaign_id": cid, "n_treatment": r["n_treatment"], "n_control": r["n_control"],
            "treatment_pre": r["treatment"]["pre"]["mean"],
            "treatment_post": r["treatment"]["post"]["mean"],
            "control_pre": r["control"]["pre"]["mean"],
            "control_post": r["control"]["post"]["mean"],
            **{k: r[k] for k in ("did_kwh", "savings_kwh", "savings_pct", "ci_low_kwh",
                                 "ci_high_kwh", "p_value", "p_value_adjusted",
                                 "total_savings_kwh", "verdict")},
        })
    if records:
        with engine.begin() as conn:
            conn.execute(insert(CampaignEvaluationResult), records)
    logger.info("Stored %d campaign evaluations", len(records))
    return run_query(engine, "campaign_performance_report").to_dict("records")
