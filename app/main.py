from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import SessionLocal

app = FastAPI(title="Wallet API")

MAX_AMOUNT = Decimal("1000000.00")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_account_or_404(db: Session, account_id: int) -> models.Account:
    account = db.get(models.Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account


def validate_amount(amount: Decimal) -> None:
    if not amount.is_finite():
        raise HTTPException(status_code=400, detail="Invalid amount")
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
    if amount.as_tuple().exponent < -2:
        raise HTTPException(status_code=400, detail="Amount can have at most 2 decimal places")
    if amount > MAX_AMOUNT:
        raise HTTPException(status_code=400, detail="Amount exceeds the maximum limit")


@app.post("/accounts", response_model=schemas.AccountOut, status_code=201)
def create_account(body: schemas.AccountCreate, db: Session = Depends(get_db)):
    account = models.Account(owner=body.owner, balance=Decimal("0.00"))
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@app.get("/accounts/{account_id}", response_model=schemas.AccountOut)
def get_account(account_id: int, db: Session = Depends(get_db)):
    return get_account_or_404(db, account_id)


@app.post("/accounts/{account_id}/deposit", response_model=schemas.AccountOut)
def deposit(account_id: int, body: schemas.AmountIn, db: Session = Depends(get_db)):
    account = get_account_or_404(db, account_id)
    validate_amount(body.amount)

    account.balance += body.amount
    db.add(models.Transaction(
        account_id=account.id,
        type="deposit",
        amount=body.amount,
        balance_after=account.balance,
    ))
    db.commit()
    db.refresh(account)
    return account


@app.post("/accounts/{account_id}/withdraw", response_model=schemas.AccountOut)
def withdraw(account_id: int, body: schemas.AmountIn, db: Session = Depends(get_db)):
    account = get_account_or_404(db, account_id)
    validate_amount(body.amount)

    if account.balance < body.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")

    account.balance -= body.amount
    db.add(models.Transaction(
        account_id=account.id,
        type="withdraw",
        amount=body.amount,
        balance_after=account.balance,
    ))
    db.commit()
    db.refresh(account)
    return account


@app.get("/accounts/{account_id}/transactions", response_model=list[schemas.TransactionOut])
def get_transactions(account_id: int, db: Session = Depends(get_db)):
    get_account_or_404(db, account_id)
    return (
        db.query(models.Transaction)
        .filter(models.Transaction.account_id == account_id)
        .order_by(models.Transaction.id)
        .all()
    )
