import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import HTTPException, status

from database import get_collection

JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

SECURITY_QUESTIONS = [
    "What is your mother's maiden name?",
    "What was the name of your first pet?",
    "What is the name of the town where you were born?",
    "What was your first school's name?",
    "What is your favourite book?",
    "What was your childhood nickname?",
]


# ---------------- Password helpers ----------------

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


# ---------------- JWT helpers ----------------

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")


# ---------------- User CRUD ----------------

def users_collection():
    return get_collection("users")


def find_user_by_email(email: str):
    col = users_collection()
    if col is None:
        return None
    return col.find_one({"email": email.lower()})


def find_user_by_username(username: str):
    col = users_collection()
    if col is None:
        return None
    return col.find_one({"username": username.lower()})


def create_user(user_data: dict) -> dict:
    col = users_collection()
    if col is None:
        raise HTTPException(status_code=503, detail="Database not available")

    email = user_data["email"].lower()
    username = user_data["username"].lower()

    if find_user_by_email(email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if find_user_by_username(username):
        raise HTTPException(status_code=400, detail="Username already taken")

    doc = {
        "name": user_data["name"],
        "username": username,
        "dob": user_data["dob"],
        "mobile": user_data["mobile"],
        "address": user_data["address"],
        "email": email,
        "password_hash": hash_password(user_data["password"]),
        "security_questions": user_data["security_questions"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = col.insert_one(doc)
    doc["_id"] = str(result.inserted_id)
    return doc


def authenticate_user(email: str, password: str) -> Optional[dict]:
    user = find_user_by_email(email)
    if not user:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    return user


def verify_security_answers(email: str, answers: list) -> bool:
    user = find_user_by_email(email)
    if not user:
        return False
    stored = user.get("security_questions", [])
    if len(stored) != len(answers):
        return False
    for s, a in zip(stored, answers):
        if s.get("answer", "").strip().lower() != a.strip().lower():
            return False
    return True


def reset_password(email: str, new_password: str) -> bool:
    col = users_collection()
    if col is None:
        raise HTTPException(status_code=503, detail="Database not available")
    result = col.update_one(
        {"email": email.lower()},
        {"$set": {"password_hash": hash_password(new_password)}},
    )
    return result.modified_count > 0


def public_user(user: dict) -> dict:
    """Return user data without the password hash."""
    return {
        "id": str(user.get("_id", "")),
        "name": user.get("name", ""),
        "username": user.get("username", ""),
        "dob": user.get("dob", ""),
        "mobile": user.get("mobile", ""),
        "address": user.get("address", ""),
        "email": user.get("email", ""),
        "security_questions": [{"question": q.get("question")} for q in user.get("security_questions", [])],
    }
