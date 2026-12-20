import numpy as np
from attacks.constraints import apply_pe_constraints

class FGSMAttack:
    def __init__(self, surrogate, epsilon=0.15):
        # surrogate: The neural stunt double that gives us gradients
        self.surrogate = surrogate
        # epsilon: The attack step size (how strongly we nudge features)
        self.epsilon = epsilon

    def perturb(self, X_malware, is_scaled_space=True):
        """
        Generate adversarial malware samples using a single gradient sign step:
        x_adv = x - epsilon * sign(gradient)
        """
        # 1. Ask surrogate for gradient slopes (GPS directions)
        gradients = self.surrogate.compute_gradient(X_malware)

        # 2. Shift features in the negative gradient direction to decrease malware score
        X_adv = X_malware - self.epsilon * np.sign(gradients)

        # 3. Project through PE constraints to ensure it remains a valid Windows executable
        X_adv_constrained = apply_pe_constraints(X_adv, X_malware, is_scaled_space=is_scaled_space)

        return X_adv_constrained