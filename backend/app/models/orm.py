"""SQLAlchemy models mirroring sql/schema.sql (the schema's source of truth)."""
from datetime import date, datetime

from sqlalchemy import BigInteger, ForeignKey, Numeric, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"
    customer_id: Mapped[str] = mapped_column(primary_key=True)
    customer_segment: Mapped[str]
    region: Mapped[str]
    household_type: Mapped[str]
    household_size: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Campaign(Base):
    __tablename__ = "campaigns"
    campaign_id: Mapped[str] = mapped_column(primary_key=True)
    campaign_name: Mapped[str]
    campaign_type: Mapped[str]
    description: Mapped[str]
    start_date: Mapped[date]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CampaignParticipant(Base):
    __tablename__ = "campaign_participants"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.campaign_id"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"))
    is_participant: Mapped[bool]
    enrolled_date: Mapped[date | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class EnergyConsumption(Base):
    __tablename__ = "energy_consumption"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"))
    month: Mapped[date]
    consumption_kwh: Mapped[float | None] = mapped_column(Numeric(10, 2, asdecimal=False))
    bill_amount: Mapped[float | None] = mapped_column(Numeric(10, 2, asdecimal=False))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CustomerSegment(Base):
    __tablename__ = "customer_segments"
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.customer_id"), primary_key=True)
    cluster_id: Mapped[int]
    segment_label: Mapped[str]
    avg_consumption: Mapped[float]
    variability: Mapped[float]
    historical_usage: Mapped[float]
    campaign_response_pct: Mapped[float]
    computed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class CampaignEvaluationResult(Base):
    __tablename__ = "campaign_evaluation_results"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.campaign_id"))
    n_treatment: Mapped[int]
    n_control: Mapped[int]
    treatment_pre: Mapped[float | None]
    treatment_post: Mapped[float | None]
    control_pre: Mapped[float | None]
    control_post: Mapped[float | None]
    did_kwh: Mapped[float | None]
    savings_kwh: Mapped[float | None]
    savings_pct: Mapped[float | None]
    ci_low_kwh: Mapped[float | None]
    ci_high_kwh: Mapped[float | None]
    p_value: Mapped[float | None]
    p_value_adjusted: Mapped[float | None]
    total_savings_kwh: Mapped[float | None]
    verdict: Mapped[str]
    computed_at: Mapped[datetime] = mapped_column(server_default=func.now())
