"""
Twitter Kafka Producer — streams real tweets via Twitter API v2.
Filters English tweets by configurable keywords, pushes to Kafka.
"""

import json
import sys
import os
import uuid
from datetime import datetime, timezone

import tweepy
from kafka import KafkaProducer
from kafka.errors import KafkaError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from producer.config import (
    KAFKA_BROKER,
    KAFKA_TOPIC,
    TWITTER_KEYWORDS,
    get_twitter_bearer_token,
)


class SentimentStreamClient(tweepy.StreamingClient):
    """
    Tweepy v2 streaming client that forwards tweets to a Kafka topic.
    Filters for English-only, non-retweet tweets matching configured keywords.
    """

    def __init__(self, bearer_token: str, producer: KafkaProducer, **kwargs):
        super().__init__(bearer_token, **kwargs)
        self.producer = producer
        self.message_count = 0

    def on_tweet(self, tweet: tweepy.Tweet):
        """Called when a matching tweet is received."""
        # Skip retweets
        if tweet.text.startswith("RT @"):
            return

        message = {
            "id": str(uuid.uuid4()),
            "text": tweet.text,
            "platform": "twitter",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user": f"tw_user_{tweet.author_id}" if tweet.author_id else "unknown",
        }

        try:
            self.producer.send(
                KAFKA_TOPIC,
                key="twitter",
                value=message,
            )
            self.message_count += 1

            if self.message_count % 10 == 0:
                print(f"📊 Forwarded {self.message_count} tweets to Kafka")

        except KafkaError as e:
            print(f"❌ Kafka send error: {e}")

    def on_errors(self, errors):
        """Handle streaming errors from Twitter API."""
        print(f"⚠️  Twitter stream errors: {errors}")
        # Return False to disconnect on critical errors
        if any(e.get("disconnect_type") for e in errors if isinstance(e, dict)):
            return False
        return True

    def on_connection_error(self):
        """Handle connection failures."""
        print("❌ Twitter stream connection error. Reconnecting in 10s...")
        import time
        time.sleep(10)


def create_kafka_producer() -> KafkaProducer:
    """Create a Kafka producer with JSON serialization."""
    print(f"🔌 Connecting to Kafka at {KAFKA_BROKER}...")
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8") if k else None,
        acks="all",
        retries=3,
    )
    print("✅ Kafka producer connected!")
    return producer


def setup_stream_rules(client: SentimentStreamClient, keywords: list):
    """
    Clear existing rules and add new keyword-based filter rules.
    Each keyword becomes a separate rule for the filtered stream.
    """
    # Remove all existing rules
    existing_rules = client.get_rules()
    if existing_rules.data:
        rule_ids = [rule.id for rule in existing_rules.data]
        client.delete_rules(rule_ids)
        print(f"🗑️  Cleared {len(rule_ids)} existing stream rules")

    # Add new rules — filter for English, non-retweet tweets
    rules = []
    for keyword in keywords:
        rule_value = f"{keyword.strip()} lang:en -is:retweet"
        rules.append(tweepy.StreamRule(value=rule_value, tag=keyword.strip()))

    client.add_rules(rules)
    print(f"✅ Added {len(rules)} stream rules: {keywords}")


def run_twitter_producer():
    """Main entry point — connect to Twitter stream and forward to Kafka."""
    # Validate Twitter token (will raise ConfigError if missing)
    bearer_token = get_twitter_bearer_token()

    # Create Kafka producer
    producer = create_kafka_producer()

    # Create streaming client
    client = SentimentStreamClient(
        bearer_token=bearer_token,
        producer=producer,
        wait_on_rate_limit=True,
    )

    # Set up stream filter rules
    print(f"🐦 Setting up Twitter stream for keywords: {TWITTER_KEYWORDS}")
    setup_stream_rules(client, TWITTER_KEYWORDS)

    # Start streaming — this blocks until disconnected
    print("🚀 Twitter stream started! Listening for tweets...")
    print("   Press Ctrl+C to stop\n")

    try:
        client.filter(
            tweet_fields=["author_id", "created_at", "lang"],
            threaded=False,
        )
    except KeyboardInterrupt:
        print(f"\n🛑 Stopping Twitter stream...")
        print(f"📝 Total tweets forwarded: {client.message_count}")
    finally:
        producer.flush()
        producer.close()
        client.disconnect()


if __name__ == "__main__":
    run_twitter_producer()
