# rtsp_camera.py
import cv2
import datetime
from typing import Optional
from camera_class import Camera
from dataclass_camera import RGBFrameData

class RTSPCamera(Camera):
    def __init__(self, config: dict, cam_id):
        super().__init__(config, cam_id)
        self.cap = None

    def connect(self) -> bool:
        url = self.config.get("stream_url")
        if url is None:
            return False

        self.cap = cv2.VideoCapture(url)
        if not self.cap.isOpened():
            self.connected = False
            return False

        self._apply_config(self.config)
        self.connected = True
        return True

    def disconnect(self) -> None:
        self.connected = False
        if self.cap is not None:
            self.cap.release()
        self.cap = None

    def fetch_frame(self) -> Optional[RGBFrameData]:
        if not self.cap or not self.connected:
            return None

        ret, frame = self.cap.read()
        if not ret or frame is None:
            self.connected = False
            return None

        return RGBFrameData(
            device_id=self.camera_id,
            frame=frame,
            timestamp=datetime.datetime.now(),
            resolution=(frame.shape[1], frame.shape[0]),
            fps=self.cap.get(cv2.CAP_PROP_FPS),
            frame_number=int(self.cap.get(cv2.CAP_PROP_POS_FRAMES)),
            device_name=self.config.get("name", f"RTSP-{self.camera_id}"),
            is_color=True
        )

    def _apply_config(self, updates: dict) -> None:
        if not self.cap or not self.cap.isOpened():
            return

        resolution = updates.get("resolution")
        if resolution and isinstance(resolution, (list, tuple)) and len(resolution) == 2:
            width, height = resolution
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        brightness = updates.get("brightness")
        if brightness is not None:
            self.cap.set(cv2.CAP_PROP_BRIGHTNESS, brightness)

        contrast = updates.get("contrast")
        if contrast is not None:
            self.cap.set(cv2.CAP_PROP_CONTRAST, contrast)
