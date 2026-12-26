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
    + 0.04 * m.factor_weight * factorGap; // POINTS_TO_BALANCE in chessodds/odds.py
  const draw = m.draw + m.draw_avg * avg + (timeClass === "blitz" ? m.draw_blitz : 0)
    + (timeClass === "rapid" ? m.draw_rapid : 0);
  const exp = [-balance / 2, draw, balance / 2].map(Math.exp);
  const total = exp[0] + exp[1] + exp[2];
  return exp.map((e) => e / total); // black wins, draw, white wins
}

// colour: "white", "black" or null when unknown, which averages both.
// Rating deviations default to a settled account.
function results(model, mine, theirs, timeClass, colour, myRd = 45, theirRd = 45, gapAsWhite = 0, gapAsBlack = 0) {
  const swing = Math.max(kFromRd(myRd, 0, 16), kFromRd(theirRd, 0, 16)) / 16;
  const unsettled = Math.log(Math.min(swing, 10));
  const asWhite = whiteOdds(model, mine, theirs, timeClass, unsettled, gapAsWhite).reverse();
  const asBlack = whiteOdds(model, theirs, mine, timeClass, unsettled, -gapAsBlack);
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
  const side = isWhite ? 0 : 1;
  const mine = moves.filter((_, i) => i % 2 === side);
  const square = (m) => m.replace(/[+#]+$/, "").slice(-2);
  const queenTrade = moves.slice(0, 40).some((m, i) => m.startsWith("Q") && m.includes("x")
    && moves[i + 1]?.includes("x") && moves[i + 1].includes(square(m)));
  const clocks = [...pgn.slice(pgn.indexOf("\n\n") + 2).matchAll(/%clk (\d+):(\d+):([\d.]+)/g)]
    .map(([, h, m, sec]) => h * 3600 + m * 60 + Number(sec)).filter((_, i) => i % 2 === side);
  const castle = mine.findIndex((m) => m.startsWith("O-O"));
  return { id: Number(game.url?.match(/(\d+)\/?$/)?.[1]), start, end: game.end_time, tc: game.time_class, white: isWhite, score,
    post: me.rating, oppPost: opp.rating, opening: tag("ECO").slice(0, 2), plies: moves.length,
    castle: castle < 0 ? null : castle + 1, caps: mine.slice(0, 15).filter((m) => m.includes("x")).length,
    queenTrade: queenTrade ? 1 : 0, lowTime: clocks.length ? Number(clocks.at(-1) < 0.1 * parseFloat(game.time_control)) : null };
}

const average = (values) => {
  const known = values.filter((v) => v !== null);
  return known.length ? known.reduce((a, b) => a + b, 0) / known.length : null;
};

// Same as exposures() in chessodds/factors.py, for the game a player is about to start. Null means unknown.
function exposures(past, start, timeClass, white) {
  const latest = {}; // last rating per time class
  const surprises = past.map((g) => {
    const pre = latest[g.tc];
    latest[g.tc] = g.post;
    return pre === undefined ? null : g.score - 1 / (1 + 10 ** ((g.oppPost + g.post - 2 * pre) / 400));
  });
  const last = past.slice(-50);
  const mean = (key) => average(last.map((g) => g[key]));
  const streak = (score) => {
    let n = 0;
    while (n < 6 && past.at(-1 - n)?.score === score) n += 1;
    return n;
  };
  const ratings = past.filter((g) => g.tc === timeClass).slice(-50).map((g) => g.post);
  const gap = start - past.at(-1).end;
  let session = gap > 1800 ? 0 : 1;
  while (session && session < past.length && past.at(-session).start - past.at(-session - 1).end <= 1800) session += 1;
  const book = {};
  let [edge, seen] = [0, 0];
  past.forEach((g, i) => {
    if (g.white !== white || surprises[i] === null) return;
    const [n, total] = book[g.opening] || [0, 0];
    book[g.opening] = [n + 1, total + surprises[i]];
    edge += (n + 1) * (total + surprises[i]) / (n + 11) - n * total / (n + 10);
    seen += 1;
  });
  return {
    win_streak: streak(1), loss_streak: streak(0), form10: average(surprises.slice(-10)),
    below_usual: ratings.length ? Math.min(Math.max(average(ratings) - ratings.at(-1), -200), 200) : null,
    session: Math.min(session, 30), rest: Math.log1p(Math.max(gap, 0) / 3600),
    early_captures: mean("caps"), queen_trades: mean("queenTrade"), castling: average(last.map((g) => (g.castle === null ? 0 : 1))),
    castle_move: mean("castle"), game_length: mean("plies"), time_trouble: mean("lowTime"),
    opening_edge: seen ? edge / seen : null,
  };
}

// Same as player_exposures() in chessodds/factors.py: points per 100 games from each factor, with each colour, using games
// before `start`. Null with fewer than 10 earlier games.
function factorPoints(full, games, start, timeClass) {
  const past = games.filter((g) => g.end <= start).sort((a, b) => a.end - b.end || a.start - b.start);
  if (past.length < 10) return null;
  const points = (white) => {
    const x = exposures(past, start, timeClass, white);
    return full.factors.map((f) => {
      if (x[f.name] === null) return 0; // unknown counts as average
      return f.payoff * Math.min(Math.max((x[f.name] - f.mean[timeClass]) / f.sd[timeClass], -4), 4);
    });
  };
  return { white: points(true), black: points(false) };
}

// Same as breakdown() in chessodds/odds.py: [label, points per 100 games, family] rows that add up to the score above 50.
function factorBreakdown(full, mine, theirs, timeClass, colour, myPoints, theirPoints, myRd, theirRd) {
  const score = (rating, gapAsWhite, gapAsBlack) => {
    const [win, draw] = results(full, rating, theirs, timeClass, colour, myRd, theirRd, gapAsWhite, gapAsBlack);
    return 100 * (win + draw / 2);
  };
  let [asWhite, asBlack, before] = [0, 0, score(mine, 0, 0)];
  const level = score(theirs, 0, 0);
  const rows = [["Colour", level - 50, "Colour"], ["Rating", before - level, "Rating"]];
  full.factors.forEach((f, i) => {
    asWhite += myPoints.white[i] - theirPoints.black[i];
    asBlack += myPoints.black[i] - theirPoints.white[i];
    const after = score(mine, asWhite, asBlack);
    rows.push([f.label, after - before, f.family]);
    before = after;
  });
  return rows;
}

if (typeof module !== "undefined") module.exports = { pregameOdds, parseGame, factorPoints, factorBreakdown };
