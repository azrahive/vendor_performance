from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import enum

# --- Enums ---
class POStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    APPROVAL = "approval"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CLOSED = "closed"
    CANCELLED = "cancelled"

class PlanType(str, enum.Enum):
    TRIAL = "trial"
    BASIC = "basic"
    PREMIUM = "premium"

# --- Delivery Log Schemas ---
class DeliveryLogCreate(BaseModel):
    received_by: str
    qty_received: int
    defects_reported: int = 0
    remarks: Optional[str] = None

class DeliveryLogOut(DeliveryLogCreate):
    id: int
    timestamp: datetime
    class Config:
        orm_mode = True

# --- PO Schemas ---
class POCreate(BaseModel):
    vendor_id: int
    po_number: str
    items_details: str
    total_quantity: int
    total_amount: float
    due_date: datetime

class POUpdate(BaseModel):
    items_details: Optional[str] = None
    total_quantity: Optional[int] = None
    total_amount: Optional[float] = None
    due_date: Optional[datetime] = None

class POStatusUpdate(BaseModel):
    status: POStatus

class POOut(BaseModel):
    id: int
    po_number: str
    status: POStatus
    items_details: str
    total_quantity: int
    total_amount: float
    created_at: datetime
    due_date: Optional[datetime]
    vendor_id: int
    delivery_logs: List[DeliveryLogOut] = [] # Shows history

    class Config:
        orm_mode = True

# --- Existing Schemas ---
class PlanUpgrade(BaseModel):
    plan: PlanType
    payment_method_id: str

class VendorCreate(BaseModel):
    company_name: str
    contact_person: str
    contact_phone: str
    tin: str

class VendorDashboardOut(BaseModel):
    company_name: str
    status: str
    purchase_orders: List[POOut] = []

class UserCreate(BaseModel):
    email: str
    password: str
    role: str = "vendor"

class UserOut(BaseModel):
    id: int
    email: str
    class Config:
        orm_mode = True
        
class VendorOut(VendorCreate):
    id: int
    class Config:
        orm_mode = True