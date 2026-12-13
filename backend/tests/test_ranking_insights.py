from app.analytics.insights import build_insights
from app.analytics.ranking import rank_campaigns


def row(cid, low, pct, verdict, part=40.0):
    return {"campaign_id": cid, "campaign_name": cid, "ci_low_kwh": low, "savings_pct": pct,
            "savings_kwh": pct * 4, "participation_rate_pct": part, "segment_consistency": 1.0,
            "verdict": verdict, "p_value_adjusted": 0.01, "total_savings_kwh": 1000,
            "ci_high_kwh": low + 10, "raw_savings_pct": pct, "explanation": "", "rank": 0}


def test_noisy_large_percentage_does_not_win():
    ranked = rank_campaigns([row("noisy", -5, 20, "Inconclusive"),
                             row("solid", 15, 5, "Effective")])
    assert [r["campaign_id"] for r in ranked] == ["solid", "noisy"]
    assert [r["rank"] for r in ranked] == [1, 2]


def test_empty_ranking_and_insights():
    assert rank_campaigns([]) == []
    assert build_insights([], [])[0]["category"] == "caution"


def test_overlapping_segments_are_not_declared_a_clear_winner():
    def seg(name, pct, low, high):
        return {"segment": name, "savings_pct": pct, "ci_low_kwh": low, "ci_high_kwh": high,
                "sufficient_data": True}

    close = build_insights([], [seg("A", 6, 15, 25), seg("B", 5, 16, 26), seg("C", 1, 0, 5)])
    clear = build_insights([], [seg("A", 9, 30, 40), seg("B", 5, 16, 26), seg("C", 1, 0, 5)])
    assert "not statistically clear" in close[0]["detail"]
    assert "not statistically clear" not in clear[0]["detail"]


def test_insights_use_supplied_numbers():
    ranked = rank_campaigns([row("Alpha", 15, 5, "Effective"),
                             row("Beta", -2, 0.5, "Inconclusive")])
    text = " ".join(i["title"] + i["detail"] for i in build_insights(ranked, []))
    assert "Alpha is the strongest" in text and "Beta: inconclusive" in text
