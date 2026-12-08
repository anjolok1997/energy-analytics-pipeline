// Country names on the scatter charts. Each name gets its own clear spot beside its dot,
// joined to it by a short line, so it is plain which dot is which. A name with no clear
// spot is left off; every dot still shows its name on hover or tap.
const NS = "http://www.w3.org/2000/svg";
const make = (tag, attrs) => {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
};
const overlaps = (a, b) => a.x1 < b.x2 && a.x2 > b.x1 && a.y1 < b.y2 && a.y2 > b.y1;
const touches = (box, c) => Math.hypot(c.x - Math.max(box.x1, Math.min(c.x, box.x2)), c.y - Math.max(box.y1, Math.min(c.y, box.y2))) < c.r + 1;
const DIRECTIONS = [-90, -45, -135, 0, 180, 45, 135, 90, -20, -160, 20, 160, -68, -112, 68, 112];

export function labelDots(plot, data, names) {
  const draw = (tries) => {
    if (!plot.isConnected) { if (tries < 60) requestAnimationFrame(() => draw(tries + 1)); return; }
    const svg = plot.matches("svg") ? plot : [...plot.querySelectorAll("svg")].find((s) => s.querySelector("g[aria-label=dot]"));
    const [left, right] = plot.scale("x").range;
    const [bottom, top] = plot.scale("y").range;
    const dots = [...svg.querySelector("g[aria-label=dot]").querySelectorAll("circle")]
      .map((c) => ({name: data[c.__data__]?.country, x: +c.getAttribute("cx"), y: +c.getAttribute("cy"), r: +c.getAttribute("r")}));
    // The words already on the chart (corner and line captions) are kept clear.
    const taken = [...svg.querySelectorAll("g[aria-label=text] text")].map((t) => {
      const b = t.getBoundingClientRect(), s = svg.getBoundingClientRect();
      return {x1: b.left - s.left - 3, x2: b.right - s.left + 3, y1: b.top - s.top - 3, y2: b.bottom - s.top + 3};
    });
    const layer = make("g", {"aria-label": "country names", "pointer-events": "none"});
    svg.insertBefore(layer, svg.querySelector("g[aria-label=tip]"));
    for (const name of names) {
      const d = dots.find((q) => q.name === name);
      if (!d || d.x < left || d.x > right || d.y < top || d.y > bottom) continue;
      const text = make("text", {"text-anchor": "start", "font-size": 12, "font-weight": 600, fill: "currentColor", "stroke-width": 4, "stroke-linejoin": "round", "paint-order": "stroke", style: "stroke: var(--theme-background)"});
      text.textContent = name;
      layer.append(text);
      const w = text.getComputedTextLength(), h = 13;
      let best = null;
      for (const gap of [9, 16, 26, 38]) for (const [order, degrees] of DIRECTIONS.entries()) {
        const a = (degrees * Math.PI) / 180, ux = Math.cos(a), uy = Math.sin(a);
        const px = d.x + ux * (d.r + gap), py = d.y + uy * (d.r + gap);
        const x1 = px - w * (1 - ux) / 2, y1 = py - h * (1 - uy) / 2;
        const box = {x1, x2: x1 + w, y1, y2: y1 + h};
        if (box.x1 < left + 2 || box.x2 > right - 2 || box.y1 < top + 2 || box.y2 > bottom - 2) continue;
        if (taken.some((b) => overlaps(box, b))) continue;
        const covered = dots.filter((c) => touches(box, c));
        const crossed = [0.35, 0.65].flatMap((f) => dots.filter((c) => c !== d && Math.hypot(c.x - (d.x + (px - d.x) * f), c.y - (d.y + (py - d.y) * f)) < c.r));
        // Never sit on another named country's dot if there is anywhere else to go.
        const cost = covered.reduce((sum, c) => sum + 10 + c.r + (c !== d && names.includes(c.name) ? 200 : 0), 0) + crossed.length * 4 + gap * 0.5 + order * 0.2;
        if (!best || cost < best.cost) best = {cost, box, px, py, ux, uy};
      }
      if (!best) { text.remove(); continue; }
      text.setAttribute("x", best.box.x1);
      text.setAttribute("y", best.box.y2 - 2.5);
      layer.prepend(make("line", {x1: d.x + best.ux * d.r, y1: d.y + best.uy * d.r, x2: best.px, y2: best.py, stroke: "currentColor", "stroke-width": 1}));
      layer.prepend(make("circle", {"data-name": name, cx: d.x, cy: d.y, r: d.r, fill: "none", stroke: "currentColor", "stroke-width": 1.5}));
      taken.push({x1: best.box.x1 - 3, x2: best.box.x2 + 3, y1: best.box.y1 - 2, y2: best.box.y2 + 2});
    }
    // Names arrive once the dots have finished moving.
    const moving = svg.getAnimations({subtree: true});
    if (moving.length) { layer.style.opacity = 0; Promise.allSettled(moving.map((m) => m.finished)).then(() => { layer.style.opacity = 1; }); }
  };
  requestAnimationFrame(() => draw(0));
}
