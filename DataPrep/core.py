import pandas as pd
import numpy as np
import concurrent.futures
import threading
from abc import ABC, abstractmethod
from .base import BaseProcessor
from .utils import edit_distance, clean_text_functional

# ==========================================
# 1. MISSING VALUE IMPUTER (Strategy Pattern)
# ==========================================
class ImputationStrategy(ABC):
    @abstractmethod
    def calculate(self, series: pd.Series):
        pass

class MeanImputer(ImputationStrategy):
    def calculate(self, series: pd.Series):
        return series.mean()

class MedianImputer(ImputationStrategy):
    def calculate(self, series: pd.Series):
        return series.median()

class ModeImputer(ImputationStrategy):
    def calculate(self, series: pd.Series):
        # Mode can return multiple values, we take the first one
        return series.mode()[0]

class MissingValueImputer(BaseProcessor):
    def __init__(self, strategy: ImputationStrategy, columns: list):
        super().__init__()
        self.strategy = strategy
        self.columns = columns

    def _apply(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in self.columns:
            if col in df.columns:
                fill_value = self.strategy.calculate(df[col])
                df[col] = df[col].fillna(fill_value)
                self.notify_observers(f"Missing values of column '{col}' filled with {fill_value} (Strategy: {self.strategy.__class__.__name__}).")
        return df

# ==========================================
# 2. FEATURE SCALER (Strategy Pattern + Concurrency)
# ==========================================
class ScalingStrategy(ABC):
    @abstractmethod
    def scale(self, series: pd.Series) -> pd.Series:
        pass

class MinMaxScaling(ScalingStrategy):
    def scale(self, series: pd.Series) -> pd.Series:
        min_val = series.min()
        max_val = series.max()
        if max_val - min_val == 0:
            return series
        return (series - min_val) / (max_val - min_val)

class StandardScaling(ScalingStrategy):
    def scale(self, series: pd.Series) -> pd.Series:
        mean_val = series.mean()
        std_val = series.std()
        if std_val == 0:
            return series
        return (series - mean_val) / std_val

class FeatureScaler(BaseProcessor):
    def __init__(self, strategy: ScalingStrategy, columns: list):
        super().__init__()
        self.strategy = strategy
        self.columns = columns
        self.lock = threading.Lock() #Lock mechanism for thread safety

    def _apply(self, df: pd.DataFrame) -> pd.DataFrame:
        ## Scaling columns in parallel using Multithreading
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future_to_col = {
                executor.submit(self.strategy.scale, df[col]): col 
                for col in self.columns if col in df.columns
            }
            for future in concurrent.futures.as_completed(future_to_col):
                col = future_to_col[future]
                try:
                    # Get the processed column
                    scaled_series = future.result()
                    
                    # Use lock when writing to main DataFrame (Proper Synchronization)
                    with self.lock:
                        df[col] = scaled_series
                        
                    self.notify_observers(f"Column '{col}' scaled concurrently and SAFELY (Strategy: {self.strategy.__class__.__name__}).")
                except Exception as exc:
                    self.notify_observers(f"Error while scaling column '{col}': {exc}")
        return df

# ==========================================
# 3. CATEGORICAL ENCODER (DP, Functional, Label/One-Hot)
# ==========================================
class CategoricalEncoder(BaseProcessor):
    def __init__(self, columns: list, encoding_type: str = 'label'):
        """
        encoding_type: can be 'label' or 'onehot'.
        """
        super().__init__()
        self.columns = columns
        self.encoding_type = encoding_type.lower()

    def _apply(self, df: pd.DataFrame) -> pd.DataFrame:
        for col in self.columns:
            if col not in df.columns: continue
            
            # 1. Cleaning with Functional Programming
            raw_list = df[col].tolist()
            cleaned_list = clean_text_functional(raw_list)
            df[col] = cleaned_list
            
            # 2. Merging similar categories with DP (Edit Distance) (Typo correction)
            unique_cats = df[col].dropna().unique()
            correction_map = {}
            for cat1 in unique_cats:
                for cat2 in unique_cats:
                    if cat1 != cat2 and cat1 not in correction_map:
                        if edit_distance(cat1, cat2) == 1:
                            correction_map[cat2] = cat1
                            self.notify_observers(f"DP Typo Correction: '{cat2}' -> '{cat1}'")
            
            if correction_map:
                df[col] = df[col].replace(correction_map)

            # 3. Encoding (Label or One-Hot)
            if self.encoding_type == 'label':
                df[col] = df[col].astype('category').cat.codes
                self.notify_observers(f"Column '{col}' encoded with Label Encoding.")
            elif self.encoding_type == 'onehot':
                # Converting the column to one-hot format and adding it to the original dataframe
                dummies = pd.get_dummies(df[col], prefix=col)
                df = pd.concat([df, dummies], axis=1)
                df.drop(col, axis=1, inplace=True)
                self.notify_observers(f"Column '{col}' encoded with One-Hot Encoding and added.")
            else:
                raise ValueError("Invalid encoding_type. Use 'label' or 'onehot'.")
            
        return df

# ==========================================
# 4. PIPELINE (Facade / Composite Pattern)
# ==========================================
class Pipeline(BaseProcessor):
    """
    Combines multiple preprocessing steps (Processor) into a single flow.
    Provides a clean and intuitive API (Clean Public API) to the user.
    """
    def __init__(self, steps: list):
        super().__init__()
        # steps: A list consisting of objects derived from BaseProcessor
        self.steps = steps

    def _apply(self, df: pd.DataFrame) -> pd.DataFrame:
        self.notify_observers(f"Pipeline starting with {len(self.steps)} steps...")
        
        # Apply each step sequentially on the DataFrame
        current_df = df.copy()
        for step in self.steps:
            current_df = step.process(current_df)
            
        return current_df