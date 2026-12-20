import joblib
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

class HBOSDetector:
    def __init__(self, n_bins=20, alpha=0.1):
        # n_bins=20: Number of histogram buckets per feature.
        self.n_bins = n_bins
        # alpha=0.1: Regularization to avoid division by zero if a feature lands in an empty bucket.
        self.alpha = alpha
        self.bin_edges_ = []
        self.hist_densities_ = []
        self.threshold = None

    def fit(self, X_train):
        """Build univariate histograms for each feature from benign software."""
        self.bin_edges_ = []
        self.hist_densities_ = []
        n_samples, n_features = X_train.shape

        for d in range(n_features):
            # 1. Build histogram for feature d
            hist, edges = np.histogram(X_train[:, d], bins=self.n_bins, density=False)
            
            # 2. Convert raw counts to probability densities with smoothing
            densities = (hist + self.alpha) / (n_samples + self.alpha * self.n_bins)
            # Normalize so maximum density is 1.0
            densities = densities / np.max(densities)

            self.bin_edges_.append(edges)
            self.hist_densities_.append(densities)

    def score_samples(self, X):
        """Calculate negative log-probabilities. Higher score = higher malware threat."""
        n_samples, n_features = X.shape
        scores = np.zeros(n_samples)

        for d in range(n_features):
            edges = self.bin_edges_[d]
            densities = self.hist_densities_[d]

            # Find which histogram bucket each sample falls into
            bin_idx = np.digitize(X[:, d], edges) - 1
            # Clip index within valid bucket range [0, n_bins - 1]
            bin_idx = np.clip(bin_idx, 0, self.n_bins - 1)

            # Look up probability of that bucket
            prob = densities[bin_idx]
            
            # Add -log(probability). Rare buckets give huge penalty!
            scores += -np.log(prob + 1e-7)

        return scores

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
        print(f"✓ HBOS optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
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

    def save(self, filepath="saved_models/hbos.joblib"):
        """Save model checkpoint into saved_models folder."""
        data = {
            "bin_edges": self.bin_edges_,
            "hist_densities": self.hist_densities_,
            "threshold": self.threshold,
            "n_bins": self.n_bins
        }
        joblib.dump(data, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/hbos.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls(n_bins=data["n_bins"])
        detector.bin_edges_ = data["bin_edges"]
        detector.hist_densities_ = data["hist_densities"]
        detector.threshold = data["threshold"]
        return detector