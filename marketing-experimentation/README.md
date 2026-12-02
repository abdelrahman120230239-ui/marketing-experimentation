# Marketing Experimentation: A/B Testing and Statistical Decision Making

[دليل المشروع بالعربي](START_HERE_AR.md) · [Read the executed notebook in your browser](notebooks/marketing_ab.html)

**Question** · Does serving a marketing ad in place of a public service announcement (PSA) change the share of users who buy the product?

**Finding** · In Favio Vázquez’s public Kaggle extract, 2.555% of recorded ad users purchased versus 1.785% of recorded PSA users. The difference was **+0.769 percentage points** (95% Newcombe CI **+0.587 to +0.936 pp**, two-sided pooled z-test **p = 1.71 × 10⁻¹³**). That corresponds to **76.9 more observed purchasers per 10,000 users** in the rate comparison.

**Decision** · Verify how assignment and outcome capture worked before authorizing broad rollout. If those records are unavailable, run a confirmatory randomized test with a documented split and a business-defined minimum worthwhile lift. The extract supports a conversion comparison. It leaves campaign economics and causal attribution unresolved.

<p align="center">
  <img src="results/figures/primary_conversion.png" width="900" alt="Ad conversion rate 2.55% and PSA rate 1.79%. The Newcombe and bootstrap 95% intervals for the ad-minus-PSA gap both run from about 0.59 to 0.94 percentage points." />
</p>

| Recorded group | Users | Purchasers | Conversion | 95% Wilson CI |
| --- | ---: | ---: | ---: | ---: |
| Ad | 564,577 | 14,423 | 2.555% | 2.514% to 2.596% |
| PSA | 23,524 | 420 | 1.785% | 1.624% to 1.963% |

Relative lift was **+43.1%** (95% CI **+30.0% to +57.5%**), with a risk ratio of **1.431** and Cohen’s h of **0.053**. The observed split was 96.00% ad and 4.00% PSA. The publisher describes an ad majority without documenting its intended numeric size, so the [sample ratio mismatch assessment](results/sample_ratio.json) was skipped.

## Project phases

| Phase | Question | Where to look |
| --- | --- | --- |
| 1. Frame and audit | What can the file tell us about design and data quality? | [Data notes](data/README.md) · [Quality checks](results/quality.json) · [Exposure profile](results/figures/exposure_patterns.png) |
| 2. Estimate and test | How large and precise is the conversion gap? | [Executed notebook](notebooks/marketing_ab.ipynb) · [Primary results](results/primary.json) · [Methodology](docs/methodology.md) |
| 3. Stress-test | How does the result behave under alternate inference and post-exposure cuts? | [Sensitivity results](results/sensitivity.csv) · [Segment intervals](results/figures/segment_contrasts.png) · [Heterogeneity tests](results/heterogeneity.csv) |
| 4. Plan and decide | What follow-up could resolve the decision? | [Power and MDE](results/figures/power_and_mde.png) · [Sample sizes](results/future_sample_sizes.csv) · [Executive memo](docs/decision_memo.md) |

## Reproduce

Use Python 3.12 with [uv](https://docs.astral.sh/uv/getting-started/installation/). Run these commands from the repository root.

```bash
uv sync --locked
uv run --locked python -m experimentation.data
uv run --locked python -m experimentation.run
uv run --locked jupyter lab notebooks/marketing_ab.ipynb
```

The downloader requests Kaggle version 1 and verifies the CSV against a pinned SHA-256. Manual download instructions appear in [the data notes](data/README.md). The notebook reads the same analysis functions as the CLI. The CLI recreates the committed CSVs, JSON files, and figures. To regenerate the notebook’s saved outputs in place, run this command from the root.

```bash
uv run --locked jupyter nbconvert --to notebook --execute --inplace notebooks/marketing_ab.ipynb
```

The CSVs and JSON store proportions and risk differences as decimals. Multiply by 100 to display a rate as a percent or a difference as percentage points. In the methodology and memo, **pp** means percentage points.

## Dataset

Favio Vázquez, *Marketing A/B Testing*, Kaggle version 1, listed as CC0. The repository stores aggregates and charts. Use the downloader or Kaggle to retrieve the user-level CSV. [Kaggle data card](https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing)
