"""
Producer configuration — loads environment variables with dotenv fallback.
Raises descriptive errors if required keys are missing.
"""

import os
import sys
from dotenv import load_dotenv

# Load .env file from project root (two levels up from producer/)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))


class ConfigError(Exception):
    """Raised when a required configuration key is missing."""
    pass


def _require(key: str) -> str:
    """Return the value of an env var or raise a clear error."""
    value = os.getenv(key)
    if not value:
        raise ConfigError(
            f"Required environment variable '{key}' is not set. "
            f"Copy .env.example to .env and fill in the value."
        )
    return value


def _optional(key: str, default: str) -> str:
    """Return the value of an env var or a default."""
    return os.getenv(key, default)


# ── Kafka ────────────────────────────────────────────────────
KAFKA_BROKER = _optional("KAFKA_BROKER", "localhost:9092")
KAFKA_TOPIC = _optional("KAFKA_TOPIC", "social-sentiment")

# ── Twitter API v2 ──────────────────────────────────────────
# Only validated when twitter_producer.py is run directly
def get_twitter_bearer_token() -> str:
    """Get the Twitter bearer token — only call when actually needed."""
    return _require("TWITTER_BEARER_TOKEN")

TWITTER_KEYWORDS = _optional("TWITTER_KEYWORDS", "AI,ChatGPT,crypto").split(",")

# ── FastAPI Backend ─────────────────────────────────────────
FASTAPI_URL = _optional("FASTAPI_URL", "http://localhost:8000")

# ── Spark ───────────────────────────────────────────────────
SPARK_MASTER = _optional("SPARK_MASTER", "local[*]")
SPARK_CHECKPOINT_DIR = _optional("SPARK_CHECKPOINT_DIR", "./checkpoints")

# ── Database ────────────────────────────────────────────────
DB_PATH = _optional("DB_PATH", "./sentiment.db")

# ── Producer Defaults ───────────────────────────────────────
MOCK_PRODUCER_DELAY = float(_optional("MOCK_PRODUCER_DELAY", "0.12"))
MOCK_PRODUCER_BATCH_SIZE = int(_optional("MOCK_PRODUCER_BATCH_SIZE", "500"))


if __name__ == "__main__":
    # Quick sanity check — print resolved config
    print("=== Producer Configuration ===")
    print(f"  KAFKA_BROKER        : {KAFKA_BROKER}")
    print(f"  KAFKA_TOPIC         : {KAFKA_TOPIC}")
    print(f"  FASTAPI_URL         : {FASTAPI_URL}")
    print(f"  SPARK_MASTER        : {SPARK_MASTER}")
    print(f"  DB_PATH             : {DB_PATH}")
    print(f"  TWITTER_KEYWORDS    : {TWITTER_KEYWORDS}")
    print(f"  MOCK_PRODUCER_DELAY : {MOCK_PRODUCER_DELAY}s")
    print("Config OK ✓")
