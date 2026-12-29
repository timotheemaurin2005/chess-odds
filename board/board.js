/**
 * Board: a chessboard with one pawn. The pointer is projected onto the ground,
 * squares rise by their distance to it, and the pawn moves to the square it
 * chose. At rest the board rolls gently and the pawn stands on its highest square.
 * Dark squares are hatched, as in printed chess diagrams. The slider is the
 * radius, in squares.
 */
const {
  Cam, circ, clamp, disposer, facing, fit, hull, mk, open, place, pointer, poly, prism, proj, put,
  register, ringAt, rings, run, seg, solid, spring, stepS, tset, tval, tdone, tween, unproj,
} = HL;

const N = 8, CELL = 15, FOOT = 13.8, HMAX = 26, EXT = N * CELL;

/** 1 under the pointer, falling to a floor at the radius and beyond. */
const falloff = (u) => 0.1 + 0.9 * Math.max(0, 1 - u) ** 1.6;

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  const C = Cam(45, 0.5, 1.62);
  fit(C, [[-5, -5, -6], [EXT + 5, EXT + 5, -6], [EXT + 5, -5, -6], [-5, EXT + 5, -6], [8, 8, HMAX + 14]], 200, 166);
  const P = proj(C), front = facing(C);
  let R = value * CELL, over = null;

  const g = mk("g", {}, svg), cols = [];
  const [br, bi] = rings(-5, -5, EXT + 5, EXT + 5, 5, 2);
  put(solid(g), prism(P, front, br, bi, -6, 0));
  // Diagonal by diagonal from the back corner, so appending is painting back to front.
  for (let s = 0; s <= 2 * (N - 1); s++) for (let i = 0; i < N; i++) {
    const j = s - i;
    if (j < 0 || j >= N) continue;
    const u = i / (N - 1), v = j / (N - 1);
    const h0 = 2.5 + 17 * Math.exp(-((u - 0.57) ** 2 + (v - 0.43) ** 2) / 0.06) + 6 * Math.exp(-((u - 0.1) ** 2 + (v - 0.85) ** 2) / 0.05);
    const x0 = i * CELL + (CELL - FOOT) / 2, y0 = j * CELL + (CELL - FOOT) / 2;
    const [ring, inner] = rings(x0, y0, x0 + FOOT, y0 + FOOT, 1.4, 1.1);
    const el = solid(g);
    const hatch = (i + j) % 2 ? mk("path", { class: "nf" }, el.g) : null;
    cols.push({ i, j, x0, y0, h0, ring, inner, el, hatch, sp: spring(h0), drawn: null });
  }
  const at = (i, j) => cols.find((c) => c.i === i && c.j === j);
  const peak = cols.reduce((a, b) => (b.h0 > a.h0 ? b : a));

  // The pawn: a foot, a body that tapers, a collar and a round head. It is drawn last, on the highest square.
  const pawn = mk("g", {}, svg);
  const foot = solid(pawn), body = solid(pawn), collar = solid(pawn);
  const head = mk("ellipse", { class: "hi", rx: 2.9 * 1.62, ry: 2.9 * 1.62 }, pawn);
  for (const part of [foot, body, collar]) part.sil.classList.add("hi");
  const px = tween((peak.i + 0.5) * CELL), py = tween((peak.j + 0.5) * CELL), pz = spring(peak.h0);
  const disc = (r) => (x, y) => circ(r, 20).map((s) => ({ ...s, u: s.u + x, v: s.v + y }));
  const wide = disc(4.6), rim = disc(3.7), waist = disc(3), neck = disc(1.5), ruff = disc(2.5), lip = disc(1.9);
  function drawPawn(now) {
    const x = tval(px, now), y = tval(py, now), z = pz.x;
    put(foot, prism(P, front, wide(x, y), rim(x, y), z, z + 2));
    const low = waist(x, y), top = neck(x, y);
    put(body, { sil: poly(hull(ringAt(P, low, z + 2).concat(ringAt(P, top, z + 9.5)))), crease: open(ringAt(P, run(low, front), z + 2)) });
    put(collar, prism(P, front, ruff(x, y), lip(x, y), z + 9.5, z + 10.4));
    place(head, P(x, y, z + 13));
  }

  function drawCol(c) {
    const h = Math.max(0.6, c.sp.x);
    if (h === c.drawn) return; // most squares are still on most frames
    c.drawn = h;
    put(c.el, prism(P, front, c.ring, c.inner, 0, h));
    if (c.hatch) c.hatch.setAttribute("d", [3.6, 6.9, 10.2].map((k) => seg(P(c.x0 + k, c.y0 + 2.2, h), P(c.x0 + k, c.y0 + FOOT - 2.2, h))).join(""));
  }

  const B = register(stage, (dt, now) => {
    let moving = false;
    for (const c of cols) { if (stepS(c.sp, dt)) moving = true; drawCol(c); }
    if (stepS(pz, dt)) moving = true;
    drawPawn(now);
    return moving || !tdone(px, now) || !tdone(py, now);
  });
  bag.add(B.unregister);

  function retarget() {
    for (const c of cols) {
      c.sp.t = over ? HMAX * falloff(Math.hypot((c.i + 0.5) * CELL - over[0], (c.j + 0.5) * CELL - over[1]) / R) : c.h0;
    }
    // The square is chosen on the ground plane, which never moves.
    const square = over ? at(clamp(Math.floor(over[0] / CELL), 0, N - 1), clamp(Math.floor(over[1] / CELL), 0, N - 1)) : peak;
    const now = performance.now();
    tset(px, (square.i + 0.5) * CELL, now, 0);
    tset(py, (square.j + 0.5) * CELL, now, 0);
    pz.t = square.sp.t;
    read.textContent = over ? "abcdefgh"[square.i] + (N - square.j) : "rest";
    B.wake();
  }

  bag.add(pointer(stage, {
    // Clamped, so a pointer beyond the board still leads the pawn to the nearest square.
    move: (p) => { over = unproj(C, p[0], p[1], 0).map((v) => clamp(v, 0, EXT)); retarget(); },
    leave: () => { over = null; retarget(); },
  }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { R = v * CELL; if (over) retarget(); },
    destroy: bag.dispose,
  };
}

hairline({
  name: "board",
  means: "A chessboard rises under the pointer, and a pawn walks to the square you chose.",
  rules: [1, 3, 5, 9],
  range: [2, 3.5, 5],
  tour: [[130, 170], [270, 150], [200, 226], null],
  mount,
});
