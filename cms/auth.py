import hashlib
import hmac
import json
from pathlib import Path
import secrets
import time
from http.cookies import SimpleCookie

SESSIONS = {}
FAILURES = []


def digest(password, salt):
    return hashlib.scrypt(password.encode('utf-8'), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()


def authenticate(directory, password, setup=False):
    now = time.time()
    FAILURES[:] = [stamp for stamp in FAILURES if now-stamp < 60]
    if len(FAILURES) >= 5:
        raise ValueError('尝试过多，请一分钟后再试')
    if not isinstance(password, str) or len(password) > 256:
        raise ValueError('密码格式不正确')
    target = Path(directory) / 'auth.json'
    if setup:
        if target.exists():
            raise ValueError('已设置密码，请登录')
        if len(password) < 12:
            raise ValueError('请设置至少 12 个字符的密码')
        salt = secrets.token_hex(16)
        with target.open('x', encoding='utf-8') as output:
            json.dump({'salt': salt, 'digest': digest(password, salt)}, output)
    else:
        if not target.exists():
            raise ValueError('请先设置密码')
        record = json.loads(target.read_text(encoding='utf-8'))
        if not hmac.compare_digest(record['digest'], digest(password, record['salt'])):
            FAILURES.append(now)
            raise ValueError('密码错误')
    FAILURES.clear()
    for token in list(SESSIONS):
        if SESSIONS[token] <= now:
            del SESSIONS[token]
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = now + 8*60*60
    return token


def session_token(cookie):
    try:
        parsed = SimpleCookie(cookie or '')
        return parsed['cms_session'].value if 'cms_session' in parsed else ''
    except Exception:
        return ''


def authenticated(cookie):
    return SESSIONS.get(session_token(cookie), 0) > time.time()
