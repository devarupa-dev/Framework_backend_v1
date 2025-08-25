import numpy as np
import cv2
from Base_Classes.semanticSegmentation import semanticSeg_Base_Class
from ultralytics import YOLO

class YOLO(semanticSeg_Base_Class):
    def __init__(self, config: dict):
        super().__init__(config)
        self.model = None
        self.weights = config["semantic_segmentation"]["weights"]

    def load_model(self) -> Any:
        self.model = YOLO(self.weights)
        return self.model

    def frame_processing(self, frame: np.ndarray):
        kwargs = self.update_config(self.config)  

        if self.model is None:
            self.load_model()

        results = self.model(frame, **kwargs)  
        res = results[0]

        seg_mask = res.masks.data[0].cpu().numpy()  # shape: (num_classes, H, W) or (H, W)
        if seg_mask.ndim == 3:
            seg_mask = np.argmax(seg_mask, axis=0)
        else:
            seg_mask  # final HxW mask

        # Overlay color mask on original image
        annotated_img = self.plot_detection_res(frame.copy(), seg_mask)

        return annotated_img, seg_mask
    
    def plot_detection_res(self, img: np.ndarray, seg_mask) -> np.ndarray:
    
        num_classes = int(seg_mask.max()) + 1
        np.random.seed(42)  # Optional: make colors consistent across runs
        colors = [Tuple(np.random.randint(0, 255, 3).toList()) for _ in range(num_classes)]

        # Create color mask from class IDs
        color_mask = np.zeros((*seg_mask.shape, 3), dtype=np.uint8)
        for class_id, color in enumerate(colors):
            color_mask[seg_mask == class_id] = color

        # Blend with original image
        alpha = 0.5
        overlay = cv2.addWeighted(img, 1 - alpha, color_mask, alpha, 0)
        return overlay
       
    def update_config(self, new_config: dict) -> Any:
        print("Entered update_config........")
        args = {}
        for _, section_values in new_config.items():
            for k, v in section_values.items():
                if k != 'weights':
                    print(f"Adding parameter: {k} = {v}")
                    args[k] = v
        return args

            