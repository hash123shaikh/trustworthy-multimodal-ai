// Small SVG charts. All text goes in as text nodes, never as HTML.
const NS = "http://www.w3.org/2000/svg";
export function s(tag, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids.flat());
  return e;
}
const line = (x1, y1, x2, y2, c) => s("line", { x1, y1, x2, y2, class: c });
const text = (x, y, t, anchor = "start", c = "") => s("text", { x, y, "text-anchor": anchor, class: c }, String(t));

function frame(w, h, label) {
  const box = document.createElement("div"), svg = s("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": label }), tip = document.createElement("div");
  box.className = "chart"; tip.className = "tip"; tip.hidden = true;
  box.append(svg, tip);
  const show = (x, y, t) => {
    tip.textContent = t; tip.hidden = false;
    const k = svg.clientWidth / w;
    tip.style.left = `${Math.max(0, Math.min(x * k + 12, svg.clientWidth - tip.offsetWidth))}px`;
    tip.style.top = `${Math.max(0, y * k - tip.offsetHeight - 10)}px`;
  };
  return { box, svg, show, hide: () => { tip.hidden = true; } };
}

// Width in chart units follows the real width, so labels stay readable on a phone.
export function sized(host, draw) {
  let last = 0;
  new ResizeObserver(() => {
    const w = Math.round(host.clientWidth);
    if (w && w !== last) { last = w; host.replaceChildren(draw(w)); }
  }).observe(host);
  return host;
}

export function curve(w, { points, n }) {
  const h = 330, L = 46, R = 14, T = 12, B = 46, top = Math.ceil(Math.max(...points.flatMap(p => [p.joint, p.confidence].map(e => e / p.answered))) * 20) / 20;
  const X = c => L + (c - 20) / 80 * (w - L - R), Y = r => h - B - r / top * (h - T - B);
  const { box, svg, show, hide } = frame(w, h, `Error rate among answered patients at each share answered, ${n} patients. Values are in the table below.`);
  for (let r = 0; r <= top + 1e-9; r += .05) svg.append(line(L, Y(r), w - R, Y(r), "grid"), text(L - 8, Y(r) + 4, `${Math.round(r * 100)}%`, "end"));
  for (const c of [20, 40, 60, 80, 100]) svg.append(text(X(c), h - B + 20, `${c}%`, c === 100 ? "end" : "middle"));
  svg.append(text((L + w - R) / 2, h - 6, "Share of patients the system answers", "middle"));
  for (const [k, c] of [["confidence", "s1"], ["joint", "s2"]]) svg.append(s("path", { class: c, d: points.map((p, i) => `${i ? "L" : "M"}${X(p.coverage)},${Y(p[k] / p.answered)}`).join("") }));
  const cross = line(0, T, 0, h - B, "zero"), dots = ["s1", "s2"].map(c => s("circle", { r: 5, class: `${c} dot` }));
  const hover = s("g", { visibility: "hidden" }, cross, ...dots);
  svg.append(hover);
  const at = i => {
    const p = points[i], x = X(p.coverage);
    cross.setAttribute("x1", x); cross.setAttribute("x2", x);
    ["confidence", "joint"].forEach((k, j) => { dots[j].setAttribute("cx", x); dots[j].setAttribute("cy", Y(p[k] / p.answered)); });
    hover.setAttribute("visibility", "visible");
    show(x, Y(Math.max(p.joint, p.confidence) / p.answered), `${p.answered} of ${n} answered\nConfidence only: ${p.confidence} wrong\nWith evidence checks: ${p.joint} wrong`);
  };
  svg.addEventListener("pointermove", e => {
    const c = 20 + ((e.clientX - svg.getBoundingClientRect().left) * w / svg.clientWidth - L) / (w - L - R) * 80;
    at(Math.max(0, Math.min(points.length - 1, Math.round((c - 20) / 5))));
  });
  svg.addEventListener("pointerleave", () => { hide(); hover.setAttribute("visibility", "hidden"); });
  return box;
}

// One row per item: an estimate, with its 95% interval when there is one.
export function rows(w, { items, min, max, ref, ticks, format, label, note }) {
  const step = 54, T = 8, B = note ? 44 : 26, h = T + items.length * step + B, P = 16, X = v => P + (v - min) / (max - min) * (w - 2 * P);
  const { box, svg, show, hide } = frame(w, h, label);
  for (const t of ticks) svg.append(line(X(t), T, X(t), h - B, t === ref ? "zero" : "grid"), text(X(t), h - B + 18, format(t), "middle"));
  if (note) svg.append(text(w / 2, h - 4, note, "middle"));
  items.forEach((it, i) => {
    const y = T + i * step + 36, g = s("g", {}, text(0, y - 17, it.name, "start", "name"), text(w, y - 17, it.value ?? format(it.estimate), "end"));
    if (it.low != null) g.append(s("line", { x1: X(it.low), x2: X(it.high), y1: y, y2: y, class: "s1", "stroke-width": 2.4, "stroke-linecap": "round" }));
    g.append(s("circle", { cx: X(it.estimate), cy: y, r: 6.5, class: "s1 dot" }), s("rect", { x: 0, y: y - 32, width: w, height: step, fill: "transparent" }));
    g.addEventListener("pointermove", () => show(X(it.estimate), y - 6, it.tip));
    g.addEventListener("pointerleave", hide);
    svg.append(g);
  });
  return box;
}
