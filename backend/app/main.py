import time
import uuid
from collections import defaultdict
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import logger

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Context-Aware Payment Risk Resolution Agent API",
    version=settings.VERSION,
    docs_url="/docs" if settings.RISOLVE_AUTH_MODE.lower() in ("demo", "public_demo") else None,
    redoc_url=None,
)

# Parse allowed origins from settings
allowed_origins = [o.strip() for o in settings.RISOLVE_ALLOWED_ORIGINS.split(",") if o.strip()]
if not allowed_origins:
    allowed_origins = ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


# Request Correlation ID Middleware
@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID")
    if not req_id or len(req_id) > 128:
        req_id = str(uuid.uuid4())
    
    request.state.request_id = req_id
    start_time = time.time()

    response: Response = await call_next(request)
    duration_ms = round((time.time() - start_time) * 1000, 2)
    response.headers["X-Request-ID"] = req_id

    # Log API request summary for non-health routes
    if not request.url.path.startswith("/api/health"):
        logger.info(
            f"{request.method} {request.url.path} -> {response.status_code} ({duration_ms}ms)",
            extra={"request_id": req_id, "duration_ms": duration_ms}
        )

    return response


# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    return response


# Lightweight In-Memory Rate Limiting Middleware
RATE_LIMITS = {
    "/api/auth/login": (10, 60),      # max 10 requests per 60s
    "/api/copilot": (30, 60),         # max 30 requests per 60s
    "/api/demo": (20, 60),            # max 20 requests per 60s
}
request_records = defaultdict(list)

@app.middleware("http")
async def rate_limiting_middleware(request: Request, call_next):
    client_ip = request.client.host if request.client else "127.0.0.1"
    path = request.url.path
    
    matching_limit = None
    for target_prefix, (max_reqs, window_sec) in RATE_LIMITS.items():
        if path.startswith(target_prefix):
            matching_limit = (target_prefix, max_reqs, window_sec)
            break

    if matching_limit:
        target_prefix, max_reqs, window_sec = matching_limit
        now = time.time()
        key = f"{client_ip}:{target_prefix}"
        
        timestamps = [t for t in request_records[key] if now - t < window_sec]
        if timestamps:
            request_records[key] = timestamps
        else:
            request_records.pop(key, None)
        
        if len(timestamps) >= max_reqs:
            req_id = getattr(request.state, "request_id", None)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "message": f"Rate limit exceeded. Maximum {max_reqs} requests per {window_sec} seconds allowed.",
                    "request_id": req_id
                },
                headers={"X-Request-ID": req_id} if req_id else None
            )
        request_records[key].append(now)

    return await call_next(request)


# Safe Exception Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    req_id = getattr(request.state, "request_id", None)
    detail = exc.detail if isinstance(exc.detail, (dict, list)) else {"message": str(exc.detail)}
    if isinstance(detail, dict):
        if "error" not in detail:
            detail["error"] = "HTTP_ERROR"
        if req_id:
            detail["request_id"] = req_id
        content_payload = detail
    else:
        content_payload = {"error": "HTTP_ERROR", "message": str(detail), "request_id": req_id}

    response_headers = getattr(exc, "headers", None) or {}
    if req_id:
        response_headers["X-Request-ID"] = req_id

    return JSONResponse(
        status_code=exc.status_code,
        content=content_payload,
        headers=response_headers
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", None)
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {str(exc)}", exc_info=True, extra={"request_id": req_id})
    
    headers = {"X-Request-ID": req_id} if req_id else None
    return JSONResponse(
        status_code=500,
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred during request processing.",
            "request_id": req_id
        },
        headers=headers
    )


# Database & Router Initialization
from app.database.session import init_db
init_db()

from app.auth.router import router as auth_router
from app.api.health import router as health_router
from app.api.investigations import router as investigations_router
from app.api.reasoning import router as reasoning_router
from app.api.transactions import router as transactions_router
from app.api.resolutions import router as resolutions_router
from app.api.cases import router as cases_router
from app.api.case_intelligence import router as case_intelligence_router
from app.api.risk_ops import router as risk_ops_router
from app.api.copilot import router as copilot_router
from app.api.risk_intelligence import router as risk_intelligence_router
from app.api.events import router as events_router
from app.api.demo import router as demo_router
from app.events.demo_simulator import demo_simulator

app.include_router(auth_router, prefix="/api", tags=["auth"])
app.include_router(health_router, prefix="/api", tags=["health"])
app.include_router(events_router, prefix="/api/events", tags=["events"])
app.include_router(demo_router, prefix="/api", tags=["demo-simulation"])
app.include_router(investigations_router, prefix="/api/investigations", tags=["investigations"])
app.include_router(reasoning_router, prefix="/api/reasoning", tags=["reasoning"])
app.include_router(transactions_router, prefix="/api/transactions", tags=["transactions"])
app.include_router(resolutions_router, prefix="/api/resolution", tags=["resolution"])
app.include_router(cases_router, prefix="/api/cases", tags=["cases"])
app.include_router(case_intelligence_router, prefix="/api/case-intelligence", tags=["case-intelligence"])
app.include_router(risk_ops_router, prefix="/api", tags=["risk-operations"])
app.include_router(copilot_router, prefix="/api", tags=["copilot"])
app.include_router(risk_intelligence_router, prefix="/api", tags=["risk-intelligence"])


@app.on_event("shutdown")
async def shutdown_event():
    await demo_simulator.stop()


# Serve frontend dist assets if present
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

dist_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist"))
assets_dir = os.path.join(dist_dir, "assets")

if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

@app.get("/", include_in_schema=False)
async def serve_index():
    index_file = os.path.join(dist_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "RISOLVE API Running"}


