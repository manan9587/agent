from cryptography.fernet import Fernet
from .config import ENCRYPTION_KEY
import logging
logger = logging.getLogger(__name__)

def _get_fernet():
    key = ENCRYPTION_KEY
    if not key:
        key = Fernet.generate_key().decode()
        logger.warning("ENCRYPTION_KEY not set; created ephemeral key for development (not for production).")
    if isinstance(key, str):
        key_b = key.encode()
    else:
        key_b = key
    return Fernet(key_b)

def encrypt_dict(obj):
    import json
    f = _get_fernet()
    token = f.encrypt(json.dumps(obj).encode())
    return token

def decrypt_bytes(token):
    import json
    f = _get_fernet()
    try:
        plain = f.decrypt(token)
        return json.loads(plain.decode())
    except Exception as e:
        logger.exception("decrypt_bytes failed: %s", e)
        return {}
