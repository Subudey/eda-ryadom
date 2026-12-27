from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.database import init_db
from app.routes import auth_routes, business_routes, lots_routes, mod_routes

init_db()

app = FastAPI(title="Еда рядом — MVP")
app.include_router(auth_routes.router)
app.include_router(lots_routes.router)
app.include_router(business_routes.router)
app.include_router(mod_routes.router)

INDEX_FILE = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/", response_class=HTMLResponse)
def index():
    return INDEX_FILE.read_text(encoding="utf-8")