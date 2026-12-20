"""
DEEP SVDD CONCEPT SUMMARY:
1. Core Idea: A neural network pulls all benign software into a tight safe sphere centered at point 'c'.
2. Training: Trained ONLY on benign files to squeeze normal behavior as close to 'c' as possible.
3. phi_x (φ(x)): The 8-number coordinate of file 'x' produced by the neural network.
4. Threat Score: Distance from phi_x to center 'c' (||phi_x - c||^2).
   - Small distance = Inside the safe sphere -> Benign (0).
   - Large distance = Outside in the empty void -> Malware (1).
5. Threshold: The calibrated radius of the sphere that gives the best F1-score.
"""


import joblib
import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

class DeepSVDDDetector:
    def __init__(self, rep_dim=8, hidden_dim=32, max_iter=30, random_state=42):
        self.rep_dim = rep_dim
        self.hidden_dim = hidden_dim
        self.max_iter = max_iter
        self.random_state = random_state
        # Fixed hypersphere center point c
        self.c = np.full(self.rep_dim, 0.1)
        self.model = MLPRegressor(
            hidden_layer_sizes=(self.hidden_dim, self.rep_dim),
            activation="relu",
            solver="adam",
            max_iter=self.max_iter,
            random_state=self.random_state,
            early_stopping=True,
            n_iter_no_change=5
        )
        self.threshold = None

    def fit(self, X_train):
        """Train neural network to pull all benign representations toward center c."""
        # Target is the fixed center vector c repeated for all training samples
        Y_target = np.tile(self.c, (len(X_train), 1))
        self.model.fit(X_train, Y_target)

    def score_samples(self, X):
        """Calculate squared Euclidean distance from network output to center c."""
        phi_x = self.model.predict(X)
        # Distance squared: ||phi(x) - c||^2
        distances = np.sum((phi_x - self.c) ** 2, axis=1)
        return distances

    def calibrate_threshold(self, X_val, y_val):
        """Find optimal cutoff threshold using F1 score on validation data."""
        scores = self.score_samples(X_val)
        candidates = np.percentile(scores, np.linspace(1, 99, 100))
        best_f1 = -1
        best_th = 0.0

        for th in candidates:
            preds = (scores >= th).astype(int)
            score = f1_score(y_val, preds, zero_division=0)
            if score > best_f1:
                best_f1 = score
                best_th = th

        self.threshold = best_th
        print(f"✓ Deep SVDD optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
        return self.threshold

    def predict(self, X):
        """Predict: 0 for Benign, 1 for Malware."""
        if self.threshold is None:
            raise ValueError("Threshold not set! Run calibrate_threshold() first.")
        scores = self.score_samples(X)
        return (scores >= self.threshold).astype(int)

    def evaluate(self, X_test, y_test):
        """Calculate Accuracy, Precision, Recall, F1, and AUC-ROC."""
        scores = self.score_samples(X_test)
        preds = self.predict(X_test)
        cm = confusion_matrix(y_test, preds)

        metrics = {
            "Accuracy": accuracy_score(y_test, preds),
            "Precision": precision_score(y_test, preds, zero_division=0),
            "Recall": recall_score(y_test, preds, zero_division=0),
            "F1_Score": f1_score(y_test, preds, zero_division=0),
            "AUC_ROC": roc_auc_score(y_test, scores),
            "Confusion_Matrix": cm
        }
        return metrics

    def save(self, filepath="saved_models/deep_svdd.joblib"):
        """Save model checkpoint into saved_models folder."""
        data = {
            "model": self.model,
            "center": self.c,
            "threshold": self.threshold
        }
        joblib.dump(data, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/deep_svdd.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls(rep_dim=len(data["center"]))
        detector.model = data["model"]
        detector.c = data["center"]
        detector.threshold = data["threshold"]
        return detector