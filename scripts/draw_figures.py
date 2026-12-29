"""Draw the README pictures from the study's own files: `python scripts/draw_figures.py`.

One mark is one patient: a dot is a right answer, a diamond a wrong one, an open ring a patient the system declined to answer.
Every picture has its own dark background, like a lightbox for scans, so it looks the same in light and dark mode. Only the
opening has a light and a dark version; its free drawings are credited in docs/images/drawings/README.md.
"""
import base64
import json
import random
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Noto Sans',Helvetica,Arial,sans-serif"
BAND, CARD, LINE, INK, SOFT = "#0b2a38", "#123a4c", "#2f5a6d", "#f1f8fb", "#b4ccd7"
RIGHT, WRONG, RING = "#45bfe3", "#ff8143", "#ffd86b"
DATA = {"CT": ("scan", "#5aa9f5"), "Reading": ("text", "#c3a2ff"), "RNA": ("gene", "#f472ae"), "Clinical": ("form", "#c5d44e")}
STOPS = [("Scan", "scan"), ("Features", "gear"), ("Prediction", "merge"), ("Evidence", "book"), ("Answer or not", "shield"), ("New dataset", "people"), ("App", "screen")]
STRIPS = {"1": [1], "2": [2], "3": [3], "4": [4], "5": [5], "6": [6], "7": [7], "1-2": [1, 2], "2-3": [2, 3], "3-4": [3, 4], "3-5": [3, 5], "4-5": [4, 5], "3-6": [3, 4, 5, 6],
          "all": [1, 2, 3, 4, 5, 6, 7]}
ICONS = json.loads((ROOT / "web" / "diagrams.json").read_text())["icons"]


def study() -> dict:
    return json.loads((ROOT / "web" / "data" / "study.json").read_text())


def rows(report: str) -> list[list[str]]:
    return [[c.strip() for c in line.strip("| \n").split("|")] for line in (ROOT / "docs" / "results" / report).read_text().splitlines() if line.startswith("|")]


def counts(method: str) -> tuple[int, int, int]:
    """Right, wrong and declined cancer-type patients when 80% are answered."""
    c = study()["curves"]["histology"]
    p = next(p for p in c["points"] if p["coverage"] == 80)
    return p["answered"] - p[method], p[method], c["n"] - p["answered"]


class Art:
    def __init__(self, w: int, h: int, title: str, desc: str):
        self.w, self.h, self.title, self.desc, self.out = w, h, title, desc, []

    def add(self, s: str):
        self.out.append(s)

    def text(self, x, y, s, size=20, fill=INK, weight=400, anchor="start"):
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')

    def box(self, x, y, w, h, fill=CARD, stroke="none", r=12):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

    def line(self, x1, y1, x2, y2, stroke=LINE, width=2, dash=""):
        self.add(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')

    def icon(self, name, x, y, colour, size=26):
        self.add(f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" d="{ICONS[name]}" fill="none" stroke="{colour}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>')

    def mark(self, kind: int, x, y, r=5.0, extra=""):
        if kind == 0:
            self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{RIGHT}"{extra}/>')
        elif kind == 1:
            k = r * 1.35
            self.add(f'<path d="M{x:.1f} {y - k:.1f}l{k:.1f} {k:.1f}l{-k:.1f} {k:.1f}l{-k:.1f} {-k:.1f}z" fill="{WRONG}"{extra}/>')
        else:
            self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - .6:.1f}" fill="none" stroke="{RING}" stroke-width="2"{extra}/>')

    def svg(self, style: str = "") -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" font-family="{FONT}"><title>{escape(self.title)}</title>'
                f'<desc>{escape(self.desc)}</desc>{style}<rect width="{self.w}" height="{self.h}" rx="18" fill="{BAND}"/>' + "".join(self.out) + "</svg>\n")


LEFT_LUNG = [(-62, 0), (-100, 16), (-136, 70), (-162, 145), (-177, 225), (-182, 300), (-168, 322), (-130, 300), (-88, 282), (-46, 280), (-26, 250), (-24, 180), (-24, 115), (-28, 52), (-42, 12)]
RIGHT_LUNG = [(62, 0), (100, 16), (136, 70), (162, 145), (177, 225), (182, 300), (168, 322), (130, 300), (98, 286), (74, 282), (70, 236), (44, 190), (26, 160), (24, 110), (28, 52), (42, 12)]


def smooth(points: list, times: int = 3) -> list:
    for _ in range(times):
        points = [q for a, b in zip(points, points[1:] + points[:1]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))]
    return points


def inside(x, y, shape) -> bool:
    hit = False
    for (x1, y1), (x2, y2) in zip(shape, shape[1:] + shape[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def lung_points(n: int) -> list:
    """Exactly n points on a honeycomb inside two lungs."""
    shapes = [smooth(LEFT_LUNG), smooth(RIGHT_LUNG)]
    for k in range(4000):
        step = 17.5 - (k % 200) * .02
        dx, dy = (k // 200) * step / 20, (k % 7) * step / 7
        points = [(x, y) for j in range(-1, 30) for i in range(-14, 15) for x, y in [(i * step + (j % 2) * step / 2 + dx, j * step * .866 + dy)] if any(inside(x, y, s) for s in shapes)]
        if len(points) == n:
            return points
    raise ValueError(f"no grid with {n} points")


# one breath in, once; without animation every mark is simply there
BREATH = "<style>@media (prefers-reduced-motion:no-preference){.p{animation:b .7s ease-out backwards}}@keyframes b{from{opacity:.12}}</style>"


def lungs(a: Art, n: tuple, cx: float, top: float):
    a.add(f'<path d="M{cx} {top - 26}V{top + 48}M{cx} {top + 48}L{cx - 26} {top + 84}M{cx} {top + 48}L{cx + 26} {top + 84}" fill="none" stroke="{LINE}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
    for shape in (LEFT_LUNG, RIGHT_LUNG):
        d = "L".join(f"{cx + 1.045 * x:.1f} {top - 6 + 1.045 * y:.1f}" for x, y in smooth(shape))
        a.add(f'<path d="M{d}Z" fill="{CARD}" stroke="{LINE}" stroke-width="2"/>')
    kinds = [k for k, c in enumerate(n) for _ in range(c)]
    random.Random(7).shuffle(kinds)  # the place of a mark has no meaning
    for kind, (x, y) in zip(kinds, lung_points(len(kinds))):
        a.mark(kind, cx + x, top + y, 5.4, f' class="p" style="animation-delay:{y / 260:.2f}s"')


def hero() -> str:
    n = counts("joint")
    a = Art(880, 400, "When should a medical AI say I don't know?",
            f"Two lungs drawn from {sum(n)} marks, one for each patient. {n[0]} were answered correctly, {n[1]} wrongly, and for {n[2]} the system declined to answer.")
    for i, s in enumerate(["When should", "a medical AI say", "“I don’t know”?"]):
        a.text(44, 92 + 54 * i, s, 46, weight=750)
    a.text(44, 248, "It reads the scan. It cites its sources.", 21, SOFT)
    a.text(44, 277, "And it can decline to answer.", 21, SOFT)
    x = 52
    for kind, (count, word) in enumerate(zip(n, ["right", "wrong", "declined"])):
        a.mark(kind, x, 338, 8)
        a.text(x + 17, 345, f"{count} {word}", 21, weight=650)
        x += 128 if kind == 0 else 124
    a.text(44, 374, f"One mark is one patient, {sum(n)} in all.", 16, SOFT)
    lungs(a, n, 672, 44)
    return a.svg(BREATH)


def hero_phone() -> str:
    n = counts("joint")
    a = Art(480, 660, "When should a medical AI say I don't know?", f"{n[0]} right, {n[1]} wrong, {n[2]} declined, of {sum(n)} patients.")
    for i, s in enumerate(["When should", "a medical AI say", "“I don’t know”?"]):
        a.text(30, 70 + 56 * i, s, 50, weight=750)
    lungs(a, n, 240, 232)
    x = 36
    for kind, (count, word) in enumerate(zip(n, ["right", "wrong", "declined"])):
        a.mark(kind, x, 606, 9)
        a.text(x + 16, 614, f"{count} {word}", 23, weight=650)
        x += 142 if kind == 0 else 134
    a.text(30, 644, f"One mark is one patient, {sum(n)} in all.", 20, SOFT)
    return a.svg(BREATH)


def mistakes() -> str:
    both = [("Confidence only", counts("confidence")), ("With evidence checks", counts("joint"))]
    a = Art(640, 474, "The same 410 patients, almost the same mistakes", " ".join(f"{t}: {r} right, {w} wrong, {d} declined." for t, (r, w, d) in both))
    a.text(28, 44, "Same patients, almost the same mistakes", 25, weight=700)
    for side, (title, n) in enumerate(both):
        x0, y0 = 28 + side * 304, 112
        a.text(x0, 88, title, 21, SOFT, 600)
        kinds = [k for k, c in enumerate(n) for _ in range(c)]
        for i, kind in enumerate(kinds):
            a.mark(kind, x0 + 6 + (i % 21) * 13.4, y0 + (i // 21) * 13.4, 4.7)
        x = x0 + 8
        for kind, word in enumerate(["right", "wrong", "declined"]):
            a.mark(kind, x, 402, 7)
            a.text(x + 13, 409, str(n[kind]), 23, weight=700)
            a.text(x - 7, 434, word, 18, SOFT)
            x += 92
    return a.svg()


def result() -> str:
    main = study()["main"]
    names = ["Cancer type", "Cancer type, separate dataset", "EGFR mutation, exploratory"]
    a = Art(640, 400, "Checking the evidence did not measurably help",
            " ".join(f"{t}, {m['n']:.0f} patients: {m['estimate']:+.3f}, 95% interval {m['low']:.3f} to {m['high']:.3f}." for t, m in zip(names, main)))
    a.text(28, 44, "Did checking the evidence help? Not measurably.", 25, weight=700)
    left, right, lim = 40, 600, .15

    def at(v):
        return left + (v + lim) / (2 * lim) * (right - left)
    a.line(at(0), 74, at(0), 330, INK, 2, "2 6")
    for i, (t, m) in enumerate(zip(names, main)):
        y = 128 + i * 84
        a.box(20, y - 44, 600, 74, CARD)
        a.text(34, y - 18, f"{t} ({m['n']:.0f} patients)", 19, INK, 600)
        a.text(606, y - 18, f"{m['estimate']:+.3f}", 20, INK, 700, "end")
        a.line(at(0), y - 8, at(0), y + 26, INK, 2, "2 6")
        colour = WRONG if m["low"] > 0 else RING
        a.line(at(m["low"]), y + 9, at(m["high"]), y + 9, colour, 5)
        a.add(f'<circle cx="{at(m["estimate"]):.1f}" cy="{y + 9:.1f}" r="8.5" fill="{colour}" stroke="{CARD}" stroke-width="2.5"/>')
    a.text(left, 352, "← evidence better", 19, SOFT)
    a.text(at(0), 352, "no difference", 19, INK, 600, "middle")
    a.text(right, 352, "evidence worse →", 19, SOFT, anchor="end")
    a.text(28, 382, "Change in error score (AURC) from -0.15 to +0.15. Lines are 95% intervals.", 16, SOFT)
    return a.svg()


def reason() -> str:
    table = {r[0]: r[1] for r in rows("histology/selective.md") if len(r) > 1}
    bars = [("Confidence only", table["confidence"], SOFT), ("Confidence and evidence checks", table["joint"], RIGHT),
            ("Confidence and the hospital's usual diagnosis", table["control: confidence + usual diagnosis of the hospital"], RING)]
    a = Art(640, 354, "Knowing the hospital was worth more than reading the papers", " ".join(f"{t}: error score {v}." for t, v, _ in bars))
    a.text(28, 44, "Knowing the hospital beat reading the papers", 25, weight=700)
    for i, (t, v, colour) in enumerate(bars):
        y = 84 + i * 72
        a.text(28, y, t, 19, INK, 600)
        a.box(28, y + 12, 480, 22, CARD, r=6)
        a.box(28, y + 12, 480 * float(v) / .16, 22, colour, r=6)
        a.text(612, y + 31, v, 22, INK, 700, "end")
    a.text(28, 308, "Error score (AURC) in 410 patients. Shorter is better.", 17, SOFT)
    a.text(28, 334, "Worked out afterwards, without an interval: a clue, not proof.", 17, SOFT)
    return a.svg()


def patients() -> str:
    found = {}
    for r in rows("histology/fusion.md"):
        if r[0] == "attention fusion" and r[1].startswith("pattern="):
            found[frozenset(r[1][8:].split("+"))] = int(r[2])
    key = {"CT": "image", "Reading": "text", "RNA": "genomic", "Clinical": "clinical"}
    groups = [(set(p), c) for p, c in found.items() if "image" in p]
    groups = sorted(groups, key=lambda g: -len(g[0]) * 1000 - g[1]) + [({"clinical"}, sum(c for p, c in found.items() if "image" not in p))]
    total = sum(c for _, c in groups)
    said = " ".join(f"{' and '.join(t for t in key if key[t] in p)}: {c}." for p, c in groups[:-1])
    a = Art(640, 588, f"Only {groups[0][1]} of {total} patients have all four kinds of data", said + f" No CT: {groups[-1][1]}.")
    a.text(28, 44, f"Only {groups[0][1]} of {total} patients have everything", 25, weight=700)
    y = 72
    for p, c in groups:
        lines = -(-c // 24)
        h = max(62, 30 + lines * 13.4)
        a.box(20, y, 600, h, CARD)
        for i, (name, (icon, colour)) in enumerate(DATA.items()):
            if key[name] in p:
                a.box(32 + i * 44, y + 12, 38, 38, colour, r=9)
                a.icon(icon, 39 + i * 44, y + 19, BAND, 24)
            elif not (c == groups[-1][1] and name in ("Reading", "RNA")):
                a.add(f'<rect x="{33 + i * 44}" y="{y + 13}" width="36" height="36" rx="9" fill="none" stroke="{LINE}" stroke-width="2" stroke-dasharray="4 5"/>')
            else:
                a.text(51 + i * 44, y + 38, "?", 22, SOFT, 600, "middle")
        for i in range(c):
            a.add(f'<circle cx="{232 + (i % 24) * 13.4:.1f}" cy="{y + 22 + (i // 24) * 13.4:.1f}" r="4.7" fill="{INK}"/>')
        a.text(608, y + h / 2 + 8, str(c), 23, INK, 700, "end")
        y += h + 10
    x = 34
    for name, (icon, colour) in DATA.items():
        a.icon(icon, x, y + 14, colour, 28)
        a.text(x + 36, y + 35, name, 20, INK, 600)
        x += 150
    a.h = int(y + 60)
    return a.svg()


def ladder() -> str:
    found = {r[0]: [float(v) for v in r[1:4]] for r in rows("histology/ladder.md") if re.match(r"B\d", r[0]) and "minus" not in r[0]}
    steps = [("Clinical data, simple model", "B1 clinical, logistic regression"), ("Clinical data, boosted trees", "B2 clinical, boosted trees"), ("CT alone, fine-tuned network", "B3 CT, fine-tuned ResNet-18"),
             ("CT and clinical, small CNN", "B4 CT + clinical, 3D CNN"), ("CT and clinical, gated", "B5 CT + clinical, gated fusion"), ("All four kinds of data", "B6 all data types, registered fusion"),
             ("All four, and papers", "B7 B6 + retrieval votes")]
    a = Art(640, 486, "More kinds of data helped for cancer type. Papers did not.", " ".join(f"{t}: AUROC {found[k][0] + 1e-9:.2f} ({found[k][1]:.2f} to {found[k][2]:.2f})." for t, k in steps))
    a.text(28, 44, "For cancer type, more data helped. Papers did not.", 25, weight=700)

    def at(v):
        return 320 + (v - .4) / .6 * 230
    a.line(at(.5), 70, at(.5), 432, SOFT, 2, "2 6")
    a.line(at(1), 70, at(1), 432, LINE)
    for i, (t, k) in enumerate(steps):
        y, (v, low, high) = 92 + i * 50, found[k]
        colour = RIGHT if i > 4 else SOFT
        a.text(28, y + 7, t, 19, INK, 650 if i > 4 else 400)
        a.line(at(low), y, at(high), y, colour, 5)
        a.add(f'<circle cx="{at(v):.1f}" cy="{y}" r="8.5" fill="{colour}" stroke="{BAND}" stroke-width="2.5"/>')
        a.text(612, y + 8, f"{v + 1e-9:.2f}", 22, INK, 700, "end")
    a.text(at(.5), 460, "guessing", 17, SOFT, anchor="middle")
    a.text(at(1), 460, "perfect", 17, SOFT, anchor="middle")
    a.text(28, 460, "Accuracy (AUROC), exploratory", 17, SOFT)
    return a.svg()


def case(phone: bool = False) -> str:
    c = json.loads((ROOT / "web" / "data" / "cases" / "histology-315.json").read_text())
    a = Art(*((480, 560) if phone else (880, 310)), "Case 315, a real patient", f"The model says adenocarcinoma, {c['confidence']:.0%}. The papers lean slightly the other way. The system answers with caution. Was it right?")
    a.text(28, 42, "Case 315, a real patient", 24 if phone else 21, SOFT, 600)
    cards = [("scan", DATA["CT"][1], "The model", f"{c['confidence']:.0%} sure", ["“Adenocarcinoma.”"]), ("book", DATA["Reading"][1], "The papers", "Not so sure", ["They lean slightly", "the other way."]),
             ("shield", RING, "The answer", "With caution", ["Shown with its sources.", "Was it right?"])]
    for i, (icon, colour, who, big, small) in enumerate(cards):
        x, y = (24, 64 + i * 162) if phone else (24 + i * 282, 62)
        a.box(x, y, 432 if phone else 268, 148 if phone else 222, CARD, colour, 16)
        a.icon(icon, x + 20, y + 18, colour, 34)
        a.text(x + 66, y + 43, who, 22, colour, 650)
        a.text(x + 20, y + (94 if phone else 106), big, 37, INK, 750)
        if phone:
            a.text(x + 20, y + 128, " ".join(small), 20, SOFT)
        else:
            for k, s in enumerate(small):
                a.text(x + 20, y + 150 + 28 * k, s, 21, SOFT)
    return a.svg()


def button() -> str:
    a = Art(420, 64, "Would you trust the AI? Open Case 315", "Opens the live demo")
    a.add(f'<rect width="420" height="64" rx="18" fill="{RING}"/>')
    a.text(200, 41, "Would you trust the AI?", 25, BAND, 750, "middle")
    a.add(f'<path d="M370 32h20m-8 -8l8 8l-8 8" fill="none" stroke="{BAND}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>')
    return a.svg()


def strip(active: list[int]) -> str:
    a = Art(880, 112, "The patient's journey in seven stops", "This folder: " + ", ".join(STOPS[i - 1][0] for i in active))
    xs = [66 + i * 124.6 for i in range(7)]
    a.line(xs[0], 42, xs[-1], 42, LINE, 4)
    for i, (x, (name, icon)) in enumerate(zip(xs, STOPS), 1):
        on = i in active
        a.add(f'<circle cx="{x:.1f}" cy="42" r="{26 if on else 20}" fill="{RING if on else BAND}" stroke="{RING if on else LINE}" stroke-width="3"/>')
        size = 28 if on else 21
        a.icon(icon, x - size / 2, 42 - size / 2, BAND if on else SOFT, size)
        a.text(x, 96, name, 18, INK if on else SOFT, 700 if on else 400, "middle")
    return a.svg()


THEMES = {"light": dict(bg="#ffffff", line="#c9ced4", ink="#1f2328", soft="#57606a", key="#0b7285", right="#1c86a8", wrong="#c9501c", ring="#8a6a00", on="#ffffff"),
          "dark": dict(bg="#0d1117", line="#3d444d", ink="#e6edf3", soft="#a5adb7", key="#45bfe3", right="#45bfe3", wrong="#ff8143", ring="#ffd86b", on="#0d1117")}


def opening(theme: str) -> str:
    """The whole project in six steps: one patient, then all of them."""
    t = THEMES[theme]
    ink, soft = t["ink"], t["soft"]
    c = json.loads((ROOT / "web" / "data" / "cases" / "histology-315.json").read_text())
    assert c["action"] == "partial" and c["signals"]["literature_margin"] < 0 and len(c["modalities"]) == 4
    passages = next(int(r[2]) for r in rows("known_item.md") if r[0] == "3 sentences")
    alone, joint = counts("confidence"), counts("joint")
    a = Art(880, 690, "From one patient to the question of this study",
            f"1, a patient has lung cancer. 2, the system gathers a CT scan, a radiologist's reading, RNA and clinical data. 3, a model predicts the type, {c['confidence']:.0%} sure. "
            f"4, {passages:,} passages from PubMed are searched. 5, the system answers, answers with caution or stays silent. 6, in {sum(joint)} patients the evidence checks made almost no difference.")

    def image(x, y, w, h, path):
        kind, data = {"svg": "svg+xml"}.get(path.suffix[1:], path.suffix[1:]), path.read_bytes()
        if path.stem == "patient":  # visible on both backgrounds
            data = re.sub(rb"stop-color(=\"|:)#?[0-9a-fA-F]+", lambda m: b"stop-color" + m[1] + t["key"].encode(), data)
        a.add(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:image/{kind};base64,{base64.b64encode(data).decode()}"/>')

    def drawing(x, y, w, h, name):
        image(x, y, w, h, OUT / "drawings" / f"{name}.svg")

    heads = [("A patient has lung cancer", "Case 315, a real patient"), ("The data are gathered", "whatever is there: here, all four"), ("A model predicts", "which type of lung cancer?"),
             ("The papers are searched", f"{passages:,} passages from PubMed"), ("The system decides", "it is allowed to stay silent"), ("Did the evidence help?", f"{sum(joint)} patients, one in five declined")]
    for i, (head, sub) in enumerate(heads):
        x, y = 12 + 300 * (i % 3), 350 * (i // 3)
        a.text(x, y + 30, str(i + 1), 22, t["key"], 700)
        a.text(x + 22, y + 30, head, 18, ink, 700)
        a.text(x + 22, y + 53, sub, 15, soft)
    for y in (180, 520):
        for x in (276, 582):
            a.line(x, y, x + 14, y, soft)
            a.add(f'<path d="M{x + 13} {y - 6}l11 6l-11 6z" fill="{soft}"/>')
    a.line(12, 341, 868, 341, t["line"])

    drawing(30, 82, 225, 194, "lung-cancer")
    a.text(142, 304, "drawing: one lung with cancer, one healthy", 14, soft, anchor="middle")

    slice_ = ROOT / "web" / "data" / c["ct"]["tumour"]["path"]
    k = 210 / 350  # the slice is 350 pixels wide
    image(336, 70, 210, 132.6, slice_)
    xy = c["ct"]["tumour"]["lines"][str(c["ct"]["tumour"]["at"])][0]
    a.add(f'<circle cx="{336 + k * (min(xy[::2]) + max(xy[::2])) / 2:.1f}" cy="{70 + k * (min(xy[1::2]) + max(xy[1::2])) / 2:.1f}" r="10" fill="none" stroke="{RING}" stroke-width="2.5"/>')
    a.text(441, 221, "CT scan, nodule circled for you", 14, soft, anchor="middle")
    for x, name, word in ((366, "report", "Reading"), (441, "rna", "RNA"), (516, "patient", "Clinical")):
        drawing(x - 28, 235, 56, 62, name)
        a.text(x, 318, word, 15, ink, 600, "middle")

    drawing(652, 68, 176, 176, "network")
    a.text(740, 262, f"{c['confidence']:.0%} sure", 26, ink, 700, "middle")
    a.text(740, 288, "“Adenocarcinoma.”", 17, ink, anchor="middle")
    a.text(740, 314, "Can we trust it?", 15, soft, anchor="middle")

    drawing(66, 424, 112, 154, "paper")
    drawing(128, 490, 104, 86, "magnifier")
    a.text(142, 612, "For Case 315 they lean slightly", 15, ink, anchor="middle")
    a.text(142, 632, "the other way.", 15, ink, anchor="middle")
    a.text(142, 658, "They never change the prediction.", 14, soft, anchor="middle")

    for y, kind, word, why in ((450, 0, "Answer", "low risk of error"), (522, 1, "Answer with caution", "a warning sign: Case 315"), (594, 2, "Stay silent", "too likely to be wrong")):
        colour = t["ring"] if kind else t["right"]
        a.add(f'<circle cx="346" cy="{y}" r="15" fill="{"none" if kind else colour}" stroke="{colour}" stroke-width="3"/>')
        if kind == 1:
            a.add(f'<path d="M346 {y - 15}a15 15 0 0 0 0 30z" fill="{colour}"/>')
        a.text(376, y - 2, word, 18, ink, 700)
        a.text(376, y + 19, why, 15, soft)

    left, wide = 624, 232
    for y, name, n in ((446, "Its own confidence only", alone), (538, "With evidence checks", joint)):
        a.text(left, y - 9, name, 15, ink, 600)
        x = left
        for v, colour, word in zip(n, (t["right"], t["wrong"], "none"), ("right", "wrong", "declined")):
            w = wide * v / sum(n)
            a.add(f'<rect x="{x + 1:.1f}" y="{y}" width="{w - 2:.1f}" height="30" fill="{colour}" stroke="{t["ring"] if colour == "none" else colour}" stroke-width="2"/>')
            a.text(x + w / 2, y + 21, str(v), 16, ink if colour == "none" else t["on"], 700, "middle")
            at, anchor = {"right": (x + w / 2, "middle"), "wrong": (x + w - 5, "end"), "declined": (x + 3, "start")}[word]
            a.text(at, y + 49, word, 14, soft, anchor=anchor)
            x += w
    a.text(740, 630, "Almost no difference.", 18, t["wrong"], 700, "middle")
    a.text(740, 654, "So we asked why.", 15, soft, anchor="middle")
    return a.svg().replace(f'rx="18" fill="{BAND}"', f'fill="{t["bg"]}"', 1)


def draw() -> dict[str, str]:
    made = {f.__name__: f() for f in (hero, hero_phone, mistakes, result, reason, patients, ladder, case, button)}
    return {f"{k}.svg": v for k, v in {**made, "case_phone": case(True), **{f"opening-{m}": opening(m) for m in THEMES}, **{f"strip-{k}": strip(v) for k, v in STRIPS.items()}}.items()}


if __name__ == "__main__":
    for name, svg in draw().items():
        (OUT / name).write_text(svg)
        print(name, len(svg))
