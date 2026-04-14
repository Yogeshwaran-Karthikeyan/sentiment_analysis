"""
Database service — thin wrapper around consumer/storage.py for the API layer.
"""

import sys
import os

# Add project root to path so we can import consumer.storage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from consumer.storage import (
    init_db,
    get_recent,
    get_stats,
    get_trend,
    get_kpis,
    get_emotion_counts,
)


class DBService:
    """Stateless service class for database operations."""

    @staticmethod
    def initialize():
        """Create tables if they don't exist."""
        init_db()

    @staticmethod
    def fetch_recent(n: int = 100, platform: str = None, label: str = None) -> list:
        """Fetch last N sentiment records with optional filters."""
        return get_recent(n=n, platform=platform, label=label)

    @staticmethod
    def fetch_stats(minutes: int = 5) -> dict:
        """Get aggregate stats for the last N minutes."""
        return get_stats(minutes=minutes)

    @staticmethod
    def fetch_trend(interval: str = "1min", minutes: int = 30) -> list:
        """Get time-bucketed sentiment counts."""
        return get_trend(interval=interval, minutes=minutes)

    @staticmethod
    def fetch_kpis(minutes: int = 5) -> dict:
        """Get dashboard KPI metrics."""
        return get_kpis(minutes=minutes)

    @staticmethod
    def fetch_emotion_counts(minutes: int = 5) -> dict:
        """Get emotion label distribution counts."""
        return get_emotion_counts(minutes=minutes)


# Singleton instance
db_service = DBService()

