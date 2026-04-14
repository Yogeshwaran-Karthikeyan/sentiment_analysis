"""
Combined Real-Time Pipeline.
─────────────────────────────────────────────────────────────
  🟢 Reddit  → REAL posts from live subreddits (no API key)
  🟡 Twitter → MOCK posts from realistic templates
─────────────────────────────────────────────────────────────
Both sources feed into the RoBERTa GoEmotions model, results
are stored in SQLite, and WebSocket broadcasts push live
updates to the React dashboard.

This script bypasses Kafka + Spark for local development.
In production, both producers would push to Kafka, and Spark
Structured Streaming would handle the processing.
"""

import sys
import os
import time
import random
from datetime import datetime, timezone

import requests as http_client

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from producer.mock_producer import generate_message as generate_twitter_mock
from producer.reddit_producer import fetch_from_multiple_subreddits
from consumer.sentiment_model import SentimentAnalyzer
import consumer.storage as storage


def run_combined_pipeline():
    print("=" * 65)
    print("  🚀 SentimentStream — Combined Real-Time Pipeline")
    print("=" * 65)
    print("  🟢 Reddit  : REAL posts from live subreddits")
    print("  🟡 Twitter : MOCK posts from realistic templates")
    print("  🧠 Model   : RoBERTa GoEmotions (28 emotions)")
    print("  📦 Storage : SQLite → FastAPI → WebSocket → Dashboard")
    print("=" * 65)
    print()

    # Initialize DB and Model
    storage.init_db()
    analyzer = SentimentAnalyzer.get_instance()
    print("✅ Model and Database ready. Starting pipeline...\n")

    batch_count = 0
    total_reddit = 0
    total_twitter = 0

    try:
        while True:
            messages = []

            # ── 1. Fetch REAL Reddit posts ──────────────────────
            try:
                reddit_posts = fetch_from_multiple_subreddits(
                    posts_per_sub=8,
                    sort=random.choice(["new", "hot", "rising"]),
                )
                messages.extend(reddit_posts)
                reddit_count = len(reddit_posts)
                total_reddit += reddit_count
            except Exception as e:
                print(f"  ⚠️  Reddit fetch error: {e}")
                reddit_count = 0

            # ── 2. Generate MOCK Twitter posts ─────────────────
            twitter_count = random.randint(8, 15)
            for _ in range(twitter_count):
                messages.append(generate_twitter_mock())
            total_twitter += twitter_count

            # Shuffle so Reddit and Twitter are mixed together
            random.shuffle(messages)

            if not messages:
                print("  ⚠️  No messages this cycle. Retrying...")
                time.sleep(5)
                continue

            # ── 3. Run Sentiment Analysis ──────────────────────
            texts = [m["text"] for m in messages]
            results = analyzer.analyze(texts)

            # ── 4. Format and store ────────────────────────────
            records = []
            for msg, res in zip(messages, results):
                records.append({
                    "id": msg["id"],
                    "text": msg["text"],
                    "cleaned_text": msg["text"].lower(),
                    "platform": msg["platform"],
                    "user_id": msg.get("user", "unknown"),
                    "emotion_label": res["label"],
                    "sentiment_label": res["sentiment"],
                    "sentiment_score": float(res["score"]),
                    "posted_at": msg["timestamp"],
                    "processed_at": datetime.now(timezone.utc).isoformat(),
                })

            storage.insert_results(records)

            # ── 5. Calculate batch stats ───────────────────────
            pos = sum(1 for r in records if r["sentiment_label"] == "POSITIVE")
            neg = sum(1 for r in records if r["sentiment_label"] == "NEGATIVE")
            neu = sum(1 for r in records if r["sentiment_label"] == "NEUTRAL")
            avg = sum(r["sentiment_score"] for r in records) / len(records)

            batch_time = datetime.now(timezone.utc).isoformat()
            stats = {
                "batch_time": batch_time,
                "total_count": len(records),
                "positive_count": pos,
                "negative_count": neg,
                "neutral_count": neu,
                "avg_score": avg,
            }
            batch_id = storage.insert_batch_stats(stats)

            # ── 6. Trigger WebSocket broadcast ─────────────────
            payload = {
                "batch_id": batch_id,
                "batch_time": batch_time,
                "total_count": len(records),
                "positive_count": pos,
                "negative_count": neg,
                "neutral_count": neu,
                "avg_score": avg,
            }

            try:
                http_client.post(
                    "http://localhost:8001/api/sentiment/batch-update",
                    json=payload,
                    timeout=2.0,
                )
            except Exception:
                pass  # Dashboard might not be running

            batch_count += 1

            # ── 7. Log batch summary ──────────────────────────
            # Count per-platform in this batch
            r_count = sum(1 for r in records if r["platform"] == "reddit")
            t_count = sum(1 for r in records if r["platform"] == "twitter")

            # Top emotions
            emotions = {}
            for r in records:
                e = r["emotion_label"]
                emotions[e] = emotions.get(e, 0) + 1
            top = sorted(emotions.items(), key=lambda x: -x[1])[:5]
            top_str = " | ".join(f"{e}:{c}" for e, c in top)

            print(f"📊 Batch #{batch_count:>3} │ "
                  f"🟢 Reddit: {r_count:>2} real │ "
                  f"🟡 Twitter: {t_count:>2} mock │ "
                  f"✅ {pos}P  ❌ {neg}N  ⬜ {neu}Neu")
            print(f"             │ Emotions: {top_str}")

            if batch_count % 5 == 0:
                print(f"    ── Totals: {total_reddit} Reddit (real) + "
                      f"{total_twitter} Twitter (mock) = "
                      f"{total_reddit + total_twitter} posts processed ──")

            # Wait before next cycle (Reddit rate limit: ~60 req/min)
            delay = random.uniform(8.0, 15.0)
            time.sleep(delay)

    except KeyboardInterrupt:
        print(f"\n{'=' * 65}")
        print(f"  🛑 Pipeline stopped.")
        print(f"  📊 Final totals:")
        print(f"     Reddit (real) : {total_reddit} posts")
        print(f"     Twitter (mock): {total_twitter} posts")
        print(f"     Total batches : {batch_count}")
        print(f"{'=' * 65}")


if __name__ == "__main__":
    run_combined_pipeline()
