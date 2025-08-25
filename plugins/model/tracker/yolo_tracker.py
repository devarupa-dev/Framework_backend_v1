import numpy as np
import cv2
from Base_Classes.Tracker import Tracker_Base_Class
from ultralytics import YOLO

class YOLO(Tracker_Base_Class):
    def __init__(self, config: dict):
        super().__init__(config)
        self.model = None
        self.weights = config["object_tracker"]["weights"]

    def load_model(self) -> Any:
        self.model = YOLO(self.weights)
        return self.model

    def frame_processing(self, frame: np.ndarray):
        kwargs = self.update_config(self.config)  

        if self.model is None:
            self.load_model()

        results = self.model(frame, **kwargs)  
        res = results[0]

        boxes = res.boxes.xyxy.cpu().numpy().toList()        
        scores = res.boxes.conf.cpu().numpy().toList()      
        classes = res.boxes.cls.cpu().numpy().toList()

        # Safely handle missing track IDs
        if hasattr(res.boxes, 'id') and res.boxes.id is not None:
            track_ids = res.boxes.id.int().cpu().toList()
        else:
            track_ids = [-1] * len(boxes)  # or use None/empty List
            annotated_img = self.plot_detection_res(frame.copy(), boxes, scores, classes, track_ids)

        return annotated_img, boxes, scores, classes, track_ids
    
    def plot_detection_res(self, img: np.ndarray, boxes, scores, classes, track_id) -> np.ndarray:
    
        for box, score, cls, id in zip(boxes, scores, classes, track_id):
                x1, y1, x2, y2 = map(int, box)

                if track_id != -1:
                    id_label = f" ID:{track_id}"
                else:
                    id_label = ""

                label = f"{cls}:{id_label} {score:.2f}"  
                color = (0, 255, 0)

                # Draw box
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)

                # Draw label
                cv2.putText(img, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX,
                            0.5, color, 2)

        return img
       
    def update_config(self, new_config: dict) -> Any:
        print("Entered update_config........")
        args = {}
        for _, section_values in new_config.items():
            for k, v in section_values.items():
                if k != 'weights':
                    print(f"Adding parameter: {k} = {v}")
                    args[k] = v
        return args

            