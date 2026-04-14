"""
REST API endpoints for sentiment data.
"""

import asyncio
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Query

from api.services.db_service import db_service
from api.models.schemas import (
    SentimentRecord, BatchStats, TrendPoint, KPIResponse, BatchUpdate
)
from api.routes.websocket import manager

router = APIRouter(prefix="/api/sentiment", tags=["sentiment"])


@router.get("/recent", response_model=list)
async def get_recent(
    n: int = Query(20, ge=1, le=500, description="Number of records"),
    platform: Optional[str] = Query("all", description="Filter: all/twitter/reddit"),
    label: Optional[str] = Query("all", description="Filter: all/POSITIVE/NEGATIVE/NEUTRAL"),
):
    """
    Get the last N sentiment records with optional platform and label filters.
    """
    records = db_service.fetch_recent(n=n, platform=platform, label=label)
    return records


@router.get("/stats", response_model=BatchStats)
async def get_stats(
    minutes: int = Query(5, ge=1, le=1440, description="Time window in minutes"),
):
    """
    Get aggregate sentiment statistics for the last N minutes.
    Returns total count, per-label counts, and average sentiment score.
    """
    stats = db_service.fetch_stats(minutes=minutes)
    return stats


@router.get("/trend", response_model=list)
async def get_trend(
    minutes: int = Query(30, ge=1, le=1440, description="Time window in minutes"),
    interval: str = Query("1min", description="Bucket size: 1min/5min/15min"),
):
    """
    Get time-bucketed sentiment counts for the line chart.
    Returns time_bucket, positive, negative, neutral counts.
    """
    # Validate interval
    valid_intervals = {"1min", "5min", "15min"}
    if interval not in valid_intervals:
        interval = "1min"

    trend = db_service.fetch_trend(interval=interval, minutes=minutes)
    return trend


@router.get("/kpis", response_model=KPIResponse)
async def get_kpis(
    minutes: int = Query(5, ge=1, le=1440, description="Time window in minutes"),
):
    """
    Get high-level KPI metrics for the dashboard cards.
    Returns total_posts, dominant_sentiment, avg_confidence.
    """
    kpis = db_service.fetch_kpis(minutes=minutes)
    return kpis


@router.get("/emotions")
async def get_emotions(
    minutes: int = Query(5, ge=1, le=1440, description="Time window in minutes"),
):
    """
    Get emotion label distribution counts for the emotion chart.
    Returns {emotion_name: count, ...} sorted by count descending.
    """
    emotion_counts = db_service.fetch_emotion_counts(minutes=minutes)
    return emotion_counts


@router.post("/batch-update")
async def batch_update(update: BatchUpdate):
    """
    Called by Spark consumer after each micro-batch.
    Triggers a WebSocket broadcast to all connected React clients.
    """
    # Fetch fresh data for the broadcast
    kpis = db_service.fetch_kpis(minutes=5)
    trend = db_service.fetch_trend(interval="1min", minutes=30)
    recent = db_service.fetch_recent(n=20)

    broadcast_payload = {
        "type": "batch_update",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": {
            "batch": {
                "batch_id": update.batch_id,
                "batch_time": update.batch_time,
                "total_count": update.total_count,
                "positive_count": update.positive_count,
                "negative_count": update.negative_count,
                "neutral_count": update.neutral_count,
                "avg_score": update.avg_score,
            },
            "kpis": kpis,
            "trend": trend,
            "recent": recent,
            "emotion_counts": db_service.fetch_emotion_counts(minutes=5),
        }
    }

    # Broadcast to all connected WebSocket clients
    await manager.broadcast(broadcast_payload)

    return {
        "status": "ok",
        "clients_notified": manager.client_count,
        "batch_id": update.batch_id,
    }
