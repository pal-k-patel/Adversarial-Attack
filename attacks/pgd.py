import numpy as np
from attacks.constraints import apply_pe_constraints

class PGDAttack:
    def __init__(self, surrogate, epsilon=0.15, alpha=0.03, num_steps=10):
        self.surrogate = surrogate
        self.epsilon = epsilon
        self.alpha = alpha
        self.num_steps = num_steps

    def perturb(self, X_malware, is_scaled_space=True):
        """Multi-step iterative attack with uniform random restart."""
        # 1. Start with small random noise within [-epsilon, +epsilon]
        noise = np.random.uniform(-self.epsilon, self.epsilon, X_malware.shape)
        X_adv = X_malware + noise

        # 2. Iterative gradient descent steps
        for _ in range(self.num_steps):
            gradients = self.surrogate.compute_gradient(X_adv)
            # Take a small step alpha in the negative gradient direction
            X_adv = X_adv - self.alpha * np.sign(gradients)
            # Clip perturbation within the epsilon ball [-epsilon, +epsilon]
            perturbation = np.clip(X_adv - X_malware, -self.epsilon, self.epsilon)
            X_adv = X_malware + perturbation
            # Project onto PE domain constraints at every step
            X_adv = apply_pe_constraints(X_adv, X_malware, is_scaled_space=is_scaled_space)

        return X_adv