from functools import reduce

# ==========================================
# DYNAMIC PROGRAMMING (DP)
# ==========================================
def edit_distance(s1: str, s2: str) -> int:
    """
    Levenshtein Edit Distance algorithm (Dynamic Programming)
    to find typos in categorical data.
    """
    m, n = len(s1), len(s2)
    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1):
        for j in range(n + 1):
            if i == 0:
                dp[i][j] = j
            elif j == 0:
                dp[i][j] = i
            elif s1[i-1] == s2[j-1]:
                dp[i][j] = dp[i-1][j-1]
            else:
                dp[i][j] = 1 + min(dp[i][j-1],    # Insertion
                                   dp[i-1][j],    # Deletion
                                   dp[i-1][j-1])  # Substitution
    return dp[m][n]

# ==========================================
# FUNCTIONAL PROGRAMMING
# ==========================================
def clean_text_functional(text_list: list) -> list:
    """
    Functional programming approach using pure functions,
    map, and filter to clean text data.
    Converts texts to lowercase and strips whitespaces.
    """
    # Step 1: Filter only strings
    is_string = lambda x: isinstance(x, str)
    # # Step 2: Convert to lowercase and clean whitespaces (map)
    cleaner = lambda x: x.strip().lower()
    
    filtered = filter(is_string, text_list)
    cleaned = map(cleaner, filtered)
    
    return list(cleaned)