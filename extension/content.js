// Reads the ratings on the page and looks up how settled they are in chess.com's public API.
// Finished games only: chess.com has not said whether it allows
// this during play. No help with moves.
(() => {
  const TAG = "pregame-odds";
  // The factors did not pass the final test (docs/final_test.json), so "Why?" stays off and the odds use ratings only.
  const FACTORS_PASSED = false;
  const TIME_CLASSES = ["bullet", "blitz", "rapid"];

  // Pre-game rating: the new rating less the change. The page only shows the change once a game is over.
  function readRating(player) {
    const rating = parseInt(player.querySelector(".rating-score-rating")?.textContent.match(/\d{3,4}/)?.[0], 10);
    const change = player.querySelector(".rating-score-change")?.textContent.replace("−", "-");
    return rating - parseInt(change, 10);
  }

  const username = (player) =>
    player.querySelector('[data-test-element="user-tagline-username"]')?.textContent.trim().toLowerCase();

  // Rating deviation per player and time class; undefined until it arrives, or if the lookup fails.
  // shortcut: this is today's value, so odds shown on old finished games of a then-new account are approximate.
  const deviations = {};
  function deviation(player, timeClass) {
    const name = username(player);
    if (!name) return undefined;
    const id = `${name}/${timeClass}`;
    if (!(id in deviations)) {
      deviations[id] = undefined;
      fetch(`https://api.chess.com/pub/player/${encodeURIComponent(name)}/stats`)
        .then((r) => r.json())
        .then((stats) => { deviations[id] = stats[`chess_${timeClass}`]?.last?.rd; })
        .catch(() => {});
    }
    return deviations[id];
  }

  function readGame() {
    const top = document.querySelector("#board-layout-player-top");
    const bottom = document.querySelector("#board-layout-player-bottom");
    if (!top || !bottom) return null;
    const timeClass = bottom.querySelector("[rating-type]")?.getAttribute("rating-type");
    const [mine, theirs] = [readRating(bottom), readRating(top)];
    if (!TIME_CLASSES.includes(timeClass) || !mine || !theirs) return null;
    const colour = bottom.querySelector(".clock-white") ? "white" : bottom.querySelector(".clock-black") ? "black" : null;
    const id = Number(location.pathname.match(/\/game\/(?:live\/)?(\d+)/)?.[1]);
    const names = [username(bottom), username(top)];
    return { bottom, mine, theirs, timeClass, colour, id, names, canExplain: id > 0 && names.every(Boolean), rds: [deviation(bottom, timeClass), deviation(top, timeClass)] };
  }

  const monthBefore = (month) => {
    const [y, m] = month.split("-").map(Number);
    return new Date(Date.UTC(y, m - 2, 1)).toISOString().slice(0, 7);
  };

  // One month of a player's rated games.
  async function monthOfGames(name, month) {
    const r = await fetch(`https://api.chess.com/pub/player/${encodeURIComponent(name)}/games/${month.replace("-", "/")}`);
    if (r.status === 404) return []; // no games that month
    if (!r.ok) throw new Error(`chess.com answered ${r.status}`);
    return (await r.json()).games.map((g) => parseGame(g, name)).filter(Boolean);
  }

  // [label, points, family] rows, or a sentence saying why there are none. Requests go one at a time, as chess.com asks.
  async function explain(game) {
    const loaded = {};
    const load = async (name, month) => (loaded[name + month] ??= await monthOfGames(name, month));
    const latest = new Date().toISOString().slice(0, 7);
    let [month, start] = [latest, null];
    for (const m of [latest, monthBefore(latest)]) {
      const found = (await load(game.names[0], m)).find((g) => g.id === game.id);
      if (found) {
        [month, start] = [m, found.start];
        break;
      }
    }
    if (start === null) {
      // Not published yet is fine for a game that has just ended, but an older one is out of reach.
      if (Object.values(loaded).flat().some((g) => g.id > game.id)) {
        return "The breakdown only covers rated games from this month and last.";
      }
      start = Date.now() / 1000;
    }
    const history = [];
    for (const name of game.names) history.push([...await load(name, monthBefore(month)), ...await load(name, month)]);
    const points = history.map((games) => factorPoints(PREGAME_MODEL.full, games, start, game.timeClass));
    if (!points.every(Boolean)) return "One of you has fewer than 10 recent rated games before this one.";
    return factorBreakdown(PREGAME_MODEL.full, game.mine, game.theirs, game.timeClass, game.colour, ...points, ...game.rds);
  }

  function addWhy(root, game) {
    const button = document.createElement("button");
    button.textContent = "Why?";
    const panel = document.createElement("div");
    panel.popover = "auto"; // opens above the page, closes with Escape or a click elsewhere
    panel.setAttribute("role", "status");
    button.popoverTargetElement = panel;
    let loaded = false;
    button.addEventListener("click", async () => {
      const at = button.getBoundingClientRect();
      panel.style.left = `${Math.max(8, Math.min(at.left, innerWidth - 268))}px`;
      panel.style.bottom = `${innerHeight - at.top + 6}px`;
      if (loaded) return;
      loaded = true;
      panel.textContent = "Reading recent games…";
      let rows;
      try {
        rows = await explain(game);
      } catch {
        loaded = false; // the next click tries again
        rows = "chess.com did not answer. Try again in a minute.";
      }
      if (typeof rows === "string") {
        panel.textContent = rows;
        return;
      }
      const makeTable = (lines) => {
        const table = document.createElement("table");
        for (const [label, value] of lines) {
          const row = table.insertRow();
          row.insertCell().textContent = label;
          row.insertCell().textContent = value;
        }
        return table;
      };
      const families = {};
      for (const [, value, family] of rows) families[family] = (families[family] || 0) + value;
      const total = 50 + rows.reduce((sum, [, v]) => sum + v, 0);
      const table = makeTable([["Even game", "50.0"], ...Object.entries(families).map(([l, v]) => [l, signed(v, 1)]),
        ["Your expected score", total.toFixed(1)]]);
      table.className = "total";
      table.createCaption().textContent = "What moved your odds";
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = "Show every factor";
      details.append(summary, makeTable(rows.slice(2).map(([l, v]) => [l, signed(v, 1)])));
      const note = document.createElement("p");
      note.textContent = "Points per 100 games, from what was known before this one. These are links, not causes.";
      panel.replaceChildren(table, details, note);
    });
    root.append(button, panel);
  }

  const percent = (p) => `${Math.round(p * 100)}%`;
  const signed = (x, digits = 0) => {
    const size = Math.abs(x).toFixed(digits);
    return Number(size) === 0 ? size : `${x > 0 ? "+" : "−"}${size}`;
  };

  function update() {
    const game = readGame();
    const old = document.querySelector(TAG);
    if (!game) return old?.remove();
    const key = [game.mine, game.theirs, game.timeClass, game.colour, ...game.rds, game.id, ...game.names, game.canExplain].join();
    const home = game.bottom.querySelector(".rating-score-component");
    if (!home || (old?.dataset.key === key && old.parentElement === home)) return;
    old?.remove();

    const { win, draw, loss, k, points } = pregameOdds(
      PREGAME_MODEL, game.mine, game.theirs, game.timeClass, game.colour, ...game.rds);
    const box = document.createElement(TAG);
    box.dataset.key = key;
    box.title = `Odds before the first move, from ratings only (${game.mine} against ${game.theirs}, ${game.timeClass}). `
      + (k > 20 ? "Your rating is still settling, so it moves faster than usual." : "Rating changes are estimates.");
    const root = box.attachShadow({ mode: "open" });
    root.innerHTML = `<style>
      :host { display: block; margin-left: 12px; font: 600 12px/1.5 system-ui, sans-serif; color: #e8e6e3; white-space: nowrap; }
      span { margin-right: 10px; } b { font-weight: 600; } small { font-size: 12px; font-weight: 400; opacity: .8; }
      button { font: inherit; color: inherit; background: none; border: 0; padding: 0; text-decoration: underline; cursor: pointer; }
      button:focus-visible { outline: 2px solid #8fd694; outline-offset: 2px; }
      [popover] { position: fixed; inset: auto; width: 236px; margin: 0; padding: 12px; border: 1px solid #55524d; border-radius: 6px; background: #262421; color: #e8e6e3; font-weight: 400; white-space: normal; }
      table { width: 100%; border-collapse: collapse; } caption { font-weight: 600; text-align: left; padding-bottom: 4px; }
      td:last-child { text-align: right; font-variant-numeric: tabular-nums; } .total tr:last-child td { font-weight: 600; border-top: 1px solid #55524d; }
      p { margin: 8px 0 0; opacity: .8; } summary { margin-top: 8px; cursor: pointer; }
      .win b { color: #8fd694; } .loss b { color: #f0a08a; }
    </style>`;
    for (const [name, p, change] of [["Win", win, points[0]], ["Draw", draw, points[1]], ["Loss", loss, points[2]]]) {
      const part = document.createElement("span");
      part.className = name.toLowerCase();
      part.innerHTML = `${name} <b>${percent(p)}</b> <small>(${signed(change)})</small>`;
      root.append(part);
    }
    if (FACTORS_PASSED && game.canExplain && PREGAME_MODEL.full) addWhy(root, game);
    home.append(box);
  }

  // The site swaps pages and player boxes without reloading, so check once a second.
  setInterval(update, 1000);
  update();
})();
