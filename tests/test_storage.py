"""
Tests for the SQLite Storage Layer.
Tests insert, retrieval, time-based filtering, and KPI aggregation.
"""

import sys
import os
import uuid
import tempfile
from datetime import datetime, timezone, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import consumer.storage as storage


@pytest.fixture(autouse=True)
def temp_database(tmp_path):
    """Use a temporary database file for each test."""
    db_path = str(tmp_path / "test_sentiment.db")
    storage.DB_PATH = db_path
    storage.init_db()
    yield db_path


def make_record(
    sentiment_label="POSITIVE",
    sentiment_score=0.95,
    platform="twitter",
    minutes_ago=0,
):
    """Helper to create a test sentiment record."""
    now = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    return {
        "id": str(uuid.uuid4()),
        "text": f"Test post for {sentiment_label.lower()}",
        "cleaned_text": f"test post for {sentiment_label.lower()}",
        "platform": platform,
        "user_id": f"user_{uuid.uuid4().hex[:6]}",
        "sentiment_label": sentiment_label,
        "sentiment_score": sentiment_score,
        "posted_at": now.isoformat(),
        "processed_at": now.isoformat(),
    }


class TestInsertAndRetrieve:
    """Test basic insert and retrieval operations."""

    def test_insert_single_record(self):
        """Inserting a single record should work without errors."""
        record = make_record()
        storage.insert_results([record])
        results = storage.get_recent(n=10)
        assert len(results) == 1
        assert results[0]["id"] == record["id"]

    def test_insert_bulk_records(self):
        """Inserting multiple records at once should store them all."""
        records = [make_record() for _ in range(25)]
        storage.insert_results(records)
        results = storage.get_recent(n=50)
        assert len(results) == 25

    def test_insert_empty_list(self):
        """Inserting an empty list should not raise errors."""
        storage.insert_results([])
        results = storage.get_recent(n=10)
        assert len(results) == 0

    def test_insert_duplicate_id(self):
        """Duplicate IDs should be upserted (replaced)."""
        record = make_record()
        storage.insert_results([record])

        # Same ID, different text
        record["text"] = "Updated text"
        storage.insert_results([record])

        results = storage.get_recent(n=10)
        assert len(results) == 1
        assert results[0]["text"] == "Updated text"

    def test_get_recent_limit(self):
        """get_recent should respect the N limit."""
        records = [make_record() for _ in range(50)]
        storage.insert_results(records)
        results = storage.get_recent(n=10)
        assert len(results) == 10

    def test_get_recent_ordered_by_time(self):
        """Results should be ordered by processed_at descending."""
        records = [make_record(minutes_ago=i) for i in range(10)]
        storage.insert_results(records)
        results = storage.get_recent(n=10)
        # First record should be the most recent
        for i in range(len(results) - 1):
            assert results[i]["processed_at"] >= results[i + 1]["processed_at"]


class TestFiltering:
    """Test platform and label filtering."""

    def test_filter_by_platform(self):
        """Filtering by platform should return only matching records."""
        twitter_records = [make_record(platform="twitter") for _ in range(5)]
        reddit_records = [make_record(platform="reddit") for _ in range(3)]
        storage.insert_results(twitter_records + reddit_records)

        twitter_results = storage.get_recent(n=50, platform="twitter")
        reddit_results = storage.get_recent(n=50, platform="reddit")

        assert len(twitter_results) == 5
        assert len(reddit_results) == 3
        assert all(r["platform"] == "twitter" for r in twitter_results)
        assert all(r["platform"] == "reddit" for r in reddit_results)

    def test_filter_by_label(self):
        """Filtering by label should return only matching records."""
        pos = [make_record(sentiment_label="POSITIVE") for _ in range(4)]
        neg = [make_record(sentiment_label="NEGATIVE") for _ in range(3)]
        neu = [make_record(sentiment_label="NEUTRAL") for _ in range(2)]
        storage.insert_results(pos + neg + neu)

        pos_results = storage.get_recent(n=50, label="POSITIVE")
        neg_results = storage.get_recent(n=50, label="NEGATIVE")
        neu_results = storage.get_recent(n=50, label="NEUTRAL")

        assert len(pos_results) == 4
        assert len(neg_results) == 3
        assert len(neu_results) == 2

    def test_filter_all_returns_everything(self):
        """Platform='all' and label='all' should return all records."""
        records = [make_record() for _ in range(10)]
        storage.insert_results(records)

        results = storage.get_recent(n=50, platform="all", label="all")
        assert len(results) == 10


class TestStatistics:
    """Test statistics and aggregation functions."""

    def test_get_stats_counts(self):
        """get_stats should return correct sentiment counts."""
        records = (
            [make_record(sentiment_label="POSITIVE", sentiment_score=0.9) for _ in range(5)]
            + [make_record(sentiment_label="NEGATIVE", sentiment_score=0.85) for _ in range(3)]
            + [make_record(sentiment_label="NEUTRAL", sentiment_score=0.5) for _ in range(2)]
        )
        storage.insert_results(records)

        stats = storage.get_stats(minutes=10)
        assert stats["total"] == 10
        assert stats["positive_count"] == 5
        assert stats["negative_count"] == 3
        assert stats["neutral_count"] == 2
        assert 0 < stats["avg_score"] < 1

    def test_get_stats_empty(self):
        """get_stats with no data should return zeros."""
        stats = storage.get_stats(minutes=5)
        assert stats["total"] == 0
        assert stats["positive_count"] == 0
        assert stats["avg_score"] == 0

    def test_get_kpis(self):
        """get_kpis should return correct dominant sentiment."""
        records = (
            [make_record(sentiment_label="POSITIVE") for _ in range(10)]
            + [make_record(sentiment_label="NEGATIVE") for _ in range(3)]
        )
        storage.insert_results(records)

        kpis = storage.get_kpis(minutes=10)
        assert kpis["total_posts"] == 13
        assert kpis["dominant_sentiment"] == "POSITIVE"
        assert kpis["avg_confidence"] > 0


class TestTrend:
    """Test time-bucketed trend queries."""

    def test_get_trend_returns_data(self):
        """get_trend should return time-bucketed counts."""
        records = [make_record(sentiment_label="POSITIVE") for _ in range(5)]
        storage.insert_results(records)

        trend = storage.get_trend(interval="1min", minutes=10)
        assert isinstance(trend, list)
        if len(trend) > 0:
            point = trend[0]
            assert "time_bucket" in point
            assert "positive" in point
            assert "negative" in point
            assert "neutral" in point

    def test_get_trend_time_filter(self):
        """Old records should not appear in short time windows."""
        # Insert recent records
        recent = [make_record(minutes_ago=0) for _ in range(3)]
        storage.insert_results(recent)

        # Insert old records (beyond the window)
        old = [make_record(minutes_ago=120) for _ in range(5)]
        storage.insert_results(old)

        trend = storage.get_trend(interval="1min", minutes=5)
        total = sum(p["positive"] + p["negative"] + p["neutral"] for p in trend)
        # Only recent 3 should appear (old are 120 minutes ago)
        assert total == 3

    def test_get_trend_intervals(self):
        """Different interval settings should work without errors."""
        records = [make_record() for _ in range(10)]
        storage.insert_results(records)

        for interval in ["1min", "5min", "15min"]:
            trend = storage.get_trend(interval=interval, minutes=30)
            assert isinstance(trend, list)


class TestBatchStats:
    """Test batch statistics table."""

    def test_insert_batch_stats(self):
        """Batch stats should be insertable and countable."""
        stats = {
            "batch_time": datetime.now(timezone.utc).isoformat(),
            "total_count": 50,
            "positive_count": 25,
            "negative_count": 15,
            "neutral_count": 10,
            "avg_score": 0.78,
        }
        storage.insert_batch_stats(stats)

        conn = storage.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as cnt FROM batch_stats")
        row = cursor.fetchone()
        conn.close()
        assert row["cnt"] == 1
