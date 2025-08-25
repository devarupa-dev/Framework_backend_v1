import json
import os
import hashlib
from copy import deepcopy
from main import pending_updates

# File paths
CAMERAS_PATH = os.path.join("config", "cameras.json")
PLUGINS_PATH = os.path.join("config", "plugins.json")
MAPPINGS_PATH = os.path.join("config", "mappings.json")
MERGED_CONFIG_PATH = os.path.join("config", "recipe_final.json")

def load_json(path):
    """Load a JSON file from disk."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing file: {path}")
    with open(path, "r") as f:
        return json.load(f)

def deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge two dictionaries (override takes priority)."""
    result = base.copy()
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(result.get(k), dict):
            result[k] = deep_merge(result[k], v)
        else:
            result[k] = v
    return result

def make_task_id(cam_id: str, app_id: str, config: dict) -> str:
    """
    Generate a stable unique task ID from camera ID, application ID, and config.
    Uses an MD5 hash to avoid very long strings.
    """
    raw_str = json.dumps({
        "camera_id": cam_id,
        "application_id": app_id,
        "config": config
    }, sort_keys=True)
    hash_part = hashlib.md5(raw_str.encode()).hexdigest()[:8]
    return f"{app_id}__{cam_id}__{hash_part}"

def main():
    # Load configs
    cameras = load_json(CAMERAS_PATH)
    plugins = load_json(PLUGINS_PATH)
    mappings = load_json(MAPPINGS_PATH)

    merged_entries = []

    for mapping in mappings:
        cam_id = mapping["camera"]
        app_id = mapping["application"]
        override_config = mapping.get("config", {})

        if cam_id not in cameras:
            raise ValueError(f"Camera '{cam_id}' not found in cameras.json")
        if app_id not in plugins:
            raise ValueError(f"Application '{app_id}' not found in plugins.json")

        camera_cfg = deepcopy(cameras[cam_id])
        plugin_cfg = deepcopy(plugins[app_id])

        # Merge plugin config with overrides (only config key)
        merged_plugin_cfg = deep_merge(plugin_cfg, {"config": override_config})

        # Create stable task_id
        task_id = make_task_id(cam_id, app_id, merged_plugin_cfg.get("config", {}))

        merged_entries.append({
            "task_id": task_id,
            "camera_id": cam_id,
            "application_id": app_id,
            "application": merged_plugin_cfg
        })

    # Save merged config
    with open(MERGED_CONFIG_PATH, "w") as f:
        json.dump(merged_entries, f, indent=2)

    pending_updates["cameras"] = True
    pending_updates["tasks"] = True 
    print("Setting pending updates to true flag is done....")

    print(f"Merged config written to {MERGED_CONFIG_PATH}")
    print(json.dumps(merged_entries, indent=2))

if __name__ == "__main__":
    main()
