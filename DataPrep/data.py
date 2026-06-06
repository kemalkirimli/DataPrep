import pandas as pd
from abc import ABC, abstractmethod

class DataLoader(ABC):
    @abstractmethod
    def load(self, source: str) -> pd.DataFrame:
        pass

class CSVLoader(DataLoader):
    def load(self, source: str) -> pd.DataFrame:
        return pd.read_csv(source)

class JSONLoader(DataLoader):
    def load(self, source: str) -> pd.DataFrame:
        return pd.read_json(source)

# ==========================================
# FACTORY PATTERN
# ==========================================
class DataLoaderFactory:
    @staticmethod
    def get_loader(filepath: str) -> DataLoader:
        if filepath.endswith('.csv'):
            return CSVLoader()
        elif filepath.endswith('.json'):
            return JSONLoader()
        else:
            raise ValueError("Unsupported file format. Only convert .csv or .json.")