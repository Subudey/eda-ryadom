from fastapi import APIRouter, Depends
from app.auth import require_role
from app.database import get_db

router = APIRouter(prefix="/api/moderator", tags=["moderator"])


@router.get("/dashboard")
def moderator_dashboard(user: dict = Depends(require_role("moderator"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT c.*, l.title as lot_title, l.status as lot_status, v.name as venue_name, u.name as author_name
        FROM complaints c
        JOIN lots l ON c.lot_id = l.id
        JOIN venues v ON l.venue_id = v.id
        JOIN users u ON c.user_id = u.id
        ORDER BY c.id DESC
        """
    )
    complaints = [dict(r) for r in cur.fetchall()]

    cur.execute(
        """
        SELECT l.*, v.name as venue_name, v.district
        FROM lots l
        JOIN venues v ON l.venue_id = v.id
        ORDER BY l.id DESC
        """
    )
    all_lots = [dict(r) for r in cur.fetchall()]
    conn.close()
    return {"complaints": complaints, "lots": all_lots}


@router.post("/lots/{lot_id}/block")
def block_lot(lot_id: int, user: dict = Depends(require_role("moderator"))):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE lots SET status = 'blocked' WHERE id = ?", (lot_id,))
    cur.execute("UPDATE complaints SET status = 'resolved' WHERE lot_id = ?", (lot_id,))
    conn.commit()
    conn.close()
    return {"status": "blocked"}