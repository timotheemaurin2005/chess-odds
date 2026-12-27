# Validation of the factor model

**Assessment: share with caveats.** The data and calculations hold up. The gain is real on the tuning players, but most of it comes from what kind of player someone is, not from streaks or timing. Checked on 26 December 2026, before the final test. All figures use tuning players only.

## What was found

1. **High: most of the gain is not about timing.** When each player's own results were shuffled over time, 68% to 73% of the gain survived. Weights learned only from changes within a player gave no gain at all (+0.0003, 95% range −0.0001 to 0.0007). The factors mainly mark players who do better or worse than their rating suggests. They do not show that a losing streak makes someone play worse. The within-player weights are also biased by using a player's own average, so this is strong evidence, not proof.
2. **High: no gain is visible from 1500 up.** There are only 410 such tuning games, so the model may fail there or the sample may be too small to tell.
3. **Medium: the gain is smaller in blitz.** Its range includes zero.
4. **Medium: the tuning result is flattering.** The same players helped choose the method. The final test exists for this reason.

## Gain by group

Change in log loss against ratings alone. Negative is better. Ranges are simple ones that ignore shared players.

| Group | Games | Change |
|---|---|---|
| Under 600 | 1,016 | −0.013 ± 0.008 |
| 600 to 899 | 1,108 | −0.010 ± 0.007 |
| 900 to 1199 | 1,129 | −0.004 ± 0.007 |
| 1200 to 1499 | 644 | −0.011 ± 0.008 |
| 1500 to 1799 | 280 | 0.000 ± 0.011 |
| 1800 to 2099 | 94 | −0.002 ± 0.018 |
| 2100 and above | 36 | +0.007 ± 0.033 |
| Rapid | 2,237 | −0.011 ± 0.005 |
| Blitz | 1,432 | −0.003 ± 0.006 |
| Bullet | 638 | −0.012 ± 0.008 |

The final test gives every rating band equal weight. If these figures held, its gain would be about 0.005, not 0.008. That makes it a harder test than the tuning sample. The pass mark is not changed.

## Checks that passed

- **Two views of one game agree.** In 8,474 games seen from both players, scores, colours and ratings match every time.
- **Pre-game ratings are rebuilt correctly.** Winners gained rating in 99.8% of games and losers lost it in 97.6%.
- **No duplicates or double counting.** 4,567 target games became 4,307 matchups. The other 260 had a player with no earlier rating. White's average score was similar in both groups (0.524 and 0.535).
- **The headline recomputes with separate code.** Log loss is 0.85600 for ratings and 0.84771 with factors. The range is −0.0120 to −0.0046 when either player can link two games.
- **Nothing is found in noise.** With results shuffled across all players, or factors swapped between games, the gain was between −0.00002 and +0.0003, never better than ratings.
- **The odds are well calibrated.** Predicted and actual scores stay within 0.03 in every tenth of the games, and the slope is 0.96. Predicted and actual draws are both 5.2%.
- **Retraining from scratch gives the same model.**

## Caveats to state wherever the result appears

- The effects are links, not causes.
- The gain is small: knowing the ratings lowers log loss from 0.861 to 0.856, and the factors take it to 0.848. Most of a result cannot be predicted.
- Players come from country lists and their opponents, not a random sample. Closed accounts are missing.

## Update, 27 December 2026: final test result

The factors did not pass. On 4,738 games from new players the log loss change was −0.0026 (95% range −0.0059 to +0.0007), so the gain on tuning players was not confirmed. The app and extension use ratings only.
