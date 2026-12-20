
"""
This detector learns the normal behaviour of benign files and
identifies files that deviate from those patterns.
It uses Gaussian Membership Functions to measure how closely
each file matches the learned benign behaviour.

STEP 1: LEARNING NORMAL BEHAVIOUR (FIT)
---------------------------------------
The detector learns two things from benign training data:

1. Median:
   - Represents the typical value of each feature.
   - We use median because it is less affected by extreme values
     compared to mean.

2. Scale:
   - Calculated using IQR (Q75 - Q25) / 1.349.
   - Measures the normal variation of each feature.
   - A minimum value is used to avoid division by zero.

WHY BOTH?
Median tells us what is normal, while scale tells us how much
a feature normally varies.

STEP 2: CALCULATING Z-SCORES
-----------------------------
Formula:
Z-score = (Feature Value - Median) / Scale

- Measures how far a feature value is from its normal median.
- Z-score close to 0 means the value is close to normal.
- Large positive or negative values indicate deviation.

STEP 3: GAUSSIAN MEMBERSHIP FUNCTION
------------------------------------
Formula:
Membership = exp(-0.5 * Z-score²)

- Converts each Z-score into a membership value between 0 and 1.
- Value close to 1 means the feature matches normal behaviour.
- Value close to 0 means the feature is very different.
- Each feature gets its own membership value.

NOTE: Membership represents similarity to normal behaviour,
not the probability of a file being benign or malware.

STEP 4: CALCULATING MEAN MEMBERSHIP
------------------------------------
- Takes the average of all feature membership values for each file.
- Combines all feature similarities into one overall value.
- Higher mean membership means greater similarity to benign data.

STEP 5: CALCULATING ANOMALY SCORE
----------------------------------
Formula:
Anomaly Score = 1 - Mean Membership

- Reverses the membership scale.
- Low score = More similar to benign behaviour.
- High score = More unusual and potentially suspicious.

STEP 6: THRESHOLD AND PREDICTION
---------------------------------
- Validation data is used to find the best classification threshold.
- Multiple thresholds are tested, and the one giving the highest
  F1 score is selected.
- Score < Threshold  -> Benign (0)
- Score >= Threshold -> Malware (1)

"""




import joblib
import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

class FuzzyLogicDetector:
    def __init__(self):
        self.medians_ = None
        self.scales_ = None
        self.threshold = None

    def fit(self, X_train):
        """Derive Gaussian membership parameters strictly from benign software."""
        # 1. Median: The center of normal benign behavior
        self.medians_ = np.median(X_train, axis=0)
        
        # 2. Scale (IQR / 1.349): Robust estimate of standard deviation
        q75, q25 = np.percentile(X_train, [75, 25], axis=0)
        iqr = q75 - q25
        # Prevent division by zero if a feature is constant
        self.scales_ = np.maximum(iqr / 1.349, 1e-4)

    def score_samples(self, X):
        """Calculate continuous anomaly index: 1.0 - mean(membership)."""
        # Calculate Gaussian membership for each feature: range [0.0, 1.0]
        z_scores = (X - self.medians_) / self.scales_
        memberships = np.exp(-0.5 * (z_scores ** 2))
        
        # Threat score = how far the file deviates from full membership (1.0)
        mean_membership = np.mean(memberships, axis=1)
        anomaly_scores = 1.0 - mean_membership
        return anomaly_scores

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
        print(f"✓ Fuzzy Logic optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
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

    def save(self, filepath="saved_models/fuzzy_logic.joblib"):
        """Save model checkpoint into saved_models folder."""
        data = {
            "medians": self.medians_,
            "scales": self.scales_,
            "threshold": self.threshold
        }
        joblib.dump(data, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/fuzzy_logic.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls()
        detector.medians_ = data["medians"]
        detector.scales_ = data["scales"]
        detector.threshold = data["threshold"]
        return detector