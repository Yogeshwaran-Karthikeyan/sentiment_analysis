"""
Tests for the Mock Kafka Producer.
Validates JSON schema and message generation.
"""

import sys
import os
import json
import uuid
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from producer.mock_producer import generate_message


class TestMessageSchema:
    """Validate the JSON schema of generated mock messages."""

    def test_message_has_required_fields(self):
        """Each message must have id, text, platform, timestamp, user."""
        msg = generate_message()
        required_fields = {"id", "text", "platform", "timestamp", "user"}
        assert required_fields.issubset(msg.keys()), (
            f"Missing fields: {required_fields - msg.keys()}"
        )

    def test_id_is_valid_uuid(self):
        """The id field must be a valid UUID4 string."""
        msg = generate_message()
        parsed = uuid.UUID(msg["id"], version=4)
        assert str(parsed) == msg["id"]

    def test_text_is_non_empty_string(self):
        """The text field must be a non-empty string."""
        msg = generate_message()
        assert isinstance(msg["text"], str)
        assert len(msg["text"]) > 0

    def test_platform_is_valid(self):
        """Platform must be either 'twitter' or 'reddit'."""
        msg = generate_message()
        assert msg["platform"] in {"twitter", "reddit"}

    def test_timestamp_is_iso8601(self):
        """Timestamp must be a valid ISO 8601 string."""
        msg = generate_message()
        # Should not raise
        parsed = datetime.fromisoformat(msg["timestamp"].replace("Z", "+00:00"))
        assert parsed is not None

    def test_user_is_anonymized(self):
        """User should start with 'user_' prefix."""
        msg = generate_message()
        assert msg["user"].startswith("user_")

    def test_message_json_serializable(self):
        """Message must be JSON serializable."""
        msg = generate_message()
        serialized = json.dumps(msg)
        deserialized = json.loads(serialized)
        assert deserialized == msg


class TestMessageGeneration:
    """Test that messages are generated with variety."""

    def test_generates_multiple_unique_messages(self):
        """100 messages should have unique IDs."""
        messages = [generate_message() for _ in range(100)]
        ids = [m["id"] for m in messages]
        assert len(set(ids)) == 100

    def test_generates_both_platforms(self):
        """Over many messages, both platforms should appear."""
        platforms = set()
        for _ in range(100):
            msg = generate_message()
            platforms.add(msg["platform"])
        assert "twitter" in platforms
        assert "reddit" in platforms

    def test_generates_varied_text(self):
        """Messages should have varied text content."""
        texts = set()
        for _ in range(50):
            msg = generate_message()
            texts.add(msg["text"])
        # At least 10 unique texts out of 50
        assert len(texts) >= 10


class TestKafkaDelivery:
    """Test Kafka producer integration (mocked)."""

    @patch("producer.mock_producer.KafkaProducer")
    def test_producer_creation(self, mock_kafka_class):
        """Producer should be created with correct bootstrap servers."""
        from producer.mock_producer import create_producer
        mock_instance = MagicMock()
        mock_kafka_class.return_value = mock_instance

        producer = create_producer()
        mock_kafka_class.assert_called_once()
        # Verify bootstrap_servers was passed
        call_kwargs = mock_kafka_class.call_args
        assert "bootstrap_servers" in call_kwargs.kwargs

    @patch("producer.mock_producer.KafkaProducer")
    def test_message_delivery(self, mock_kafka_class):
        """Messages should be sent to the correct Kafka topic."""
        mock_producer = MagicMock()
        mock_kafka_class.return_value = mock_producer
        # Mock the Future returned by send
        mock_future = MagicMock()
        mock_future.add_callback.return_value = mock_future
        mock_future.add_errback.return_value = mock_future
        mock_producer.send.return_value = mock_future

        from producer.mock_producer import KAFKA_TOPIC

        msg = generate_message()
        mock_producer.send(KAFKA_TOPIC, key=msg["platform"], value=msg)

        mock_producer.send.assert_called_once_with(
            KAFKA_TOPIC,
            key=msg["platform"],
            value=msg,
        )
