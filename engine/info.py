"""Phase 0 probe: proves that the same Python runs locally and in the browser."""

import platform

import numpy as np

ENGINE_VERSION = "0.0.1"


def engine_info(seed: int) -> dict:
    """Return the runtime versions and a few seeded draws. No financial meaning."""
    rng = np.random.default_rng(seed)
    return {
        "engine": ENGINE_VERSION,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "seed": seed,
        "sample": rng.standard_normal(5).tolist(),
    }
