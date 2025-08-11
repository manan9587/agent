from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import json

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    google_id = Column(String, unique=True, index=True, nullable=True)
    api_keys = Column(Text, default="{}")     # JSON provider->key
    social_creds = Column(Text, nullable=True)   # encrypted base64
    social_cookies = Column(Text, nullable=True) # encrypted base64
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def get_api_keys(self):
        try:
            return json.loads(self.api_keys or "{}")
        except Exception:
            return {}

    def set_api_keys(self, d):
        self.api_keys = json.dumps(d)

    def get_social_creds_raw(self):
        return self.social_creds
    def set_social_creds_raw(self, b64):
        self.social_creds = b64

    def get_social_cookies_raw(self):
        return self.social_cookies
    def set_social_cookies_raw(self, b64):
        self.social_cookies = b64
