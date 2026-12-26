# Chess Odds

**Who wins before the first move?** Give it two chess.com ratings or usernames and it returns your chance of a win, draw or loss, and the rating points at stake. It also tests two things players swear by: that losing streaks hurt, and that style matters beyond rating.

> Status: data collection is still running. Results will be added once the full sample is in.

## Run it

```bash
uv sync
uv run python -m chessodds.fetch 3000    # resumable, about 8 hours
uv run python -m chessodds.model         # trains, tests, writes docs/results.json
uv run python -m analysis.factors        # factor model; run after chessodds.model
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

**Why?** shows what moved the odds, from both players' games before that one. It covers rated games from this month and last. Nothing appears during a game, because chess.com has not said whether that is allowed. Compatible with Chess.com; not affiliated with or endorsed by it.

## How it works

- **Data.** Public chess.com games from October to December 2026. Players are sampled from 12 countries, with no rating band allowed to dominate. Requests go one at a time. Usernames are stored only as salted hashes once a player has been fetched, and no game data is published.
- **The trap.** chess.com lists each player's rating *after* the game, so a model fed those numbers can read the result from its own inputs. Ratings here are rebuilt from each player's previous game, and tests check that changing a game's result or any later game leaves its inputs unchanged.
- **Models.** The Elo formula, then a ratings-only model (Davidson's version of Elo, which adds draws), then the factor model below.
- **Rating at stake.** Elo's formula scaled by how quickly your rating moves. chess.com publishes each rating's uncertainty (RD), and real changes follow Glicko's formula with a floor of about 16. A brand new account can move 7 times more than a settled one.
- **New accounts.** The odds lean less on the rating gap when either rating is unsettled, by an amount fitted to real games.
- **Prediction sets.** Split conformal prediction gives a set of results that contains the real one about 90% of the time.
- **Streaks.** Players are compared with themselves. The baseline shuffles each player's own results, which removes the bias that makes streaks look meaningful in short records.

## A factor model of chess

Results are split into factors the way a multi-asset model splits returns. Ratings are the market. Losing streaks are momentum, playing below your usual rating is value, rest is liquidity, and early captures or long games are style.

1. **Exposures.** Each factor is measured from a player's earlier games only.
2. **Payoffs.** Scores are regressed on all factors, pooled with player-clustered errors and week by week (Fama-MacBeth).
3. **Ladder.** Groups are added one at a time. A factor stays only if its t-stat is above 3 and it does not worsen predictions of later games.
4. **Breakdown.** The app and extension show what each factor adds, in points per 100 games. The parts add up exactly.

Interim results: losing streaks, early captures and long games stay. The gain over ratings is real but small, and most of a result cannot be predicted before the game.

![What each factor is worth](docs/factor_payoffs.png)

## Limits

- The later games that test the factors also helped choose them, so the measured gain is slightly flattering.
- Factor payoffs are associations. Capturing early does not necessarily win games.
- Matchmaking pairs similar ratings, so odds for large gaps rest on few games.
- The 90% figure is an average. It can be lower for some groups, draws above all, and it assumes future games resemble past ones.
- The streak study shows association, not cause: players choose when to stop.
- Country lists are not a random sample of players.
- Only chess.com bullet, blitz and rapid ratings are supported. Lichess and FIDE ratings are on different scales.
