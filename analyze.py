"""
ShopNexa - Exploratory Data Analysis
Dataset: Online Shoppers Purchasing Intention
Path   : C:\\Users\\user\\Desktop\\shopnexa
"""

import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ----------------------------------------------------------
# 0. CONFIG
# ----------------------------------------------------------
BASE_DIR  = r"C:\Users\user\Desktop\shopnexa"
DATA_NAME = "online_shoppers_intention"
PLOT_DIR  = os.path.join(BASE_DIR, "eda_plots")
os.makedirs(PLOT_DIR, exist_ok=True)

sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (10, 5)


# ----------------------------------------------------------
# 1. LOAD DATASET (csv or arff)
# ----------------------------------------------------------
def load_dataset(base_dir: str, name: str) -> pd.DataFrame:
    for ext in [".csv", ".arff", ".xlsx", ".xls", ""]:
        path = os.path.join(base_dir, name + ext)
        if os.path.exists(path):
            print(f"[INFO] Loading file: {path}")
            if ext == ".csv":
                return pd.read_csv(path)
            if ext == ".arff":
                from scipy.io import arff
                data, _ = arff.loadarff(path)
                df = pd.DataFrame(data)
                # decode byte strings (UCI arff returns bytes)
                for col in df.select_dtypes([object]).columns:
                    try:
                        df[col] = df[col].str.decode("utf-8")
                    except Exception:
                        pass
                return df
            if ext in (".xlsx", ".xls"):
                return pd.read_excel(path)
    raise FileNotFoundError(
        f"Could not find '{name}' in {base_dir}. "
        "Make sure the file exists (e.g. online_shoppers_intention.csv)."
    )


df = load_dataset(BASE_DIR, DATA_NAME)

# Clean column names (in case of stray spaces / BOM)
df.columns = [c.strip().replace("\ufeff", "") for c in df.columns]

# Normalise target column to 0/1 for analysis
if "Revenue" in df.columns:
    df["Revenue"] = (
        df["Revenue"].astype(str)
        .str.strip().str.lower()
        .map({"true": 1, "false": 0, "1": 1, "0": 0})
        .fillna(df["Revenue"])
    )

print("\n" + "=" * 70)
print("1. BASIC OVERVIEW")
print("=" * 70)
print(f"Shape            : {df.shape[0]} rows, {df.shape[1]} columns")
print(f"Memory usage     : {df.memory_usage(deep=True).sum() / 1024**2:.2f} MB")
print("\nColumn data types:")
print(df.dtypes)

print("\nFirst 5 rows:")
print(df.head())

print("\nSample of last 5 rows:")
print(df.tail())


# ----------------------------------------------------------
# 2. MISSING VALUES & DUPLICATES
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("2. MISSING VALUES & DUPLICATES")
print("=" * 70)
missing = df.isnull().sum()
print("Missing values per column:")
print(missing[missing > 0] if missing.sum() else "  None")

dups = df.duplicated().sum()
print(f"\nDuplicate rows  : {dups}")
if dups:
    print("Dropping duplicates...")
    df = df.drop_duplicates().reset_index(drop=True)
    print(f"New shape after dropping duplicates: {df.shape}")


# ----------------------------------------------------------
# 3. DESCRIPTIVE STATISTICS
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("3. DESCRIPTIVE STATISTICS (numerical)")
print("=" * 70)
print(df.describe().T.round(3))

print("\nDescriptive statistics (categorical / object)")
print(df.describe(include=["object"]).T)


# ----------------------------------------------------------
# 4. FEATURE GROUPS
# ----------------------------------------------------------
target_col = "Revenue" if "Revenue" in df.columns else df.columns[-1]

# Explicit feature groups for this dataset
categorical_features = [
    c for c in ["Month", "VisitorType", "OperatingSystems",
                "Browser", "Region", "TrafficType", "Weekend"]
    if c in df.columns
]
numerical_features = [
    c for c in df.columns
    if c not in categorical_features and c != target_col
    and pd.api.types.is_numeric_dtype(df[c])
]

print("\n" + "=" * 70)
print("4. FEATURE GROUPS")
print("=" * 70)
print(f"Target column        : {target_col}")
print(f"Categorical features : {categorical_features}")
print(f"Numerical features   : {numerical_features}")


# ----------------------------------------------------------
# 5. TARGET VARIABLE ANALYSIS
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("5. TARGET VARIABLE (Revenue)")
print("=" * 70)
print(df[target_col].value_counts())
print("\nClass balance (%):")
print((df[target_col].value_counts(normalize=True) * 100).round(2))

plt.figure()
sns.countplot(x=target_col, data=df, palette="Set2")
plt.title("Distribution of Target Variable (Revenue)")
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "01_target_distribution.png"), dpi=150)
plt.show()


# ----------------------------------------------------------
# 6. CATEGORICAL FEATURE ANALYSIS
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("6. CATEGORICAL FEATURES")
print("=" * 70)
for col in categorical_features:
    print(f"\n--- {col} ---")
    print(df[col].value_counts(dropna=False))

    plt.figure(figsize=(10, 4))
    order = df[col].value_counts().index
    sns.countplot(data=df, x=col, order=order, palette="viridis")
    plt.title(f"Distribution of {col}")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, f"cat_{col}.png"), dpi=150)
    plt.show()

    # Relationship with target
    if col in df.columns and target_col in df.columns:
        plt.figure(figsize=(10, 4))
        sns.barplot(data=df, x=col, y=target_col,
                    order=order, ci=None, palette="mako")
        plt.title(f"Purchase Rate by {col}")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(os.path.join(PLOT_DIR, f"target_by_{col}.png"), dpi=150)
        plt.show()


# ----------------------------------------------------------
# 7. NUMERICAL FEATURE ANALYSIS
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("7. NUMERICAL FEATURES")
print("=" * 70)
for col in numerical_features:
    print(f"\n--- {col} ---")
    print(f"mean   : {df[col].mean():.3f}")
    print(f"median : {df[col].median():.3f}")
    print(f"std    : {df[col].std():.3f}")
    print(f"min    : {df[col].min():.3f}")
    print(f"max    : {df[col].max():.3f}")
    print(f"zeros  : {(df[col] == 0).sum()} ({(df[col] == 0).mean()*100:.1f}%)")

    # Histogram
    plt.figure(figsize=(10, 4))
    sns.histplot(df[col], bins=50, kde=True, color="steelblue")
    plt.title(f"Distribution of {col}")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, f"num_hist_{col}.png"), dpi=150)
    plt.show()

    # Boxplot vs target
    plt.figure(figsize=(8, 4))
    sns.boxplot(data=df, x=target_col, y=col, palette="Set3")
    plt.title(f"{col} vs Revenue")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, f"num_box_{col}.png"), dpi=150)
    plt.show()


# ----------------------------------------------------------
# 8. OUTLIER CHECK (IQR method)
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("8. OUTLIER SUMMARY (IQR method)")
print("=" * 70)
for col in numerical_features:
    q1, q3 = df[col].quantile([0.25, 0.75])
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    outliers = ((df[col] < lower) | (df[col] > upper)).sum()
    pct = outliers / len(df) * 100
    print(f"{col:<25} outliers: {outliers:>6} ({pct:.2f}%)")


# ----------------------------------------------------------
# 9. CORRELATION ANALYSIS
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("9. CORRELATION WITH TARGET")
print("=" * 70)
corr_cols = numerical_features + ([target_col] if target_col not in numerical_features else [])
corr = df[corr_cols].corr(numeric_only=True)

print("\nCorrelation with target:")
print(corr[target_col].sort_values(ascending=False).round(3))

plt.figure(figsize=(11, 8))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm",
            center=0, linewidths=0.4)
plt.title("Correlation Heatmap of Numerical Features")
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "correlation_heatmap.png"), dpi=150)
plt.show()


# ----------------------------------------------------------
# 10. FEATURE ENGINEERING PREVIEW
# ----------------------------------------------------------
print("\n" + "=" * 70)
print("10. FEATURE ENGINEERING PREVIEW")
print("=" * 70)

df_fe = df.copy()

# Total pages & total duration (classic engineered features for this dataset)
pages_cols = [c for c in ["Administrative", "Informational", "ProductRelated"]
              if c in df_fe.columns]
durat_cols = [c for c in ["Administrative_Duration", "Informational_Duration",
                          "ProductRelated_Duration"] if c in df_fe.columns]

if pages_cols:
    df_fe["TotalPages"] = df_fe[pages_cols].sum(axis=1)
if durat_cols:
    df_fe["TotalDuration"] = df_fe[durat_cols].sum(axis=1)

# Average time per product page (safe division)
if "ProductRelated_Duration" in df_fe.columns and "ProductRelated" in df_fe.columns:
    df_fe["AvgProductPageTime"] = (
        df_fe["ProductRelated_Duration"] / df_fe["ProductRelated"].replace(0, np.nan)
    ).fillna(0)

new_cols = [c for c in ["TotalPages", "TotalDuration", "AvgProductPageTime"]
            if c in df_fe.columns]
print("Engineered features created:")
print(df_fe[new_cols + [target_col]].describe().T.round(3))

# Correlations of engineered features with target
if new_cols:
    plt.figure(figsize=(8, 4))
    sns.heatmap(df_fe[new_cols + [target_col]].corr(numeric_only=True),
                annot=True, fmt=".2f", cmap="coolwarm", linewidths=0.4)
    plt.title("Correlation of Engineered Features with Revenue")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, "engineered_correlation.png"), dpi=150)
    plt.show()


# ----------------------------------------------------------
# 11. SAVE CLEANED DATASET
# ----------------------------------------------------------
clean_path = os.path.join(BASE_DIR, "online_shoppers_intention_clean.csv")
df_fe.to_csv(clean_path, index=False)
print("\n" + "=" * 70)
print("11. EXPORT")
print("=" * 70)
print(f"Cleaned + engineered dataset saved to:\n  {clean_path}")
print(f"All plots saved to:\n  {PLOT_DIR}")
print("\nEDA complete.")