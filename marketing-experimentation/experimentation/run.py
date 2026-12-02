"""Run the analysis and write machine-readable results and PNG figures."""

import argparse
import json
from pathlib import Path

from .data import DATA, ROOT, load_data
from .inference import (
    Comparison,
    arm_summary,
    planning_results,
    primary_results,
    sample_ratio_check,
    segment_analysis,
    sensitivity_results,
)
from .plots import exposure_plot, power_plot, primary_plot, segment_plot


def run(input_csv, output, expected_ad_share=None, allocation_source=None):
    users, quality = load_data(input_csv)
    comparison = Comparison.from_users(users)
    arms = arm_summary(comparison)
    srm = sample_ratio_check(comparison, expected_ad_share, allocation_source)
    primary = primary_results(comparison)
    segments, heterogeneity = segment_analysis(users)
    sensitivity = sensitivity_results(users, comparison)
    mde, curve, sample_sizes = planning_results(comparison)
    exposure = users.groupby("group")["total_ads"].describe(
        percentiles=[.25, .5, .75, .9, .95, .99]
    )
    exposure.index.name = "group"
    exposure = exposure.reset_index()
    output.mkdir(parents=True, exist_ok=True)
    for name, table in {
        "arms": arms, "exposure_summary": exposure, "segments": segments,
        "heterogeneity": heterogeneity, "sensitivity": sensitivity, "mde": mde,
        "power_curve": curve, "future_sample_sizes": sample_sizes,
    }.items():
        table.to_csv(output / f"{name}.csv", index=False, float_format="%.15g")
    for name, payload in {"quality": quality, "primary": primary, "sample_ratio": srm}.items():
        (output / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    figures = output / "figures"
    figures.mkdir(exist_ok=True)
    exposure_plot(users, figures)
    primary_plot(arms, primary, figures)
    segment_plot(segments, figures)
    power_plot(curve, mde, figures)
    return primary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DATA)
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--expected-ad-share", type=float)
    parser.add_argument("--allocation-source", help="Source of the fixed assignment probability")
    args = parser.parse_args()
    if (args.expected_ad_share is None) != (args.allocation_source is None):
        parser.error("--expected-ad-share and --allocation-source must be supplied together.")
    results = run(args.input, args.output, args.expected_ad_share, args.allocation_source)
    print(f"Ad − PSA: {results['ad_minus_psa'] * 100:+.3f} pp")
    print(f"Two-sided p = {results['pooled_two_sided_z_test']['p_value']:.3g}")
    print(f"Outputs: {args.output.resolve()}")
