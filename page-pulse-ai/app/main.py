from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.core.logging_config import configure_logging, get_logger
from app.database import init_db
from app.routers import auth, scans, reports, websocket

settings = get_settings()
configure_logging("DEBUG" if settings.DEBUG else "INFO")
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("Page Pulse AI startup complete", extra={})
    yield
    logger.info("Page Pulse AI shutting down", extra={})


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    description="Agentic Website Health & SEO Analyzer -- REST API + real-time scan progress.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to specific origins in production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception", extra={})
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "An unexpected error occurred."}},
    )


app.include_router(auth.router)
app.include_router(scans.router)
app.include_router(reports.router)
app.include_router(websocket.router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", tags=["health"])
def root():
    return {"service": settings.APP_NAME, "status": "ok", "docs": "/docs"}


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "healthy"}
