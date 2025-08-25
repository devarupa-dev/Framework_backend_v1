import os
import json

def load_json(path: str):
    if not os.path.exists(path):
        print(f"Config file not found: {path}")
        return {}
    with open(path, "r") as f:
        return json.load(f)