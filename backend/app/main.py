from contextlib import asynccontextmanager
import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import init_db
from app.routers.sourcing import router as sourcing_router
from app.routers.integrations import router as integrations_router
from app.config import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="PartFlow AI",
    description="AI-assisted sourcing platform for high-mix, low-volume procurement",
    version="0.1.0",
    lifespan=lifespan,
)

_BASE_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:13000",
    "http://localhost:13001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
    "http://127.0.0.1:13000",
    "http://127.0.0.1:13001",
]


def _cors_origins() -> list[str]:
    """Base localhost allowlist plus any extra origins from CORS_EXTRA_ORIGINS.

    Supports the local dev/preview flow where the Next.js dev server may bind
    an arbitrary free port (e.g. 54392) because 3000 is taken. Still strictly
    localhost-only: entries are normalized to localhost/127.0.0.1 hosts.
    """
    origins = list(_BASE_CORS_ORIGINS)
    extra = get_settings().CORS_EXTRA_ORIGINS
    for raw in (extra or "").split(","):
        origin = raw.strip().rstrip("/")
        if not origin:
            continue
        if origin.startswith(("http://localhost", "http://127.0.0.1")) and origin not in origins:
            origins.append(origin)
    return origins


app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def cors_safe_error_handling(request: Request, call_next):
    """Turn unhandled exceptions into sanitized 500s INSIDE the CORS layer.

    Without this, an unhandled exception (e.g. the database being unreachable)
    escapes to Starlette's outermost ServerErrorMiddleware, which sits OUTSIDE
    CORSMiddleware — so the resulting bare 500 carries no Access-Control-
    Allow-Origin header. The browser then reports a misleading CORS failure
    and the frontend cannot read the real error at all. This middleware sits
    between the app and the CORS layer, so its response keeps CORS headers.
    The body is deliberately generic — no stack traces or internals leak.
    """
    try:
        return await call_next(request)
    except Exception:
        response = JSONResponse(status_code=500, content={"detail": "Internal server error"})
        origin = request.headers.get("origin")
        if origin and origin in _cors_origins():
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "*"
        return response

app.include_router(sourcing_router)
app.include_router(integrations_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "PartFlow AI"}


def run_server() -> None:
    """Start Uvicorn after selecting psycopg-compatible Windows event loops."""
    import uvicorn

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    settings = get_settings()
    uvicorn.run(
        app,
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=False,
    )


if __name__ == "__main__":
    run_server()
