from abc import ABC, abstractmethod
import numpy as np
import torch
import cv2

class keyPoint_Base_Class(ABC):
    def __init__(self, config: dict):
        """
        Initialize base object classifier with configuration.
        """
        self.config = config

    @abstractmethod
    def load_model(self) -> Any:
        """
        Loading the keypoint estimator model.Should return the object of the loaded model
        """
        pass

    def preprocess(self, frame: np.ndarray) -> Any:
        """
        Prepare input frame for model (resize, color, tensor, normalize etc)
        """
        pass

    @abstractmethod
    def frame_processing(self, frame: np.ndarray)  -> Tuple[np.ndarray, List[List[float]], List[float], List[List[float]]]:
        """
        Run inference on a frame and return:
            - annotated_frame: np.ndarray 
            - List[List[float]]: bounding boxes
            - confidence: List[float]
            - keypoints: List[List[float]]
        """
        pass
    
    @abstractmethod
    def plot_detection_res(self, img: np.ndarray, boxes, scores, keypoints) -> np.ndarray:
        """
        Plot the results (e.g., predicted classes, bounding boxes) on the 
        image after frame processing. Should return an annotated image
        """
        pass
 
    @abstractmethod
    def update_config(self, new_config: dict) -> Any:
        """
        Update configuration parameters of the model (confidence, size etc)
        """
        pass


