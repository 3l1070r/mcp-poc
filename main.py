#!/usr/bin/env python3
import json
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
from enum import Enum
import uuid
import uvicorn
import os

from dotenv import load_dotenv

load_dotenv()

# Pydantic Models
class ChargeStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ChargeBase(BaseModel):
    amount: float = Field(..., gt=0, description="Charge amount")
    currency: str = Field(..., min_length=3, max_length=3, description="ISO currency code")
    description: Optional[str] = Field(None, max_length=255)
    customer_email: str = Field(..., description="Customer email")
    
class ChargeCreate(ChargeBase):
    pass

class ChargeUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    description: Optional[str] = Field(None, max_length=255)
    status: Optional[ChargeStatus] = None

class Charge(ChargeBase):
    id: str = Field(..., description="Unique charge ID")
    status: ChargeStatus = ChargeStatus.PENDING
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Storage setup - SQLite only
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///charges.db")
charges_db = {}

# Validate SQLite URL
if not DATABASE_URL.startswith("sqlite"):
    raise ValueError(f"Only SQLite databases are supported. Got: {DATABASE_URL}")

def init_db():
    conn = sqlite3.connect(DATABASE_URL.replace("sqlite:///", ""))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS charges (
            id TEXT PRIMARY KEY,
            data TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def save_charge(charge_id: str, charge: Charge):
    conn = sqlite3.connect(DATABASE_URL.replace("sqlite:///", ""))
    conn.execute(
        "INSERT OR REPLACE INTO charges (id, data) VALUES (?, ?)",
        (charge_id, charge.json())
    )
    conn.commit()
    conn.close()

def load_charges():
    conn = sqlite3.connect(DATABASE_URL.replace("sqlite:///", ""))
    cursor = conn.execute("SELECT id, data FROM charges")
    for row in cursor:
        charge_data = json.loads(row[1])
        charges_db[row[0]] = Charge(**charge_data)
    conn.close()

def delete_charge_db(charge_id: str):
    conn = sqlite3.connect(DATABASE_URL.replace("sqlite:///", ""))
    conn.execute("DELETE FROM charges WHERE id = ?", (charge_id,))
    conn.commit()
    conn.close()

# Initialize database
init_db()
load_charges()

# FastAPI app
app = FastAPI(
    title="Charges API",
    description="CRUD API for charge management with MCP",
    version="1.0.0"
)

def generate_id() -> str:
    return str(uuid.uuid4())

def get_charge(charge_id: str) -> Charge:
    if charge_id not in charges_db:
        raise HTTPException(status_code=404, detail="Charge not found")
    return charges_db[charge_id]

def persist_charge(charge_id: str, charge: Charge):
    charges_db[charge_id] = charge
    try:
        save_charge(charge_id, charge)
    except Exception as e:
        print(f"Error saving charge: {e}")
        raise HTTPException(status_code=500, detail="Database error")

def remove_charge(charge_id: str):
    if charge_id in charges_db:
        del charges_db[charge_id]
        try:
            delete_charge_db(charge_id)
        except Exception as e:
            print(f"Error deleting charge: {e}")
            raise HTTPException(status_code=500, detail="Database error")

# CRUD Endpoints
@app.post("/charges", response_model=Charge, status_code=201)
async def create_charge(charge: ChargeCreate):
    """Create a new charge"""
    charge_id = generate_id()
    now = datetime.now(timezone.utc)
    
    new_charge = Charge(
        id=charge_id,
        amount=charge.amount,
        currency=charge.currency.upper(),
        description=charge.description,
        customer_email=charge.customer_email,
        status=ChargeStatus.PENDING,
        created_at=now,
        updated_at=now
    )
    
    persist_charge(charge_id, new_charge)
    
    return new_charge

@app.get("/charges", response_model=List[Charge])
async def list_charges(skip: int = 0, limit: int = 100):
    """List all charges with pagination"""
    all_charges = list(charges_db.values())
    
    return all_charges[skip:skip + limit]

@app.get("/charges/{charge_id}", response_model=Charge)
async def get_charge_by_id(charge_id: str):
    """Get a charge by ID"""
    return get_charge(charge_id)

@app.put("/charges/{charge_id}", response_model=Charge)
async def update_charge(charge_id: str, charge_update: ChargeUpdate):
    """Update an existing charge"""
    existing_charge = get_charge(charge_id)
    
    update_data = charge_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        if field == "currency" and value:
            value = value.upper()
        setattr(existing_charge, field, value)
    
    existing_charge.updated_at = datetime.now(timezone.utc)
    
    persist_charge(charge_id, existing_charge)
    
    return existing_charge

@app.delete("/charges/{charge_id}")
async def delete_charge(charge_id: str):
    """Delete a charge"""
    if charge_id not in charges_db:
        raise HTTPException(status_code=404, detail="Charge not found")
    
    remove_charge(charge_id)
    
    return {"message": "Charge deleted successfully"}

@app.get("/charges/status/{status}", response_model=List[Charge])
async def get_charges_by_status(status: ChargeStatus):
    """Get charges by status"""
    filtered_charges = [
        charge for charge in charges_db.values() 
        if charge.status == status
    ]
    
    return filtered_charges

@app.patch("/charges/{charge_id}/status", response_model=Charge)
async def update_charge_status(charge_id: str, status: ChargeStatus):
    """Update only the status of a charge"""
    existing_charge = get_charge(charge_id)
    existing_charge.status = status
    existing_charge.updated_at = datetime.now(timezone.utc)
    
    persist_charge(charge_id, existing_charge)
    
    return existing_charge

@app.get("/")
async def root():
    """Health check endpoint"""
    return {"message": "Charges API is running", "storage": "SQLite", "database": DATABASE_URL}

if __name__ == "__main__":
    print("Charges API is running...")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
