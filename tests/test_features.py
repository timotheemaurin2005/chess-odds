from chessodds.features import FORM, STYLE, expected, game_features, player_features
from chessodds.fetch import parse, recent_months


def g(i, score, post, tc="blitz", **kw):
    """Game i lasts 5 minutes and starts at i * 10 minutes."""
    return {"gid": str(i), "start": i * 600, "end": i * 600 + 300, "tc": tc, "white": i % 2, "score": score,
            "post": post, "opp_post": 1500, "result": "win" if score == 1 else "resigned", "opening": "C5",
            "plies": 60, "castle": 6, "caps": 3, "qtrade": 0, "low_time": 0, **kw}


def history(scores):
    rating, out = 1500, []
    for i, s in enumerate(scores):
        rating += 8 if s == 1 else -8 if s == 0 else 0
        out.append(g(i, s, rating))
    return out


SCORES = [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 0]


def test_rating_is_the_one_held_before_the_game():
    games = history(SCORES)
    target = g(12, 1, games[-1]["post"] + 8)
    assert player_features(games + [target], target["start"], "blitz")["rating"] == games[-1]["post"]


def test_target_and_later_games_cannot_change_features():
    games = history(SCORES)
    clean = player_features(games, 12 * 600, "blitz")
    for score, post in [(1, 2500), (0, 100)]:
        future = [g(12, score, post, opening="A0", plies=5), g(13, score, post)]
        assert player_features(games + future, 12 * 600, "blitz") == clean


def test_game_still_running_at_start_is_ignored():
    games = history(SCORES)
    running = g(11, 1, 3000, gid="x", end=12 * 600 + 1)
    assert player_features(games + [running], 12 * 600, "blitz") == player_features(games, 12 * 600, "blitz")


def test_streaks():
    assert player_features(history(SCORES), 7200, "blitz")["loss_streak"] == 3
    f = player_features(history(SCORES + [1]), 7800, "blitz")
    assert (f["loss_streak"], f["win_streak"]) == (0, 1)
    f = player_features(history(SCORES + [0.5]), 7800, "blitz")
    assert (f["loss_streak"], f["win_streak"]) == (0, 0)


def test_rating_needs_same_time_class():
    assert player_features(history(SCORES), 7200, "rapid") is None


def test_short_history_has_rating_only():
    f = player_features(history([1, 0]), 7200, "blitz")
    assert f["rating"] == 1500 and all(f[k] is None for k in FORM)


def test_swapping_players_mirrors():
    a = player_features(history(SCORES), 7200, "blitz")
    b = player_features(history([1] * 12), 7200, "blitz")
    ab, ba = game_features(a, b, "blitz"), game_features(b, a, "blitz")
    assert ab["diff"] == -ba["diff"] and ab["avg"] == ba["avg"]
    for k in FORM + STYLE:
        assert ab[f"w_{k}"] == ba[f"b_{k}"]
        assert ab[f"d_{k}"] is None or ab[f"d_{k}"] == -ba[f"d_{k}"]


def test_expected():
    assert expected(0) == 0.5 and abs(expected(400) - 10 / 11) < 1e-12


PGN = """[UTCDate "2026.11.03"]
[UTCTime "15:15:10"]
[ECO "C50"]

1. e4 {[%clk 0:03:00]} 1... e5 {[%clk 0:02:59]} 2. Qh5 {[%clk 0:02:50]} 2... Qf6 {[%clk 0:02:40]} 3. Qxf7+ {[%clk 0:00:10.5]} 3... Qxf7 {[%clk 0:02:00]} 4. O-O {[%clk 0:00:09]} 0-1"""


def test_parse():
    game = {"uuid": "u", "rated": True, "rules": "chess", "time_class": "blitz", "time_control": "180+2",
            "end_time": 1, "accuracies": {"white": 71.5, "black": 90}, "pgn": PGN, "white": {"username": "Ann", "rating": 1490, "result": "resigned"},
            "black": {"username": "Bob", "rating": 1510, "result": "win"}}
    row, opp = parse(game, "ann")
    assert opp == "Bob"
    assert (row["score"], row["post"], row["plies"], row["castle"], row["caps"]) == (0.0, 1490, 7, 4, 1)
    assert (row["qtrade"], row["low_time"], row["opening"]) == (1, 1, "C5")
    assert parse(game, "bob")[0]["low_time"] == 0
    assert row["accuracy"] == 71.5 and parse({**game, "accuracies": {}}, "ann")[0]["accuracy"] is None
    assert parse({**game, "rated": False}, "ann") is None


def test_recent_months_crosses_year():
    from datetime import datetime
    assert recent_months(datetime(2027, 1, 5)) == ["2026/12", "2027/01"]
