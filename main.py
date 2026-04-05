from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, Boolean, Enum, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session, relationship
from pydantic import BaseModel
from datetime import date
from typing import Optional, List
import enum

# =========================
# DATABASE SETUP
# =========================

DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# =========================
# ENUMS
# =========================

class RoleEnum(str, enum.Enum):
    viewer = "viewer"
    analyst = "analyst"
    admin = "admin"

class TransactionType(str, enum.Enum):
    income = "income"
    expense = "expense"

# =========================
# MODELS
# =========================

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    email = Column(String, unique=True)
    password = Column(String)
    role = Column(Enum(RoleEnum))
    is_active = Column(Boolean, default=True)

class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float)
    type = Column(Enum(TransactionType))
    category = Column(String)
    date = Column(Date)
    notes = Column(String)
    is_deleted = Column(Boolean, default=False)

    user = relationship("User")

Base.metadata.create_all(bind=engine)

# =========================
# SCHEMAS
# =========================

class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    role: RoleEnum

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: RoleEnum

    class Config:
        orm_mode = True

class TransactionCreate(BaseModel):
    amount: float
    type: TransactionType
    category: str
    date: date
    notes: Optional[str] = None

class TransactionOut(BaseModel):
    id: int
    amount: float
    type: TransactionType
    category: str
    date: date
    notes: Optional[str]

    class Config:
        orm_mode = True

# =========================
# APP INIT
# =========================

app = FastAPI()

# =========================
# DEPENDENCIES
# =========================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# MOCK AUTH
def get_current_user(db: Session = Depends(get_db)):
    user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=401, detail="No users found. Create admin first.")
    return user

# ROLE CHECK
def require_role(roles: List[RoleEnum]):
    def checker(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Forbidden")
        return user
    return checker

# =========================
# USER ROUTES
# =========================

@app.post("/users", response_model=UserOut)
def create_user(user: UserCreate, db: Session = Depends(get_db), current=Depends(require_role([RoleEnum.admin]))):
    db_user = User(**user.dict())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@app.get("/users", response_model=List[UserOut])
def get_users(db: Session = Depends(get_db), current=Depends(require_role([RoleEnum.admin]))):
    return db.query(User).all()

# =========================
# TRANSACTION ROUTES
# =========================

@app.post("/transactions", response_model=TransactionOut)
def create_transaction(tx: TransactionCreate, db: Session = Depends(get_db), user=Depends(require_role([RoleEnum.admin]))):
    new_tx = Transaction(**tx.dict(), user_id=user.id)
    db.add(new_tx)
    db.commit()
    db.refresh(new_tx)
    return new_tx

@app.get("/transactions", response_model=List[TransactionOut])
def get_transactions(db: Session = Depends(get_db), user=Depends(require_role([RoleEnum.viewer, RoleEnum.analyst, RoleEnum.admin]))):
    return db.query(Transaction).filter(Transaction.is_deleted == False).all()

@app.delete("/transactions/{tx_id}")
def delete_transaction(tx_id: int, db: Session = Depends(get_db), user=Depends(require_role([RoleEnum.admin]))):
    tx = db.query(Transaction).filter(Transaction.id == tx_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    tx.is_deleted = True
    db.commit()
    return {"message": "Transaction deleted"}

# =========================
# DASHBOARD APIs
# =========================

@app.get("/dashboard/summary")
def get_summary(db: Session = Depends(get_db), user=Depends(require_role([RoleEnum.analyst, RoleEnum.admin]))):
    txs = db.query(Transaction).filter(Transaction.is_deleted == False).all()

    total_income = sum(t.amount for t in txs if t.type == TransactionType.income)
    total_expense = sum(t.amount for t in txs if t.type == TransactionType.expense)

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "net_balance": total_income - total_expense
    }

@app.get("/dashboard/category-wise")
def category_summary(db: Session = Depends(get_db), user=Depends(require_role([RoleEnum.analyst, RoleEnum.admin]))):
    result = {}
    txs = db.query(Transaction).filter(Transaction.is_deleted == False).all()

    for t in txs:
        result[t.category] = result.get(t.category, 0) + t.amount

    return result

# =========================
# ROOT
# =========================

@app.get("/")
def root():
    return {"message": "Finance Backend Running"}