# Outcome models and playing style: prior work on pre-game chess prediction

Reading status used below: **[full]** = I extracted and read the relevant text of the paper. **[page]** = web page read through a tool that summarises, so figures are as that tool returned them. **[abstract/snippet]** = only an abstract or search excerpt was seen. Lines under "Inferences" are this researcher's own arithmetic or judgement, not sourced claims. "Nats" = natural-log loss per game.

## How do Elo, Glicko, Glicko-Boost, TrueSkill, WHR and the Kaggle/Deloitte competitions predict results?

### Takeaway
All of them predict from past results only (who, when, colour, score), through a logistic or normal curve on a rating difference. On large datasets the better systems beat a tuned Elo by small amounts: about 0.002 to 0.008 nats of log loss, or 0.7 percentage points of accuracy. None of these systems uses style features.

### Cited Findings

**Inputs and method**

| System | State per player | Inputs | Notable detail |
|---|---|---|---|
| Elo | rating | result, opponent rating | `E = 1/(1+10^((Rb-Ra)/400))` |
| Glicko | rating + rating deviation (RD) | plus time since last game | RD measures uncertainty |
| Glicko-Boost | rating + RD | plus colour | White advantage, RD boost after exceptional results, two-pass update |
| TrueSkill / TTT | skill mean + variance (TTT-D: plus draw margin) | results, draws, date | TTT smooths over a whole career |
| WHR | full rating history | all dated results | exact MAP estimate over history, recomputed |
| Elo++ | rating | results, month, colour | L2 regularisation towards opponents' ratings |

- Glicko-Boost was Glickman's entry to the Deloitte/FIDE challenge. It estimated White's advantage at about 30 rating points, "similar to that of the contest Glicko benchmark". The contest had 132 months of data in three datasets. Glickman tuned on binomial predictive deviance over the final two months. The document reports no leaderboard score. **[full]** — [Glickman, Glicko-Boost](https://www.glicko.net/glicko/glicko-boost.pdf)
- Glickman says the submitted system was not his most predictive entry; he chose it for "face validity". **[full]** — [Glickman, Glicko-Boost](https://www.glicko.net/glicko/glicko-boost.pdf)

**2010 Kaggle competition, "Elo vs the Rest of the World"**
- Data: more than 73,000 month-stamped games between roughly 8,000 players. The hold-out was about 8,000 games from the last five months; 20% of it fed the public leaderboard. Metric: player/month-aggregated RMSE (PM-RMSE). **[full]** — [Sismanis 2010](https://arxiv.org/pdf/1012.4571)
- The winner, Elo++, scored PM-RMSE 0.693561 on the private hold-out (0.69477 on the Kaggle site; the paper attributes the difference to a script bug fixed later). It reports beating TrueSkill, Chessmetrics, Glicko, Elo and PCA approaches, but gives no scores for them. **[full]** — [Sismanis 2010](https://arxiv.org/pdf/1012.4571)
- Elo++ has only two global parameters. White's advantage was fitted at 34.7 rating points. **[full]** — [Sismanis 2010](https://arxiv.org/pdf/1012.4571)
- The author's stated lesson is that regularisation mattered most: the leaderboard was dominated by entries that overfitted the small test set, and his own later, more complicated models were "a bad decision". **[full]** — [Sismanis 2010](https://arxiv.org/pdf/1012.4571)
- Tenth place scored RMSE 0.70018, 0.00541 behind the winner, using one rating per player fitted by gradient descent. That author noted a random validation sample was a worse guide than the most recent games would have been. **[page]** — [heliosphan.org](https://heliosphan.org/kagglechessratingscomp.html)

**2011 Deloitte/FIDE Chess Rating Challenge**
- Prize: $10,000 from Deloitte for accuracy, plus a separate FIDE prize for a practical system chosen from the ten most accurate entries. **[abstract/snippet]** — [ChessBase](https://en.chessbase.com/post/newsdetail.asp?newsid=7020)
- Stephenson's Sticko is described as a variant of his winning entry for the "most useful practical chess rating system". **[full]** — [Stephenson 2012](https://www.englishchess.org.uk/wp-content/uploads/2012/04/ratings.pdf)

**Best like-for-like benchmark found: Stephenson 2012**
- Data: about 1.8 million games, 54,205 players, 1999-2009. Trained to 2006 and validated on untouched 2007 games (a time-ordered split). Metric scaled so random guessing = 100, lower is better. All predictions include 30 points for White. **[full]** — [Stephenson 2012](https://www.englishchess.org.uk/wp-content/uploads/2012/04/ratings.pdf)

| System | Binomial deviance, 2007 | MSE |
|---|---|---|
| Sticko | 89.886 | 84.763 |
| Glicko | 90.021 | 84.902 |
| Elo, K depends on games played | 90.030 | 84.904 |
| Elo, K depends on rating | 90.042 | 84.921 |
| Elo, K = 27 | 90.131 | 85.007 |
| Elo with FIDE's K factors | 90.366 | 85.265 |

- Stephenson expresses these as Sticko improving 2.48% and Glicko 1.11% over constant-K Elo, measured on the part of the score better than random. He calls binomial deviance "the most appropriate metric for chess data". **[full]** — [Stephenson 2012](https://www.englishchess.org.uk/wp-content/uploads/2012/04/ratings.pdf)

**Lichess benchmark (2025 preprint)**
- Data: 11,595,431 standard Lichess games from 2014, 184,920 players, predicted one at a time in sequence. Colours were randomly swapped in 50% of games to remove first-move advantage. Average binary cross-entropy: Elo 0.6391, Elo2k (the mElo-type model) 0.6387, Glicko 0.6349, TrueSkill 0.6308. **[page]** — [arXiv 2502.10985](https://arxiv.org/html/2502.10985v1)
- The authors tested the Bradley-Terry assumptions behind Elo on this chess data and rejected them (p < 10^-10). They also found matchmaking is correlated with strength (0.40). **[page]** — [arXiv 2502.10985](https://arxiv.org/html/2502.10985v1)

**Whole-History Rating (Go, not chess)**
- Test set: 2,331,757 even games on the KGS server, 2005-2007; training set 726,648 games. Test prediction rates: Elo 55.121%, Glicko 55.522%, TrueSkill 55.536%, Bayeselo 55.671%, decayed history 55.698%, WHR 55.793%. **[full]** — [Coulom 2008](https://www.remi-coulom.fr/WHR/WHR.pdf)
- Even with 2.3 million test games, 95% confidence of superiority needed a 0.091 percentage point difference. **[full]** — [Coulom 2008](https://www.remi-coulom.fr/WHR/WHR.pdf)

**TrueSkill Through Time (historic chess)**
- Data: 3,505,366 ChessBase games, 1850-2006, 206,059 players, 30.3% draws. Log-evidence: naive constant model -4,228,005; TTT -3,953,997; TTT-D, which gives each player their own draw margin, -3,661,813. Modelling White's advantage was left to future work. **[full]** — [Dangauthier et al. 2007](https://microsoft.com/en-us/research/wp-content/uploads/2008/01/NIPS2007_0931.pdf)

### Inferences
- Converting Stephenson's scale (100 = ln 2 = 0.693 nats): constant-K Elo is about 0.6248 and Sticko about 0.6231, a gain of roughly 0.0017 nats. FIDE-K Elo to Sticko is roughly 0.0033 nats.
- On Lichess, Elo to TrueSkill is 0.0083 nats, about 1.3% of the loss.
- TTT-D's gain over TTT works out at about 0.083 nats per game, the largest effect in these notes. It is model evidence on the data being fitted, not a held-out test, so it should not be read as a forecast gain. It does suggest **player-specific draw tendency** is a real signal in classical chess.
- These are two-outcome scores with draws counted as half, or decided by expected score. They are not directly comparable with Chess Odds' three-class log loss.
- Chess Odds uses chess.com's own rating as an input, so it starts from a Glicko-type rating and not from raw Elo. Some of the gains above are therefore already in its baseline.

### Gaps
- I could not find the official 2011 leaderboard: neither the winner's score nor the Elo and Glicko benchmark scores. I believe Tim Salimans won the accuracy prize, but no source I opened confirms it.
- The 2010 Elo benchmark score was not found in a primary source.
- The Lichess benchmark figures come from a summarised page read. The tool also flagged that the paper's text says Elo beats Elo2k at every step while its table shows Elo2k slightly lower. Check the table before quoting the Elo vs Elo2k gap.

## How well calibrated is the Elo formula, and what are White's advantage and the draw rate by rating?

### Takeaway
The Elo curve is usually too steep for real games: favourites score less than predicted at moderate gaps. White's advantage is about 35 points in classical play and appears smaller online (Lichess uses about 12). Draws rise strongly with rating, and are far rarer in amateur online games (3.5% in one sample) than in FIDE-rated classical play.

### Cited Findings

**Calibration**
- 1.54 million FIDE-rated games, October 2007 to August 2010: Sonas suggests a rating gap of X behaves more like 0.83X. **[page]** — [Sonas, ChessBase 2011](https://en.chessbase.com/post/the-elo-rating-system-correcting-the-expectancy-tables)
  - 180-point favourites: expected 73%, scored about 70% (4,642 games).
  - 240-point favourites: expected 80%, scored about 76% (3,180 games).
  - 700-900 point favourites scored 98-100%, against FIDE's capped expectation of 92%.
- A FIDE technical paper says 53,305 tournaments from 2010-2014 did not follow the probabilities in the FIDE handbook, and that FIDE compressed low ratings on 1 March 2024 so scores should match the tables again. **[full]** — [Milvang 2024](https://tec.fide.com/wp-content/uploads/2025/07/Statistical_model_for_chess_tournament_simulations.pdf)
- 2,000,000 amateur internet games rated 720-2800: fitted logistic slope 0.0044 per rating point and constant 0.0637 for White. The author calls the slope flatter than Elo's. Platform, time control and whether ratings are pre- or post-game are not stated. **[page]** — [Mensch-Maschine, chess.com blog 2021](https://www.chess.com/blog/Mensch-Maschine/how-likely-are-you-to-win-a-game-of-chess)
- Lichess bullet, 36 players rated 1700-1900 with 590,253 games: slope 0.0038 per point, so a 100-point edge gives about 0.59. For 23 grandmasters with 196,522 games the slope was 0.0053, about 0.63. **[page]** — [Gee et al., arXiv 2503.21713](https://arxiv.org/html/2503.21713v2)

**White's advantage**

| Source | Data | Estimate |
|---|---|---|
| [Sismanis 2010](https://arxiv.org/pdf/1012.4571) **[full]** | Kaggle FIDE games | 34.7 points |
| [Glickman](https://www.glicko.net/glicko/glicko-boost.pdf) **[full]** | Deloitte/FIDE data | about 30 points |
| [Milvang 2024](https://tec.fide.com/wp-content/uploads/2025/07/Statistical_model_for_chess_tournament_simulations.pdf) **[full]** | 7,674,837 FIDE standard games, Jan 2016-Apr 2023 | 19 points at mean rating 1800, 36 at 2400 |
| [chessenginelab 2026](https://chessenginelab.substack.com/p/game-outcomes) **[page]** | classical games, both 2500+ | 35 points |
| [Lichess source code](https://raw.githubusercontent.com/lichess-org/scalachess/master/rating/src/main/scala/glicko/model.scala) **[page]** | constant in the rating code, standard chess | 11.78 points |
| [Mensch-Maschine](https://www.chess.com/blog/Mensch-Maschine/how-likely-are-you-to-win-a-game-of-chess) **[page]** | 2,000,000 amateur online games | White 49.95%, Black 46.51%, draw 3.54% |

**Draw rate**
- FIDE games in the ten years to 2011: under 25% at the lowest levels, about 40% around 2500, almost 60% for the strongest players, 65% when both are 2700+. By gap: about 40% when evenly matched, about 20% at 250 points. Values are approximate, read from graphs. **[page]** — [Sonas, ChessBase 2011](https://en.chessbase.com/post/sonas-what-exactly-is-the-problem-)
- FIDE standard games: the overall draw rate rises from 22% at mean rating 1800 (622,658 games) to 40% at 2400 (97,297 games). **[full]** — [Milvang 2024](https://tec.fide.com/wp-content/uploads/2025/07/Statistical_model_for_chess_tournament_simulations.pdf)
- Correspondence chess (ICCF): Glickman models draw probability as rising with average strength. Fitted on 392,658 games by 8,976 players (Jan 2016-Mar 2022), it implies 0.416 at 1500 and 0.950 at 2500. The model was approved by ICCF in 2022 and used from 2023. **[page]** — [Glickman, arXiv 2506.11354](https://arxiv.org/html/2506.11354v2)
- A 2026 bachelor's thesis on Lichess 5+0 blitz (about 5 million sampled positions) found absolute rating matters beyond the rating difference: draws climb sharply only above about 2000. This is an **in-game** model using engine evaluation and clocks, so its log loss of 0.7199 is not a pre-game figure. **[full, slides only]** — [Saavalainen 2026](https://sal.aalto.fi/files/opinnot/kurssit/mat-2.kandi/esittelyt/ellissaavalainen-valmis.pdf)

**Usable published W/D/L formula**
- Milvang gives a closed-form model with code. With `Rm` = mean rating and `S` = 370: White win = `1/(1+10^((Rb-Rw+0.0986(Rm-2000)+96)/370))`, Black win = `1/(1+10^((Rw-Rb+0.157(Rm-2000)+150)/370))`, draw = the remainder. Stated to work well for 1600-2400. The signs here follow the paper's code; the formula printed in its text has the opposite signs. **[full]** — [Milvang 2024](https://tec.fide.com/wp-content/uploads/2025/07/Statistical_model_for_chess_tournament_simulations.pdf)

### Inferences
- Elo's theoretical slope is ln(10)/400 = 0.00576 per point. The fitted online slopes are therefore about 76% (amateur sample) and 66% (Lichess 1700-1900) of it. The Gee et al. slope models wins rather than expected score, so it is only roughly comparable.
- In the amateur online sample, White's constant equals about 14 rating points (0.0637/0.0044), close to Lichess's 11.78 and well below the classical 30-35.
- From Milvang's code, equal players get White/draw/Black of about 41/22/37% at 1600, 35/36/28% at 2000 and 30/49/21% at 2400. These are classical figures and would badly overstate draws in online blitz.
- This supports Chess Odds' design: rating difference, average rating and time class are the right inputs, and refitting the slope is better motivated than using the raw Elo formula. The model should also include colour; the project description does not list it as a feature.

### Gaps
- I found no solid published table of White advantage and draw rate by rating band **and** time class for chess.com. The project could compute this from its own games.
- Lichess blog pages refused automated reading (HTTP 403), so Lichess community calibration analyses were not checked.

## Does playing style or matchup (intransitivity) improve prediction beyond rating?

### Takeaway
Little direct evidence exists for human chess. Non-transitive matchups are measurable at population level, but the one large online test found an intransitive model gave essentially no gain over Elo. Streaks exist, yet the best controlled study found no consistent effect on the next game. I found no study that isolates the log-loss gain from pre-game style features in chess.

### Cited Findings

**Matchup and intransitivity**
- On 11.6 million Lichess games, Elo2k scored 0.6387 against 0.6391 for Elo. The abstract-level conclusion is that Elo often beats more complex models (mElo, pairwise) because real data are sparse per player. **[page]** — [arXiv 2502.10985](https://arxiv.org/html/2502.10985v1)
- Using more than one billion Lichess and FICS records, another team found non-transitive cycles in human chess, peaking around ratings 1300-1700. This measures structure between rating groups; it is not a forecasting test. **[full, main sections]** — [arXiv 2110.11737](https://arxiv.org/pdf/2110.11737)
- Bertrand et al. used more than 4.7 million elite Lichess games (August 2019-May 2020, 2400+ against 2200+). Keeping only pairs with more than 80 games, chess looked fully **transitive**. Their reported prediction gains are on bot and synthetic games; for human chess they show only a visual analysis. **[full, sections 1-4]** — [arXiv 2206.12301](https://arxiv.org/pdf/2206.12301)
- The Blade-Chest model represents intransitive matchups with two vectors per player. A later paper reports gains over Bradley-Terry are modest at low dimension, and another could not reproduce the original results. **[abstract/snippet]** — [arXiv 2409.19325](https://arxiv.org/pdf/2409.19325), [arXiv 1903.07746](https://arxiv.org/pdf/1903.07746)

**Extra player features**
- SVMcompare (closest chess precedent): 16 features per player, including Elo, Glicko, colour, upset rate, opponents' scores and win/loss/draw counts and percentages. Data: 1.8 million games, 1999-2009; trained January-April and tested May-December of each of eight years. Models with all 16 features had higher test AUC than Elo or Glicko alone, and higher than models given only the ratings. Results appear only in a figure, with no table, log loss or calibration. The features are results-based, not style. Ratings were started at 1200 for everyone, so the baseline is weak. **[full]** — [Venuto et al., arXiv 1401.8008](https://arxiv.org/pdf/1401.8008)
- Professional Go (PAGE dataset), the closest study with form and style-like features: WHR 65.67% accuracy / MSE 0.2125, against CatBoost with all features 75.30% / 0.1623. Ablation: metadata only 67.19%, form and matchup history only 70.99%, recent in-game quality statistics only 68.83%. **[full, prediction section]** — [arXiv 2211.01559](https://arxiv.org/pdf/2211.01559)
- Elite badminton, 3,761 matches: XGBoost with experience, form and context 76.49% against Elo 70.19%. Long-term skill and experience far outweighed recent form. Accuracy only, one small dataset, author affiliation is a high school. **[full, main sections]** — [Kuthiala 2025](https://wsb.wharton.upenn.edu/wp-content/uploads/2025/12/KUTHIALA_Beyond-the-Hot-Hand.pdf)
- Thabtah et al. 2020 classify chess results from attributes known before the game. The abstract gives no figures. **[abstract/snippet]** — [JIKM 19(2)](https://api.crossref.org/works/10.1142%2FS0219649220500069)

**Streaks, form and tilt**
- Gee et al. fitted a hierarchical Bayesian model controlling for colour and rating difference, on Lichess bullet and blitz (sizes above). The average effect of recent results was centred near zero for 1700-1900 players. For grandmasters it was positive, but its 95% interval included zero. Individual effects of a previous win versus a loss ranged from about -0.02 to +0.03 in win probability, and most intervals included zero. **[page]** — [arXiv 2503.21713](https://arxiv.org/html/2503.21713v2)
- Their session rule is directly reusable: a new session starts after a 5-minute gap in bullet or 7 minutes in blitz. **[page]** — [arXiv 2503.21713](https://arxiv.org/html/2503.21713v2)
- Chowdhary et al. (about 123 million Lichess blitz games, 0.98 million players, 2013-2016) found winning and losing streaks occur more often than when each player's games are shuffled. Losing streaks were typically longer, and beginners were streakier. No effect on next-game win probability is reported. **[page]** — [Scientific Reports 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/)
- The same paper found experts play fewer main-line openings but more variations within them, which bears on the project's opening-concentration feature. **[page]** — [Scientific Reports 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/)

**Stylometry**
- Transformer stylometry identifies a player among thousands of candidates with 98% accuracy from 100 games. **[abstract/snippet]** — [McIlroy-Young et al. 2021](https://papers.nips.cc/paper_files/paper/2021/file/ccf8111910291ba472b385e9c5f59099-Paper.pdf)

### Inferences
- The two streak findings are compatible. Shuffling does not control for changing strength, opponents or rating lag, so streaks can exceed chance without a loss causing the next loss. For Chess Odds, a streak effect should be expected to be small: a few percentage points at most for individuals and about zero on average.
- Stylometry shows style is **identifiable**. It says nothing about whether style **predicts results** once rating is known.
- The Go result is the strongest sign that form and quality features can add value, but I would not expect a 10-point gain here. The professional Go baselines used default, untuned settings, the paper does not clearly state a time-ordered split for outcome prediction, and professional events differ from online matchmaking between near-equals.
- Chess Odds' interim result (no clear gain over ratings) fits this literature. It should be reported as "too small to detect", not as "style does not matter".

### Gaps
- No study found reports the log-loss or Brier gain from pre-game style features (castling, early captures, queen trades, time trouble) in human chess. On what I searched, Chess Odds' style ablation looks unusual, but that is not proof of novelty.
- A highly relevant chess.com study exists that I could not read: Adrian Poignant, "Tilting at Windmills: Evidence on Momentum and Hot Hands" (September 2026). Only its replication README was available, as a file already in this session's tool cache with no source URL. The README describes over 240 million rows of chess.com bullet, blitz and rapid games from September-December 2022, with **pre-game** ratings for both players, sequence position and results of the previous one to five games. I have no results from it. Find the paper before making any claim about losing streaks on chess.com.
- Maia papers were not reviewed in depth. The search excerpts described move prediction, not outcomes.

## What do chess.com and Lichess publish about their ratings, and is post-game leakage discussed?

### Takeaway
Yes: chess.com's own API documentation says the archived rating is the one **after** the game, and staff confirmed this in 2018, so using it directly leaks the result. This confirms the project's decision to rebuild pre-game ratings.

### Cited Findings

**Chess.com**
- Uses Glicko with a rating deviation (RD). The size of each rating change depends on the rating gap and both players' RD, and RD rises with inactivity. A new time class starts from the closest one already played. **[page]** — [Chess.com support](https://support.chess.com/en/articles/8566476-how-do-ratings-work-on-chess-com)
- API archive documentation defines the `rating` field for both players as "the player's rating after the game finished". The same object includes `result`, `end_time`, `pgn` and sometimes `accuracies`. **[page]** — [Chess.com Published-Data API](https://www.chess.com/news/view/published-data-api)
- In a 2018 developer thread, a user reported that the documentation and data disagreed. Staff replied: "we have reverted to end of game rating and documentation will be changed accordingly." A participant noted that a match-prediction script needs pre-game ratings. **[page]** — [Chess.com developer forum](https://www.chess.com/clubs/forum/view/some-inconsistency-between-documentation-and-api-and-api-pgn-and-web-site-pgn)

**Lichess**
- The open database holds 8,410,854,903 rated standard games in 167 monthly files. `WhiteElo` and `BlackElo` are Glicko-2 ratings, the sample header also has `WhiteRatingDiff`, clock times are included since April 2017, and about 6% of games carry engine evaluations. **[page]** — [Lichess database](https://database.lichess.org/)
- Known data faults include incorrect results in some March 2021 games. **[page]** — [Lichess database](https://database.lichess.org/)
- The rating code has a colour advantage of 11.782457 points for standard chess, tau 0.75, and treats RD above 110 as provisional. **[page]** — [scalachess source](https://raw.githubusercontent.com/lichess-org/scalachess/master/rating/src/main/scala/glicko/model.scala)
- The site says it takes colour into account when changing ratings, with more points for results as Black. **[abstract/snippet]** — [Lichess rating systems](https://lichess.org/page/rating-systems)
- A user blog argues Lichess does not implement true Glicko-2 because games are rated one at a time and not in rating periods. This is a third-party claim. **[abstract/snippet]** — [Toadofsky blog](https://lichess.org/@/Toadofsky/blog/lichess-ratings-are-not-glicko-2/x1bpwn38)

**Schema comparison**

| | Chess.com archive API | Lichess database | FIDE/Kaggle sets | Chess Odds |
|---|---|---|---|---|
| Rating in record | after the game | Glicko-2, change stored separately | none (Kaggle 2010 hid them) or official lists | rebuilt from the previous game |
| Date detail | second (`end_time`) | per game | month only | per game |
| Moves and clocks | PGN | PGN, clocks since April 2017 | none | derived style features |
| Rating uncertainty (RD) | not in the archive fields seen | not in the PGN tags seen | none | not listed |

### Inferences
- Rebuilding from the previous game gives the exact pre-game rating only if that game was rated and in the same time class, and no adjustment happened in between (for example a refund). The opponent's pre-game rating needs the opponent's own archive. These cases are worth a test.
- RD is the main input that Glicko uses and Chess Odds lacks. Games played recently and days since the last game in that time class are reasonable substitutes.
- `accuracies` and engine evaluations describe the game just played. They are safe only when taken from earlier games.

### Gaps
- No academic paper was found that measures how much post-game ratings inflate accuracy. The leakage discussion found is in developer documentation and forums.
- I did not find a Lichess statement saying explicitly that `WhiteElo` is the pre-game value. The separate `RatingDiff` tag suggests it, but check before relying on it.
- Chess.com publishes no calibration, White advantage or colour adjustment that I could find.

## Has conformal prediction been applied to chess or similar match outcomes?

### Takeaway
I found no published use of conformal win/draw/loss sets for chess, football or tennis results. Chess Odds' use of it appears uncommon, but the search was limited.

### Cited Findings
- The nearest sports use found is conformal **anomaly detection** for football match-fixing, which is a different task. **[abstract/snippet]** — [CEUR-WS Vol-3624, Paper 18](https://ceur-ws.org/Vol-3624/Paper_18.pdf)
- The 2026 Aalto chess thesis lists conformal prediction as **future work** for win/draw/loss calibration. **[full, slides only]** — [Saavalainen 2026](https://sal.aalto.fi/files/opinnot/kurssit/mat-2.kandi/esittelyt/ellissaavalainen-valmis.pdf)
- Conformal prediction's coverage guarantee assumes only that the data are exchangeable. **[abstract/snippet]** — [Wikipedia](https://en.wikipedia.com/wiki/Conformal_prediction)

### Inferences
- A time-ordered split with repeated players breaks strict exchangeability, so the coverage guarantee becomes approximate. Chess Odds should report measured coverage on the test period instead of claiming the nominal level.
- Between near-equal players a 90% set will usually contain both "win" and "loss". It is honest, but tells the user little; the probabilities are the more useful output.

### Gaps
- Two searches were run on this question. Absence of results is not proof that no such work exists.

## What sample size is needed to detect small log-loss gains?

### Takeaway
No source gives a ready-made number for chess. My calculation shows 298 games is far too few: it can reliably detect only gains of about 0.05 nats, whereas published gains between rating systems are about 0.002 to 0.008. Detecting those needs roughly 2,000 to 10,000 independent test games.

### Cited Findings
- For two forecasters whose probabilities differ by a root-mean-square δ, the standard deviation of the difference in mean Brier score is below δ/√N. With δ = 0.1 and N = 100, two standard deviations is 0.02. **[page]** — [arXiv 2509.08744](https://arxiv.org/html/2509.08744v1)
- Wheatcroft simulated forecasts from 39,343 football matches with bookmaker odds. The log ("ignorance") score identified the better forecaster more reliably than Brier, which beat the ranked probability score, most clearly when forecasts were close. **[full, experiment sections]** — [arXiv 1908.08980](https://arxiv.org/pdf/1908.08980)
- In Go, 2.3 million test games were needed to resolve a 0.091 percentage point accuracy difference at 95% confidence. **[full]** — [Coulom 2008](https://www.remi-coulom.fr/WHR/WHR.pdf)

### Inferences
This researcher's own simulation (2 million simulated win/loss games per row, rating-gap logit SD 0.35, the richer model perfectly calibrated, games independent, 80% power, two-sided 5%):

| True gain (nats per game) | Test games needed |
|---|---|
| 0.0003 | about 53,000 |
| 0.0013 | about 11,800 |
| 0.0028 | about 5,300 |
| 0.0047 | about 3,300 |
| 0.0108 | about 1,400 |

- Rule of thumb from the same simulation: games needed ≈ 16 / gain in nats. This works because the variance of the per-game difference is about twice the gain.
- Applied to published gains: Sticko over Elo (0.0017) needs about 9,000 games; TrueSkill over Elo on Lichess (0.0083) about 1,900.
- With 298 games the minimum detectable gain is about 0.053 nats, larger than any held-out gain between rating systems found here.
- These are optimistic lower bounds. Games clustered by player reduce the effective sample, and a model with estimated, imperfect features needs more. The project's player-clustered bootstrap is the right way to measure this.
- Practical target: at least 10,000 test games from many different players, with log loss as the main measure and Brier second. Report the interval for the gain and the smallest gain the test could have detected.

### Gaps
- No chess-specific power analysis was found.
- The simulation covers win/loss only. Draws and clustering were not simulated.
