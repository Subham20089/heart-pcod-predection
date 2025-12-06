from flask import Blueprint, request, render_template
import joblib
import pandas as pd
import numpy as np
import os

# ---------------- PATH SETUP ----------------
BASE_DIR = os.path.dirname(__file__)
MODEL_DIR = os.path.join(BASE_DIR, "model")

# ---------------- LOAD MODELS ----------------
rf = joblib.load(os.path.join(MODEL_DIR, "random_forest_model (1).pkl"))
lr = joblib.load(os.path.join(MODEL_DIR, "logistic_regression_model (1).pkl"))
scaler = joblib.load(os.path.join(MODEL_DIR, "scaler (1).pkl"))

# Load selected features list
selected_features = (
    pd.read_csv(os.path.join(MODEL_DIR, "selected_features.csv"))
    .iloc[:, 0]
    .tolist()
)

# ---------------- HELPERS ----------------
def safe_float(val):
    """Convert numeric value safely."""
    try:
        return float(val)
    except:
        return 0.0


def yn_to_num(val):
    """Convert Y/N → 1/0."""
    if not val:
        return 0
    v = str(val).strip().upper()
    if v == "Y":
        return 1
    return 0


def convert_value(feature_name, raw_value):
    """
    Decide how to process each feature.
    """
    # Y/N FEATURES
    if "Y/N" in feature_name or "(Y/N)" in feature_name:
        return yn_to_num(raw_value)

    # Cycle (R/I) is categorical (R=0, I=1)
    if feature_name == "Cycle(R/I)":
        return 1 if str(raw_value).strip().upper() == "I" else 0

    # Everything else = numeric
    return safe_float(raw_value)


# ---------------- BLUEPRINT ----------------
pcod_blueprint = Blueprint(
    "pcod",
    __name__,
    url_prefix="/pcod",
    template_folder="templates",
    static_folder="static"
)


# ---------------- ROUTES ----------------
@pcod_blueprint.route("/")
def home():
    return render_template("pcod.html")


@pcod_blueprint.route("/predict", methods=["POST"])
def predict():
    try:
        input_values = []

        for feature in selected_features:

            # raw input from HTML
            raw_value = request.form.get(feature)

            # handle it properly
            cleaned = convert_value(feature, raw_value)

            input_values.append(cleaned)

        # Create dataframe
        df = pd.DataFrame([input_values], columns=selected_features)

        # ---------------- Predict ----------------
        rf_pred = rf.predict(df)[0]
        rf_prob = rf.predict_proba(df)[0][1]

        scaled = scaler.transform(df)
        lr_pred = lr.predict(scaled)[0]
        lr_prob = lr.predict_proba(scaled)[0][1]

        # ---------------- Output Text ----------------
        result = []

        if rf_pred == 1:
            result.append(f"Random Forest: PCOS Detected ({rf_prob * 100:.2f}%)")
        else:
            result.append("Random Forest: No PCOS Detected")

        if lr_pred == 1:
            result.append(f"Logistic Regression: PCOS Detected ({lr_prob * 100:.2f}%)")
        else:
            result.append("Logistic Regression: No PCOS Detected")

        return render_template("pcod.html", prediction_text=" | ".join(result))

    except Exception as e:
        return render_template("pcod.html", prediction_text=f"Error: {str(e)}")
