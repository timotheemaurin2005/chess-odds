# Keep all 14 factors, shrink them

> **Update, 26 December 2026: the recipe has now been run on the tuning players.** Keeping every factor gave about twice the gain of the |t| > 3 cutoff. Shrinkage and plain least squares could not be told apart. Two things changed from the advice below. Weights now count each player's games by 1/√(number of games), because effects were weaker for very active players. The multiplier `g` came out at about 1.8, not 1. The model has 13 factors, because "unsettled rating" already sits in the ratings model. The conversion stays at 0.04, since `g` absorbs the average draw adjustment. The text below is the research as written before that run.

**Stop dropping factors at |t| > 3. Keep all 14 and shrink each weight by its own noise.** The best paper for this is [Jensen, Kelly and Pedersen (2023)](https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf). Its formula needs only two inputs: the regression weights and their player-clustered covariance matrix. Then fit one multiplier when the weights move into the two-player odds model. For correlations, keep the joint regression, which already handles overlap between factors, and use the clustered covariance for uncertainty. Do not use correlations between weekly payoffs, because 9 weeks cannot support 14 factors. Expect a modest gain: on interim data, shrinkage would cut most weights by 10% to 25%. No source we found applies these methods to a chess factor model, and the full recipe has not yet been run on the project's data.

*Labels used below. **Published**: a result from a cited paper. **Our derivation** and **our simulation**: our own work, not published or peer reviewed. **Interim data**: Chess Odds results on 26 December 2026, from 620 players, 175,303 earlier games and 9 weeks. Descriptive statistics cover 1,030 players. All payoffs are in points per 100 games for one standard deviation of a factor.*

## Six methods to use, in order

| Paper | What it fixes here | Formula | How fully it was read |
|---|---|---|---|
| **1.** [Petersen 2009](https://u.osu.edu/schroeder.9/files/2020/03/PetersenRFS2009clusteringfixedeffectspaneldata.pdf); [Cameron and Miller 2015](https://escholarship.org/content/qt1jq5d0pq/qt1jq5d0pq.pdf) | Many games per player make errors look too small | `V = c (X'X)⁻¹ [Σ_g X_g'û_g û_g'X_g] (X'X)⁻¹`, where g is a player | Relevant sections in full |
| **2.** [Jensen, Kelly and Pedersen 2023](https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf) | The \|t\| > 3 rule drops small real effects and leaves the survivors overstated | `w = τ²(V + τ²I)⁻¹ b̂` | Relevant sections in full. Using the player-clustered V is our adaptation |
| **3.** [Steyerberg et al. 2004](https://zendy.io/title/10.1002/sim.1844) | One-player weights enter the two-player model unchecked | `η = base + g·G`, with g pulled towards 1 | **Abstract only.** The prior on g is our choice |
| **4.** [mecor paper on measurement error](https://arxiv.org/pdf/2102.04791) | Habits measured from few games are noisy | `x̃ = mean + λ(x̄ − mean)`, `λ = σ_b²/(σ_b² + σ_w²/m)` | Relevant sections in full. This per-player version is our derivation |
| **5.** [Bland and Altman 1995](https://pmc.ncbi.nlm.nih.gov/articles/PMC2549010/); [psych::statsBy](https://search.r-project.org/CRAN/refmans/psych/html/statsBy.html) | One correlation mixes player habits with changing form | `R_between = corr(player means)`, `R_within = corr(x − player mean)` | **Bland and Altman not read in full** (search extracts). Software documentation read |
| **6.** [Aronow, Samii and Assenova](https://ar5iv.labs.arxiv.org/html/1312.3398) | Games that share a player are not independent tests | `n²·Var(d̄) = Σ_players S_i² − Σ_pairs P_ij²` | Read through a page-reading tool. Using it to compare forecasts is our suggestion |

## Published evidence favours shrinking over selecting

**A t-stat cutoff answers a different question.** [Harvey, Liu and Zhu (2016)](https://people.duke.edu/~charvey/Research/Published_Papers/P118_and_the_cross.PDF) proposed t > 3 to limit false discoveries among many tested factors. Such corrections raise the bar for a finding, but [do not alter the point estimate](https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf). Keep |t| > 3 as a "strong evidence" badge. Do not use it to decide what enters the forecast.

**Small, spread-out effects suit shrinkage.** [Abadie and Kasy](https://arxiv.org/pdf/1703.10935) find that ridge-type shrinkage does best when effects are spread smoothly around zero. Hard cutoffs win when real effects stand clearly apart from true zeros. [Giannone, Lenza and Primiceri](https://faculty.wcas.northwestern.edu/~gep575/illusion5-1-colors.pdf) studied six economic datasets, and the data usually preferred many predictors plus shrinkage.

**Ridge is the natural cross-check.** [Kozak, Nagel and Santosh (2020)](https://voices.uchicago.edu/stefannagel/files/2020/07/SCS.pdf) use `(Σ + γI)⁻¹ μ̄`. On 50 stock portfolios, forcing factors to zero hurt. Their large gains came from strongly related returns, so expect less here. With independent errors and one common spread, ridge and the recommended method are the same (our derivation, checked numerically). Ridge ignores player clustering, so we prefer the first method.

**Interim data point the same way.** We scored the same players' later games with weights from their earlier games. All 14 factors together had a slope of **1.01** (standard error about 0.15), where 1.00 means the weights carried over in full. The three factors kept today had a slope of 1.02 (0.20). The 14-factor score had the higher t-stat, **6.9 against 5.2**. So the case for shrinkage here is less about fixing overstated weights and more about dropping the cutoff safely.

## How to calculate the weights

### Step 1: run one joint regression

Regress the score (0, 50 or 100) on all 14 standardised factors at once. Include White, own rating and week dummies as controls. Use every training week together. Do not average nine weekly regressions: week dummies already give larger weeks more say. This gives the raw weights `b̂`.

Cluster the errors by player to get `V`. Keep only the 14 × 14 block for the factors, and leave the controls unshrunk. In [Petersen's simulations](https://u.osu.edu/schroeder.9/files/2020/03/PetersenRFS2009clusteringfixedeffectspaneldata.pdf), Fama-MacBeth reported an error of 0.024 when the true one was 0.051, because habits persisted over time. Weekly t-stats are therefore only a cross-check here. With 9 weeks, their 5% cutoff is 2.31, not 1.96.

### Step 2: estimate how large true effects tend to be

Assume true weights are spread around zero with standard deviation `τ`. Choose the `τ` that makes the observed weights most likely, by minimising:

```
log|V + τ²I| + b̂'(V + τ²I)⁻¹ b̂
```

This is the published marginal-likelihood approach, with one spread for all factors. The paper also pools factors by theme. Leave that for later, because 14 weights are too few to estimate several spreads well. Even one `τ` is uncertain, so report results for a range of values.

### Step 3: shrink every weight

```
w     = τ² (V + τ²I)⁻¹ b̂
cov_w = τ²I − τ⁴ (V + τ²I)⁻¹
```

If the errors were uncorrelated, each weight would simply be multiplied by `κ = τ²/(τ² + SE²)`. **Worked example on interim data (our calculation):** ignoring correlated errors, `τ` is about 0.39 points. Losing streak has a raw weight of −0.67 and an error of 0.14, so κ is 0.88 and the weight becomes **−0.59**. Early captures falls from 0.79 to **0.60**, because its error is larger (0.22). These numbers are illustrations. The real run must use the full `V`.

### Step 4: convert units and fit one multiplier

The odds model works in log-odds, not points. It is Davidson's model, a standard way to add draws to Elo, and [Glickman's 2025 chess paper](https://arxiv.org/html/2505.24783v1) supports a draw rate that rises with rating. We read that paper through a page-reading tool, and could not open Davidson's 1970 original.

```
G = 0.04 / (1 − p_draw) × Σ_k w_k (F_k,White − F_k,Black)
η = base + g·G        with penalty (g − 1)² / (2 × 0.5²)
```

The app now uses 0.04 for every game. That is exact only without draws and near even odds. The error is about 4% at the sample's 4.2% draw rate, but 67% at a 40% draw rate (our derivation).

The multiplier `g` is needed because each weight was estimated from one player's side. If opponents tend to share a factor, with correlation ρ, the one-sided weight is too small by a factor of (1 − ρ) (our derivation). Fit `g` on games that were **not** used for the weights. In a [2026 esports preprint](https://arxiv.org/pdf/2609.08060), a two-stage model calibrated on its own training data had a later slope of only 0.68. Steyerberg's abstract also prefers simple recalibration to re-estimating many coefficients.

## How to calculate and use the correlations

**Three matrices are easy to confuse.** The first is the correlation between factor exposures, meaning how often players score high on two factors together. The second is `V`, meaning how the errors in the weights move together. The third is the correlation between weekly payoffs. The first two matter for one forecast. The third is a risk input for a portfolio, as in [MSCI's USE4 model](https://www.top1000funds.com/wp-content/uploads/2011/09/USE4_Methodology_Notes_August_2011.pdf).

**The joint regression already adjusts for exposure correlation.** Do not adjust the weights a second time. Overlap is also mild. On interim data, the largest correlations are −0.64 (last 10 games and below usual rating), 0.60 (early captures and early queen trades), −0.60 (castles often and castles late) and −0.50 (winning and losing streaks). The highest variance inflation factor is **2.0**, where 1 means no overlap. There is no strong case for merging or orthogonalising factors. Group them into families only to make the display easier to read.

**Report exposure correlations in two parts.** Subtract each player's average to get the within-player part, and correlate the averages to get the between-player part. Habits and form behave differently: 58% to 87% of the variation in the six style factors is between players, against 2% to 4% for streaks and last-10 form. Use the between part for style and the within part for form. For ranges, resample whole players at least 400 times, the number [Cameron and Miller](https://escholarship.org/content/qt1jq5d0pq/qt1jq5d0pq.pdf) call adequate in most settings.

**Shrink noisy habits before standardising.** Pull each player's average towards the group average, using `λ` from the table. Here `σ_b²` is the variance between players, `σ_w²` is the variance between one player's games, and `m` is the number of past games used. Published work shows that [noise biases weights](https://arxiv.org/pdf/2102.04791). Do not then divide the weights by reliability: a forecast that uses equally noisy inputs already has the right weight (our derivation). Rest, session length and current streaks are exact facts and need no such step.

**Leave weekly payoff correlations out of the forecast.** USE4 says the number of periods should be well above the number of factors. Here it is 9 against 14. By our calculation, a correlation from 9 points must exceed about 0.67 to pass a 5% test, and about 5 of the 91 pairs would pass by luck. If a chart is wanted, use [Oracle Approximating Shrinkage](https://arxiv.org/pdf/0907.4698) (read in full) and label it as mostly assumption. In our simulation with 15 factors and 9 weeks, it put 67% to 91% of the weight on "no correlation".

**Explain odds with weight × exposure.** For one game, show `w_k × (x_k − average_k)` in log-odds, which adds up exactly. To rank factors overall, use the Shapley share of R² described by [Grömping (2007)](https://prof.bht-berlin.de/fileadmin/prof/groemp/downloads/amstat07mayp139.pdf). Show family totals first, because the split inside a correlated family is partly a convention.

## Our simulations support this, but tests are weak

**Shrinkage beat cutoffs on made-up data (our simulation).** We drew 15 factors 4,000 times with known true effects. The recommended method had the lowest error in all 12 settings. With a weight error of 0.20 and a true spread of 0.40, close to the interim figures, prediction error relative to using no factors was **0.20 for shrinkage, 0.25 for plain regression and 0.58 for |t| > 3**. That case matches the method's own assumptions, which flatters it. With 60% true zeros it still led, at 0.38 against 0.62 and 0.61. With heavy noise and tiny effects, even shrinkage was slightly worse than using no factors.

**One multiplier beat refitting everything (our simulation).** With 2,000 two-player games, refitting all weights was worse than using ratings alone. Weights three times too large also did harm at face value. The multiplier pulled towards 1 helped in every case tried.

**A few thousand games cannot separate good methods.** Detecting a gain of 0.001 in log loss needs about **16,000 independent games**, and 0.003 needs about 5,200 (our derivation, for 80% power). The interim test had 2,363. The factors explain only about 0.11% of one player's results, after White and own rating. So the slope on 2,363 two-player games has a standard error near 0.4 (our estimate). That test cannot tell ridge from the recommended method.

**So choose first and test once.** Fix the method on training weeks, and fit `g` on a middle period. Then score the reserved final-test players one time. Report log loss, which picked the better forecaster more reliably than the alternatives in [Wheatcroft's football study](https://ar5iv.labs.arxiv.org/html/1908.08980) (read through a page-reading tool). Add the slope and errors that allow for shared players. The current three-factor gain of 0.0034 is flattering, because the same later games helped choose the factors.

## What we could not verify

**Two formulas should not be used from this report.** The commonly quoted Shanken correction factor was **not verified**: we read only the [abstract of Shanken (1992)](https://ideas.repec.org/a/oup/rfinst/v5y1992i1p1-33.html). It also addresses a different problem, since player habits are measured directly here and not estimated from factor returns. The quadratic-inverse shrinkage formula of Ledoit and Wolf was **not verified** either. We saw it only as code copied by a page-reading tool, and it is built for much larger problems. We recommend neither.

**Some support is thinner than it looks.** We read only the abstract of [Lewellen (2015)](https://ideas.repec.org/a/now/jnlcfr/104.00000024.html), the usual reference for checking forecasts with a slope. The slope method itself comes from sections we read in full of a [2018 working paper by Han and co-authors](https://aeaweb.org/conference/2019/preliminary/paper/h4YT875s). [Diebold's paper](https://www.nber.org/papers/w18391) on comparing forecasts was seen only as an abstract and search excerpt. Fama and MacBeth (1973) was read only through Petersen. The measurement-error formulas are exact for linear models but approximate for log-odds models, and we did not find the size of that error.

**The factor meanings are also uncertain.** A losing streak and a rating that updates too slowly look almost the same (our derivation). Label that factor "form or rating lag", not "tilt". All weights are associations, not causes.

## Conclusion

The interim numbers change where the effort should go. Overlap between factors is mild and the weights already carry over to later games. The scarce resource is players and test games, not a cleverer correlation matrix. More players will sharpen the style weights. More weeks will eventually make payoff correlations usable, but only when weeks outnumber factors several times over.

The first change is small: return the full clustered covariance from the existing regression, then apply steps 2 and 3. If ridge gives clearly different weights, look for clustering or payoffs that shift over time before trusting either. If the final test shows no gain over ratings, keep the factors as an explanation and use ratings alone for the odds.
