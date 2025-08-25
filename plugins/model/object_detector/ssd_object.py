import json
import cv2
import numpy as np

from ..base_classes.object_detector_base import ObjectDetector

class ObjectDetectorMobileNetSSD(ObjectDetector):
    def __init__(self, config: dict):
        super().__init__(config)
        self.net = None
        self.model_path, self.config_path, self.conf_threshold = self.update_config(self.config)
        self.class_labels = {}

        class_labels_path = config.get("class_labels_path")
        # class_labels_path = r"class_labels\ssd_classes.json"

        if class_labels_path:
            try:
                with open(class_labels_path, "r") as f:
                    self.class_labels = json.load(f)
            except Exception as e:
                raise RuntimeError(f"Failed to load class labels from {class_labels_path}: {e}")

    def load_model(self):
        self.net = cv2.dnn.readNetFromCaffe(self.config_path, self.model_path)
        return self.net

    def detect(self, frame: np.ndarray):
        if self.net is None:
            self.load_model()

        (h, w) = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)),
                                     0.007843, (300, 300), 127.5)

        self.net.setInput(blob)
        detections = self.net.forward()

        boxes, scores, class_ids, class_names = [], [], [], []

        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > self.conf_threshold:
                idx = int(detections[0, 0, i, 1])
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                boxes.append(box.astype("int"))
                scores.append(float(confidence))
                class_ids.append(idx)
                class_names.append(self.class_labels.get(str(idx), str(idx)))

        annotated = self.plot_detection(frame.copy(), boxes, scores, class_names)
        return {
            "annotated_frame": annotated,
            "boxes": boxes,
            "class_names": class_names,
            "scores": scores
        }

    def plot_detection(self, img: np.ndarray, boxes, scores, class_names):
        for box, score, class_name in zip(boxes, scores, class_names):
            x1, y1, x2, y2 = box
            label = f"{class_name} {score:.2f}"
            color = (0, 255, 0)
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(img, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
        return img

    def update_config(self, config: dict):
        model_path = config.get("model_path")
        config_path = config.get("config_path")
        conf_threshold = config.get("conf", 0.5)

        return model_path,config_path,conf_threshold



