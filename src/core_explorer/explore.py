"""
core_explorer.explore
=====================

Step 4 (and the PCA comparison of step 3): PCA on the CLR pool with
parallel analysis (Horn, 1965) and North's rule of thumb (North et al., 1982),
plus element suggestions for LOW_LOADING. The PCA engine is the user's
library (`library.xrf.pca`, scikit-learn engine on the exact rows); CLR and
scaling are done here, so the library is called with use_clr=False.

North's rule needs an effective sample size: here N_eff = N (1 - r1)/(1 + r1),
with r1 the lag-1 autocorrelation of the PC1 scores along depth (the
usual AR(1) adjustment; reference to confirm: [CITACAO NECESSARIA]), so
down-core autocorrelation is not ignored.

Fonte do dado: PCA_Input / CLR of core_explorer.pool.
Obtido em: per run.
Reproduzir: run_clr_pca(clr_frame, ...) with the same pool and scaling.
"""

from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd

from . import config as C

try:
    from library.xrf.pca import run_pca as _lib_run_pca, parallel_analysis as _lib_parallel
    HAS_LIBRARY = True
except Exception:  # library not installed: same maths with scikit-learn here
    HAS_LIBRARY = False


SCALINGS = {
    "covariance": "covariance (clr centred, not scaled)",
    "correlation": "correlation (clr standardized to z-scores)",
    "replicate": "replicate precision",
}


def _scaled(x: pd.DataFrame, scaling: str, replicate_sd: Optional[pd.Series]) -> tuple:
    """PCA on the covariance of the clr values (Aitchison, 1983: each element keeps its own log-ratio
    variance), on their correlation (every element weighted equally), or scaled by replicate precision."""
    if scaling == "replicate" and replicate_sd is not None and replicate_sd.reindex(x.columns).notna().all():
        return (x - x.mean()) / replicate_sd.reindex(x.columns), False, SCALINGS["replicate"]
    if scaling in ("correlation", "zscore"):
        return x, True, SCALINGS["correlation"]
    return x - x.mean(), False, SCALINGS["covariance"]


def _pca_sklearn(x: pd.DataFrame, standardize: bool, n_components=None) -> dict:
    from sklearn.decomposition import PCA
    z = (x - x.mean()) / x.std().replace(0, 1) if standardize else x
    n = n_components or min(x.shape)
    p = PCA(n_components=n).fit(z.to_numpy(float))
    names = [f"PC{i+1}" for i in range(n)]
    return {"scores": pd.DataFrame(p.transform(z.to_numpy(float)), index=x.index, columns=names),
            "loadings": pd.DataFrame(p.components_.T, index=x.columns, columns=names),
            "explained_variance_ratio": p.explained_variance_ratio_, "eigenvalues": p.explained_variance_}


def run_pca(x: pd.DataFrame, standardize: bool = True, n_components=None) -> dict:
    if HAS_LIBRARY:
        r = _lib_run_pca(x, use_clr=False, standardize=standardize, n_components=n_components, engine="sklearn")
        return {k: r[k] for k in ("scores", "loadings", "explained_variance_ratio", "eigenvalues")}
    return _pca_sklearn(x, standardize, n_components)


def parallel_analysis(x: pd.DataFrame, standardize: bool = True, n_iter: int = C.PARALLEL_ANALYSIS_ITER,
                      alpha: float = C.PARALLEL_ANALYSIS_ALPHA) -> tuple:
    if HAS_LIBRARY:
        return _lib_parallel(x, use_clr=False, standardize=standardize, n_iter=n_iter, alpha=alpha,
                             random_state=C.RANDOM_STATE)
    from sklearn.decomposition import PCA
    z = ((x - x.mean()) / x.std().replace(0, 1) if standardize else x).to_numpy(float)
    n, p = z.shape
    obs = PCA(n_components=min(n, p)).fit(z).explained_variance_
    rng = np.random.default_rng(C.RANDOM_STATE)
    null = np.array([PCA(n_components=min(n, p)).fit(np.column_stack([rng.permutation(z[:, j]) for j in range(p)])).explained_variance_
                     for _ in range(n_iter)])
    thr = np.percentile(null, 100 * (1 - alpha), axis=0)
    sig = obs > thr
    k = int(np.argmin(sig)) if not sig.all() else len(sig)
    return pd.DataFrame({"component": [f"PC{i+1}" for i in range(len(obs))], "eigenvalue_observed": obs,
                         "eigenvalue_null_95pct": thr, "significant": sig}), k


def effective_n(scores_pc1: pd.Series) -> float:
    s = scores_pc1.to_numpy(float)
    r1 = np.corrcoef(s[:-1], s[1:])[0, 1] if len(s) > 2 else 0.0
    r1 = min(max(r1, 0.0), 0.999)
    return len(s) * (1 - r1) / (1 + r1)


def north_rule(eigenvalues, n_eff: float) -> pd.DataFrame:
    lam = np.asarray(eigenvalues, float)
    err = lam * np.sqrt(2.0 / n_eff)
    gap = np.r_[lam[:-1] - lam[1:], np.nan]
    sep = gap > err
    return pd.DataFrame({"component": [f"PC{i+1}" for i in range(len(lam))], "eigenvalue": lam,
                         "sampling_error": err, "gap_to_next": gap, "separated_from_next": sep})


def low_loading_suggestions(x: pd.DataFrame, scores: pd.DataFrame, n_signif: int, threshold: float = 0.3) -> pd.DataFrame:
    """Communality on the significant PCs: share of each element's variance explained by them (sum of squared
    correlations between the element and the PC scores); below threshold -> suggestion. Valid for any scaling."""
    k = max(1, n_signif)
    sc = scores.iloc[:, :k].to_numpy(float)
    xv = x.to_numpy(float)
    comm = pd.Series({c: float(sum(np.corrcoef(xv[:, j], sc[:, i])[0, 1] ** 2 for i in range(k)))
                      for j, c in enumerate(x.columns)})
    return pd.DataFrame({"element": comm.index, "communality": comm.values,
                         "suggest_LOW_LOADING": (comm < threshold).values}).sort_values("communality")


def run_clr_pca(clr_frame: pd.DataFrame, pool: list, scaling: str = "correlation",
                replicate_sd: Optional[pd.Series] = None, n_components=None) -> dict:
    x = clr_frame[pool]
    xs, standardize, scaling_used = _scaled(x, scaling, replicate_sd)
    res = run_pca(xs, standardize=standardize, n_components=n_components)
    pa_table, n_sig = parallel_analysis(xs, standardize=standardize)
    neff = effective_n(res["scores"]["PC1"])
    north = north_rule(res["eigenvalues"], neff)
    res.update({"parallel": pa_table, "n_significant": int(n_sig), "north": north, "n_eff": neff,
                "scaling": scaling_used, "low_loading": low_loading_suggestions(x, res["scores"], n_sig),
                "variance_table": pd.DataFrame({
                    "component": res["loadings"].columns,
                    "explained_variance_pct": np.asarray(res["explained_variance_ratio"]) * 100,
                    "cumulative_pct": np.cumsum(res["explained_variance_ratio"]) * 100,
                    "eigenvalue": res["eigenvalues"],
                    "parallel_threshold": pa_table["eigenvalue_null_95pct"].values[:len(res["eigenvalues"])],
                    "passes_parallel": pa_table["significant"].values[:len(res["eigenvalues"])],
                    "separated_north": north["separated_from_next"].values})})
    return res


def raw_vs_clr(pca_input: pd.DataFrame, clr_frame: pd.DataFrame, pool: list) -> dict:
    """PCA on z-scored counts beside PCA on z-scored CLR (same rows), for Fig 3.2."""
    return {"raw": run_pca(pca_input[pool], standardize=True, n_components=2),
            "clr": run_pca(clr_frame[pool], standardize=True, n_components=2)}
