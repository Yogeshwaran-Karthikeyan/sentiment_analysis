"""
FastAPI Application — entry point for the Sentiment Analysis API.
Serves REST endpoints and WebSocket connections.
"""

import os
import sys
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.routes import sentiment, websocket
from api.services.db_service import db_service
from api.models.schemas import HealthResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events for the FastAPI application."""
    # ── Startup ──────────────────────────────────────────
    print("[*] Starting Sentiment Analysis API...")
    db_service.initialize()
    print("[+] Database initialized")
    print("[+] API ready at http://0.0.0.0:8000")
    print("[+] Docs at http://0.0.0.0:8000/docs")

    yield

    # ── Shutdown ─────────────────────────────────────────
    print("[*] Shutting down API...")


# Create the FastAPI application
app = FastAPI(
    title="SentimentStream API",
    description="Real-Time Social Media Sentiment Analysis API",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS Middleware ──────────────────────────────────────────
# Allow React frontend at localhost:3000 and common dev ports
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",   # Vite dev server
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "*",  # Allow all in dev — restrict in production
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Include Routers ─────────────────────────────────────────
app.include_router(sentiment.router)
app.include_router(websocket.router)


# ── Health Check ────────────────────────────────────────────
@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint for Docker and monitoring."""
    return HealthResponse(
        status="ok",
        service="sentiment-api",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "service": "SentimentStream API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "endpoints": {
            "recent": "/api/sentiment/recent",
            "stats": "/api/sentiment/stats",
            "trend": "/api/sentiment/trend",
            "kpis": "/api/sentiment/kpis",
            "batch_update": "/api/sentiment/batch-update",
            "websocket": "ws://localhost:8000/ws/live",
        }
    }


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("FASTAPI_HOST", "0.0.0.0")
    port = int(os.getenv("FASTAPI_PORT", "8000"))

    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info",
    )
