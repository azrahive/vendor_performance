from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Enum, DateTime, Float, Text
from sqlalchemy.orm import relationship
from database import Base
import datetime
import enum

class Role(str, enum.Enum):
    ADMIN = "admin"
    OFFICER = "procurement_officer"
    VENDOR = "vendor"

class VendorStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"

class PlanType(str, enum.Enum):
    TRIAL = "trial"
    BASIC = "basic"
    PREMIUM = "premium"

class SubStatus(str, enum.Enum):
    ACTIVE = "active"
    EXPIRED = "expired"

class POStatus(str, enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    APPROVAL = "approval"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CLOSED = "closed"
    CANCELLED = "cancelled"

# ==========================================
# 2. DATABASE TABLES
# ==========================================

# --- User Table (লগিন এর জন্য) ---
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    
    # 500 Error Fix: ডিফল্ট ভ্যালু হিসেবে Role.VENDOR ব্যবহার করা হয়েছে
    role = Column(String, default="vendor") 
    is_active = Column(Boolean, default=True)

    vendor_profile = relationship("Vendor", back_populates="user", uselist=False)


# --- Vendor Profile Table (ভেন্ডর তথ্য) ---
class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    company_name = Column(String, index=True)
    contact_person = Column(String)
    contact_phone = Column(String)
    contact_email = Column(String)
    tin = Column(String)
    
    # Status Enum
    status = Column(Enum(VendorStatus), default=VendorStatus.PENDING)
    
    # Relationships
    user = relationship("User", back_populates="vendor_profile")
    documents = relationship("VendorDocument", back_populates="vendor")
    subscription = relationship("Subscription", back_populates="vendor", uselist=False)
    purchase_orders = relationship("PurchaseOrder", back_populates="vendor")
    reviews = relationship("PerformanceReview", back_populates="vendor")


# --- Vendor Documents Table (ফাইল আপলোড) ---
class VendorDocument(Base):
    __tablename__ = "vendor_documents"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    
    filename = Column(String)
    file_path = Column(String)
    document_type = Column(String)
    uploaded_at = Column(DateTime, default=datetime.datetime.utcnow)

    vendor = relationship("Vendor", back_populates="documents")


# --- Subscription Table (পেমেন্ট প্ল্যান) ---
class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    
    plan = Column(Enum(PlanType), default=PlanType.TRIAL)
    status = Column(Enum(SubStatus), default=SubStatus.ACTIVE)
    
    start_date = Column(DateTime, default=datetime.datetime.utcnow)
    end_date = Column(DateTime)
    payment_id = Column(String, nullable=True) # Payment Gateway ID

    vendor = relationship("Vendor", back_populates="subscription")


# --- Purchase Order (PO) Table (অর্ডার ম্যানেজমেন্ট) ---
class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    
    po_number = Column(String, unique=True, index=True)
    items_details = Column(Text) # JSON string হিসেবে আইটেম রাখা হবে
    total_quantity = Column(Integer)
    total_amount = Column(Float)
    
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    due_date = Column(DateTime)
    
    status = Column(Enum(POStatus), default=POStatus.DRAFT)
    
    vendor = relationship("Vendor", back_populates="purchase_orders")
    delivery_logs = relationship("DeliveryLog", back_populates="po")
    review = relationship("PerformanceReview", back_populates="po", uselist=False)


# --- Delivery Logs Table (ট্র্যাকিং এবং ডিফেক্ট) ---
class DeliveryLog(Base):
    __tablename__ = "delivery_logs"

    id = Column(Integer, primary_key=True, index=True)
    po_id = Column(Integer, ForeignKey("purchase_orders.id"))
    
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    received_by = Column(String) # অফিসার এর নাম
    qty_received = Column(Integer)
    defects_reported = Column(Integer, default=0)
    remarks = Column(Text) # লেট ডেলিভারি বা অন্য নোট
    
    po = relationship("PurchaseOrder", back_populates="delivery_logs")


class PerformanceReview(Base):
    __tablename__ = "performance_reviews"

    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"))
    po_id = Column(Integer, ForeignKey("purchase_orders.id"))
    
    quality_score = Column(Integer) # 1-10
    delivery_score = Column(Integer) # 1-10
    responsiveness_score = Column(Integer) # 1-10
    comments = Column(Text)
    reviewed_at = Column(DateTime, default=datetime.datetime.utcnow)

    vendor = relationship("Vendor", back_populates="reviews")
    po = relationship("PurchaseOrder", back_populates="review")



class TokenBlocklist(Base):
    __tablename__ = "token_blocklist"
    
    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)