"""
Spark Structured Streaming Consumer — reads from Kafka, classifies sentiment,
stores results in SQLite, and notifies FastAPI to broadcast via WebSocket.
"""

import os
import sys
import re
import json
from datetime import datetime, timezone

import httpx
from pyspark.sql import SparkSession, DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, FloatType
)

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from consumer.sentiment_model import SentimentAnalyzer
from consumer.storage import init_db, insert_results, insert_batch_stats

# ── Configuration ────────────────────────────────────────────
KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "social-sentiment")
FASTAPI_URL = os.getenv("FASTAPI_URL", "http://localhost:8000")
SPARK_MASTER = os.getenv("SPARK_MASTER", "local[*]")
CHECKPOINT_DIR = os.getenv("SPARK_CHECKPOINT_DIR", "./checkpoints/sentiment-stream")

# Schema for incoming Kafka JSON messages
MESSAGE_SCHEMA = StructType([
    StructField("id", StringType(), True),
    StructField("text", StringType(), True),
    StructField("platform", StringType(), True),
    StructField("timestamp", StringType(), True),
    StructField("user", StringType(), True),
])


def clean_text(text: str) -> str:
    """
    Preprocess text for sentiment analysis:
    - Lowercase
    - Remove URLs
    - Remove @mentions
    - Remove hashtag symbols (keep the word)
    - Remove special characters
    - Strip extra whitespace
    """
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"http\S+|www\.\S+", "", text)       # Remove URLs
    text = re.sub(r"@\w+", "", text)                     # Remove @mentions
    text = re.sub(r"#", "", text)                        # Remove hashtag symbols
    text = re.sub(r"[^a-zA-Z0-9\s.,!?']", "", text)     # Remove special chars
    text = re.sub(r"\s+", " ", text).strip()             # Strip extra whitespace
    return text


# Register UDF for Spark SQL
clean_text_udf = F.udf(clean_text, StringType())


def create_spark_session() -> SparkSession:
    """Create and configure the Spark session with Kafka packages."""
    print("⚡ Initializing Spark session...")

    spark = (
        SparkSession.builder
        .appName("SentimentStreamProcessor")
        .master(SPARK_MASTER)
        .config(
            "spark.jars.packages",
            "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1"
        )
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.driver.memory", "2g")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )

    # Reduce Spark log noise
    spark.sparkContext.setLogLevel("WARN")
    print("✅ Spark session created")
    return spark


def process_batch(batch_df: DataFrame, batch_id: int):
    """
    Process a single micro-batch from Spark Structured Streaming.
    
    Steps:
    1. Collect texts from the batch
    2. Run sentiment analysis via HuggingFace model
    3. Store results in SQLite
    4. Notify FastAPI to broadcast via WebSocket
    """
    if batch_df.rdd.isEmpty():
        print(f"📭 Batch {batch_id}: empty, skipping")
        return

    # Collect the batch data as Python list
    rows = batch_df.collect()
    total = len(rows)
    print(f"\n📦 Batch {batch_id}: Processing {total} messages...")

    # Extract texts and clean them
    texts = [row["cleaned_text"] for row in rows]

    # Run sentiment analysis
    analyzer = SentimentAnalyzer.get_instance()
    sentiments = analyzer.analyze(texts)

    # Build result records
    now = datetime.now(timezone.utc).isoformat()
    records = []
    positive_count = 0
    negative_count = 0
    neutral_count = 0
    total_score = 0.0

    for row, sentiment in zip(rows, sentiments):
        label = sentiment["label"]
        score = sentiment["score"]

        records.append({
            "id": row["id"],
            "text": row["text"],
            "cleaned_text": row["cleaned_text"],
            "platform": row["platform"],
            "user_id": row["user"],
            "sentiment_label": label,
            "sentiment_score": score,
            "posted_at": row["timestamp"],
            "processed_at": now,
        })

        # Count sentiments for batch stats
        if label == "POSITIVE":
            positive_count += 1
        elif label == "NEGATIVE":
            negative_count += 1
        else:
            neutral_count += 1
        total_score += score

    avg_score = total_score / total if total > 0 else 0.0

    # Store results in SQLite
    insert_results(records)

    # Store batch statistics
    batch_stats = {
        "batch_time": now,
        "total_count": total,
        "positive_count": positive_count,
        "negative_count": negative_count,
        "neutral_count": neutral_count,
        "avg_score": round(avg_score, 4),
    }
    insert_batch_stats(batch_stats)

    # Log batch summary
    print(f"   ✅ Batch {batch_id} complete:")
    print(f"      Total: {total} | "
          f"Pos: {positive_count} | Neg: {negative_count} | Neu: {neutral_count}")
    print(f"      Avg Score: {avg_score:.4f}")

    # Notify FastAPI to trigger WebSocket broadcast
    try:
        response = httpx.post(
            f"{FASTAPI_URL}/api/sentiment/batch-update",
            json={
                "batch_id": batch_id,
                "batch_time": now,
                "total_count": total,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "neutral_count": neutral_count,
                "avg_score": round(avg_score, 4),
                # Include last 5 records for live feed
                "recent_records": records[-5:],
            },
            timeout=5.0,
        )
        if response.status_code == 200:
            print(f"      📡 FastAPI notified successfully")
        else:
            print(f"      ⚠️ FastAPI notification returned {response.status_code}")
    except Exception as e:
        print(f"      ⚠️ Could not notify FastAPI: {e}")


def run_consumer():
    """Main entry point — start the Spark Structured Streaming consumer."""
    # Initialize database tables
    init_db()

    # Create Spark session
    spark = create_spark_session()

    print(f"📡 Connecting to Kafka at {KAFKA_BROKER}, topic: {KAFKA_TOPIC}")

    # Read from Kafka as a streaming DataFrame
    raw_stream = (
        spark.readStream
        .format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BROKER)
        .option("subscribe", KAFKA_TOPIC)
        .option("startingOffsets", "latest")
        .option("maxOffsetsPerTrigger", 1000)
        .option("failOnDataLoss", "false")
        .load()
    )

    # Parse the Kafka value (bytes → string → JSON)
    parsed_stream = (
        raw_stream
        # Kafka value is binary — cast to string
        .selectExpr("CAST(value AS STRING) as json_str")
        # Parse JSON using the defined schema
        .select(
            F.from_json(F.col("json_str"), MESSAGE_SCHEMA).alias("data")
        )
        # Flatten the nested struct
        .select("data.*")
        # Apply text preprocessing
        .withColumn("cleaned_text", clean_text_udf(F.col("text")))
        # Filter out empty texts
        .filter(F.col("cleaned_text") != "")
    )

    # Start the streaming query with foreachBatch processing
    print("🚀 Starting Spark Structured Streaming consumer...")
    print(f"   Trigger interval: 5 seconds")
    print(f"   Checkpoint: {CHECKPOINT_DIR}")
    print("   Press Ctrl+C to stop\n")

    query = (
        parsed_stream.writeStream
        .foreachBatch(process_batch)
        .trigger(processingTime="5 seconds")
        .option("checkpointLocation", CHECKPOINT_DIR)
        .start()
    )

    try:
        query.awaitTermination()
    except KeyboardInterrupt:
        print("\n🛑 Stopping Spark consumer...")
        query.stop()
        spark.stop()
        print("✅ Consumer stopped gracefully")


if __name__ == "__main__":
    run_consumer()
