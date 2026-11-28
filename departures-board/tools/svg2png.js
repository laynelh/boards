// Rasterise SVGs to PNG at 2x: node tools/svg2png.js out/front_mockup.svg out/layers.svg
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => {
  const b = await chromium.launch();
  for (const f of process.argv.slice(2)) {
    const svg = fs.readFileSync(f, 'utf8');
    const w = parseFloat(/width="([\d.]+)"/.exec(svg)[1]), h = parseFloat(/height="([\d.]+)"/.exec(svg)[1]);
    const p = await b.newPage({ viewport: { width: Math.ceil(w), height: Math.ceil(h) }, deviceScaleFactor: 2 });
    await p.setContent(`<html><body style="margin:0">${svg}</body></html>`);
    await p.screenshot({ path: f.replace(/\.svg$/, '.png').replace('front_mockup', 'front') });
    await p.close();
  }
  await b.close();
})();
