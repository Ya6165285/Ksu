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
.pr{position:absolute;left:52px;right:52px;display:flex;flex-direction:column;gap:22px}
.ttl{color:#fff;text-align:center;font-weight:400;font-size:60px;line-height:1.15;margin-bottom:26px;text-shadow:0 2px 18px rgba(0,0,0,.5)}
.ttl b{font-weight:600}
.nt{position:relative;background:rgba(40,40,44,.74);backdrop-filter:blur(16px);border-radius:36px;padding:30px 120px 32px 196px;color:#fff;min-height:150px}
.nt .av{position:absolute;left:44px;top:50%;transform:translateY(-50%);width:110px;height:110px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:54px;font-weight:400;color:#fff}
.nt .av i{position:absolute;right:-10px;bottom:-6px;width:44px;height:44px;border-radius:11px;background:#34C759;display:flex;align-items:center;justify-content:center}
.nt .t{font-weight:500;font-size:38px;margin-bottom:6px}
.nt .m{font-weight:300;font-size:38px;line-height:1.25;color:#f2f2f2}
.nt .tm{position:absolute;right:32px;top:30px;font-size:24px;color:#b5b5b5}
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
    else bg = `<div class="bg" style="background-image:url(${src});background-position:${s.pos || 'center 30%'};${s.size ? 'background-size:' + s.size : ''}"></div>`;
    const shade = s.halves ? '' : `<div class="shade" style="background:${s.shade || 'linear-gradient(180deg,rgba(0,0,0,0) 38%,rgba(10,5,8,.62) 100%)'}"></div>`;
    if (s.halves) bg = s.halves.map((h, k) => `<div style="position:absolute;left:0;right:0;top:${k*675}px;height:675px;overflow:hidden"><div class="bg" style="background-image:url(${img(h.photo)});background-position:${h.pos || 'center 35%'}"></div><div class="shade" style="background:rgba(0,0,0,.22)"></div><div class="hl" style="top:${h.ty ?? 52}%">${h.text}</div></div>`).join('') + '<div style="position:absolute;left:0;right:0;top:674px;height:3px;background:#fff"></div>';
    let fg = '';
    if (s.text) fg = `<div class="ch ${s.cls || ''}" style="top:${s.top ?? 'auto'};bottom:${s.bottom ?? 'auto'}">${s.text}</div>`;
    if (s.pair) {
      const y = s.y ?? 720;
      const badge = `<svg viewBox="0 0 24 24" width="22" height="22"><path fill="#fff" d="M12 4C7 4 3 7.2 3 11.2c0 2.2 1.2 4.1 3.1 5.4L5.5 20l3.6-2.1c.9.2 1.9.3 2.9.3 5 0 9-3.2 9-7S17 4 12 4z"/></svg>`;
      const n = (c, l, t, m) => `<div class="nt"><div class="av ${c}">${l}<i>${badge}</i></div><div class="tm">сейчас</div><div class="t">${t}</div><div class="m">«${m}»</div></div>`;
      fg = (s.title ? `<div class="ttl" style="position:absolute;left:60px;right:60px;top:${s.ty ?? 90}px">${s.title}</div>` : '') + `<div class="pr" style="top:${y}px">${n('u', 'У', 'Тот, для кого ты удобная:', s.pair[0])}${n('l', 'Л', 'Тот, кто любит тебя:', s.pair[1])}</div>`;
    }
    await pg.setContent(`<!doctype html><html><head><meta charset=utf-8><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600&display=swap"><style>${css}</style></head><body>${bg}${shade}${fg}${spec.mark ? `<div class="mark">${spec.mark}</div>` : ''}</body></html>`, { waitUntil: 'networkidle' });
    await pg.evaluate(() => document.fonts.ready);
    await pg.screenshot({ path: path.join(OUT, `${String(i + 1).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 93 });
  }
  await b.close();
})();
