"""
Index 0: SizeOfOptionalHeader -→  Frozen / Immutable (Cannot change)
Index 6: Subsystem -→   Frozen / Immutable (Cannot change)
Index 8: SectionsNb -→   Frozen / Immutable (Cannot change)
Indices 9 & 10: Section Entropies -→  Max≥Mean
Indices 11, 12, 13: Resource Entropies -→  Max≥Mean≥Min
Entropy Limit: Max byte entropy in computer science is 8.0.
"""
"""
is_scaled_space = True → Scaled world: negative numbers are natural and allowed, so leave them alone.
is_scaled_space = False →Raw world: negative numbers are physically impossible in an .exe file, 
so force all negative values to 0.0!
"""
import numpy as np

def apply_pe_constraints(X_adv, X_orig, is_scaled_space=True):
    # 1. Work on a copy so we don't accidentally modify the input array
    X_proj = np.array(X_adv, copy=True, dtype=np.float64)

    # 2. RULE 1: Structural Immutability
    # The Windows loader crashes if header size, subsystem, or section count changes!
    # Col 0: SizeOfOptionalHeader, Col 6: Subsystem, Col 8: SectionsNb
    immutable_indices = [0, 6, 8]
    for idx in immutable_indices:
        X_proj[:, idx] = X_orig[:, idx]

    # 3. RULE 2: Non-Negativity
    # In physical PE files, file sizes, offsets, and section counts cannot be negative!
    if not is_scaled_space:
        X_proj = np.maximum(X_proj, 0.0)

    # max entropy=8
    entropy_indices = [9, 10, 11, 12, 13]
    if not is_scaled_space:
        for idx in entropy_indices:
            X_proj[:, idx] = np.clip(X_proj[:, idx], 0.0, 8.0)

    # 4. RULE 3: Entropy Relational Invariants
    # Max entropy must be >= Mean entropy
    # Col 9: SectionsMeanEntropy, Col 10: SectionsMaxEntropy
    X_proj[:, 10] = np.maximum(X_proj[:, 10], X_proj[:, 9])

    # Col 11: ResourcesMeanEntropy, Col 12: ResourcesMinEntropy, Col 13: ResourcesMaxEntropy
    # ResourcesMax >= ResourcesMean >= ResourcesMin
    X_proj[:, 12] = np.minimum(X_proj[:, 12], X_proj[:, 11])  # Min <= Mean
    X_proj[:, 13] = np.maximum(X_proj[:, 13], X_proj[:, 11])  # Max >= Mean

    return X_proj