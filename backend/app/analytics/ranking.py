"""Rank campaigns with a transparent composite score."""

WEIGHTS = {"conservative_savings": 0.35, "percentage_reduction": 0.25,
           "significance": 0.20, "participation": 0.10, "segment_consistency": 0.10}


def rank_campaigns(rows: list[dict]) -> list[dict]:
    """Rank campaigns.

    Each row needs: campaign_id, ci_low_kwh, savings_pct, savings_kwh,
    p_value_adjusted, participation_rate_pct, segment_consistency, verdict.

    Using the LOWER confidence bound penalises small, noisy samples. Campaigns
    with proven positive savings always rank above those without.
    """
    def positive(value):
        return max(value or 0.0, 0.0)

    top_low = max((positive(r["ci_low_kwh"]) for r in rows), default=0)
    top_pct = max((positive(r["savings_pct"]) for r in rows), default=0)
    top_part = max((positive(r["participation_rate_pct"]) for r in rows), default=0)
    ranked = []
    for r in rows:
        proven = r["verdict"] in ("Effective", "Significant but small")
        parts = {
            "conservative_savings": positive(r["ci_low_kwh"]) / top_low if top_low else 0,
            "percentage_reduction": positive(r["savings_pct"]) / top_pct if top_pct else 0,
            "significance": 1.0 if proven else 0.0,
            "participation": positive(r["participation_rate_pct"]) / top_part if top_part else 0,
            "segment_consistency": r.get("segment_consistency") or 0.0,
        }
        score = 100 * sum(WEIGHTS[k] * v for k, v in parts.items())
        ranked.append({**r, "score": round(score, 1), "proven_savings": proven})
    ranked.sort(key=lambda r: (not r["proven_savings"], -r["score"], r["campaign_id"]))
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return ranked
