"""
ShopNexa - Model Training Script
Trains all four algorithms from the project abstract:
  1. XGBoost          - purchase-intention prediction
  2. Random Forest    - purchase-intention prediction (baseline comparison)
  3. K-Means          - behavioural segmentation
  4. FP-Growth        - association rule mining on session baskets

Produces:
  models/xgb_model.pkl, rf_model.pkl, kmeans_model.pkl, kmeans_scaler.pkl
  models/model_comparison.csv, cluster_profiles.csv, association_rules.csv
  model_plots/*.png
"""

import os
os.environ.setdefault("LOKY_MAX_CPU_COUNT", str(os.cpu_count() or 1))

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.cluster import KMeans
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report,
)
from sklearn.decomposition import PCA
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier
from mlxtend.frequent_patterns import fpgrowth, association_rules
from mlxtend.preprocessing import TransactionEncoder

# =========================================================
# CONFIG
# =========================================================
BASE_DIR = r"C:\Users\user\Desktop\shopnexa"
CLEAN_FILE = os.path.join(BASE_DIR, "online_shoppers_intention_clean.csv")
MODEL_DIR  = os.path.join(BASE_DIR, "models")
PLOT_DIR   = os.path.join(BASE_DIR, "model_plots")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR, exist_ok=True)

TARGET = "Revenue"
RANDOM_STATE = 42

sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (10, 5)


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def evaluate_model(name, model, X_test, y_test):
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    metrics = {
        "Accuracy":  accuracy_score(y_test, y_pred),
        "Precision": precision_score(y_test, y_pred, zero_division=0),
        "Recall":    recall_score(y_test, y_pred, zero_division=0),
        "F1":        f1_score(y_test, y_pred, zero_division=0),
        "ROC_AUC":   roc_auc_score(y_test, y_prob),
    }

    print(f"\n--- {name} ---")
    for k, v in metrics.items():
        print(f"  {k:<10}: {v:.4f}")
    print("\nClassification report:")
    print(classification_report(y_test, y_pred,
                                target_names=["No Purchase", "Purchase"]))

    cm = confusion_matrix(y_test, y_pred)
    plt.figure(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["No Purchase", "Purchase"],
                yticklabels=["No Purchase", "Purchase"])
    plt.xlabel("Predicted"); plt.ylabel("Actual")
    plt.title(f"Confusion Matrix - {name}")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, f"cm_{name.replace(' ', '_')}.png"), dpi=150)
    plt.close()
    return metrics


# =========================================================
# 1. LOAD & PREPARE
# =========================================================
section("1. LOAD DATA")
df = pd.read_csv(CLEAN_FILE)
print(f"Shape: {df.shape}")

X = df.drop(columns=[TARGET]).copy()
y = df[TARGET].astype(int)

if "Weekend" in X.columns:
    X["Weekend"] = X["Weekend"].astype(int)
cat_cols = [c for c in ["Month", "VisitorType"] if c in X.columns]
X = pd.get_dummies(X, columns=cat_cols, drop_first=True)
X = X.astype(float)

feature_names = X.columns.tolist()
print(f"Features after encoding: {X.shape[1]}")


# =========================================================
# 2. STRATIFIED TRAIN / TEST SPLIT
# =========================================================
section("2. TRAIN / TEST SPLIT (80/20, stratified)")
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
)
print(f"Train: {X_train.shape} | pos rate = {y_train.mean():.4f}")
print(f"Test : {X_test.shape} | pos rate = {y_test.mean():.4f}")


# =========================================================
# 3. SMOTE ON TRAIN ONLY
# =========================================================
section("3. SMOTE (train set only)")
smote = SMOTE(random_state=RANDOM_STATE)
X_train_bal, y_train_bal = smote.fit_resample(X_train, y_train)
print(f"Before: {X_train.shape} | {y_train.value_counts().to_dict()}")
print(f"After : {X_train_bal.shape} | {pd.Series(y_train_bal).value_counts().to_dict()}")


# =========================================================
# 4. XGBOOST
# =========================================================
section("4. XGBOOST")
xgb_model = XGBClassifier(
    n_estimators=600,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.85,
    colsample_bytree=0.85,
    min_child_weight=1,
    gamma=0.1,
    reg_lambda=1.0,
    use_label_encoder=False,
    eval_metric="logloss",
    tree_method="hist",
    random_state=RANDOM_STATE,
    n_jobs=-1,
)
xgb_model.fit(X_train_bal, y_train_bal)
xgb_metrics = evaluate_model("XGBoost", xgb_model, X_test, y_test)
joblib.dump(xgb_model, os.path.join(MODEL_DIR, "xgb_model.pkl"))


# =========================================================
# 5. RANDOM FOREST
# =========================================================
section("5. RANDOM FOREST")
rf_model = RandomForestClassifier(
    n_estimators=400,
    min_samples_split=5,
    min_samples_leaf=2,
    max_features="sqrt",
    class_weight="balanced_subsample",
    random_state=RANDOM_STATE,
    n_jobs=-1,
)
rf_model.fit(X_train_bal, y_train_bal)
rf_metrics = evaluate_model("Random Forest", rf_model, X_test, y_test)
joblib.dump(rf_model, os.path.join(MODEL_DIR, "rf_model.pkl"))


# =========================================================
# 6. COMPARISON + FEATURE IMPORTANCE
# =========================================================
section("6. MODEL COMPARISON")
comp = pd.DataFrame({"XGBoost": xgb_metrics, "Random Forest": rf_metrics}).T
print(comp.round(4).to_string())
comp.to_csv(os.path.join(MODEL_DIR, "model_comparison.csv"))

for name, model in [("XGBoost", xgb_model), ("Random Forest", rf_model)]:
    imp = pd.Series(model.feature_importances_, index=feature_names) \
        .sort_values(ascending=False).head(15)
    plt.figure(figsize=(10, 6))
    sns.barplot(x=imp.values, y=imp.index, palette="viridis")
    plt.title(f"Top 15 Feature Importances - {name}")
    plt.xlabel("Importance")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOT_DIR, f"feat_imp_{name.replace(' ', '_')}.png"), dpi=150)
    plt.close()


# =========================================================
# 7. K-MEANS CLUSTERING
# =========================================================
section("7. K-MEANS CLUSTERING")

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)
joblib.dump(scaler, os.path.join(MODEL_DIR, "kmeans_scaler.pkl"))

inertias = []
K_RANGE = range(2, 9)
for k in K_RANGE:
    km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10).fit(X_scaled)
    inertias.append(km.inertia_)

plt.figure()
plt.plot(list(K_RANGE), inertias, marker="o", color="steelblue")
plt.xlabel("k"); plt.ylabel("Inertia")
plt.title("Elbow Method for K-Means")
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "kmeans_elbow.png"), dpi=150)
plt.close()

K = 4
kmeans = KMeans(n_clusters=K, random_state=RANDOM_STATE, n_init=10)
clusters = kmeans.fit_predict(X_scaled)
joblib.dump(kmeans, os.path.join(MODEL_DIR, "kmeans_model.pkl"))

X_c = X.copy()
X_c["Cluster"] = clusters
X_c["Revenue"] = y.values

print(f"K-Means fitted with k={K}")
print("Cluster sizes:")
print(X_c["Cluster"].value_counts().sort_index())

profile_cols = ["ProductRelated", "ProductRelated_Duration", "PageValues",
                "BounceRates", "ExitRates", "TotalPages", "TotalDuration", "Revenue"]
profile_cols = [c for c in profile_cols if c in X_c.columns]

cluster_profile = X_c.groupby("Cluster")[profile_cols].mean().round(2)
rename_map = {
    "ProductRelated": "Avg_ProductPages",
    "ProductRelated_Duration": "Avg_ProductDuration",
    "PageValues": "Avg_PageValues",
    "BounceRates": "Avg_BounceRate",
    "ExitRates": "Avg_ExitRate",
    "TotalPages": "Avg_TotalPages",
    "TotalDuration": "Avg_TotalDuration",
    "Revenue": "Purchase_Rate",
}
cluster_profile = cluster_profile.rename(columns=rename_map)
print("\nCluster profiles:")
print(cluster_profile)
cluster_profile.to_csv(os.path.join(MODEL_DIR, "cluster_profiles.csv"))

pca = PCA(n_components=2, random_state=RANDOM_STATE)
X_pca = pca.fit_transform(X_scaled)
plt.figure(figsize=(10, 6))
sc = plt.scatter(X_pca[:, 0], X_pca[:, 1], c=clusters, cmap="tab10", s=8, alpha=0.7)
plt.colorbar(sc, label="Cluster")
plt.xlabel("PC1"); plt.ylabel("PC2")
plt.title(f"K-Means Clusters (k={K}) - PCA projection")
plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "kmeans_pca.png"), dpi=150)
plt.close()


# =========================================================
# 8. FP-GROWTH
# =========================================================
section("8. FP-GROWTH ASSOCIATION RULES")
print("NOTE: this dataset is session-level, not product-level.")
print("Baskets are built from behaviour categories so that FP-Growth")
print("demonstrates real rules on YOUR data. Swap in a product")
print("transaction dataset (e.g. UCI Online Retail) for real")
print("'frequently bought together' recommendations.\n")

def build_basket(row):
    items = []
    if row["Administrative"] >= 3:               items.append("Admin_Heavy")
    if row["Informational"] >= 1:                items.append("Info_Visitor")
    if row["ProductRelated"] >= 20:              items.append("Product_Browser")
    if row["ProductRelated_Duration"] >= 600:    items.append("Long_Product_Time")
    if row["PageValues"] > 0:                    items.append("High_PageValue")
    if row["BounceRates"] >= 0.02:               items.append("High_Bounce")
    if row["ExitRates"] >= 0.04:                 items.append("High_Exit")
    if row["SpecialDay"] > 0:                    items.append("Special_Day")
    if int(row["Weekend"]) == 1:                 items.append("Weekend")
    vt = row["VisitorType"]
    if vt == "Returning_Visitor":                items.append("Returning_Visitor")
    elif vt == "New_Visitor":                    items.append("New_Visitor")
    if row["Month"] == "Nov":                    items.append("Month_Nov")
    if row["Month"] == "May":                    items.append("Month_May")
    if int(row["Revenue"]) == 1:                 items.append("Purchased")
    return items

baskets = df.apply(build_basket, axis=1).tolist()

te = TransactionEncoder()
basket_df = pd.DataFrame(te.fit(baskets).transform(baskets), columns=te.columns_)

frequent = fpgrowth(basket_df, min_support=0.05, use_colnames=True) \
    .sort_values("support", ascending=False)
print(f"Frequent itemsets found: {len(frequent)}")
print("\nTop 10 frequent itemsets:")
print(frequent.head(10).to_string(index=False))

rules = association_rules(frequent, metric="confidence", min_threshold=0.5)
rules = rules[rules["lift"] > 1.0].sort_values("lift", ascending=False)
print(f"\nRules with lift > 1 and confidence > 0.5: {len(rules)}")

if len(rules):
    cols = ["antecedents", "consequents", "support", "confidence", "lift"]
    print("\nTop 10 rules by lift:")
    print(rules[cols].head(10).to_string(index=False))

rules_out = rules.copy()
rules_out["antecedents"] = rules_out["antecedents"].apply(lambda s: ", ".join(sorted(s)))
rules_out["consequents"] = rules_out["consequents"].apply(lambda s: ", ".join(sorted(s)))
rules_out.to_csv(os.path.join(MODEL_DIR, "association_rules.csv"), index=False)
frequent.to_csv(os.path.join(MODEL_DIR, "frequent_itemsets.csv"), index=False)


# =========================================================
# 9. SUMMARY
# =========================================================
section("9. FILES SAVED")
for f in sorted(os.listdir(MODEL_DIR)):
    size = os.path.getsize(os.path.join(MODEL_DIR, f)) / 1024
    print(f"  models/{f:<35} ({size:.1f} KB)")
print(f"\nAll plots in: {PLOT_DIR}")
print("\nModel training complete.")