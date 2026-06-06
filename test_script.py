import pandas as pd
import numpy as np
from DataPrep import (
    ConsoleLogger, MissingValueImputer, MeanImputer, 
    FeatureScaler, StandardScaling, CategoricalEncoder, Pipeline
)

# 1. Creating Sample Dataset
data = {
    'Age': [25, 30, np.nan, 22, 40],
    'Salary': [50000, 60000, 55000, np.nan, 80000],
    'City': ['New York', 'New Yorkk', 'Boston', 'Bston', 'New York'] ## Categories with typos
}
df = pd.DataFrame(data)

print("--- ORIGINAL DATA ---")
print(df)
print("\n")

# 2. Creating Logger (Observer)
logger = ConsoleLogger()

# 3. Defining Pipeline Components (Processors)
imputer = MissingValueImputer(strategy=MeanImputer(), columns=['Age', 'Salary'])
encoder = CategoricalEncoder(columns=['City'], encoding_type='onehot')

scaler = FeatureScaler(strategy=StandardScaling(), columns=['Age', 'Salary'])

# add the logger to all of them
imputer.add_observer(logger)
encoder.add_observer(logger)
scaler.add_observer(logger)

#CLEAN API: Using Pipeline
my_pipeline = Pipeline(steps=[imputer, encoder, scaler])
my_pipeline.add_observer(logger)

# 5. Running the Pipeline
print("--- PROCESS STARTING---")
df_processed = my_pipeline.process(df)

print("\n--- PROCESS STARTING ---")
print(df_processed)
