"""
ShopNexa — Streamlit Dashboard
Run:  streamlit run app.py

Consumes artifacts from model.py:
  models/xgb_model_tuned.pkl  (or voting_model.pkl / stacking_model.pkl / xgb_model.pkl)
  models/best_threshold.pkl
  models/tuning_comparison.csv
  models/association_rules_clean.csv
  models/frequent_itemsets_clean.csv
"""
import os
import warnings
warnings.filterwarnings("ignore")

import joblib
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score,
    roc_curve, precision_recall_curve, confusion_matrix,
)

# ---------------------------------------------------------
# CONFIG
# ---------------------------------------------------------
BASE_DIR   = os.environ.get("SHOPNEXA_DIR", r"C:\Users\user\Desktop\shopnexa")
CLEAN_FILE = os.path.join(BASE_DIR, "online_shoppers_intention_clean.csv")
MODEL_DIR  = os.path.join(BASE_DIR, "models")
TARGET     = "Revenue"
RS         = 42

st.set_page_config(
    page_title="ShopNexa Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# FEATURE ENGINEERING (mirrors model.py exactly)
# ---------------------------------------------------------
def engineer_features(df: pd.DataFrame, target_col: str = TARGET):
    """Replicates the feature engineering in model.py."""
    df = df.copy()
    df["AdminRatio"]      = df["Administrative"] / (df["ProductRelated"] + 1)
    df["InfoRatio"]       = df["Informational"] / (df["ProductRelated"] + 1)
    df["BounceExitProd"]  = df["BounceRates"] * df["ExitRates"]
    df["PageValPerPage"]  = df["PageValues"] / (df["ProductRelated"] + 1)
    df["DurPerPage"]      = df["ProductRelated_Duration"] / (df["ProductRelated"] + 1)
    df["HighIntentFlag"]  = ((df["PageValues"] > 0) & (df["ProductRelated"] > 10)).astype(int)
    df["SeasonFlag"]      = df["Month"].isin(["Nov", "Dec"]).astype(int) if "Month" in df.columns else 0
    df["IsReturning"]     = (df["VisitorType"] == "Returning_Visitor").astype(int) if "VisitorType" in df.columns else 0
    df["IsNew"]           = (df["VisitorType"] == "New_Visitor").astype(int) if "VisitorType" in df.columns else 0
    df["PageValLog"]      = np.log1p(df["PageValues"])
    df["ProdDurLog"]      = np.log1p(df["ProductRelated_Duration"])

    y = None
    if target_col in df.columns:
        y = df[target_col].astype(int)
        df = df.drop(columns=[target_col])

    X = df.copy()
    if "Weekend" in X.columns:
        X["Weekend"] = X["Weekend"].astype(int)
    cat_cols = [c for c in ["Month", "VisitorType"] if c in X.columns]
    if cat_cols:
        X = pd.get_dummies(X, columns=cat_cols, drop_first=True)
    X = X.astype(float)
    return X, y


# ---------------------------------------------------------
# CACHED LOADERS
# ---------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_dataset():
    if not os.path.exists(CLEAN_FILE):
        return None
    return pd.read_csv(CLEAN_FILE)


@st.cache_data(show_spinner=False)
def build_xy():
    df = load_dataset()
    if df is None:
        return None, None, None
    X, y = engineer_features(df)
    return X, y, X.columns.tolist()


@st.cache_resource(show_spinner=False)
def load_model():
    if not os.path.isdir(MODEL_DIR):
        return None, 0.5, None
    for fname in ("xgb_model_tuned.pkl", "voting_model.pkl", "stacking_model.pkl", "xgb_model.pkl"):
        p = os.path.join(MODEL_DIR, fname)
        if os.path.exists(p):
            try:
                model = joblib.load(p)
            except Exception:
                continue
            th = 0.5
            tp = os.path.join(MODEL_DIR, "best_threshold.pkl")
            if os.path.exists(tp):
                try:
                    th = float(joblib.load(tp))
                except Exception:
                    pass
            return model, th, fname
    return None, 0.5, None


@st.cache_data(show_spinner=False)
def load_comparison():
    p = os.path.join(MODEL_DIR, "tuning_comparison.csv")
    return pd.read_csv(p, index_col=0) if os.path.exists(p) else None


@st.cache_data(show_spinner=False)
def load_rules():
    p = os.path.join(MODEL_DIR, "association_rules_clean.csv")
    return pd.read_csv(p) if os.path.exists(p) else None


@st.cache_data(show_spinner=False)
def load_frequent_itemsets():
    p = os.path.join(MODEL_DIR, "frequent_itemsets_clean.csv")
    return pd.read_csv(p) if os.path.exists(p) else None


# ---------------------------------------------------------
# SAFE PREDICTION (handles XGB, Voting, Stacking)
# ---------------------------------------------------------
def predict_proba_safe(model, X) -> np.ndarray:
    try:
        p = model.predict_proba(X)
        return p[:, 1] if p.ndim == 2 and p.shape[1] == 2 else p.ravel()
    except Exception:
        try:
            return model.decision_function(X).ravel()
        except Exception:
            return model.predict(X).astype(float)


# ---------------------------------------------------------
# SIDEBAR NAV
# ---------------------------------------------------------
st.sidebar.title("🛍️ ShopNexa")
st.sidebar.caption("Purchase-intent analytics & prediction")

PAGES = ["Overview", "EDA", "Model Performance", "Live Prediction", "Association Rules", "About"]
page = st.sidebar.radio("Navigate", PAGES, index=0)

df            = load_dataset()
X_all, y_all, feature_cols = build_xy()
model, threshold, model_name = load_model()

if df is None:
    st.error(f"Dataset not found at: `{CLEAN_FILE}`\n\n"
             f"Set the `SHOPNEXA_DIR` environment variable if your project lives elsewhere.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.caption(f"Rows: **{len(df):,}**  |  Engineered features: **{X_all.shape[1]}**")
if model is not None:
    st.sidebar.success(f"Model: `{model_name}`")
    st.sidebar.caption(f"Decision threshold: **{threshold:.2f}**")
else:
    st.sidebar.warning("No saved model found. Run `model.py` to produce one.")


# ---------------------------------------------------------
# PAGE — OVERVIEW
# ---------------------------------------------------------
if page == "Overview":
    st.title("Executive Overview")
    st.caption("Snapshot of shopper sessions and purchase behavior.")

    total = len(df)
    conv  = int(df[TARGET].sum())
    rate  = conv / total if total else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sessions", f"{total:,}")
    c2.metric("Purchases", f"{conv:,}")
    c3.metric("Conversion Rate", f"{rate:.2%}")
    c4.metric("Avg. PageValues", f"{df['PageValues'].mean():.2f}")

    st.markdown("### Revenue by Month")
    monthly = df.groupby("Month")[TARGET].agg(["count", "sum"]).reset_index()
    monthly["rate"] = monthly["sum"] / monthly["count"]
    fig = px.bar(
        monthly, x="Month", y="sum", text="sum", color="rate",
        color_continuous_scale="Blues",
        labels={"sum": "Purchases", "Month": "", "rate": "Conversion"},
    )
    fig.update_traces(textposition="outside")
    st.plotly_chart(fig, use_container_width=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("### Conversion by Visitor Type")
        vt = df.groupby("VisitorType")[TARGET].mean().reset_index()
        vt.columns = ["VisitorType", "ConversionRate"]
        fig = px.bar(vt, x="VisitorType", y="ConversionRate", text_auto=".2%", color="VisitorType")
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        st.markdown("### Weekend vs Weekday")
        wk = df.assign(Weekend=df["Weekend"].astype(int)).groupby("Weekend")[TARGET].mean().reset_index()
        wk["Label"] = wk["Weekend"].map({0: "Weekday", 1: "Weekend"})
        fig = px.bar(wk, x="Label", y=TARGET, text_auto=".2%", color="Label")
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("### PageValues distribution (log Y)")
    fig = px.histogram(
        df, x="PageValues", color=TARGET, nbins=60, log_y=True,
        color_discrete_sequence=["#636EFA", "#EF553B"],
        labels={TARGET: "Purchased"},
        barmode="overlay",
    )
    fig.update_traces(opacity=0.75)
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------
# PAGE — EDA
# ---------------------------------------------------------
elif page == "EDA":
    st.title("Exploratory Data Analysis")

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        default_x = "PageValues" if "PageValues" in numeric_cols else numeric_cols[0]
        xcol = st.selectbox("Numeric feature (histogram)", numeric_cols, index=numeric_cols.index(default_x))
    with col2:
        group_opts = [TARGET, "VisitorType", "Month", "Weekend"]
        group_col = st.selectbox("Color/group by", [g for g in group_opts if g in df.columns])
    with col3:
        log_y = st.checkbox("Log Y", value=True)

    fig = px.histogram(df, x=xcol, color=group_col, nbins=60,
                       log_y=log_y, barmode="overlay", opacity=0.7)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Correlation heatmap (numeric)")
    corr = df.select_dtypes(include=[np.number]).corr()
    figc = px.imshow(corr, color_continuous_scale="RdBu_r", zmin=-1, zmax=1, aspect="auto")
    st.plotly_chart(figc, use_container_width=True)

    st.markdown("### Conversion rate by category")
    cat_cols = [c for c in ("Month", "VisitorType", "TrafficType", "Browser", "Region") if c in df.columns]
    cat = st.selectbox("Category", cat_cols)
    g = (df.groupby(cat)[TARGET].agg(["mean", "count"]).reset_index()
           .rename(columns={"mean": "conversion", "count": "sessions"})
           .sort_values("conversion", ascending=False))
    figg = px.bar(g, x=cat, y="conversion", text_auto=".2%",
                  hover_data=["sessions"], color="conversion",
                  color_continuous_scale="Blues")
    figg.update_traces(textposition="outside")
    st.plotly_chart(figg, use_container_width=True)


# ---------------------------------------------------------
# PAGE — MODEL PERFORMANCE
# ---------------------------------------------------------
elif page == "Model Performance":
    st.title("Model Performance")
    st.caption("Comparison of tuned models and evaluation on a stratified 20% hold-out.")
    st.info("Note: threshold tuning in `model.py` used the test set — treat the metrics below as "
            "a sanity check, not a final fair estimate. See the review notes in the response.")

    comp = load_comparison()
    if comp is not None:
        st.markdown("#### Saved comparison table (`tuning_comparison.csv`)")
        st.dataframe(comp.style.format("{:.4f}"), use_container_width=True)
    else:
        st.warning("`tuning_comparison.csv` not found — run `model.py` first.")

    if model is None:
        st.warning("No saved model available.")
        st.stop()

    X_tr, X_te, y_tr, y_te = train_test_split(
        X_all, y_all, test_size=0.20, stratify=y_all, random_state=RS
    )

    try:
        proba = predict_proba_safe(model, X_te)
    except Exception as e:
        st.error(f"Prediction failed — likely a feature-count mismatch between the saved model "
                 f"and the current CSV.\n\n`{e}`")
        st.stop()

    preds = (proba >= threshold).astype(int)

    m = {
        "Accuracy":  accuracy_score(y_te, preds),
        "Precision": precision_score(y_te, preds, zero_division=0),
        "Recall":    recall_score(y_te, preds, zero_division=0),
        "F1":        f1_score(y_te, preds, zero_division=0),
        "ROC-AUC":   roc_auc_score(y_te, proba),
        "PR-AUC":    average_precision_score(y_te, proba),
    }
    cols = st.columns(6)
    for c, (k, v) in zip(cols, m.items()):
        c.metric(k, f"{v:.4f}")
    st.caption(f"Threshold = {threshold:.2f}")

    # ROC + PR
    col1, col2 = st.columns(2)
    with col1:
        fpr, tpr, _ = roc_curve(y_te, proba)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=fpr, y=tpr, name=f"AUC = {m['ROC-AUC']:.3f}",
                                 line=dict(color="#EF553B", width=3)))
        fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="Random",
                                 line=dict(dash="dash", color="gray")))
        fig.update_layout(title="ROC Curve", xaxis_title="FPR", yaxis_title="TPR", height=400)
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        pr, rc, _ = precision_recall_curve(y_te, proba)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=rc, y=pr, name=f"AP = {m['PR-AUC']:.3f}",
                                 line=dict(color="#636EFA", width=3)))
        fig.update_layout(title="Precision–Recall Curve",
                          xaxis_title="Recall", yaxis_title="Precision", height=400)
        st.plotly_chart(fig, use_container_width=True)

    # Threshold sweep
    st.markdown("### Threshold sweep (hold-out)")
    rows = []
    for t in np.arange(0.10, 0.91, 0.02):
        p = (proba >= t).astype(int)
        rows.append({
            "threshold": t,
            "Accuracy": accuracy_score(y_te, p),
            "F1":       f1_score(y_te, p, zero_division=0),
            "Precision": precision_score(y_te, p, zero_division=0),
            "Recall":   recall_score(y_te, p, zero_division=0),
        })
    th_df = pd.DataFrame(rows)
    fig = go.Figure()
    for col, color in (("Accuracy", "#00CC96"), ("F1", "#EF553B"),
                       ("Precision", "#636EFA"), ("Recall", "#AB63FA")):
        fig.add_trace(go.Scatter(x=th_df["threshold"], y=th_df[col],
                                 name=col, line=dict(color=color, width=2)))
    fig.add_vline(x=threshold, line=dict(dash="dot", color="black"),
                  annotation_text=f"chosen={threshold:.2f}", annotation_position="top")
    fig.update_layout(xaxis_title="Threshold", yaxis_title="Score", height=420)
    st.plotly_chart(fig, use_container_width=True)

    # Confusion matrix
    st.markdown("### Confusion Matrix")
    cm = confusion_matrix(y_te, preds)
    fig = px.imshow(
        cm, text_auto=True, color_continuous_scale="Blues",
        labels=dict(x="Predicted", y="Actual", color="Count"),
        x=["No Purchase", "Purchase"], y=["No Purchase", "Purchase"],
    )
    st.plotly_chart(fig, use_container_width=True)

    # Feature importance
    base = model
    if hasattr(base, "named_estimators_"):
        base = base.named_estimators_.get("xgb", next(iter(base.named_estimators_.values())))

    feats = None
    if hasattr(base, "feature_importances_"):
        feats = pd.DataFrame({
            "feature": feature_cols,
            "importance": base.feature_importances_,
        }).sort_values("importance", ascending=False).head(20)
    elif hasattr(base, "coef_"):
        coefs = np.abs(np.ravel(base.coef_))
        feats = pd.DataFrame({
            "feature": feature_cols,
            "importance": coefs[:len(feature_cols)],
        }).sort_values("importance", ascending=False).head(20)

    if feats is not None:
        st.markdown("### Top 20 features")
        fig = px.bar(feats, x="importance", y="feature", orientation="h",
                     color="importance", color_continuous_scale="Teal")
        fig.update_layout(yaxis=dict(autorange="reversed"), height=620, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------
# PAGE — LIVE PREDICTION
# ---------------------------------------------------------
elif page == "Live Prediction":
    st.title("Live Visitor Prediction")
    st.caption("Simulate a session and see predicted purchase probability.")

    if model is None:
        st.warning("No saved model found. Run `model.py` first.")
        st.stop()

    with st.form("predict_form"):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Engagement**")
            administrative              = st.number_input("Administrative pages", 0, 50, 0)
            administrative_duration     = st.number_input("Administrative duration (s)", 0.0, 5000.0, 0.0)
            informational               = st.number_input("Informational pages", 0, 50, 0)
            informational_duration      = st.number_input("Informational duration (s)", 0.0, 5000.0, 0.0)
            product_related             = st.number_input("Product-related pages", 0, 500, 10)
            product_related_duration    = st.number_input("Product-related duration (s)", 0.0, 60000.0, 500.0)
        with c2:
            st.markdown("**Rates & Values**")
            bounce_rates = st.slider("Bounce rate",  0.0, 0.2, 0.02, step=0.001)
            exit_rates   = st.slider("Exit rate",    0.0, 0.2, 0.04, step=0.001)
            page_values  = st.number_input("Page values", 0.0, 400.0, 0.0)
            special_day  = st.slider("Special-day proximity", 0.0, 1.0, 0.0, step=0.2)
        with c3:
            st.markdown("**Session context**")
            month         = st.selectbox("Month", ["Jan","Feb","Mar","Apr","May","June","Jul","Aug","Sep","Oct","Nov","Dec"])
            visitor_type  = st.selectbox("Visitor type", ["Returning_Visitor", "New_Visitor", "Other"])
            weekend       = st.checkbox("Weekend", value=False)
            operating_systems = st.number_input("Operating system", 1, 8, 2)
            browser       = st.number_input("Browser", 1, 13, 2)
            region        = st.number_input("Region", 1, 9, 1)
            traffic_type  = st.number_input("Traffic type", 1, 20, 2)

        submitted = st.form_submit_button("Predict", type="primary")

    if submitted:
        raw = pd.DataFrame([{
            "Administrative": administrative,
            "Administrative_Duration": administrative_duration,
            "Informational": informational,
            "Informational_Duration": informational_duration,
            "ProductRelated": product_related,
            "ProductRelated_Duration": product_related_duration,
            "BounceRates": bounce_rates,
            "ExitRates": exit_rates,
            "PageValues": page_values,
            "SpecialDay": special_day,
            "Month": month,
            "OperatingSystems": operating_systems,
            "Browser": browser,
            "Region": region,
            "TrafficType": traffic_type,
            "VisitorType": visitor_type,
            "Weekend": int(weekend),
        }])

        X_row, _ = engineer_features(raw, target_col="_none_")
        X_row = X_row.reindex(columns=feature_cols, fill_value=0.0)
        if X_row.isna().any().any():
            X_row = X_row.fillna(X_all.median(numeric_only=True)).fillna(0.0)

        try:
            proba = float(predict_proba_safe(model, X_row)[0])
        except Exception as e:
            st.error(f"Prediction failed: {e}")
            st.stop()

        decision = "Purchase likely" if proba >= threshold else "No purchase"

        col1, col2, col3 = st.columns(3)
        col1.metric("Probability", f"{proba:.2%}")
        col2.metric("Decision", decision)
        col3.metric("Threshold", f"{threshold:.2f}")

        gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=proba * 100,
            number={"suffix": "%"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": "#636EFA"},
                "steps": [
                    {"range": [0, threshold * 100], "color": "#FADBD8"},
                    {"range": [threshold * 100, 100], "color": "#D5F5E3"},
                ],
                "threshold": {
                    "line": {"color": "black", "width": 3},
                    "thickness": 0.85,
                    "value": threshold * 100,
                },
            },
            title={"text": "Purchase Probability"},
        ))
        gauge.update_layout(height=300)
        st.plotly_chart(gauge, use_container_width=True)

        with st.expander("Engineered feature snapshot"):
            st.dataframe(
                X_row.T.rename(columns={0: "value"}).round(3),
                use_container_width=True, height=420,
            )


# ---------------------------------------------------------
# PAGE — ASSOCIATION RULES
# ---------------------------------------------------------
elif page == "Association Rules":
    st.title("Association Rules — Clean FP-Growth")
    st.caption("Rules mined from session baskets; `Revenue` deliberately excluded to avoid leakage.")

    rules = load_rules()
    freq  = load_frequent_itemsets()

    if rules is None:
        st.info("`association_rules_clean.csv` not found. Run `model.py` section 8.")
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Rules", f"{len(rules):,}")
        col2.metric("Median lift", f"{rules['lift'].median():.2f}")
        col3.metric("Median confidence", f"{rules['confidence'].median():.2f}")

        lift_min = float(rules["lift"].min())
        lift_max = float(rules["lift"].max())
        conf_min = 0.0
        conf_max = 1.0

        c1, c2 = st.columns(2)
        with c1:
            min_lift = st.slider(
                "Minimum lift", lift_min, lift_max,
                float(rules["lift"].quantile(0.5)),
            )
        with c2:
            min_conf = st.slider(
                "Minimum confidence", conf_min, conf_max,
                float(rules["confidence"].median()),
            )

        filtered = (rules[(rules["lift"] >= min_lift) & (rules["confidence"] >= min_conf)]
                    .sort_values("lift", ascending=False))
        st.markdown(f"**Showing {len(filtered):,} of {len(rules):,} rules**")
        st.dataframe(
            filtered[["antecedents", "consequents", "support", "confidence", "lift"]],
            use_container_width=True, height=400,
        )

        if len(filtered):
            fig = px.scatter(
                filtered, x="support", y="confidence", color="lift",
                size=filtered["lift"].clip(lower=filtered["lift"].min()),
                hover_data=["antecedents", "consequents"],
                color_continuous_scale="Viridis",
                title="Support vs Confidence (color = lift)",
            )
            fig.update_layout(height=480)
            st.plotly_chart(fig, use_container_width=True)

    if freq is not None:
        with st.expander("Frequent itemsets"):
            st.dataframe(freq.head(200), use_container_width=True, height=400)


# ---------------------------------------------------------
# PAGE — ABOUT
# ---------------------------------------------------------
else:
    st.title("About this Dashboard")
    st.markdown(
        """
        **ShopNexa** — purchase-intent analytics for an e-commerce session dataset.

        ### Pipeline
        - **Data source** → `online_shoppers_intention_clean.csv`
        - **Engineered features** → page ratios, page-value logs, intent flag, seasonality, visitor flags.
        - **Models compared**:
          - Baseline XGBoost
          - Tuned XGBoost (RandomizedSearchCV)
          - Threshold-tuned XGBoost
          - Soft-Voting ensemble (XGB + RF + ExtraTrees)
          - Stacking ensemble (XGB + RF + ExtraTrees → Logistic)
        - **Best model** chosen by **F1**; the corresponding threshold is persisted to `best_threshold.pkl`.
        - **Association rules** mined with **FP-Growth** on binarized session baskets (target excluded).

        ### Files consumed
        - `models/*.pkl` — trained model + threshold
        - `models/tuning_comparison.csv`
        - `models/association_rules_clean.csv`, `models/frequent_itemsets_clean.csv`

        ### Notes
        - Thresholds matter for imbalanced data: small shifts trade precision for recall.
        - Metrics shown for the hold-out in `Model Performance` are a **sanity check** —
          because `model.py` selected the threshold on the test set, treat the tuned-XGB numbers
          as optimistic. A validation split (see review notes) will produce honest estimates.
        - Set the `SHOPNEXA_DIR` environment variable to override the default project path.
        """
    )