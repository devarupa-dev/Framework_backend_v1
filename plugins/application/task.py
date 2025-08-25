from abc import ABC, abstractmethod
from typing import Dict, Any
import numpy as np

class Task(ABC):
    """
    Abstract base class for all task plugins.
    Each task processes frames and returns results.
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize task with configuration.
        """
        self.config = config
        self._load_resources()

    @abstractmethod
    def _load_resources(self) -> None:
        """
        Load models, weights, or any necessary resources.
        Should be implemented by subclasses.
        """
        pass

    @abstractmethod
    def run(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Process a single frame and return results.
        :param frame: input image
        :return: result dictionary (e.g., detections, labels, etc.)
        """
        pass
    
    def get_info(self) -> Dict[str, Any]:
        """
        Return metadata about the task.
        """
        return {
            "task_name": self.__class__.__name__,
            "config": self.config
        }
    
    def update_config(self, updates: Dict[str, Any]) -> None:
        """
        Dynamically update task configuration.
        """
        self.config.update(updates)
        self._apply_config(updates)

    @abstractmethod
    def _apply_config(self, updates: Dict[str, Any]) -> None:
        """
        Apply runtime config changes.
        """
        pass

    
