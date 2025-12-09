from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
import bcrypt # আমরা সরাসরি bcrypt ব্যবহার করব
import uuid 

SECRET_KEY = "CHANGE_THIS_SECRET_KEY"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# --- Password Hashing Logic (Updated for Python 3.13) ---

def verify_password(plain_password, hashed_password):
    """পাসওয়ার্ড চেক করা"""
    # bcrypt বাইট স্ট্রিং নিয়ে কাজ করে, তাই এনকোড করতে হবে
    password_byte_enc = plain_password.encode('utf-8')
    hashed_password_bytes = hashed_password.encode('utf-8')
    return bcrypt.checkpw(password_byte_enc, hashed_password_bytes)

def get_password_hash(password):
    """পাসওয়ার্ড এনক্রিপ্ট করা"""
    pwd_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    hashed_password = bcrypt.hashpw(pwd_bytes, salt)
    return hashed_password.decode('utf-8') # ডাটাবেসে স্ট্রিং হিসেবে সেভ করার জন্য ডিকোড

# --- Token Logic (Same as before) ---

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access", "jti": str(uuid.uuid4())})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh", "jti": str(uuid.uuid4())})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)