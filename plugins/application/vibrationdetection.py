import cv2
import numpy as np
import time
import logging
from typing import Dict, Any
from datetime import datetime
from .task import Task

logger = logging.getLogger("VibrationDetection")

class VibrationDetection(Task):
    """
    Vibration detection using MSE in ROI.
    """

    def _load_resources(self) -> None:
        self.roi = self.config.get("roi", {"x": 0, "y": 0, "width": 100, "height": 100})
        self.MOTION_BLUR = self.config.get("motion_blur", False)
        self.mes_score = self.config.get("mse_threshold", 1000.0)
        self.STABLE_THRESHOLD = self.config.get("stable_threshold", 5.0)

        self.frame_gray_p = None
        self.stable_time = 0
        self.video_start_time = time.time()
        self.last_plc_signal_time = 0
        self.title = self.config.get("title", "Vibration Detection")

        self.last_detection_state = False

    def run(self, frame: object) -> Dict[str, Any]:
        annotated = frame.frame.copy()
        # annotated = frame.copy()
        roi = self.roi
        x, y, w, h = roi["x"], roi["y"], roi["width"], roi["height"]

        if self.MOTION_BLUR:
            frame_proc = cv2.GaussianBlur(annotated, (3, 3), 0)
        else:
            frame_proc = annotated

        frame_gray = cv2.cvtColor(frame_proc, cv2.COLOR_BGR2GRAY)
        roi_gray = frame_gray[y:y+h, x:x+w]

        vibration_status = "Initializing..."
        detected = False
        db_payload = None  # For DB insert

        if self.frame_gray_p is not None:
            prev_roi_gray = self.frame_gray_p[y:y+h, x:x+w]
            mse = self._mse(roi_gray, prev_roi_gray)

            if mse > self.mes_score:
                self.stable_time = 0
                self.video_start_time = time.time()
                vibration_status = "Vibration Detected!"
                detected = True
                self.last_detection_state = True  # persist vibration state

                # Prepare DB payload when vibration is detected
                current_time = str(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
                db_payload = {
                    "query": "INSERT INTO detections.vibrationdetection (timestamp, mse_value) VALUES (%s, %s)",
                    "params": (current_time, float(mse))
                }

            else:
                self.stable_time += (time.time() - self.video_start_time)
                self.video_start_time = time.time()
                if self.stable_time > self.STABLE_THRESHOLD:
                    vibration_status = "No Vibration detected"
                    self.last_detection_state = False  # stable state
                else:
                    vibration_status = "Vibration Detected!"
                detected = self.last_detection_state  # keep previous alert active

            logger.info(f"[MSE: {mse:.2f}] Status: {vibration_status}")

        self.frame_gray_p = frame_gray

        # Draw ROI box
        cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Set color based on detection state (persistent)
        status_color = (0, 0, 255) if self.last_detection_state else (0, 255, 0)
        cv2.putText(annotated, vibration_status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)

        return {
            "status": vibration_status,
            "frame": annotated,
            "query": db_payload["query"] if db_payload else None,
            "params": db_payload["params"] if db_payload else None
        }

    def _mse(self, img1: np.ndarray, img2: np.ndarray) -> float:
        err = np.mean((img1.astype("float") - img2.astype("float")) ** 2)
        return err

    def _apply_config(self, updates: Dict[str, Any]) -> None:
        if "mse_threshold" in updates:
            self.mes_score = updates["mse_threshold"]
        if "roi" in updates:
            self.roi = updates["roi"]
        if "motion_blur" in updates:
            self.MOTION_BLUR = updates["motion_blur"]
        if "stable_threshold" in updates:
            self.STABLE_THRESHOLD = updates["stable_threshold"]
