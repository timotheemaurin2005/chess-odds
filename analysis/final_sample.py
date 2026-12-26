"""Collect the players for the final test: the same number from every rating band, none of them used for tuning.

Runs on GitHub's servers (.github/workflows/final-test.yml). The games stay on that machine and are deleted with it.
"""
import base64
import os
import random
import time

from chessodds.fetch import BANDS, FINAL_TARGETS, ID, SEEN, add_seed, connect, country_names, drain, hasher, seed_band

PER_BAND = 150
HOURS = 5  # GitHub stops a job after six
SCARCE = 1200  # from here up, country lists rarely turn a player up


def seen_list(db):
    """Salt and shortened ids of every tuning player, packed small enough for one GitHub secret."""
    ids = sorted({r[0][:ID] for r in db.execute(SEEN)})
    return db.execute("SELECT salt FROM meta").fetchone()[0], base64.b64encode(bytes.fromhex("".join(ids))).decode()


def load_seen(db, packed):
    text = base64.b64decode(packed).hex()
    db.executemany("INSERT OR IGNORE INTO seen VALUES (?)", [(text[i:i + ID],) for i in range(0, len(text), ID)])
    db.commit()


def band_of(rating):
    return max(b for b in BANDS if b <= rating)


def collect(db, pid_of, per_band=PER_BAND, hours=HOURS):
    """Always fill the emptiest band next, so the sample is balanced whenever it stops.

    Common bands come from country lists. Scarce ones come from opponents met along the way, at most one per band from
    each player, so no single player's circle fills a band.
    """
    names, met, tried = iter(country_names()), {b: [] for b in BANDS}, set()
    counts, start = dict.fromkeys(BANDS, 0), time.time()
    while min(counts.values()) < per_band and time.time() - start < 3600 * hours:
        need = min(BANDS, key=counts.get)
        if need >= SCARCE and any(met[b] for b in BANDS if b >= SCARCE):
            # No one met in this band yet: climb through the strongest band that has someone.
            source = need if met[need] else max(b for b in BANDS if met[b])
            username = met[source].pop(random.randrange(len(met[source])))
        else:
            username = next(names)
        pid = pid_of(username)
        if pid in tried or db.execute("SELECT 1 FROM seen WHERE id = ?", (pid[:ID],)).fetchone():
            continue
        tried.add(pid)
        try:
            band = seed_band(username)
            if band is None or counts[band] >= min(per_band, min(counts.values()) + 15):
                continue
            parsed = add_seed(db, pid_of, username, band)
            counts[band] += 1
            random.shuffle(parsed)
            for b, opponent in {band_of(row["opp_post"]): opponent for row, opponent in parsed}.items():
                met[b].append(opponent)
            drain(db, pid_of)
        except RuntimeError as error:  # chess.com was down for a while: move on, and finish any queued opponents later
            db.rollback()
            print(error.__class__.__name__, "skipped one player", flush=True)
            continue
        if sum(counts.values()) % 20 == 0:
            print(f"{(time.time() - start) / 60:.0f} min, players by band {counts}", flush=True)
    drain(db, pid_of)
    return counts


def main():
    db = connect()
    load_seen(db, os.environ["SEEN_PLAYERS"])
    counts = collect(db, hasher(os.environ["PLAYER_SALT"]), int(os.environ.get("PER_BAND", PER_BAND)))
    print("finished", counts, "usable games", db.execute(f"SELECT count(*) FROM ({FINAL_TARGETS})").fetchone()[0])


if __name__ == "__main__":
    main()
