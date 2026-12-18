from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Header, HTTPException

from .database import DATA_DIR, get_conn

SECRET_FILE = DATA_DIR / ".jwt_secret"


def get_secret() -> str:
    env = os.getenv("GRAPHRAG_SECRET_KEY") or os.getenv("SECRET_KEY")
    if env:
        return env
    if SECRET_FILE.exists():
        return SECRET_FILE.read_text(encoding="utf-8").strip()
    secret = secrets.token_urlsafe(48)
    SECRET_FILE.write_text(secret, encoding="utf-8")
    return secret


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 260_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_hex, digest_hex = stored.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 260_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["id"]),
        "username": user["username"],
        "role": user["role"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=7)).timestamp()),
    }
    return jwt.encode(payload, get_secret(), algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_secret(), algorithms=["HS256"])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录") from exc
    except Exception as exc:
        raise HTTPException(status_code=401, detail="登录凭证无效") from exc


def extract_token(x_token: str | None, authorization: str | None) -> str:
    if x_token:
        return x_token.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return ""


def current_user(
    x_token: str | None = Header(default=None, alias="token"),
    authorization: str | None = Header(default=None),
) -> dict:
    token = extract_token(x_token, authorization)
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    payload = decode_token(token)
    user_id = int(payload.get("sub", 0))
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, username, nickname, role, status, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if not row or row["status"] != "ACTIVE":
        raise HTTPException(status_code=401, detail="账号不存在或已停用")
    return dict(row)


def require_admin(user: dict = None) -> dict:
    if not user or user.get("role") != "ADMIN":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return user
