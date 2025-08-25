import json, asyncio
from pathlib import Path
from typing import Any,Dict
from fastapi import HTTPException, APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["Trigger"])
connected_clients: set[WebSocket] = set()

# Flag that signals "tasks are ready"
tasks_ready = asyncio.Event()

@router.websocket("/task/ws/trigger")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connected_clients.add(ws)
    try:
        while True:
            # Wait until flag is set
            await tasks_ready.wait()
            # Send notification to client
            await ws.send_text("ready")
            # Optional: clear the flag so we only notify once
            tasks_ready.clear()
            # Also read client messages if needed (non-blocking)
            try:
                data = await asyncio.wait_for(ws.receive_text(), timeout=0.1)
                print(f"Client says: {data}")
            except asyncio.TimeoutError:
                pass
    except WebSocketDisconnect:
        connected_clients.remove(ws)

def load_data(file_path: str):
    """
    Load JSON from a file path and return it as a Python object.

    Opens the file at `file_path` and attempts to deserialize its contents
    using `json.load()`. If the file does not exist, this function returns
    an empty list.

    Args:
        file_path (str): Path to the JSON file to load.

    Returns:
        object: Parsed JSON content (e.g., dict or list), or an empty list
        if the file is missing.
    """
    try:
        with open(file_path) as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_data(save_path: str, data):
    """
    Save data as JSON to a specified file path, ensuring the directory exists.

    Creates any missing parent directories before writing. Opens the target file
    in write mode ('w'), which overwrites existing content or creates the file if
    it doesn't yet exist.

    Args:
        save_path (str): File path where the data should be saved.
        data: A Python object serializable by the `json` module (e.g., dict or list).
    """
    Path(save_path).parent.mkdir(parents=True, exist_ok=True)
    with open(save_path, "w") as f:
        json.dump(data, f, indent=2)

def filter_log_by_flags(flags: dict, logs_file: str):
    """
    Filter log file lines by flag-based categories, returning matching entries.

    Reads each line from `logs_file` and checks if any enabled flag's keyword
    (derived from the flag key) is present in the line. Flag keys should be strings
    (e.g., "system_logs"), and if a flag is set to True, the function looks for
    the first part of the key (before an underscore), in uppercase, within each line.
    Lines matching the criteria are grouped by flag key.

    Args:
        flags (dict): Mapping of flag names (str) to booleans indicating whether
                      to include matching log lines.
        logs_file (str): Path to the text file containing log lines.

    Returns:
        dict: A dictionary with the same keys as `flags` (for those enabled), each
              mapping to a list of log lines where the uppercase version of the
              flag key's prefix appears.
    """
    filtered = {key: [] for key in flags if flags[key]}
    with open(logs_file, "r") as f:
        for line in f:
            for key, enabled in flags.items():
                if enabled and key.upper().split('_')[0] in line:
                    filtered[key].append(line)
    return filtered

def change_json_struct(json_path: str) -> None:
    output_path = "config/cameras.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    inp = Path(json_path)
    raw = json.loads(inp.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Expected JSON list")

    # Load existing output structure, or initialize empty dict
    outp = Path(output_path)
    if outp.exists():
        existing = json.loads(outp.read_text(encoding="utf-8"))
    else:
        existing = {}
    
    for item in raw:
        original_id = item.get("id", "")
        cam_id = original_id[-2:] if len(original_id) >= 2 else original_id
        key = f"cam{cam_id}"
        
        devices_module = r"config/device_module.json"
        module_path = Path(devices_module)
        module_data: Dict[str, Any] = json.loads(module_path.read_text(encoding="utf-8"))
        existing[key] = {
                "cam_id": cam_id,
                "type": item.get("type"),
                "module": module_data[item.get("type")]["module"],
                "config": {
                    "stream_url": 0 if item.get("stream_url") == "0" else item.get("stream_url"),#item.get("stream_url"),
                    "resolution": module_data[item.get("type")]["resolution"]
                }
        }

    outp.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")

def map_json_struct(json_path: str) -> None:
    output_path = "config/mappings.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Expected JSON list")

    existing = [{}]
    outp = Path(output_path)
    if outp.exists():
        existing = json.loads(outp.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            existing = {}

    processed_data = []
    
    for item in raw:
        if "camera" in item and len(item["camera"]) > 0:
            camera_info = item["camera"][0]  # Get first camera
            
            processed_item = {
                "camera": camera_info.get("camera", ""),
                "application": item.get("name", ""),
                "config": {
                    "model_config": camera_info.get("modelConfig", {})
                }
            }
            processed_data.append(processed_item)
    
    # Save the processed data
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(processed_data, f, indent=2, ensure_ascii=False)

    from recipe_creator import main
    main()
    task_json_structure()

def task_json_structure(json_path=r"config/recipe_final.json") -> None:
    output_path = "config/task.json"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    raw = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Expected JSON list")

    existing = [{}]
    outp = Path(output_path)
    if outp.exists():
        existing = json.loads(outp.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            existing = {}

    processed_data = []

    devices_module = "config/cameras.json"
    device = json.loads(Path(devices_module).read_text(encoding="utf-8"))
    for task in raw:
            cam_id = task.get("camera_id",{})
            cam_key = device.get(cam_id, {}).get("config", {})
            print(cam_key)
            app_dict = task.get("application", {})
            print(app_dict)
            model = app_dict.get("config", {})
            print(model)
            app_id = task.get("application_id", "")
            # Split from right on underscore, max 1 split
            model_type = app_id.rsplit("_", 1)[-1] or app_id
            print(model_type)
            processed_item = {
                "task_id": task.get("task_id"),
                "device_id": cam_id,
                "device_stream_url": cam_key.get("stream_url"),
                "model": model_type,
                "modelConfig": model.get("model_config"),
                "config": app_dict.get("config"),
                "enabled": True
            }
            processed_data.append(processed_item)
    
    # Save the processed data
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(processed_data, f, indent=2, ensure_ascii=False)
    
    tasks_ready.set()
