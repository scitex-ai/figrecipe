"""Browser script for :func:`figrecipe.io.save_html`.

The page shows the figure as matplotlib drew it (inline SVG). A transparent SVG of the
same viewBox lies on top and adds, per axes:

* hover: a vertical guide, line values and nearby observations in a box;
* drag a box: zoom into that x and y range (redrawn on linear axes); a flat drag zooms x only and refits y;
* double-click: back to the matplotlib drawing.

Positions come from the axes background (``gid`` ``fr-ax-<i>``) found in the SVG, and
data <-> position from tables sampled in Python, so any monotone scale works (linear,
log, symlog, function scales).
"""

OVERLAY_JS = r"""
(() => {
const NS = "http://www.w3.org/2000/svg";
const el = (tag, a, txt) => { const e = document.createElementNS(NS, tag);
  for (const k in a) e.setAttribute(k, a[k]); if (txt !== undefined) e.textContent = txt; return e; };
const lerpTable = (tb, v, from, to) => {  // monotone table [[frac, data], ...]
  const asc = tb[tb.length - 1][from] >= tb[0][from];
  let i = tb.findIndex(p => asc ? p[from] >= v : p[from] <= v);
  if (i <= 0) return tb[Math.max(i, 0)][to];
  const a = tb[i - 1], b = tb[i]; if (b[from] === a[from]) return b[to];
  return a[to] + (b[to] - a[to]) * (v - a[from]) / (b[from] - a[from]); };
// y of a line at x. As matplotlib draws it, points are joined by straight lines in POSITION:
// on an axis that is not linear the points bring theirs (px, py). A zoomed drawing is linear.
const yAt = (a, ln, x) => { const xs = ln.x, ys = ln.y; if (!xs.length) return null;
  if (x <= xs[0]) return x === xs[0] ? ys[0] : null; if (x >= xs[xs.length - 1]) return x === xs[xs.length - 1] ? ys[ys.length - 1] : null;
  let lo = 0, hi = xs.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (xs[m] <= x) lo = m; else hi = m; }
  if (x === xs[lo]) return ys[lo];
  if (ln.px && !a.zoom) { const p = ln.px, q = ln.py; if ([p[lo], p[hi], q[lo], q[hi]].includes(null)) return null;
    const s = p[hi] === p[lo] ? 1 : (lerpTable(a.xt, x, 1, 0) - p[lo]) / (p[hi] - p[lo]), f = q[lo] + (q[hi] - q[lo]) * s;
    return f < 0 || f > 1 ? null : lerpTable(a.yt, f, 0, 1); }
  const t = xs[hi] === xs[lo] ? 1 : (x - xs[lo]) / (xs[hi] - xs[lo]); return ys[lo] + (ys[hi] - ys[lo]) * t; };
function fmt(kind, v, origin) {
  if (v === null || !isFinite(v)) return "—";
  if (kind === "date" && origin) { const d = new Date(new Date(origin + "T00:00:00").getTime() + Math.round(v) * 864e5);
    return `${d.getFullYear()}/${d.getMonth() + 1}/${d.getDate()}`; }
  if (kind === "ja_man") return Math.abs(v) < 5000 ? "0" : `${(v / 1e4).toLocaleString("ja-JP", {maximumFractionDigits: 0})}万`;
  const a = Math.abs(v); return a >= 1e4 || a === 0 ? v.toLocaleString(undefined, {maximumFractionDigits: 0}) : Number(v.toPrecision(4)).toString(); }
function niceStep(span, n) { const raw = span / n, p = Math.pow(10, Math.floor(Math.log10(raw)));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * p >= raw) return m * p; return 10 * p; }

document.querySelectorAll("svg.fr-ov").forEach(ov => {
  const base = ov.parentNode.querySelector("svg.fr-base"), D = JSON.parse(ov.dataset.fr);
  const VW = ov.viewBox.baseVal.width, VH = ov.viewBox.baseVal.height;
  const AX = D.axes.map(a => { const bb = base.getElementById(a.id).getBBox();
    const g = el("g"); ov.append(g);
    return {...a, L: bb.x, R: bb.x + bb.width, T: bb.y, B: bb.y + bb.height, g, zoom: null}; });
  const ui = el("g", {visibility: "hidden"}), vline = el("line", {stroke: "#334155", "stroke-width": 0.8});
  const box = el("rect", {rx: 3, fill: "#fff", stroke: "#94A3B8"}), txt = el("text", {"font-size": 9.5, fill: "#0F172A"});
  ui.append(vline, box, txt); ov.append(ui);
  const marks = el("g"); ui.insertBefore(marks, box);
  const sel = el("rect", {fill: "#0E7490", "fill-opacity": 0.12, visibility: "hidden"}); ov.append(sel);
  const pos = ev => { const pt = ov.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; return pt.matrixTransform(ov.getScreenCTM().inverse()); };
  const hit = p => AX.find(a => p.x >= a.L && p.x <= a.R && p.y >= a.T && p.y <= a.B);
  const xOf = (a, px) => { const f = (px - a.L) / (a.R - a.L); return a.zoom ? a.zoom.x0 + f * (a.zoom.x1 - a.zoom.x0) : lerpTable(a.xt, f, 0, 1); };
  const pxOf = (a, x) => a.L + (a.zoom ? (x - a.zoom.x0) / (a.zoom.x1 - a.zoom.x0) : lerpTable(a.xt, x, 1, 0)) * (a.R - a.L);
  const pyOf = (a, y) => a.B - (a.zoom ? (y - a.zoom.y0) / (a.zoom.y1 - a.zoom.y0) : lerpTable(a.yt, y, 1, 0)) * (a.B - a.T);
  const yOf = (a, py) => { const f = (a.B - py) / (a.B - a.T); return a.zoom ? a.zoom.y0 + f * (a.zoom.y1 - a.zoom.y0) : lerpTable(a.yt, f, 0, 1); };
  function draw(a) {
    const {x0, x1} = a.zoom;
    if (a.zoom.y0 === undefined) {  // x-only selection: fit y to what is visible
      const vals = [];
      a.lines.forEach(ln => { [x0, x1].forEach(x => { const v = yAt(a, ln, x); if (v !== null) vals.push(v); });
        ln.x.forEach((x, i) => { if (x > x0 && x < x1) vals.push(ln.y[i]); }); });
      let y0 = Math.min(...vals), y1 = Math.max(...vals); if (!(y1 > y0)) { y0 -= 1; y1 += 1; }
      const pad = (y1 - y0) * 0.06; a.zoom.y0 = y0 - pad; a.zoom.y1 = y1 + pad; }
    a.g.textContent = "";
    a.g.append(el("rect", {x: a.L - 60, y: a.T - 4, width: a.R - a.L + 64, height: a.B - a.T + 34, fill: "#fff"}));
    const ys = niceStep(a.zoom.y1 - a.zoom.y0, 5), xs = niceStep(x1 - x0, 6);
    for (let v = Math.ceil(a.zoom.y0 / ys) * ys; v <= a.zoom.y1; v += ys) { const y = pyOf(a, v);
      a.g.append(el("line", {x1: a.L, x2: a.R, y1: y, y2: y, stroke: Math.abs(v) < ys / 1e6 ? "#1E293B" : "#E2E8F0", "stroke-width": 0.6}));
      a.g.append(el("text", {x: a.L - 4, y: y + 3, "text-anchor": "end", "font-size": 8, fill: "#475569"}, fmt(a.yfmt, v, a.yorigin))); }
    for (let v = Math.ceil(x0 / xs) * xs; v <= x1; v += xs) { const x = pxOf(a, v);
      a.g.append(el("line", {x1: x, x2: x, y1: a.T, y2: a.B, stroke: "#E2E8F0", "stroke-width": 0.6}));
      a.g.append(el("text", {x, y: a.B + 11, "text-anchor": "middle", "font-size": 8, fill: "#475569"}, fmt(a.xfmt, v, a.xorigin))); }
    const cid = `${a.id}-clip`; const cp = el("clipPath", {id: cid}); cp.append(el("rect", {x: a.L, y: a.T, width: a.R - a.L, height: a.B - a.T}));
    a.g.append(cp);
    a.lines.forEach(ln => { const pts = []; ln.x.forEach((x, i) => { if (x >= x0 - (x1 - x0) && x <= x1 + (x1 - x0)) pts.push(`${pxOf(a, x)},${pyOf(a, ln.y[i])}`); });
      a.g.append(el("polyline", {points: pts.join(" "), fill: "none", stroke: ln.c, "stroke-width": ln.w, "clip-path": `url(#${cid})`, ...(ln.dash ? {"stroke-dasharray": "4 3"} : {})})); });
    a.g.append(el("rect", {x: a.L, y: a.T, width: a.R - a.L, height: a.B - a.T, fill: "none", stroke: "#1E293B", "stroke-width": 0.6}));
    a.g.append(el("text", {x: a.R, y: a.B + 22, "text-anchor": "end", "font-size": 7.5, fill: "#64748B"}, "ダブルクリックで元に戻る / double-click to reset"));
  }
  const inRange = (v, a, b) => v >= Math.min(a, b) && v <= Math.max(a, b);
  function observationAt(a, p) {
    if (a.zoom) return null;  // the zoom redraw currently draws lines only
    const x = xOf(a, p.x), y = yOf(a, p.y);
    const x0 = a.xt[0][1], x1 = a.xt[a.xt.length - 1][1];
    const y0 = a.yt[0][1], y1 = a.yt[a.yt.length - 1][1];
    let best = null, nearest = 8;
    for (const series of a.observations ?? []) {
      for (const [u, v, left, right, bottom, top] of series.points) {
        if (series.bars && !(inRange(x, left, right) && inRange(y, bottom, top))) continue;
        const visible = inRange(u, x0, x1) && inRange(v, y0, y1);
        if (!series.bars && !visible) continue;
        const distance = series.bars ? 0 : Math.hypot(pxOf(a, u) - p.x, pyOf(a, v) - p.y);
        if (distance <= nearest) {
          nearest = distance;
          best = {x: u, y: v, label: series.label, visible};
        }
      }
    }
    return best;
  }
  function hover(ev) {
    const p = pos(ev), a = hit(p);
    if (drag) { const r = box2(drag, p);
      sel.setAttribute("x", r.lo); sel.setAttribute("y", r.top); sel.setAttribute("width", r.hi - r.lo); sel.setAttribute("height", r.bot - r.top); sel.setAttribute("visibility", "visible"); }
    if (!a) { ui.setAttribute("visibility", "hidden"); return; }
    const point = observationAt(a, p);
    const guideX = point?.visible ? point.x : xOf(a, p.x);
    const X = pxOf(a, guideX);
    const xText = fmt(a.xfmt, guideX, a.xorigin), rows = [a.xlabel ? `${a.xlabel} ${xText}` : xText];
    vline.setAttribute("x1", X); vline.setAttribute("x2", X); vline.setAttribute("y1", a.T); vline.setAttribute("y2", a.B);
    marks.textContent = "";
    a.lines.forEach(ln => { const v = yAt(a, ln, guideX); if (v === null) return;
      marks.append(el("circle", {cx: X, cy: pyOf(a, v), r: 2.6, fill: ln.dash ? "#fff" : ln.c, stroke: ln.c, "stroke-width": 1.2}));
      if (ln.label) rows.push(`${ln.label} ${fmt(a.yfmt, v, a.yorigin)}`); });
    if (point) {
      if (point.visible) marks.append(el("circle", {cx: X, cy: pyOf(a, point.y), r: 3, fill: "#fff", stroke: "#334155", "stroke-width": 1.2}));
      const pointX = fmt(a.xfmt, point.x, a.xorigin);
      const atX = pointX === xText ? "" : ` (${a.xlabel || "x"} ${pointX})`;
      rows.push(`${point.label || a.ylabel || "y"} ${fmt(a.yfmt, point.y, a.yorigin)}${atX}`);
    }
    txt.textContent = ""; rows.forEach((s, i) => txt.append(el("tspan", {x: 0, dy: i ? 12 : 0}, s)));
    const w = Math.max(...rows.map(s => s.length)) * 6.2 + 10, h = rows.length * 12 + 6;
    const left = X + 8 + w > a.R ? X - 8 - w : X + 8;
    txt.setAttribute("transform", `translate(${left + 5},${a.T + 14})`);
    box.setAttribute("x", left); box.setAttribute("y", a.T + 3); box.setAttribute("width", w); box.setAttribute("height", h);
    ui.setAttribute("visibility", "visible");
  }
  let drag = null;
  // the dragged box, clamped to the axes; a flat drag (< 6 px high) selects x only
  const box2 = (d, p) => { const a = d.a, lo = Math.max(a.L, Math.min(d.x, p.x)), hi = Math.min(a.R, Math.max(d.x, p.x));
    const t = Math.max(a.T, Math.min(d.y, p.y)), b = Math.min(a.B, Math.max(d.y, p.y));
    return b - t < 6 ? {lo, hi, top: a.T, bot: a.B, xOnly: true} : {lo, hi, top: t, bot: b, xOnly: false}; };
  ov.addEventListener("mousemove", hover);
  ov.addEventListener("mouseleave", () => ui.setAttribute("visibility", "hidden"));
  ov.addEventListener("mousedown", ev => { const p = pos(ev), a = hit(p); if (a) { drag = {a, x: p.x, y: p.y}; ev.preventDefault(); } });
  window.addEventListener("mouseup", ev => { if (!drag) return; const p = pos(ev), a = drag.a, r = box2(drag, p); drag = null;
    sel.setAttribute("visibility", "hidden");
    if (r.hi - r.lo > 6) { const z = {x0: xOf(a, r.lo), x1: xOf(a, r.hi)};
      if (!r.xOnly) { z.y0 = yOf(a, r.bot); z.y1 = yOf(a, r.top); }
      a.zoom = z; draw(a); } });
  ov.addEventListener("dblclick", ev => { const a = hit(pos(ev)); if (a && a.zoom) { a.zoom = null; a.g.textContent = ""; } });
  ov.addEventListener("touchmove", ev => hover(ev.touches[0]), {passive: true});
});
})();
"""
