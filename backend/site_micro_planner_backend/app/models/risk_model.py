"""
Construction Task Delay Risk Model — Production Training Pipeline
=================================================================
Trains a Gradient Boosting classifier on the synthetic construction dataset
to predict task delay probability.

Features (9 numeric + 1 categorical):
    Task_Duration_Days, Labor_Required, Equipment_Units, Material_Cost_USD,
    Start_Constraint (numeric), Risk_Level (Low/Medium/High),
    Resource_Constraint_Score, Site_Constraint_Score, Dependency_Count

Target: Delayed  (0 = on-time, 1 = delayed)

The model is wrapped in a sklearn Pipeline (preprocessor + classifier)
and saved as a single .pkl file for inference.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, roc_auc_score, classification_report
)
import joblib
import os
import warnings
warnings.filterwarnings("ignore")

# ── Feature definitions ────────────────────────────────────────────────
NUMERIC_FEATURES = [
    "Task_Duration_Days",
    "Labor_Required",
    "Equipment_Units",
    "Material_Cost_USD",
    "Start_Constraint",       # numeric (days from project start)
    "Resource_Constraint_Score",
    "Site_Constraint_Score",
    "Dependency_Count",
]

CATEGORICAL_FEATURES = [
    "Risk_Level",             # Low / Medium / High
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

TARGET = "Delayed"


def load_and_prepare_data(csv_path: str):
    """
    Load CSV and prepare features + target.

    If the CSV has a 'Delayed' column (synthetic data), use it directly.
    Otherwise, derive delayed_flag from heuristic rules (legacy support).
    """
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=ALL_FEATURES)

    # Target column
    if TARGET in df.columns:
        y = df[TARGET].astype(int)
    elif "delayed_flag" in df.columns:
        y = df["delayed_flag"].astype(int)
    else:
        # Legacy fallback: derive from rules
        y = np.where(
            (df["Task_Duration_Days"] > 30) | (df["Risk_Level"] == "High"),
            1, 0
        )
        y = pd.Series(y, index=df.index)

    # Ensure Start_Constraint is numeric (not categorical)
    df["Start_Constraint"] = pd.to_numeric(df["Start_Constraint"], errors="coerce").fillna(0).astype(int)

    X = df[ALL_FEATURES].copy()
    return X, y


def build_pipeline(model_type: str = "gradient_boosting") -> Pipeline:
    """
    Build a sklearn Pipeline with preprocessing and classifier.

    Args:
        model_type: 'gradient_boosting' (production) or 'logistic' (lightweight)
    """
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )

    if model_type == "gradient_boosting":
        classifier = GradientBoostingClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.1,
            min_samples_split=10,
            min_samples_leaf=5,
            subsample=0.8,
            random_state=42,
        )
    else:
        classifier = LogisticRegression(
            C=1.0,
            max_iter=1000,
            random_state=42,
        )

    return Pipeline([
        ("preprocessor", preprocessor),
        ("classifier", classifier),
    ])


def evaluate_model(pipeline, X_test, y_test, label: str = "Model"):
    """Print comprehensive evaluation metrics."""
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)[:, 1]

    print(f"\n{'─' * 50}")
    print(f"  {label} — Evaluation on Test Set")
    print(f"{'─' * 50}")
    print(f"  Accuracy:  {accuracy_score(y_test, y_pred):.4f}")
    print(f"  Precision: {precision_score(y_test, y_pred):.4f}")
    print(f"  Recall:    {recall_score(y_test, y_pred):.4f}")
    print(f"  F1 Score:  {f1_score(y_test, y_pred):.4f}")
    print(f"  ROC AUC:   {roc_auc_score(y_test, y_proba):.4f}")
    print(f"\n  Confusion Matrix:")
    cm = confusion_matrix(y_test, y_pred)
    print(f"    TN={cm[0,0]:4d}  FP={cm[0,1]:4d}")
    print(f"    FN={cm[1,0]:4d}  TP={cm[1,1]:4d}")
    print(f"\n{classification_report(y_test, y_pred, target_names=['On-Time', 'Delayed'])}")

    return roc_auc_score(y_test, y_proba)


def train_model(csv_path: str, model_path: str):
    """
    Full training pipeline:
    1. Load data
    2. Train-test split (80/20 stratified)
    3. 5-fold cross-validation
    4. Train both GradientBoosting & LogisticRegression
    5. Pick best model by ROC AUC
    6. Save to disk
    """
    print("=" * 50)
    print("  CONSTRUCTION DELAY RISK MODEL — TRAINING")
    print("=" * 50)

    X, y = load_and_prepare_data(csv_path)
    print(f"\n  Dataset: {len(X)} samples")
    print(f"  Features: {len(ALL_FEATURES)} ({len(NUMERIC_FEATURES)} numeric + {len(CATEGORICAL_FEATURES)} categorical)")
    print(f"  Delay rate: {y.mean():.1%} ({y.sum()}/{len(y)})")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"  Train: {len(X_train)} | Test: {len(X_test)}")

    best_auc = 0
    best_pipeline = None
    best_name = ""

    for name, model_type in [("GradientBoosting", "gradient_boosting"), ("LogisticRegression", "logistic")]:
        pipeline = build_pipeline(model_type)

        # Cross-validation
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        cv_scores = cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="roc_auc")
        print(f"\n  {name} — 5-Fold CV ROC AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")

        # Fit on full training set
        pipeline.fit(X_train, y_train)

        auc = evaluate_model(pipeline, X_test, y_test, label=name)

        if auc > best_auc:
            best_auc = auc
            best_pipeline = pipeline
            best_name = name

    print(f"\n{'=' * 50}")
    print(f"  BEST MODEL: {best_name} (ROC AUC = {best_auc:.4f})")
    print(f"{'=' * 50}")

    # Save best model
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump(best_pipeline, model_path)
    print(f"\n  Model saved to: {model_path}")

    return best_pipeline


def predict_task_risk(input_dict: dict) -> dict:
    """
    Predict delay risk for a single task.

    Args:
        input_dict: Dict with feature values. Missing features use defaults.

    Returns:
        {"delay_risk": float, "risk_label": str}
    """
    _base = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(_base, "models", "risk_model.pkl")
    pipeline = joblib.load(model_path)

    # Default values for all features
    defaults = {
        "Task_Duration_Days": 5,
        "Labor_Required": 3,
        "Equipment_Units": 0,
        "Material_Cost_USD": 5000.0,
        "Start_Constraint": 0,
        "Risk_Level": "Low",
        "Resource_Constraint_Score": 0.2,
        "Site_Constraint_Score": 0.2,
        "Dependency_Count": 0,
    }

    # Merge input with defaults
    for key in input_dict:
        if key in defaults:
            defaults[key] = input_dict[key]

    input_df = pd.DataFrame([defaults])
    proba = float(pipeline.predict_proba(input_df)[:, 1][0])

    if proba < 0.33:
        risk_label = "Low"
    elif proba < 0.66:
        risk_label = "Medium"
    else:
        risk_label = "High"

    return {"delay_risk": round(proba, 4), "risk_label": risk_label}


if __name__ == "__main__":
    _base = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(_base, "..", "data", "construction_dataset.csv")
    csv_path = os.path.normpath(csv_path)
    model_path = os.path.join(_base, "models", "risk_model.pkl")

    # Train
    pipeline = train_model(csv_path, model_path)

    # Example predictions
    print("\n" + "=" * 50)
    print("  EXAMPLE PREDICTIONS")
    print("=" * 50)

    examples = [
        {"Task_Duration_Days": 3, "Labor_Required": 2, "Equipment_Units": 0,
         "Material_Cost_USD": 2000, "Risk_Level": "Low", "Resource_Constraint_Score": 0.1,
         "Site_Constraint_Score": 0.1, "Dependency_Count": 0},
        {"Task_Duration_Days": 25, "Labor_Required": 12, "Equipment_Units": 4,
         "Material_Cost_USD": 80000, "Risk_Level": "Medium", "Resource_Constraint_Score": 0.4,
         "Site_Constraint_Score": 0.5, "Dependency_Count": 3},
        {"Task_Duration_Days": 60, "Labor_Required": 25, "Equipment_Units": 8,
         "Material_Cost_USD": 250000, "Risk_Level": "High", "Resource_Constraint_Score": 0.7,
         "Site_Constraint_Score": 0.6, "Dependency_Count": 6},
    ]

    for i, ex in enumerate(examples):
        result = predict_task_risk(ex)
        print(f"\n  Task {i+1}: Duration={ex['Task_Duration_Days']}d, "
              f"Labor={ex['Labor_Required']}, Risk={ex['Risk_Level']}")
        print(f"    → Delay probability: {result['delay_risk']:.1%}  ({result['risk_label']})")
