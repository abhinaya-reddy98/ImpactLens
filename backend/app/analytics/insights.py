"""Turn evaluation numbers into plain business language."""


def _kwh(value: float) -> str:
    return f"{value:,.0f} kWh"


def _overlap(a: dict, b: dict) -> bool:
    """True when two segments' 95% intervals (kWh) overlap."""
    return a["ci_low_kwh"] <= b["ci_high_kwh"] and b["ci_low_kwh"] <= a["ci_high_kwh"]


def build_insights(ranking: list[dict], segments: list[dict]) -> list[dict]:
    """Return [{category, title, detail}] derived only from the supplied results."""
    out: list[dict] = []

    def add(category, title, detail):
        out.append({"category": category, "title": title, "detail": detail})

    proven = [r for r in ranking if r["proven_savings"]]
    if proven:
        best = proven[0]
        add("best", f"{best['campaign_name']} is the strongest campaign",
            f"Participants saved about {best['savings_kwh']:.1f} kWh per month "
            f"({best['savings_pct']:.1f}%) compared with similar non-participants "
            f"(95% range {best['ci_low_kwh']:.1f} to {best['ci_high_kwh']:.1f} kWh), "
            f"roughly {_kwh(best['total_savings_kwh'])} in total so far.")
        for r in proven[1:]:
            if r["verdict"] == "Effective":
                add("best", f"{r['campaign_name']} also delivers",
                    f"{r['savings_pct']:.1f}% savings, ranked #{r['rank']}.")
    for r in ranking:
        if r["verdict"] in ("Inconclusive", "Significant but small", "Adverse"):
            add("weak", f"{r['campaign_name']}: {r['verdict'].lower()}",
                f"Estimated saving {r['savings_pct']:.1f}% "
                f"(adjusted p = {r['p_value_adjusted']:.3f}). {r['explanation']} "
                "Review targeting and design before spending more.")
        elif r["verdict"] == "Insufficient data":
            add("caution", f"{r['campaign_name']}: not enough data", r["explanation"])

    usable = sorted((s for s in segments if s["sufficient_data"]),
                    key=lambda s: s["savings_pct"], reverse=True)
    if usable:
        top, low = usable[0], usable[-1]
        add("segment", f"{top['segment']} customers respond most strongly",
            f"{top['savings_pct']:.1f}% average saving across campaigns, against "
            f"{low['savings_pct']:.1f}% for {low['segment']} customers. "
            + (f"{usable[1]['segment']} is close behind and the gap between the two is not "
               "statistically clear. " if len(usable) > 2 and _overlap(top, usable[1]) else "")
            + f"Consider prioritising {top['segment']} in the next enrolment drive.")
    misleading = [r for r in ranking if r.get("raw_savings_pct") is not None
                  and r.get("savings_pct") is not None
                  and abs(r["raw_savings_pct"] - r["savings_pct"]) >= 3]
    if misleading:
        r = max(misleading, key=lambda x: abs(x["raw_savings_pct"] - x["savings_pct"]))
        direction = "rose" if r["raw_savings_pct"] < 0 else "fell"
        add("method", "Simple before-and-after figures are misleading here",
            f"In {r['campaign_name']}, participants' usage {direction} "
            f"{abs(r['raw_savings_pct']):.1f}% after launch, mostly because of the season. "
            f"Against the control group the campaign effect is a "
            f"{r['savings_pct']:.1f}% saving.")
    if not out:
        add("caution", "No findings", "The current filters leave too little data to analyse.")
    return out
