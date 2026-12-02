# Statistical methodology

## Phase 1 · Question, design and validation

The business question is whether serving an ad instead of a public service announcement (PSA) changes product purchase conversion. The ideal estimand is the difference in purchase probability under ad versus PSA assignment among eligible users over the same prespecified follow-up window. The available estimand is the difference in purchase probability between recorded labels in the public extract. The primary metric is purchasers divided by unique recorded users in each group. Each user contributes one binary outcome. The primary effect is **ad minus PSA** in percentage points.

The publisher describes a majority ad group and a small control group. The data card’s field description labels the control PSA, while the broader campaign description also mentions the possibility of no content. The export cannot resolve actual delivery or crossover. The assignment mechanism, randomization unit, intended split, eligibility, exclusion rules, stopping rule, exposure dates and conversion attribution window are undocumented. There are no assignment logs, pre-treatment covariates, event sequences, costs or revenue. User ID uniqueness supports a user-level calculation. Independence, comparable follow-up and exchangeability remain assumptions. The analysis cannot confirm an intention-to-treat population, rule out clustered assignment or differential recording, or establish how broadly the findings generalize. [Kaggle data card](https://www.kaggle.com/datasets/faviovaz/marketing-ab-testing) · [Kaggle API metadata](https://www.kaggle.com/api/v1/datasets/view/faviovaz/marketing-ab-testing)

**Data checks.** Check schema, missingness, repeated IDs, duplicate records, IDs spanning labels, binary outcome and arm domains, integer nonnegative impressions, weekdays, and hours in 0–23. Invalid data stop inference. The raw file has 588,101 users, zero missing values, zero repeated IDs, zero cross-arm IDs, and no invalid values under these checks. Every user in the extract has at least one reported impression. That describes the extract’s coverage. The eligible denominator before exposure is unknown.

**Assignment balance and SRM.** Report the observed counts and shares. A sample ratio mismatch test requires an intended allocation from independent design records. The observed 96%/4% split is insufficient to infer that target, so the project skips the test. For an externally documented, constant, independent two-arm assignment probability, the optional CLI diagnostic treats the ad count conditional on the total as binomial. Its two-sided null is that the recorded ad count follows the specified split. A small p-value would flag a discrepancy for investigation. Blocked, clustered, or time-varying designs require a design-specific reference distribution.

```bash
uv run --locked python -m experimentation.run \
  --expected-ad-share "$DOCUMENTED_AD_SHARE" \
  --allocation-source "$ASSIGNMENT_DOCUMENT_REFERENCE" \
  --output results_with_documented_allocation
```

**EDA.** Compare within-arm impression-count distributions and peak hours. The impression distribution is right-skewed, with medians of 13 (ad) and 12 (PSA), and maxima of 2,065 and 907. Impression summaries reflect campaign behavior. They cannot serve as pre-assignment balance checks.

## Phase 2 · Primary effect and inference

Let $p_A$ and $p_P$ denote purchase probabilities for the recorded ad and PSA populations under the independent binomial model.

- **Null $H_0$** · $p_A-p_P=0$.
- **Alternative $H_1$** · $p_A-p_P\ne 0$. Both improvement and harm matter. Use two-sided $\alpha=0.05$ for the single primary comparison. This is a retrospective analysis plan for a public dataset.
- **Pooled two-proportion z-test.** Under equality, estimate the common probability with $\hat p=(x_A+x_P)/(n_A+n_P)$. Divide the observed gap by $\sqrt{\hat p(1-\hat p)(1/n_A+1/n_P)}$ and use both standard normal tails. Unequal sample sizes enter through the standard error. The smallest expected cell under the null is about 594, so the normal approximation is appropriate conditional on independent users. A small p-value quantifies incompatibility with equal recorded conversion under the model.
- **Analytic intervals.** Use Wilson score intervals for each arm. Use the Newcombe hybrid-score interval for the difference of two independent proportions, combining Wilson bounds without forcing a common rate. This handles asymmetry at low rates and uneven sample sizes. Estimate risk ratio $RR=\hat p_A/\hat p_P$ using the log-scale interval with variance $(1-\hat p_A)/x_A+(1-\hat p_P)/x_P$. Exponentiate the endpoints. Subtract one for relative lift. Report signed Cohen’s $h=2\arcsin\sqrt{\hat p_A}-2\arcsin\sqrt{\hat p_P}$ as a standardized contrast. Risk difference, relative lift and h convey distinct scales. [Newcombe’s interval comparison](https://pubmed.ncbi.nlm.nih.gov/9595617/)
- **Bootstrap.** Resample observed users independently with replacement within each arm, preserving its sample size. With a binary outcome, the sum in each resample has exactly the $\operatorname{Binomial}(n,\hat p)$ distribution. Drawing these counts directly reproduces user-level empirical resampling with lower memory use. Use 50,000 draws and the 2.5th and 97.5th percentiles of their ad-minus-PSA gaps. The random seed is 20261020. Bootstrap and analytic intervals both rely on the observed population and user-level independence.

| Estimate | Result |
| --- | ---: |
| Ad minus PSA | +0.769 pp |
| 95% Newcombe interval | +0.587 to +0.936 pp |
| 95% bootstrap percentile interval | +0.592 to +0.943 pp |
| Risk ratio (95% log interval) | 1.431 (1.300 to 1.575) |
| Relative lift (95% interval) | +43.1% (+30.0% to +57.5%) |
| Cohen’s h | +0.053 |
| Two-sided pooled z-test | z = 7.370, p = 1.71 × 10⁻¹³ |

The p-value addresses a zero gap under the model. The investment decision needs a minimum worthwhile lift and economics. At an **illustrative** +0.50 pp hurdle, the entire Newcombe interval is above the hurdle. At +1.00 pp, the entire interval is below it. The study supplies neither a business hurdle nor the margin and costs needed to derive one. The observed gap corresponds to 76.9 more purchasers per 10,000 users (95% Newcombe interval 58.7 to 93.6) when comparing the observed rates.

## Phase 3 · Exploratory segments and sensitivity

**Segment contrasts.** Evaluate seven peak weekdays and four fixed impression bands (0–5, 6–20, 21–50, 51+). Show arm sample sizes, conversions, rates, and the within-stratum difference. Construct Newcombe intervals with per-contrast error $0.05/11$, approximately 99.55% individually for approximate simultaneous 95% coverage via Bonferroni. The correction accounts for all eleven displayed looks and does not require independence between the two dimensions.

**Heterogeneity tests.** Within each dimension, test equality of the risk differences across strata. Use $Q=\sum_j w_j(\hat d_j-\bar d_w)^2$ with inverse unpooled variances as weights. Mutually exclusive strata within a dimension give approximately independent estimates under the user-level model. Use a chi-square reference with $k-1$ degrees of freedom. Require at least five observed converters and nonconverters in each arm for a stratum to enter this approximate test. All eleven strata qualify. Adjust the two omnibus p-values using Holm’s procedure, which controls familywise error even when the same users appear in both sets of tests. The omnibus tests address whether gaps vary, while the simultaneous intervals describe the within-stratum gaps. [Holm’s sequential procedure](https://www.jstor.org/stable/4615733)

The adjusted omnibus p-values are 0.000349 for weekday and 2.06 × 10⁻²⁶ for impression count. The largest observed gap is +5.536 pp in the 51+ impression band. Exposure count and peak weekday are determined during the campaign and may depend on assignment, user engagement, or conversion timing. Conditioning on these variables can break comparability even after valid randomization. Multiplicity corrections address chance discoveries under the model. Targeting and frequency decisions need a prospective test using pre-assignment segments or randomized exposure policies.

**Sensitivity.** Fisher’s exact test conditions on both margins of the full 2×2 table and tests an odds ratio of one. For two binary groups, that null corresponds to equal probabilities. It checks sensitivity to the z-test’s normal approximation. The two-sided exact p-value is 1.05 × 10⁻¹⁴. The different conditioning and two-sided ordering can yield a different p-value. Both tests support a difference under their assumptions. A second analysis removes users with more than 202 impressions, the pooled 99th-percentile cutoff with ties retained. It retains 582,291 users and estimates +0.792 pp (95% Newcombe CI +0.616 to +0.952 pp). This descriptive post-exposure restriction changes the population and checks whether the top tail alone drives the comparison. Neither resampling, exact testing, nor trimming resolves selection, interference or unobserved confounding.

## Phase 4 · Prospective power and decision

Use the observed PSA rate of 1.785% as a **planning input**. For each assumed positive gap, set the planned ad rate to baseline plus that gap. The normal power approximation for the two-sided pooled-proportion test uses the allocation-weighted pooled variance for the rejection boundary and group-specific variances under the alternative. Include both rejection tails. Solve numerically for the smallest positive gap meeting 80% or 90% power, using the actual sample sizes and an approximately even allocation at the same total. For a new even-allocation test, solve for users per arm and round up. These estimates assume fixed independent samples, one planned primary comparison at α = 0.05 and a stable baseline. [Statsmodels power calculation](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.power_proportions_2indep.html)

| Planning allocation at 588,101 users | Positive MDE, 80% power | Positive MDE, 90% power |
| --- | ---: | ---: |
| Observed 564,577 ad / 23,524 PSA | 0.258 pp | 0.299 pp |
| Near-even 294,051 ad / 294,050 PSA | 0.098 pp | 0.114 pp |

For an illustrative +0.25 pp planning effect, an even split needs 47,065 users per arm at 80% power or 63,006 per arm at 90%. Re-estimate the baseline and define a worthwhile threshold before powering a follow-up. Use a prespecified decision rule if broad rollout requires evidence that effect exceeds that hurdle. These sample sizes power a test against **zero** at the stated alternative. A formal test against a positive hurdle requires a separate calculation. The [executive memo](decision_memo.md) turns these results into a decision.
