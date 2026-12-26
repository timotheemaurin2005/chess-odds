# Rivals cover parts of Chess Odds

**Yes, the main parts have been built, but we found no project that combines them and no chess.com overlay showing pre-game win, draw and loss odds.** The closest model is [harryliu2006/chesscom-outcome-prediction](https://github.com/harryliu2006/chesscom-outcome-prediction). It uses chess.com data, rebuilds pre-game ratings the same way, and tests recent form against ratings alone on 12,144 later games. The closest overlays show an opponent's record, streaks and "tilt", but no odds. The largest streak study covers about 241 million chess.com games and finds that a random advantage in one game does not carry into the next. Chess Odds is therefore new mainly in its combination: odds on the page, a test of playing style, and prediction sets. Its interim results do not yet show that form or style improves on ratings, and its planned sample is probably too small to settle that. Not finding a rival does not prove that none exists: userscripts were not covered, and closed-source extensions were judged only by their store listings.

*Checked 26 December 2026. Chess Odds figures are interim, taken from `docs/results.json`, `docs/streaks.json` and the code on that date. Data collection is still running.*

## The closest projects each cover one part

The table compares Chess Odds with the nearest project of each kind: a prediction model, a chess.com overlay, a rating-change overlay and a streak study. Other projects' scores are their authors' own, and none was re-run. Log loss (lower is better) **cannot be compared between projects**, because player pools and draw rates differ.

| | **Chess Odds** (interim) | **harryliu2006** (model) | **Opponent Insights** (chess.com and Lichess overlay) | **LiChess Tools** (Lichess overlay) | **FlawChess** (streak study) |
|---|---|---|---|---|---|
| **Data** | Public chess.com bullet, blitz and rapid games, Oct–Dec 2026. 2,947 games used for modelling; 238,768 for streaks | 90,795 Titled Tuesday 5+0 games, 2,768 players; 88,637 after cleaning | An opponent's last 64 games | The two players on the page | 2,670,215 rated Lichess games, 4,487 players |
| **Schema** | One row per game: rating gap, average rating, time class, then 5 form and 11 style fields for each side and their difference | One row per game: both pre-game ratings, gap, mean, Elo expectation, four 30-day form fields | Per opponent: current and highest rating, streaks, `tilt` flag, results, openings, move times | `rating`, `rd` (rating uncertainty), `prov` (provisional) | Not reviewed at field level |
| **Pre-game rating** | Rebuilt from the player's previous game in that time class | Same method; 99.97% match the previous round | Not needed: no outcome model | Live rating | Within-player comparison; pre-game handling not checked |
| **Model** | Elo with draws (Davidson model), White term, fitted slope; boosted trees as challenger | Elo, logistic regression, boosted trees | None | Rating-change formula | Score against a fitted expectation |
| **Evaluation** | Time-ordered; 349 test games; intervals resample whole players | Time-ordered; 12,144 test games, scored once; 5 expanding folds | None found | None found | 939,376 games in the controlled sample, with intervals |
| **Streaks and style** | Both tested. Neither passes the acceptance rule yet | Form only | Three straight losses = "on tilt" | None | Streaks, breaks, session length |
| **Display** | Odds and estimated points beside the rating; also a local app | None | Panel on the game page | Predicted change in hover text, off by default | Article and report |
| **Source** | Local code | [Report](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md) | [API schema](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights/blob/main/api/README.md), [tilt rule](https://github.com/cristianrgreco/chess.com-lichess-opponent-insights/blob/main/api/src/core/analytics.js) | [Code](https://github.com/Siderite/lichessTools/blob/HEAD/tools/showDeviation/tool.js) | [Report](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md) |

**harryliu2006 is the project to measure against.** Its test log loss was 0.8429 for the Elo formula, 0.7881 for a fitted curve on the rating gap, and 0.7851 after adding form ([report](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md)). Most of the gain came from **refitting the curve**. Form added about 0.003, a small gain that was still clear of zero, and accuracy stayed near 68.8%.

**Weaker projects show why the rating rebuild matters.** Chess.com's API gives each player's rating [after the game finished](https://www.chess.com/news/view/published-data-api), so using it directly leaks the result. [EdwinSJ's project](https://github.com/EdwinSJ/Chess-Outcome_Prediction) uses the ratings attached to each game with no rebuild, drops draws and splits games at random. Its 68.5% accuracy is very likely inflated.

**The overlays describe opponents; they do not forecast.** [Chess Tilt Radar](https://github.com/PetrosyanDev/chrome-chess-tilt-extension/blob/HEAD/src/content/config/constants.js) labels a player "tilting" after seven losses in ten games, with no adjustment for opponents' ratings. The LiChess Tools rating prediction also looks wrong: when we re-ran its formula, it gave a 1500 player about the same change against 1500 and 1900 opponents. That is our calculation, not a confirmed bug.

**Calculators and scouting sites fill other gaps.** [François Labelle's calculator](https://wismuth.com/elo/calculator.html) turns two ratings into win, draw and loss odds, but it is not fitted to chess.com. We found no site that takes two usernames and returns odds, which the Chess Odds app does.

## Streaks are real, but losing barely changes the next game

Two claims often get mixed up. Streaks do occur [more often than in shuffled games](https://pmc.ncbi.nlm.nih.gov/articles/PMC9902564/), but that does not mean a loss causes the next one. The strongest test, [Poignant (2026)](https://academic.oup.com/ej/advance-article/doi/10.1093/ej/ueag144/9032391), uses the small random advantage a player gets in one game and finds **no carry-over to the next**. We read its abstract, its [data guide](https://zenodo.org/records/23976467/files/README.pdf) and a [member's summary](https://www.chess.com/blog/MarceloMonclaro/does-winning-make-you-play-better-what-241-million-chess-com-games-reveal), not the paywalled article.

Studies that only observe players find a small dip after long losing runs. Chess Odds agrees with them in size:

| Points per 100 games, against expectation | Chess Odds (interim) | FlawChess |
|---|---|---|
| After 1 loss | −0.6 | −0.2 |
| After 3 losses | −0.9 | −0.5 |
| After 5 losses | −2.4 (5 or more) | −1.6 |
| After 6 or more losses | included above | −2.0 |

A third analysis, of 11.3 million Lichess games, finds about [−7 Elo after a loss and −24 after five or more](https://github.com/romanbreyten/chess-tilt). Two points per 100 games is worth only about 14 Elo in an even game. Chess Odds should say that players score slightly below their rating after long losing runs. It should **not** say that losing causes tilt, or that a break helps.

Evidence on style is thinner. A test on 11.6 million Lichess games found that a model allowing for matchups [barely beat Elo](https://arxiv.org/html/2502.10985v1) (0.6387 against 0.6391). We found no human-chess study measuring how much pre-game style, such as castling, queen trades or time trouble, adds beyond ratings.

## What is new in Chess Odds, and what is not

**Apparently new, within what we searched:**

- Win, draw and loss odds shown on the chess.com game page. The extension reads only what the page shows and makes no requests.
- A direct test of whether style fields improve predictions beyond ratings.
- Prediction sets for chess results. We ran only two searches on this, and a 2026 thesis lists the idea as [future work](https://sal.aalto.fi/files/opinnot/kurssit/mat-2.kandi/esittelyt/ellissaavalainen-valmis.pdf).
- One project joining the forecast, the streak study and the display, for ordinary players in three time classes.

**Not new:**

- Rebuilding pre-game ratings, splitting by time and testing form. harryliu2006 did all three first, on far more test games.
- Flattening the Elo curve. Chess Odds' slope is 0.69 of Elo's. [FIDE data](https://en.chessbase.com/post/the-elo-rating-system-correcting-the-expectancy-tables) suggests 0.83, and [2 million amateur online games](https://www.chess.com/blog/Mensch-Maschine/how-likely-are-you-to-win-a-game-of-chess) work out at about 0.76.
- A White advantage. The fitted value is worth about 12 Elo points, close to the 11.78 in [Lichess's rating code](https://raw.githubusercontent.com/lichess-org/scalachess/master/rating/src/main/scala/glicko/model.scala).
- Points at stake. Chess.com already posts the [exact figures in the game chat](https://support.chess.com/en/articles/8614529-how-many-points-do-i-get-for-winning-how-do-i-know) when a live game starts.

## The design's main weakness is too little evidence

**The test cannot yet answer the main question.** Of the seven alternative models, none differs clearly from ratings alone on the 349 test games. The one chosen on validation data changed log loss by +0.005, with a 95% interval from −0.004 to +0.015. By our rule of thumb (games needed ≈ 16 ÷ gain), 349 games can reliably detect only gains of about 0.046, while harryliu2006's form gain was 0.003. The honest reading is "too small to detect", not "style does not matter".

**The planned crawl will not fix this.** At the current yield, 3,000 seed players would give roughly 1,400 test games, enough to detect a gain of about 0.011. A gain of 0.003 needs about 5,000 or more.

**Most games are nearly even.** Half of the modelling games have a rating gap of 14 points or less. This has two effects:

- The odds usually sit near 48% win, 4% draw, 48% loss, so the overlay will rarely tell a player much.
- The slope rests on few lopsided games, so odds at large gaps are uncertain. The app warns about this; the overlay does not.

**The points estimate is weaker than chess.com's own.** The overlay's estimate is usually within half a point, but one in ten misses by 19 points or more. Using a player's last 10 games, as the app does for usernames, cuts that to about 7. The likely reason is that chess.com's changes depend on [how certain each rating is](https://support.chess.com/en/articles/8566476-how-do-ratings-work-on-chess-com), which the model does not see.

**The prediction sets never include draws.** Overall coverage is 90.5%, close to the 90% target, but coverage of drawn games is **0%**. The average set holds 1.87 of the three results, so it usually says only "win or loss".

**The streak study has four gaps:**

- Its shuffle test shows that the order of results matters. It does not show why.
- Its grey band shows chance variation, not the uncertainty of the effect.
- It uses the standard Elo curve, although the project's own model finds that curve too steep.
- It keeps rematches, which FlawChess found run [worse after a loss](https://github.com/flawchess/flawchess/blob/main/stories/tilt/tilt-report.md) than games against new opponents.

**Permission for the overlay is not settled.** [Chess.com's guidance](https://support.chess.com/en/articles/9650547-what-is-the-pubapi-and-how-do-i-use-it) allows non-commercial extensions with their own look, and bans engine analysis, move suggestions and automation. Chess Odds appears to meet those terms. The guidance also tells extensions to use published APIs and not to scrape. It does not say whether reading ratings already on the page counts as scraping, or whether showing odds during a live game is acceptable.

## Six improvements, in priority order

1. **Ask chess.com about the overlay before publishing it.** Cover reading on-page ratings and showing odds during play. A refusal would change the product.
2. **Get at least 5,000 test games, ideally 10,000, from many players.** Add more lopsided pairings, and publish the smallest gain the test could detect.
3. **Test streaks on Poignant's public data.** The [Zenodo files](https://zenodo.org/records/23976467) hold about 240 million chess.com rows with both pre-game ratings and the previous five results. They could settle whether streaks improve predictions. They cannot test style.
4. **Show chess.com's exact points when they are available.** Keep the current estimate as a labelled fallback. The chat message's page markup still needs checking in a live game.
5. **Tighten the streak study.** Use a fitted curve, remove rematches, shuffle within blocks of 20 and 50 games, and add intervals that resample players.
6. **Make the overlay honest about weak cases.** Add the large-gap warning, and test the effect of removing no-shows. That step alone moved harryliu2006's Elo log loss from [0.860 to 0.842](https://github.com/harryliu2006/chesscom-outcome-prediction/blob/HEAD/REPORT.md).

## What we could not check

- **Not covered:** userscripts (Greasy Fork's search returned nothing usable) and Kaggle notebooks (pages returned only titles).
- **Blocked:** Lichess blog posts and a Medium article describing a model with a streak feature.
- **Not read in full:** the Poignant article, as noted above. Several other papers were read only as abstracts or through a page-reading tool.
- **Not installed:** any rival extension. Those without public code are described from their store listings.
- **Our own estimates:** the sample-size figures come from a simplified simulation without draws or repeated players, so real needs are higher.

## Conclusion

Chess Odds' best claim is not a better forecast. It is a clear, tested answer to a question that existing overlays skip: whether the streaks and habits they display predict anything. If the larger test finds no useful gain, that is still a result worth publishing, because "on tilt" badges are already in use and we found no such test behind them.

The product should follow the evidence. For now that means ratings-only odds on the page, with streaks and style shown as background and not as reasons to expect a win or a loss.
