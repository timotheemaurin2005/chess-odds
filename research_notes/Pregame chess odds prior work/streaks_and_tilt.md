# Streaks, tilt, momentum, fatigue and breaks in chess

Evidence labels: **[PR]** peer-reviewed, **[PP]** preprint/working paper, **[BLOG]** blog, company page or GitHub analysis. "Abstract only" and "secondary" mark sources not read in full. "Points" means score per 100 games (win 1, draw 0.5). Near an even game, 7 Elo is about 1 point per 100 (own arithmetic from the Elo curve).

## What do published or serious public analyses find about streaks, tilt or momentum in chess?

### Takeaway
Results are serially correlated, but once ratings and pairings are controlled the next-game effect is small: roughly 0 to -1 point after one to four losses and about -1.5 to -2.5 after five or more. The strongest causal study (about 241 million chess.com games) finds no effect of winning or losing on the next game. The Chess Odds numbers agree in size with the best public observational analysis.

### Cited Findings

**Closest match to Chess Odds: same platform, causal design**
- **[PR, abstract + replication README + blog summary; article body paywalled]** Poignant (2026), "Tilting at Windmills: Evidence on Momentum and Hot Hands", *The Economic Journal*. Almost a quarter billion online games. Performance is serially correlated, but players given a small random advantage in one game have no advantage in the next; the null is described as precisely estimated. — [Economic Journal](https://academic.oup.com/ej/advance-article/doi/10.1093/ej/ueag144/9032391)
- Secondary figures: about 241 million games, about 403k chess.com users, controls up to 10 minutes per player. Getting White raised win probability by about 3.5 percentage points in that game, with no carry-over. Recent winners were about 1.5 points more likely to win the next game (a correlation). The conclusion reportedly held for longer streaks and across rating brackets. No standard errors are given there. — [chess.com member blog](https://www.chess.com/blog/MarceloMonclaro/does-winning-make-you-play-better-what-241-million-chess-com-games-reveal)
- The replication data are public: one row per game, September to December 2022, with pre-game ratings of both players, sequence position, a last-game-of-sequence flag, and the win and colour of the previous five games. Usernames are removed. It was collected through the chess.com public API with chess.com's permission. — [Zenodo, CC-BY-4.0, 12.6 GB](https://zenodo.org/records/23976467); [README](https://zenodo.org/records/23976467/files/README.pdf)

**Closest match in method: residual against rating expectation**
- **[BLOG, open code]** FlawChess (Imfeld, September 2026). 2,670,215 rated Lichess games, 4,487 players; 939,376 games in the controlled streak sample. — [technical report](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md); [story](https://stories.flawchess.com/tilt/)

| Streak before the game | FlawChess, points vs expected [95% CI] | Chess Odds, brief (202k games) | Chess Odds, file on disk (238,768 games, 609 players) |
|---|---|---|---|
| 1 loss | -0.2 [-0.4, -0.1] | -0.6 | -0.62 |
| 2 losses | -0.8 [-1.0, -0.4] | 0 | -0.13 |
| 3 losses | -0.5 [-1.1, 0.0] | -0.9 | -0.87 |
| 4 losses | -0.5 [-1.3, +0.2] | -1.8 | -1.22 |
| 5 losses | -1.6 [-2.9, -0.4] | -2.3 (5+) | -2.39 (5+) |
| 6+ losses | -2.0 [-3.6, -0.4] | in 5+ | in 5+ |
| 6+ wins | +1.7 [+0.4, +2.9] | not in brief | 3+ wins, controlled: +0.55 (p = 0.07) |

  Third-column source: local file `docs/streaks.json`, written 26 December 2026 11:24. It is newer than the brief. Its controlled 3+ loss effect is **-1.36, not -1.6**; quick replays -1.15, after a break -1.57. It is not a public source, and the numbers were still changing.

- In the same report, a within-player model gives -2.3 [-4.0, -0.6] after 6+ losses *relative to the game after one loss*. Replacing player intercepts with player-by-quarter intercepts moves contrasts by at most 0.2 points. — [technical report, section 2d](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- Uncontrolled, the score is 43.4% after 6+ losses and 65.4% after 6+ wins. The controls reduce this to 48.3% and 52.7%. — [technical report, section 1](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)

**Other chess studies**
- **[PR]** Gee, Seese, Curley and Ward, hierarchical Bayesian model of Lichess bullet and blitz, players from 1700 to grandmaster; for example 590,253 bullet games by 36 players rated 1700-1900. The cohort-level effect is near zero. Going from a previous loss to a previous win changes individual win probability by about -0.02 to +0.03, and most intervals include or nearly include zero. A 10-game window gives similar results. — [arXiv 2503.21713](https://arxiv.org/html/2503.21713v2); [journal version, JQAS](https://doi.org/10.1515/jqas-2025-0035)
- **[PR]** Chowdhary, Iacopini and Battiston (2023), *Scientific Reports*. 123 million Lichess blitz games, 0.98 million players, 2013-2016. Real streaks are longer than in shuffled sequences, cold streaks typically longer than hot ones, and weaker players have longer hot streaks. The main text gives no effect size on the next game's score. — [PMC9902564](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/)
- **[PR]** Kalwij, *JRSS Series A*. Over the board: 5,815 Tata Steel games, 285 players, 66 editions, 1955-2024. The naive momentum estimate is .044 (SE .003); with controls .010 (.004); with the preferred instrument -.003 (.009). No effect of the previous game's outcome either. — [JRSS A](https://academic.oup.com/jrsssa/article/189/3/1325/8172167)
- **[PP, abstract via search only; page blocked]** Tubul and Heller (2026), 26 official tournaments. No hot hand but a bounce-back: about +0.026 expected score for a player who lost the previous round against one who won it. Smaller and imprecise in women's events. — [SSRN 6876252](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6876252)
- **[Report commissioned by chess.com]** Rosenthal (2024). 57,421 games by one top player. Autocorrelations of actual minus expected score are "extremely close to zero" at every lag shown. — [report](https://probability.ca/streaks). A later version appeared in *Harvard Data Science Review* 7.2 (not read).
- **[BLOG, code]** Breyten. 11,348,506 Lichess games from April 2017; 9.4 million player-games in the analysis. After a loss versus after a win: -7 Elo (-7.4 to -6.4), about -1 point. After 1/2/3/4 losses: -6/-7/-8/-12 Elo. After 5+: -24 Elo (-26.6 to -21.5), about -3.4 points. The author's honest range for one loss is 4 to 7 Elo. — [GitHub](https://github.com/romanbreyten/chess-tilt)
- **[BLOG, company]** Chessiverse (December 2026). 56,475 games against bots. After three straight losses: -1.9 (restart under 1 minute, 4,233 games), +1.0 (1-10 minutes, 727 games), -2.1 (over 10 minutes, 1,785 games). — [Chessiverse](https://chessiverse.com/research/chess-tilt-losing-streaks)
- **[Student poster]** Amarnath and Raju, 80 million Lichess games: the prior result matters but depends on expertise. No effect size found in the text read. — [IIIT Hyderabad](https://iiithf.github.io/rnd-showcase-2021/CogSci/15.%20How%20does%20practice%20impact%20performance%20on%20complex%20problem%20solving%20Task%20-%20-%20Empirical%20Findings%20and%20Modelling%20using%20chess%20as%20behavior%20model%20and%20implications%20for%20the%20classroom.pdf)
- **[BLOG, secondary]** Two uncontrolled analyses show far larger effects: Devine (~1 million Lichess games), about 6 points from the previous result, still visible seven games back; chessanalysis.co, 39.1% after five losses versus 58.1% after five wins at 1200-1400. — both as summarised in [FlawChess literature notes](https://raw.githubusercontent.com/flawchess/flawchess/main/analysis/tilt_study/FINDINGS.md)

**Tilt inside a game (a different question)**
- **[PR, abstract only]** Adhikari, Anatolyev and Dagaev (2023), *IEEE Transactions on Games*: top players' small inaccuracies are followed by weaker play; larger mistakes have a smaller effect in the same direction. Another version of the abstract says serious blunders make players more disciplined, so the blunder result should be checked in the final paper. — [author page](https://pages.nes.ru/sanatoly/Papers/TiltChess.htm)
- **[PP, abstract only]** Lesche and Hagemann (2026), over one million online games: players slow down after an error and accuracy falls by roughly 20%; experts are less affected. — [Sciety/PsyArXiv](https://sciety.org/articles/activity/10.31234/osf.io/cdk59_v1)

### Inferences
- "Streaks exist" and "a loss makes you play worse next game" are different claims. The first is well supported. The second is not supported by the randomised evidence.
- Chess Odds should describe its result as "players score slightly below their rating after long losing runs", not "losing causes tilt".
- The effect is real enough to add as a small adjustment to a forecast, but not to drive one: 2 points per 100 games equals about 14 Elo.
- Poignant's design tests the effect of one prior result moved by colour. It does not by itself rule out a special reaction to long losing runs in some players.

### Gaps
- Poignant's coefficients, standard errors and streak tables were not read (paywall). They can be regenerated from the Zenodo package.
- The Tubul-Heller and Rosenthal HDSR full texts were not read.
- Lichess-hosted blog posts returned 403, including one on whether Carlsen scores better after a loss.

## How did they handle rating lag, opponent selection, stopping and the Miller-Sanjurjo bias?

### Takeaway
No study handles all four. Randomised colour (Poignant, Kalwij) deals best with lag and opponent strength. Nobody observes the games of players who stopped. Chess Odds handles the Miller-Sanjurjo bias correctly, but is weaker on calibration, rematches and uncertainty.

### Cited Findings

| Study | Rating lag / form | Opponent selection | Choice to stop | Finite-sample bias |
|---|---|---|---|---|
| Poignant | Random colour in the previous game | Ratings controlled (secondary) | Dataset flags last game of a sequence; treatment in paper not read | Not established |
| Kalwij | Instruments from the random pairing draw | Fixed round-robin schedule | Not an issue in a fixed schedule (inference) | Not reported in what was read |
| Gee et al. | Rating difference; no separate discussion of lag | Random pairing assumed; doubtful at the top | Not modelled | Cites the paper but does not apply it; runs within-player permutations |
| Chowdhary et al. | Static average rating | Streak length vs rating advantage, ρ ≈ 0.28 | Not addressed | Shuffle null |
| FlawChess | Player and player-by-quarter intercepts; form terciles | Within 100 points, fresh opponents, empirical expectation | Reported, not corrected | Argues it does not apply because games are pooled |
| Breyten | Rating minus monthly average | Elo expectation; rematch check | Acknowledged | Not reported in what was read |

Sources: [Poignant README](https://zenodo.org/records/23976467/files/README.pdf), [Kalwij](https://academic.oup.com/jrsssa/article/189/3/1325/8172167), [Gee et al.](https://arxiv.org/html/2503.21713v2), [Chowdhary et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/), [FlawChess](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md), [Breyten](https://github.com/romanbreyten/chess-tilt)

- **Miller-Sanjurjo size.** For 100 trials at 50% and streaks of three, the expected difference between "after three hits" and "after three misses" is about -8 percentage points with no real effect. The bias grows with streak length and shrinks with sequence length. Correcting it moved the classic basketball estimate from about +3 to +13 points. — [Miller and Sanjurjo](https://ar5iv.labs.arxiv.org/html/1902.01265)
- **Permutation is a valid fix for that bias**, because the null carries the same bias as the data. The null it tests is a *constant* success probability per player. — [Miller and Sanjurjo](https://ar5iv.labs.arxiv.org/html/1902.01265)
- **Player fixed effects make the bias worse** when pooling players, so a correction is needed. — [Miller and Sanjurjo, appendices C.1 and F.1](https://ar5iv.labs.arxiv.org/html/1902.01265)
- **Rating lag can flip the sign.** In Breyten's naive within-player comparison, players look about 4.4 Elo *better* after a loss, because the loss lowers the rating at once while skill is unchanged. — [GitHub](https://github.com/romanbreyten/chess-tilt)
- **Elo curves may be miscalibrated.** On Lichess, a 100-149 point favourite scores 63%, not the 67% Elo gives, so the plain formula would fake a hot hand for favourites. — [FlawChess](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Stopping.** The share playing on within the hour rises from 71% after one loss to 87% after six or more, mostly because long streaks occur inside long sessions. — [FlawChess, section 4a](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Rematches.** A rematch right after a loss scores -1.8 versus -0.5 against a fresh opponent. — [FlawChess](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Demeaning can over-correct.** FlawChess's player-demeaned version shrinks both tails by about a third, and it argues this is biased toward zero. — [FlawChess, section 2c](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)

### Inferences
- Chess Odds centres within player, which triggers the fixed-effects bias, then recomputes the same statistic in shuffled data. That handles the bias properly. FlawChess's statement that the bias does not apply is right for its pooled curve, but should not be copied for a centred one.
- Criticisms of the Chess Odds design, most important first:
  1. The shuffle null tests "is order irrelevant?", so rejecting it does not show tilt.
  2. The chance band shows noise under no effect. It is not a confidence interval for the effect and does not reflect sampling of only 531-609 players. A bootstrap over players is needed.
  3. The code uses the standard Elo curve. Expected score should be fitted from chess.com data by rating gap and time class.
  4. Rematches and opponents far apart in rating are not removed.
  5. Streaks can cross sessions and days. FlawChess found only 27-30% of 6+ streaks lie within one session.
  6. Nine outcomes are tested on each of two baselines with no multiple-testing adjustment. The non-monotone 1/2/3-loss pattern should not be interpreted.

### Gaps
- No study found identifies what stoppers would have scored had they continued.
- How the Chess Odds player sample was drawn was not reviewed.

## Does within-player shuffling deal with slow drift in true skill, and what designs are better?

### Takeaway
No. A full shuffle assumes stable ability, so drift, form and tilt all reject it. But "rating lag" does not automatically explain a negative dip: with stable skill, the rating falls too far after losses and pushes the estimate *up*. A simulation for these notes suggests the dip needs fairly quick changes in form, or a real reaction to losing.

### Cited Findings
- Miller and Sanjurjo's permutation null is independent trials with a fixed player-specific probability. They describe changing ability as a hidden state that a streak only noisily reveals, which attenuates estimates. — [Miller and Sanjurjo](https://ar5iv.labs.arxiv.org/html/1902.01265)
- FlawChess says a shuffle test cannot separate momentary state from form or rating drift. — [FlawChess literature notes](https://raw.githubusercontent.com/flawchess/flawchess/main/analysis/tilt_study/FINDINGS.md)
- **State-space precedent:** 167,492 darts throws by 73 professionals, modelled with a latent autoregressive ability. Persistence was 0.726 [0.642, 0.811] within a turn but 0.057 [-0.010, 0.125] across turns: strong but very short-lived. — [Ötting et al., arXiv 1803.05673](https://ar5iv.labs.arxiv.org/html/1803.05673)
- **Randomised-shock designs:** previous-game colour (Poignant) and the pairing draw (Kalwij) avoid using past results as the cause. Kalwij's colour-only instrument was weak (F = 11.9) with 5,815 games. — [Economic Journal](https://academic.oup.com/ej/advance-article/doi/10.1093/ej/ueag144/9032391); [JRSS A](https://academic.oup.com/jrsssa/article/189/3/1325/8172167)
- **Finer intercepts:** player-by-quarter intercepts barely changed the FlawChess curve, so drift over months does not explain it. — [FlawChess, section 2d](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Placebo lag:** in games three and later of a session, a loss two games back has about the same effect (-5.0 Elo) as the latest loss (-4.5), which points to something lasting longer than a reaction to one game. — [Breyten](https://github.com/romanbreyten/chess-tilt)

### Inferences
**Simulation run for these notes (not published evidence).** 1,000 simulated players, 400 games each, 12 repeats, no draws, opponents matched to current rating (SD 40), simple Elo updates. It uses the same type of estimate as Chess Odds: centred residual after 3+ losses, minus the shuffled mean. Values are points per 100 games. K is how fast ratings move; two values are shown because the chess.com value was not established.

| Simulated truth | Full shuffle, K=16 | Full shuffle, K=8 | Shuffle within 50 games, K=16 / K=8 | Shuffle within 20 games, K=16 / K=8 |
|---|---|---|---|---|
| Constant skill, no tilt | **+1.3** | +0.5 | +0.4 / +0.2 | +0.2 / +0.1 |
| Slow drift (random walk, 3 Elo per game) | +1.1 | +0.2 | +0.3 / 0.0 | +0.1 / 0.0 |
| Faster drift (6 Elo per game) | +0.5 | -0.8 | +0.1 / -0.3 | 0.0 / -0.1 |
| Form SD 60 Elo, lasting tens of games (0.95 per game) | -1.2 | -2.4 | -1.2 / -1.6 | -0.7 / -0.9 |
| Real tilt of -2.0 after 3+ losses, constant skill | **-0.3** | -1.3 | -1.1 / -1.6 | -1.3 / -1.5 |

- Under constant skill the full shuffle is biased *against* finding tilt, because shuffled residuals no longer match the rating path that produced them. The Chess Odds dip could therefore understate the true shortfall.
- Slow drift alone gives a negative dip only when true skill moves quickly relative to the rating. "A rating lagging real form" is possible but needs quantifying, not assuming.
- Shuffling within 20-50 games cuts both the rating artefact and drift. It also removes part of any genuine multi-day form effect, so report several block sizes.
- Recommended order of work:
  1. Shuffle within blocks of 20 and 50 games, and within session, next to the full shuffle.
  2. Replace the plain null with a simulated one: replay each player's schedule with fitted ratings and no tilt, letting ratings update after each simulated result.
  3. Fit latent skill with a state-space or Glicko-style model using past games only for prediction, then test whether streak length adds anything. A smoothed estimate that uses later games leaks the outcome.
  4. Use the previous game's colour as a random shock. It needs far more games than the present sample.
  5. For the product, test whether a streak feature lowers out-of-sample log loss. That matters more than its p-value.
- The local "vs usual rating" results (-5.06 after 5+ losses) use each player's average over all games, including future ones. They mix in drift and should not be headlined.

### Gaps
- No chess paper was found that uses local or block shuffles for streaks.
- The simulation ignores draws, sessions, Glicko rating deviation and uneven game counts. It shows direction, not a correction factor.

## What evidence exists on session length, fatigue, time of day and breaks?

### Takeaway
Within-session fatigue looks small, and time of day changes how people play more than their results. Break evidence conflicts and is confounded by who chooses to pause and by a weak first game after a pause.

### Cited Findings
- **Session length [BLOG]:** bullet and blitz show almost no drift (within 0.3 points) even after four hours. Rapid runs -0.6 at 60-120 minutes and -0.5 beyond four hours; classical -0.8 and -1.0. — [FlawChess, section 4c](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Cold start [BLOG]:** the first game of a session runs -2.1 in bullet, -0.7 in blitz and -0.1 in rapid. — [FlawChess, section 4c](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Breaks after 2+ losses [BLOG]:** -0.1 when restarting within a minute, -1.2 at 1-3 minutes, -2.0 at 3-10, -2.4 at 10-30, -2.0 at 30-60, -1.3 at 1-6 hours, +0.1 at 1-7 days. — [FlawChess, section 4](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- The difference between after-wins and after-losses is about +1.5 to +2.5 for breaks under 30 minutes and near zero from 30-60 minutes on. The author says this is not a recovery time, because pausing is self-selected. — [FlawChess, section 4](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md)
- **Conflicting result [BLOG]:** Breyten finds the post-loss effect disappears after a 30+ minute break (-0.1 Elo, -0.8 to +0.6), with quick restarts 6.5 Elo worse. — [GitHub](https://github.com/romanbreyten/chess-tilt)
- **No clear benefit [BLOG]:** in Chessiverse's bot games the dip after three losses is about -2 both under 1 minute and over 10 minutes. — [Chessiverse](https://chessiverse.com/research/chess-tilt-losing-streaks)
- **Time gaps and streaks [PR]:** only a very weak correlation with hot-streak length (ρ ≈ 0.05). — [Chowdhary et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/)
- **Time of day [PR, read via a digest]:** Leone et al., *Cognition*, dozens of fast-chess players, some with tens of thousands of games. Decisions are slower and more accurate in the morning, faster and less accurate later, with no evidence that rating performance varied. — [BPS Research Digest](https://www.bps.org.uk/research-digest/studying-fast-chess-see-how-decision-making-varies-through-day)

### Inferences
- The similar Chess Odds dips for quick replays (-1.3) and longer breaks (-1.7) do **not** show that tilt is absent. The break group includes first-of-session games, which run low anyway, and players choose whether to pause.
- A fairer test compares after-loss with after-win games at the *same* gap, or adds a first-game-of-session term. The present control uses linear session position and log gap, which may miss a first-game penalty.
- There is no sound basis for telling users that a break of a given length will help. "Stop after three losses" is not established either.

### Gaps
- No randomised study of breaks in chess was found, and no peer-reviewed study of session length in online chess.
- Time-of-day work needs local time zones. FlawChess states it has none.

## Do chess.com or Lichess publish any streak or tilt analysis?

### Takeaway
No official tilt or losing-streak study by either platform was found. chess.com has supported outside work, and most items hosted on the two sites are member blogs.

### Cited Findings
- chess.com asked Rosenthal for an independent analysis of winning streaks and supplied data on seven top players. The purpose was cheating allegations, not tilt. — [Rosenthal report](https://probability.ca/streaks); [chess.com news](https://www.chess.com/news/view/nakamura-winning-streaks-statistically-normal-professor-says)
- chess.com gave Poignant written permission to use its public API data for the momentum study. — [replication README](https://zenodo.org/records/23976467/files/README.pdf)
- The chess.com page on the 241-million-game study is a member blog post, not an official chess.com publication. — [chess.com blog](https://www.chess.com/blog/MarceloMonclaro/does-winning-make-you-play-better-what-241-million-chess-com-games-reveal)
- A member blog on both sites summarises Chowdhary et al. Its author says they have not checked that analysis against the bias raised in the hot-hand papers. — [author's Substack copy](https://benbalas.substack.com/p/science-of-chess-winning-streaks)
- Lichess publishes the open game database that Chowdhary et al. used. — [Lichess database](https://database.lichess.org/)

### Inferences
- Do not cite pages under chess.com/blog or lichess.org/@/ as platform findings.

### Gaps
- Absence of an official study is based on a handful of searches, not a full review of either site.
