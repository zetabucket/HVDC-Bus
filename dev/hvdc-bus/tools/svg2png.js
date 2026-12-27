// node svg2png.js in.svg out.png : white background, 1600 px wide (uses playwright)
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1600, height: 1100}});
  await p.goto('file://' + process.argv[2]);
  await p.evaluate(() => { const s = document.querySelector('svg'); s.style.background = '#fff';
    s.setAttribute('width', '1600'); s.removeAttribute('height'); });
  await (await p.$('svg')).screenshot({path: process.argv[3]});
  await b.close();
})();
