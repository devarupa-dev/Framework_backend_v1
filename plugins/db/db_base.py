from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List, Tuple

class Database(ABC):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._connect()

    @abstractmethod
    def _connect(self) -> None:
        pass
    
    @abstractmethod
    def reconnect(self) -> None:
        pass

    @abstractmethod
    def execute(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        """Execute any SQL (DDL or DML) without returning rows."""
        pass

    @abstractmethod
    def insert(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        pass

    @abstractmethod
    def update(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        pass

    @abstractmethod
    def delete(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> None:
        pass

    @abstractmethod
    def batch_insert(self, query: str, param_list: List[Tuple[Any, ...]]) -> None:
        pass

    @abstractmethod
    def query_all(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def query_one(self, query: str, params: Optional[Tuple[Any, ...]] = None) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    def get_info(self) -> Dict[str, Any]:
        return {
            "db_class": self.__class__.__name__,
            "config": {k: v for k, v in self.config.items() if k.lower() not in ("password", "secret")}
        }
