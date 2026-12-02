# Decision memo · Ad versus PSA

**To** · Marketing leadership  
**Decision** · Hold broad rollout. Audit the campaign’s assignment and measurement records. Run a confirmatory test if those records cannot establish a credible comparison.

## What we observed

Among 588,101 recorded users, 2.555% of the ad group purchased (14,423 of 564,577), compared with 1.785% of the PSA group (420 of 23,524). That is **+0.769 percentage points** (95% CI **+0.587 to +0.936**) or **76.9 more purchasers per 10,000 users** at the two observed rates. Relative lift was **+43.1%**. The pooled two-sided test gave **p = 1.71 × 10⁻¹³**. Bootstrap and exact-test checks support the same direction. Excluding the highest impression counts still produced a positive gap. [Primary results](../results/primary.json) · [Sensitivity results](../results/sensitivity.csv)

## Why the rollout decision remains open

The public extract gives an observed 96% ad / 4% PSA split. The target split and how users were assigned are undocumented, so sample ratio mismatch cannot be assessed. Eligibility, conversion timing, stopping rules and delivery logs are also unavailable. The conversion comparison is precise under an independent-user model. Establishing that the ad caused the gap requires stronger design evidence. Campaign cost, purchase margin and a business-defined conversion hurdle are unavailable, leaving profitability unassessed.

The largest conversion gap appears among users with 51+ impressions. Impression count is measured during the campaign and may reflect engagement or multiple paths to exposure. Use this finding to formulate a test of frequency. The case for changing frequency caps depends on the results of that test.

## What would change the decision

1. Recover the allocation plan, assignment log and conversion window. Reconcile eligible users to recorded groups, check delivery and measurement consistency, and compare observed assignments with the documented allocation using a design-appropriate check.
2. If those records are unavailable or raise material issues, randomize eligible users to ad or PSA with a documented allocation, consistent measurement windows and a fixed stopping rule. Track all assigned users. Agree on the minimum worthwhile lift and guardrails such as incremental spend and user experience before enrollment.
3. As an illustration, with a 1.785% PSA baseline and an even split, 47,065 users per arm gives 80% power to reject a zero difference when the true lift is +0.25 pp. Use the agreed baseline, threshold and decision rule to size the actual test. Consider staged rollout once the design is credible, the interval supports a meaningful gain, and campaign economics and guardrails support expansion. [Planning scenarios](../results/future_sample_sizes.csv)
