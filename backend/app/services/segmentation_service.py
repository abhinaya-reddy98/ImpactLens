"""Run K-Means segmentation and summarise the stored result."""
import logging

from sqlalchemy import Engine, delete, func, insert, select

from app.analytics import did, segmentation
from app.database.queries import run_query
from app.models.orm import CustomerSegment
from app.services.data_service import get_dataset

logger = logging.getLogger(__name__)


def run_and_store(engine: Engine, n_clusters: int = 5, random_state: int = 42) -> dict:
    data = get_dataset(engine)
    features = segmentation.build_features(data.periods)
    assignments, summary, score = segmentation.segment_customers(features, n_clusters, random_state)
    columns = ["customer_id", "cluster_id", "segment_label", "avg_consumption", "variability",
               "historical_usage", "campaign_response_pct"]
    with engine.begin() as conn:          # replace atomically
        conn.execute(delete(CustomerSegment))
        conn.execute(insert(CustomerSegment), assignments[columns].to_dict("records"))
    logger.info("Segmented %d customers into %d clusters", len(assignments), n_clusters)
    return {"customers_segmented": len(assignments), "n_clusters": n_clusters,
            "silhouette_score": score, "clusters": summary}


def segment_report(engine: Engine, campaign_id=None, region=None, customer_segment=None) -> dict:
    data = get_dataset(engine)
    clusters = run_query(engine, "segmentation_summary", campaign_id=campaign_id,
                         region=region, customer_segment=customer_segment)
    clusters = clusters.astype(object).where(clusters.notna(), None).to_dict("records")
    cohort = data.filtered(region, customer_segment, campaign_id)
    profiles = []
    effects = {s["segment"]: s for s in did.pooled_segment_effects(cohort)}
    for name, group in cohort.groupby("customer_segment"):
        profiles.append({**effects[name], "customers": int(len(group)),
                         "avg_consumption_kwh": float(group["avg_kwh"].mean()),
                         "participation_rate_pct": float(100 * group["is_participant"].mean())})
    with engine.connect() as conn:
        run_at = conn.execute(select(func.max(CustomerSegment.computed_at))).scalar()
    return {"behavioural_segments": clusters, "profile_segments": profiles, "computed_at": run_at}
