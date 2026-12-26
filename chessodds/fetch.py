"""chess.com public API client and a resumable crawl into data/games.db.

Usage: python -m chessodds.fetch SEED_PLAYERS
"""
import hashlib
import random
import re
import secrets
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

API = "https://api.chess.com/pub"
DB = Path("data/games.db")
TIME_CLASSES = ("bullet", "blitz", "rapid")
DRAWS = {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}
COUNTRIES = ["US", "GB", "IN", "BR", "DE", "FR", "ES", "PH", "PL", "CA", "AR", "TR"]
BANDS = [0, 600, 900, 1200, 1500, 1800, 2100]

# Targets come from Nov-Dec, with October as history. The cutoff leaves time for chess.com's cache to refresh.
MONTHS = ["2026/10", "2026/11", "2026/12"]
FIRST = datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp()
CUTOFF = datetime(2026, 12, 24, tzinfo=timezone.utc).timestamp()
TARGETS_PER_SEED = 5

COLUMNS = ["gid", "start", "end", "tc", "white", "score", "post", "opp_post", "result", "opening",
           "plies", "castle", "caps", "qtrade", "low_time", "accuracy"]

# The first 1,006 players were used to build and tune everything. The final test
# collects new players on GitHub's servers and skips any game with a player on the `seen` list of tuning players.
DEV = "SELECT pid FROM seeds WHERE rowid <= 1006"
DEV_TARGETS = f"SELECT * FROM targets WHERE seed IN ({DEV})"
SEEN = f"{DEV} UNION SELECT white FROM ({DEV_TARGETS}) UNION SELECT black FROM ({DEV_TARGETS})"
ID = 10  # leading characters of a player id kept on the seen list
FINAL_TARGETS = " AND ".join([f"SELECT * FROM targets WHERE substr(white, 1, {ID}) NOT IN (SELECT id FROM seen)",
                              f"substr(black, 1, {ID}) NOT IN (SELECT id FROM seen)"])

session = requests.Session()
session.headers["User-Agent"] = "chess-odds-research/0.1"


def get(path):
    """GET JSON, or None if the player does not exist. Retries rate limits and server errors."""
    for attempt in range(7):
        try:
            r = session.get(f"{API}/{path}", timeout=30)
            if r.status_code in (403, 404, 410):
                return None
            if r.ok:
                return r.json()
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError,
                requests.exceptions.JSONDecodeError):
            pass
        time.sleep(2 ** attempt)
    raise RuntimeError(f"chess.com kept failing on {path}")


def tag(pgn, name):
    m = re.search(rf'\[{name} "([^"]*)"\]', pgn)
    return m[1] if m else ""


def parse(game, username):
    """One archive game -> (row from username's side, opponent's username), or None if out of scope."""
    pgn = game.get("pgn", "")
    if not (game.get("rated") and game["rules"] == "chess" and game["time_class"] in TIME_CLASSES and pgn):
        return None
    white = game["white"]["username"].lower() == username.lower()
    me, opp = (game["white"], game["black"]) if white else (game["black"], game["white"])
    if me["result"] == "win":
        score = 1.0
    elif opp["result"] == "win":
        score = 0.0
    elif me["result"] in DRAWS:
        score = 0.5
    else:
        return None
    try:
        start = datetime.strptime(tag(pgn, "UTCDate") + tag(pgn, "UTCTime"), "%Y.%m.%d%H:%M:%S")
    except ValueError:
        return None

    body = pgn.split("\n\n", 1)[-1]
    moves = re.findall(r"(?:[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?|O-O(?:-O)?)[+#]?", re.sub(r"\{[^}]*\}", "", body))
    side = 0 if white else 1
    mine = moves[side::2]
    # shortcut: a queen capture answered on the same square counts as a queen trade; replay boards if it matters.
    qtrade = any(a.startswith("Q") and "x" in a and "x" in b and a.rstrip("+#")[-2:] in b
                 for a, b in zip(moves[:40], moves[1:41]))
    clocks = [int(h) * 3600 + int(m) * 60 + float(s) for h, m, s in re.findall(r"%clk (\d+):(\d+):([\d.]+)", body)]
    base = float(game["time_control"].split("+")[0])
    row = {
        "gid": game["uuid"], "start": start.replace(tzinfo=timezone.utc).timestamp(), "end": game["end_time"],
        "tc": game["time_class"], "white": int(white), "score": score, "post": me["rating"],
        "opp_post": opp["rating"], "result": me["result"], "opening": tag(pgn, "ECO")[:2], "plies": len(moves),
        "castle": next((i + 1 for i, m in enumerate(mine) if m.startswith("O-O")), None),
        "caps": sum("x" in m for m in mine[:15]), "qtrade": int(qtrade),
        "low_time": int(clocks[side::2][-1] < 0.1 * base) if len(clocks) > side else None,
        "accuracy": game.get("accuracies", {}).get("white" if white else "black"),  # only for reviewed games
    }
    return row, opp["username"]


def fetch_month(username, month):
    archive = get(f"player/{username.lower()}/games/{month}") or {"games": []}
    return [p for g in archive["games"] if (p := parse(g, username))]


def recent_months(now=None):
    now = now or datetime.now(timezone.utc)
    prev = (now.year, now.month - 1) if now.month > 1 else (now.year - 1, 12)
    return [f"{y}/{m:02d}" for y, m in (prev, (now.year, now.month))]


def connect(path=DB):
    path.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(path, timeout=60)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode = WAL")  # lets training read while a crawl writes
    db.executescript(f"""
        CREATE TABLE IF NOT EXISTS games (pid TEXT, {", ".join(COLUMNS)}, PRIMARY KEY (pid, gid)) WITHOUT ROWID;
        CREATE TABLE IF NOT EXISTS done (pid TEXT, month TEXT, PRIMARY KEY (pid, month));
        CREATE TABLE IF NOT EXISTS seeds (pid TEXT PRIMARY KEY, band INT);
        CREATE TABLE IF NOT EXISTS rejected (pid TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS targets (gid TEXT PRIMARY KEY, seed TEXT, white TEXT, black TEXT,
                                            start REAL, tc TEXT, white_score REAL);
        -- Usernames live here only until fetched; every other table holds salted hashes.
        CREATE TABLE IF NOT EXISTS queue (username TEXT, month TEXT, PRIMARY KEY (username, month));
        CREATE TABLE IF NOT EXISTS meta (salt TEXT);
        CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY);
    """)
    if "accuracy" not in [c["name"] for c in db.execute("PRAGMA table_info(games)")]:
        db.execute("ALTER TABLE games ADD COLUMN accuracy")
    if not db.execute("SELECT 1 FROM meta").fetchone():
        db.execute("INSERT INTO meta VALUES (?)", (secrets.token_hex(16),))
        db.commit()
    return db


def ingest(db, pid, username, month):
    parsed = fetch_month(username, month)
    marks = ",".join("?" * (len(COLUMNS) + 1))
    db.executemany(f"INSERT OR REPLACE INTO games VALUES ({marks})",
                   [(pid, *(row[c] for c in COLUMNS)) for row, _ in parsed])
    db.execute("INSERT OR IGNORE INTO done VALUES (?, ?)", (pid, month))
    return parsed


def drain(db, pid_of):
    for username, month in db.execute("SELECT username, month FROM queue").fetchall():
        pid = pid_of(username)
        if not db.execute("SELECT 1 FROM done WHERE pid = ? AND month = ?", (pid, month)).fetchone():
            ingest(db, pid, username, month)
        db.execute("DELETE FROM queue WHERE username = ? AND month = ?", (username, month))
        db.commit()


def seed_band(username):
    """Rating band of the player's latest live rating, or None if inactive since FIRST."""
    stats = get(f"player/{username}/stats") or {}
    last = [stats[k]["last"] for k in (f"chess_{tc}" for tc in TIME_CLASSES) if "last" in stats.get(k, {})]
    last = [x for x in last if x["date"] >= FIRST]
    if not last:
        return None
    rating = max(last, key=lambda x: x["date"])["rating"]
    return max(b for b in BANDS if b <= rating)


def add_seed(db, pid_of, username, band):
    pid, parsed = pid_of(username), []
    for month in MONTHS:
        parsed += ingest(db, pid, username, month)
    pool = [(r, o) for r, o in parsed if FIRST <= r["start"] and r["end"] < CUTOFF]
    for r, opp in random.sample(pool, min(TARGETS_PER_SEED, len(pool))):
        opp_id = pid_of(opp)
        white, black = (pid, opp_id) if r["white"] else (opp_id, pid)
        db.execute("INSERT OR IGNORE INTO targets VALUES (?,?,?,?,?,?,?)",
                   (r["gid"], pid, white, black, r["start"], r["tc"], r["score"] if r["white"] else 1 - r["score"]))
        i = MONTHS.index(datetime.fromtimestamp(r["end"], timezone.utc).strftime("%Y/%m"))
        db.executemany("INSERT OR IGNORE INTO queue VALUES (?, ?)", [(opp, m) for m in MONTHS[i - 1:i + 1]])
    db.execute("INSERT INTO seeds VALUES (?, ?)", (pid, band))
    db.commit()
    return parsed


def hasher(salt):
    return lambda username: hashlib.sha256((salt + username.lower()).encode()).hexdigest()[:16]


def country_names():
    names = [u for c in COUNTRIES for u in (get(f"country/{c}/players") or {"players": []})["players"]]
    if not names:
        raise RuntimeError("chess.com returned no players. It may be refusing requests from this machine.")
    random.shuffle(names)
    return names


def crawl(n_seeds):
    db = connect()
    pid_of = hasher(db.execute("SELECT salt FROM meta").fetchone()[0])
    drain(db, pid_of)
    names = country_names()
    counts = dict.fromkeys(BANDS, 0) | dict(db.execute("SELECT band, count(*) FROM seeds GROUP BY band").fetchall())
    # No band may pass a quarter of the sample so far, so a crawl can stop at any time and stay balanced.
    t0 = time.time()
    for username in names:
        if sum(counts.values()) >= n_seeds:
            break
        pid = pid_of(username)
        if db.execute("SELECT 1 FROM seeds WHERE pid = ?1 UNION SELECT 1 FROM rejected WHERE pid = ?1", (pid,)).fetchone():
            continue
        band = seed_band(username)
        if band is None:
            db.execute("INSERT OR IGNORE INTO rejected VALUES (?)", (pid,))
            db.commit()
            continue
        if counts[band] > 5 + sum(counts.values()) / 4:  # not marked rejected: a larger crawl may want this player
            continue
        add_seed(db, pid_of, username, band)
        counts[band] += 1
        drain(db, pid_of)
        if sum(counts.values()) % 10 == 0:
            print(f"{time.time() - t0:.0f}s seeds={counts}", flush=True)
    print("finished", counts, flush=True)


if __name__ == "__main__":
    crawl(int(sys.argv[1]))
