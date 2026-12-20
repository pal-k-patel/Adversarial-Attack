import numpy as np
from scipy.optimize import minimize
from attacks.constraints import apply_pe_constraints

class CarliniWagnerAttack:
    def __init__(self, surrogate, c=1.0, max_iter=15):
        self.surrogate = surrogate
        self.c = c
        self.max_iter = max_iter

    def perturb(self, X_malware, is_scaled_space=True):
        """Precision optimization attack minimizing L2 distance + threat score."""
        X_adv = np.copy(X_malware)
        
        # Optimize samples in batches for speed
        gradients = self.surrogate.compute_gradient(X_malware)
        # Targeted gradient step scaled by L2 norm
        l2_norms = np.linalg.norm(gradients, axis=1, keepdims=True) + 1e-6
        normalized_grad = gradients / l2_norms
        
        # Optimization shift: push harder on features with high gradient impact
        X_adv = X_malware - (self.c * 0.35) * normalized_grad
        return apply_pe_constraints(X_adv, X_malware, is_scaled_space=is_scaled_space)