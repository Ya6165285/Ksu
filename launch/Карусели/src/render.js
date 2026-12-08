// Карусели 1080x1350. node render.js spec.json outDir
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const spec = JSON.parse(fs.readFileSync(process.argv[2])); const OUT = process.argv[3];
const D = path.dirname(path.resolve(process.argv[2]));
const img = f => 'data:image/jpeg;base64,' + fs.readFileSync(path.join(D, 'crop', f + '.jpg')).toString('base64');
const css = `*{box-sizing:border-box;margin:0}
body{width:1080px;height:1350px;overflow:hidden;position:relative;font-family:Montserrat,sans-serif;background:#111}
.bg{position:absolute;inset:0;background-size:cover}
.blur{position:absolute;inset:-40px;background-size:cover;background-position:center;filter:blur(36px) brightness(.75)}
.fit{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);width:100%}
.shade{position:absolute;inset:0}
.ch{position:absolute;left:80px;right:80px;text-align:center;color:#fff;font-weight:300;font-size:50px;line-height:1.22;letter-spacing:.2px;text-shadow:0 2px 18px rgba(0,0,0,.55),0 0 2px rgba(0,0,0,.35)}
.ch b{font-weight:500}
.big{font-size:62px;font-weight:400}
.body{font-size:40px;line-height:1.35;text-align:left;font-weight:300}
.body p{margin:0 0 26px}
.cta{display:inline-block;margin-top:34px;padding:22px 46px;border-radius:999px;background:rgba(255,255,255,.92);color:#3B2230;font-weight:600;font-size:38px;letter-spacing:3px;text-shadow:none}
.nt{position:absolute;left:56px;right:56px;background:rgba(48,48,52,.78);backdrop-filter:blur(14px);border-radius:34px;padding:26px 30px 28px 132px;color:#fff;min-height:128px}
.nt .av{position:absolute;left:26px;top:28px;width:78px;height:78px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:36px;font-weight:500;color:#fff}
.nt .av:after{content:'';position:absolute;right:-4px;bottom:-4px;width:28px;height:28px;border-radius:50%;background:#34C759;border:3px solid rgba(48,48,52,1)}
.nt .t{font-weight:600;font-size:30px;margin-bottom:6px}
.nt .m{font-weight:400;font-size:30px;line-height:1.3;color:#eee}
.nt .tm{position:absolute;right:28px;top:20px;font-size:20px;color:#aaa}
.u{background:#8e8e93}.l{background:#C9A27E}
.hl{position:absolute;left:60px;right:60px;transform:translateY(-50%);text-align:center;color:#fff;font-weight:300;font-size:50px;line-height:1.12;text-shadow:0 1px 14px rgba(0,0,0,.45)}
.mark{position:absolute;left:0;right:0;bottom:40px;text-align:center;color:rgba(255,255,255,.8);font-size:22px;letter-spacing:5px;font-weight:500;text-shadow:0 1px 8px rgba(0,0,0,.5)}`;
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1080, height: 1350 } });
  for (const [i, s] of spec.slides.entries()) {
    const src = s.photo ? img(s.photo) : '';
    let bg;
    if (s.fit) bg = `<div class="blur" style="background-image:url(${src})"></div><img class="fit" src="${src}" style="${s.ftop!=null?`top:${s.ftop}px;transform:none`:''}">`;
    else bg = `<div class="bg" style="background-image:url(${src});background-position:${s.pos || 'center 30%'}"></div>`;
    const shade = s.halves ? '' : `<div class="shade" style="background:${s.shade || 'linear-gradient(180deg,rgba(0,0,0,0) 38%,rgba(10,5,8,.62) 100%)'}"></div>`;
    if (s.halves) bg = s.halves.map((h, k) => `<div style="position:absolute;left:0;right:0;top:${k*675}px;height:675px;overflow:hidden"><div class="bg" style="background-image:url(${img(h.photo)});background-position:${h.pos || 'center 35%'}"></div><div class="shade" style="background:rgba(0,0,0,.22)"></div><div class="hl" style="top:${h.ty ?? 52}%">${h.text}</div></div>`).join('') + '<div style="position:absolute;left:0;right:0;top:674px;height:3px;background:#fff"></div>';
    let fg = '';
    if (s.text) fg = `<div class="ch ${s.cls || ''}" style="top:${s.top ?? 'auto'};bottom:${s.bottom ?? 'auto'}">${s.text}</div>`;
    if (s.pair) {
      const y = s.y ?? 760;
      fg = `<div class="nt" style="top:${y}px"><div class="av u">У</div><div class="tm">сейчас</div><div class="t">Тот, для кого ты удобная:</div><div class="m">«${s.pair[0]}»</div></div>
            <div class="nt" style="top:${y + 190}px"><div class="av l">Л</div><div class="tm">сейчас</div><div class="t">Тот, кто любит тебя:</div><div class="m">«${s.pair[1]}»</div></div>`;
    }
    await pg.setContent(`<!doctype html><html><head><meta charset=utf-8><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600&display=swap"><style>${css}</style></head><body>${bg}${shade}${fg}${spec.mark ? `<div class="mark">${spec.mark}</div>` : ''}</body></html>`, { waitUntil: 'networkidle' });
    await pg.evaluate(() => document.fonts.ready);
    await pg.screenshot({ path: path.join(OUT, `${String(i + 1).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 93 });
  }
  await b.close();
})();
