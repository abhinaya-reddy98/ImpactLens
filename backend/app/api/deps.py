"""Shared FastAPI dependencies."""
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Query
from sqlalchemy import Engine, select

from app.database.session import get_engine
from app.models.orm import Customer


def engine_dep() -> Engine:
    return get_engine()


@dataclass
class Filters:
    region: str | None
    customer_segment: str | None


def filters_dep(region: str | None = Query(None, max_length=30),
                customer_segment: str | None = Query(None, max_length=40),
                engine: Engine = Depends(engine_dep)) -> Filters:
    """Validate filter values against what is actually in the database."""
    for value, column, name in ((region, Customer.region, "region"),
                                (customer_segment, Customer.customer_segment, "customer_segment")):
        if value is None:
            continue
        with engine.connect() as conn:
            if conn.execute(select(column).where(column == value).limit(1)).first() is None:
                raise HTTPException(422, f"Unknown {name}: '{value}'")
    return Filters(region, customer_segment)
