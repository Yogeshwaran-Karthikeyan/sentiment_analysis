"""Inspect the user's custom RoBERTa GoEmotions model."""
import sys
import torch
import numpy as np

MODEL_DIR = r"c:\Users\bala_yokii\sentiment_analysis\models\emotion_model\emotion_model_final"

print("=== THRESHOLDS ===")
t = np.load(f"{MODEL_DIR}/thresholds.npy")
print(f"Shape: {t.shape}")
print(f"Values: {t.tolist()}")
print()

print("=== MODEL ===")
m = torch.load(f"{MODEL_DIR}/full_model.pt", map_location="cpu", weights_only=False)
print(f"Type: {type(m).__name__}")
print(f"Module: {type(m).__module__}")
print()

# Check if it's a nn.Module
if isinstance(m, torch.nn.Module):
    print("=== MODEL ARCHITECTURE ===")
    for name, child in m.named_children():
        print(f"  {name}: {type(child).__name__}")
    print()
    
    print("=== STATE DICT KEYS ===")
    for k, v in m.state_dict().items():
        if 'classifier' in k or 'head' in k or 'fc' in k or 'out_proj' in k:
            print(f"  * {k}: {v.shape}")
elif isinstance(m, dict):
    print("=== DICT KEYS ===")
    for k in list(m.keys())[:20]:
        v = m[k]
        if isinstance(v, torch.Tensor):
            print(f"  {k}: {v.shape}")
        else:
            print(f"  {k}: {type(v).__name__}")

sys.stdout.flush()
