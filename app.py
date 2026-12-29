import json
import re
from datetime import datetime, timezone
from pathlib import Path

import altair as alt
import joblib
import pandas as pd
import streamlit as st

from chessodds.factors import player_exposures
from chessodds.features import k_from_rd, player_features
from chessodds.fetch import TIME_CLASSES, fetch_month, get, recent_months
from chessodds.odds import COLOURS, breakdown, by_family, idiosyncratic, has_history, odds, plausible, rating_change

# Typical rating deviation by games played, from a sample of chess.com players.
ACCOUNTS = {"Settled (50+ games)": 45, "Fairly new (15 to 50 games)": 80, "New (under 15 games)": 130}

FINAL = json.loads(Path("docs/final_test.json").read_text())  # the factors are used only if they passed

st.set_page_config(page_title="Chess Odds", page_icon="♞", layout="wide")
st.html(Path("style.css"))
code = "\n".join(Path("board", f).read_text() for f in ("kernel.js", "host.js", "board.js"))
st.html(f'<div class="board-figure" aria-hidden="true"></div><script>(() => {{{code}}})()</script>', unsafe_allow_javascript=True)


@st.cache_resource
def load_model():
    return joblib.load("models/model.joblib")


@st.cache_data(ttl=3600, max_entries=200, show_spinner="Reading recent games from chess.com…")
def load_games(username):
    return [row for month in recent_months() for row, _ in fetch_month(username, month)]


@st.cache_data(ttl=3600, max_entries=200, show_spinner=False)
def load_rd(username, tc):
    return get(f"player/{username}/stats")[f"chess_{tc}"]["last"]["rd"]


def signed(x):
    return f"{x:+.0f}" if round(x) else "0"


def show(tab, probs, diff, k, history=False):
    with st.container(key=f"odds-{tab}"):
        for col, name, p in zip(st.columns(3), ("Win", "Draw", "Loss"), probs):
            col.metric(name, f"{p:.0%}")
        label = ", ".join(f"{name} {p:.0%}" for name, p in zip(("win", "draw", "loss"), probs))
        parts = "".join(f'<div class="{name}" style="flex: {p:.4f}"></div>' for name, p in zip(("win", "draw", "loss"), probs))
        st.html(f'<div class="odds-bar" role="img" aria-label="{label}">{parts}</div>')
    st.caption(f"90% prediction set: **{' or '.join(plausible(saved, probs, history))}**. "
               "Sets built this way contain the real result about 9 times in 10, "
               "but they usually miss draws, which are only about 1 game in 20.")
    change, average = rating_change(diff, k, probs)
    st.subheader("Rating at stake")
    with st.container(key=f"stake-{tab}"):
        for col, name, c in zip(st.columns(4), ("If you win", "If you draw", "If you lose", "Average"), (*change, average)):
            col.metric(name, f"{average:+.1f}" if name == "Average" else signed(c))
    st.caption("Your rating is still settling, so it moves faster than usual." if k > 20 else
               "Estimated from real rating changes. New accounts move up to about 7 times more.")


saved = load_model()
st.title("Chess Odds")
st.write("Your chance of winning a chess.com game, before the first move.")
by_rating, by_name, findings = st.tabs(["By rating", "By username", "Findings"])

with by_rating:
    form, answer = st.columns([5, 7], gap="large")
    with form:
        with st.container(key="pair-rating"):
            a, b = st.columns(2)
            mine = a.number_input("Your rating", 100, 3500, 1200, 10)
            theirs = b.number_input("Opponent's rating", 100, 3500, 1250, 10)
            a, b = st.columns(2)  # a new row, so Tab moves left to right
            tc = a.selectbox("Time control", TIME_CLASSES, index=1, key="tc1", format_func=str.capitalize)
            colour = b.selectbox("Your colour", list(COLOURS), index=2, key="colour1")
        my_rd = ACCOUNTS[st.selectbox("Your account", list(ACCOUNTS))]
        their_rd = ACCOUNTS[st.selectbox("Opponent's account", list(ACCOUNTS))]
    me, their_k = {"rating": mine, "k": k_from_rd(my_rd)}, k_from_rd(their_rd)
    with answer:
        show("rating", odds(saved, me, {"rating": theirs, "k": their_k}, tc, colour), mine - theirs,
             k_from_rd(my_rd, mine - theirs, saved["k"][tc]))
        gap = abs(mine - theirs)
        similar = next(n for right, n in saved["gap_counts"] if gap <= right)
        if similar < 200:
            st.warning(f"Only {similar} games in the data had a rating gap this size, so treat these odds as rough.")

    st.subheader("Against other opponents")
    ratings = range(max(100, mine - 400), min(3500, mine + 400) + 1, 50)
    curve = pd.DataFrame([odds(saved, me, {"rating": r, "k": their_k}, tc, colour) for r in ratings],
                         columns=["Win", "Draw", "Loss"]) * 100
    curve["Opponent rating"] = ratings
    # Not st.line_chart: that one zooms when the page is scrolled over it.
    st.altair_chart(alt.Chart(curve.melt("Opponent rating", var_name="Result", value_name="Chance (%)")).mark_line().encode(
        alt.X("Opponent rating", scale=alt.Scale(zero=False, nice=False), axis=alt.Axis(format="d")),
        alt.Y("Chance (%)", scale=alt.Scale(domain=[0, 100])),
        alt.Color("Result", scale=alt.Scale(domain=["Win", "Draw", "Loss"], range=["#130e0a", "#9a9085", "#144bb7"]),
                  legend=alt.Legend(orient="bottom", title=None)),
        tooltip=["Result", "Opponent rating", alt.Tooltip("Chance (%)", format=".0f")]))



def key_findings():
    """The results in everyday words: what is well established, then the small patterns that are only leads."""
    factors, streaks, attribution, summary = (json.loads(Path(f"docs/{name}.json").read_text())
                                              for name in ("factors", "streaks", "attribution", "summary"))
    lead = odds(saved, {"rating": 1400, "k": 16}, {"rating": 1200, "k": 16}, "blitz", "Random")
    games, weight = summary["games"], {name: f["weight"] for name, f in factors["factors"].items()}
    tilt = 100 * streaks["vs_current_rating"]["after_5plus_losses"]["effect"]
    clear = [
        (f"{100 * lead[0]:.0f}%", "Rating matters most",
         "That is your chance of winning a blitz game when you are rated 200 points higher (1400 against 1200)."),
        (f"{100 * attribution['risk']['idiosyncratic_share']:.0f}%", "Most of a single game is still open",
         "That share of the ups and downs in results could not be predicted, even knowing ratings, streaks and style. Players are "
         "usually matched with someone close to their own rating."),
        (f"{games['Bullet']['Losses on time %']:.0f}%", "In bullet, the clock beats you as often as your opponent",
         f"About half of bullet losses are on time. In rapid it is only {games['Rapid']['Losses on time %']:.0f}%."),
        (f"{games['All']['White scores, points per 100']:.0f}–{100 - games['All']['White scores, points per 100']:.0f}",
         "White has a small edge", "Out of every 100 points, White takes slightly more than half."),
    ]
    small = [
        (f"{tilt:+.1f}", "Long losing streaks hurt a little", "Players scored slightly worse than their rating predicts after five or more losses in a row."),
        (f"{weight['early_captures']:+.1f}", "Taking pieces early went with better results",
         "This is for players who capture more than usual in their first 15 moves."),
        (f"{weight['opening_edge']:+.1f}", "Playing openings that suit you helped", "This is for players with better past results than usual in the openings they play."),
        (f"{weight['queen_trades']:+.1f}", "Trading queens early did not help", "Players who often swap queens in the first 20 moves scored slightly worse."),
    ]

    def rows(items):
        return '<ul class="findings">' + "".join(
            f"<li><strong>{figure.replace('-', '−')}</strong><div><b>{title}</b><p>{text}</p></div></li>" for figure, title, text in items) + "</ul>"

    st.subheader("Key findings")
    st.write(f"What {games['All']['Games']:,.0f} chess.com games say, in plain words.")
    st.html(rows(clear))
    st.markdown("#### Small patterns")
    st.write("Extra points per 100 games, where a win is 1 point and a draw is half. These are small, and together they did not reliably "
             "improve the odds on new players. Treat them as interesting, not as advice.")
    st.html(rows(small))


with findings:
    if all(Path(f"docs/{name}.json").exists() for name in ("factors", "streaks", "attribution", "summary")):
        key_findings()
    if Path("docs/factors.json").exists():
        report = json.loads(Path("docs/factors.json").read_text())
        st.subheader("What decides a game besides rating?")
        st.write("Chess results split into factors, like the returns of an investment. Every factor stays in, with weak or "
                 "noisy ones shrunk towards zero.")
        st.info(f"Final test on {FINAL['matchups']:,} games from new players: the factors "
                + ("beat ratings alone. " if FINAL["passed"] else "did not reliably beat ratings alone, so the odds use ratings only. ")
                + f"Change in log loss {FINAL['difference']:+.4f}, 95% range {FINAL['ci'][0]:+.4f} to {FINAL['ci'][1]:+.4f}. Below zero is better.")
        st.write("Everything below comes from the players used to build the model, so it is a lead, not a confirmed result.")
        st.table(pd.DataFrame([{"Method or step": name.replace("+", "\\+"), "Gain": f"{r['gain']:.2f}", "95% range": f"{r['ci'][0]:.2f} to {r['ci'][1]:.2f}"}
                               for name, r in report["comparison"].items()]).set_index("Method or step"))
        st.caption("Drop in squared error against no factors, on later games of players left out of the fitting. Higher is better. "
                   "Rows starting with + add one family at a time. The gains are small: most of a chess result cannot be "
                   "predicted before the game.")
        st.image("docs/factor_payoffs.png")
        st.caption(f"Measured on {report['history_games']:,} games. These are links, not causes.")
        st.image("docs/factor_weeks.png")
    if Path("docs/attribution.json").exists():
        risk = json.loads(Path("docs/attribution.json").read_text())["risk"]
        st.subheader("Factor profit and loss")
        st.image("docs/factor_pnl.png")
        st.write("How much of a result each part explains, split like a return:")
        st.table(pd.DataFrame({"Share of variance": [f"{100 * risk[k]:.1f}%" for k in ("market_share", "factor_share", "idiosyncratic_share")]},
                              index=["Market: ratings and colour", "Factors", "Idiosyncratic risk"]))
        st.caption("Idiosyncratic risk is what the model cannot explain: chance on the day, plus any skill it does not measure.")
    if Path("docs/summary.json").exists():
        data = json.loads(Path("docs/summary.json").read_text())
        st.subheader("The data")
        st.table(pd.DataFrame(data["games"]).T.map(lambda v: f"{v:,.0f}" if abs(v) >= 100 or v == int(v) else f"{v:.1f}"))
        st.image("docs/factor_correlations.png")
        st.caption("How much the factors overlap. Two strongly linked factors share credit for the same results.")
    st.subheader("Do losing streaks matter?")
    if Path("docs/streaks.png").exists():
        st.image("docs/streaks.png")
        st.caption("Each player is compared with their own average. The shaded band is idiosyncratic risk: what streaks look like when results come in random order.")
    st.subheader("Are the odds right?")
    st.image("docs/calibration.png")
    st.caption("When the model says 60%, White should score about 60%. Tested on games played after the training data.")

# Last, because a bad username stops the script and would leave Findings empty.
with by_name:
    form, answer = st.columns([5, 7], gap="large")
    with form, st.form("players"):
        a, b = st.columns(2, vertical_alignment="bottom")
        names = [a.text_input("Your chess.com username").strip(), b.text_input("Opponent's username").strip()]
        a, b = st.columns(2)  # a new row, so Tab moves left to right
        tc = a.selectbox("Time control", TIME_CLASSES, index=1, key="tc2", format_func=str.capitalize)
        colour = b.selectbox("Your colour", list(COLOURS), index=2, key="colour2")
        submitted = st.form_submit_button("Work out the odds", type="primary")
    with answer:
        if submitted:
            now, players, games = datetime.now(timezone.utc).timestamp(), [], []
            for name in names:
                if not re.fullmatch(r"[A-Za-z0-9_-]{2,30}", name):
                    st.error("Enter two chess.com usernames.")
                    st.stop()
                try:
                    games.append(load_games(name.lower()))
                except RuntimeError:
                    st.error("chess.com is not responding right now. Try again in a minute.")
                    st.stop()
                players.append(player_features(games[-1], now, tc))
                if players[-1] is None:
                    st.error(f"No rated {tc} games found for {name} this month or last. Check the spelling, "
                             "try another time control, or use the By rating tab.")
                    st.stop()
            me, opp = players
            diff = me["rating"] - opp["rating"]
            try:
                rds = [load_rd(name.lower(), tc) for name in names]
            except (RuntimeError, KeyError, TypeError):
                k = me["k"]  # no published uncertainty: use how fast the rating moved recently
            else:
                me["k"], opp["k"] = (k_from_rd(rd) for rd in rds)
                k = k_from_rd(rds[0], diff, saved["k"][tc])
            plain = odds(saved, me, opp, tc, colour)
            enough = has_history(me) and has_history(opp)
            history = enough and "full" in saved and FINAL["passed"]
            if history:
                full = saved["full"]
                for player, rows in zip(players, games):
                    player["factors"] = {white: player_exposures(rows, now, tc, white, full["scale"], full["beta"]).to_dict()
                                         for white in (True, False)}
            st.write(f"**{names[0]}** ({me['rating']}) against **{names[1]}** ({opp['rating']})")
            probs = odds(saved, me, opp, tc, colour, history=True) if history else plain
            show("name", probs, diff, k, history)
            if history:
                parts = breakdown(saved, me, opp, tc, colour)
                st.subheader("What moves your odds")

                def points_table(rows):
                    text = [f"{v:+.1f}".replace("-0.0", "0.0").replace("+0.0", "0.0") for v in rows.values()]
                    return pd.DataFrame({"Points per 100 games": text}, index=list(rows))

                st.table(points_table(by_family(saved, parts)))
                with st.expander("Show every factor"):
                    st.table(points_table(parts))
                st.caption(f"An even game is worth 50 points per 100 games. These add up to {50 + sum(parts.values()):.1f} for you.")
            risk = float(idiosyncratic(probs))
            st.caption(f"Idiosyncratic risk: ±{risk:.0f} points on this one game, the part these odds cannot explain. It averages out: "
                       f"over 100 games like this it is about ±{risk / 10:.0f} per 100.")
            if not enough:
                st.info("These odds use ratings only. One of you has fewer than 10 games in the last 30 days, so recent form is not shown.")
            elif not history:
                st.info("These odds use ratings only. Recent form and style, below, did not reliably improve them on new players.")
            if enough:
                rows = {"Games in 30 days": "n_games", "Current winning streak": "win_streak",
                        "Current losing streak": "loss_streak", "Last 10: score above expected": "form10",
                        "Castles in": "castle_rate", "Loses on time": "loss_timeout", "Loses by resigning": "loss_resign",
                        "Short of time at the end": "low_time", "Early queen trades": "queen_trade"}
                whole = {"n_games", "win_streak", "loss_streak"}

                def text(p, key):
                    return "–" if p[key] is None else f"{p[key]:.0f}" if key in whole else f"{p[key]:.0%}"

                st.table(pd.DataFrame({n or "?": [text(p, key) for key in rows.values()]
                                       for n, p in ((names[0], me), (f"{names[1]} ", opp))}, index=list(rows)))
            st.caption("chess.com can take up to 12 hours to publish a game, so your last few may be missing.")
        else:
            st.write("Enter two chess.com usernames to see the odds between them.")
