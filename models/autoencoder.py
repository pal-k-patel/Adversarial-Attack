
"""
AUTOENCODER DETECTOR :-
Learns to reconstruct benign file features and identifies
unusual files using reconstruction error (MSE).

STEP 1: ARCHITECTURE
--------------------
Architecture: 15 -> 32 -> 8 -> 32 -> 15

- 15: Input features.
- 32: Encoder learns feature patterns.
- 8: Bottleneck compresses information.
- 32: Decoder expands compressed information.
- 15: Reconstructed output features.

STEP 2: TRAINING (FIT)
----------------------
self.model.fit(X_train, X_train)

- Input and target are the same benign training data.
- Model learns to reconstruct its own input.
- Training adjusts weights to minimize reconstruction error.

STEP 3: RECONSTRUCTION ERROR (MSE)
----------------------------------
- Reconstruct new file features using the trained model.
- Compare original and reconstructed values.
- Calculate mean squared error across features.

Formula:
MSE = Mean((Original - Reconstructed)^2)

- Low MSE = Similar to learned benign patterns.
- High MSE = Unusual and potentially suspicious.


"""




import joblib
import numpy as np
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

class AutoencoderDetector:
    def __init__(self, hidden_layer_sizes=(32, 8, 32), max_iter=30, random_state=42):
        # 1. Architecture: 15 (Input) -> 32 -> 8 (Bottleneck) -> 32 -> 15 (Reconstruction)
        self.hidden_layer_sizes = hidden_layer_sizes
        self.max_iter = max_iter
        self.random_state = random_state
        self.model = MLPRegressor(
            hidden_layer_sizes=self.hidden_layer_sizes,
            activation="relu",   #MAX(0,X)
            solver="adam",
            max_iter=self.max_iter,
            random_state=self.random_state,
            early_stopping=True,
            n_iter_no_change=5
        )
        self.threshold = None

    def fit(self, X_train):
        """Train neural network to reconstruct benign software from itself."""
        # Unsupervised Autoencoder: Input is X_train, Target is ALSO X_train!
        self.model.fit(X_train, X_train)

    def score_samples(self, X):
        """Calculate Sample-wise Mean Squared Reconstruction Error (MSE)."""
        X_recon = self.model.predict(X)
        # Sample-wise MSE: Higher error = Malicious / Strange
        reconstruction_error = np.mean((X - X_recon) ** 2, axis=1)
        return reconstruction_error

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
        print(f"✓ Autoencoder optimal threshold: {self.threshold:.4f} (Validation F1: {best_f1:.4f})")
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

    def save(self, filepath="saved_models/autoencoder.joblib"):
        """Save model checkpoint into saved_models folder."""
        data = {
            "model": self.model,
            "threshold": self.threshold
        }
        joblib.dump(data, filepath)
        print(f"✓ Model checkpoint saved to: {filepath}")

    @classmethod
    def load(cls, filepath="saved_models/autoencoder.joblib"):
        """Load saved model from saved_models folder."""
        data = joblib.load(filepath)
        detector = cls()
        detector.model = data["model"]
        detector.threshold = data["threshold"]
        return detector