import { s, sized, curve, rows } from "./charts.js";

const main = document.getElementById("main");
const pct = v => `${Math.round(v * 100)}%`;
const cap = t => t[0].toUpperCase() + t.slice(1);

// Builds an element. Strings become text nodes, so paper and model text can never run as HTML.
function h(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else if (k === "class") e.className = v; else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat(9).filter(x => x != null && x !== false));
  return e;
}
const icon = (d, title) => s("svg", { viewBox: "0 0 24 24", ...(title ? { role: "img", "aria-label": title } : { "aria-hidden": "true" }) }, title ? s("title", {}, title) : [], s("path", { d }));
const ICON = {
  image: "M4 5h16v14H4zM12 8v8M9.5 9.5C7 10 7 14.5 8.5 15.500c1 .5 1.5-.5 1.5-1.500zM14.5 9.500C17 10 17 14.5 15.5 15.500c-1 .5-1.5-.5-1.5-1.500z",
  clinical: "M7 4h10v16H7zM10 4V2.800h4V4M10 10h4M10 14h4", text: "M4 6h16M4 10.500h16M4 15h10M4 19h7",
  genomic: "M7 3c0 6 10 6 10 12v6M17 3c0 6-10 6-10 12v6M8.5 7h7M8.5 17.500h7",
  answer: "M5 12.500l4.5 4.500L19 7.5", partial: "M12 6v7.500M12 17.500v.1", abstain: "M8.5 6v12M15.5 6v12",
  people: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.5 20.500c.5-4 3.5-6 7.5-6s7 2 7.5 6", model: "M4 18l5-7 4 4 7-10M15 5h5v5", book: "M12 6c-2-1.5-5-2-8-1.500v13c3-.5 6 0 8 1.5 2-1.5 5-2 8-1.500v-13C17 4 14 4.5 12 6zM12 6v13",
  check: "M4 5h16v11H11l-4 4v-4H4zM8.5 10.500l2.5 2.5 4.5-5", split: "M12 3v6M12 9l-6 6v6M12 9l6 6v6",
};
const MOD = { image: "CT scan", clinical: "Clinical data", text: "Radiologist reading", genomic: "RNA expression" };
const DECISION = { answer: "Answers", partial: "Cautious answer", abstain: "Abstains" };
const STEPS = [
  ["people", "Patient data", "CT, clinical data, radiologist reading and RNA. Any of them may be missing.", "The model takes a CT scan, clinical data, a structured radiologist reading and RNA expression. Few patients have all four, so it is trained to work with whatever is there. Patient and hospital names are never inputs."],
  ["model", "Prediction", "Five models are averaged, and their probability is calibrated.", "Pretrained encoders turn each data type into numbers. An attention model combines them, five copies are averaged, and the probability is calibrated on separate patients."],
  ["book", "Evidence", "Facts about this patient, similar past patients and PubMed papers.", "The system collects recorded facts about the patient, finds similar patients from the training data, and searches about 2,000 PubMed abstracts. None of this changes the prediction."],
  ["check", "Checked explanation", "A language model writes claims. Unsupported ones are removed.", "A language model writes short claims, each with a citation. A separate checker removes any claim its source does not support. The checker is automatic and can make mistakes, and people have not yet verified it."],
  ["split", "Answer or abstain", "If the risk of error looks too high, it does not answer.", "A small model estimates the risk of error from five signals. Above a set threshold, or when both diagnoses stay plausible, the system abstains and says why."],
];
const badge = a => h("span", { class: `badge ${a}` }, icon(ICON[a]), DECISION[a]);
function gauge(v, mark) {
  const fill = h("i"), g = h("span", { class: "gauge" }, fill);
  fill.style.width = `${Math.max(0, Math.min(1, v)) * 100}%`;
  if (mark != null) { const u = h("u"); u.style.left = `${mark * 100}%`; g.append(u); }
  return g;
}
const segment = (label, options, value, pick) => {
  const box = h("div", { class: "seg", role: "group", "aria-label": label }, options.map(([v, t]) => h("button", { type: "button", "aria-pressed": String(v === value), onclick: e => {
    for (const b of box.children) b.setAttribute("aria-pressed", String(b === e.currentTarget)); pick(v); } }, t)));
  return box;
};

// The explanations of every page are in explain.json.
const opening = id => explain[id] ? h("p", { class: "opening" }, explain[id].lead) : null;
const about = id => explain[id] ? h("section", { class: "explain", "aria-label": "Explanation" }, h("div", {}, explain[id].blocks.map(([t, d]) => h("article", {}, h("h3", {}, t), h("p", {}, d)))),
  explain[id].terms.length > 0 && h("dl", {}, explain[id].terms.map(([t, d]) => h("div", {}, h("dt", {}, t), h("dd", {}, d))))) : null;

// A long page as tabs, one shown at a time. Each tab has its own address, for example #/results/later.
function tabs(path, items, open, label, picked) {
  const bar = h("nav", { class: "tabs", "aria-label": label }), pager = h("nav", { class: "pager", "aria-label": "Back and next" }), at = Math.max(0, items.findIndex(x => x[0] === open));
  const panes = items.map(([id, , ...kids]) => h("div", { class: "pane", id: `tab-${id}`, tabindex: "-1" }, opening(`${path.split("/")[0]}/${id}`), ...kids, about(`${path.split("/")[0]}/${id}`)));
  const box = h("div", { class: "tabbed" }, bar, ...panes, pager);
  const link = (i, cls, text) => h("a", { class: cls, href: `#/${path}/${items[i][0]}`, onclick: e => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    const hash = e.currentTarget.hash;
    if (hash !== location.hash) history.pushState(null, "", hash);
    show(i); panes[i].focus({ preventScroll: true });
    if (box.getBoundingClientRect().top < 0 || cls !== "tab") box.scrollIntoView();
  } }, text);
  const show = i => {
    panes.forEach((p, k) => { p.hidden = k !== i; });
    bar.replaceChildren(...items.map((x, k) => { const a = link(k, "tab", x[1]); if (k === i) a.setAttribute("aria-current", "true"); return a; }));
    pager.replaceChildren(...[i > 0 && link(i - 1, "back", `Back: ${items[i - 1][1]}`), i < items.length - 1 && link(i + 1, "next", `Next: ${items[i + 1][1]}`)].filter(Boolean));
    picked?.(items[i][0]);
  };
  show(at);
  return box;
}

const base = "data";
let index, study, drawn, explain;
const cache = new Map();
async function json(path) {
  if (!cache.has(path)) {
    const r = await fetch(path);
    if (!r.ok) throw new Error(`${path} could not be read (${r.status}).`);
    cache.set(path, await r.json());
  }
  return cache.get(path);
}

/* ---------- overview ---------- */
function dial() {
  const { n, points } = study.curves.histology;
  let mode = "joint", at = points.findIndex(p => p.coverage === 80);
  const picture = h("div"), key = h("div", { class: "key", "aria-live": "polite" }), out = h("output");
  const shape = (kind, x, y, r) => kind === "wrong" ? s("path", { class: "wrong", d: `M${x},${y - r * 1.25}L${x + r * 1.25},${y}L${x},${y + r * 1.25}L${x - r * 1.25},${y}Z` }) : s("circle", { class: kind, cx: x, cy: y, r: kind === "none" ? r - .7 : r });
  const draw = () => {
    const p = points[at], wrong = p[mode], cols = 34, g = 15, svg = s("svg", { class: "dots", viewBox: `0 0 ${cols * g} ${Math.ceil(n / cols) * g}`, role: "img", "aria-label": `${p.answered - wrong} correct answers, ${wrong} wrong answers, ${n - p.answered} not answered` });
    for (let i = 0; i < n; i++) svg.append(shape(i < p.answered - wrong ? "right" : i < p.answered ? "wrong" : "none", (i % cols + .5) * g, (Math.floor(i / cols) + .5) * g, 5));
    picture.replaceChildren(svg);
    key.replaceChildren(...[["right", p.answered - wrong, "answered correctly"], ["wrong", wrong, "answered wrongly"], ["none", n - p.answered, "not answered"]].map(([k, v, t]) =>
      h("span", {}, s("svg", { class: "dots", viewBox: "0 0 14 14", "aria-hidden": "true" }, shape(k, 7, 7, 5)), h("b", {}, v), ` ${t}`)));
    out.textContent = `${p.coverage}% of patients`;
  };
  const range = h("input", { type: "range", min: 0, max: points.length - 1, value: at, oninput: e => { at = +e.target.value; draw(); } });
  draw();
  return h("section", { class: "dial", "aria-label": "Try the trade-off" }, h("h2", {}, `Let it answer more, and see what happens to ${n} patients`),
    segment("How the system judges its own risk", [["confidence", "Confidence only"], ["joint", "With evidence checks"]], mode, v => { mode = v; draw(); }),
    picture, key, h("label", { class: "slide" }, "Let the system answer ", out, range),
    h("p", { class: "soft small" }, "This ranks patients by estimated risk only. In the Cases page the system also abstains when both diagnoses stay plausible, so it answers fewer."));
}
const flow = () => h("ol", { class: "flow" }, STEPS.map(([i, t, d]) => h("li", {}, icon(ICON[i]), h("h3", {}, t), h("p", {}, d))));
function home() {
  const m = study.main[0];
  return ["Overview", "home", h("div", {},
    h("div", { class: "hero" }, h("div", {}, h("h1", {}, "When should a medical AI say it doesn’t know?"),
      h("p", { class: "lead" }, "This system reads lung cancer data, shows the evidence behind each statement, and can decline to answer."),
      h("p", { class: "finding" }, h("b", {}, "What we found: "), "checking the evidence did not measurably improve its choice of when to decline. Switch between the two methods here and the picture barely changes."),
      h("a", { class: "go", href: "#/cases/histology" }, "Explore the patients")), dial()), opening("home"), about("home"),
    h("section", { class: "block" }, h("h2", {}, "How a case moves through the system"), flow()),
    h("section", { class: "block" }, h("h2", {}, "The study in four numbers"), h("dl", { class: "facts" }, [
      [study.curves.histology.n, "patients from two hospitals used for development"], [study.main[1].n, "patients from a separate dataset, tested only once"],
      ["4", "types of data, any of which may be missing"], [m.estimate.toFixed(3), `change in the main error score, 95% interval ${m.low.toFixed(3)} to ${m.high.toFixed(3)}. Below zero would be better`],
    ].map(([a, b]) => h("div", {}, h("dt", { class: "num" }, String(a).replace("-", "−")), h("dd", {}, b.replaceAll(" -", " −")))))))];
}

/* ---------- list of cases ---------- */
const filters = { q: "", action: "", hospital: "", mods: "", group: "" };
const GROUP = { development: "Development", external: "External test", untaught: "Cancer type never taught" };
const mods = c => h("span", { class: "mods" }, Object.entries(MOD).map(([k, t]) => { const on = c.modalities.includes(k), i = icon(ICON[k], `${t}: ${on ? "available" : "missing"}`); if (!on) i.classList.add("off"); return i; }));
const matches = (c, task) => {
  const q = filters.q.trim().toLowerCase(), name = `case ${String(c.n).padStart(3, "0")} ${c.hospital} ${index.tasks[task].classes[c.pred]}`.toLowerCase();
  return (!q || name.includes(q)) && (!filters.action || c.action === filters.action) && (!filters.hospital || c.hospital === filters.hospital) && (!filters.mods || c.modalities.length === +filters.mods) && (!filters.group || c.group === filters.group);
};
function cases(task) {
  const t = index.tasks[task];
  if (!t) throw new Error("There is no such list of cases.");
  if (filters.hospital && !t.cases.some(c => c.hospital === filters.hospital)) filters.hospital = "";
  if (filters.group && !t.cases.some(c => c.group === filters.group)) filters.group = "";
  let shown = 20;
  const list = h("div", { class: "list" }), more = h("div", { class: "more" }), count = h("p", { class: "soft", "aria-live": "polite" });
  const draw = () => {
    const hits = t.cases.filter(c => matches(c, task));
    count.textContent = `${hits.length} of ${t.cases.length} cases. The mark on each risk bar is the limit: above it, the system abstains.${filters.group && filters.group !== "development" ? " The list compares this limit with one combined risk for each patient. The test itself compared the same limit with the risk of each of its five models separately, so the share of abstentions in Results is different." : ""}`;
    list.replaceChildren(h("div", { class: "row head", "aria-hidden": "true" }, ["Case", "Decision", "Model leans towards", "Estimated risk of error", "Data", "Hospital"].map(x => h("span", {}, x))),
      ...(hits.length ? hits.slice(0, shown).map(c => h("a", { class: "row", href: `#/case/${c.id}` }, h("b", { class: "num" }, `Case ${String(c.n).padStart(3, "0")}`), h("span", {}, badge(c.action)), h("span", {}, cap(t.classes[c.pred])),
        h("span", { class: "strip" }, gauge(c.risk, t.threshold), h("b", {}, pct(c.risk))), mods(c), h("span", { class: "soft" }, c.hospital)))
        : [h("div", { class: "empty" }, h("p", {}, "No case matches these filters."), h("button", { class: "plain", type: "button", onclick: () => { Object.keys(filters).forEach(k => { filters[k] = ""; }); go(); } }, "Clear filters"))]));
    const left = hits.length - shown, add = (n, text) => h("button", { class: "plain", type: "button", onclick: () => { const from = shown; shown += n; draw(); list.querySelectorAll("a.row")[from]?.focus({ preventScroll: true }); } }, text);
    more.replaceChildren(...(left > 0 ? [h("span", { class: "soft" }, `Showing ${shown} of ${hits.length}`), add(20, `Show ${Math.min(20, left)} more`), left > 20 && add(left, "Show all")].filter(Boolean) : []));
  };
  const pick = (k, label, options) => h("label", {}, label, h("select", { onchange: e => { filters[k] = e.target.value; shown = 20; draw(); } }, options.map(([v, x]) => h("option", { value: v, selected: filters[k] === v }, x))));
  const n = a => t.cases.filter(c => c.action === a).length;
  draw();
  return ["Cases", "cases", h("div", {}, h("h1", {}, "Cases"), opening("cases"), h("div", { class: "bar" },
    segment("Question", [["histology", "Cancer type"], ["egfr", "EGFR mutation"]], task, v => { location.hash = `#/cases/${v}`; }),
    h("label", {}, "Search", h("input", { type: "search", value: filters.q, placeholder: "Case number or diagnosis", oninput: e => { filters.q = e.target.value; shown = 20; draw(); } })),
    pick("action", "Decision", [["", "All decisions"], ...Object.entries(DECISION).map(([k, v]) => [k, `${v} (${n(k)})`])]),
    h("details", { class: "filters", open: !!(filters.group || filters.hospital || filters.mods) }, h("summary", {}, "More filters"), h("div", {}, task === "histology" && pick("group", "Patients", [["", "All patients"], ...Object.entries(GROUP)]),
    pick("hospital", "Hospital", [["", "All hospitals"], ...[...new Set(t.cases.map(c => c.hospital))].sort().map(x => [x, x])]),
    pick("mods", "Data available", [["", "Any"], ...[4, 3, 2, 1].map(k => [String(k), k === 4 ? "All four types" : k === 1 ? "One type" : `${k} types`])])))), count,
    task === "egfr" && h("p", { class: "soft" }, "It abstains on most EGFR cases: with so few mutant patients to calibrate on, it can almost never rule a mutation out."), h("br"), list, more, about("cases"))];
}

/* ---------- one case ---------- */
function film(c) {
  if (!c.ct) return h("section", { class: "film" }, h("div", { class: "none" }, h("h2", {}, "No CT for this case"), h("p", {}, "The prediction used the other data types only.")));
  // One picture holds all slices, stacked. The slice where the tumour is largest has its own picture and takes the place of its nearest neighbour.
  const n = c.ct.slices, tumour = c.ct.tumour, view = h("canvas", { role: "img", "aria-label": "CT scan of this patient" }), pos = h("span", { class: "num" }), all = new Image(), largest = new Image();
  let k = tumour ? tumour.at : Math.floor(n / 2), turn = 0, on = true;
  const draw = () => {
    pos.textContent = `Slice ${k + 1} of ${n}`; range.value = k; range.setAttribute("aria-valuetext", `${pos.textContent}${tumour?.lines[k] ? ", tumour outlined" : ""}`);
    const own = tumour?.at === k, from = own ? largest : all;
    if (!from.naturalWidth) return;
    const w = from.naturalWidth, high = own ? from.naturalHeight : from.naturalHeight / n, sharp = 3;  // drawn larger, so that the line is thin
    if (view.width !== w * sharp || view.height !== high * sharp) { view.width = w * sharp; view.height = high * sharp; }
    const g = view.getContext("2d");
    g.drawImage(from, 0, own ? 0 : k * high, w, high, 0, 0, w * sharp, high * sharp);
    if (!on) return;
    g.strokeStyle = "#ffd36b"; g.lineWidth = 3; g.lineJoin = "round";
    for (const line of tumour?.lines[k] ?? []) {
      g.beginPath();
      for (let i = 0; i < line.length; i += 2) g.lineTo(line[i] * sharp, line[i + 1] * sharp);
      g.stroke();
    }
  };
  const range = h("input", { type: "range", min: 0, max: n - 1, "aria-label": "Slice, from top to bottom of the chest", oninput: e => { k = +e.target.value; draw(); } });
  const screen = h("div", { class: "screen" }, view, h("span", { class: "side r" }, "R"), h("span", { class: "side l" }, "L"));
  screen.addEventListener("wheel", e => { e.preventDefault(); turn += e.deltaY; if (Math.abs(turn) > 30) { k = Math.max(0, Math.min(n - 1, k + Math.sign(turn))); turn = 0; draw(); } }, { passive: false });
  for (const x of [all, largest]) { x.addEventListener("load", draw); x.addEventListener("error", () => { pos.textContent = "The scan could not be loaded"; }); }
  all.src = `${base}/${c.ct.path}`;
  if (tumour) largest.src = `${base}/${tumour.path}`;
  draw();
  const note = tumour ? h("div", { class: "tumour" }, h("label", {}, h("input", { type: "checkbox", checked: true, onchange: e => { on = e.target.checked; draw(); } }), " Show the tumour"),
    h("button", { type: "button", onclick: () => { k = tumour.at; draw(); } }, "Go to the largest slice"), h("p", {}, "The yellow line comes with the dataset. The model never saw it: it was given the whole lungs."))
    : h("div", { class: "tumour" }, h("p", {}, "No usable tumour outline for this scan. The model was given the whole lungs."));
  return h("section", { class: "film", "aria-label": "CT viewer" }, screen, h("div", { class: "ctrl" }, h("label", {}, range), pos), note);
}
const SIGNAL = [
  ["confidence", "Model probability", "Higher is more certain, but it is not proof", v => v, pct], ["disagreement", "Disagreement between the five models", "Lower is better", v => v / .5, v => v.toFixed(2)],
  ["case_agreement", "Similar past patients with this diagnosis", "Partly reflects which cancer is common at the hospital", v => v, pct],
  ["literature_margin", "Literature support", "From −1 (against) to +1 (for the prediction)", v => (v + 1) / 2, v => `${v < 0 ? "−" : "+"}${Math.abs(v).toFixed(2)}`],
  ["supported_fraction", "Claims backed by their source", "Almost always high, even when the prediction is wrong", v => v, pct],
];
async function detail(id, open) {
  const task = Object.keys(index.tasks).find(k => index.tasks[k].cases.some(c => c.id === id));
  if (!task) throw new Error("There is no case with this number.");
  const t = index.tasks[task], c = await json(`${base}/cases/${id}.json`), name = t.classes[c.pred], seen = t.cases.filter(x => matches(x, task)), list = seen.some(x => x.id === id) ? seen : t.cases, i = list.findIndex(x => x.id === id);
  const title = `Case ${String(c.n).padStart(3, "0")}`, facts = c.evidence.filter(e => e.kind === "patient_fact"), papers = c.evidence.filter(e => e.kind === "literature");
  const source = {}, chips = [];
  const show = (cites, chip) => {
    const off = chip.getAttribute("aria-pressed") === "true";
    Object.values(source).forEach(e => e.classList.remove("on")); chips.forEach(b => b.setAttribute("aria-pressed", "false"));
    if (off) return;
    chip.setAttribute("aria-pressed", "true");
    const e = source[cites]; e.classList.add("on");
    e.scrollIntoView({ block: "nearest", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  };
  const mark = (alias, ...kids) => (source[alias] = h("div", { class: "fact lit" }, h("b", {}, alias), h("div", {}, kids)));
  const cite = a => { if (!source[a]) return h("span", { class: "soft small" }, a === "MODEL" ? " from the model itself" : ` ${a}`); const b = h("button", { class: "cite", type: "button", "aria-pressed": "false", "aria-label": `Show source ${a}`, onclick: () => show(a, b) }, a); chips.push(b); return b; };
  const sources = h("section", { class: "panel" }, h("h2", {}, "Sources"), h("p", { class: "soft" }, "Quoted as recorded. Nothing here was written by the language model."),
    h("h3", {}, "About this patient"), h("div", { class: "two" }, facts.length ? facts.map(e => mark(e.alias, h("span", { class: "soft small" }, e.field), h("br"), cap(e.value))) : h("p", { class: "soft" }, "No recorded facts were used.")),
    h("br"), h("h3", {}, "From the literature"), papers.length ? papers.map(e => mark(e.alias, h("a", { href: `https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(e.pmid)}/`, target: "_blank", rel: "noopener noreferrer" }, e.title), h("span", { class: "soft small" }, ` ${e.year}`),
      h("blockquote", {}, e.content), !e.source_ok && h("p", { class: "warn small" }, "This quote does not match the stored abstract."))) : h("p", { class: "soft" }, "No papers were used."));
  const right = c.truth === c.pred, reveal = h("div", { class: "truth" }, h("button", { class: "plain", type: "button", onclick: () => {
    reveal.replaceChildren(c.truth == null ? h("p", {}, h("b", {}, "Large cell carcinoma."), " The model was never taught this type, so neither of its two answers could be right.") : h("p", {}, h("b", {}, `${cap(t.classes[c.truth])}.`), ` The model’s ${c.action === "abstain" ? "leaning" : "answer"} was ${right ? "right" : "wrong"}.`)); } }, "Show the true diagnosis"));
  const steps = [];  // previous and next keep the open tab
  const step = (x, label) => { if (!x) return null; const e = h("a", { class: "plain" }, label); steps.push([e, x.id]); return e; };
  return [title, "cases", h("div", {},
    h("div", { class: "crumb" }, h("a", { href: `#/cases/${task}` }, "All cases"), h("h1", {}, title), c.group !== "development" && h("span", { class: "made" }, GROUP[c.group]), h("span", { class: "soft" }, c.hospital), h("div", { class: "step" }, step(list[i - 1], "Previous"), step(list[i + 1], "Next"))),
    h("section", { class: `verdict ${c.action}` }, h("span", { class: "mark" }, icon(ICON[c.action])),
      h("div", {}, h("h2", {}, c.action === "answer" ? cap(name) : c.action === "partial" ? `${cap(name)}, with caution` : "The system does not answer"),
        h("div", { class: "why" }, c.action === "abstain" && h("p", {}, `It leaned towards ${name}, but:`), c.reasons.length ? h("ul", {}, c.reasons.map(r => h("li", {}, cap(r)))) : h("p", {}, "The estimated risk is below the limit and only one diagnosis stays plausible."))),
      h("dl", { class: "gauges" }, h("div", {}, h("dt", {}, "Model probability"), h("dd", { class: "num" }, pct(c.confidence)), gauge(c.confidence), h("small", {}, "Confidence is not proof of correctness")),
        h("div", {}, h("dt", {}, "Estimated risk of error"), h("dd", { class: "num" }, pct(c.risk)), gauge(c.risk, c.threshold), h("small", {}, `Abstains above ${pct(c.threshold)}`)))),
    tabs(`case/${id}`, [["scan", "Scan and data", h("div", { class: "case" }, film(c),
      h("section", { class: "panel" }, h("h2", {}, "Data for this patient"), h("br"), h("ul", { class: "modlist mods" }, Object.entries(MOD).map(([k, x]) => { const on = c.modalities.includes(k), g = icon(ICON[k]); if (!on) g.classList.add("off"); return h("li", {}, g, h("span", { class: on ? "" : "soft" }, on ? x : `${x}: missing`)); }))))],
      ["why", "Explanation and sources", h("div", { class: "case" }, h("section", { class: "panel" }, h("h2", {}, "Explanation"), h("p", { class: "soft" }, "Written by a language model. The automatic check only asks whether the source says this. Select a citation to see its source."),
        c.no_explanation ? h("p", {}, "No usable explanation was produced for this case. The decision above does not depend on the text.") : c.claims.length ? h("ul", { class: "claims" }, c.claims.map(x => h("li", {}, x.text, x.cites.map(cite)))) : h("p", {}, "No claim passed the source check."),
        c.removed.length > 0 && h("details", {}, h("summary", {}, `${c.removed.length} ${c.removed.length === 1 ? "claim" : "claims"} removed by the checker`), c.removed.map(x => h("div", { class: "cut" }, h("s", {}, x.text), h("p", { class: "soft small" }, cap(x.reason)))))),
        sources)],
      ["signals", "Risk signals", h("section", { class: "panel" }, h("h2", {}, "Signals behind the risk estimate"), h("p", { class: "soft" }, "The mark shows the typical (median) development patient."),
        h("ul", { class: "signals" }, SIGNAL.map(([k, x, hint, pos, fmt]) => { const v = k === "supported_fraction" && c.no_explanation ? null : c.signals[k]; return h("li", {}, h("div", { class: "line" }, h("span", {}, x), h("span", { class: "num" }, v == null ? "Not available" : fmt(v))), v != null && gauge(pos(v), t.typical?.[k] != null ? pos(t.typical[k]) : null), h("p", { class: "soft small" }, hint)); })))],
      ["truth", "Was it right?", h("section", { class: "panel" }, h("h2", {}, "Was it right?"), h("p", { class: "soft" }, "From the study records. The model was not trained on this patient."), reveal)]], open, "Parts of this case", tab => steps.forEach(([e, x]) => { e.href = `#/case/${x}/${tab}`; })))];
}

/* ---------- results ---------- */
const sign = v => v.toFixed(3).replace("-", "−");
const grid = (head, body) => h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, head.map(x => h("th", { scope: "col" }, x)))), h("tbody", {}, body.map(r => h("tr", {}, r.map(x => h("td", {}, x)))))));
const table = (head, body) => h("details", { class: "small" }, h("summary", {}, "Show the numbers"), grid(head, body));
const panel = (wide, title, note, ...kids) => h("section", { class: `panel ${wide ? "wide" : ""}` }, h("h2", {}, title), h("p", { class: "soft" }, note), ...kids);
const QUESTION = { histology: "Cancer type", egfr: "EGFR mutation" };
function later(title, note, data, name, span, ticks) {
  const one = data.every(m => m.task === data[0].task);  // the title already names the question
  const label = m => one ? name(m) : `${m.task === "egfr" ? "EGFR" : "Cancer type"}, ${name(m)}`;
  return panel(false, title, note, sized(h("div"), w => rows(w, { label: `${title} Differences with 95% intervals`, min: -span, max: span, ref: 0, ticks, format: v => Math.abs(v) < .005 ? "0" : v.toFixed(2).replace("-", "−"), note: "Worse  |  Better",
    items: data.map(m => ({ name: label(m), ...m, tip: `${label(m)}, ${m.n} patients\n${sign(m.estimate)} (${sign(m.low)} to ${sign(m.high)})` })) })), table(["Comparison", "Patients", "Change", "95% interval"], data.map(m => [label(m), m.n, sign(m.estimate), `${sign(m.low)} to ${sign(m.high)}`])));
}
function results(open) {
  const slot = h("div"), a = study.abstention;
  const plot = task => { const d = study.curves[task]; slot.replaceChildren(sized(h("div"), w => curve(w, d)), table(["Answered", "Wrong, confidence only", "Wrong, with evidence checks"], d.points.map(p => [`${p.answered} (${p.coverage}%)`, p.confidence, p.joint]))); };
  plot("histology");
  const chart = o => sized(h("div"), w => rows(w, o));
  return ["Results", "results", h("div", {}, h("h1", {}, "We found no benefit from evidence checks"), h("p", { class: "lead" }, "We expected that checking the evidence would help the model choose when not to answer. For cancer type, neither the development data nor the external test showed a measurable benefit. For EGFR mutation, the checks made it worse."),
    tabs("results", [["main", "Main result", h("div", { class: "charts" },
      panel(true, "Error rate as the system answers more patients", "Lower is better. If evidence checks helped, the dashed line would sit clearly below the solid one.", segment("Question", [["histology", "Cancer type"], ["egfr", "EGFR mutation"]], "histology", plot),
        h("div", { class: "legend" }, [["s1", "Confidence only"], ["s2", "With evidence checks"]].map(([c, x]) => h("span", {}, s("svg", { viewBox: "0 0 28 10", class: "key-line" }, s("path", { class: c, d: "M0 5H28" })), x))), h("div", { class: "chart" }, slot)),
      panel(false, "Main result", "Change in error score (AURC) when evidence checks are added, with 95% intervals. Left of zero means they helped.", chart({ label: "Change in error score with 95% intervals", min: -.14, max: .14, ref: 0, ticks: [-.1, 0, .1], format: v => v ? sign(v) : "0", note: "Better  |  Worse",
        items: study.main.map(m => ({ name: m.label, ...m, tip: `${m.label}, ${m.n} patients\n${sign(m.estimate)} (${sign(m.low)} to ${sign(m.high)})` })) }), table(["Data", "Patients", "Change", "95% interval"], study.main.map(m => [m.label, m.n, sign(m.estimate), `${sign(m.low)} to ${sign(m.high)}`]))))],
    ["hospitals", "Hospitals and new cancers", h("div", { class: "charts" },
      panel(false, "Accuracy depends on the hospital", "AUROC with 95% intervals: 0.5 is guessing, 1 is perfect. Only Radiogenomics has RNA and radiologist readings.", chart({ label: "AUROC by hospital with 95% intervals", min: .4, max: 1, ref: .5, ticks: [.5, .75, 1], format: v => v.toFixed(2),
        items: study.auroc.map(m => { const x = `${m.task === "egfr" ? "EGFR" : "Cancer type"}, ${m.hospital}`; return { name: x, ...m, tip: `${x}, ${m.n} patients\n${m.estimate.toFixed(2)} (${m.low.toFixed(2)} to ${m.high.toFixed(2)})` }; }) }), table(["Question and hospital", "Patients", "AUROC", "95% interval"], study.auroc.map(m => [`${m.task === "egfr" ? "EGFR" : "Cancer type"}, ${m.hospital}`, m.n, m.estimate.toFixed(2), `${m.low.toFixed(2)} to ${m.high.toFixed(2)}`]))),
      panel(false, "It does not recognise an unfamiliar cancer", "Share of patients it abstains on. Large cell cancer was never taught, so it should always abstain there.", chart({ label: "Share of patients the system abstains on", min: 0, max: 1, ref: 0, ticks: [0, .5, 1], format: pct,
        items: [["Large cell cancer, never taught", a["large cell"]], ["Ordinary patients, same hospital (Lung1)", a["Lung1, in class (comparator)"]]].map(([name, estimate]) => ({ name, estimate, tip: `${name}\n${pct(estimate)}` })) }), table(["Patients", "Abstains"], [["Large cell cancer", pct(a["large cell"])], ["Ordinary Lung1 patients", pct(a["Lung1, in class (comparator)"])]])),
      panel(false, "The list of plausible diagnoses misses too often", "How often the list of plausible diagnoses contains the true one. The target is 90%, marked by the dark line. The less common diagnosis at each hospital falls short.", chart({ label: "Coverage of the plausible set by hospital and diagnosis", min: .6, max: 1, ref: .9, ticks: [.6, .75, .9, 1], format: pct,
        items: study.conformal.map(m => ({ name: `${m.hospital}, ${m.class}`, estimate: m.coverage, tip: `${m.hospital}, ${m.class}\n${pct(m.coverage)}, target 90%` })) }), table(["Hospital", "Diagnosis", "Coverage"], study.conformal.map(m => [m.hospital, m.class, pct(m.coverage)]))))],
    ["later", "Later checks", h("section", { class: "block" }, h("h2", {}, "Checked later, after the main result was known"), h("p", { class: "lead" }, "These comparisons are exploratory. They can suggest what to test next on new patients, but they cannot prove anything."),
      h("div", { class: "charts" },
        later("Can evidence help spot wrong predictions?", "Change in how well wrong predictions are spotted (error AUROC) when retrieval signals are added to model uncertainty. Right of zero means it helped. For rare EGFR patients it rose only from below chance to chance level.", study.uncertainty, m => m.group, .35, [-.3, 0, .3]),
        later("Do other ways of combining data predict better?", "Change in AUROC within hospitals, compared with the attention model used in the study. Right of zero means better.", study.fusion, m => m.method, .06, [-.05, 0, .05]),
        ["histology", "egfr"].map(t => later(`Would another encoder do better? ${QUESTION[t]}`, "Change in AUROC within hospitals when CT-FM or MedCPT is exchanged inside the same model. Right of zero means better.", study.encoders.filter(m => m.task === t), m => m.method, .16, [-.1, 0, .1])),
        ["histology", "egfr"].map(t => later(`Do longer passages or a second ranking help? ${QUESTION[t]}`, "Change in how well the retrieved papers point to the true diagnosis (AUROC), compared with 3 sentences and the best 8 passages. Right of zero means better.", study.passages.filter(m => m.task === t), m => m.method, .16, [-.1, 0, .1]))))],
    ["steps", "Simple to full system", h("section", { class: "block" }, h("h2", {}, "From the simplest model to the full system"), h("p", { class: "soft" }, "Also checked later, so exploratory. ", "The same patients at every step. AUROC within hospitals: 0.5 is guessing. Error: wrong answers when the system answers the 80% it is surest about."),
      ...["histology", "egfr"].map(t => h("div", { class: "steps" }, h("h4", {}, QUESTION[t]), grid(["Step", "AUROC (95% interval)", "Error at 80% answered"], study.steps.filter(m => m.task === t).map(m => [m.step, `${m.auroc.toFixed(2)} (${m.low.toFixed(2)} to ${m.high.toFixed(2)})`, pct(m.error)])))))],
    ["limits", "Limits", h("section", { class: "block" }, h("h2", {}, "What these results cannot tell you"), h("ul", { class: "limits" }, [
      "The claim checker is automatic. People have not yet verified its decisions.", "“Supported” means the source says it. The source can still be wrong, and so can the prediction.",
      "Each abstention method was tuned on about 66 patients for cancer type and about 28 for EGFR, so a small benefit could have been missed.", "The external dataset has 78 patients, comes from the same centre as Lung1, and has no RNA, radiologist readings or age.", "Intervals treat the trained models as fixed, so they are somewhat too narrow."].map(x => h("li", {}, x))))]], open, "Parts of the results"))];
}
// The same file draws the images on GitHub (scripts/draw_diagrams.py).
const STATUS = { done: ["answer", "Done"], part: ["partial", "Partly done"], next: ["later", "Next"] };
const card = c => h("li", { class: `card ${c.tone ?? "base"}` }, (c.n || c.icon) && h("div", { class: "top-line" }, c.n && h("span", { class: "no" }, c.n), c.icon && icon(drawn.icons[c.icon])), h("h3", {}, c.t), h("p", {}, c.d));
const diagram = g => h("section", { class: "block", id: `d-${g.id}`, tabindex: "-1" }, h("h2", {}, g.title), h("p", { class: "lead" }, g.lead),
  h("div", { class: "dia" }, g.rows?.map((r, i) => [i > 0 && icon("M12 4v15M6 13.5l6 6 6-6"), r.label && h("p", { class: "tag-line" }, r.label), h("ol", { class: `cards c${r.cols ?? r.cards.length} ${r.flow ? "run" : ""}` }, r.cards.map(card))]),
    g.list && h("ol", { class: "road" }, g.list.map(e => h("li", {}, h("b", {}, e.when), h("div", {}, h("h3", {}, e.t), h("p", {}, e.d)), h("span", { class: `badge ${STATUS[e.status][0]}` }, STATUS[e.status][1]))))),
  g.id === "rag" && h("p", {}, h("b", {}, "Does it help? "), "The explanations follow their sources: with the papers removed, no claim about the literature was kept in 60 tested patients. But it did not measurably improve the choice of when to answer, and people have not yet judged how good the search is."));
const how = open => ["How it works", "how", h("div", {}, h("h1", {}, "How it works"),
  tabs("how", drawn.diagrams.map(g => [g.id, g.title, diagram(g)]), open, "Topics"),
  h("p", { class: "after" }, "Technical details, code and the study protocol are on ", h("a", { href: "https://github.com/hash123shaikh/trustworthy-multimodal-ai" }, "GitHub"), "."))];

/* ---------- navigation ---------- */
let latest = 0;
async function go(first) {
  const mine = ++latest, [, page = "", arg = "", part = ""] = location.hash.split("/");
  let view;
  try { view = page === "cases" ? cases(arg || "histology") : page === "case" ? await detail(arg, part) : page === "results" ? results(arg) : page === "how" ? how(arg) : home(); }
  catch (e) { view = ["Not found", "", h("div", {}, h("h1", {}, "This page could not be opened"), h("p", { class: "lead" }, e.message), h("a", { class: "go", href: "#/cases/histology" }, "Go to all cases"))]; }
  if (mine !== latest) return;
  document.title = `${view[0]} | Evidence-grounded lung AI`;
  main.replaceChildren(view[2]);
  document.querySelectorAll("[data-nav]").forEach(a => a.dataset.nav === view[1] ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (first !== true) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
}
document.getElementById("theme").addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("theme", next); } catch { /* storage may be blocked */ }
});
document.querySelector(".skip").addEventListener("click", e => { e.preventDefault(); main.focus(); });
try {
  [index, study, drawn, explain] = await Promise.all([json(`${base}/index.json`), json(`${base}/study.json`), json("diagrams.json"), json("explain.json")]);
  addEventListener("hashchange", go);
  await go(true);
} catch (e) { main.replaceChildren(h("p", { class: "loading" }, `The data could not be loaded. ${e.message}`)); }
