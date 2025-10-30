from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time

from .config import settings
from .logging import configure_logging
from .db.session import init_engine, init_db
from .routes import remember as remember_routes
from .routes import billing as billing_routes
from .routes import dashboard as dashboard_routes

REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests", ["method", "path", "status"])
REQUEST_LATENCY = Histogram("http_request_latency_seconds", "Latency", ["method", "path"]) 

app = FastAPI(title="EdgeMemory API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_allow_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.time()
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception:
        status = 500
        raise
    finally:
        path = request.url.path
        method = request.method
        REQUEST_COUNT.labels(method=method, path=path, status=str(status)).inc()
        REQUEST_LATENCY.labels(method=method, path=path).observe(time.time() - start)
    return response


@app.on_event("startup")
async def on_startup():
    configure_logging(settings.log_level)
    await init_engine(settings.database_url)
    await init_db()
    # Stripe setup (optional)
    try:
        import stripe  # type: ignore
        if settings.stripe_secret_key:
            stripe.api_key = settings.stripe_secret_key
    except Exception:
        pass


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/warmup")
async def warmup():
    # Lazy import to avoid model load during import time
    from .services.embedder import get_embedder

    embedder = await get_embedder()
    # run a tiny embedding to warm the model
    await embedder.embed_text("warmup")
    return {"status": "warmed"}


@app.get("/metrics")
async def metrics():
    return PlainTextResponse(generate_latest().decode("utf-8"), media_type=CONTENT_TYPE_LATEST)


# API Routers
app.include_router(remember_routes.router, prefix="", tags=["v1"]) 
app.include_router(billing_routes.router, prefix="", tags=["billing"]) 
app.include_router(dashboard_routes.router, prefix="", tags=["dashboard"]) 
