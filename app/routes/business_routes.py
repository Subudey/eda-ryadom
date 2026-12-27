from fastapi import APIRouter, Depends, HTTPException
from app.auth import require_role
from app.database import get_db
from app.schemas import ConfirmCodeReq

router = APIRouter(prefix="/api/business", tags=["business"])


@router.get("/dashboard")
def business_dashboard(user: dict = Depends(require_role("business"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM venues WHERE owner_id = ?", (user["id"],))
    venue = cur.fetchone()
    if not venue:
        conn.close()
        return {"lots": [], "bookings": []}

    cur.execute("SELECT * FROM lots WHERE venue_id = ? ORDER BY id DESC", (venue["id"],))
    lots = [dict(r) for r in cur.fetchall()]

    cur.execute(
        """
        SELECT b.*, l.title, l.price, u.name as user_name
        FROM bookings b
        JOIN lots l ON b.lot_id = l.id
        JOIN users u ON b.user_id = u.id
        WHERE l.venue_id = ?
        ORDER BY b.id DESC
        """,
        (venue["id"],),
    )
    bookings = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"venue": dict(venue), "lots": lots, "bookings": bookings}


@router.post("/confirm-code")
def confirm_code(data: ConfirmCodeReq, user: dict = Depends(require_role("business"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT b.* FROM bookings b
        JOIN lots l ON b.lot_id = l.id
        JOIN venues v ON l.venue_id = v.id
        WHERE v.owner_id = ? AND b.code = ? AND b.status = 'created'
        """,
        (user["id"], data.code.strip()),
    )
    booking = cur.fetchone()
    if not booking:
        conn.close()
        raise HTTPException(status_code=404, detail="Активная бронь с таким 6-значным кодом не найдена")

    cur.execute("UPDATE bookings SET status = 'issued' WHERE id = ?", (booking["id"],))
    conn.commit()
    conn.close()
    return {"status": "issued", "message": "Выдача подтверждена!"}


@router.post("/lots/{lot_id}/close")
def close_lot(lot_id: int, user: dict = Depends(require_role("business"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE lots SET status = 'closed'
        WHERE id = ? AND venue_id IN (SELECT id FROM venues WHERE owner_id = ?)
        """,
        (lot_id, user["id"]),
    )
    conn.commit()
    conn.close()
    return {"status": "closed"}