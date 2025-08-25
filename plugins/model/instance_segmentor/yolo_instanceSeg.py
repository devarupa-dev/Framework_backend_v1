import numpy as np
import cv2
from Base_Classes.instanceSegmentation import instanceSeg_Base_Class
from ultralytics import YOLO

class YOLO(instanceSeg_Base_Class):
    def __init__(self, config: dict):
        super().__init__(config)
        self.model = None
        self.weights = config["instance_seg"]["weights"]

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
        seg_mask = res.masks.data.cpu().numpy()

        # Overlay color mask on original image
        annotated_img = self.plot_detection_res(frame.copy(), seg_mask, boxes, classes, scores)

        return annotated_img, seg_mask, boxes, classes, scores
    
    def plot_detection_res(self, img: np.ndarray, seg_masks, boxes, classes, scores) -> np.ndarray:
    
        alpha = 0.5
        num_instances = len(seg_masks)
        colors = [Tuple(np.random.randint(0, 255, 3).toList()) for _ in range(num_instances)]

        for i in range(num_instances):
            mask = seg_masks[i]  # shape: H x W
            color = colors[i]

            # Apply mask
            colored_mask = np.zeros_like(img, dtype=np.uint8)
            for c in range(3):
                colored_mask[:, :, c] = mask * color[c]

            img = cv2.addWeighted(img, 1, colored_mask, alpha, 0)

            # Draw box
            x1, y1, x2, y2 = map(int, boxes[i])
            label = f"{int(classes[i])} {scores[i]:.2f}"
            cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(img, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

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

            