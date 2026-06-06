from abc import ABC, abstractmethod
import pandas as pd

# ==========================================
# OBSERVER PATTERN 
# ==========================================
class Observer(ABC):
    @abstractmethod
    def update(self, message: str):
        pass

class ConsoleLogger(Observer):
    """Logger that prints process stages to the console."""
    def update(self, message: str):
        print(f"[LOG] {message}")

# ==========================================
# TEMPLATE METHOD PATTERN
# ==========================================
class BaseProcessor(ABC):
    """
      Base class for all preprocessing classes.
      Defines a standard process using the Template Method.
    """
    def __init__(self):
        self._observers = []

    def add_observer(self, observer: Observer):
        self._observers.append(observer)

    def notify_observers(self, message: str):
        for obs in self._observers:
            obs.update(message)

    # Template Method: The skeleton of the process is defined here.
    def process(self, df: pd.DataFrame) -> pd.DataFrame:
        self.notify_observers(f"{self.__class__.__name__} process completed.")
        df_copy = df.copy()
        
        # Specific logic to be implemented by subclasses (Hook)
        result_df = self._apply(df_copy)
        
        self.notify_observers(f"{self.__class__.__name__} process completed.")
        return result_df

    @abstractmethod
    def _apply(self, df: pd.DataFrame) -> pd.DataFrame:
        pass