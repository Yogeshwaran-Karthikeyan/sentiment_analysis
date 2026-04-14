"""
Mock Kafka Producer — simulates ~500 social media posts per minute.
Uses Faker for realistic text and pre-written sentiment templates.
Pushes JSON messages to Kafka topic "social-sentiment".
"""

import json
import time
import uuid
import random
import signal
import sys
import os
from datetime import datetime, timezone

from faker import Faker
from kafka import KafkaProducer
from kafka.errors import KafkaError

# Import config from sibling module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from producer.config import KAFKA_BROKER, KAFKA_TOPIC, MOCK_PRODUCER_DELAY

fake = Faker()

# ── Sentiment Templates ─────────────────────────────────────
# Pre-written templates to ensure a mix of all three sentiments

POSITIVE_TEMPLATES = [
    "Absolutely loving the new {topic} features! This is amazing 🚀",
    "Just tried {topic} and I'm blown away by the results!",
    "{topic} is the best thing that happened this year, highly recommend!",
    "Great experience with {topic} today. Keep up the awesome work! 👏",
    "The future of {topic} looks incredibly promising and exciting!",
    "So impressed by how {topic} handles everything seamlessly.",
    "Can't stop talking about {topic} — it's a game changer!",
    "{topic} team deserves all the praise. Outstanding product!",
    "Finally, {topic} delivers exactly what we needed. Love it! ❤️",
    "Just had the best customer experience with {topic}. 5 stars!",
    "The innovation in {topic} space is truly remarkable right now.",
    "Upgraded to {topic} premium and it's worth every penny!",
    "My productivity doubled since I started using {topic}.",
    "{topic} just released an update and it's fantastic!",
    "Shoutout to {topic} for being consistently excellent.",
]

NEGATIVE_TEMPLATES = [
    "Really disappointed with {topic}. Expected so much more.",
    "{topic} keeps crashing on me. Worst experience ever 😤",
    "Stay away from {topic} — total waste of time and money.",
    "The latest {topic} update broke everything. Unacceptable!",
    "Can't believe how bad {topic} has become. Going to switch.",
    "{topic} customer support is absolutely terrible. No help at all.",
    "Losing trust in {topic} after today's incident. Very frustrated.",
    "The {topic} pricing is outrageous for what you actually get.",
    "{topic} promised features months ago and still nothing delivered.",
    "Had a horrible experience with {topic} today. Never again!",
    "Security concerns with {topic} are making me very nervous.",
    "{topic} is going downhill fast. Quality has dropped significantly.",
    "Waited 3 hours for {topic} support. This is ridiculous!",
    "The new {topic} UI is confusing and ugly. Please revert!",
    "Bugs everywhere in {topic}. Did they even test this release?",
]

NEUTRAL_TEMPLATES = [
    "Just read an article about {topic}. Interesting developments.",
    "Anyone else using {topic}? Looking for opinions.",
    "{topic} released a new version today. Checking it out.",
    "Comparing {topic} with alternatives. Need more data.",
    "The {topic} conference is happening next week. Anyone going?",
    "Saw a demo of {topic} at the meetup. It was okay.",
    "{topic} announced some changes. Will need to evaluate.",
    "Working with {topic} for a project. Standard experience so far.",
    "Does anyone know the {topic} roadmap for next quarter?",
    "Switched from one tool to {topic}. Still figuring it out.",
    "The {topic} documentation needs some updates I think.",
    "Learning about {topic} today. It has its pros and cons.",
    "Read the {topic} whitepaper. Some valid points made.",
    "{topic} market share seems stable. No major shifts.",
    "Attended a {topic} webinar. Fairly informative session.",
]

TOPICS = ["AI", "ChatGPT", "crypto", "blockchain", "machine learning",
          "cloud computing", "cybersecurity", "data science", "NFTs",
          "metaverse", "quantum computing", "5G", "IoT", "fintech"]

PLATFORMS = ["twitter", "reddit"]

# Weights: ~40% positive, ~30% negative, ~30% neutral
SENTIMENT_WEIGHTS = [0.4, 0.3, 0.3]


def generate_message() -> dict:
    """Generate a single mock social media message with realistic text."""
    topic = random.choice(TOPICS)

    # Pick sentiment category based on weights
    sentiment_choice = random.choices(
        ["positive", "negative", "neutral"],
        weights=SENTIMENT_WEIGHTS,
        k=1
    )[0]

    if sentiment_choice == "positive":
        text = random.choice(POSITIVE_TEMPLATES).format(topic=topic)
    elif sentiment_choice == "negative":
        text = random.choice(NEGATIVE_TEMPLATES).format(topic=topic)
    else:
        text = random.choice(NEUTRAL_TEMPLATES).format(topic=topic)

    # Occasionally add realistic embellishments
    if random.random() < 0.3:
        text += " " + fake.sentence(nb_words=random.randint(3, 8))
    if random.random() < 0.2:
        text = f"@{fake.user_name()} " + text
    if random.random() < 0.15:
        text += " #" + topic.replace(" ", "")

    return {
        "id": str(uuid.uuid4()),
        "text": text,
        "platform": random.choice(PLATFORMS),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "user": f"user_{fake.unique.random_int(min=10000, max=99999)}",
    }


def create_producer() -> KafkaProducer:
    """Create and return a KafkaProducer instance with JSON serialization."""
    print(f"🔌 Connecting to Kafka broker at {KAFKA_BROKER}...")
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8") if k else None,
        acks="all",
        retries=3,
        batch_size=16384,
        linger_ms=10,
    )
    print("✅ Connected to Kafka successfully!")
    return producer


def on_send_success(record_metadata):
    """Callback for successful message delivery."""
    pass  # Silent success — logged in batch stats


def on_send_error(excp):
    """Callback for failed message delivery."""
    print(f"❌ Message delivery failed: {excp}")


def run_producer(delay: float = MOCK_PRODUCER_DELAY):
    """
    Main producer loop — generates and sends mock social media messages.
    Default delay of 0.12s ≈ 500 messages per minute.
    """
    producer = create_producer()
    message_count = 0
    start_time = time.time()

    # Graceful shutdown on Ctrl+C
    running = True

    def signal_handler(sig, frame):
        nonlocal running
        print("\n🛑 Shutting down producer...")
        running = False

    signal.signal(signal.SIGINT, signal_handler)

    print(f"🚀 Mock producer started! Sending to topic '{KAFKA_TOPIC}'")
    print(f"   Delay between messages: {delay}s (~{int(60 / delay)} msgs/min)")
    print("   Press Ctrl+C to stop\n")

    try:
        while running:
            message = generate_message()

            # Use platform as partition key for consistent routing
            producer.send(
                KAFKA_TOPIC,
                key=message["platform"],
                value=message,
            ).add_callback(on_send_success).add_errback(on_send_error)

            message_count += 1

            # Print stats every 50 messages
            if message_count % 50 == 0:
                elapsed = time.time() - start_time
                rate = message_count / elapsed
                print(
                    f"📊 Sent {message_count} messages | "
                    f"Rate: {rate:.1f} msg/s | "
                    f"Elapsed: {elapsed:.0f}s"
                )

            time.sleep(delay)

    except KafkaError as e:
        print(f"❌ Kafka error: {e}")
    finally:
        # Flush remaining messages and close
        producer.flush()
        producer.close()
        elapsed = time.time() - start_time
        print(f"\n📝 Summary: Sent {message_count} messages in {elapsed:.1f}s")
        print(f"   Average rate: {message_count / max(elapsed, 1):.1f} msg/s")


if __name__ == "__main__":
    run_producer()
