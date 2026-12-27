// node svg_mask.js in.svg out.png W H : render a kicad-cli board-area SVG cropped to the
// board outline (W x H mm, the SVG adds a margin around it) at 8 px/mm.
const {chromium} = require('playwright');
(async () => {
  const [inp, out, W, H] = process.argv.slice(2); const w = +W, h = +H, s = 8;
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: Math.round(w * s), height: Math.round(h * s)}});
  await p.goto('file://' + inp);
  await p.evaluate(([w, h, s]) => {
    const g = document.querySelector('svg'); const vb = g.viewBox.baseVal;
    const ox = (vb.width - w) / 2, oy = (vb.height - h) / 2;
    g.setAttribute('viewBox', `${ox} ${oy} ${w} ${h}`);
    g.setAttribute('width', w * s); g.setAttribute('height', h * s);
    g.style.background = '#fff';
  }, [w, h, s]);
  await (await p.$('svg')).screenshot({path: out});
  await b.close();
})();
