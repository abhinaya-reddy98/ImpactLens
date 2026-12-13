"""Turn monthly readings into one row per customer with pre and post averages."""
import numpy as np
import pandas as pd

MIN_MONTHS = 2  # readings required in each period for a customer to be analysed


def build_customer_periods(consumption: pd.DataFrame, customers: pd.DataFrame,
                           min_months: int = MIN_MONTHS) -> pd.DataFrame:
    """Aggregate readings into per-customer features.

    consumption: customer_id, month, consumption_kwh
    customers: one row per customer with campaign_id, start_date, is_participant, ...
    Missing readings are ignored; customers with too few readings in either
    period are flagged eligible=False (never imputed).
    """
    data = consumption.merge(customers[["customer_id", "start_date"]], on="customer_id")
    data["month"] = pd.to_datetime(data["month"])
    data["consumption_kwh"] = pd.to_numeric(data["consumption_kwh"])
    post = data["month"] >= pd.to_datetime(data["start_date"])
    data["pre_value"] = data["consumption_kwh"].where(~post)
    data["post_value"] = data["consumption_kwh"].where(post)
    grouped = data.groupby("customer_id").agg(
        pre_kwh=("pre_value", "mean"), post_kwh=("post_value", "mean"),
        n_pre=("pre_value", "count"), n_post=("post_value", "count"),
        avg_kwh=("consumption_kwh", "mean"), std_kwh=("consumption_kwh", "std"),
    ).reset_index()
    out = customers.merge(grouped, on="customer_id", how="left")
    out[["n_pre", "n_post"]] = out[["n_pre", "n_post"]].fillna(0).astype(int)
    out["variability"] = (out["std_kwh"] / out["avg_kwh"].replace(0, np.nan)).fillna(0.0)
    out["eligible"] = (out["n_pre"] >= min_months) & (out["n_post"] >= min_months)
    out["delta_kwh"] = out["post_kwh"] - out["pre_kwh"]
    return out
