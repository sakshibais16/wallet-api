from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class AccountCreate(BaseModel):
    owner: str = Field(min_length=1, max_length=100)


class AmountIn(BaseModel):
    amount: Decimal


class AccountOut(BaseModel):
    id: int
    owner: str
    balance: Decimal
    model_config = {"from_attributes": True}


class TransactionOut(BaseModel):
    id: int
    type: str
    amount: Decimal
    balance_after: Decimal
    created_at: datetime
    model_config = {"from_attributes": True}
    