import hashlib
import hmac
import secrets
import threading

_sessions = {}
_lock = threading.Lock()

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
        _sessions[token] = {
            "id": user["id"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"],
        }
    return token

def get_session(token):
    if not token:
        return None
    with _lock:
        return _sessions.get(token)

def revoke_token(token):
    with _lock:
        _sessions.pop(token, None)
