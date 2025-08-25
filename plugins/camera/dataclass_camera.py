from dataclasses import dataclass, field
from typing import Optional, Tuple
import numpy as np
import datetime
import cv2

@dataclass
class BaseFrameData:
    """
    Base structure for all frame types.
    Stores metadata common to any sensor output.
    """
    device_id: str
    frame: np.ndarray
    timestamp: datetime.datetime = field(default_factory=datetime.datetime.now)
    resolution: Optional[Tuple[int, int]] = None  # (width, height)
    fps: Optional[float] = None
    frame_number: Optional[int] = None
    device_name: Optional[str] = None


@dataclass
class RGBFrameData(BaseFrameData):
    """
    RGB camera frame (3-channel).
    """
    is_color: bool = True


@dataclass
class GrayFrameData(BaseFrameData):
    """
    Monochrome/Grayscale camera frame (1-channel).
    """
    is_color: bool = False


@dataclass
class ThermalFrameData(BaseFrameData):
    """
    Thermal camera frame.
    Includes temperature data and statistics.
    """
    temperature_data: Optional[np.ndarray] = None  # 2D temperature values
    temperature_unit: Optional[str] = None
    min_temp: Optional[float] = None
    max_temp: Optional[float] = None


@dataclass
class IRFrameData(BaseFrameData):
    """
    Infrared camera frame.
    May include processed heatmap or raw IR sensor data.
    """
    heatmap_data: Optional[np.ndarray] = None
    raw_ir_data: Optional[np.ndarray] = None

@dataclass
class ErrorFrameData(BaseFrameData):
    """
    Specialized frame structure for error states.
    Inherits from BaseFrameData so it's compatible wherever other frame types are used.
    """
    error_message: str = ""

    @staticmethod
    def create(camera_id: str, message: str, resolution: Tuple[int, int] = (1920, 1080)) -> "ErrorFrameData":
        """
        Create an error frame with a black background and text.
        """
        # Create a black background image
        img = np.zeros((resolution[1], resolution[0], 3), dtype=np.uint8)

        # Draw the error message text
        cv2.putText(
            img,
            message,
            org=(50, resolution[1] // 2),
            fontFace=cv2.FONT_HERSHEY_SIMPLEX,
            fontScale=2,
            color=(255, 255, 255),
            thickness=4,
            lineType=cv2.LINE_AA,
        )

        # Return an ErrorFrameData object with this image
        return ErrorFrameData(
            device_id=camera_id,
            frame=img,
            timestamp=datetime.datetime.now(),
            resolution=resolution,
            error_message=message
        )
