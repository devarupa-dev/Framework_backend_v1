# import numpy as np
# from typing import Dict, Any, List
# from ultralytics import YOLO
# from .Task import Task

# class ObjectDetection(Task):
#     """
#     Object detection using Ultralytics YOLOv8.
#     """

#     def _load_resources(self) -> None:
#         model_path = self.config.get("model_path", "models/yolo11l.pt")
#         self.threshold = self.config.get("threshold", 0.5)
#         self._load_model(model_path)

#     def _load_model(self, path: str):
#         self.model = YOLO(path)

#     def run(self, frame: np.ndarray) -> Dict[str, Any]:
#         """
#         Run object detection on the input frame.
#         Returns detection results as a list of dicts with keys: label, conf, bbox.
#         """
#         results = self.model(frame)

#         output_frame = results[0].plot()
#         detections = {}
#         return {"detections": detections,"annotated_frame":output_frame}

#     def _apply_config(self, updates: Dict[str, Any]) -> None:
#         if "threshold" in updates:
#             self.threshold = updates["threshold"]


























import importlib
import numpy as np
from .task import Task  # Your plugin base class
from typing import Dict, Any, List

class ObjectDetectionTask(Task):
    def _load_resources(self):
        model_type = self.config["model_type"]
        model_module = self.config["model_module"]
        model_config = self.config["model_config"]

        module = importlib.import_module(model_module)
        model_class = getattr(module, model_type)
        self.detector = model_class(model_config)  # Inherits from Object_Base_Class

    def run(self, frame: np.ndarray):
        frame = frame.frame.copy()
        results = self.detector.detect(frame)

        return {
            "frame": results["annotated_frame"],
            "boxes": results["boxes"],
            "labels": results["class_names"],
            "scores": results["scores"],
        }

    def _apply_config(self, updates: Dict[str, Any]) -> None:
        if "threshold" in updates:
            self.threshold = updates["threshold"]