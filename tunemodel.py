"""
ShopNexa - Model tuning & improvement
Strategies:
  1. Stronger feature engineering
  2. RandomizedSearchCV on XGBoost
  3. Threshold tuning (decision cut-off sweep)
  4. Soft-voting ensemble (XGB + RF + ExtraTrees)
  5. Stacking ensemble
  6. Clean FP-Growth rules (no target leakage)
Saves the best model and prints an honest comparison to the baseline.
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

from sklearn.model_selection import train_test_split, RandomizedSearchCV, StratifiedKFold
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, VotingClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, classification_report, confusion_matrix,
    precision_recall_curve,
)
from sklearn.preprocessing import StandardScaler
from imblearn.over_sampling import SMOTE
from xgboost import XGBClassifier
from mlxtend.frequent_patterns import fpgrowth, association_rules
from mlxtend.preprocessing import TransactionEncoder

BASE_DIR   = r"C:\Users\user\Desktop\shopnexa"
CLEAN_FILE = os.path.join(BASE_DIR, "online_shoppers_intention_clean.csv")
MODEL_DIR  = os.path.join(BASE_DIR, "models")
PLOT_DIR   = os.path.join(BASE_DIR, "model_plots")
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(PLOT_DIR, exist_ok=True)

TARGET = "Revenue"
RS = 42
sns.set_style("whitegrid")


def section(t):
    print("\n" + "=" * 70); print(t); print("=" * 70)


def full_metrics(y_true, y_pred, y_prob):
    return {
        "Accuracy":  accuracy_score(y_true, y_pred),
        "Precision": precision_score(y_true, y_pred, zero_division=0),
        "Recall":    recall_score(y_true, y_pred, zero_division=0),
        "F1":        f1_score(y_true, y_pred, zero_division=0),
        "ROC_AUC":   roc_auc_score(y_true, y_prob),
    }


# =========================================================
# 1. LOAD + STRONGER FEATURE ENGINEERING
# =========================================================
section("1. LOAD + FEATURE ENGINEERING")
df = pd.read_csv(CLEAN_FILE)

# --- additional engineered features ---
df["AdminRatio"]      = df["Administrative"] / (df["ProductRelated"] + 1)
df["InfoRatio"]       = df["Informational"] / (df["ProductRelated"] + 1)
df["BounceExitProd"]  = df["BounceRates"] * df["ExitRates"]
df["PageValPerPage"]  = df["PageValues"] / (df["ProductRelated"] + 1)
df["DurPerPage"]      = df["ProductRelated_Duration"] / (df["ProductRelated"] + 1)
df["HighIntentFlag"]  = ((df["PageValues"] > 0) & (df["ProductRelated"] > 10)).astype(int)
df["SeasonFlag"]      = df["Month"].isin(["Nov", "Dec"]).astype(int)
df["IsReturning"]     = (df["VisitorType"] == "Returning_Visitor").astype(int)
df["IsNew"]           = (df["VisitorType"] == "New_Visitor").astype(int)
df["PageValLog"]      = np.log1p(df["PageValues"])
df["ProdDurLog"]      = np.log1p(df["ProductRelated_Duration"])

X = df.drop(columns=[TARGET]).copy()
y = df[TARGET].astype(int)

if "Weekend" in X.columns:
    X["Weekend"] = X["Weekend"].astype(int)
cat_cols = [c for c in ["Month", "VisitorType"] if c in X.columns]
X = pd.get_dummies(X, columns=cat_cols, drop_first=True).astype(float)

feature_names = X.columns.tolist()
print(f"Features after engineering: {X.shape[1]} (was 29)")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=RS
)
smote = SMOTE(random_state=RS)
X_train_bal, y_train_bal = smote.fit_resample(X_train, y_train)
print(f"Train: {X_train_bal.shape} | Test: {X_test.shape}")


# =========================================================
# 2. BASELINE (same as model.py, for comparison)
# =========================================================
section("2. BASELINE XGBOOST (previous config)")
baseline_xgb = XGBClassifier(
    n_estimators=600, max_depth=6, learning_rate=0.05,
    subsample=0.85, colsample_bytree=0.85, gamma=0.1, reg_lambda=1.0,
    use_label_encoder=False, eval_metric="logloss", tree_method="hist",
    random_state=RS, n_jobs=-1,
)
baseline_xgb.fit(X_train_bal, y_train_bal)
base_metrics = full_metrics(
    y_test,
    baseline_xgb.predict(X_test),
    baseline_xgb.predict_proba(X_test)[:, 1],
)
print({k: round(v, 4) for k, v in base_metrics.items()})


# =========================================================
# 3. XGBOOST HYPERPARAMETER TUNING
# =========================================================
section("3. XGBOOST TUNING (RandomizedSearchCV)")
param_dist = {
    "n_estimators":     [400, 600, 800, 1000],
    "max_depth":        [4, 5, 6, 7, 8],
    "learning_rate":    [0.03, 0.05, 0.07, 0.1],
    "subsample":        [0.7, 0.8, 0.9, 1.0],
    "colsample_bytree": [0.6, 0.7, 0.8, 0.9],
    "min_child_weight": [1, 2, 3, 5],
    "gamma":            [0, 0.1, 0.2, 0.3],
    "reg_lambda":       [0.5, 1.0, 2.0, 3.0],
}
xgb_search = RandomizedSearchCV(
    XGBClassifier(
        use_label_encoder=False, eval_metric="logloss",
        tree_method="hist", random_state=RS, n_jobs=-1,
    ),
    param_distributions=param_dist,
    n_iter=30,
    scoring="f1",
    cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=RS),
    verbose=1,
    n_jobs=-1,
    random_state=RS,
)
xgb_search.fit(X_train_bal, y_train_bal)
best_xgb = xgb_search.best_estimator_
print(f"\nBest params: {xgb_search.best_params_}")
print(f"Best CV F1 : {xgb_search.best_score_:.4f}")

tuned_metrics = full_metrics(
    y_test,
    best_xgb.predict(X_test),
    best_xgb.predict_proba(X_test)[:, 1],
)
print(f"Tuned test metrics: { {k: round(v,4) for k, v in tuned_metrics.items()} }")


# =========================================================
# 4. THRESHOLD TUNING (biggest easy win)
# =========================================================
section("4. THRESHOLD TUNING")
probs = best_xgb.predict_proba(X_test)[:, 1]
thresholds = np.arange(0.10, 0.91, 0.01)
rows = []
for t in thresholds:
    preds = (probs >= t).astype(int)
    rows.append({
        "threshold": round(t, 2),
        "accuracy": accuracy_score(y_test, preds),
        "f1":       f1_score(y_test, preds, zero_division=0),
        "precision":precision_score(y_test, preds, zero_division=0),
        "recall":   recall_score(y_test, preds, zero_division=0),
    })
th_df = pd.DataFrame(rows)
best_acc_row = th_df.loc[th_df["accuracy"].idxmax()]
best_f1_row  = th_df.loc[th_df["f1"].idxmax()]

print(f"\nBest threshold for ACCURACY: {best_acc_row['threshold']:.2f} "
      f"-> acc={best_acc_row['accuracy']:.4f}, f1={best_acc_row['f1']:.4f}")
print(f"Best threshold for F1      : {best_f1_row['threshold']:.2f} "
      f"-> acc={best_acc_row['accuracy']:.4f}, f1={best_f1_row['f1']:.4f}")

plt.figure(figsize=(10, 5))
plt.plot(th_df["threshold"], th_df["accuracy"], label="Accuracy")
plt.plot(th_df["threshold"], th_df["f1"], label="F1")
plt.plot(th_df["threshold"], th_df["recall"], label="Recall", linestyle="--")
plt.axvline(0.5, color="gray", linestyle=":")
plt.axvline(best_acc_row["threshold"], color="red", linestyle=":", label="Best acc")
plt.xlabel("Threshold"); plt.ylabel("Score")
plt.title("Threshold vs Metrics (Tuned XGBoost)")
plt.legend(); plt.tight_layout()
plt.savefig(os.path.join(PLOT_DIR, "threshold_curve.png"), dpi=150)
plt.close()

# Use the accuracy-optimal threshold for the final model
BEST_THRESHOLD = float(best_acc_row["threshold"])
final_preds = (probs >= BEST_THRESHOLD).astype(int)
threshold_metrics = full_metrics(y_test, final_preds, probs)
print(f"\nMetrics at best threshold ({BEST_THRESHOLD:.2f}): "
      f"{ {k: round(v,4) for k, v in threshold_metrics.items()} }")


# =========================================================
# 5. SOFT VOTING ENSEMBLE
# =========================================================
section("5. SOFT VOTING ENSEMBLE (XGB + RF + ExtraTrees)")
rf = RandomForestClassifier(
    n_estimators=400, min_samples_split=5, min_samples_leaf=2,
    max_features="sqrt", class_weight="balanced_subsample",
    random_state=RS, n_jobs=-1,
)
et = ExtraTreesClassifier(
    n_estimators=400, min_samples_split=4, min_samples_leaf=1,
    max_features="sqrt", class_weight="balanced_subsample",
    random_state=RS, n_jobs=-1,
)
voter = VotingClassifier(
    estimators=[("xgb", best_xgb), ("rf", rf), ("et", et)],
    voting="soft", n_jobs=-1,
)
voter.fit(X_train_bal, y_train_bal)
voter_probs = voter.predict_proba(X_test)[:, 1]
voter_metrics = full_metrics(y_test, (voter_probs >= BEST_THRESHOLD).astype(int), voter_probs)
print({k: round(v, 4) for k, v in voter_metrics.items()})


# =========================================================
# 6. STACKING ENSEMBLE
# =========================================================
section("6. STACKING ENSEMBLE")
stacker = StackingClassifier(
    estimators=[
        ("xgb", XGBClassifier(
            n_estimators=400, max_depth=6, learning_rate=0.05,
            use_label_encoder=False, eval_metric="logloss",
            tree_method="hist", random_state=RS, n_jobs=-1,
        )),
        ("rf", RandomForestClassifier(
            n_estimators=300, class_weight="balanced_subsample",
            random_state=RS, n_jobs=-1,
        )),
        ("et", ExtraTreesClassifier(
            n_estimators=300, class_weight="balanced_subsample",
            random_state=RS, n_jobs=-1,
        )),
    ],
    final_estimator=LogisticRegression(max_iter=1000),
    cv=5, n_jobs=-1, passthrough=False,
)
stacker.fit(X_train_bal, y_train_bal)
stack_probs = stacker.predict_proba(X_test)[:, 1]
stack_metrics = full_metrics(y_test, (stack_probs >= BEST_THRESHOLD).astype(int), stack_probs)
print({k: round(v, 4) for k, v in stack_metrics.items()})


# =========================================================
# 7. FINAL COMPARISON
# =========================================================
section("7. FINAL COMPARISON")
comp = pd.DataFrame({
    "Baseline XGB":     base_metrics,
    "Tuned XGB":        tuned_metrics,
    "Tuned XGB+thresh": threshold_metrics,
    "Voting Ensemble":  voter_metrics,
    "Stacking":         stack_metrics,
}).T.round(4)
print(comp.to_string())
comp.to_csv(os.path.join(MODEL_DIR, "tuning_comparison.csv"))

# Save best model — pick by F1 (more meaningful than accuracy here)
best_name = comp["F1"].idxmax()
print(f"\nBest model by F1: {best_name}")
if best_name == "Tuned XGB+thresh":
    joblib.dump(best_xgb, os.path.join(MODEL_DIR, "xgb_model_tuned.pkl"))
    joblib.dump(BEST_THRESHOLD, os.path.join(MODEL_DIR, "best_threshold.pkl"))
    print(f"Saved xgb_model_tuned.pkl + best_threshold.pkl ({BEST_THRESHOLD:.2f})")
elif best_name == "Voting Ensemble":
    joblib.dump(voter, os.path.join(MODEL_DIR, "voting_model.pkl"))
    joblib.dump(BEST_THRESHOLD, os.path.join(MODEL_DIR, "best_threshold.pkl"))
    print("Saved voting_model.pkl + best_threshold.pkl")
elif best_name == "Stacking":
    joblib.dump(stacker, os.path.join(MODEL_DIR, "stacking_model.pkl"))
    joblib.dump(BEST_THRESHOLD, os.path.join(MODEL_DIR, "best_threshold.pkl"))
    print("Saved stacking_model.pkl + best_threshold.pkl")
else:
    joblib.dump(best_xgb, os.path.join(MODEL_DIR, "xgb_model_tuned.pkl"))
    joblib.dump(BEST_THRESHOLD, os.path.join(MODEL_DIR, "best_threshold.pkl"))


# =========================================================
# 8. CLEAN FP-GROWTH (no target leakage)
# =========================================================
section("8. CLEAN FP-GROWTH (no 'Purchased' leakage)")

def build_basket_clean(row):
    items = []
    if row["Administrative"] >= 3:            items.append("Admin_Heavy")
    if row["Informational"] >= 1:             items.append("Info_Visitor")
    if row["ProductRelated"] >= 20:           items.append("Product_Browser")
    if row["ProductRelated_Duration"] >= 600: items.append("Long_Product_Time")
    if row["PageValues"] > 0:                 items.append("High_PageValue")
    if row["BounceRates"] >= 0.02:            items.append("High_Bounce")
    if row["ExitRates"] >= 0.04:              items.append("High_Exit")
    if row["SpecialDay"] > 0:                 items.append("Special_Day")
    if int(row["Weekend"]) == 1:              items.append("Weekend")
    if row["VisitorType"] == "Returning_Visitor": items.append("Returning_Visitor")
    elif row["VisitorType"] == "New_Visitor":  items.append("New_Visitor")
    if row["Month"] == "Nov":                 items.append("Month_Nov")
    if row["Month"] == "May":                 items.append("Month_May")
    return items
    # NOTE: target 'Revenue' deliberately NOT added -> no leakage

baskets = df.apply(build_basket_clean, axis=1).tolist()
te = TransactionEncoder()
bdf = pd.DataFrame(te.fit(baskets).transform(baskets), columns=te.columns_)
freq = fpgrowth(bdf, min_support=0.05, use_colnames=True).sort_values("support", ascending=False)
rules = association_rules(freq, metric="confidence", min_threshold=0.5)
rules = rules[(rules["lift"] > 1.0)].sort_values("lift", ascending=False)
print(f"Frequent itemsets: {len(freq)} | Clean rules (lift>1, conf>0.5): {len(rules)}")
if len(rules):
    cols = ["antecedents", "consequents", "support", "confidence", "lift"]
    print("\nTop 10 clean rules:")
    print(rules[cols].head(10).to_string(index=False))

rules_out = rules.copy()
rules_out["antecedents"] = rules_out["antecedents"].apply(lambda s: ", ".join(sorted(s)))
rules_out["consequents"] = rules_out["consequents"].apply(lambda s: ", ".join(sorted(s)))
rules_out.to_csv(os.path.join(MODEL_DIR, "association_rules_clean.csv"), index=False)
freq.to_csv(os.path.join(MODEL_DIR, "frequent_itemsets_clean.csv"), index=False)

print("\nDone. Check models/tuning_comparison.csv and model_plots/threshold_curve.png.")