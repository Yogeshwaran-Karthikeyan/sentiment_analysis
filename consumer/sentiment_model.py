"""
Emotion Analysis Model — Custom RoBERTa fine-tuned on GoEmotions.
Performs batch inference with 28 emotion labels and multi-label classification.
"""

import os
import time
import json
import torch
import numpy as np
from typing import List, Optional
from safetensors.torch import load_file as load_safetensors
from transformers import RobertaConfig, RobertaModel, PreTrainedTokenizerFast


# GoEmotions 28 labels (alphabetical order as per the dataset)
EMOTION_LABELS = [
    "admiration", "amusement", "anger", "annoyance", "approval",
    "caring", "confusion", "curiosity", "desire", "disappointment",
    "disapproval", "disgust", "embarrassment", "excitement", "fear",
    "gratitude", "grief", "joy", "love", "nervousness",
    "optimism", "pride", "realization", "relief", "remorse",
    "sadness", "surprise", "neutral"
]

# Map each emotion to a sentiment category for dashboard aggregation
EMOTION_TO_SENTIMENT = {
    "admiration": "POSITIVE", "amusement": "POSITIVE", "approval": "POSITIVE",
    "caring": "POSITIVE", "curiosity": "POSITIVE", "desire": "POSITIVE",
    "excitement": "POSITIVE", "gratitude": "POSITIVE", "joy": "POSITIVE",
    "love": "POSITIVE", "optimism": "POSITIVE", "pride": "POSITIVE",
    "relief": "POSITIVE", "surprise": "POSITIVE",
    "anger": "NEGATIVE", "annoyance": "NEGATIVE", "disappointment": "NEGATIVE",
    "disapproval": "NEGATIVE", "disgust": "NEGATIVE", "embarrassment": "NEGATIVE",
    "fear": "NEGATIVE", "grief": "NEGATIVE", "nervousness": "NEGATIVE",
    "remorse": "NEGATIVE", "sadness": "NEGATIVE",
    "confusion": "NEUTRAL", "realization": "NEUTRAL", "neutral": "NEUTRAL",
}

# Emoji mapping for dashboard display
EMOTION_EMOJI = {
    "admiration": "🤩", "amusement": "😄", "anger": "😡", "annoyance": "😒",
    "approval": "👍", "caring": "🤗", "confusion": "😕", "curiosity": "🤔",
    "desire": "😍", "disappointment": "😞", "disapproval": "👎", "disgust": "🤢",
    "embarrassment": "😳", "excitement": "🎉", "fear": "😨", "gratitude": "🙏",
    "grief": "😢", "joy": "😊", "love": "❤️", "nervousness": "😰",
    "optimism": "🌟", "pride": "🦁", "realization": "💡", "relief": "😌",
    "remorse": "😔", "sadness": "😢", "surprise": "😲", "neutral": "😐",
}

MODEL_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "models", "emotion_model", "emotion_model_final"
)


class EmotionClassifier(torch.nn.Module):
    """RoBERTa + linear classifier for GoEmotions multi-label classification."""

    def __init__(self, roberta_model, num_labels=28):
        super().__init__()
        self.roberta = roberta_model
        self.classifier = torch.nn.Linear(768, num_labels)

    def forward(self, input_ids, attention_mask):
        outputs = self.roberta(input_ids=input_ids, attention_mask=attention_mask)
        cls_output = outputs.last_hidden_state[:, 0, :]  # CLS token
        logits = self.classifier(cls_output)
        return logits


class SentimentAnalyzer:
    """
    Wraps the custom RoBERTa GoEmotions model for emotion classification.
    Multi-label: each text can trigger multiple emotions.
    Returns the top emotion as primary label, with sentiment category.
    """

    _instance: Optional["SentimentAnalyzer"] = None
    _model = None
    _tokenizer = None
    _thresholds = None

    def __init__(self, batch_size: int = 32):
        self.batch_size = batch_size

        if SentimentAnalyzer._model is None:
            print(f"🧠 Loading custom RoBERTa GoEmotions model from {MODEL_DIR}...")
            start = time.time()

            # 1. Load tokenizer from local directory (vocab.json + merges.txt)
            from transformers import RobertaTokenizerFast
            SentimentAnalyzer._tokenizer = RobertaTokenizerFast.from_pretrained(MODEL_DIR)

            # 2. Build RoBERTa from local config (no download)
            config = RobertaConfig.from_pretrained(MODEL_DIR)
            roberta_base = RobertaModel(config)

            # 3. Build classifier architecture
            model = EmotionClassifier(roberta_base, num_labels=28)

            # 4. Load weights from full_model.pt (includes classifier head)
            #    Note: model.safetensors is missing classifier.weight/bias,
            #    so we load from the complete checkpoint instead.
            full_model_path = os.path.join(MODEL_DIR, "full_model.pt")
            state_dict = torch.load(full_model_path, map_location="cpu", weights_only=False)
            model.load_state_dict(state_dict, strict=True)
            model.eval()

            SentimentAnalyzer._model = model

            # 5. Load per-class thresholds
            SentimentAnalyzer._thresholds = np.load(
                os.path.join(MODEL_DIR, "thresholds.npy")
            )

            load_time = time.time() - start
            print(f"✅ GoEmotions model loaded in {load_time:.2f}s ({len(EMOTION_LABELS)} emotions)")

        self.model = SentimentAnalyzer._model
        self.tokenizer = SentimentAnalyzer._tokenizer
        self.thresholds = SentimentAnalyzer._thresholds

    @classmethod
    def get_instance(cls, batch_size: int = 32) -> "SentimentAnalyzer":
        if cls._instance is None:
            cls._instance = cls(batch_size=batch_size)
        return cls._instance

    def analyze(self, texts: List[str]) -> List[dict]:
        """
        Perform emotion analysis on a batch of texts.

        Returns list of dicts:
          - label: primary emotion (e.g. "joy", "anger")
          - sentiment: mapped sentiment ("POSITIVE", "NEGATIVE", "NEUTRAL")
          - score: confidence of primary emotion
          - emotions: dict of all emotions above threshold with scores
        """
        if not texts:
            return []

        # Sanitize inputs
        cleaned_texts = []
        valid_flags = []
        for text in texts:
            if text is None or not isinstance(text, str) or text.strip() == "":
                cleaned_texts.append("neutral text")
                valid_flags.append(False)
            else:
                cleaned_texts.append(text.strip())
                valid_flags.append(True)

        # Process in batches
        all_results = []
        for batch_start in range(0, len(cleaned_texts), self.batch_size):
            batch = cleaned_texts[batch_start:batch_start + self.batch_size]
            batch_flags = valid_flags[batch_start:batch_start + self.batch_size]

            # Tokenize
            encoding = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            )

            # Inference
            with torch.no_grad():
                logits = self.model(
                    input_ids=encoding["input_ids"],
                    attention_mask=encoding["attention_mask"],
                )
                probabilities = torch.sigmoid(logits).numpy()

            # Process each sample
            for i, (probs, was_valid) in enumerate(zip(probabilities, batch_flags)):
                if not was_valid:
                    all_results.append({
                        "label": "neutral",
                        "sentiment": "NEUTRAL",
                        "score": 0.0,
                        "emotions": {"neutral": 1.0},
                    })
                    continue

                # Get emotions above threshold
                active_emotions = {}
                for j, (prob, threshold) in enumerate(zip(probs, self.thresholds)):
                    if prob >= threshold:
                        active_emotions[EMOTION_LABELS[j]] = round(float(prob), 4)

                # Fallback: if no emotion passes threshold, use highest prob
                if not active_emotions:
                    top_idx = int(np.argmax(probs))
                    active_emotions[EMOTION_LABELS[top_idx]] = round(float(probs[top_idx]), 4)

                # Primary emotion = highest probability among active ones
                primary = max(active_emotions, key=active_emotions.get)
                sentiment = EMOTION_TO_SENTIMENT.get(primary, "NEUTRAL")

                all_results.append({
                    "label": primary,
                    "sentiment": sentiment,
                    "score": round(float(active_emotions[primary]), 4),
                    "emotions": active_emotions,
                })

        return all_results

    def analyze_single(self, text: str) -> dict:
        results = self.analyze([text])
        return results[0] if results else {"label": "neutral", "sentiment": "NEUTRAL", "score": 0.0, "emotions": {}}


if __name__ == "__main__":
    analyzer = SentimentAnalyzer.get_instance()

    test_texts = [
        "I absolutely love this product! Best purchase ever!",
        "Terrible experience, worst customer service I've ever seen.",
        "The meeting is scheduled for 3pm tomorrow.",
        "I'm so scared about what might happen next.",
        "This is hilarious! Can't stop laughing 😂",
        "Thank you so much for your help, I really appreciate it!",
    ]

    print("\n🔬 Emotion Analysis Results:")
    print("-" * 70)
    for text in test_texts:
        result = analyzer.analyze_single(text)
        emoji = EMOTION_EMOJI.get(result["label"], "")
        emotions_str = ", ".join(f"{k}:{v:.2f}" for k, v in result["emotions"].items())
        print(f"  {emoji} [{result['label']:>15}] ({result['sentiment']:>8}) → {text[:50]}")
        print(f"     Emotions: {emotions_str}")
