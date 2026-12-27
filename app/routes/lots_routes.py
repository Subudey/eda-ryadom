import random
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user, require_role
from app.database import get_db
from app.schemas import ComplaintReq, CreateLotReq

router = APIRouter(prefix="/api", tags=["lots"])


@router.get("/lots")
def get_lots(district: Optional[str] = None, max_price: Optional[int] = None, only_free: bool = False):
    conn = get_db()
    cur = conn.cursor()
    query = """
        SELECT l.*, v.name as venue_name, v.district, v.address, v.work_hours
        FROM lots l
        JOIN venues v ON l.venue_id = v.id
        WHERE l.status = 'active' AND l.portions_left > 0
    """
    params = []
    if district and district != "ALL":
        query += " AND v.district = ?"
        params.append(district)
    if only_free:
        query += " AND l.price = 0"
    elif max_price is not None:
        query += " AND l.price <= ?"
        params.append(max_price)

    query += " ORDER BY l.id DESC"
    cur.execute(query, params)
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


@router.post("/lots")
def create_lot(data: CreateLotReq, user: dict = Depends(require_role("business"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id FROM venues WHERE owner_id = ?", (user["id"],))
    venue = cur.fetchone()
    if not venue:
        conn.close()
        raise HTTPException(status_code=400, detail="Профиль заведения не найден")

    cur.execute(
        """
        INSERT INTO lots (venue_id, title, description, ingredients, allergens,
        portions_total, portions_left, price, pickup_window, expires_at, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active')
        """,
        (
            venue["id"],
            data.title,
            data.description,
            data.ingredients,
            data.allergens,
            data.portions,
            data.portions,
            data.price,
            data.pickup_window,
            data.expires_at,
        ),
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}


@router.post("/lots/{lot_id}/book")
def book_lot(lot_id: int, user: dict = Depends(require_role("user"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM lots WHERE id = ? AND status = 'active'", (lot_id,))
    lot = cur.fetchone()
    if not lot or lot["portions_left"] <= 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Лот недоступен или порции закончились")

    code = f"{random.randint(100000, 999999)}"
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")

    cur.execute(
        "INSERT INTO bookings (lot_id, user_id, code, status, created_at) VALUES (?, ?, ?, 'created', ?)",
        (lot_id, user["id"], code, now_str),
    )
    new_left = lot["portions_left"] - 1
    new_status = "closed" if new_left == 0 else "active"
    cur.execute("UPDATE lots SET portions_left = ?, status = ? WHERE id = ?", (new_left, new_status, lot_id))
    conn.commit()
    conn.close()
    return {"code": code, "status": "created"}


@router.get("/my-bookings")
def my_bookings(user: dict = Depends(get_current_user)):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT b.*, l.title, l.price, l.pickup_window, l.expires_at, v.name as venue_name, v.address
        FROM bookings b
        JOIN lots l ON b.lot_id = l.id
        JOIN venues v ON l.venue_id = v.id
        WHERE b.user_id = ?
        ORDER BY b.id DESC
        """,
        (user["id"],),
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(booking_id: int, user: dict = Depends(get_current_user)):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, user["id"]))
    b = cur.fetchone()
    if not b or b["status"] != "created":
        conn.close()
        raise HTTPException(status_code=400, detail="Бронирование нельзя отменить")

    cur.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
    cur.execute("UPDATE lots SET portions_left = portions_left + 1, status = 'active' WHERE id = ?", (b["lot_id"],))
    conn.commit()
    conn.close()
    return {"status": "cancelled"}


@router.post("/complaints")
def create_complaint(data: ComplaintReq, user: dict = Depends(get_current_user)):
    conn = get_db()
    cur = conn.cursor()
    now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
    cur.execute(
        "INSERT INTO complaints (lot_id, user_id, reason, status, created_at) VALUES (?, ?, ?, 'open', ?)",
        (data.lot_id, user["id"], data.reason, now_str),
    )
    conn.commit()
    conn.close()
    return {"status": "ok"}