# DataPrep — Modular Data Preprocessing Library

**DataPrep** is a clean, extensible Python library for building data preprocessing pipelines.  
It is designed around industry-standard software engineering principles: object-oriented design, multiple design patterns, functional programming, multithreading, and dynamic programming — all packaged in a sensible, installable structure.

---

## Project Structure

```
DataPrep/
│
├── DataPrep/                  # Main library package
│   ├── __init__.py            # Public API — everything importable from here
│   ├── base.py                # Abstract base classes: Observer, BaseProcessor
│   ├── core.py                # Core processors: Imputer, Scaler, Encoder, Pipeline
│   ├── data.py                # Data loading: Factory + CSV/JSON loaders
│   └── utils.py               # Utility functions: edit_distance (DP), clean_text (FP)
│
├── pyproject.toml             # Package metadata and build configuration
└── test_script.py             # Example usage / integration test
```

Each file has a **single, clear responsibility**. There is no circular importing and no "god module" that does everything — this is the separation of concerns principle applied throughout.

---

##  Installation

Make sure you have Python 3.8+ and pip installed.

**Step 1 — Clone the repository:**
```bash
git clone https://github.com/youruser/DataPrep.git
cd DataPrep
```

**Step 2 — Install the package in editable mode:**
```bash
pip install -e .
```

The `-e` flag installs it in "editable" mode, meaning changes to the source files are immediately reflected without reinstalling.

**Dependencies** (automatically installed via `pyproject.toml`):
- `pandas`
- `numpy`

---

## How to Use — Code Examples

### 1. Load Data

```python
from DataPrep import DataLoaderFactory

# Factory automatically picks the right loader based on file extension
loader = DataLoaderFactory.get_loader("employees.csv")
df = loader.load("employees.csv")
```

Supported formats: `.csv`, `.json`

---

### 2. Fill Missing Values

```python
from DataPrep import MissingValueImputer, MeanImputer, MedianImputer, ModeImputer

# Fill numeric columns with their mean
imputer = MissingValueImputer(strategy=MeanImputer(), columns=["age", "salary"])
df = imputer.process(df)

# Or use median / mode — just swap the strategy, nothing else changes
imputer2 = MissingValueImputer(strategy=MedianImputer(), columns=["salary"])
```

---

### 3. Scale Numeric Features

```python
from DataPrep import FeatureScaler, MinMaxScaling, StandardScaling

# Scale to [0, 1] range
scaler = FeatureScaler(strategy=MinMaxScaling(), columns=["age", "salary"])
df = scaler.process(df)

# Or standardize (zero mean, unit variance)
scaler2 = FeatureScaler(strategy=StandardScaling(), columns=["age"])
```

> **Note:** Scaling runs on multiple columns **in parallel** using threads for performance.

---

### 4. Encode Categorical Columns

```python
from DataPrep import CategoricalEncoder

# Label encoding: each unique category becomes an integer
encoder = CategoricalEncoder(columns=["department"], encoding_type="label")
df = encoder.process(df)

# One-hot encoding: each category becomes its own binary column
encoder2 = CategoricalEncoder(columns=["city"], encoding_type="onehot")
df = encoder2.process(df)
```

> **Note:** The encoder automatically cleans text (lowercase, strip whitespace) and detects near-duplicate category names like `"male"` vs `"mle"` using edit distance.

---

### 5. Enable Logging

```python
from DataPrep import ConsoleLogger

logger = ConsoleLogger()
imputer.add_observer(logger)
scaler.add_observer(logger)

# Now every processing step will print:
# [LOG] MissingValueImputer işlemi başladı.
# [LOG] Sütun 'age' eksik verileri 34.2 ile dolduruldu (Strateji: MeanImputer).
# [LOG] MissingValueImputer işlemi tamamlandı.
```

---

### 6. Full Pipeline — Putting It All Together

```python
from DataPrep import (
    DataLoaderFactory,
    MissingValueImputer, MeanImputer,
    FeatureScaler, MinMaxScaling,
    CategoricalEncoder,
    ConsoleLogger,
    Pipeline
)

# --- Load ---
df = DataLoaderFactory.get_loader("employees.csv").load("employees.csv")

# --- Define steps ---
steps = [
    MissingValueImputer(strategy=MeanImputer(), columns=["age", "salary"]),
    FeatureScaler(strategy=MinMaxScaling(), columns=["age", "salary"]),
    CategoricalEncoder(columns=["department", "city"], encoding_type="label"),
]

# --- Attach logger to all steps ---
logger = ConsoleLogger()
for step in steps:
    step.add_observer(logger)

# --- Run pipeline ---
pipeline = Pipeline(steps=steps)
pipeline.add_observer(logger)
clean_df = pipeline.process(df)

print(clean_df.head())
```

---

##  Design Patterns Used

## 1. Factory Pattern — `data.py`

**Where:** `DataLoaderFactory.get_loader(filepath)`  
**Why:** The caller should not need to know which loader class to instantiate. The factory reads the file extension and returns the correct object (`CSVLoader` or `JSONLoader`). Adding support for a new format (e.g., Parquet) only requires adding a new class and one `elif` — no other code changes.

```python
# Before factory: caller must know about CSVLoader
loader = CSVLoader()

# After factory: caller just describes what they want
loader = DataLoaderFactory.get_loader("data.csv")  # returns CSVLoader
loader = DataLoaderFactory.get_loader("data.json") # returns JSONLoader
```

---

###  2. Strategy Pattern — `core.py`

**Where:** `MissingValueImputer` + `FeatureScaler`  
**Why:** The algorithm used (mean vs. median vs. mode, or MinMax vs. Standard scaling) should be swappable at runtime without touching the processor class itself. The strategy is injected as a dependency.

```python
# The imputer class doesn't care HOW to calculate the fill value —
# it just calls strategy.calculate(). The strategy object does the work.

imputer_a = MissingValueImputer(strategy=MeanImputer(),   columns=["age"])
imputer_b = MissingValueImputer(strategy=MedianImputer(), columns=["age"])
imputer_c = MissingValueImputer(strategy=ModeImputer(),   columns=["status"])
# All three use the exact same imputer class — only the strategy differs.
```

---

###  3. Observer Pattern — `base.py`

**Where:** `BaseProcessor.add_observer()` / `notify_observers()`  
**Why:** Processors should not be responsible for logging, monitoring, or alerting. By separating observers from processors, we can add or remove loggers without touching any processing logic. Multiple observers can be attached at once.

```python
class Observer(ABC):
    def update(self, message: str): ...

class ConsoleLogger(Observer):
    def update(self, message: str):
        print(f"[LOG] {message}")

# Processor notifies all attached observers at key lifecycle events
imputer.add_observer(ConsoleLogger())
imputer.add_observer(SomeOtherMonitor())  # easily extensible
```

---

###  4. Template Method Pattern — `base.py`

**Where:** `BaseProcessor.process()`  
**Why:** Every processor follows the same lifecycle: notify start → copy DataFrame → apply transformation → notify end. This skeleton is defined once in `BaseProcessor.process()`. Subclasses only override `_apply()`, which is the hook for their specific logic. This prevents code duplication and enforces a consistent contract.

```python
# In BaseProcessor (the template):
def process(self, df):
    self.notify_observers(f"{self.__class__.__name__} başladı.")
    df_copy = df.copy()
    result = self._apply(df_copy)   # <-- hook: subclass fills this in
    self.notify_observers(f"{self.__class__.__name__} tamamlandı.")
    return result

# In MissingValueImputer (the subclass):
def _apply(self, df):
    # Only the specific logic lives here
    ...
```

---

###  5. Facade / Composite Pattern — `core.py → Pipeline`

**Where:** `Pipeline`  
**Why:** Users shouldn't need to manually call `.process()` on each step in the right order. `Pipeline` acts as a single entry point (Facade) that composes multiple processors (Composite) and runs them sequentially. The user interacts with one object regardless of how many steps are inside.

```python
pipeline = Pipeline(steps=[imputer, scaler, encoder])
clean_df = pipeline.process(df)  # runs all 3 steps internally, in order
```

---

## 6 Learning Outcomes — How Each Is Met

### LO 1 — OOP & Encapsulation

Every class exposes a clean public interface and hides its internal details.

- `MissingValueImputer` has a public `process()` method and a private `_apply()` method (prefixed with `_` to signal internal use).
- `FeatureScaler` keeps its `threading.Lock` as a private instance variable (`self.lock`) — callers never touch it directly.
- `BaseProcessor` stores observers in a private list `self._observers`; they are only accessed through `add_observer()` and `notify_observers()`.
- All processors inherit from `BaseProcessor` — common behavior is defined once, and subclasses only add what's unique to them (encapsulation via inheritance).

```python
# Public API — clean and minimal
imputer = MissingValueImputer(strategy=MeanImputer(), columns=["age"])
df = imputer.process(df)

# Internal details (lock, observer list, _apply) are hidden from the user
```

---

### LO 2 — Design Patterns

Five distinct patterns are used, each solving a concrete problem:

| Pattern | File | Problem Solved |
|---|---|---|
| Factory | `data.py` | Decouple loader selection from caller |
| Strategy | `core.py` | Swappable algorithms at runtime |
| Observer | `base.py` | Decoupled logging / monitoring |
| Template Method | `base.py` | Enforce consistent processor lifecycle |
| Facade / Composite | `core.py` | Single entry point over multiple steps |

See the **Design Patterns** section above for full code examples for each.

---

### LO 3 — Functional Programming

**Where:** `utils.py → clean_text_functional()`

`clean_text_functional()` is a **pure function**: given the same input, it always returns the same output and never modifies any external state.

It uses Python's built-in functional tools:

```python
def clean_text_functional(text_list: list) -> list:
    is_string = lambda x: isinstance(x, str)
    cleaner   = lambda x: x.strip().lower()

    filtered = filter(is_string, text_list)  # lazy: keep only strings
    cleaned  = map(cleaner, filtered)         # lazy: transform each string

    return list(cleaned)
```

- `filter` — declaratively selects elements (no `if` inside a `for` loop)
- `map` — declaratively transforms elements (no manual list building)
- No mutation: the original `text_list` is never modified
- The function is used inside `CategoricalEncoder._apply()` as a preprocessing step before encoding

---

###  LO 4 — Concurrency (Multithreading)

**Where:** `core.py → FeatureScaler._apply()`

`FeatureScaler` scales each column **in parallel** using `concurrent.futures.ThreadPoolExecutor`. For a DataFrame with many numeric columns, this reduces total wall-clock time by processing columns simultaneously instead of one-by-one.

```python
with concurrent.futures.ThreadPoolExecutor() as executor:
    # Submit all column scaling jobs at once
    future_to_col = {
        executor.submit(self.strategy.scale, df[col]): col
        for col in self.columns if col in df.columns
    }

    # Collect results as each thread finishes
    for future in concurrent.futures.as_completed(future_to_col):
        col = future_to_col[future]
        scaled_series = future.result()

        # Thread-safe write back to the shared DataFrame
        with self.lock:
            df[col] = scaled_series
```

**Why the lock?** Multiple threads share the same `df` object. Without the lock, two threads could write to `df` at the same moment, causing a race condition and corrupting data. The `threading.Lock` ensures only one thread writes at a time — this is **proper synchronization**.

---

### LO 5 — Recursion / Dynamic Programming

**Where:** `utils.py → edit_distance()` and `core.py → CategoricalEncoder`

`edit_distance(s1, s2)` computes the **Levenshtein distance** between two strings using a classic bottom-up DP approach. This tells us the minimum number of single-character edits (insert, delete, substitute) needed to turn one string into another.

```python
def edit_distance(s1: str, s2: str) -> int:
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1):
        for j in range(n + 1):
            if i == 0:
                dp[i][j] = j           # inserting j characters
            elif j == 0:
                dp[i][j] = i           # deleting i characters
            elif s1[i-1] == s2[j-1]:
                dp[i][j] = dp[i-1][j-1]  # characters match, no cost
            else:
                dp[i][j] = 1 + min(
                    dp[i][j-1],     # insertion
                    dp[i-1][j],     # deletion
                    dp[i-1][j-1]    # substitution
                )
    return dp[m][n]
```

**Where is it used?** Inside `CategoricalEncoder._apply()`, every pair of unique category values is compared. If two categories have an edit distance of exactly 1 (one typo away), the rarer one is mapped to the more common one:

```python
# Example: df["gender"] contains ["male", "female", "mle", "femlae"]
# edit_distance("mle", "male") == 1  → "mle" is corrected to "male"
# edit_distance("femlae", "female") == 2 → not corrected (threshold is 1)
```

This is **automatic typo correction** for categorical data, powered by DP.

---

### ✅ LO 6 — Architecture & Package Structure

The package is structured so that each module has one clear job:

| File | Responsibility |
|---|---|
| `__init__.py` | Defines the public API — the only file users need to import from |
| `base.py` | Abstract foundations: Observer pattern + BaseProcessor template |
| `core.py` | All data transformation logic — Imputer, Scaler, Encoder, Pipeline |
| `data.py` | Data I/O — loading from CSV / JSON via Factory |
| `utils.py` | Stateless utility functions — DP and functional helpers |

**Why this structure matters:**
- A developer changing the scaling algorithm only touches `core.py`
- A developer adding a new file format only touches `data.py`
- A developer adding a new logger only touches `base.py`
- No file is a dependency of more files than necessary

The `pyproject.toml` makes this a proper installable Python package, with declared metadata and dependencies — no manual `sys.path` hacks required.

---

##  Docstring Example

All public classes and functions include docstrings with argument and return type documentation:

```python
def edit_distance(s1: str, s2: str) -> int:
    """
    Compute the Levenshtein edit distance between two strings.

    Uses a bottom-up dynamic programming table of size (m+1) x (n+1).
    Each cell dp[i][j] stores the minimum edit cost to transform
    s1[:i] into s2[:j].

    Args:
        s1 (str): Source string.
        s2 (str): Target string.

    Returns:
        int: Minimum number of single-character edits (insert, delete,
             substitute) required to transform s1 into s2.

    Example:
        >>> edit_distance("male", "mle")
        1
        >>> edit_distance("kitten", "sitting")
        3
    """