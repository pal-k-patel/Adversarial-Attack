import joblib
import numpy as np
from sklearn.neighbors import LocalOutlierFactor
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix


#1Concept: LOF detects malware by comparing a file's data patterns with those of its nearby files.
#Score Meaning: A score close to 1.0 indicates normal data, while a higher score indicates an unusual file that may be malware.
#n_neighbors=20: Considers the 20 closest files to calculate the local density of a particular file.
#novelty=True: Allows LOF to detect anomalies in new, unseen test files instead of only checking training data.

class LOFDetector:
    def __init__(self, n_neighbors=20, max_train_samples=10000, random_state=42):
        self.n_neighbors = n_neighbors
        self.max_train_samples = max_train_samples
        self.random_state = random_state
        # CRITICAL: novelty=True allows the model to predict on NEW, unseen test files!
        self.model = LocalOutlierFactor(n_neighbors=self.n_neighbors, novelty=True, n_jobs=-1)
        self.threshold = None

    def fit(self, X_train):
        """Train strictly on benign software. Subsample for fast k-NN search."""
        if len(X_train) > self.max_train_samples:
            np.random.seed(self.random_state)
            indices = np.random.choice(len(X_train), size=self.max_train_samples, replace=False)
            X_fit = X_train[indices]
        else:
            X_fit = X_train

        self.model.fit(X_fit)

    def score_samples(self, X):
        """Higher score = higher probability of malware."""
        return -self.model.score_samples(X)

    def calibrate_threshold(self, X_val, y_val):
        """Find the optimal cutoff threshold using F1 score on validation data."""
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
        print(f"✓ LOF optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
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

    def save(self, filepath="saved_models/lof.joblib"):
        """Save model checkpoint into saved_models folder."""
        joblib.dump({"model": self.model, "threshold": self.threshold}, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/lof.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls()
        detector.model = data["model"]
        detector.threshold = data["threshold"]
        return detector