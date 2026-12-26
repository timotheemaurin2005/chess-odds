# Keep the ridge penalty already running

**Keep the current model: it is already an L2 (ridge) penalty, and nothing we tried clearly beat it on the two-player odds.** The current empirical Bayes shrinkage is a form of ridge that also allows for many games coming from the same player. On the project's tuning players, plain ridge, lasso, elastic net and no penalty at all gave the same two-player log loss within the margin of error. Lasso and elastic net were slightly worse on one-player games. Adding 130 squares, interactions and similar terms made penalties useful on one-player games, but did not improve the odds. If a penalty strength must be tuned, use cross-validation that keeps each player's games together, and take the strength with the lowest error. One promising design is untested: putting the penalty on the factors directly inside the two-player model.

*Labels. **Project result**: measured on Chess Odds tuning players, not on the locked final test. **Published**: from a cited paper. **Our derivation** and **our simulation**: our own work, not peer reviewed. Ranges are 95%, from resampling whole players.*

## No penalty clearly wins on the odds

**Project results, 13 factors.** "Later-games gain" is the drop in squared error against using no factors, in points per 100 games, squared. It uses later games of left-out players, and higher is better. The log loss column compares the two-player odds with the current model, and lower is better. A range that includes zero is a tie.

| Method | Later-games gain | Gain vs current (range) | Log loss vs current (range) | Factors kept |
|---|---|---|---|---|
| **Current model** | 4.33 | – | – | 13 |
| No penalty | 4.48 | −0.47 to 0.69 | −0.00013 (−0.0006 to 0.0003) | 13 |
| L2 (ridge) | 4.17 | −0.38 to 0.02 | −0.00026 (−0.0006 to 0.0001) | 13 |
| L1 (lasso) | 3.99 | **−0.69 to −0.05** | −0.00018 (−0.0006 to 0.0003) | 12 |
| Elastic net (half L1, half L2) | 3.99 | **−0.63 to −0.10** | −0.00024 (−0.0006 to 0.0001) | 12 |

**The choice of penalty is a small lever.** The factors improve log loss by about 0.0083 over ratings alone. The ranges suggest that no 13-factor alternative improves on the current model by more than about 0.0006. Lasso dropped only one factor, so there is little sign that many are useless.

**Project results, 143 terms.** These are the 13 factors, their squares and pairs, and how each factor changes with time control and rating.

| Method | Later-games gain | Gain vs current (range) | Log loss vs current (range) | Terms kept |
|---|---|---|---|---|
| Current model (13 factors) | 4.33 | – | – | 13 |
| No penalty | 3.32 | −3.25 to 1.52 | +0.00008 (−0.0032 to 0.0033) | 143 |
| L2 (ridge) | 6.21 | **0.50 to 3.49** | +0.00020 (−0.0025 to 0.0029) | 143 |
| L1 (lasso) | 6.29 | **0.42 to 3.92** | +0.00072 (−0.0019 to 0.0032) | 71 |
| Elastic net | 6.17 | **0.41 to 3.64** | +0.00067 (−0.0019 to 0.0033) | 85 |

**Here a penalty matters, but its shape does not.** Any of the three penalties turned a noisy 143-term model into one that beat the current model on one-player games. That gain did not reach the odds. But the ranges are over five times wider than with 13 factors, so a real benefit or harm could be hidden.

**A one-off side test covered three more variants on the 13 factors.** It is not in the project's saved results. Log loss against the current model was −0.00028 for group lasso (−0.0007 to 0.0001) and −0.00006 for adaptive lasso (−0.0005 to 0.0004). Both are ties. Lasso with the one-standard-error rule, which picks a stronger penalty on purpose, was +0.00086 (−0.0001 to 0.0020). Its later-games gain fell from about 4.3 to 2.7.

## The current model is ridge with player-aware noise

**The two methods share one formula (our derivation).** Let `b` be the unpenalised weights, `V` their covariance clustered by player, and `τ` the typical size of a true effect. The current weights are:

```
w = τ² (V + τ²I)⁻¹ b
which minimises  (w − b)' V⁻¹ (w − b) + ‖w‖² / τ²
```

The last term is an L2 penalty. This matches the published result that ridge is the average belief about the weights under a normal prior centred on zero ([Hoerl and Kennard 1970](https://homepages.math.uic.edu/~lreyzin/papers/ridge.pdf)). The recipe follows [Jensen, Kelly and Pedersen (2023)](https://research-api.cbs.dk/ws/portalfiles/portal/95651880/theis_ingerslev_jensen_et_al_is_there_a_replication_crisis_in_finance_publishersversion.pdf). Using the player-clustered `V` is our adaptation.

**The difference is which weights shrink most.** Textbook ridge assumes independent errors. The current model also sees that some weights are noisier because one player's games are related. A playing habit barely changes within a player, so its real sample is closer to the number of players than of games. The current model shrinks such factors more. A paper on misspecified models supports using this kind of covariance ([Müller 2013](https://econometricsociety.org/publications/econometrica/2013/09/01/risk-bayesian-inference-misspecified-models-and-sandwich)), but we read **only its abstract**.

**Two practical points follow.** Do not add a second L2 penalty on top, because that shrinks twice. And treat `τ` as uncertain: it is estimated from 13 numbers, so its error is at least about 39% (our derivation). Ridge tuned by cross-validation is a useful check, and here the two agree on the odds.

## Published evidence favours L2 for many small effects

| Penalty | What it does | Best suited to | Verdict here |
|---|---|---|---|
| **L2 (ridge)** | Shrinks all weights, drops none | Many small real effects | **Default, already in use** |
| **L1 (lasso)** | Shrinks and drops | Some true zeros | Diagnostic only |
| **Elastic net** | Mixes the two | Unsure which applies, or strong overlap | Reasonable hedge, no gain found |
| **Group lasso** | Keeps or drops whole families | Entire families are useless | Tie in the side test |
| **Adaptive lasso** | Penalises small first estimates more | A few strong effects | Tie in the side test |

**Theory and simulations agree on the pattern.** [Tibshirani's original lasso paper](https://ledaliang.github.io/journalclub/_static/tibshirani/tibshirani.pdf) found ridge best "by a good margin" when there are many small effects. [Abadie and Kasy](https://arxiv.org/pdf/1703.10935v1.pdf) recommend ridge when there is no reason to expect many true zeros. In the [elastic net paper](https://hastie.su.domains/Papers/elasticnet.pdf), with eight equally small effects, median test error was 2.84 for ridge and 3.87 for lasso. With only three real effects, the order reversed: 4.49 against 3.06.

**Factor investing tells the same story.** For 50 known anomalies, [Kozak, Nagel and Santosh (2020)](https://voices.uchicago.edu/stefannagel/2017/06/06/new-paper-shrinking-the-cross-section/) found the data wanted strong L2 shrinkage and "essentially no sparsity". [Gu, Kelly and Xiu (2020)](https://dachxiu.chicagobooth.edu/download/ML.pdf) show why penalties matter in large models. With 920 features, monthly out-of-sample R² was −3.46% for plain regression and 0.11% for elastic net. Yet elastic net did not beat a regression on three pre-chosen features. Our 143-term result has a similar shape.

**A dropped factor is not a disproved factor.** [Feng, Giglio and Xiu (2020)](https://dachxiu.chicagobooth.edu/download/ZOO.pdf) reran lasso on the same data with 200 random fold splits. Only one of 135 factors was chosen more than 70% of the time. So the factor lasso dropped here is not proven useless.

**Group and adaptive penalties need structure we lack.** The [sparse group lasso paper](https://hastie.su.domains/Papers/SGLpaper.pdf) says dropping whole groups often does not help when there are only a few large ones. We have just five families. Adaptive lasso builds its penalty from the first noisy estimates, and [Zou (2006)](https://www.uio.no/studier/emner/matnat/math/STK-IN4300/h26/slides/zou_2006.pdf) found plain lasso better when the signal is weak.

**Sports evidence is thinner.** In an [NFL study](https://arxiv.org/pdf/1301.2954), a penalty on team strengths cut mean held-out loss from 139.9 to 117.2. Chess ratings already do that job, so expect less from factor weights. We found no paper comparing these penalties on shared factors in a win-draw-loss model.

## Tune with whole players, and take the minimum

**Splitting one player's games across folds gives a penalty that is too weak.** Shared noise then looks like signal. [Hansen (2025)](https://economics.princeton.edu/wp-content/uploads/2025/01/jackknife.pdf) shows this for choosing among plain regressions, not for lasso or ridge. In one design with very strong within-group correlation, error relative to the best model was 11.69 for ordinary folds and 1.44 for whole-group folds. With mild correlation the two were nearly equal.

**Our recipe has five steps.** First, split training players into 5 to 10 folds of whole players, balanced by weight. Second, inside each fold, remove the controls and week effects, put factors on one scale, then fit. Third, score left-out players with the same game weights used in fitting. Fourth, choose the strength with the lowest average error. Fifth, check that choice on later games of left-out players. The project run broadly did this with five folds. It did not balance them, and it set one scale and re-estimated the controls outside the strict fold split.

**Use the minimum, not the default one-standard-error rule.** [Chen and Yang (2021)](https://www.mdpi.com/2571-905X/4/4/51), read through a page-reading tool, find that the minimum tends to win for prediction and the stricter rule for finding the true set. Clustering makes the stricter rule worse, because players differ far more from each other than penalties do. In our simulation it threw away most of lasso's signal, and the side test points the same way.

**Alternatives to cross-validation are checks, not replacements.** A [cluster-lasso formula](https://ar5iv.labs.arxiv.org/html/1411.6507), also read through a page-reading tool, sets the penalty directly and allows for repeated players. With 13 factors, one would survive only with a t-stat above roughly 3.6 (our derivation), which is too strict for forecasting. Textbook AIC, BIC and generalised cross-validation treat games as independent, so they will usually penalise too little here.

**Do not put ordinary confidence intervals on penalised weights.** Shrinkage adds bias on purpose, and the usual error does not show it ([R `penalized` documentation](https://cran.r-project.org/web/packages/penalized/vignettes/penalized.pdf)). Show unpenalised weights with player-clustered ranges next to the shrunken weights.

## The untested option is a direct penalty

**The current design has two stages.** It fits weights on one-player games, then fits one multiplier in the odds model. That multiplier resizes all weights together. If factors did not overlap, it could undo a ridge penalty completely (our derivation). In practice they overlap mildly, and our multiplier is itself pulled towards 1. This helps explain why different penalties give nearly the same odds.

**Our research suggests penalising the factors directly inside the two-player model.** Ratings and the draw terms would stay unpenalised, and the strength would be tuned on log loss. This targets the outcome that matters. **We did not test it.** There are only 4,307 two-player tuning games, against roughly 296,000 one-player games. A safer version would pull the direct weights towards the current ones, not towards zero.

**Other limits affect how firmly to read the results.** The strengths were tuned on one-player error, not on the odds. Elastic net used a fixed half-and-half mix, so a tuned mix could do slightly better. The two-player ranges resample the sampled players, but do not fully allow for shared opponents. We compared many methods, so a narrow win would need confirming. [Riley et al. (2021)](https://pmc.ncbi.nlm.nih.gov/articles/PMC8026952), **read only as a search extract**, says penalty strengths are poorly estimated in small samples and methods converge in large ones.

## Conclusion

The gap between one-player and two-player results matters more than the choice of L1 or L2. More two-player games would do the most to explain it. They would narrow the 143-term ranges and make a direct penalty worth testing. Until then, keep the locked final test out of the choice of penalty.
