"""
Pydantic response models for the Sentiment Analysis API.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class SentimentRecord(BaseModel):
    """A single sentiment analysis result."""
    id: str
    text: str
    cleaned_text: str
    platform: str
    user_id: str
    sentiment_label: str = Field(description="POSITIVE | NEGATIVE | NEUTRAL")
    sentiment_score: float = Field(ge=0.0, le=1.0)
    posted_at: str
    processed_at: str


class BatchStats(BaseModel):
    """Aggregate statistics for a time window."""
    total: int
    positive_count: int
    negative_count: int
    neutral_count: int
    avg_score: float


class TrendPoint(BaseModel):
    """A single time-bucket data point for trend charts."""
    time_bucket: str
    positive: int
    negative: int
    neutral: int


class KPIResponse(BaseModel):
    """Dashboard KPI metrics."""
    total_posts: int
    dominant_sentiment: str
    avg_confidence: float
    positive_count: int
    negative_count: int
    neutral_count: int


class BatchUpdate(BaseModel):
    """Payload from Spark consumer after each micro-batch."""
    batch_id: int
    batch_time: str
    total_count: int
    positive_count: int
    negative_count: int
    neutral_count: int
    avg_score: float
    recent_records: Optional[List[dict]] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "ok"
    service: str = "sentiment-api"
    timestamp: str
