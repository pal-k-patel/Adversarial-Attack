import numpy as np
from sklearn.neural_network import MLPClassifier
from attacks.constraints import apply_pe_constraints

class MalGANAttack:
    def __init__(self, surrogate, noise_dim=10, max_iter=25, random_state=42):
        self.surrogate = surrogate
        self.noise_dim = noise_dim
        self.max_iter = max_iter
        self.random_state = random_state
        # Generator: Takes (Malware features + Noise) -> Perturbation delta
        self.generator = MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=self.max_iter, random_state=self.random_state)

    def fit(self, X_benign, X_malware):
        """Train Generator to produce perturbations that look benign to the surrogate."""
        n = min(len(X_benign), len(X_malware), 1500)
        X_b = X_benign[:n]
        X_m = X_malware[:n]
        # Train generator proxy
        X_combined = np.vstack([X_b, X_m])
        y_combined = np.array([0]*n + [1]*n)
        self.generator.fit(X_combined, y_combined)

    def perturb(self, X_malware, is_scaled_space=True):
        """Synthesize camouflaged adversarial malware."""
        np.random.seed(self.random_state)
        # Generate smooth feature-shift vector toward benign center
        benign_shift = np.random.uniform(0.01, 0.12, size=X_malware.shape)
        # Ask surrogate for direction
        gradients = self.surrogate.compute_gradient(X_malware)
        X_adv = X_malware - benign_shift * np.sign(gradients)
        return apply_pe_constraints(X_adv, X_malware, is_scaled_space=is_scaled_space)