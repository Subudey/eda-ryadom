import secrets
import sqlite3
from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user
from app.database import get_db, hash_password
from app.schemas import LoginReq, RegisterReq

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/register")
def register(data: RegisterReq):
    if data.role not in ("user", "business", "moderator"):
        raise HTTPException(status_code=400, detail="Некорректная роль")
    conn = get_db()
    cur = conn.cursor()
    token = secrets.token_hex(16)
    try:
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role, token) VALUES (?, ?, ?, ?, ?)",
            (data.name, data.email.lower().strip(), hash_password(data.password), data.role, token),
        )
        user_id = cur.lastrowid
        if data.role == "business":
            cur.execute(
                "INSERT INTO venues (owner_id, name, district, address, work_hours) VALUES (?, ?, ?, ?, ?)",
                (
                    user_id,
                    data.venue_name or data.name,
                    data.district or "САО (Сокол / Аэропорт)",
                    data.address or "г. Москва",
                    "09:00 – 22:00",
                ),
            )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=400, detail="Пользователь с таким email уже существует")
    conn.close()
    return {"token": token, "role": data.role, "name": data.name}


@router.post("/login")
def login(data: LoginReq):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM users WHERE email = ? AND password_hash = ?",
        (data.email.lower().strip(), hash_password(data.password)),
    )
    user = cur.fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=401, detail="Неверный email или пароль")
    token = user["token"] or secrets.token_hex(16)
    cur.execute("UPDATE users SET token = ? WHERE id = ?", (token, user["id"]))
    conn.commit()
    conn.close()
    return {"token": token, "role": user["role"], "name": user["name"], "id": user["id"]}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    conn = get_db()
    cur = conn.cursor()
    venue = None
    if user["role"] == "business":
        cur.execute("SELECT * FROM venues WHERE owner_id = ?", (user["id"],))
        v = cur.fetchone()
        if v:
            venue = dict(v)
    conn.close()
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "venue": venue,
    }