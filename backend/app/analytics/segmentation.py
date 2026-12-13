"""K-Means behavioural segmentation with descriptive, data-driven labels."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURES = ["avg_consumption", "variability", "household_size",
            "historical_usage", "campaign_response_pct"]
VARIABILITY_RATIO = 1.3  # how much more variable a cluster must be to earn that label
RESPONSE_GAP = 5.0       # percentage points above the other clusters' median response
SIMILAR_USAGE = 0.10     # clusters closer than this are not separate consumption tiers


def build_features(periods: pd.DataFrame) -> pd.DataFrame:
    """One feature row per eligible customer.

    campaign_response_pct: a participant's consumption change relative to the
    average change of the same campaign's control group (positive = saved).
    Non-participants had no exposure and get 0.
    """
    data = periods[periods["eligible"]].copy()
    control_change = (data[~data["is_participant"]]
                      .groupby("campaign_id")["delta_kwh"].mean())
    expected = data["pre_kwh"] + data["campaign_id"].map(control_change).fillna(0)
    response = 100 * (expected - data["post_kwh"]) / expected.where(expected > 0)
    data["campaign_response_pct"] = response.where(data["is_participant"], 0.0).fillna(0.0)
    data["avg_consumption"] = data["avg_kwh"]
    data["historical_usage"] = data["pre_kwh"]
    return data[["customer_id", *FEATURES]].reset_index(drop=True)


def label_clusters(profile: pd.DataFrame) -> dict[int, str]:
    """Name clusters from their characteristics, never from their numbers.

    profile: index = cluster id; columns include avg_consumption, variability,
    household_size and campaign_response_pct. Behavioural traits (variability,
    campaign response) are named first; the rest are ranked by consumption.
    """
    labels: dict[int, str] = {}
    remaining = profile
    if len(remaining) > 2:
        top = remaining["variability"].idxmax()
        others = remaining["variability"].drop(top).median()
        if remaining.loc[top, "variability"] >= VARIABILITY_RATIO * others:
            labels[int(top)] = "High Variability"
            remaining = remaining.drop(top)
    if len(remaining) > 2:
        top = remaining["campaign_response_pct"].idxmax()
        others = remaining["campaign_response_pct"].drop(top).median()
        if remaining.loc[top, "campaign_response_pct"] - others >= RESPONSE_GAP:
            labels[int(top)] = "Responsive Savers"
            remaining = remaining.drop(top)

    ordered = remaining.sort_values("avg_consumption")
    # group neighbours with near-identical usage into one tier
    tiers: list[list[int]] = []
    previous = None
    for cluster, usage in ordered["avg_consumption"].items():
        if previous is not None and usage <= previous * (1 + SIMILAR_USAGE):
            tiers[-1].append(cluster)
        else:
            tiers.append([cluster])
        previous = usage
    names = {1: ["Moderate"], 2: ["Low", "High"], 3: ["Low", "Moderate", "High"],
             4: ["Low", "Moderate", "High", "Very High"]}
    k = len(tiers)
    scale = names.get(k) or [f"Tier {i} of {k}" for i in range(1, k + 1)]
    for tier, members in zip(scale, tiers):
        base = f"{tier} Consumption"
        if len(members) == 1:
            labels[int(members[0])] = base
            continue
        by_size = remaining.loc[members, "household_size"].sort_values().index
        for i, cluster in enumerate(by_size):
            suffix = ("smaller households" if i == 0 else
                      "larger households" if i == len(by_size) - 1 else f"group {i + 1}")
            labels[int(cluster)] = f"{base} ({suffix})"
    return labels


def segment_customers(features: pd.DataFrame, n_clusters: int = 5, random_state: int = 42):
    """Scale features, run K-Means and label the result.

    Returns (assignments DataFrame, profile list, silhouette score).
    """
    if not 2 <= n_clusters <= 8:
        raise ValueError("n_clusters must be between 2 and 8")
    if len(features) < max(n_clusters * 5, 10):
        raise ValueError("Not enough eligible customers for this number of clusters")
    values = features[FEATURES].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("Features contain missing or infinite values")
    # clip extreme responses so a handful of outliers cannot form their own cluster
    clipped = features[FEATURES].copy()
    clipped["campaign_response_pct"] = clipped["campaign_response_pct"].clip(-30, 30)
    scaled = StandardScaler().fit_transform(clipped)
    model = KMeans(n_clusters=n_clusters, n_init=10, random_state=random_state)
    cluster = model.fit_predict(scaled)
    profile = features[FEATURES].groupby(cluster).mean()
    labels = label_clusters(profile)
    assignments = features.copy()
    assignments["cluster_id"] = cluster
    assignments["segment_label"] = [labels[int(c)] for c in cluster]
    summary = [{"cluster_id": int(i), "segment_label": labels[int(i)],
                "customers": int((cluster == i).sum()),
                **{f: float(profile.loc[i, f]) for f in FEATURES}} for i in profile.index]
    score = silhouette_score(scaled, cluster, sample_size=min(2000, len(scaled)),
                             random_state=random_state)
    return assignments, sorted(summary, key=lambda r: r["avg_consumption"]), float(score)
