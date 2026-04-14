"""
Tests for the FastAPI Backend.
Tests REST endpoints and WebSocket connection.
"""

import sys
import os
import uuid
import json
import tempfile
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Set up temp database BEFORE importing the app
_temp_dir = tempfile.mkdtemp()
_temp_db = os.path.join(_temp_dir, "test_api.db")
os.environ["DB_PATH"] = _temp_db

import consumer.storage as storage
storage.DB_PATH = _temp_db

from api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """Initialize a fresh database for each test."""
    storage.DB_PATH = _temp_db
    storage.init_db()
    yield
    # Clean up tables after each test
    try:
        conn = storage.get_connection()
        conn.execute("DELETE FROM sentiment_results")
        conn.execute("DELETE FROM batch_stats")
        conn.commit()
        conn.close()
    except Exception:
        pass


def seed_records(n=10):
    """Insert N test records into the database."""
    records = []
    labels = ["POSITIVE", "NEGATIVE", "NEUTRAL"]
    for i in range(n):
        records.append({
            "id": str(uuid.uuid4()),
            "text": f"Test post number {i}",
            "cleaned_text": f"test post number {i}",
            "platform": "twitter" if i % 2 == 0 else "reddit",
            "user_id": f"user_{i}",
            "sentiment_label": labels[i % 3],
            "sentiment_score": 0.5 + (i % 5) * 0.1,
            "posted_at": datetime.now(timezone.utc).isoformat(),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        })
    storage.insert_results(records)
    return records


class TestHealthEndpoint:
    """Test the health check endpoint."""

    def test_health_returns_200(self):
        """Health endpoint should return 200 with status ok."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "sentiment-api"
        assert "timestamp" in data

    def test_root_returns_info(self):
        """Root endpoint should return API information."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "endpoints" in data


class TestRecentEndpoint:
    """Test GET /api/sentiment/recent."""

    def test_recent_empty(self):
        """Empty database should return empty list."""
        response = client.get("/api/sentiment/recent")
        assert response.status_code == 200
        assert response.json() == []

    def test_recent_with_data(self):
        """Should return seeded records."""
        seed_records(15)
        response = client.get("/api/sentiment/recent?n=10")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 10

    def test_recent_default_limit(self):
        """Default limit should be 20."""
        seed_records(25)
        response = client.get("/api/sentiment/recent")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 20

    def test_recent_platform_filter(self):
        """Platform filter should work."""
        seed_records(20)
        response = client.get("/api/sentiment/recent?n=50&platform=twitter")
        assert response.status_code == 200
        data = response.json()
        assert all(r["platform"] == "twitter" for r in data)

    def test_recent_label_filter(self):
        """Label filter should work."""
        seed_records(30)
        response = client.get("/api/sentiment/recent?n=50&label=POSITIVE")
        assert response.status_code == 200
        data = response.json()
        assert all(r["sentiment_label"] == "POSITIVE" for r in data)

    def test_recent_record_schema(self):
        """Each record should have the expected fields."""
        seed_records(5)
        response = client.get("/api/sentiment/recent?n=1")
        data = response.json()
        assert len(data) == 1
        record = data[0]
        expected_fields = {
            "id", "text", "cleaned_text", "platform",
            "user_id", "sentiment_label", "sentiment_score",
            "posted_at", "processed_at"
        }
        assert expected_fields.issubset(record.keys())


class TestStatsEndpoint:
    """Test GET /api/sentiment/stats."""

    def test_stats_empty(self):
        """Empty database should return zeros."""
        response = client.get("/api/sentiment/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0

    def test_stats_with_data(self):
        """Should return correct aggregate counts."""
        seed_records(30)
        response = client.get("/api/sentiment/stats?minutes=60")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 30
        assert data["positive_count"] + data["negative_count"] + data["neutral_count"] == 30
        assert 0 <= data["avg_score"] <= 1

    def test_stats_schema(self):
        """Response should match BatchStats schema."""
        response = client.get("/api/sentiment/stats")
        data = response.json()
        required = {"total", "positive_count", "negative_count", "neutral_count", "avg_score"}
        assert required.issubset(data.keys())


class TestTrendEndpoint:
    """Test GET /api/sentiment/trend."""

    def test_trend_empty(self):
        """Empty database should return empty list."""
        response = client.get("/api/sentiment/trend")
        assert response.status_code == 200
        assert response.json() == []

    def test_trend_with_data(self):
        """Should return time-bucketed data."""
        seed_records(20)
        response = client.get("/api/sentiment/trend?minutes=60&interval=1min")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        if len(data) > 0:
            point = data[0]
            assert "time_bucket" in point
            assert "positive" in point
            assert "negative" in point
            assert "neutral" in point

    def test_trend_invalid_interval(self):
        """Invalid interval should default to 1min."""
        seed_records(5)
        response = client.get("/api/sentiment/trend?interval=invalid")
        assert response.status_code == 200


class TestKPIsEndpoint:
    """Test GET /api/sentiment/kpis."""

    def test_kpis_empty(self):
        """Empty database should return neutral defaults."""
        response = client.get("/api/sentiment/kpis")
        assert response.status_code == 200
        data = response.json()
        assert data["total_posts"] == 0
        assert data["dominant_sentiment"] == "NEUTRAL"

    def test_kpis_with_data(self):
        """Should return correct KPIs."""
        seed_records(30)
        response = client.get("/api/sentiment/kpis?minutes=60")
        assert response.status_code == 200
        data = response.json()
        assert data["total_posts"] == 30
        assert data["dominant_sentiment"] in {"POSITIVE", "NEGATIVE", "NEUTRAL"}
        assert 0 <= data["avg_confidence"] <= 1

    def test_kpis_schema(self):
        """Response should match KPIResponse schema."""
        response = client.get("/api/sentiment/kpis")
        data = response.json()
        required = {
            "total_posts", "dominant_sentiment", "avg_confidence",
            "positive_count", "negative_count", "neutral_count"
        }
        assert required.issubset(data.keys())


class TestBatchUpdateEndpoint:
    """Test POST /api/sentiment/batch-update."""

    def test_batch_update_success(self):
        """Batch update should return 200 with status ok."""
        payload = {
            "batch_id": 1,
            "batch_time": datetime.now(timezone.utc).isoformat(),
            "total_count": 50,
            "positive_count": 25,
            "negative_count": 15,
            "neutral_count": 10,
            "avg_score": 0.78,
        }
        response = client.post("/api/sentiment/batch-update", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "clients_notified" in data
        assert data["batch_id"] == 1

    def test_batch_update_with_records(self):
        """Batch update with recent_records should work."""
        payload = {
            "batch_id": 2,
            "batch_time": datetime.now(timezone.utc).isoformat(),
            "total_count": 5,
            "positive_count": 3,
            "negative_count": 1,
            "neutral_count": 1,
            "avg_score": 0.82,
            "recent_records": [
                {"id": str(uuid.uuid4()), "text": "Test", "label": "POSITIVE"}
            ],
        }
        response = client.post("/api/sentiment/batch-update", json=payload)
        assert response.status_code == 200


class TestWebSocket:
    """Test WebSocket connection."""

    def test_websocket_connects(self):
        """WebSocket should accept connections and send initial data."""
        with client.websocket_connect("/ws/live") as websocket:
            # Should receive initial payload
            data = websocket.receive_text()
            parsed = json.loads(data)
            assert parsed["type"] == "initial"
            assert "data" in parsed
            assert "recent" in parsed["data"]
            assert "kpis" in parsed["data"]
            assert "trend" in parsed["data"]

    def test_websocket_initial_data_format(self):
        """Initial WebSocket data should have correct format."""
        seed_records(5)
        with client.websocket_connect("/ws/live") as websocket:
            data = json.loads(websocket.receive_text())
            assert data["type"] == "initial"
            # KPIs should be present
            kpis = data["data"]["kpis"]
            assert "total_posts" in kpis

    def test_websocket_ack(self):
        """Sending a message should receive an ack."""
        with client.websocket_connect("/ws/live") as websocket:
            # Receive initial data
            websocket.receive_text()
            # Send a message
            websocket.send_text("ping")
            # Should receive ack
            response = json.loads(websocket.receive_text())
            assert response["type"] == "ack"
