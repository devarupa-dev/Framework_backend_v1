from abc import ABC, abstractmethod
from typing import Any, List, Tuple
import numpy as np

class ObjectDetector(ABC):
    def __init__(self, config: dict):
        """
        Initialize base object classifier with configuration.
        """
        self.config = config

    @abstractmethod
    def load_model(self) -> Any:
        """
        Loading the object detection model.Should return the object of the loaded model
        """
        pass
    

    @abstractmethod
    def detect(self, frame: np.ndarray)  -> Tuple[np.ndarray, List[List[float]], List[str], List[float]]:
        """
        Run inference on a frame and return:
            - annotated frame: np.ndarray 
            - bounding boxes: List[List[float]]
            - class names: List[str]
            - prediction scores: List[float]
            
        """
        pass
    
    @abstractmethod
    def plot_detection(self, img: np.ndarray, boxes, scores, classes) -> np.ndarray:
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


