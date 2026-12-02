"""Risk estimates, tests, bootstrap intervals, and prospective power."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import binomtest, chi2, fisher_exact, norm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    power_proportions_2indep,
    proportion_confint,
    proportion_effectsize,
)

from .data import ARMS, DAYS

ALPHA = 0.05
BOOTSTRAP_DRAWS = 50_000
BOOTSTRAP_SEED = 20261020


@dataclass(frozen=True)
class Comparison:
    ad_users: int
    ad_conversions: int
    psa_users: int
    psa_conversions: int

    @classmethod
    def from_users(cls, users: pd.DataFrame):
        counts = users.groupby("group")["converted"].agg(["size", "sum"]).reindex(ARMS)
        if counts.isna().any().any():
            raise ValueError("Both groups must be represented.")
        return cls(*(int(value) for value in counts.to_numpy().ravel()))

    @property
    def ad_rate(self):
        return self.ad_conversions / self.ad_users

    @property
    def psa_rate(self):
        return self.psa_conversions / self.psa_users

    @property
    def difference(self):
        return self.ad_rate - self.psa_rate

    @property
    def variance(self):
        return (
            self.ad_rate * (1 - self.ad_rate) / self.ad_users
            + self.psa_rate * (1 - self.psa_rate) / self.psa_users
        )

    def counts(self):
        return {
            "ad_users": self.ad_users,
            "ad_conversions": self.ad_conversions,
            "psa_users": self.psa_users,
            "psa_conversions": self.psa_conversions,
        }

    def interval(self, alpha=ALPHA):
        bounds = confint_proportions_2indep(
            self.ad_conversions, self.ad_users, self.psa_conversions, self.psa_users,
            method="newcomb", compare="diff", alpha=alpha,
        )
        return [float(bound) for bound in bounds]

    def pooled_test(self):
        total = self.ad_users + self.psa_users
        pooled = (self.ad_conversions + self.psa_conversions) / total
        expected = [
            n * p for n in (self.ad_users, self.psa_users) for p in (pooled, 1 - pooled)
        ]
        if min(expected) < 5:
            raise ValueError("Expected cell counts are too small for the pooled z-test.")
        se = np.sqrt(pooled * (1 - pooled) * (1 / self.ad_users + 1 / self.psa_users))
        z = self.difference / se
        return {
            "z_statistic": float(z),
            "p_value": float(2 * norm.sf(abs(z))),
            "smallest_expected_cell": float(min(expected)),
        }


def arm_summary(comparison: Comparison) -> pd.DataFrame:
    rows = []
    total = comparison.ad_users + comparison.psa_users
    for arm in ARMS:
        n = getattr(comparison, f"{arm}_users")
        x = getattr(comparison, f"{arm}_conversions")
        lower, upper = proportion_confint(x, n, method="wilson", alpha=ALPHA)
        rows.append({
            "group": arm, "users": n, "conversions": x, "nonconversions": n - x,
            "observed_share": n / total, "conversion_rate": x / n,
            "wilson_low": lower, "wilson_high": upper,
        })
    return pd.DataFrame(rows)


def bootstrap_difference(comparison: Comparison) -> dict:
    # The sum of n resampled binary user outcomes is Binomial(n, observed rate).
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    ad = rng.binomial(comparison.ad_users, comparison.ad_rate, BOOTSTRAP_DRAWS)
    psa = rng.binomial(comparison.psa_users, comparison.psa_rate, BOOTSTRAP_DRAWS)
    differences = ad / comparison.ad_users - psa / comparison.psa_users
    limits = np.quantile(differences, [ALPHA / 2, 1 - ALPHA / 2])
    return {
        "draws": BOOTSTRAP_DRAWS,
        "seed": BOOTSTRAP_SEED,
        "percentile_rd_ci": limits.tolist(),
    }


def primary_results(comparison: Comparison) -> dict:
    a, b = comparison.ad_rate, comparison.psa_rate
    if min(comparison.ad_conversions, comparison.psa_conversions) == 0:
        raise ValueError("A positive conversion count in each group is required for the log RR CI.")
    rr = a / b
    log_rr_se = np.sqrt(
        (1 - a) / comparison.ad_conversions + (1 - b) / comparison.psa_conversions
    )
    rr_interval = np.exp(np.log(rr) + norm.ppf([ALPHA / 2, 1 - ALPHA / 2]) * log_rr_se)
    return {
        "alpha": ALPHA,
        "ad_minus_psa": comparison.difference,
        "newcombe_rd_ci": comparison.interval(),
        "risk_ratio": rr,
        "risk_ratio_log_ci": rr_interval.tolist(),
        "relative_lift": rr - 1,
        "relative_lift_ci": (rr_interval - 1).tolist(),
        "difference_per_10000": 10_000 * comparison.difference,
        "cohen_h": float(proportion_effectsize(a, b)),
        "pooled_two_sided_z_test": comparison.pooled_test(),
        "bootstrap": bootstrap_difference(comparison),
    }


def sample_ratio_check(comparison: Comparison, expected_ad_share=None, source=None) -> dict:
    if expected_ad_share is None:
        return {"status": "skipped", "reason": "Intended numeric allocation is undocumented."}
    if not 0 < expected_ad_share < 1 or not source or not source.strip():
        raise ValueError("Supply a share in (0, 1) and cite its assignment documentation.")
    n = comparison.ad_users + comparison.psa_users
    test = binomtest(comparison.ad_users, n, expected_ad_share)
    return {
        "status": "run", "method": "two-sided exact binomial", "source": source,
        "expected_ad_share": expected_ad_share,
        "observed_ad_share": comparison.ad_users / n,
        "expected_ad_users": n * expected_ad_share,
        "expected_psa_users": n * (1 - expected_ad_share),
        "p_value": float(test.pvalue),
    }


def segment_analysis(users: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    bands = ["0–5", "6–20", "21–50", "51+"]
    categories = {
        "Peak weekday": (users["peak_day"], DAYS),
        "Impression count": (
            pd.cut(users["total_ads"], [-1, 5, 20, 50, np.inf], labels=bands), bands,
        ),
    }
    family_size = sum(len(labels) for _, labels in categories.values())
    rows, global_tests = [], []
    for dimension, (feature, labels) in categories.items():
        differences, variances = [], []
        for label in labels:
            subset = users.loc[feature.eq(label)]
            if subset["group"].nunique() < 2:
                continue
            comparison = Comparison.from_users(subset)
            lower, upper = comparison.interval(ALPHA / family_size)
            counts = comparison.counts()
            minimum_cell = min(
                comparison.ad_conversions, comparison.ad_users - comparison.ad_conversions,
                comparison.psa_conversions, comparison.psa_users - comparison.psa_conversions,
            )
            eligible = minimum_cell >= 5
            rows.append({
                "dimension": dimension, "segment": label, **counts,
                "ad_rate": comparison.ad_rate, "psa_rate": comparison.psa_rate,
                "ad_minus_psa": comparison.difference,
                "bonferroni_low": lower, "bonferroni_high": upper,
                "eligible_for_heterogeneity_test": eligible,
            })
            if eligible:
                differences.append(comparison.difference)
                variances.append(comparison.variance)
        if len(differences) >= 2:
            weights = 1 / np.asarray(variances)
            centered = differences - np.average(differences, weights=weights)
            q = float(np.dot(weights, centered**2))
            df = len(differences) - 1
            global_tests.append({
                "dimension": dimension, "strata_tested": len(differences),
                "q_statistic": q, "df": df, "p_value": chi2.sf(q, df),
            })
    tests = pd.DataFrame(global_tests)
    if not tests.empty:
        # Keep the family size fixed at two, even if a dimension cannot be tested.
        p = tests["p_value"].tolist() + [1.0] * (len(categories) - len(tests))
        tests["holm_p_value"] = multipletests(p, method="holm")[1][:len(tests)]
    return pd.DataFrame(rows), tests


def sensitivity_results(users: pd.DataFrame, comparison: Comparison) -> pd.DataFrame:
    cells = [
        [comparison.ad_conversions, comparison.ad_users - comparison.ad_conversions],
        [comparison.psa_conversions, comparison.psa_users - comparison.psa_conversions],
    ]
    cutoff = int(users["total_ads"].quantile(0.99, interpolation="higher"))
    trimmed = Comparison.from_users(users.loc[users["total_ads"].le(cutoff)])
    rows = []
    for label, design, test, p, limit in [
        ("Full extract", comparison, "Pooled two-sided z", comparison.pooled_test()["p_value"], None),
        ("Full extract", comparison, "Two-sided Fisher exact", fisher_exact(cells).pvalue, None),
        ("Upper impression tail excluded", trimmed, "Pooled two-sided z",
         trimmed.pooled_test()["p_value"], cutoff),
    ]:
        low, high = design.interval()
        rows.append({
            "population": label, "test": test, "impression_inclusion_cap": limit,
            **design.counts(), "ad_minus_psa": design.difference,
            "newcombe_low": low, "newcombe_high": high, "p_value": p,
        })
    return pd.DataFrame(rows)


def planning_results(comparison: Comparison) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    baseline = comparison.psa_rate
    total = comparison.ad_users + comparison.psa_users
    scenarios = {
        "Observed sample sizes": (comparison.ad_users, comparison.psa_users),
        "Near-equal split, same total": (total // 2 + total % 2, total // 2),
    }

    def power(difference, ad_n, psa_n):
        return float(power_proportions_2indep(
            difference, baseline, ad_n, ratio=psa_n / ad_n,
            alpha=ALPHA, alternative="two-sided", return_results=False,
        ))

    mde_rows, curve_rows, sample_rows = [], [], []
    for label, (ad_n, psa_n) in scenarios.items():
        for target in (0.8, 0.9):
            mde = brentq(lambda delta: power(delta, ad_n, psa_n) - target,
                         1e-10, 1 - baseline - 1e-10)
            mde_rows.append({
                "design": label, "ad_users": ad_n, "psa_users": psa_n,
                "psa_baseline": baseline, "target_power": target, "positive_mde": mde,
            })
        for effect in np.linspace(0, .010, 201):
            curve_rows.append({
                "design": label, "ad_minus_psa": effect, "power": power(effect, ad_n, psa_n),
            })

    for effect in (.001, .0025, .005, .01):
        for target in (0.8, 0.9):
            continuous = brentq(lambda n: power(effect, n, n) - target, 1, 1e8)
            per_arm = int(np.ceil(continuous))
            sample_rows.append({
                "psa_baseline": baseline, "assumed_ad_minus_psa": effect, "target_power": target,
                "users_per_arm": per_arm, "total_users": 2 * per_arm,
                "achieved_model_power": power(effect, per_arm, per_arm),
            })
    return pd.DataFrame(mde_rows), pd.DataFrame(curve_rows), pd.DataFrame(sample_rows)
