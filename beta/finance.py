"""Fictional 12-month cash-flow model. No real money, lending, custody or market data."""
from pydantic import BaseModel, ConfigDict, Field
from typing import Annotated
Cents=Annotated[int,Field(strict=True,ge=0,le=100_000_000_000)]
Bps=Annotated[int,Field(strict=True,ge=0,le=10000)]
class Inputs(BaseModel):
    model_config=ConfigDict(extra="forbid")
    initial_cash:Cents=2_000_000
    monthly_volume:Cents=5_000_000
    growth_bps:Annotated[int,Field(strict=True,ge=-5000,le=5000)]=300
    fee_bps:Bps=400
    refund_bps:Bps=1000
    processor_bps:Bps=150
    monthly_subscriptions:Cents=49_000
    subscription_default_bps:Bps=500
    fixed_costs:Cents=300_000
    reserve_months:Annotated[int,Field(strict=True,ge=0,le=12)]=3
    months:Annotated[int,Field(strict=True,ge=1,le=36)]=12
def rate(amount,bps):
    return amount*bps//10000
def simulate(x:Inputs):
    cash=x.initial_cash
    volume=x.monthly_volume
    pending=0
    reserve=x.fixed_costs*x.reserve_months
    rows=[]
    for month in range(1,x.months+1):
        # Client money is a separate hypothetical provider ledger; one-month settlement delay.
        opening_pending=pending
        refunds=rate(opening_pending,x.refund_bps)
        successful=opening_pending-refunds
        fees=rate(successful,x.fee_bps)
        payouts=successful-fees
        pending=opening_pending+volume-refunds-payouts-fees
        if pending!=volume or pending<0: raise RuntimeError("Client ledger imbalance")
        collected=x.monthly_subscriptions-rate(x.monthly_subscriptions,x.subscription_default_bps)
        uncollected=x.monthly_subscriptions-collected
        processing=rate(volume,x.processor_bps)
        income=fees+collected
        costs=x.fixed_costs+processing
        opening_cash=cash
        cash+=income-costs
        rows.append(dict(month=month,volume=volume,client_open=opening_pending,client_end=pending,
            refunds=refunds,payouts=payouts,fee_revenue=fees,subscription_cash=collected,
            unpaid_subscriptions=uncollected,processor_cost=processing,fixed_costs=x.fixed_costs,
            income=income,costs=costs,net=income-costs,opening_cash=opening_cash,
            closing_cash=cash,reserve_target=reserve,reserve_gap=max(0,reserve-cash),
            funding_gap=max(0,-cash)))
        volume=rate(volume,10000+x.growth_bps)
    return dict(fictional=True,financial_operations_enabled=False,currency="EUR",units="cents",
        assumptions=x.model_dump(),months=rows,summary=dict(
        final_cash=cash,minimum_cash=min([x.initial_cash]+[r["closing_cash"] for r in rows]),
        peak_funding_gap=max(r["funding_gap"] for r in rows),
        first_negative_month=next((r["month"] for r in rows if r["closing_cash"]<0),None),
        first_below_reserve=0 if x.initial_cash<reserve else next((r["month"] for r in rows if r["closing_cash"]<reserve),None),
        total_income=sum(r["income"] for r in rows),total_costs=sum(r["costs"] for r in rows),
        final_client_pending=pending,reserve_target=reserve))
PRESETS={
    "base":Inputs(),
    "optimistic":Inputs(monthly_volume=10_000_000,growth_bps=500,refund_bps=500,monthly_subscriptions=98_000),
    "adverse":Inputs(monthly_volume=2_500_000,growth_bps=-500,refund_bps=3000,subscription_default_bps=2000,fixed_costs=350_000),
}
