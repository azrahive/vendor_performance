from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from jose import JWTError, jwt
import datetime
import uuid
from typing import List, Optional

import models, schemas, auth
from database import engine, get_db

models.Base.metadata.create_all(bind=engine)
app = FastAPI(title="Procurement System")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# --- AUTH HELPER ---
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username: str = payload.get("sub")
        if username is None: raise HTTPException(status_code=401)
    except JWTError:
        raise HTTPException(status_code=401)
    user = db.query(models.User).filter(models.User.email == username).first()
    if user is None: raise HTTPException(status_code=401)
    return user

# --- AUTH ROUTES ---
@app.post("/auth/signup")
def signup(user: schemas.UserCreate, db: Session = Depends(get_db)):
    hashed_pwd = auth.get_password_hash(user.password)
    new_user = models.User(email=user.email, hashed_password=hashed_pwd, role=user.role)
    db.add(new_user)
    db.commit()
    return new_user

@app.post("/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401)
    token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}

# --- VENDOR & SUBSCRIPTION ROUTES ---
@app.post("/vendors/profile")
def create_profile(data: schemas.VendorCreate, user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    vendor = models.Vendor(**data.dict(), user_id=user.id)
    sub = models.Subscription(plan=models.PlanType.TRIAL, end_date=datetime.datetime.utcnow() + datetime.timedelta(days=7))
    vendor.subscription = sub
    db.add(vendor)
    db.commit()
    return {"message": "Profile Created"}

@app.get("/vendors/dashboard", response_model=schemas.VendorDashboardOut)
def get_vendor_dashboard(current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    vendor = db.query(models.Vendor).filter(models.Vendor.user_id == current_user.id).first()
    if not vendor: raise HTTPException(status_code=404)
    return {
        "company_name": vendor.company_name,
        "status": vendor.status,
        "purchase_orders": vendor.purchase_orders
    }

# ==========================================
# 📦 PROCUREMENT MODULE (OFFICER TASKS)
# ==========================================

# 1. List POs (Filtering, Sorting, Pagination)
@app.get("/procurement/pos", response_model=List[schemas.POOut], tags=["Procurement"])
def list_purchase_orders(
    skip: int = 0,
    limit: int = 10,
    status: Optional[models.POStatus] = None,
    vendor_id: Optional[int] = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["procurement_officer", "admin"]:
        raise HTTPException(status_code=403, detail="Access denied")

    query = db.query(models.PurchaseOrder)
    
    # Filtering
    if status:
        query = query.filter(models.PurchaseOrder.status == status)
    if vendor_id:
        query = query.filter(models.PurchaseOrder.vendor_id == vendor_id)
    
    # Sorting (Latest first) & Pagination
    pos = query.order_by(models.PurchaseOrder.created_at.desc()).offset(skip).limit(limit).all()
    return pos

# 2. Create PO
@app.post("/procurement/pos", response_model=schemas.POOut, tags=["Procurement"])
def create_po(
    po_data: schemas.POCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["procurement_officer", "admin"]:
        raise HTTPException(status_code=403, detail="Only officers can create PO")
        
    new_po = models.PurchaseOrder(**po_data.dict(), status=models.POStatus.DRAFT)
    db.add(new_po)
    db.commit()
    db.refresh(new_po)
    return new_po

# 3. Update PO Details (Items, Qty)
@app.put("/procurement/pos/{po_id}", response_model=schemas.POOut, tags=["Procurement"])
def update_po_details(
    po_id: int,
    po_update: schemas.POUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["procurement_officer", "admin"]: raise HTTPException(status_code=403)
    
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po: raise HTTPException(status_code=404, detail="PO not found")
    
    # Only allow edits if PO is not closed/delivered
    if po.status in [models.POStatus.CLOSED, models.POStatus.DELIVERED]:
        raise HTTPException(status_code=400, detail="Cannot edit closed/delivered PO")

    for key, value in po_update.dict(exclude_unset=True).items():
        setattr(po, key, value)
    
    db.commit()
    db.refresh(po)
    return po

# 4. Change PO Status (Lifecycle Management)
@app.put("/procurement/pos/{po_id}/status", response_model=schemas.POOut, tags=["Procurement"])
def change_po_status(
    po_id: int,
    status_data: schemas.POStatusUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["procurement_officer", "admin"]: raise HTTPException(status_code=403)
    
    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po: raise HTTPException(status_code=404)
    
    po.status = status_data.status
    db.commit()
    db.refresh(po)
    return po

# 5. Add Delivery Log (Track delivery, Defects)
@app.post("/procurement/pos/{po_id}/delivery", response_model=schemas.DeliveryLogOut, tags=["Tracking"])
def add_delivery_log(
    po_id: int,
    log_data: schemas.DeliveryLogCreate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role not in ["procurement_officer", "admin"]: raise HTTPException(status_code=403)

    po = db.query(models.PurchaseOrder).filter(models.PurchaseOrder.id == po_id).first()
    if not po: raise HTTPException(status_code=404)

    # Log entry create
    new_log = models.DeliveryLog(po_id=po.id, **log_data.dict())
    
    # Optional: Auto-update PO status to DELIVERED if logic matches?
    # For now, we keep it manual or explicitly set via status API
    
    db.add(new_log)
    db.commit()
    db.refresh(new_log)
    return new_log