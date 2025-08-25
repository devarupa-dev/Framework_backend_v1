# camera_class.py
from abc import ABC, abstractmethod
from typing import Generator, Optional, Callable
from .dataclass_camera import BaseFrameData

class Camera(ABC):
    def __init__(self, config: dict, cam_id):
        self.config = config
        self.connected = False
        self.camera_id = cam_id

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def fetch_frame(self) -> Optional[BaseFrameData]:
        pass

    def stream_frames(self, on_stop: Optional[Callable] = None) -> Generator[BaseFrameData, None, None]:
        while True:
            frame_data = self.fetch_frame()
            if frame_data is not None:
                yield frame_data
            else:
                if on_stop:
                    on_stop("Camera disconnected")
                break

    def is_connected(self) -> bool:
        """
        Check if the camera is currently connected.
        :return: True if connected, else False
        """
        return self.connected

    def get_info(self) -> dict:
        """
        Return metadata about the camera (type, serial, resolution, etc.).
        :return: Dictionary of camera metadata
        """
        return {
            "camera_id": self.camera_id,
            "camera_type": self.__class__.__name__,
            "connected": self.connected,
            "config": self.config,
        }

    def update_config(self, updates: dict) -> None:
        """
        Dynamically update the camera configuration.
        Subclasses should override this to apply changes to hardware.
        """
        self.config.update(updates)
        self._apply_config(updates)

    @abstractmethod
    def _apply_config(self, updates: dict) -> None:
        """
        Apply updated config values to the actual camera hardware.
        """
        pass