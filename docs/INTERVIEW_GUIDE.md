# Interview guide

## Thirty-second pitch
"ImpactLens tells a utility whether its energy campaigns really cut consumption. Raw before-and-after
figures are distorted by weather, so I compare participants with non-participants using
Difference-in-Differences, test significance, and separate real effects from commercially meaningful
ones. It runs on PostgreSQL, FastAPI and React, with synthetic data whose true effects I planted so I
could check the method recovers them."

## Business value
Rebates and programmes cost money. This shows which ones reduce demand, by how much, with what
certainty, and for whom, so budget can move from weak campaigns to strong ones and targeting can improve.

## Concepts to understand
| Concept | What to be able to say |
|---|---|
| Counterfactual | What participants would have used without the campaign; the control group estimates its change. |
| Difference-in-Differences | Subtracting the control change removes shared effects such as season. Equals the interaction term in `y ~ treated + post + treated:post`. |
| Parallel trends | The key assumption. Checked with pre-period slopes, but it cannot be proven. |
| Selection bias | Volunteers differ. DiD removes fixed differences, not differences in how they would have changed. |
| p-value | How surprising the data would be if there were no effect. Not the probability the campaign works. |
| Confidence interval | The range of effects compatible with the data; more useful than p alone. |
| Practical significance | A tiny saving can be "significant" with enough customers yet not worth funding. |
| Welch vs paired test | Welch compares two independent groups; paired compares the same customers twice. |
| Multiple testing | Five campaigns give five chances of a false positive; Holm correction controls that. |
| K-Means and scaling | Distance-based, so features must be standardised or kWh would dominate household size. |
| Silhouette score | Cluster separation from -1 to 1. Here about 0.27: modest, and worth saying so. |
| Circularity | Response is a clustering input, so it cannot be used to prove one cluster responds more. |
| Normalisation | Each fact stored once; averages are derived. |
| Parameterised SQL | Prevents injection; the filters are bound values. |
| REST and Pydantic | Typed contracts, automatic validation and documentation; meaningful status codes. |
| React data flow | Filters live in the URL; a custom hook fetches and aborts stale requests. |

## Likely questions
**Why not just before and after?** Season. In the conservation campaign usage rose 1.3% although the campaign saved 4.4%.

**How do you know the method is right?** Planted effects are recovered, hand-computed cases pass, DiD matches
a least-squares regression, and the values match a separate pure-SQL calculation.

**What would you change with real data?** Randomise or match, add weather, use several years, check for
households moving, and add cost per kWh.

**Why does the ranking use the lower confidence bound?** So a small noisy campaign with a large percentage cannot win.

Before presenting this, read the analytics modules and make sure you can explain each function in your own words.
