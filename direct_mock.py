"""
Direct Mock Pipeline.
Bypasses Kafka and Spark — feeds mock data directly through the
custom RoBERTa GoEmotions model, writes to SQLite, and triggers
FastAPI WebSocket broadcasts.
"""

import sys
import os
import time
import random
from datetime import datetime, timezone
import httpx

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from producer.mock_producer import generate_message
from consumer.sentiment_model import SentimentAnalyzer
import consumer.storage as storage


def run_direct_mock():
    print("🚀 Starting Direct Mock Pipeline (GoEmotions — No Kafka/Spark required)...")

    # Initialize DB and Model
    storage.init_db()
    analyzer = SentimentAnalyzer.get_instance()
    print("✅ Model and Database initialized. Simulating real-time data...\n")

    batch_count = 0
    try:
        while True:
            # 1. Generate a mini-batch of messages
            batch_size = random.randint(10, 25)
            messages = [generate_message() for _ in range(batch_size)]

            # 2. Analyze Emotions
            texts = [m["text"] for m in messages]
            results = analyzer.analyze(texts)

            # 3. Format for Database
            records = []
            for msg, res in zip(messages, results):
                records.append({
                    "id": msg["id"],
                    "text": msg["text"],
                    "cleaned_text": msg["text"].lower(),
                    "platform": msg["platform"],
                    "user_id": msg["user"],
                    "emotion_label": res["label"],           # e.g. "joy", "anger"
                    "sentiment_label": res["sentiment"],     # POSITIVE / NEGATIVE / NEUTRAL
                    "sentiment_score": float(res["score"]),
                    "posted_at": msg["timestamp"],
                    "processed_at": datetime.now(timezone.utc).isoformat(),
                })

            # 4. Insert into SQLite
            storage.insert_results(records)

            # 5. Calculate Batch Stats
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

            # 6. Trigger FastAPI WebSocket broadcast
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
                httpx.post("http://localhost:8000/api/sentiment/batch-update", json=payload, timeout=2.0)
                batch_count += 1

                # Show emotion distribution in logs
                emotions = {}
                for r in records:
                    e = r["emotion_label"]
                    emotions[e] = emotions.get(e, 0) + 1
                top_emotions = sorted(emotions.items(), key=lambda x: -x[1])[:5]
                top_str = " | ".join(f"{e}:{c}" for e, c in top_emotions)

                if batch_count % 3 == 0:
                    print(f"📊 Batch #{batch_count} | {len(records)} posts | {pos}P {neg}N {neu}Neu")
                    print(f"   Top emotions: {top_str}")
            except Exception as e:
                print(f"⚠️ Failed to ping dashboard API: {e}")

            time.sleep(random.uniform(3.0, 6.0))

    except KeyboardInterrupt:
        print("\n🛑 Stopped Direct Mock Pipeline.")


if __name__ == "__main__":
    run_direct_mock()
