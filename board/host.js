// Puts the figure in the page. It sits behind the content, so the whole window's pointer is passed on to it.
const hairline = (figure) => {
  const stage = document.querySelector(".board-figure");
  if (!stage || stage.dataset.hairline) return;
  HL.inject(document);
  stage.dataset.hairline = figure.name;
  const svg = HL.mk("svg", { viewBox: "0 0 400 320", "aria-hidden": "true" }, stage);
  const handle = figure.mount({ stage, svg, read: {} }, figure.range[1]);
  // One lap on arrival, then still until the pointer moves.
  const lap = HL.tour(stage, figure.tour, (i) => { if (i === figure.tour.length - 1) lap.stop(); });
  const page = new AbortController();
  const pass = (type) => (e) => {
    if (!stage.isConnected) { lap.stop(); handle.destroy(); page.abort(); return; }
    stage.dispatchEvent(new PointerEvent(type, { pointerType: e.pointerType || "mouse", pointerId: e.pointerId || 1, clientX: e.clientX, clientY: e.clientY }));
  };
  window.addEventListener("pointermove", pass("pointermove"), { passive: true, signal: page.signal });
  document.documentElement.addEventListener("pointerleave", pass("pointerleave"), { signal: page.signal });
};
