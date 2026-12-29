# Chess Odds

**Who wins before the first move?** Give it two chess.com ratings or usernames and it returns your chance of a win, draw or loss, and the rating points at stake. It also tests whether streaks and style matter beyond rating.

> **Result: ratings are hard to beat.** I built a 13-factor model of streaks, form, style and openings. It looked good on the players used to build it. On 4,738 games from new players it **did not reliably beat ratings alone**, so the app and extension use ratings only. The model and pass mark were committed before the test, and it was run once.

**[Open the app](https://timotheemaurin2005-chess-odds-app-ilyyic.streamlit.app/)**. It may take a moment to wake up.

## Run it

```bash
uv sync
uv run python -m chessodds.fetch 1006    # tuning players; resumable, about 4 hours
uv run python -m chessodds.model         # trains, tests, writes docs/results.json
uv run python -m analysis.factors        # factor model; run after chessodds.model
uv run python -m analysis.penalties      # compares L1, L2 and elastic net
uv run python -m analysis.personal       # weights that vary by player
uv run python -m analysis.attribution    # factor profit and loss, idiosyncratic risk
uv run python -m analysis.streaks        # writes docs/streaks.json and the chart
uv run streamlit run app.py
```

Tests: `uv run pytest`

## Browser extension

A small overlay that shows what your odds and the points at stake were, next to your rating on a finished chess.com game. It works in Chrome, Edge and Brave.

1. Download this project.
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Click **Load unpacked** and choose the `extension` folder.

It reads the two ratings, the time control and the colours already on the page. It looks up how settled each rating is in chess.com's public API, sends nothing anywhere else, collects nothing, and gives no help with moves.

Nothing appears during a game, because chess.com has not said whether that is allowed. Compatible with Chess.com; not affiliated with or endorsed by it.

## How it works

- **Data.** Public chess.com games from October to December 2026. Players are sampled from 12 countries, with no rating band allowed to dominate. Requests go one at a time. Usernames are stored only as salted hashes once a player has been fetched, and no game data is published.
- **The trap.** chess.com lists each player's rating *after* the game, so a model fed those numbers can read the result from its own inputs. Ratings here are rebuilt from each player's previous game, and tests check that changing a game's result or any later game leaves its inputs unchanged.
- **Models.** The Elo formula, then a ratings-only model (Davidson's version of Elo, which adds draws), then the factor model below.
- **Rating at stake.** Elo's formula scaled by how quickly your rating moves. chess.com publishes each rating's uncertainty (RD), and real changes follow Glicko's formula with a floor of about 16. A brand new account can move 7 times more than a settled one.
- **New accounts.** The odds lean less on the rating gap when either rating is unsettled, by an amount fitted to real games.
- **Prediction sets.** Split conformal prediction gives a set of results that contains the real one about 90% of the time.
- **Streaks.** Players are compared with themselves. The baseline shuffles each player's own results, which removes the bias that makes streaks look meaningful in short records.

## A factor model of chess

Results are split into factors the way a multi-asset model splits returns. Ratings are the market. Streaks and recent form are momentum, playing below your usual rating is value, rest and session length are liquidity, early captures or long games are style, and results in your usual openings are the fifth family.

1. **Exposures.** Each factor is measured from a player's earlier games only.
2. **Weights.** Scores are regressed on all 13 factors at once, with week dummies and errors clustered by player. Each player's games are weighted by 1/√(number of games), so a few very active players do not set every weight.
3. **Shrinkage.** Every factor stays in. Noisy weights are pulled towards zero with empirical Bayes, following [Jensen, Kelly and Pedersen (2023)](<reports/Chess factor weights and correlations.md>). A cutoff at t > 3 gave about half the gain.
4. **Two players.** The odds use one player's factor score minus the other's, times one fitted multiplier.
5. **Breakdown.** `chessodds.odds.breakdown` splits the odds into points per 100 games for each factor, and the parts add up exactly. The app and extension keep this switched off because the factors did not pass.

### The final test: not passed

| | Log loss change | 95% range | Verdict |
|---|---|---|---|
| Factors against ratings only | −0.0026 | −0.0059 to +0.0007 | Not passed |
| Personal weights against shared weights | −0.0006 | −0.0034 to +0.0021 | Not passed |

Lower is better. The ratings-only log loss was 0.8299. The factors leaned the right way, but the range includes zero, so the gain could be chance. The test cannot rule out a small real gain. It does rule out one as large as the 0.008 seen while building the model, which is about three times what new players showed.

| Rating band | Games | Change | 95% range |
|---|---|---|---|
| Under 600 | 585 | −0.0116 | −0.0215 to −0.0016 |
| 600 to 899 | 634 | −0.0051 | −0.0152 to +0.0049 |
| 900 to 1199 | 622 | −0.0021 | −0.0114 to +0.0071 |
| 1200 to 1499 | 696 | +0.0067 | −0.0019 to +0.0153 |
| 1500 to 1799 | 730 | −0.0042 | −0.0118 to +0.0035 |
| 1800 to 2099 | 741 | −0.0014 | −0.0097 to +0.0069 |
| 2100 and above | 730 | −0.0022 | −0.0101 to +0.0058 |

Players under 600 show the clearest gain. That is a lead for a new test, not a finding: it is the best of seven bands, and the pass mark did not cover it. The 90% prediction sets held up on new players, containing the real result 89% of the time.

#### Rules set before the test

The model was tuned on the first 1,006 sampled players. The final test used new players, with the same number from each of seven rating bands (under 600 to 2100 and above). No tuning player or tuning opponent could appear. GitHub's servers collected the games, ran `analysis/final_test.py` once, returned summary numbers and discarded the games. The model and this pass mark were committed before any of those games were scored:

- **Measure:** log loss of the factor model minus log loss of the ratings-only model.
- **Pass:** the whole 95% range is below zero, treating games that share a player as related.
- **Size:** 150 players per band, up to five games each. If time runs out, at least 2,000 games are needed or the test does not run.
- **Second question:** if the factors pass, do personal weights beat shared ones? Same rule: the whole 95% range must be below zero.
- **Fail:** that becomes the headline, and the app goes back to ratings only.

### What the tuning players showed

Everything from here to Limits comes from the players used to build the model. The final test did not confirm it.

Log loss fell from 0.856 to 0.848 in cross-validation (difference −0.008, 95% range −0.012 to −0.005). This was flattering, because the same players helped choose the method.

**What drives it.** About 70% of the gain survives when each player's results are shuffled over time. So the factors mostly mark players who are better or worse than their rating suggests. They are not evidence that streaks change how someone plays. See the [validation report](reports/Validation.md).

### Profit and loss by factor

Each factor is treated like a trade. It leans towards one player before the game, every lean carries the same risk, and it earns points when the result beats the odds from ratings alone.

![Factor profit and loss](docs/factor_pnl.png)

Streaks, value, early captures, castling and opening results earned points on the tuning players. Session length and recent form did not.

### Idiosyncratic risk

A result splits like a stock's return.

| Part | Like | Share of variance |
|---|---|---|
| Ratings and colour | Market | 0.9% |
| 13 factors | Systematic factors | 1.5% |
| Everything else | Idiosyncratic risk | 97.5% |

Ratings explain little because chess.com pairs players of similar strength. Idiosyncratic risk is about ±48 points per 100 on a single game, which is almost exactly what the odds themselves imply (48.0 for both). So the model shows no sign of missing a large effect, although this part can still hide skill it does not measure. It averages out: a one standard deviation lean on all factors earns about 6 points per 100 games, so it takes roughly 250 games to tell that edge from chance.

### Should weights differ by player?

Splitting players into four playing styles gave almost the same weights in each and no clear gain. Fully separate weights per player would be noise, because a typical player has about 170 games. The middle way is partial pooling (`chessodds/personal.py`): everyone starts from the shared weights and moves as far as their own games, and their own factor covariance matrix, justify.

On tuning players this lowers log loss by a further 0.0018 (95% range −0.0034 to −0.0002). Giving each player someone else's personal weights made the odds worse. It was the best of seven variants tried, so it became the second question in the final test. It did not hold up there, and the app does not use it.

### Does more regularisation help?

The shrinkage above is already an L2 (ridge) penalty, adjusted for how noisy each factor is. `analysis/penalties.py` compares it with plain L1, L2 and elastic net on the 13 factors, and on 143 terms that add pairs, curves, time control and rating. Differences are in log loss against the current model, and negative is better.

| Penalty | 13 factors | 143 terms |
|---|---|---|
| No penalty | -0.0001 (-0.0006 to +0.0003) | +0.0001 (-0.0032 to +0.0033) |
| L2 (ridge) | -0.0003 (-0.0006 to +0.0001) | +0.0002 (-0.0025 to +0.0029) |
| L1 (lasso) | -0.0002 (-0.0006 to +0.0003) | +0.0007 (-0.0019 to +0.0032) |
| Elastic net | -0.0002 (-0.0006 to +0.0001) | +0.0007 (-0.0019 to +0.0033) |

Every range includes zero, so the simpler model stays. Penalties did help the 143-term version on one player's later games, but not on the odds for two players. Background: [research report](<reports/Chess factor weight regularisation.md>).

![What each factor is worth](docs/factor_payoffs.png)

## Limits

- The factor weights and profit and loss come from players who also helped choose the method, and the final test did not confirm them.
- On tuning players, no gain is visible from 1500 up, where there are only 410 games.
- Factors matter less for very active players than for occasional ones. The model uses one average weight.
- Factor payoffs are associations. Capturing early does not necessarily win games.
- Matchmaking pairs similar ratings, so odds for large gaps rest on few games.
- The 90% figure is an average. It can be lower for some groups, draws above all, and it assumes future games resemble past ones.
- The streak study shows association, not cause: players choose when to stop.
- Country lists are not a random sample of players. Strong players are rare on them, so the final test found many of its players rated 1200 and above among opponents met along the way. That favours active players.
- Few tuning players were strong: 31 of 1,006 were rated 1800 or above.
- Only chess.com bullet, blitz and rapid ratings are supported. Lichess and FIDE ratings are on different scales.

## Credits

The chessboard in the app runs on [Hairline](https://github.com/lucasmarkes/hairline) by Lucas Marques (MIT, licence in `board/`).
