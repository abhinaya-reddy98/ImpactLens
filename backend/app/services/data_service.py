"""Load analysis inputs from PostgreSQL, cached until the data changes."""
import threading
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import Engine, func, select

from app.analytics.preparation import build_customer_periods
from app.models.orm import Campaign, CampaignParticipant, Customer, EnergyConsumption


@dataclass(frozen=True)
class Dataset:
    campaigns: pd.DataFrame
    consumption: pd.DataFrame
    periods: pd.DataFrame  # one row per customer

    def filtered(self, region: str | None = None, customer_segment: str | None = None,
                 campaign_id: str | None = None) -> pd.DataFrame:
        frame = self.periods
        for column, value in (("region", region), ("customer_segment", customer_segment),
                              ("campaign_id", campaign_id)):
            if value is not None:
                frame = frame[frame[column] == value]
        return frame


_lock = threading.Lock()
_cache: dict[str, tuple[tuple, Dataset]] = {}


def _fingerprint(engine: Engine) -> tuple:
    with engine.connect() as conn:
        return tuple(conn.execute(select(
            func.count(EnergyConsumption.id), func.max(EnergyConsumption.created_at),
            select(func.count()).select_from(Customer).scalar_subquery(),
            select(func.max(Campaign.created_at)).scalar_subquery(),
        )).one())


def _load(engine: Engine) -> Dataset:
    with engine.connect() as conn:
        campaigns = pd.read_sql(select(
            Campaign.campaign_id, Campaign.campaign_name, Campaign.campaign_type,
            Campaign.description, Campaign.start_date).order_by(Campaign.campaign_id), conn)
        customers = pd.read_sql(select(
            Customer.customer_id, Customer.customer_segment, Customer.region,
            Customer.household_type, Customer.household_size,
            CampaignParticipant.campaign_id, CampaignParticipant.is_participant,
            Campaign.start_date)
            .join(CampaignParticipant, CampaignParticipant.customer_id == Customer.customer_id)
            .join(Campaign, Campaign.campaign_id == CampaignParticipant.campaign_id)
            .order_by(Customer.customer_id), conn)
        consumption = pd.read_sql(select(
            EnergyConsumption.customer_id, EnergyConsumption.month,
            EnergyConsumption.consumption_kwh), conn)
    consumption["month"] = pd.to_datetime(consumption["month"])
    consumption["consumption_kwh"] = pd.to_numeric(consumption["consumption_kwh"])
    customers["is_participant"] = customers["is_participant"].astype(bool)
    return Dataset(campaigns, consumption, build_customer_periods(consumption, customers))


def get_dataset(engine: Engine) -> Dataset:
    key = str(engine.url)
    stamp = _fingerprint(engine)
    with _lock:
        if key not in _cache or _cache[key][0] != stamp:
            _cache[key] = (stamp, _load(engine))
        return _cache[key][1]


def clear_cache() -> None:
    with _lock:
        _cache.clear()
