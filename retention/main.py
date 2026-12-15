"""Compare repeat purchases across fully observed acquisition cohorts."""
from datetime import date
from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

app = FastAPI(title="Repeat purchase analysis")
Identifier = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class Order(BaseModel):
    order_id: Identifier
    customer: Identifier
    purchased: date


class Batch(BaseModel):
    as_of: date
    days: int = Field(default=30, ge=1, le=365)
    orders: list[Order] = Field(min_length=1, max_length=10000)


class Cohort(BaseModel):
    month: str
    customers: int
    repeat_buyers: int
    repeat_pct: float


class Report(BaseModel):
    duplicates_removed: int
    pending_customers: int
    cohorts: list[Cohort]


@app.post("/retention")
def retention(batch: Batch) -> Report:
    orders = pd.DataFrame(o.model_dump() for o in batch.orders).drop_duplicates()
    if orders.order_id.duplicated().any():
        raise HTTPException(422, "Conflicting records for one order ID")
    if orders.purchased.max() > batch.as_of:
        raise HTTPException(422, "Purchase after reporting date")

    # One row per customer, including those who never returned.
    orders = orders.sort_values("purchased")
    groups = orders.groupby("customer")
    buyers = groups.purchased.min().to_frame("first")
    buyers["second"] = orders.loc[groups.cumcount() == 1].set_index("customer").purchased
    buyers["month"] = buyers["first"].map(lambda d: d.isoformat()[:7])
    buyers["eligible"] = buyers["first"].map(
        lambda d: (batch.as_of - d).days >= batch.days
    )
    mature = buyers.loc[buyers.eligible].copy()
    elapsed = np.array([
        (second - first).days if pd.notna(second) else np.inf
        for first, second in zip(mature["first"], mature.second)
    ])
    mature["repeat"] = elapsed <= batch.days
    summary = mature.groupby("month").repeat.agg(["size", "sum"])
    return Report(
        duplicates_removed=len(batch.orders) - len(orders),
        pending_customers=len(buyers) - len(mature),
        cohorts=[
            Cohort(month=month, customers=n, repeat_buyers=k,
                   repeat_pct=round(100 * k / n, 2))
            for month, n, k in summary.itertuples()
        ],
    )
