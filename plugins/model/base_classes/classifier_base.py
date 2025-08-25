from abc import ABC, abstractmethod
import numpy as np
import torch
import cv2
from typing import Any, Tuple, List, Dict

class Classify_Base_Class(ABC):
    def __init__(self, config: dict):
        """
        Initialize base object classifier with configuration.
        """
        self.config = config

    @abstractmethod
    def load_model(self) -> Any:
        """
        Loading the classification model.Should return the object of the loaded model
        """
        pass

    @abstractmethod
    def preprocess(self, frame: np.ndarray) -> Any:
        """
        Prepare input frame for model (resize, color, tensor, normalize etc)
        """
        pass

    @abstractmethod
    def frame_processing(self, frame: np.ndarray) -> Tuple[np.ndarray, List[int], List[float]]:
        """
        Run inference on a frame and return:
            - annotated_frame: np.ndarray 
            - class_ids: List[int]
            - confidences: List[float]
        """
        pass

    @abstractmethod
    def update_config(self, new_config: dict) -> Any:
        """
        Update configuration parameters of the model (confidence, size etc)
        """
        pass
