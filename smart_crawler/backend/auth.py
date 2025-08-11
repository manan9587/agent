import time, logging, requests
from jose import JWTError, jwt
from fastapi.security import OAuth2PasswordBearer
from . import db as _db
from .models import User
from .config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRES_MINUTES, GOOGLE_CLIENT_ID

logger = logging.getLogger(__name__)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

def create_access_token(data: dict, expires_minutes: int = JWT_EXPIRES_MINUTES):
    to_encode = data.copy()
    expire = int(time.time()) + expires_minutes * 60
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError as e:
        logger.debug("JWT decode failed: %s", e)
        return None

def get_db():
    db = _db.SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_user_by_email(db, email: str):
    return db.query(User).filter(User.email == email).first()

def create_or_update_user_from_google(db, profile: dict):
    email = profile.get("email")
    google_id = profile.get("sub") or profile.get("id")
    name = profile.get("name")
    if not email:
        raise ValueError("Google profile missing email")
    user = get_user_by_email(db, email)
    if not user:
        user = User(email=email, name=name, google_id=google_id)
        db.add(user)
    else:
        user.name = name or user.name
        user.google_id = google_id or user.google_id
    db.commit()
    db.refresh(user)
    return user

def verify_google_id_token(id_token: str):
    try:
        resp = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": id_token}, timeout=10)
        if resp.status_code != 200:
            return None
        data = resp.json()
        if data.get("aud") != GOOGLE_CLIENT_ID:
            return None
        return data
    except Exception:
        return None
