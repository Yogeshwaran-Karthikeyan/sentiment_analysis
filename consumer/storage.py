"""
Storage Layer — SQLite database for sentiment results and batch statistics.
Provides CRUD operations, time-based queries, and aggregation functions.
"""

import os
import sqlite3
from datetime import datetime, timezone, timedelta
from typing import Optional


# Resolve DB path relative to project root
DB_PATH = os.getenv("DB_PATH", os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sentiment.db"
))


def get_connection() -> sqlite3.Connection:
    """Create a new SQLite connection with row factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # Better concurrent read performance
    conn.execute("PRAGMA synchronous=NORMAL")  # Faster writes, safe enough for dev
    return conn


def init_db():
    """Create tables if they don't exist. Called on application startup."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sentiment_results (
            id TEXT PRIMARY KEY,
            text TEXT,
            cleaned_text TEXT,
            platform TEXT,
            user_id TEXT,
            emotion_label TEXT,
            sentiment_label TEXT,
            sentiment_score REAL,
            posted_at TEXT,
            processed_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batch_stats (
            batch_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_time TEXT,
            total_count INTEGER,
            positive_count INTEGER,
            negative_count INTEGER,
            neutral_count INTEGER,
            avg_score REAL
        )
    """)

    # Create indexes for common query patterns
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sentiment_posted_at 
        ON sentiment_results(posted_at)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sentiment_label 
        ON sentiment_results(sentiment_label)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_sentiment_platform 
        ON sentiment_results(platform)
    """)
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_batch_time 
        ON batch_stats(batch_time)
    """)

    conn.commit()
    conn.close()
    print(f"✅ Database initialized at {DB_PATH}")


def insert_results(records: list):
    """
    Bulk insert sentiment analysis results.
    
    Args:
        records: List of dicts with keys matching sentiment_results columns.
                 Each dict should have: id, text, cleaned_text, platform,
                 user_id, sentiment_label, sentiment_score, posted_at, processed_at
    """
    if not records:
        return

    conn = get_connection()
    cursor = conn.cursor()

    cursor.executemany("""
        INSERT OR REPLACE INTO sentiment_results 
        (id, text, cleaned_text, platform, user_id, 
         emotion_label, sentiment_label, sentiment_score, posted_at, processed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            r["id"], r["text"], r["cleaned_text"], r["platform"],
            r["user_id"], r.get("emotion_label", ""), r["sentiment_label"],
            r["sentiment_score"], r["posted_at"], r["processed_at"]
        )
        for r in records
    ])

    conn.commit()
    conn.close()


def insert_batch_stats(stats: dict):
    """
    Insert a batch statistics record.
    
    Args:
        stats: Dict with keys: batch_time, total_count, positive_count,
               negative_count, neutral_count, avg_score
    """
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO batch_stats 
        (batch_time, total_count, positive_count, negative_count, 
         neutral_count, avg_score)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        stats["batch_time"], stats["total_count"],
        stats["positive_count"], stats["negative_count"],
        stats["neutral_count"], stats["avg_score"]
    ))

    batch_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return batch_id


def get_recent(
    n: int = 100,
    platform: Optional[str] = None,
    label: Optional[str] = None,
) -> list:
    """
    Fetch the last N sentiment records, optionally filtered by platform and label.
    
    Args:
        n: Number of records to return (default 100)
        platform: Filter by platform ("twitter", "reddit") or None for all
        label: Filter by sentiment label ("POSITIVE", "NEGATIVE", "NEUTRAL") or None
    
    Returns:
        List of dicts with all sentiment_results columns
    """
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM sentiment_results WHERE 1=1"
    params = []

    if platform and platform.lower() != "all":
        query += " AND platform = ?"
        params.append(platform.lower())

    if label and label.upper() != "ALL":
        query += " AND sentiment_label = ?"
        params.append(label.upper())

    query += " ORDER BY processed_at DESC LIMIT ?"
    params.append(n)

    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_stats(minutes: int = 5) -> dict:
    """
    Aggregate statistics for the last N minutes.
    
    Returns:
        Dict with: total, positive_count, negative_count, neutral_count, avg_score
    """
    conn = get_connection()
    cursor = conn.cursor()

    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()

    cursor.execute("""
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN sentiment_label = 'POSITIVE' THEN 1 ELSE 0 END) as positive_count,
            SUM(CASE WHEN sentiment_label = 'NEGATIVE' THEN 1 ELSE 0 END) as negative_count,
            SUM(CASE WHEN sentiment_label = 'NEUTRAL' THEN 1 ELSE 0 END) as neutral_count,
            COALESCE(AVG(sentiment_score), 0) as avg_score
        FROM sentiment_results
        WHERE processed_at >= ?
    """, (cutoff,))

    row = cursor.fetchone()
    conn.close()

    return {
        "total": row["total"] or 0,
        "positive_count": row["positive_count"] or 0,
        "negative_count": row["negative_count"] or 0,
        "neutral_count": row["neutral_count"] or 0,
        "avg_score": round(row["avg_score"] or 0, 4),
    }


def get_trend(interval: str = "1min", minutes: int = 30) -> list:
    """
    Get time-bucketed sentiment counts for charting.
    
    Args:
        interval: Bucket size — "1min", "5min", "15min"
        minutes: How far back in time to query
    
    Returns:
        List of dicts: [{time_bucket, positive, negative, neutral}, ...]
    """
    conn = get_connection()
    cursor = conn.cursor()

    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()

    # Map interval string to SQLite strftime format
    # SQLite doesn't have native interval bucketing, so we truncate timestamps
    if interval == "5min":
        # Truncate to 5-minute buckets
        time_expr = """
            strftime('%Y-%m-%dT%H:', processed_at) || 
            printf('%02d', (CAST(strftime('%M', processed_at) AS INTEGER) / 5) * 5) ||
            ':00'
        """
    elif interval == "15min":
        time_expr = """
            strftime('%Y-%m-%dT%H:', processed_at) || 
            printf('%02d', (CAST(strftime('%M', processed_at) AS INTEGER) / 15) * 15) ||
            ':00'
        """
    else:
        # Default: 1-minute buckets
        time_expr = "strftime('%Y-%m-%dT%H:%M:00', processed_at)"

    cursor.execute(f"""
        SELECT 
            {time_expr} as time_bucket,
            SUM(CASE WHEN sentiment_label = 'POSITIVE' THEN 1 ELSE 0 END) as positive,
            SUM(CASE WHEN sentiment_label = 'NEGATIVE' THEN 1 ELSE 0 END) as negative,
            SUM(CASE WHEN sentiment_label = 'NEUTRAL' THEN 1 ELSE 0 END) as neutral
        FROM sentiment_results
        WHERE processed_at >= ?
        GROUP BY time_bucket
        ORDER BY time_bucket ASC
    """, (cutoff,))

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_kpis(minutes: int = 5) -> dict:
    """
    Return high-level KPI metrics for the dashboard.
    
    Returns:
        Dict with: total_posts, dominant_sentiment, avg_confidence
    """
    stats = get_stats(minutes)

    # Determine dominant sentiment
    counts = {
        "POSITIVE": stats["positive_count"],
        "NEGATIVE": stats["negative_count"],
        "NEUTRAL": stats["neutral_count"],
    }
    dominant = max(counts, key=counts.get) if stats["total"] > 0 else "NEUTRAL"

    return {
        "total_posts": stats["total"],
        "dominant_sentiment": dominant,
        "avg_confidence": stats["avg_score"],
        "positive_count": stats["positive_count"],
        "negative_count": stats["negative_count"],
        "neutral_count": stats["neutral_count"],
    }


def get_emotion_counts(minutes: int = 5) -> dict:
    """
    Get counts for each emotion label within the time window.
    Returns dict: {emotion_name: count, ...}
    """
    conn = get_connection()
    cursor = conn.cursor()
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()

    cursor.execute("""
        SELECT emotion_label, COUNT(*) as cnt
        FROM sentiment_results
        WHERE processed_at >= ? AND emotion_label IS NOT NULL AND emotion_label != ''
        GROUP BY emotion_label
        ORDER BY cnt DESC
    """, (cutoff,))

    rows = cursor.fetchall()
    conn.close()
    return {row["emotion_label"]: row["cnt"] for row in rows}


if __name__ == "__main__":
    # Initialize the database
    init_db()
    print("\n📊 Database ready. Tables created:")
    print("   - sentiment_results (with emotion_label)")
    print("   - batch_stats")
