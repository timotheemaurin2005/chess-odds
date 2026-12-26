// The models from chessodds/model.py and analysis/factors.py. tests/test_extension.py checks both give the same numbers.
// Points per unit of surprise from chess.com's rating deviation: same as k_from_rd in chessodds/features.py.
function kFromRd(rd, diff, typical) {
  const q = Math.LN10 / 400;
  const e = 1 / (1 + 10 ** (-diff / 400));
  const g2 = 1 / (1 + 3 * (q * 50 / Math.PI) ** 2);
  return Math.max(typical, q / (1 / rd ** 2 + q ** 2 * g2 * e * (1 - e)));
}

function whiteOdds(m, white, black, timeClass, unsettled, factorGap = 0) {
  const [low, high] = m.avg_range;
  const avg = Math.min(Math.max((white + black) / 2000, low), high);
  const balance = m.white_edge + Math.LN10 * m.slope * Math.exp(-m.fade * unsettled) * (white - black) / 400
    + 0.04 * factorGap; // POINTS_TO_BALANCE in chessodds/odds.py
  const draw = m.draw + m.draw_avg * avg + (timeClass === "blitz" ? m.draw_blitz : 0)
    + (timeClass === "rapid" ? m.draw_rapid : 0);
  const exp = [-balance / 2, draw, balance / 2].map(Math.exp);
  const total = exp[0] + exp[1] + exp[2];
  return exp.map((e) => e / total); // black wins, draw, white wins
}

// colour: "white", "black" or null when unknown, which averages both.
// Rating deviations default to a settled account.
function results(model, mine, theirs, timeClass, colour, myRd = 45, theirRd = 45, factorGap = 0) {
  const swing = Math.max(kFromRd(myRd, 0, 16), kFromRd(theirRd, 0, 16)) / 16;
  const unsettled = Math.log(Math.min(swing, 10));
  const asWhite = whiteOdds(model, mine, theirs, timeClass, unsettled, factorGap).reverse();
  const asBlack = whiteOdds(model, theirs, mine, timeClass, unsettled, -factorGap);
  return colour === "white" ? asWhite : colour === "black" ? asBlack : asWhite.map((p, i) => (p + asBlack[i]) / 2);
}

function pregameOdds(model, mine, theirs, timeClass, colour, myRd = 45, theirRd = 45) {
  const [win, draw, loss] = results(model, mine, theirs, timeClass, colour, myRd, theirRd);
  const expected = 1 / (1 + 10 ** ((theirs - mine) / 400));
  const k = kFromRd(myRd, mine - theirs, model.k[timeClass]);
  return { win, draw, loss, k, points: [1, 0.5, 0].map((score) => k * (score - expected)) };
}

const DRAWS = ["agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"];

// The parts of parse() in chessodds/fetch.py that the breakdown needs. Null if the game is out of scope.
function parseGame(game, username) {
  const pgn = game.pgn || "";
  if (!game.rated || game.rules !== "chess" || !["bullet", "blitz", "rapid"].includes(game.time_class) || !pgn) return null;
  const isWhite = game.white.username.toLowerCase() === username.toLowerCase();
  const [me, opp] = isWhite ? [game.white, game.black] : [game.black, game.white];
  const score = me.result === "win" ? 1 : opp.result === "win" ? 0 : DRAWS.includes(me.result) ? 0.5 : null;
  const tag = (name) => pgn.match(new RegExp(`\\[${name} "([^"]*)"\\]`))?.[1] || "";
  const start = Date.parse(`${tag("UTCDate").replaceAll(".", "-")}T${tag("UTCTime")}Z`) / 1000;
  if (score === null || Number.isNaN(start)) return null;
  const body = pgn.slice(pgn.indexOf("\n\n") + 2).replace(/\{[^}]*\}/g, "");
  const moves = body.match(/(?:[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?|O-O(?:-O)?)[+#]?/g) || [];
  const mine = moves.filter((_, i) => i % 2 === (isWhite ? 0 : 1));
  return { id: Number(game.url?.match(/(\d+)\/?$/)?.[1]), start, end: game.end_time, score, plies: moves.length,
    caps: mine.slice(0, 15).filter((m) => m.includes("x")).length };
}

// Same as player_exposures() in chessodds/factors.py: points per 100 games from each factor, using games before `start`.
// Null with fewer than 10 earlier games.
function factorPoints(full, games, start, timeClass) {
  const past = games.filter((g) => g.end <= start).sort((a, b) => a.end - b.end || a.start - b.start);
  if (past.length < 10) return null;
  const last = past.slice(-50);
  const mean = (key) => last.reduce((sum, g) => sum + g[key], 0) / last.length;
  const streak = (score) => {
    let n = 0;
    while (n < 6 && past.at(-1 - n)?.score === score) n += 1;
    return n;
  };
  const exposures = { loss_streak: streak(0), win_streak: streak(1), early_captures: mean("caps"), game_length: mean("plies") };
  return full.factors.map((f) => {
    const z = (exposures[f.name] - f.mean[timeClass]) / f.sd[timeClass];
    return f.payoff * Math.min(Math.max(z, -4), 4);
  });
}

// Same as breakdown() in chessodds/odds.py: [label, points per 100 games] pairs that add up to the score above 50.
function factorBreakdown(full, mine, theirs, timeClass, colour, myPoints, theirPoints, myRd, theirRd) {
  const score = (rating, gap) => {
    const [win, draw] = results(full, rating, theirs, timeClass, colour, myRd, theirRd, gap);
    return 100 * (win + draw / 2);
  };
  let [gap, before] = [0, score(mine, 0)];
  const level = score(theirs, 0);
  const rows = [["Colour", level - 50], ["Rating", before - level]];
  full.factors.forEach((f, i) => {
    gap += myPoints[i] - theirPoints[i];
    const after = score(mine, gap);
    rows.push([f.label, after - before]);
    before = after;
  });
  return rows;
}

if (typeof module !== "undefined") module.exports = { pregameOdds, parseGame, factorPoints, factorBreakdown };
