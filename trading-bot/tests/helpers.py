import numpy as np
import pandas as pd


def bars(closes, start="2020-01-01", spread=0.5):
    """Simple daily bars: each day opens at the previous close."""
    c = np.asarray(closes, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame(
        {"open": o, "high": np.maximum(o, c) + spread,
         "low": np.minimum(o, c) - spread, "close": c},
        index=pd.bdate_range(start, periods=len(c)),
    )


def random_walk(seed, n=1500):
    rng = np.random.default_rng(seed)
    return bars(100 * np.exp(np.cumsum(rng.normal(0.0004, 0.012, n))))
