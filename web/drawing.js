// Draws a schematic chest slice for made-up patients. It is an illustration: no real scan is used.
function random(seed) { return () => ((seed = Math.imul(seed ^ (seed >>> 15), 2246822519) + 0x9e3779b9 | 0) >>> 0) / 4294967296; }

export function drawSlice(canvas, { seed, nodule: d }, t) {
  const W = canvas.width = 480, H = canvas.height = 360, g = canvas.getContext("2d");
  const oval = (x, y, rx, ry, fill, rot = 0) => { g.beginPath(); g.ellipse(x * W, y * H, rx * W, ry * H, rot, 0, 7); g.fillStyle = fill; g.fill(); };
  const grey = v => `rgb(${v},${v},${v})`;
  g.fillStyle = "#000"; g.fillRect(0, 0, W, H);
  const size = Math.sin(Math.PI * (.2 + .68 * t)) ** .55;                       // lungs: narrow at the top, wide in the middle
  oval(.5, .5, .455, .43, grey(118)); oval(.5, .5, .435, .405, grey(178));
  const r = random(seed * 7919), lungs = [[.3, 1], [.7, -1]].map(([x, side]) => ({ x, side, rx: .162 * size, ry: .315 * size }));
  for (const l of lungs) for (let i = 0; i < 7; i++) {                           // ribs
    const a = Math.PI * (.62 + i * .125 + .04 * Math.sin(t * 40 + i));
    oval(l.x - l.side * -Math.cos(a) * (l.rx + .022), .5 + Math.sin(a * 2 + t * 3) * .02 + (i - 3) * .088 * size, .008, .026, grey(236), l.side * (i - 3) * .16);
  }
  for (const l of lungs) {
    oval(l.x, .5, l.rx, l.ry, grey(26), l.side * .1);
    g.save(); g.beginPath(); g.ellipse(l.x * W, .5 * H, l.rx * W, l.ry * H, l.side * .1, 0, 7); g.clip();
    for (let i = 0; i < 46; i++) {                                               // vessels: spokes from the hilum that drift between slices
      const a = r() * 6.283, reach = .15 + r() * .85, wob = Math.sin(t * 14 + i) * .03, hx = l.x + l.side * l.rx * .75;
      const x = hx + (Math.cos(a) * l.rx * 1.5 + wob) * reach, y = .5 + (Math.sin(a) * l.ry + wob) * reach;
      oval(x, y, .0095 * (1.15 - reach), .011 * (1.15 - reach), grey(150));
      g.strokeStyle = `rgba(150,150,150,${.42 * (1 - reach)})`; g.lineWidth = 2.6 * (1.1 - reach); g.beginPath(); g.moveTo(hx * W, .5 * H); g.lineTo(x * W, y * H); g.stroke();
    }
    g.restore();
  }
  const heart = Math.max(0, Math.sin(Math.PI * (t - .32) / .62));
  oval(.5, .46, .062, .22, grey(178));
  if (heart > 0) oval(.545, .43, .06 + .105 * heart, .08 + .13 * heart, grey(190), -.5);
  oval(.565, .6, .03, .04, grey(196)); if (t < .5) { oval(.5, .47, .022, .03, grey(10)); } else { oval(.455, .5, .012, .016, grey(10)); oval(.545, .5, .012, .016, grey(10)); }
  oval(.5, .735, .055, .062, grey(232)); oval(.5, .735, .036, .042, grey(205)); oval(.5, .825, .02, .024, grey(150)); oval(.5, .872, .012, .042, grey(232));
  oval(.5, .115, .042, .014, grey(226));
  const k = 1 - ((t - d.level) / .14) ** 2;                                      // the tumour appears only near its own level
  if (k > 0) {
    const R = d.r * W * Math.sqrt(k), q = random(seed * 31), n = 44;
    g.beginPath();
    for (let i = 0; i <= n; i++) {
      const a = i / n * 6.283, m = d.edge === "spiky" ? .86 + .1 * Math.sin(a * 3 + seed) + (q() > .68 ? q() * .42 : 0) : d.edge === "lobed" ? 1 + .13 * Math.sin(a * 5) : 1;
      g[i ? "lineTo" : "moveTo"](d.x * W + Math.cos(a) * R * m, d.y * H + Math.sin(a) * R * m);
    }
    g.fillStyle = grey(182); g.fill();
  }
  const px = g.getImageData(0, 0, W, H), z = random(seed + Math.round(t * 997));   // scanner-like grain
  for (let i = 0; i < px.data.length; i += 4) if (px.data[i]) { const v = px.data[i] + (z() - .5) * 26; px.data[i] = px.data[i + 1] = px.data[i + 2] = v; }
  g.putImageData(px, 0, 0);
}
