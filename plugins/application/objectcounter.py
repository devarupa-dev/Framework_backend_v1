# import importlib
# import numpy as np
# from .task import Task
# from typing import Dict, Any
# import cv2

# class ObjectCounter(Task):
#     def _load_resources(self):
#         model_type = self.config["model_type"]
#         model_module = self.config["model_module"]
#         model_config = self.config["model_config"]

#         module = importlib.import_module(model_module)
#         model_class = getattr(module, model_type)
#         self.detector = model_class(model_config)  # Inherits from Object_Base_Class

#     def run(self, frame: np.ndarray):
#         results = self.detector.detect(frame)

#         boxes = results.get("boxes", [])
#         annotated_frame = results.get("annotated_frame", frame)

#         # Count total detections
#         total_objects = len(boxes)

#         # Draw count on frame
#         cv2.putText(
#             annotated_frame,
#             f"Total Objects: {total_objects}",
#             (10, 30),
#             cv2.FONT_HERSHEY_SIMPLEX,
#             1,
#             (0, 255, 255),
#             2,
#             cv2.LINE_AA
#         )

#         # Only prepare DB insertion if more than 5 objects
#         db_payload = None
#         if total_objects > 3:
#             db_payload = {
#                 "query": "INSERT INTO detections.objectcounter (count, labels) VALUES (%s, %s)",
#                 "params": (total_objects, results.get("class_names", []))
#             }

#         return {
#             "frame": annotated_frame,
#             "boxes": results["boxes"],
#             "labels": results["class_names"],
#             "scores": results["scores"],
#             "query": db_payload["query"] if db_payload else None,
#             "params": db_payload["params"] if db_payload else None
#         }

#     def _apply_config(self, updates: Dict[str, Any]) -> None:
#         if "threshold" in updates:
#             self.threshold = updates["threshold"]



import importlib
import numpy as np
from .task import Task
from typing import Dict, Any
import cv2
from collections import Counter
import json

class ObjectCounter(Task):
    def _load_resources(self):
        model_type = self.config["model_type"]
        model_module = self.config["model_module"]
        model_config = self.config["model_config"]

        module = importlib.import_module(model_module)
        model_class = getattr(module, model_type)
        self.detector = model_class(model_config)  # Inherits from Object_Base_Class

    def run(self, frame: object):
        frame = frame.frame.copy()
        results = self.detector.detect(frame)

        boxes = results.get("boxes", [])
        labels = results.get("class_names", [])
        scores = results.get("scores", [])
        annotated_frame = results.get("annotated_frame", frame)

        # Count objects by class
        class_counts = Counter(labels)
        total_objects = len(boxes)

        # Draw per-class counts
        y_offset = 30
        for cls, cnt in class_counts.items():
            cv2.putText(
                annotated_frame,
                f"{cls}: {cnt}",
                (10, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 255),
                2,
                cv2.LINE_AA
            )
            y_offset += 40  # Move down for next label

        # Draw total count at the end
        cv2.putText(
            annotated_frame,
            f"Total: {total_objects}",
            (10, y_offset),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2,
            cv2.LINE_AA
        )

        # Only prepare DB insertion if more than 3 objects
        db_payload = None
        if total_objects > 3:
            db_payload = {
                "query": "INSERT INTO detections.objectcounter (count, labels) VALUES (%s, %s)",
                "params": (total_objects, json.dumps(dict(class_counts)))
            }

        return {
            "frame": annotated_frame,
            "boxes": boxes,
            "labels": labels,
            "scores": scores,
            "query": db_payload["query"] if db_payload else None,
            "params": db_payload["params"] if db_payload else None,
            "class_counts": dict(class_counts),  # Extra info in return
        }

    def _apply_config(self, updates: Dict[str, Any]) -> None:
        if "threshold" in updates:
            self.threshold = updates["threshold"]

