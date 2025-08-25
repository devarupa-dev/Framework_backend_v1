"""
Multi-threading only
"""
import importlib
import json
import hashlib
import time
import threading
from typing import Dict
from plugins.camera.dataclass_camera import ErrorFrameData, BaseFrameData
from plugins.camera.camera_class import Camera
lock = threading.Lock()


def load_camera_class(module_path: str, class_name: str):
    try:
        module = importlib.import_module(module_path)
        cls = getattr(module, class_name)
        # from plugins.camera.camera_class import Camera
        if not issubclass(cls, Camera):
            raise TypeError(f"{class_name} does not subclass Camera")
        return cls
    except Exception as e:
        print(f"Plugin load error: {module_path}.{class_name} - {e}")
        raise


def compute_config_hash(config: dict) -> str:
    return hashlib.md5(json.dumps(config, sort_keys=True).encode()).hexdigest()


class CameraWrapper:
    def __init__(self, module_path: str, class_name: str, config: dict, cam_id: str):
        CameraClass = load_camera_class(module_path, class_name)
        self.config = config
        self.cam_id = cam_id
        print(config,cam_id)
        self.camera = CameraClass(config, cam_id)
        self.frame_obj: BaseFrameData = ErrorFrameData.create(cam_id, "Device Not Connected")
        self.running = False
        self.grab_thread = None
        self.RECONNECT_PERIOD = 0.5

    def start(self):
        if not self.camera.connect():
            print(f"Initial connection failed for {self.config.get('stream_url', self.cam_id)}")
            return
        self.running = True
        self.grab_thread = threading.Thread(target=self._grab_frames, daemon=True)
        self.grab_thread.start()

    def _grab_frames(self):
        while self.running:
            if not self.camera.is_connected():
                self.frame_obj = ErrorFrameData.create(self.cam_id, "Device Not Connected")
                time.sleep(self.RECONNECT_PERIOD)
                self.camera.connect()
                continue

            try:
                frame_data = self.camera.fetch_frame()
                if isinstance(frame_data, BaseFrameData):
                    self.frame_obj = frame_data
                else:
                    self.frame_obj = ErrorFrameData.create(self.cam_id, "Invalid Frame Received")
                    self.camera.disconnect()
            except Exception:
                self.camera.disconnect()
                self.frame_obj = ErrorFrameData.create(self.cam_id, "Device Error")
            time.sleep(0.01)

    def read(self) -> BaseFrameData:
        return self.frame_obj

    def stop(self):
        self.running = False
        self.camera.disconnect()


class CameraThread(threading.Thread):
    def __init__(self, cam_id: str, module_path: str, class_name: str, config: dict, frame_dict: Dict[str, BaseFrameData]):
        super().__init__()
        self.cam_id = cam_id
        self.module_path = module_path
        self.class_name = class_name
        self.config = config  # store last applied config
        self.config_hash = compute_config_hash(config)
        self.frame_dict = frame_dict
        self.camera_wrapper = CameraWrapper(module_path, class_name, config, self.cam_id)
        self.running = True

    def run(self):
        self.camera_wrapper.start()
        while self.running:
            frame_obj = self.camera_wrapper.read()
            with lock:
                self.frame_dict[self.cam_id] = frame_obj
            time.sleep(0.01)

    def stop(self):
        self.running = False
        self.camera_wrapper.stop()

    def apply_config_update(self, new_config: dict):
        """Apply only changed config keys without restarting."""
        changed = {
            k: v for k, v in new_config.items()
            if self.config.get(k) != v
        }
        if changed:
            try:
                print(f"Applying config changes to {self.cam_id}: {changed}")
                self.camera_wrapper.camera.update_config(changed)
                self.config.update(changed)
                self.config_hash = compute_config_hash(self.config)
            except Exception as e:
                print(f"Failed to apply config update for {self.cam_id}: {e}")


class CameraManager:
    def __init__(self, cameras_path):
        self.cameras_path = cameras_path
        self.camera_threads: Dict[str, CameraThread] = {}
        self.frame_dict: Dict[str, BaseFrameData] = {}
        self.lock = threading.Lock()

    def load_json(self, path):
        with open(path, "r") as f:
            return json.load(f)

    def update_cameras(self):
        camera_config = self.load_json(self.cameras_path)
        current_cam_ids = set(self.camera_threads.keys())
        new_cam_ids = set(camera_config.keys())

        # Start new cameras
        for cam_id in new_cam_ids - current_cam_ids:
            cam_data = camera_config[cam_id]
            print(f"Starting camera thread: {cam_id}")
            thread = CameraThread(
                cam_id,
                cam_data["module"],
                cam_data["type"],
                cam_data["config"],
                self.frame_dict
            )
            self.camera_threads[cam_id] = thread
            thread.start()

        # Update configs for existing cameras (hot apply)
        for cam_id in new_cam_ids & current_cam_ids:
            cam_data = camera_config[cam_id]
            new_config = cam_data["config"]
            thread = self.camera_threads[cam_id]
            if thread.config_hash != compute_config_hash(new_config):
                thread.apply_config_update(new_config)

        # Stop removed cameras
        for cam_id in current_cam_ids - new_cam_ids:
            print(f"Stopping removed camera: {cam_id}")
            self.camera_threads[cam_id].stop()
            self.camera_threads[cam_id].join()
            del self.camera_threads[cam_id]
            with self.lock:
                self.frame_dict.pop(cam_id, None)
