import hashlib
import hmac
import secrets
import threading
import time
import os

_sessions = {}
_lock = threading.Lock()
SESSION_TTL_SECONDS = max(1,int(os.getenv('SESSION_TTL_SECONDS','28800')))

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180_000).hex()
    return f"pbkdf2_sha256$180000${salt}${digest}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        _, rounds, salt, expected = encoded.split("$", 3)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds)).hex()
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def issue_token(user):
    token = secrets.token_urlsafe(36)
    with _lock:
        _purge_expired(time.monotonic())
        _sessions[token] = {
            "id": user["id"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"],
            "expires_at": time.monotonic()+SESSION_TTL_SECONDS,
        }
    return token

def get_session(token):
    if not token:
        return None
    with _lock:
        _purge_expired(time.monotonic())
        session=_sessions.get(token)
        return {k:v for k,v in session.items() if k!='expires_at'} if session else None


def _purge_expired(now):
    for token in [t for t,s in _sessions.items() if s['expires_at']<=now]:
        _sessions.pop(token,None)


def revoke_user_tokens(user_id, keep_token=None):
    with _lock:
        tokens=[t for t,s in _sessions.items() if s['id']==user_id and t!=keep_token]
        for token in tokens:_sessions.pop(token,None)
    return len(tokens)

def revoke_token(token):
    with _lock:
        _sessions.pop(token, None)
