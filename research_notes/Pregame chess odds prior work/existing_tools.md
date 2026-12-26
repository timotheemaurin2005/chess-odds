# Existing tools for pre-game chess odds and opponent insight

Checked 2026-12-26. Labels: **[code]** = read in source code; **[docs]** = the project's README/report or an official help page; **[listing]** = store listing claim, code not checked; **[snippet]** = search-result text only, page not opened.

## Which browser extensions show win probability, expected rating change, opponent stats, streaks or tilt on chess.com or Lichess?

### Takeaway
No extension was found that shows pre-game win/draw/loss odds on chess.com. Opponent stats, streaks and "tilt" labels are already well covered, and one Lichess extension predicts rating change. None of the extensions whose code or listing was read claims a tested outcome model.

### Cited Findings

**Closest overlays**

| Extension | Shows | Reads / computes | Users, last update | Source |
|---|---|---|---|---|
| Chess.com/Lichess Opponent Insights | Last 64 games W/D/L, openings, endings, clock habits, streak, "on tilt", rating vs best | chess.com monthly archives via its own AWS Lambda [code] | 461 users, 2026-12-25 | [Store](https://chromewebstore.google.com/detail/ldopalelffalhfdpfnljnepkglbocdgg), [GitHub](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights) (public, no licence detected) |
| Chess Stats (chess-com-insights) | W/L/D counts, average accuracy, account age beside each name | Counts and means over fetched games [code] | 4K users, 2026-11-20 | [Store](https://chromewebstore.google.com/detail/mobpnhbkmljienoleojnhbfhkhodpffe), [GitHub](https://github.com/thieleju/chess-com-insights) (14 stars; README says MIT, GitHub detects ISC) |
| Chess Risk Score | 0-100 *cheating-risk* score, win rate, 2-month win rate, accuracy, chips such as "Win streak" | Site APIs; weights from 11,298 closed vs 37,807 normal accounts [listing] | 633 Chrome users, 2026-11-16; 43 Firefox daily users | [Store](https://chromewebstore.google.com/detail/ookpbnahncodokhafpfgamlkfjdmfjjo), [Firefox](https://addons.mozilla.org/addon/chess-risk-score/) (listed as MIT; no repo found) |
| Chess Opponent Info | Average rating, account age, score over last n games, games played | chess.com public API, looks back up to a year [code] | 138 users, 2024-06-06 | [Store](https://chromewebstore.google.com/detail/pcjcbllhkkfmhjkkcdheljobkigdmnkd), [GitHub](https://github.com/alexander-klotz/ChessOpponentInfo) |
| Chess.com Opponent Analyzer | Ratings, W/L, recent accuracy, average move time | Not described [listing] | 41 users, 2025-02-03 | [Store](https://chromewebstore.google.com/detail/apeckdjjlkpaadkdbikdgipjfijjfkgg) |
| Chess Tilt Radar | Badge "tilting" / "cooking" / "steady" plus recent W-D-L | chess.com public games; popup endpoint for peak ratings [code] | Not found in store; code pushed 2026-05-08, 0 stars | [GitHub](https://github.com/PetrosyanDev/chrome-chess-tilt-extension) |
| Lichess Insight | Win rate, average opponent, best win, today's W/L/D | Lichess API [listing] | 8 users, 2026-02-07 | [Store](https://chromewebstore.google.com/detail/llodakblembfbflknafbogecglflifop) |
| Lichess Custom Stats | Win %, rapid progress, average opponent, best win, recent results | [listing] | 43 users, 2023-07-23 | [Store](https://chromewebstore.google.com/detail/ppolcdjceepccgcemodacgafjcoaemlh) |
| Lichess Streak Indicator | Current streak of both players | [listing] | 8 users, 2025-02-03 | [Store](https://chromewebstore.google.com/detail/ncoadbjfeimlfjeccphlmofjmfepolbl) |

**Logic and schema detail**
- Opponent Insights API fields: `performance.{currentRating, highestRating, totalNumberOfGames, totalNumberOfDisconnects, currentWinningStreak, currentLosingStreak, tilt}`, `games.{stats, results, openings, moveTimes}`, `latestPuzzleRating` — [API README](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights/blob/main/api/README.md) [docs]
- Its tilt rule is `streak <= -3`; there is no probability or outcome model in the API analysis files read — [analytics.js](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights/blob/main/api/src/core/analytics.js) [code]
- It keeps only games at the current speed *and with the opponent's current colour* before counting — [fetch-games.js](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights/blob/main/api/src/core/chesscom/fetch-games.js) [code]
- Chess Tilt Radar defaults: 7+ losses in the last 10 games = "tilting", 7+ wins in 10 = "cooking"; user-adjustable, no rating adjustment — [streaks.js](https://github.com/PetrosyanDev/chrome-chess-tilt-extension/blob/HEAD/src/content/analysis/streaks.js), [constants.js](https://github.com/PetrosyanDev/chrome-chess-tilt-extension/blob/HEAD/src/content/config/constants.js) [code]
- Working chess.com page selectors: `.board-layout-top` / `.board-layout-bottom` with `.cc-user-username-component`, plus older fallbacks `.user-tagline-compact-username` and `.user-username-component` — [dom.ts](https://github.com/thieleju/chess-com-insights/blob/HEAD/src/content/dom.ts) [code, pushed 2026-12-23]

**Expected rating change (Lichess only)**
- LiChess Tools (10K Chrome users, updated 2026-12-18, MIT) has an off-by-default "Show player rating deviation" option. It adds "Predicted rating change: win draw loss" to the hover text on a player's ratings — [Store](https://chromewebstore.google.com/detail/langlhlcknngldkeliapahbhbcmlcbcj), [tool.js](https://github.com/Siderite/lichessTools/blob/HEAD/tools/showDeviation/tool.js) [code]
- It reads both players' `rating`, `rd` and `prov` from the Lichess API and skips provisional ratings — [tool.js](https://github.com/Siderite/lichessTools/blob/HEAD/tools/showDeviation/tool.js) [code]
- It also shows the rating gap in the Lichess lobby, on by default — [lobbyRatingDiff](https://github.com/Siderite/lichessTools/blob/HEAD/tools/lobbyRatingDiff/context.md) [docs]

**Tilt blockers (act on your own losses, no odds)**
- EloGuard (71 users, 2026-07-17): locks Play at a rating floor, a target, or after consecutive rating drops — [Store](https://chromewebstore.google.com/detail/jeephfmfnonhlgeodhpjagafacjaalph) [listing]
- Tilt Breaker for Chess.com (11 users, 2026-12-25): three losses in a row locks that game type for an hour — [Store](https://chromewebstore.google.com/detail/mlgoicfnkagmamkhegjjfnckhbahefal) [listing]
- Tilt Breaker for Lichess (6 users) — [Store](https://chromewebstore.google.com/detail/ppajmbmnfchaekapehmjmlbkdkjibimn); No Tilt Chess, daily loss limit — [Store](https://chromewebstore.google.com/detail/eefaeffhlgjoooofebfoclcnochlpenc) [listing]
- Chess Tilt Detector: alert after 3 straight losses on either site — [GitHub](https://github.com/programmeryusha/chess_tilt_extension) [docs]
- Chess.com Streak Tracker (14 users): counts your own streaks — [Store](https://chromewebstore.google.com/detail/gfkiibdiaeofpaecianlnbimlfflakld) [listing]
- ChessTracker (41 users, 2026-07-01): own stats, "tilt after losses" leak, performance rating — [Store](https://chromewebstore.google.com/detail/ckkmenkmlhkndekpamhhomphgiplmnao) [listing]

### Inferences
- The LiChess Tools prediction looks wrong. The code divides ratings by 173.7178 and then also uses `10^(x/400)`, so expected score stays near 0.5. Re-running its formula for a 1500 player (RD 45) gave +2.8 / 0 / -2.8 against 1500, 1700 and 1900 alike. Standard Glicko-2 (volatility 0.06, same RDs) gave about +6.0/0/-6.0, +9.1/+3.1/-2.9 and +11.0/+4.9/-1.1. This is our own calculation, not a published bug report.
- Because Opponent Insights filters by colour first, its "lost 3 in a row" can skip games played with the other colour, so it is not a true session streak.
- Extensions that present raw streaks as "tilt" do not correct for opponent rating. The tilt studies below show that matters.
- An extension using only on-page ratings needs no API calls, unlike the opponent-stat extensions above whose data source is known.

### Gaps
- Searches covered web search, Chrome store searches, the top Firefox results for "chess.com" and GitHub. Greasy Fork's script search did not return usable data, so userscripts are **not** covered.
- Closed-source extensions were not installed or unpacked. Absence from these searches does not prove that no odds overlay exists.

## Which GitHub/Kaggle projects predict chess outcomes before play from online game data?

### Takeaway
Yes, and one is very close to Chess Odds: harryliu2006/chesscom-outcome-prediction (November 2026) uses the chess.com API, rebuilds pre-game ratings the same way, and compares rating-only with form features on later games. Its form features improved log loss by only about 0.003-0.006 and did not improve accuracy.

### Cited Findings

**Closest match: harryliu2006/chesscom-outcome-prediction** (0 stars, pushed 2026-11-20, no licence)
- Data: 46 Titled Tuesday 5+0 events in 2026, 90,795 games, 2,768 players; 88,637 after cleaning — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]
- It states that chess.com game ratings are post-game and sets pre-game rating to the rating after the player's previous game — [README](https://github.com/harryliu2006/chesscom-outcome-prediction) [docs]; the lookup uses only games that ended earlier — [features.py](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/src/features.py) [code]
- Its rebuilt ratings match the previous round's post-game rating 99.97% of the time — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]
- Table fields: `white_rating_pre`, `black_rating_pre`, `rating_diff`, `rating_mean`, `elo_expected`; 30-day `games_30d`, `score_vs_expected_30d`, `rating_change_30d`, `draw_rate_30d`; label white/draw/black — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]
- Excluded as leakage: moves, opening, termination, end time, current profile fields — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]
- Split: train on the first 40 events, test once on the last 6 (12,144 games), with 5 expanding-window folds — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]

| Test result ([REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md)) | Log loss | Brier | Accuracy |
|---|---|---|---|
| Elo formula | 0.8429 | 0.4666 | 68.7% |
| Logistic regression, rating gap only | 0.7881 | 0.4568 | 68.8% |
| Logistic regression, 5 features | 0.7851 | 0.4559 | 68.7% |
| Boosted trees, 5 features | 0.7827 | 0.4549 | 68.8% |

- Elo was too confident at large gaps (at +500, White scored 0.89 vs Elo's 0.95). No model ever picked a draw as most likely. Recent rating change added nothing — [REPORT.md](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) [docs]

**Other projects**

| Project | Data and fields | Model, split, result | Leakage |
|---|---|---|---|
| [EdwinSJ/Chess-Outcome_Prediction](https://github.com/EdwinSJ/Chess-Outcome_Prediction) | chess.com CSV: game_num, Player, White/Black Elo, Result, Time Class/Control, Opening, Date, Start/End Time [code]. Repo description claims 3M+ games | Spark LR, GBT, RF; **draws dropped**; random 70/30 split; one GBT run AUC 0.748, accuracy 68.5% [code] | Uses game-attached Elo with no pre-game rebuild [code] |
| [Tanvib24](https://github.com/Tanvib24/chess-outcome-prediction) | Kaggle Lichess set, 19,113 games; ratings, rated flag, time control, opening | LR/tree/RF/GB; random stratified 80/20; best LR log loss 0.7627, accuracy 62.4% [docs] | Drops turns, status, moves. Adding turns and status lifts accuracy to 90.3%, shown as a leakage demo. Opening is still an input |
| [royqee/chess-win-prob-engine](https://github.com/royqee/chess-win-prob-engine) | 19,108 Lichess games; Elo gap, opening, early castling, early queen moves | LR on Elo gap Brier 0.21110 **beats** calibrated LightGBM 0.21168 [docs] | Uses in-game moves, so not pre-game |
| [Dimkaisaris](https://dimkaisaris.github.io/Predicting-Chess-Game-Outcomes-with-Machine-Learning) | 168,000+ Lichess games; Elo, time format, opening | RF/AdaBoost accuracy 0.548 vs 0.491 dummy; split not stated [docs] | Opening used |
| [BenGowen87](https://github.com/BenGowen87/chess-outcome-prediction) | 20,000+ online games; rating gap | Logistic regression, White win or not [docs] | None seen |
| [Graph-Chess](https://github.com/siddarth-c/Graph-Chess) | 65,053 KONECT games, 7,301 anonymous players; match history only | Graph neural net, 85/15 split, RMSE 0.6 [docs] | Not online-platform data |
| [BetChess](https://github.com/Thamgr/BetChess) | "Non-chess information" (Russian README) | 58% accuracy claimed, said to beat Elo alone [docs] | Not checked |
| [jake-p-bennett](https://github.com/jake-p-bennett/chess-win-probability), [vamann1](https://github.com/vamann1/chess-outcome-prediction) | Lichess; ratings plus material/clock or moves | In-game prediction [docs] | In-game by design |

**Tilt and streak studies**
- 11.3M Lichess games (April 2017), player fixed effects: next game is about 7 Elo weaker after a loss, 24 after five or more in a row, and about 0 after a 30+ minute break. The author gives 4-7 Elo as the honest range for one loss — [romanbreyten/chess-tilt](https://github.com/romanbreyten/chess-tilt) [docs]
- In that study 96% of the raw post-loss gap was explained by ratings, and a naive model gave the wrong sign (+4.4 Elo) because a loss lowers the rating at once — [same](https://github.com/romanbreyten/chess-tilt) [docs]
- 143,079 Lichess blitz games, 105 players: about 1.5% weaker after a loss than after a win — [michael-tech711/chess_tilt](https://github.com/michael-tech711/chess_tilt) [docs]
- One player's 1,000 chess.com bullet games: no tilt, and session history predicted no better than the rating gap — [Allez-01/chess-tilt-detector](https://github.com/Allez-01/chess-tilt-detector) [docs]

### Inferences
- EdwinSJ's Elo inputs are very likely post-game, since they are chess.com game ratings and harryliu2006 documents those as post-game. That would inflate its results. The repo's "2% precision improvement over Elo" also excludes draws.
- Do not compare log loss across projects: the player pools, draw rates and time controls differ. Chess Odds should report its gain over a rating-only model on its own data.
- A 7-24 Elo tilt effect moves an even game's expected score by roughly 1-3.5 points out of 100 (Elo formula), so small or zero gains from streak features are to be expected.
- Differences left for Chess Odds versus harryliu2006, based on its README and report: ordinary players rather than a titled event, several time controls, style features, conformal sets, points at stake, and an on-page display.
- Two harryliu2006 steps worth copying: test forfeit/no-show removal (it alone moved Elo log loss from 0.860 to 0.842), and split by whole blocks of time.

### Gaps
- Kaggle pages returned only a title, so no Kaggle notebook was read directly; Kaggle coverage is through GitHub projects using the same dataset.
- A Medium LightGBM post that adds a pre-game streak feature ([link](https://medium.com/@alunariz/predicting-chess-games-results-using-lightgbm-818f30b5a7c3)) and a Lichess blog on predicting outcomes from rating gap ([link](https://lichess.org/@/jk_182/blog/predicting-the-outcome-of-chess-games/rq4a5JR3)) returned 403 [snippet only].
- No project was re-run; metrics are the authors' own.
- No project using conformal prediction for chess outcomes appeared, but it was not searched for specifically.

## Which websites/apps offer opponent scouting, matchup odds, or tilt/streak analysis?

### Takeaway
Rating-based odds calculators and opponent-scouting sites both exist, but no site was found that takes two chess.com or Lichess usernames and returns win/draw/loss odds.

### Cited Findings
- **Elo Win Probability Calculator** (François Labelle): two ratings, or FIDE players rated 2400+, give win/draw/loss. Expected score is a normal curve, `erfc(-d / ((2000/7)*sqrt(2))) / 2`. Draws are modelled as worth about 0.6 pawns, with Elo per pawn = `exp(avg/1020)*26.59`. Last updated April 2021 — [wismuth.com](https://wismuth.com/elo/calculator.html) [docs]
- **PrepMate**: scouting report from chess.com, Lichess and FIDE. Its "prep target" is an opening with 15+ games scoring 10+ points below the player's own average for that colour; it also clusters positions — [GitHub](https://github.com/danish-puri/prepmate) [docs]
- **chess-prep**: Stockfish weakness report, opening tree, cheatsheet and practice bot; MIT — [GitHub](https://github.com/iwdissi-rl/chess-prep) [docs]
- **OpeningTree**: builds an opening tree from downloaded games with win percentages per move; GPL-3.0, 483 stars, pushed 2026-05-03 — [GitHub](https://github.com/openingtree/openingtree) [docs]
- **Aimchess**: scores six skills against same-rated players; its home page mentions no tilt, streak, scouting or odds feature — [aimchess.com](https://aimchess.com) [docs]
- **Chessboard Magic Opponent Prep**: compares two chess.com/Lichess profiles, including rating history; no win probability mentioned — [Lichess blog](https://lichess.org/@/HollowLeaf/blog/opponent-prep-updated/uk1kdQWg) [snippet]
- **ChessMonitor**: pattern statistics across linked accounts, including chess.com — [Lichess blog](https://lichess.org/@/ChessMonitor_Stats/blog/introducing-chessmonitor/FWt5cR1E) [snippet]
- **Lichess Insights** source defines dimensions such as result, termination, colour, opening, opponent strength, move time, castling side and queen trade, and metrics such as performance, rating change and opponent rating. No streak or tilt dimension appeared in the lines read — [InsightDimension.scala](https://github.com/lichess-org/lila/blob/HEAD/modules/insight/src/main/InsightDimension.scala), [InsightMetric.scala](https://github.com/lichess-org/lila/blob/HEAD/modules/insight/src/main/InsightMetric.scala) [code]
- **chess-tilt dashboard**: enter a rating to see the average tilt effect at that level, not for a named player — [app](https://chess-tilt.streamlit.app), [GitHub](https://github.com/romanbreyten/chess-tilt) [docs]

### Inferences
- Chess Odds' castling and queen-trade style fields mirror Lichess Insights dimensions; what differs is testing whether they predict results.
- A generic Elo calculator is not fitted to chess.com ratings. The harryliu2006 result (Elo 0.843 vs fitted 0.788 log loss) suggests a fitted curve is the main gain, at least in that player pool.

### Gaps
- OpeningTree's site returned no readable text and the ChessMonitor blog returned 403. How ChessMonitor computes its figures, and whether it analyses streaks, is unknown.
- Paid areas of Aimchess and chess.com Insights were not seen.

## Does chess.com or Lichess itself show pre-game odds or rating change?

### Takeaway
Chess.com already shows the exact points at stake at the start of every live game, so Chess Odds' "K about 16" estimate duplicates a native and more accurate figure. No native pre-game win probability was found on either site.

### Cited Findings
- Live chess: a chat message at the start of the game shows the exact points gained or lost for a win, draw or loss, and those points "will always be the result" — [Chess.com Help](https://support.chess.com/en/articles/8614529-how-many-points-do-i-get-for-winning-how-do-i-know) [docs]
- Daily chess: Info tab, then Rating Adjustment, shows the same three values — [Chess.com Help](https://support.chess.com/en/articles/8614529-how-many-points-do-i-get-for-winning-how-do-i-know) [docs]
- The help page does not give the formula — [Chess.com Help](https://support.chess.com/en/articles/8614529-how-many-points-do-i-get-for-winning-how-do-i-know) [docs]
- Lichess: a forum thread asks for win/draw/loss points before each game, and a reply says they appear only when hovering over a challenge — [Lichess forum](https://lichess.org/forum/redirect/post/WTTrR86g) [snippet, undated]
- Lichess's API exposes `rating` and a separate `ratingDiff` per player — [API schema](https://github.com/lichess-org/api/blob/HEAD/doc/specs/schemas/GamePlayerUser.yaml) [code]

### Inferences
- The planned extension could read chess.com's own chat values instead of estimating them, keeping the K≈16 estimate as a labelled fallback, for example before a game exists.
- The new element for users would be the win/draw/loss odds and their uncertainty, not the rating change.

### Gaps
- The chat message was not seen in a live game, so its current wording and page markup are unconfirmed. Whether the mobile apps show it was not stated.
- Lichess's current behaviour was not confirmed in its interface or source. Whether its API `rating` is the pre-game value was not confirmed either; the schema does not say.
- Whether chess.com's rules allow an odds overlay during play was not researched.
