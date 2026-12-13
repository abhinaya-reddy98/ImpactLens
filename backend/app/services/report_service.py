"""Assemble a shareable report for one campaign."""
from datetime import datetime, timezone

from sqlalchemy import Engine

from app.services.evaluation_service import campaign_evaluation

METHOD = [
    "Difference-in-Differences: (Treatment Post - Treatment Pre) - (Control Post - Control Pre), "
    "computed on per-customer monthly averages. Negative DiD means energy was saved.",
    "Welch two-sample t-test on per-customer changes; p-values are Holm-adjusted across campaigns.",
    "Customers with fewer than two readings before or after the start date are excluded.",
]
CAVEATS = [
    "Participants enrolled voluntarily, so unobserved differences may remain.",
    "DiD assumes both groups would have followed parallel trends without the campaign.",
    "Data is synthetic; findings demonstrate the method, not real-world behaviour.",
]


def campaign_report(engine: Engine, campaign_id: str, region=None, customer_segment=None) -> dict:
    detail = campaign_evaluation(engine, campaign_id, region, customer_segment)
    name, r = detail["campaign"]["campaign_name"], detail["evaluation"]
    if r["savings_kwh"] is None:
        summary = f"{name}: not enough data under the selected filters."
    else:
        summary = (
            f"{name}: {r['verdict']}. Estimated saving {r['savings_kwh']:.1f} kWh per participant "
            f"per month ({r['savings_pct']:.1f}%), based on {r['n_treatment']:,} participants and "
            f"{r['n_control']:,} controls. {r['explanation']}")
    return {"generated_at": datetime.now(timezone.utc), "summary": summary,
            "methodology": METHOD, "caveats": CAVEATS, **detail}


def to_markdown(report: dict) -> str:
    r, c = report["evaluation"], report["campaign"]

    def fmt(value, spec=".1f"):
        return "n/a" if value is None else format(value, spec)

    lines = [f"# Campaign report: {c['campaign_name']}", "",
             f"Start date: {c['start_date']}", "", report["summary"], "", "## Results", "",
             "| Group | Customers | Pre kWh | Post kWh |", "|---|---|---|---|"]
    for label, key in (("Treatment", "treatment"), ("Control", "control")):
        g = r[key]
        lines.append(f"| {label} | {g['customers']:,} | {fmt(g['pre']['mean'])} | "
                     f"{fmt(g['post']['mean'])} |")
    lines += ["", f"- DiD: {fmt(r['did_kwh'])} kWh per month",
              f"- 95% interval for savings: {fmt(r['ci_low_kwh'])} to {fmt(r['ci_high_kwh'])} kWh",
              f"- Adjusted p-value: {fmt(r['p_value_adjusted'], '.4g')}",
              f"- Total estimated savings: {fmt(r['total_savings_kwh'], ',.0f')} kWh",
              f"- Pre-trend check p-value: {fmt(report['parallel_trends']['p_value'], '.3f')}"
              + (" (WARNING: pre-campaign trends diverge; interpret with caution)"
                 if report["parallel_trends"]["looks_parallel"] is False else ""),
              "", "## Method", ""] + [f"- {m}" for m in report["methodology"]]
    lines += ["", "## Caveats", ""] + [f"- {m}" for m in report["caveats"]]
    return "\n".join(lines) + "\n"
