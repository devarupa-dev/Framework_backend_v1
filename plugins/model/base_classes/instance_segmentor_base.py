from abc import ABC, abstractmethod
import numpy as np
import torch
import cv2
from typing import Any, List, Tuple

class instanceSeg_Base_Class(ABC):
    def __init__(self, config: dict):
        """
        Initialize base object classifier with configuration.
        """
        self.config = config

    @abstractmethod
    def load_model(self) -> Any:
        """
        Loading the object tracking model.Should return the object of the loaded model
        """
        pass

    def preprocess(self, frame: np.ndarray) -> Any:
        """
        Prepare input frame for model (resize, color, tensor, normalize etc)
        """
        pass

    @abstractmethod
    def frame_processing(self, frame: np.ndarray) -> Tuple[np.ndarray, List[np.ndarray], List[int], List[float], List[List[float]]]:
        """
        Run inference on a frame and return:
            - annotated_frame: np.ndarray 
            - bounding boxes: List[List[float]]
            - masks:  List[np.ndarray]
            - confidence: List[float]
            - class_id: List[int]
        """
        pass
    
    @abstractmethod
    def plot_tracking_res(self, img: np.ndarray, masks, class_id, scores, boxes) -> np.ndarray:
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
