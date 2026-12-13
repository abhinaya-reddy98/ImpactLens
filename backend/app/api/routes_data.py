"""Health, customers, campaigns and filter options."""
import logging

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import Filters, engine_dep, filters_dep
from app.models.orm import (Campaign, CampaignParticipant, Customer, CustomerSegment,
                            EnergyConsumption)
from app.schemas import schemas
from app.services import evaluation_service as ev

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=schemas.Health, tags=["system"])
def health(response: Response, engine: Engine = Depends(engine_dep)):
    """200 when the API can read its tables, otherwise 503."""
    try:
        with engine.connect() as conn:
            conn.execute(select(Customer.customer_id).limit(1))
    except SQLAlchemyError as exc:
        logger.warning("Health check failed: %s", exc.__class__.__name__)
        response.status_code = 503
        return {"status": "degraded", "database": "unavailable"}
    return {"status": "ok", "database": "connected"}


@router.get("/api/customers", response_model=schemas.CustomerPage, tags=["customers"])
def customers(page: int = Query(1, ge=1, le=100_000), page_size: int = Query(25, ge=1, le=200),
              campaign_id: str | None = Query(None, max_length=12),
              participant: bool | None = None,
              filters: Filters = Depends(filters_dep), engine: Engine = Depends(engine_dep)):
    conditions = []
    if filters.region:
        conditions.append(Customer.region == filters.region)
    if filters.customer_segment:
        conditions.append(Customer.customer_segment == filters.customer_segment)
    if campaign_id:
        conditions.append(CampaignParticipant.campaign_id == campaign_id)
    if participant is not None:
        conditions.append(CampaignParticipant.is_participant == participant)
    base = (select(Customer, CampaignParticipant, CustomerSegment.segment_label)
            .join(CampaignParticipant, CampaignParticipant.customer_id == Customer.customer_id)
            .outerjoin(CustomerSegment, CustomerSegment.customer_id == Customer.customer_id)
            .where(*conditions))
    with engine.connect() as conn:
        total = conn.execute(select(func.count()).select_from(base.subquery())).scalar_one()
        ids = base.order_by(Customer.customer_id).limit(page_size).offset((page - 1) * page_size)
        rows = conn.execute(ids.with_only_columns(
            Customer.customer_id, Customer.customer_segment, Customer.region,
            Customer.household_type, Customer.household_size, CampaignParticipant.campaign_id,
            CampaignParticipant.is_participant,
            CustomerSegment.segment_label.label("behavioural_segment"))).mappings().all()
        usage = {u.customer_id: u for u in conn.execute(
            select(EnergyConsumption.customer_id,
                   func.avg(EnergyConsumption.consumption_kwh).label("kwh"),
                   func.avg(EnergyConsumption.bill_amount).label("bill"))
            .where(EnergyConsumption.customer_id.in_([r["customer_id"] for r in rows]))
            .group_by(EnergyConsumption.customer_id))}
    items = []
    for r in rows:
        u = usage.get(r["customer_id"])
        items.append({**r,
                      "avg_monthly_consumption_kwh": None if not u or u.kwh is None else float(u.kwh),
                      "average_monthly_bill": None if not u or u.bill is None else float(u.bill)})
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/api/campaigns", response_model=list[schemas.CampaignStats], tags=["campaigns"])
def campaigns(filters: Filters = Depends(filters_dep), engine: Engine = Depends(engine_dep)):
    return ev.campaign_list(engine, filters.region, filters.customer_segment)


@router.get("/api/filters", response_model=schemas.FilterOptions, tags=["system"])
def filter_options(engine: Engine = Depends(engine_dep)):
    with engine.connect() as conn:
        campaigns_ = conn.execute(select(
            Campaign.campaign_id, Campaign.campaign_name, Campaign.campaign_type,
            Campaign.description, Campaign.start_date).order_by(Campaign.campaign_id)
        ).mappings().all()
        regions = conn.scalars(select(Customer.region).distinct().order_by(Customer.region)).all()
        segments = conn.scalars(select(Customer.customer_segment).distinct()
                                .order_by(Customer.customer_segment)).all()
    return {"campaigns": campaigns_, "regions": regions, "customer_segments": segments}
