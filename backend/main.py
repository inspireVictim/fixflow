"""FixFlow — точка входа FastAPI-приложения.

Запуск:
    python -m backend.main
или
    uvicorn backend.main:app --reload
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import init_schema, seed_data
from .routers import (
    analytics_router,
    auth_router,
    clients_router,
    orders_router,
    parts_router,
)

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="FixFlow API",
    description="Информационная система автоматизации сервисного центра по ремонту техники",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(clients_router.router)
app.include_router(orders_router.router)
app.include_router(parts_router.router)
app.include_router(analytics_router.router)


@app.on_event("startup")
def on_startup() -> None:
    init_schema()
    seed_data()


app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")


@app.get("/")
def root_page():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/app")
def dashboard_page():
    return FileResponse(FRONTEND_DIR / "dashboard.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)
