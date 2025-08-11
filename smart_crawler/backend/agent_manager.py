"""
Orchestrator that runs tasks and streams logs/frames to an asyncio queue per session.
"""

import base64, logging, asyncio
from typing import Optional, Dict, Any
from urllib.parse import urlparse
from .browser_controller import BrowserController, BrowserControllerError
from .encrypt_utils import decrypt_bytes, encrypt_dict
from .config import SOCIAL_DOMAINS
from .db import SessionLocal
from .models import User

logger = logging.getLogger(__name__)

# session_queues: mapping session_id -> asyncio.Queue
session_queues: Dict[str, asyncio.Queue] = {}

def _extract_first_url(text: str) -> Optional[str]:
    import re
    m = re.search(r'(https?://[^\s]+)', text)
    return m.group(1) if m else None

def _is_social_url(url: str):
    if not url:
        return False, None
    p = urlparse(url)
    host = p.netloc.lower()
    for d in SOCIAL_DOMAINS:
        if d in host:
            return True, d
    return False, None

def _send_session_message(session_id: str, message: Dict[str, Any]):
    loop = asyncio.get_event_loop()
    q = session_queues.get(session_id)
    if q:
        asyncio.run_coroutine_threadsafe(q.put(message), loop)

def run_task_sync(prompt: str, keys: Optional[Dict[str, str]] = None, user_profile: Optional[Dict[str, str]] = None, session_id: Optional[str] = None, headless: bool = True) -> Dict[str, Any]:
    url = _extract_first_url(prompt)
    is_social, social_domain = _is_social_url(url) if url else (False, None)

    if is_social and user_profile:
        has_creds = bool(user_profile.get("social_creds"))
        has_cookies = bool(user_profile.get("social_cookies"))
        if not has_creds and not has_cookies:
            msg = {"type":"status","status":"stopped","reason":"social_credentials_required","logs":["No social credentials or cookies for domain."]}
            if session_id:
                _send_session_message(session_id, msg)
            return {"status":"stopped","reason":"social_credentials_required"}

    try:
        bc = BrowserController(headless=headless)
    except BrowserControllerError as e:
        err = {"status":"failed","logs":[f"browser backend missing: {e}"]}
        if session_id:
            _send_session_message(session_id, {"type":"status","status":"failed","logs": err["logs"]})
        return err

    user_id = None
    if user_profile:
        user_id = user_profile.get("id")
        sc_b64 = user_profile.get("social_cookies")
        if sc_b64:
            try:
                enc = base64.b64decode(sc_b64)
                cookies = decrypt_bytes(enc)
                if isinstance(cookies, list):
                    bc.load_cookies(cookies)
                    if session_id:
                        _send_session_message(session_id, {"type":"log","line":"Loaded cookies into browser context"})
            except Exception:
                logger.exception("Failed to load cookies")

    if is_social and user_profile and not user_profile.get("social_cookies") and user_profile.get("social_creds"):
        try:
            sc_b64 = user_profile.get("social_creds")
            enc = base64.b64decode(sc_b64)
            creds_map = decrypt_bytes(enc)
            creds = creds_map.get(social_domain) or creds_map.get(social_domain.replace("www.","")) or {}
            if creds:
                ok = False
                try:
                    if hasattr(bc.client, "login"):
                        ok = bc.client.login(domain=social_domain, creds=creds)
                    else:
                        login_prompt = f"Login to {social_domain} using username {creds.get('username')} (do not echo password)."
                        res = bc.run_task(login_prompt, user_keys=keys, timeout=120)
                        ok = (res.get("status") == "success")
                except Exception:
                    ok = False
                if ok:
                    if session_id:
                        _send_session_message(session_id, {"type":"log","line":"Automated social login succeeded"})
                    cookies = bc.save_cookies()
                    if cookies and user_id:
                        db = SessionLocal()
                        try:
                            u = db.query(User).filter(User.id == user_id).first()
                            if u:
                                enc2 = encrypt_dict(cookies)
                                u.set_social_cookies_raw(base64.b64encode(enc2).decode())
                                db.add(u)
                                db.commit()
                        except Exception:
                            logger.exception("Failed to save cookies to DB")
                        finally:
                            db.close()
                else:
                    if session_id:
                        _send_session_message(session_id, {"type":"status","status":"stopped","reason":"social_login_failed","logs":["Automated login failed"]})
                    return {"status":"stopped","reason":"social_login_failed"}
        except Exception:
            logger.exception("social login error")
            return {"status":"stopped","reason":"social_login_error"}

    if session_id:
        _send_session_message(session_id, {"type":"log","line":"Starting task via browser-use..."})
    res = bc.run_task(prompt, user_keys=keys)

    logs = res.get("logs", [])
    for line in logs:
        if session_id:
            _send_session_message(session_id, {"type":"log","line": line})

    cap = bc.detect_captcha(res)
    if cap and cap.get("detected"):
        instr = bc.open_interactive()
        if session_id:
            _send_session_message(session_id, {"type":"status","status":"requires_human","instruction": instr, "captcha": cap})
        return {"status":"requires_human","captcha": cap}

    try:
        if hasattr(bc.client, "screenshot") or hasattr(bc.client, "capture_screenshot") or hasattr(bc.client, "page_screenshot"):
            img = None
            if hasattr(bc.client, "screenshot"):
                img = bc.client.screenshot()
            elif hasattr(bc.client, "capture_screenshot"):
                img = bc.client.capture_screenshot()
            elif hasattr(bc.client, "page_screenshot"):
                img = bc.client.page_screenshot()
            if img and session_id:
                if isinstance(img, bytes):
                    b64 = base64.b64encode(img).decode()
                else:
                    b64 = img if isinstance(img, str) else str(img)
                _send_session_message(session_id, {"type":"frame","b64": b64})
    except Exception:
        logger.exception("Failed to capture screenshot")

    try:
        cookies = bc.save_cookies()
        if cookies and user_id:
            db = SessionLocal()
            try:
                u = db.query(User).filter(User.id == user_id).first()
                if u:
                    enc = encrypt_dict(cookies)
                    u.set_social_cookies_raw(base64.b64encode(enc).decode())
                    db.add(u); db.commit()
            except Exception:
                logger.exception("Failed to persist cookies after run")
            finally:
                db.close()
    except Exception:
        logger.exception("Failed to save cookies post-run")

    if session_id:
        _send_session_message(session_id, {"type":"status","status":"completed","result": res.get("result")})
    return res
