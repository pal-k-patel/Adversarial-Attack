import joblib   # to save the train model
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix


# estimator- used 100 decision tree for model.
#self.threshold set none as we don't know cutoff yet.
class IsolationForestDetector:
    def __init__(self, n_estimators=100, random_state=42):
        self.model = IsolationForest(n_estimators=n_estimators, random_state=random_state, n_jobs=-1)
        self.threshold = None


#train on benign samples only.
    def fit(self, X_train):
        """Train ONLY on benign software."""
        self.model.fit(X_train)

#Isolation Forest gives lower scores to anomalies and higher scores to normal files.
#We use - to reverse the scores so that higher scores mean more anomalous (potential malware) and lower scores mean normal (benign).
    def score_samples(self, X):
        """Higher score = higher probability of malware."""
        return -self.model.decision_function(X)

    def calibrate_threshold(self, X_val, y_val):
        """Find the optimal cutoff threshold using F1 score on validation data."""
        scores = self.score_samples(X_val)
        
        # Test 100 candidate thresholds from 1st to 99th percentile
        candidates = np.percentile(scores, np.linspace(1, 99, 100))
        best_f1 = -1
        best_th = 0.0

        for th in candidates:
            preds = (scores >= th).astype(int)   #If a score is ≥th, it calls it 1 (Malware), otherwise 0 (Benign).
            #f1_score(...): Tests how well this cutoff balanced catching malware vs avoiding false alarms.
            score = f1_score(y_val, preds, zero_division=0)
            if score > best_f1:
                best_f1 = score
                best_th = th

        self.threshold = best_th
        print(f"✓ Calibrated optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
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


#accuracy: "Overall, out of all files, how many did the AI guess correctly?"
#precision: "Of all the files the AI guessed as malware, how many were actually malware?"
#recall: "Of all the actual malware files, how many did the AI correctly identify
#f1_score: "A balance between precision and recall, useful when you want to consider both false positives and false negatives."
#F1​=2×([Precision×Recall]/[Precision+Recall​])
#auc_roc: "A measure of how well the model distinguishes between malware and benign files across all possible thresholds."
#confusion_matrix: "A table showing the counts of true positives, false positives, true negatives, and false negatives."
        metrics = {
            "Accuracy": accuracy_score(y_test, preds),
            "Precision": precision_score(y_test, preds, zero_division=0),
            "Recall": recall_score(y_test, preds, zero_division=0),
            "F1_Score": f1_score(y_test, preds, zero_division=0),
            "AUC_ROC": roc_auc_score(y_test, scores),
            "Confusion_Matrix": cm
        }
        return metrics

    def save(self, filepath="saved_models/isolation_forest.joblib"):
        """Save model checkpoint into saved_models folder."""
        joblib.dump({"model": self.model, "threshold": self.threshold}, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/isolation_forest.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls()
        detector.model = data["model"]
        detector.threshold = data["threshold"]
        return detector