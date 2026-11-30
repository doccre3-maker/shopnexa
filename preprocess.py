"""
ShopNexa - Balance the Online Shoppers Intention dataset using SMOTE
Input : online_shoppers_intention_clean.csv  (from your EDA script)
Output: online_shoppers_intention_balanced.csv
"""

import os
import pandas as pd
import numpy as np
from imblearn.over_sampling import SMOTE

# ----------------------------------------------------------
# CONFIG
# ----------------------------------------------------------
BASE_DIR = r"C:\Users\user\Desktop\shopnexa"
INPUT_FILE  = os.path.join(BASE_DIR, "online_shoppers_intention_clean.csv")
OUTPUT_FILE = os.path.join(BASE_DIR, "online_shoppers_intention_balanced.csv")

TARGET = "Revenue"
RANDOM_STATE = 42
SAMPLING_STRATEGY = 1.0     # 1.0 -> equal 0s and 1s. Use 0.8 if you want a softer balance.

# ----------------------------------------------------------
# 1. LOAD
# ----------------------------------------------------------
df = pd.read_csv(INPUT_FILE)
print(f"[INFO] Loaded: {INPUT_FILE}")
print(f"Shape before SMOTE : {df.shape}")
print("Class distribution (before):")
print(df[TARGET].value_counts())
print()

# ----------------------------------------------------------
# 2. SEPARATE FEATURES AND TARGET
# ----------------------------------------------------------
X = df.drop(columns=[TARGET]).copy()
y = df[TARGET].astype(int)

# ----------------------------------------------------------
# 3. ENCODE CATEGORICAL FEATURES
#    - Weekend is bool -> cast to int
#    - Month, VisitorType are strings -> one-hot
# ----------------------------------------------------------
if "Weekend" in X.columns:
    X["Weekend"] = X["Weekend"].astype(int)

cat_cols = [c for c in ["Month", "VisitorType"] if c in X.columns]
if cat_cols:
    print(f"[INFO] One-hot encoding: {cat_cols}")
    X = pd.get_dummies(X, columns=cat_cols, drop_first=True)

# Force everything numeric (safety)
X = X.astype(float)

print(f"Shape after encoding: {X.shape}")
print()

# ----------------------------------------------------------
# 4. APPLY SMOTE
# ----------------------------------------------------------
smote = SMOTE(
    sampling_strategy=SAMPLING_STRATEGY,
    k_neighbors=5,
    random_state=RANDOM_STATE
)
X_res, y_res = smote.fit_resample(X, y)

print(f"[INFO] Shape after SMOTE : {X_res.shape}")
print("Class distribution (after):")
print(pd.Series(y_res).value_counts())
print()

# ----------------------------------------------------------
# 5. REBUILD DATAFRAME AND SAVE
# ----------------------------------------------------------
balanced = X_res.copy()
balanced[TARGET] = y_res.astype(int)

# Shuffle so 0s and 1s are mixed (SMOTE appends synthetics at the end)
balanced = balanced.sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)

balanced.to_csv(OUTPUT_FILE, index=False)
print(f"[INFO] Balanced dataset saved to:\n       {OUTPUT_FILE}")
print(f"[INFO] Final shape: {balanced.shape}")
print(f"[INFO] Final class balance:")
print(balanced[TARGET].value_counts(normalize=True).round(4) * 100)