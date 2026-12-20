"""
Attacks like FGSM, PGD, and Carlini & Wagner (C&W) need Calculus 
(Gradients:∇𝑥) to know which direction to push features to disguise malware.
But Isolation Forest (decision trees) and LOF (nearest neighbors) have no gradients.
The Solution:
We train a 2-layer neural network (the Surrogate Detector) on our training data.
Because it is a neural network, we can easily calculate its gradient ∇𝑥

 using simple calculus:
∇xScore= Gradient telling us how to nudge features to fool the model
"""


import numpy as np
from sklearn.neural_network import MLPClassifier

class SurrogateDetector:

    def __init__(self):
        self.model = MLPClassifier(
            hidden_layer_sizes=(32, 16),
            activation="relu",
            max_iter=40,
            random_state=42
        )

    # Train the surrogate model
    def fit(self, X_train, y_train):
        self.model.fit(X_train, y_train)
        print("Surrogate model trained!")

    # Get probability of malware
    def predict_proba(self, X):
        return self.model.predict_proba(X)[:, 1]

    # Calculate gradient for every feature
    def compute_gradient(self, X, eps=0.0001):

        gradient = np.zeros_like(X)

        for j in range(X.shape[1]):

            X1 = X.copy()
            X2 = X.copy()

            # Increase and decrease one feature
            X1[:, j] += eps
            X2[:, j] -= eps

            # Get malware probabilities
            score1 = self.predict_proba(X1)
            score2 = self.predict_proba(X2)

            # Calculate gradient
            gradient[:, j] = (score1 - score2) / (2 * eps)

        return gradient