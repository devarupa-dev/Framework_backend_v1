from abc import ABC, abstractmethod
import numpy as np
from typing import Any, List, Tuple

class anamoly_Base_Class(ABC):
    def __init__(self, config: dict):
        """
        Initialize base object classifier with configuration.
        """
        self.config = config

    @abstractmethod
    def load_model(self) -> Any:
        """
        Load the anomaly detection model.
        """
        pass

    @abstractmethod
    def preprocess(self, frame: np.ndarray) -> Any:
        """
        Prepare the input frame/data for inference (resize, normalize, etc.)
        """
        pass

    @abstractmethod
    def frame_processing(self, frame: np.ndarray) -> Tuple[List[bool], List[float], List[Any]]:
        """
        Run inference on the input frame or data and return:
            - is_anomaly (List[bool]): Flags indicating if each region/point is anomalous.
            - anomaly_scores (List[float]): Anomaly score for each region/point.
            - anomalous_data (List[Any]): The actual inputs flagged as anomalies.
        """
        pass

    @abstractmethod
    def update_config(self, new_config: dict) -> Any:
        """
        Update model configuration (e.g., threshold, input size).
        """
        pass
