from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .database import Base, engine
from . import models  # noqa: F401 - register SQLAlchemy models before create_all.
from .routes.api import router as api_router
from .orthography import normalize_new_uzbek

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Sensei AI",
    description="Öquvçini tanib, unga bosqiçma-bosqiç yordam beradigan şaxsiy AI mentor.",
    version="1.0.0",
)

Base.metadata.create_all(bind=engine)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(api_router)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/favicon.svg", include_in_schema=False)
def favicon():
    return FileResponse(STATIC_DIR / "assets" / "favicon.svg", media_type="image/svg+xml")




@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={"detail": "Kiritilgan maʼlumotlarni tekşir va qayta urinib kör."},
    )


@app.exception_handler(404)
async def not_found_handler(request, exc):
    from fastapi.responses import JSONResponse
    if request.url.path.startswith("/api"):
        return JSONResponse(status_code=404, content={"detail": "Kerakli maʼlumot topilmadi."})
    return FileResponse(STATIC_DIR / "index.html")
