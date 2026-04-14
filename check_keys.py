from safetensors.torch import load_file
sd = load_file("models/emotion_model/emotion_model_final/model.safetensors")
print("Safetensors keys (first 15):")
for k, v in sorted(sd.items())[:15]:
    print(f"  {k}  {v.shape}")
print(f"  ... total {len(sd)} keys")

cl_keys = [k for k in sd if "classifier" in k.lower() or "head" in k.lower()]
print(f"\nClassifier keys: {cl_keys if cl_keys else 'NONE FOUND'}")

# Also check full_model.pt
import torch
pt = torch.load("models/emotion_model/emotion_model_final/full_model.pt", map_location="cpu")
if isinstance(pt, dict):
    pt_keys = list(pt.keys())
    print(f"\nfull_model.pt type: dict, keys: {pt_keys[:5]}")
    if "state_dict" in pt:
        sd2 = pt["state_dict"]
    elif "model_state_dict" in pt:
        sd2 = pt["model_state_dict"]
    else:
        sd2 = pt
    cl2 = [k for k in sd2 if "classifier" in k.lower()]
    print(f"PT classifier keys: {cl2}")
    for k, v in sorted(sd2.items())[:5]:
        if hasattr(v, 'shape'):
            print(f"  {k}  {v.shape}")
        else:
            print(f"  {k}  {type(v)}")
else:
    print(f"\nfull_model.pt type: {type(pt)}")
