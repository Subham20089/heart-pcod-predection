import os
import pickle
import requests
import numpy as np
from flask import Blueprint, jsonify, render_template, request, send_from_directory

# ---------------- CONFIG ----------------
BASE_FIREBASE = "https://ecg860-default-rtdb.firebaseio.com"
API_KEY = "AIzaSyBwoR08PsmXY2a1BEnfQ9nYtQdIxdg9MQg"

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")

heart_blueprint = Blueprint(
    "heart_app",
    __name__,
    template_folder="templates",
    static_folder="static"
)

# ---------------- SAFE MODEL LOADING ----------------
def try_load(path):
    if not os.path.exists(path):
        return None
    try:
        import joblib
        return joblib.load(path)
    except:
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except:
            return None

LABEL_ENCODER_CANDIDATES = [
    os.path.join(MODEL_DIR, "label_encoder.pkl"),
    os.path.join(MODEL_DIR, "label_encoder (1).pkl"),
]
SCALER_CANDIDATES = [
    os.path.join(MODEL_DIR, "scaler.pkl"),
    os.path.join(MODEL_DIR, "scaler (2).pkl"),
]
MODEL_CANDIDATES = [
    os.path.join(MODEL_DIR, "stacking_ensemble_model.pkl"),
    os.path.join(MODEL_DIR, "stacking_model.pkl"),
    os.path.join(MODEL_DIR, "model.pkl"),
]

label_encoder = next((try_load(x) for x in LABEL_ENCODER_CANDIDATES if os.path.exists(x)), None)
scaler = next((try_load(x) for x in SCALER_CANDIDATES if os.path.exists(x)), None)
model = next((try_load(x) for x in MODEL_CANDIDATES if os.path.exists(x)), None)

# ---------------- FIREBASE HELPERS ----------------
def firebase_get(path):
    url = f"{BASE_FIREBASE}{path}?auth={API_KEY}"
    try:
        r = requests.get(url, timeout=10)
        return r.json()
    except:
        return None

def fetch_latest_from_dataset():
    latest = firebase_get("/dataset/latest.json")
    if latest and isinstance(latest, dict):
        return latest

    root = firebase_get("/dataset.json")
    if not root or not isinstance(root, dict):
        return None

    # fallback: last numeric key
    keys = [k for k in root.keys() if k.isdigit()]
    if not keys:
        return None

    return root[sorted(keys, key=int)[-1]]

def fetch_dataset_records():
    root = firebase_get("/dataset.json")
    if not root:
        return []

    return [
        v for k, v in root.items()
        if isinstance(v, dict)
    ]

def try_float(v):
    try:
        return float(v)
    except:
        return None

# ---------------- ROUTES ----------------
@heart_blueprint.route("/")
def home_page():
    return render_template("heart.html")

@heart_blueprint.route("/api/latest", methods=["GET"])
def api_latest():
    latest = fetch_latest_from_dataset()
    if not latest:
        return jsonify({"ok": False, "latest": {}})

    cleaned = {
        k: try_float(v) if try_float(v) is not None else v
        for k, v in latest.items()
        if not k.startswith("_")
    }

    return jsonify({"ok": True, "latest": cleaned})

@heart_blueprint.route("/api/predict", methods=["POST"])
def api_predict():
    latest = fetch_latest_from_dataset()
    if not latest:
        return jsonify({"ok": False, "error": "No data"}), 400

    # --- FORCE ORDER feature_01 to feature_18 ---
    ordered = []
    for i in range(1, 19):
        k = f"feature_{i:02d}"
        if k not in latest:
            return jsonify({"ok": False, "error": f"Missing {k}"}), 400

        val = try_float(latest[k])
        ordered.append(val if val is not None else 0.0)

    X = np.array(ordered).reshape(1, -1)

    if scaler:
        try:
            X = scaler.transform(X)
        except:
            pass

    if not model:
        return jsonify({"ok": False, "error": "Model missing"}), 500

    pred = model.predict(X)[0]
    label = pred

    if label_encoder:
        try:
            label = label_encoder.inverse_transform([pred])[0]
        except:
            pass

    return jsonify({
        "ok": True,
        "prediction_raw": str(pred),
        "prediction_label": str(label)
    })

@heart_blueprint.route("/api/stats_all", methods=["GET"])
def api_stats_all():
    latest = fetch_latest_from_dataset()
    if not latest:
        return jsonify({"ok": False}), 400

    labels = []
    values = []

    for i in range(1, 19):
        key = f"feature_{i:02d}"
        labels.append(key)
        values.append(try_float(latest.get(key)) or 0)

    return jsonify({"ok": True, "labels": labels, "values": values})

@heart_blueprint.route("/api/stats", methods=["GET"])
def api_stats():
    feature = request.args.get("feature")
    if not feature:
        return jsonify({"ok": False, "error": "feature required"})

    recs = fetch_dataset_records()
    vals = [try_float(r.get(feature)) for r in recs if try_float(r.get(feature)) is not None]

    points = [{"i": i + 1, "v": vals[i]} for i in range(len(vals))]

    return jsonify({"ok": True, "points": points})

@heart_blueprint.route("/uploads/<path:filename>")
def uploads(filename):
    return send_from_directory("/mnt/data", filename)
