"""Descriptive statistics, confidence intervals and hypothesis tests."""
import numpy as np
from scipy import stats

ALPHA = 0.05


def _clean(values) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr[np.isfinite(arr)]


def _num(value) -> float | None:
    return float(value) if value is not None and np.isfinite(value) else None


def describe(values, confidence: float = 0.95) -> dict:
    """n, mean, median, sample SD and a t-based confidence interval for the mean."""
    x = _clean(values)
    n = len(x)
    if n == 0:
        return {"n": 0, "mean": None, "median": None, "std": None, "ci_low": None, "ci_high": None}
    mean = x.mean()
    std = x.std(ddof=1) if n > 1 else None
    half = stats.t.ppf((1 + confidence) / 2, n - 1) * std / np.sqrt(n) if n > 1 else None
    return {"n": n, "mean": float(mean), "median": float(np.median(x)), "std": _num(std),
            "ci_low": _num(mean - half) if half is not None else None,
            "ci_high": _num(mean + half) if half is not None else None}


def welch_difference(a, b, confidence: float = 0.95) -> dict:
    """mean(a) - mean(b) with Welch CI and p-value (unequal variances allowed)."""
    a, b = _clean(a), _clean(b)
    empty = {"difference": None, "std_error": None, "ci_low": None, "ci_high": None,
             "t_statistic": None, "p_value": None, "cohens_d": None}
    if len(a) < 2 or len(b) < 2:
        return empty
    va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    se = np.sqrt(va + vb)
    diff = a.mean() - b.mean()
    if se == 0:
        return {**empty, "difference": float(diff)}
    dof = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
    half = stats.t.ppf((1 + confidence) / 2, dof) * se
    pooled = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1))
                     / (len(a) + len(b) - 2))
    return {"difference": float(diff), "std_error": float(se),
            "ci_low": float(diff - half), "ci_high": float(diff + half),
            "t_statistic": float(diff / se),
            "p_value": float(2 * stats.t.sf(abs(diff / se), dof)),
            "cohens_d": _num(diff / pooled) if pooled > 0 else None}


def mann_whitney_p(a, b) -> float | None:
    """Rank-based two-sample test, a robustness check against skew."""
    a, b = _clean(a), _clean(b)
    if len(a) < 2 or len(b) < 2:
        return None
    return _num(stats.mannwhitneyu(a, b, alternative="two-sided").pvalue)


def paired_tests(pre, post) -> dict:
    """Paired t-test and Wilcoxon signed-rank on the same customers, pre vs post."""
    pre, post = np.asarray(pre, dtype=float), np.asarray(post, dtype=float)
    mask = np.isfinite(pre) & np.isfinite(post)
    pre, post = pre[mask], post[mask]
    result = {"n": int(mask.sum()), "mean_change": None,
              "paired_t_p_value": None, "wilcoxon_p_value": None}
    if len(pre) < 2:
        return result
    diff = post - pre
    result["mean_change"] = float(diff.mean())
    if np.ptp(diff) > 0:
        result["paired_t_p_value"] = _num(stats.ttest_rel(post, pre).pvalue)
    if np.any(diff != 0):
        result["wilcoxon_p_value"] = _num(stats.wilcoxon(diff).pvalue)
    return result


def holm_adjust(p_values: list[float | None]) -> list[float | None]:
    """Holm-Bonferroni correction for testing several campaigns at once."""
    present = sorted((p, i) for i, p in enumerate(p_values) if p is not None)
    adjusted: list[float | None] = [None] * len(p_values)
    running, m = 0.0, len(present)
    for rank, (p, i) in enumerate(present):
        running = max(running, min(1.0, (m - rank) * p))
        adjusted[i] = running
    return adjusted
