import json
from inspect import signature
import cv2
import numpy as np
from ultralytics import YOLO

from ..base_classes.object_detector_base import ObjectDetector

class ObjectDetectorYOLO(ObjectDetector):
    def __init__(self, config: dict):
        super().__init__(config)
        self.model = None
        self.model_path, self.kwargs = self.update_config(self.config)

        self.class_labels = {}
        class_labels_path = config.get("class_labels_path")
        # class_labels_path = r"class_labels\yolo_fire.json"
        try:
            with open(class_labels_path, "r") as f:
                self.class_labels = json.load(f)
        except Exception as e:
            raise RuntimeError(f"Failed to load class labels from {class_labels_path}: {e}")

    def load_model(self):
        self.model = YOLO(self.model_path)
        return self.model

    def detect(self, frame: np.ndarray):
        if self.model is None:
            self.load_model()

        results = self.model(frame,**self.kwargs)
        result = results[0]

        boxes = result.boxes.xyxy.cpu().numpy().tolist()
        scores = result.boxes.conf.cpu().numpy().tolist()
        class_ids = result.boxes.cls.cpu().numpy().astype(int).tolist()

        class_names = [self.class_labels.get(str(cls), str(cls)) for cls in class_ids]
        annotated_img = self.plot_detection(frame.copy(), boxes, scores, class_names)
        output = {
            "annotated_frame": annotated_img,
            "boxes": boxes,
            "class_names": class_names,
            "scores": scores
        }
        return output
    
    def plot_detection(self, img: np.ndarray, boxes, scores, class_names):
        for box, score, class_name in zip(boxes, scores, class_names):
            x1, y1, x2, y2 = map(int, box)
            label = f"{class_name} {score:.2f}"
            color = (0, 255, 0)

            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(img, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                        0.5, color, 2)

        return img


    def update_config(self, config: dict):
        if "model_path" not in config:
            raise ValueError("'model_path' must be present in config")

        model_path = config["model_path"]
        conf_threshold = config.get("conf", 0.25)  # default to 0.25

        kwargs = {"conf": conf_threshold}
        return model_path, kwargs
