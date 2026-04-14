from safetensors.torch import load_file
sd = load_file("models/emotion_model/emotion_model_final/model.safetensors")
cl = [k for k in sd if "classifier" in k.lower() or "head" in k.lower()]
print("CLASSIFIER_KEYS=" + str(cl))
print("TOTAL_KEYS=" + str(len(sd)))

# Check if classifier weights exist
for k in sd:
    if "classifier" in k:
        print(f"FOUND: {k} shape={sd[k].shape}")

# Check full_model.pt
import torch
pt = torch.load("models/emotion_model/emotion_model_final/full_model.pt", map_location="cpu", weights_only=False)
print("PT_TYPE=" + str(type(pt)))
if isinstance(pt, dict):
    ptcl = [k for k in pt if "classifier" in k.lower()]
    print("PT_CLASSIFIER=" + str(ptcl))
    # Check for nested state_dict
    for key in ["state_dict", "model_state_dict", "model"]:
        if key in pt:
            print(f"NESTED_KEY={key}")
            inner = pt[key]
            if isinstance(inner, dict):
                icl = [k for k in inner if "classifier" in k.lower()]
                print(f"INNER_CLASSIFIER={icl}")
