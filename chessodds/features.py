"""Pre-game features. Everything here may only see games that ended before `start`."""
from collections import Counter
from math import log, log1p, pi

DAY = 86400
WINDOW = 30 * DAY
SESSION_GAP = 1800
MIN_HISTORY = 10
TYPICAL_K = 16
MAX_SWING = 10
K_WEIGHT = 2  # typical K counts as much as two units of surprise, about four even games

FORM = ["win_streak", "loss_streak", "form10", "session_games", "log_rest_h"]
STYLE = ["n_games", "opening_top", "castle_rate", "castle_move", "early_captures", "queen_trade",
         "plies", "low_time", "loss_timeout", "loss_resign", "loss_mate"]


def expected(diff):
    """Standard Elo expected score for a rating advantage of `diff`."""
    return 1 / (1 + 10 ** (-diff / 400))


def add_pre_ratings(games):
    """Sort by end time and add `pre`, the rating held before each game.

    chess.com reports ratings AFTER the game, so `pre` is the previous rating in the same time class.
    `opp_pre` is estimated by undoing the player's own rating change on the opponent's side.
    """
    last, out = {}, []
    for g in sorted(games, key=lambda g: (g["end"], g["start"])):
        pre = last.get(g["tc"])
        opp_pre = None if pre is None else g["opp_post"] + g["post"] - pre
        out.append({**g, "pre": pre, "opp_pre": opp_pre})
        last[g["tc"]] = g["post"]
    return out


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def player_features(games, start, tc):
    """Features for one player about to start a `tc` game at `start`; None without a known rating."""
    past = [g for g in add_pre_ratings(games) if g["end"] <= start]
    same = [g for g in past if g["tc"] == tc]
    if not same:
        return None
    f = {"rating": same[-1]["post"], "k": k_factor(past, tc)}
    past = [g for g in past if g["end"] > start - WINDOW]
    f["n_games"] = len(past)
    if len(past) < MIN_HISTORY:
        return {**dict.fromkeys(FORM + STYLE), **f}

    streak = 0
    for g in reversed(past):
        if g["score"] != past[-1]["score"]:
            break
        streak += 1
    f["win_streak"] = streak if past[-1]["score"] == 1 else 0
    f["loss_streak"] = streak if past[-1]["score"] == 0 else 0
    f["form10"] = mean(g["score"] - expected(g["pre"] - g["opp_pre"]) for g in past[-10:] if g["pre"] is not None)

    session, t = 0, start
    for g in reversed(past):
        if t - g["end"] > SESSION_GAP:
            break
        session, t = session + 1, g["start"]
    f["session_games"] = session
    f["log_rest_h"] = log1p((start - past[-1]["end"]) / 3600)

    # Top opening share per colour, so playing both sides does not look like variety.
    tops = [Counter(g["opening"] for g in past if g["white"] == w).most_common(1) for w in (0, 1)]
    f["opening_top"] = sum(t[0][1] for t in tops if t) / len(past)
    f["castle_rate"] = mean(g["castle"] is not None for g in past)
    for name, key in [("castle_move", "castle"), ("early_captures", "caps"), ("queen_trade", "qtrade"),
                      ("plies", "plies"), ("low_time", "low_time")]:
        f[name] = mean(g[key] for g in past)
    losses = [g["result"] for g in past if g["score"] == 0]
    for name, code in [("loss_timeout", "timeout"), ("loss_resign", "resigned"), ("loss_mate", "checkmated")]:
        f[name] = mean(r == code for r in losses)
    return f


def rating_features(white, black, tc, white_k=TYPICAL_K, black_k=TYPICAL_K):
    """`unsettled` is 0 for two settled ratings and grows with the faster-moving one."""
    return {"diff": (white - black) / 400, "avg": (white + black) / 2000,
            "unsettled": log(min(max(white_k, black_k, TYPICAL_K) / TYPICAL_K, MAX_SWING)),
            "blitz": int(tc == "blitz"), "rapid": int(tc == "rapid")}


BASE = list(rating_features(1500, 1500, "blitz"))


def game_features(white, black, tc):
    """Combine two `player_features` results into one model row."""
    row = rating_features(white["rating"], black["rating"], tc, white["k"], black["k"])
    for k in FORM + STYLE:
        w, b = white[k], black[k]
        row[f"w_{k}"], row[f"b_{k}"] = w, b
        row[f"d_{k}"] = None if w is None or b is None else w - b
    return row


def columns(names):
    return [f"{side}_{n}" for n in names for side in "wbd"]


def points(diff, k):
    """Rating change after a (win, draw, loss) with rating advantage `diff`."""
    return tuple(k * (score - expected(diff)) for score in (1, 0.5, 0))


def k_from_rd(rd, diff=0, typical=TYPICAL_K):
    """Points at stake per unit of Elo surprise, from chess.com's rating deviation (RD).

    This is Glicko's update with a floor. In 89 sampled ratings it matched real changes from RD 30 to 155.
    """
    q, e = log(10) / 400, expected(diff)
    g2 = 1 / (1 + 3 * (q * 50 / pi) ** 2)  # assumes a settled opponent, RD about 50
    return max(typical, q / (1 / rd**2 + q**2 * g2 * e * (1 - e)))


def k_factor(games, tc, typical=TYPICAL_K):
    """How fast this player's rating moves: actual change over Elo surprise in the last 10 `tc` games.

    Blended with `typical`, because wins over much weaker players carry little surprise and round up to a point.
    """
    recent = [g for g in add_pre_ratings(games) if g["tc"] == tc and g["pre"] is not None][-10:]
    surprise = sum(abs(g["score"] - expected(g["pre"] - g["opp_pre"])) for g in recent)
    change = sum(abs(g["post"] - g["pre"]) for g in recent)
    return (change + K_WEIGHT * typical) / (surprise + K_WEIGHT)
