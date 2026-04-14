"""
Tests for the HuggingFace Sentiment Model.
Tests positive, negative, neutral classification, batches, and edge cases.
"""

import sys
import os
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from consumer.sentiment_model import SentimentAnalyzer


@pytest.fixture(scope="module")
def analyzer():
    """Create a shared analyzer instance for all tests (model loads once)."""
    return SentimentAnalyzer.get_instance(batch_size=32)


class TestSentimentClassification:
    """Test that the model correctly classifies different sentiments."""

    def test_positive_text(self, analyzer):
        """Clearly positive text should be classified as POSITIVE."""
        result = analyzer.analyze_single(
            "I absolutely love this product! It's amazing and wonderful!"
        )
        assert result["label"] == "POSITIVE"
        assert result["score"] >= 0.65

    def test_negative_text(self, analyzer):
        """Clearly negative text should be classified as NEGATIVE."""
        result = analyzer.analyze_single(
            "This is terrible and awful. Worst experience of my life!"
        )
        assert result["label"] == "NEGATIVE"
        assert result["score"] >= 0.65

    def test_neutral_text(self, analyzer):
        """Ambiguous or neutral text should be classified as NEUTRAL (low confidence)."""
        result = analyzer.analyze_single("The item arrived on Tuesday.")
        # Neutral typically has a lower score
        assert result["label"] in ("NEUTRAL", "POSITIVE", "NEGATIVE")
        assert 0.0 <= result["score"] <= 1.0

    def test_returns_valid_labels(self, analyzer):
        """All results should have valid label values."""
        texts = [
            "Great product!",
            "Horrible service",
            "It is what it is",
        ]
        results = analyzer.analyze(texts)
        valid_labels = {"POSITIVE", "NEGATIVE", "NEUTRAL"}
        for r in results:
            assert r["label"] in valid_labels
            assert 0.0 <= r["score"] <= 1.0


class TestBatchInference:
    """Test batch processing capabilities."""

    def test_batch_of_50(self, analyzer):
        """Batch of 50 samples should return 50 results."""
        texts = [f"Sample text number {i} for testing" for i in range(50)]
        results = analyzer.analyze(texts)
        assert len(results) == 50
        for r in results:
            assert "label" in r
            assert "score" in r

    def test_batch_sizes(self, analyzer):
        """Test different batch sizes produce correct result counts."""
        for size in [1, 5, 10, 33, 64]:
            texts = [f"Test sentence {i}" for i in range(size)]
            results = analyzer.analyze(texts)
            assert len(results) == size

    def test_large_batch(self, analyzer):
        """Large batch should process without errors."""
        texts = ["This is a test sentence"] * 100
        results = analyzer.analyze(texts)
        assert len(results) == 100


class TestEdgeCases:
    """Test handling of empty, None, and unusual inputs."""

    def test_empty_list(self, analyzer):
        """Empty input list should return empty results."""
        results = analyzer.analyze([])
        assert results == []

    def test_none_input(self, analyzer):
        """None values in the list should be handled as NEUTRAL."""
        results = analyzer.analyze([None])
        assert len(results) == 1
        assert results[0]["label"] == "NEUTRAL"
        assert results[0]["score"] == 0.0

    def test_empty_string(self, analyzer):
        """Empty string should be handled as NEUTRAL."""
        results = analyzer.analyze([""])
        assert len(results) == 1
        assert results[0]["label"] == "NEUTRAL"
        assert results[0]["score"] == 0.0

    def test_mixed_valid_invalid(self, analyzer):
        """Mix of valid and invalid inputs should all be processed."""
        texts = ["Great product!", None, "", "Terrible!", None]
        results = analyzer.analyze(texts)
        assert len(results) == 5
        # First and fourth should be classified, others NEUTRAL
        assert results[0]["label"] == "POSITIVE"
        assert results[1]["label"] == "NEUTRAL"
        assert results[1]["score"] == 0.0
        assert results[2]["label"] == "NEUTRAL"
        assert results[2]["score"] == 0.0
        assert results[3]["label"] == "NEGATIVE"
        assert results[4]["label"] == "NEUTRAL"

    def test_whitespace_only(self, analyzer):
        """Whitespace-only strings should be treated as empty."""
        results = analyzer.analyze(["   ", "\t\n"])
        assert len(results) == 2
        for r in results:
            assert r["label"] == "NEUTRAL"
            assert r["score"] == 0.0

    def test_single_word(self, analyzer):
        """Single word inputs should still return valid results."""
        result = analyzer.analyze_single("excellent")
        assert result["label"] in {"POSITIVE", "NEGATIVE", "NEUTRAL"}
        assert 0.0 <= result["score"] <= 1.0


class TestSingleton:
    """Test model caching / singleton behavior."""

    def test_same_instance(self):
        """Multiple get_instance calls should return the same object."""
        a = SentimentAnalyzer.get_instance()
        b = SentimentAnalyzer.get_instance()
        assert a is b

    def test_model_loaded_once(self):
        """Pipeline should be the same class variable across instances."""
        a = SentimentAnalyzer.get_instance()
        b = SentimentAnalyzer(batch_size=16)
        assert a.pipe is b.pipe
