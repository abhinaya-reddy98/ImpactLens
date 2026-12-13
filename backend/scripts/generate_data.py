"""Generate a reproducible synthetic electricity-consumption dataset.

The "true" campaign effects live here so that tests can confirm the analysis
recovers them. The analytics code never reads them.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 5000
MONTHS = pd.date_range("2025-01-01", periods=12, freq="MS")
DATA_DIR = Path(__file__).resolve().parents[2] / "data"

# (id, name, type, description, start, true fractional reduction, uptake)
CAMPAIGNS = [
    ("CMP01", "Energy Saving Awareness Program", "Awareness",
     "Monthly tips, usage reports and neighbour comparisons.", "2025-05-01", 0.004, 0.55),
    ("CMP02", "Smart Thermostat Adoption", "Smart Thermostat",
     "Subsidised smart thermostats with scheduling support.", "2025-06-01", 0.070, 0.42),
    ("CMP03", "Efficient Appliance Replacement", "Appliance Replacement",
     "Rebates for replacing old appliances with efficient models.", "2025-04-01", 0.095, 0.32),
    ("CMP04", "Peak Hour Reduction Challenge", "Peak Reduction",
     "Incentives for shifting and trimming peak-hour usage.", "2025-07-01", 0.028, 0.48),
    ("CMP05", "Community Conservation Program", "Conservation",
     "Coaching and goal setting for household conservation.", "2025-06-01", 0.045, 0.45),
]

# name: (share, base multiplier, uptake multiplier, response multiplier)
SEGMENTS = {
    "Eco Conscious": (0.18, 0.90, 1.30, 1.35),
    "Tech Adopter": (0.17, 1.02, 1.15, 1.15),
    "Budget Focused": (0.25, 0.92, 1.00, 1.05),
    "Comfort Seeker": (0.22, 1.18, 0.85, 0.80),
    "Traditional": (0.18, 1.00, 0.70, 0.55),
}
# name: (share, summer weight, winter weight, tariff per kWh)
REGIONS = {
    "North": (0.20, 0.6, 1.5, 0.17),
    "South": (0.24, 1.5, 0.5, 0.14),
    "East": (0.19, 1.0, 1.0, 0.16),
    "West": (0.21, 0.9, 0.8, 0.18),
    "Central": (0.16, 1.2, 1.1, 0.15),
}
HOUSEHOLD_TYPES = {"Apartment": (0.35, 0.72), "Townhouse": (0.22, 0.95),
                   "Detached House": (0.30, 1.28), "Condo": (0.13, 0.82)}
SUMMER = np.array([0, 0, 0, 0, .03, .12, .22, .21, .08, 0, 0, 0])
WINTER = np.array([.20, .13, .02, 0, 0, 0, 0, 0, 0, 0, .03, .16])
SHOULDER = np.array([0, 0, -.01, -.08, -.06, 0, 0, 0, 0, -.07, -.02, 0])


def campaigns_frame() -> pd.DataFrame:
    """Public campaign metadata (without the hidden true effects)."""
    cols = ["campaign_id", "campaign_name", "campaign_type", "description", "start_date"]
    return pd.DataFrame([c[:5] for c in CAMPAIGNS], columns=cols)


def generate(n_customers: int = N_CUSTOMERS, seed: int = SEED):
    """Return (customers, campaigns, monthly records) as DataFrames."""
    if n_customers < len(CAMPAIGNS) * 2:
        raise ValueError(f"n_customers must be at least {len(CAMPAIGNS) * 2}")
    rng = np.random.default_rng(seed)
    n, m = n_customers, len(MONTHS)

    def pick(table):
        names = np.array(list(table))
        probs = np.array([v[0] for v in table.values()])
        return rng.choice(names, size=n, p=probs / probs.sum())

    segment, region, htype = pick(SEGMENTS), pick(REGIONS), pick(HOUSEHOLD_TYPES)
    size = rng.choice(np.arange(1, 7), size=n, p=[.18, .31, .20, .18, .09, .04])
    base = (330 * (0.62 + 0.15 * size)
            * np.array([HOUSEHOLD_TYPES[h][1] for h in htype])
            * np.array([SEGMENTS[s][1] for s in segment])
            * rng.lognormal(0, 0.18, n))

    cohort = rng.permutation(np.arange(n) % len(CAMPAIGNS))
    uptake = (np.array([CAMPAIGNS[c][6] for c in cohort])
              * np.array([SEGMENTS[s][2] for s in segment])
              * np.clip((base / np.median(base)) ** 0.15, 0.85, 1.15))  # mild self-selection
    participant = rng.random(n) < np.clip(uptake, 0.05, 0.9)

    volatile = rng.random(n) < 0.12
    sensitivity = np.where(volatile, rng.uniform(1.7, 2.6, n), rng.uniform(0.6, 1.3, n))
    noise_sd = np.where(volatile, 0.17, 0.055)
    summer_w = np.array([REGIONS[r][1] for r in region]) * sensitivity
    winter_w = np.array([REGIONS[r][2] for r in region]) * sensitivity
    season = 1 + np.outer(summer_w, SUMMER) + np.outer(winter_w, WINTER) + SHOULDER

    drift = rng.normal(0, 0.022, n)                  # personal before/after change
    common = 1 + rng.normal(0, 0.012, m)             # shocks shared by everyone
    true_effect = np.array([CAMPAIGNS[c][5] for c in cohort])
    response = np.array([SEGMENTS[s][3] for s in segment])
    effect_i = true_effect * response * np.clip(rng.normal(1, 0.55, n), -0.4, 2.4)
    start_idx = np.array([MONTHS.get_loc(pd.Timestamp(CAMPAIGNS[c][4])) for c in cohort])
    since = np.arange(m)[None, :] - start_idx[:, None]
    after = since >= 0
    ramp = np.where(since == 0, 0.6, 1.0) * after    # first month is partial

    kwh = (base[:, None] * season * common
           * (1 + drift[:, None] * after)
           * (1 - effect_i[:, None] * participant[:, None] * ramp)
           * np.clip(1 + rng.normal(0, 1, (n, m)) * noise_sd[:, None], 0.35, None))
    kwh = np.round(kwh, 2)
    tariff = np.array([REGIONS[r][3] for r in region])
    bill = np.round(12 + kwh * tariff[:, None] * rng.normal(1, 0.015, (n, m)), 2)

    missing_read = rng.random((n, m)) < 0.015        # row present, reading NULL
    absent = rng.random((n, m)) < 0.008              # row never delivered
    kwh = np.where(missing_read, np.nan, kwh)
    bill = np.where(missing_read, np.nan, bill)

    ids = np.array([f"C{i:05d}" for i in range(1, n + 1)])
    campaign_ids = np.array([CAMPAIGNS[c][0] for c in cohort])
    observed = np.where(absent, np.nan, kwh)
    pre = pd.DataFrame(np.where(~after, observed, np.nan)).mean(axis=1).round(2).to_numpy()
    post = pd.DataFrame(np.where(after, observed, np.nan)).mean(axis=1).round(2).to_numpy()
    avg_bill = pd.DataFrame(np.where(absent, np.nan, bill)).mean(axis=1).round(2).to_numpy()

    customers = pd.DataFrame({
        "customer_id": ids, "customer_segment": segment, "region": region,
        "household_type": htype, "household_size": size, "campaign_id": campaign_ids,
        "participation_status": participant.astype(int),
        "pre_campaign_consumption_kwh": pre, "post_campaign_consumption_kwh": post,
        "average_monthly_bill": avg_bill,
    })
    rep = np.repeat(np.arange(n), m)
    records = customers.iloc[rep].reset_index(drop=True)
    records.insert(1, "month", np.tile(MONTHS.strftime("%Y-%m-%d"), n))
    records.insert(2, "consumption_kwh", kwh.ravel())
    records.insert(3, "bill_amount", bill.ravel())
    starts = {c[0]: c[4] for c in CAMPAIGNS}
    records["campaign_start_date"] = records["campaign_id"].map(starts)
    records = records[~absent.ravel()].reset_index(drop=True)
    return customers, campaigns_frame(), records


def write_csv(out_dir: Path = DATA_DIR, n_customers: int = N_CUSTOMERS, seed: int = SEED):
    """Generate the dataset and write the three CSV files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    customers, campaigns, records = generate(n_customers, seed)
    customers.to_csv(out_dir / "customers.csv", index=False)
    campaigns.to_csv(out_dir / "campaigns.csv", index=False)
    records.to_csv(out_dir / "energy_consumption.csv", index=False)
    return customers, campaigns, records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=N_CUSTOMERS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    customers, campaigns, records = write_csv(args.out, args.customers, args.seed)
    print(f"Wrote {len(customers):,} customers, {len(campaigns)} campaigns, "
          f"{len(records):,} monthly records to {args.out}")


if __name__ == "__main__":
    main()
