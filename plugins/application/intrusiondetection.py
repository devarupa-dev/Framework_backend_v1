import cv2
import os
import numpy as np
import time
import logging
import base64
import importlib
from typing import Dict, Any
from datetime import datetime, timedelta

from .task import Task

logger = logging.getLogger("IntrusionDetection")

class IntrusionDetection(Task):

    def _load_resources(self) -> None:
        self.prev_frame_time = 0
        self.new_frame_time = 0 
        self.cam_roi_points = self.config.get("roi_points", [[72, 239], [476, 247], [486, 416], [94, 408]])
        self.title = self.config.get("title", "Intrusion Detection")
        self.min_score = self.config.get("min_score", 0.50)
        self.max_boxes = self.config.get("max_boxes", 20)
        self.intrusion_per_frame = self.config.get("intrusion_per_frame", 0)
        self.db_payload = None
        self.prev_time = datetime.now()
        self.intrusion_img_path = self.config.get("intrusion_img_path", "intrusion_images")

        model_type = self.config["model_type"]
        model_module = self.config["model_module"]
        model_config = self.config["model_config"]

        module = importlib.import_module(model_module)
        model_class = getattr(module, model_type)
        self.detector = model_class(model_config)

    def run(self, frame:object) -> Dict[str, Any]:

        frame = frame.frame.copy()
        
        encoded_img, cam_status, plc_bits, frame_rgb = self.cam_detection(frame, self.cam_roi_points)

        result = {
            "status": "Intrusion Detected" if plc_bits else "No Intrusion",
            "frame": frame_rgb,
            "query": None,
            "params": None
        }

        if self.db_payload:
            result["query"] = self.db_payload["query"]
            result["params"] = self.db_payload["params"]
            self.db_payload = None  # reset after sending

        return result


    def cam_detection(self, frame, roi_pts):
        if frame is not None:
            frame_rgb, plc_bits = self.detect_intrusion(
                frame, roi_pts,
                intrusion_per_frame=self.intrusion_per_frame,
                min_score=self.min_score,
                max_boxes=self.max_boxes
            )
            frame_rgb = cv2.resize(frame_rgb, (640, 480))
            base64_img = base64.b64encode(cv2.imencode('.bmp', frame_rgb)[1].tobytes())
            encoded_img = base64_img.decode('ascii')
            cam_status = 1
            return encoded_img, cam_status, plc_bits, frame_rgb
        else:
            encoded_img = []
            cam_status = 0
            plc_bits = 0
            return encoded_img, cam_status, plc_bits, np.zeros((480, 640, 3))
            
    def detect_intrusion(self, frame, cam_roi_pts, intrusion_per_frame=0, min_score=0.50, max_boxes=20):
        boxes, scores, class_ids = self.detect_objects(frame)
        frame_rgb = self.image_overlay(frame, cam_roi_pts)

        num_intrusion = []
        im_height, im_width, _ = frame_rgb.shape

        for i in range(len(boxes)):
            ymin, xmin, ymax, xmax = boxes[i]
            left, right, top, bottom = int(xmin), int(xmax), int(ymin), int(ymax)
            # Only check 'person' intrusion
            if class_ids[i] == 0:  # Assuming 'person' is ID 0 in your class labelsw
                all_roi_pts = cam_roi_pts.copy()
                all_roi_pts.append((all_roi_pts[0]))
                rl1 = cv2.pointPolygonTest(np.array(all_roi_pts), (left, bottom), False) # Check left-bottom corner
                rl2 = cv2.pointPolygonTest(np.array(all_roi_pts), (right, bottom), False) # Check right-bottom corner
                if rl1 == 1 or rl2 == 1: # Point is inside the polygon
                    # Intrusion detected
                    rl = 1
                    color = (0, 0, 255)
                    num_intrusion.append(rl)
                else:
                    # No intrusion detected
                    rl = 0
                    color = (0, 255, 0)

                cv2.rectangle(frame_rgb, (left, top), (right, bottom), color, 4)
                display_str = f"Person: {int(scores[i] * 100)}%"
                frame_rgb = cv2.putText(frame_rgb, display_str, (left, bottom + 10),
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

        intrusion_per_frame = int(np.sum(np.array(num_intrusion)))
        if intrusion_per_frame > 0:
            plc_bits = 1
            datetimestamp = datetime.now()
            datetime_now = datetimestamp.strftime('%Y-%m-%d %H:%M:%S')
            skip_time = self.prev_time + timedelta(seconds=1)
            if datetimestamp >= skip_time:
                self.prev_time = datetimestamp
                frame_name = f"frame_{datetimestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
                self.db_payload = {
                    "query": "INSERT INTO detections.intrusiondetection (timestamp, frame_name, intrusion_count) VALUES (%s, %s, %s)",
                    "params": (str(datetime_now), frame_name, intrusion_per_frame)
                }
        else:
            plc_bits = 0
                
        return frame_rgb, plc_bits

    def detect_objects(self, frame):
        output = self.detector.detect(frame)
        boxes, scores, class_ids = [], [], []

        for box, score, class_name in zip(output["boxes"], output["scores"], output["class_names"]):
            if score >= self.min_score:
                x1, y1, x2, y2 = map(int, box)  # xyxy
                # Convert to (ymin, xmin, ymax, xmax) format
                boxes.append((y1, x1, y2, x2))
                scores.append(score)
                # Find numeric ID from labels
                cls_id = [k for k, v in self.detector.class_labels.items() if v == class_name]
                class_ids.append(int(cls_id[0]) if cls_id else -1)

        return boxes[:self.max_boxes], scores[:self.max_boxes], class_ids[:self.max_boxes]

    def image_overlay(self, frame_rgb, roi_pts, image_resize=(640, 480)):
        frame_rgb = cv2.resize(frame_rgb, image_resize)
        img_overlay = frame_rgb.copy()
        out_frame = frame_rgb.copy()
        img_with_poly = cv2.fillPoly(img_overlay, pts=[np.array(roi_pts)], color=(0, 0, 255))
        frame_rgb = cv2.addWeighted(out_frame, 0.5, img_with_poly, 0.5, 1.0)
        return frame_rgb

    def _apply_config(self, updates: Dict[str, Any]) -> None:
        if "roi_points" in updates:
            self.cam_roi_points = updates["roi_points"]
        if "min_score" in updates:
            self.min_score = updates["min_score"]
        if "max_boxes" in updates:
            self.max_boxes = updates["max_boxes"]
        if "intrusion_per_frame" in updates:
            self.intrusion_per_frame = updates["intrusion_per_frame"]
        if "title" in updates:
            self.title = updates["title"]
        if "model_path" in updates:
            self.detector.model_path = updates["model_path"]
