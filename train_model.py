"""
DiaCare - Diabetes Prediction Model Training Script
Trains a Logistic Regression model on the Pima Indians Diabetes Dataset
and saves it using pickle for use in the Flask application.
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import pickle
import os

def train_and_save_model():
    print("=" * 60)
    print("  DiaCare - Model Training Pipeline")
    print("=" * 60)

    # ── 1. Load dataset ─────────────────────────────────────────
    data_path = os.path.join(os.path.dirname(__file__), "diabetes.csv")
    df = pd.read_csv(data_path)
    print(f"\n[1] Dataset loaded: {df.shape[0]} rows, {df.shape[1]} columns")

    # ── 2. Replace biologically impossible zeros with column median ──
    cols_with_zeros = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
    for col in cols_with_zeros:
        median_val = df[col].replace(0, np.nan).median()
        df[col] = df[col].replace(0, median_val)
    print("[2] Zero-value imputation complete")

    # ── 3. Feature / target split ───────────────────────────────
    feature_cols = [
        "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
        "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"
    ]
    X = df[feature_cols]
    y = df["Outcome"]
    print(f"[3] Features: {feature_cols}")

    # ── 4. Train / test split ────────────────────────────────────
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    print(f"[4] Split: {len(X_train)} train / {len(X_test)} test samples")

    # ── 5. Feature scaling ───────────────────────────────────────
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled  = scaler.transform(X_test)
    print("[5] Features scaled (StandardScaler)")

    # ── 6. Train Logistic Regression ─────────────────────────────
    model = LogisticRegression(
        max_iter=1000,
        random_state=42,
        C=0.8,
        solver="lbfgs"
    )
    model.fit(X_train_scaled, y_train)
    print("[6] Logistic Regression trained")

    # ── 7. Evaluate ──────────────────────────────────────────────
    y_pred = model.predict(X_test_scaled)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\n[7] Model Evaluation")
    print(f"    Accuracy : {accuracy * 100:.2f}%")
    print("\n    Classification Report:")
    print(classification_report(y_test, y_pred, target_names=["Non-Diabetic", "Diabetic"]))
    print("    Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred))

    # ── 8. Save model + scaler ───────────────────────────────────
    model_dir = os.path.join(os.path.dirname(__file__), "model")
    os.makedirs(model_dir, exist_ok=True)

    model_path  = os.path.join(model_dir, "diabetes_model.pkl")
    scaler_path = os.path.join(model_dir, "scaler.pkl")
    meta_path   = os.path.join(model_dir, "model_meta.pkl")

    with open(model_path, "wb")  as f: pickle.dump(model,  f)
    with open(scaler_path, "wb") as f: pickle.dump(scaler, f)

    meta = {
        "accuracy"      : round(accuracy * 100, 2),
        "feature_cols"  : feature_cols,
        "train_samples" : len(X_train),
        "test_samples"  : len(X_test),
        "model_type"    : "Logistic Regression",
    }
    with open(meta_path, "wb") as f: pickle.dump(meta, f)

    print(f"\n[8] Files saved:")
    print(f"    {model_path}")
    print(f"    {scaler_path}")
    print(f"    {meta_path}")
    print("\n" + "=" * 60)
    print("  Training complete! Ready to serve predictions.")
    print("=" * 60)
    return accuracy

if __name__ == "__main__":
    train_and_save_model()
