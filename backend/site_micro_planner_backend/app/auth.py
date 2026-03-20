"""
JWT Authentication utilities for the Site Micro Planner.
Provides user registration, login, and token validation.
Also supports Firebase authentication.
"""
from fastapi import Header, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth

from app.database import SessionLocal
from app.config import settings
from app.models.user import User

# Initialize Firebase Admin SDK (uses GOOGLE_APPLICATION_CREDENTIALS env var)
try:
    firebase_admin.get_app()
except ValueError:
    # Firebase app not initialized yet - this can occur in development
    # In production, ensure GOOGLE_APPLICATION_CREDENTIALS is set
    try:
        cred_path = settings.google_application_credentials or "firebase-key.json"
        cred = credentials.Certificate(cred_path)
        options = {}
        if settings.firebase_storage_bucket:
            options["storageBucket"] = settings.firebase_storage_bucket
        firebase_admin.initialize_app(cred, options if options else None)
    except Exception:
        # Firebase credentials not available - JWT only mode
        pass

# JWT Configuration
SECRET_KEY = "site-micro-planner-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer(auto_error=False)


# Pydantic schemas for auth
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    display_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
    user: dict


class UserResponse(BaseModel):
    id: int
    email: str
    display_name: Optional[str]
    role: str


class FirebaseSync(BaseModel):
    uid: str
    email: str
    displayName: Optional[str] = None


def verify_firebase_token(token: str) -> Optional[dict]:
    """Verify a Firebase ID token and return the decoded token."""
    try:
        decoded_token = firebase_auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        print(f"Firebase token verification failed: {str(e)}")
        return None


def sync_firebase_user(db: Session, uid: str, email: str, display_name: Optional[str] = None) -> User:
    """Sync Firebase user to database or create if not exists."""
    user = db.query(User).filter(User.email == email).first()
    
    if user:
        # Update existing user
        user.firebase_uid = uid
        user.display_name = display_name or user.display_name
        user.is_active = True
        if getattr(user, "password_hash", None) is None and getattr(user, "hashed_password", None):
            user.password_hash = user.hashed_password
        if getattr(user, "hashed_password", None) is None and getattr(user, "password_hash", None):
            user.hashed_password = user.password_hash
    else:
        # Create new user from Firebase
        firebase_dummy_hash = get_password_hash("firebase-auth")
        user = User(
            email=email,
            display_name=display_name,
            firebase_uid=uid,
            is_active=True,
            hashed_password=firebase_dummy_hash,
            password_hash=firebase_dummy_hash
        )
        db.add(user)
    
    db.commit()
    db.refresh(user)
    return user


def get_db():
    """Database session dependency."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Get the current authenticated user from Firebase token or JWT token.
    Tries Firebase first, then falls back to JWT.
    """
    if not credentials:
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Please log in."
        )
    
    token = credentials.credentials
    
    # Try Firebase token first
    firebase_decoded = verify_firebase_token(token)
    if firebase_decoded:
        email = firebase_decoded.get("email")
        uid = firebase_decoded.get("uid")
        user = db.query(User).filter(User.email == email).first()
        
        if not user:
            # Create user from Firebase if doesn't exist
            user = sync_firebase_user(db, uid, email)
        
        if not user.is_active:
            raise HTTPException(
                status_code=403,
                detail="User account is deactivated."
            )
        
        return user
    
    # Fall back to JWT token
    payload = decode_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token. Please log in again."
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Invalid token payload."
        )
    
    user = db.query(User).filter(User.id == int(user_id)).first()
    
    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found."
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User account is deactivated."
        )
    
    return user


async def get_current_user_id(
    user: User = Depends(get_current_user)
) -> int:
    """Get the current user's ID."""
    return user.id


async def get_optional_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[int]:
    """
    Get user ID if authenticated, but don't require it.
    Used for endpoints that work with or without authentication.
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    payload = decode_token(token)
    
    if not payload:
        return None
    
    user_id = payload.get("sub")
    return int(user_id) if user_id else None


def register_user(db: Session, user_data: UserRegister) -> User:
    """Register a new user."""
    # Check if email already exists
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Email already registered."
        )
    
    # Create user
    new_password_hash = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        hashed_password=new_password_hash,
        password_hash=new_password_hash,
        display_name=user_data.display_name or user_data.email.split('@')[0],
        role="planner",
        is_active=True,
        created_at=datetime.now(timezone.utc)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Authenticate a user by email and password."""
    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None
    user_hashed_password = getattr(user, "hashed_password", None) or getattr(user, "password_hash", None)
    if not user_hashed_password or not verify_password(password, user_hashed_password):
        return None
    return user
