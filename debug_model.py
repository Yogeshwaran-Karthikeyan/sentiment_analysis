"""Debug the model loading and inference."""
import traceback
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from consumer.sentiment_model import SentimentAnalyzer
    print("Step 1: Import OK")
    
    analyzer = SentimentAnalyzer.get_instance()
    print("Step 2: Model loaded OK")
    
    result = analyzer.analyze_single("I love this!")
    print(f"Step 3: Inference OK -> {result}")
except Exception as e:
    print(f"ERROR: {e}")
    traceback.print_exc()
