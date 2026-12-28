"""Draw web/diagrams.json as images for the README and docs: `python scripts/draw_diagrams.py`. The app draws the same file itself."""
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "images"
WIDTH, PAD, GAP, STEP = 820, 18, 12, 30
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Noto Sans',Helvetica,Arial,sans-serif"
# tone: (light fill, light accent, dark fill, dark accent)
TONES = {"plain": ("#ffffff", "#4a606b", "#16242c", "#a3b6bf"), "blue": ("#e6effb", "#1d5fae", "#15304a", "#7db8f5"), "purple": ("#f1eafa", "#7440ad", "#2f2445", "#c5a3f2"),
         "green": ("#e2f4ea", "#1b6b3f", "#143524", "#86d9a6"), "amber": ("#fbf0db", "#7d4e00", "#3a2c0c", "#f2c566"), "red": ("#fbe5e2", "#a02b22", "#43201c", "#ff9f94"),
         "pink": ("#fbe6f0", "#a3286b", "#431c31", "#f59ac6"), "olive": ("#eef2d5", "#566300", "#2b3010", "#c9d66b"),
         "strong": ("#d8ebf3", "#00648a", "#143a4a", "#62c4e4")}
INK = {"light": ("#f7fafb", "#c6d3d9", "#10242e", "#4a606b"), "dark": ("#0f1c23", "#2d414c", "#e8f0f3", "#a3b6bf")}  # panel, line, text, soft
STATUS = {"done": ("green", "Done"), "part": ("amber", "Partly done"), "next": ("plain", "Next")}


def wrap(text: str, width: float, size: float, bold: bool = False) -> list[str]:
    """Line breaks from estimated letter widths, on the wide side so no system font overflows."""
    per, lines = size * (0.60 if bold else 0.55), [""]
    for w in text.split():
        if lines[-1] and (len(lines[-1]) + 1 + len(w)) * per > width:
            lines.append(w)
        else:
            lines[-1] = f"{lines[-1]} {w}".strip()
    return lines


class Picture:
    def __init__(self, data: dict, mode: str):
        self.data, self.mode, self.y, self.out = data, mode, PAD, []
        self.panel, self.line, self.ink, self.soft = INK[mode]

    def tone(self, name: str) -> tuple[str, str]:
        t = TONES[name]
        return t[:2] if self.mode == "light" else t[2:]

    def text(self, x, y, s, size=14, colour=None, weight=400, anchor="start"):
        self.out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{colour or self.ink}" text-anchor="{anchor}">{escape(s)}</text>')

    def box(self, x, y, w, h, fill, stroke, r=10):
        self.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

    def icon(self, name, x, y, colour, size=22):
        self.out.append(f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" d="{self.data["icons"][name]}" fill="none" stroke="{colour}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')

    def arrow(self, x, y, right=False):
        d = f"M{x - 5:.1f} {y:.1f}h9m-4 -4l4 4l-4 4" if right else f"M{x:.1f} {y - 8:.1f}v15m-5 -5l5 5l5 -5"
        self.out.append(f'<path d="{d}" fill="none" stroke="{self.soft}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')

    def row(self, r: dict):
        cards, cols = r["cards"], r.get("cols", len(r["cards"]))
        gap = 22 if r.get("flow") else GAP
        w = (WIDTH - 2 * PAD - gap * (cols - 1)) / cols
        if "label" in r:
            self.text(PAD, self.y + 13, r["label"], 14, self.soft, 600)
            self.y += 24
        for at in range(0, len(cards), cols):
            group = cards[at:at + cols]
            center = cols == 1
            size = [(wrap(c["t"], w - 28, 16, True), wrap(c["d"], w - 28, 14)) for c in group]
            head = 32 if any("n" in c or "icon" in c for c in group) else 0
            h = max(len(t) * 21 + len(d) * 19 for t, d in size) + head + 24
            for i, (c, (t, d)) in enumerate(zip(group, size)):
                x, y = PAD + i * (w + gap), self.y
                fill, accent = self.tone(c.get("tone", "plain"))
                self.box(x, y, w, h, fill, self.line if c.get("tone", "plain") == "plain" else fill)
                tx, anchor = (x + w / 2, "middle") if center else (x + 14, "start")
                if "n" in c:
                    nx = x + w / 2 - (14 if "icon" in c else 0) if center else x + 14 + 13
                    self.box(nx - 13, y + 11, 26, 22, self.panel if c.get("tone") else self.tone("strong")[0], "none", 11)
                    self.text(nx, y + 26.5, c["n"], 13, accent, 700, "middle")
                if "icon" in c:
                    ix = (x + w / 2 + (8 if "n" in c else -11)) if center else (x + w - 36 if "n" in c else x + 13)
                    self.icon(c["icon"], ix, y + 11, accent)
                yy = y + 12 + head + 14
                for s in t:
                    self.text(tx, yy, s, 16, None, 700, anchor)
                    yy += 21
                for s in d:
                    self.text(tx, yy, s, 14, self.soft, 400, anchor)
                    yy += 19
                if r.get("flow") and i:
                    self.arrow(x - gap / 2, y + h / 2, right=True)
            self.y += h + (GAP if at + cols < len(cards) else 0)

    def svg(self, g: dict) -> str:
        for i, r in enumerate(g.get("rows", [])):
            if i:
                self.arrow(WIDTH / 2, self.y + STEP / 2)
                self.y += STEP
            self.row(r)
        for i, e in enumerate(g.get("list", [])):
            lines, (tone, word) = wrap(e["d"], WIDTH - 2 * PAD - 230, 14), STATUS[e["status"]]
            if i:
                self.out.append(f'<path d="M{PAD} {self.y + 4:.1f}H{WIDTH - PAD}" stroke="{self.line}"/>')
                self.y += 10
            fill, accent = self.tone(tone)
            self.text(PAD, self.y + 21, e["when"], 15, None, 700)
            self.box(WIDTH - PAD - 96, self.y + 5, 96, 24, fill, self.line if tone == "plain" else fill, 12)
            self.text(WIDTH - PAD - 48, self.y + 21.5, word, 13, accent, 700, "middle")
            self.text(PAD + 100, self.y + 21, e["t"], 16, None, 700)
            for k, s in enumerate(lines):
                self.text(PAD + 100, self.y + 41 + 19 * k, s, 14, self.soft)
            self.y += 34 + 19 * len(lines)
        h = self.y + PAD
        said = [f"{c['t']}: {c['d']}" for r in g.get("rows", []) for c in r["cards"]] + [f"{e['when']}, {e['t']}: {STATUS[e['status']][1]}" for e in g.get("list", [])]
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {h:.0f}" width="{WIDTH}" height="{h:.0f}" role="img" font-family="{FONT}"><title>{escape(g["title"])}</title>'
                f'<desc>{escape(" | ".join(said))}</desc><rect x=".5" y=".5" width="{WIDTH - 1}" height="{h - 1:.0f}" rx="14" fill="{self.panel}" stroke="{self.line}"/>' + "".join(self.out) + "</svg>\n")


def draw() -> dict[str, str]:
    data = json.loads((ROOT / "web" / "diagrams.json").read_text())
    return {f"{g['id']}-{mode}.svg": Picture(data, mode).svg(g) for g in data["diagrams"] for mode in INK}


if __name__ == "__main__":
    for name, svg in draw().items():
        (OUT / name).write_text(svg)
        print(name, len(svg))
