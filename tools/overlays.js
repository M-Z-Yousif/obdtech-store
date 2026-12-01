// Renders transparent 1080x1920 PNG overlays from a JSON spec: node overlays.js spec.json outdir
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const [, , specFile, outDir] = process.argv;
const spec = JSON.parse(fs.readFileSync(specFile, 'utf8'));
const F64 = n => 'data:font/woff2;base64,' + fs.readFileSync(path.join(__dirname,'fonts',n)).toString('base64');
const css = `
@font-face{font-family:C;font-weight:700;src:url(${F64('cairo-arabic-700-normal.woff2')});unicode-range:U+0600-06FF,U+200C-200F,U+FE70-FEFF}
@font-face{font-family:C;font-weight:700;src:url(${F64('cairo-latin-700-normal.woff2')});unicode-range:U+0000-00FF,U+2000-206F}
@font-face{font-family:C;font-weight:900;src:url(${F64('cairo-arabic-900-normal.woff2')});unicode-range:U+0600-06FF,U+200C-200F,U+FE70-FEFF}
@font-face{font-family:C;font-weight:900;src:url(${F64('cairo-latin-900-normal.woff2')});unicode-range:U+0000-00FF,U+2000-206F}
html,body{margin:0;width:1080px;height:1920px;background:transparent;font-family:C,'Noto Sans Arabic',sans-serif;direction:rtl;color:#fff}
.top{position:absolute;top:150px;left:60px;right:60px;text-align:center}
.bot{position:absolute;bottom:330px;left:60px;right:60px;text-align:center}
.mid{position:absolute;top:50%;left:60px;right:60px;transform:translateY(-50%);text-align:center}
.h{font-weight:900;font-size:84px;line-height:1.25;text-shadow:0 4px 18px rgba(0,0,0,.75)}
.s{font-weight:700;font-size:52px;line-height:1.35;text-shadow:0 3px 12px rgba(0,0,0,.8)}
.pill{display:inline-block;background:#d71920;border-radius:22px;padding:10px 36px;font-weight:900;font-size:56px;margin-bottom:24px}
.cap{display:inline-block;background:rgba(0,0,0,.72);border-radius:26px;padding:18px 40px;font-weight:700;font-size:54px;line-height:1.4}
.y{color:#ffd400}
.card{background:rgba(10,10,14,.86);border-radius:40px;padding:56px 50px;text-align:right}
.card .t{font-weight:900;font-size:70px;margin-bottom:28px;text-align:center}
.li{font-weight:700;font-size:54px;line-height:1.3;margin:22px 0;display:flex;gap:22px;align-items:flex-start}
.li b{color:#2ecc71;font-size:58px}
.price{font-weight:900;font-size:120px;color:#ffd400;line-height:1.1}
.wa{display:inline-block;background:#25d366;color:#fff;border-radius:30px;padding:18px 44px;font-weight:900;font-size:62px;margin-top:30px}
.brand{position:absolute;top:60px;right:60px;background:#d71920;border-radius:16px;padding:6px 26px;font-weight:900;font-size:40px;direction:ltr}
`;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (const [name, html] of Object.entries(spec)) {
    await p.setContent(`<html><head><meta charset=utf-8><style>${css}</style></head><body><div class=brand>OBDTech</div>${html}</body></html>`);
    await p.evaluate(() => document.fonts.ready);
    await p.waitForTimeout(150);
    await p.screenshot({ path: path.join(outDir, name + '.png'), omitBackground: true });
  }
  await b.close();
})();
