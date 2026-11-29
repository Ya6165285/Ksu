// Презентация урока 1 в розово-чёрном стиле. node deck_u1.js <fontsDir> <outDir> [nums]
const { chromium } = require(require('child_process').execSync('npm root -g').toString().trim() + '/playwright');
const fs = require('fs'), path = require('path');
const F = process.argv[2], OUT = process.argv[3], ONLY = (process.argv[4] || '').split(',').filter(Boolean).map(Number);
const S = require('./deck_u1_data');
const IMG = path.resolve(__dirname, '../../launch/diamond/img'), img = f => `file://${IMG}/${f}`;
const W = 1920, H = 1080, N = S.length;
const ff = (fam, w, file, ur = '') => `@font-face{font-family:${fam};font-weight:${w};src:url(file://${F}/${file})${ur ? ';unicode-range:' + ur : ''}}`;
const LAT = 'U+0000-00FF,U+2000-206F,U+2190-21FF,U+2660-2667';
const fonts = [500, 600, 700].map(w => ff('Osw', w, `oswald/files/oswald-cyrillic-${w}-normal.woff2`) + ff('Osw', w, `oswald/files/oswald-latin-${w}-normal.woff2`, LAT)).join('')
  + [400, 500, 600, 700].map(w => ff('Mont', w, `montserrat/files/montserrat-cyrillic-${w}-normal.woff2`) + ff('Mont', w, `montserrat/files/montserrat-latin-${w}-normal.woff2`, LAT)).join('');
const css = fonts + `
:root{--pink:#F0479A;--pink2:#E0357F;--bg:#0B0B0D;--line:rgba(255,255,255,.08)}
*{box-sizing:border-box;margin:0;padding:0}
body{width:${W}px;height:${H}px;overflow:hidden;font-family:Mont,sans-serif;color:#ECECEC;-webkit-font-smoothing:antialiased;background:radial-gradient(circle at 100% 0%,rgba(240,71,154,.26),rgba(240,71,154,0) 40%),radial-gradient(circle at 0% 100%,rgba(240,71,154,.15),rgba(240,71,154,0) 36%),var(--bg);position:relative}
.grid{position:absolute;inset:-400px;transform:rotate(-9deg);background-image:linear-gradient(rgba(255,255,255,.035) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.035) 2px,transparent 2px),linear-gradient(rgba(255,255,255,.02) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.02) 1px,transparent 1px);background-size:300px 220px,300px 220px,75px 55px,75px 55px}
.spark{position:absolute;color:#fff;line-height:1}
.z{position:relative;z-index:2}
.wrap{position:absolute;left:120px;top:70px;right:120px;bottom:100px;z-index:2;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}.wrap>*{max-width:100%}.wrap>div{width:100%}
.tag{background:#0E0E11;display:inline-flex;align-items:center;gap:12px;border:1.5px solid rgba(255,255,255,.22);border-radius:999px;padding:14px 30px;font:600 21px Mont;letter-spacing:.22em;text-transform:uppercase;color:#fff}.tag b{color:var(--pink);font-size:20px}
.h{font:700 96px/1 Osw;text-transform:uppercase;margin-top:26px}.h .w{color:#fff}.h .p{color:var(--pink)}
.sub{font:400 32px/1.4 Mont;color:#E4E4E7;margin-top:26px}
b{color:#fff;font-weight:700}
.card{background:linear-gradient(160deg,#1C1C20,#141417);border:1px solid var(--line);border-radius:28px;padding:30px 38px}
.card.hl{border:1.5px solid var(--pink);background:linear-gradient(150deg,rgba(240,71,154,.28),#1a1016 55%,#141417)}
.card h4{font:700 44px/1.1 Osw;text-transform:uppercase;color:#fff;margin-bottom:8px}.card p{font:400 32px/1.4 Mont;color:#D7D7DC}
.ul{list-style:none}.ul li{font:500 38px/1.35 Mont;color:#F0F0F2;padding-left:36px;position:relative;margin:14px 0}.ul li:before{content:'';position:absolute;left:4px;top:20px;width:14px;height:14px;border-radius:50%;background:var(--pink)}
.nl{display:flex;gap:22px;align-items:center;margin:0 0 16px}.nl .n{flex:none;width:72px;height:66px;border-radius:14px;border:1.5px solid rgba(240,71,154,.55);background:rgba(240,71,154,.12);display:flex;align-items:center;justify-content:center;font:700 30px Osw;color:var(--pink)}.nl .t{font:500 38px/1.3 Mont;color:#fff}
.res{display:flex;align-items:center;gap:30px;border-radius:28px;padding:30px 40px;background:linear-gradient(100deg,#F25AA6,#E0357F)}
.res .lab{flex:none;background:rgba(255,255,255,.9);color:var(--pink2);font:700 34px Osw;letter-spacing:.04em;text-transform:uppercase;border-radius:12px;padding:10px 20px}.res .rt{font:600 36px/1.35 Mont;color:#fff}
.chat{display:inline-flex;align-items:center;gap:16px;border:1.5px solid rgba(240,71,154,.6);background:rgba(240,71,154,.1);border-radius:999px;padding:18px 36px;font:600 32px Mont;color:#fff}.chat:before{content:'💬';font-size:28px}
.tape{position:absolute;width:210px;height:56px;background:linear-gradient(90deg,#F0479A,#F678B4);z-index:5}
.foot{position:absolute;left:110px;right:110px;bottom:44px;display:flex;justify-content:space-between;font:600 15px Mont;letter-spacing:.24em;text-transform:uppercase;color:rgba(255,255,255,.32);z-index:3}.foot b{color:var(--pink)}
table.vs{width:100%;border-collapse:separate;border-spacing:0 12px;margin-top:30px}
table.vs td{font:500 36px/1.3 Mont;padding:22px 34px}
table.vs td.a{background:#151518;border:1px solid var(--line);border-radius:20px 0 0 20px;color:#9C9CA4;width:46%}
table.vs td.m{width:8%;text-align:center;color:var(--pink);font:700 36px Mont;background:#151518;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
table.vs td.b{background:linear-gradient(150deg,rgba(240,71,154,.24),#17121a 70%);border:1.5px solid rgba(240,71,154,.55);border-radius:0 20px 20px 0;color:#fff;font-weight:600}
table.vs th{font:600 17px Mont;letter-spacing:.22em;text-transform:uppercase;text-align:left;padding:0 30px;color:#8E8E96}table.vs th.b{color:var(--pink)}
`;
const sparks = [[1780, 70], [1840, 520], [70, 980], [900, 50], [1500, 1010], [40, 460]].map(([x, y], k) => `<div class="spark" style="left:${x}px;top:${y}px;font-size:${[32, 22, 18, 24, 20, 16][k]}px">✦</div>`).join('');
const tag = t => `<span class="tag"><b>✦</b>${t}</span>`;
const hh = (s, sz) => `<div class="h" style="${sz ? 'font-size:' + sz + 'px' : ''}"><span class="w">${s.w}</span>${s.p ? (s.L === 'big' || s.L === 'cover' ? '<br>' : ' ') + `<span class="p">${s.p}</span>` : ''}</div>`;
const framed = (style, f, pos, w, h, rot) => `<div style="position:absolute;${style};transform:rotate(${rot}deg);z-index:2"><div class="tape" style="right:-55px;top:-14px;transform:rotate(32deg)"></div><div class="tape" style="left:-60px;bottom:-12px;transform:rotate(32deg)"></div><div style="border-radius:30px;overflow:hidden;border:1px solid rgba(255,255,255,.1)"><img src="${img(f)}" style="display:block;width:${w}px;height:${h}px;object-fit:cover;object-position:${pos}"></div></div>`;
const foot = i => `<div class="foot"><span>HEY KSUSHA <b>♥</b> Урок 1 · Мышление на миллион</span><span>${String(i).padStart(2, '0')} / ${String(N).padStart(2, '0')}</span></div>`;
function slide(s, i) {
  let b = '';
  if (s.L === 'cover') {
    b = framed('right:170px;top:110px', s.ph, s.pos, 640, 800, 4) + `<div class="wrap" style="right:900px">${tag(s.tag)}${hh(s, 140)}<div class="sub" style="font-size:42px">${s.sub}</div></div>`;
  } else if (s.L === 'big') {
    b = `<div class="wrap">${tag(s.tag)}${hh(s, s.w.length + s.p.length > 55 ? 104 : 128)}<div class="sub" style="font-size:42px;max-width:1600px">${s.sub}</div>${s.chat ? `<div style="margin-top:44px"><span class="chat">${s.chat}</span></div>` : ''}</div>`;
  } else if (s.L === 'read') {
    b = `<div class="wrap">${tag(s.tag)}<div class="h" style="font-size:64px;margin-top:20px"><span class="p">${s.w}</span></div><div style="font:400 38px/1.5 Mont;color:#E8E8EC;margin-top:26px;max-width:1650px">${s.t}</div></div>`;
  } else if (s.L === 'vs') {
    const hd = s.heads ? `<tr><th>${s.heads[0]}</th><th></th><th class="b">${s.heads[1]}</th></tr>` : '';
    b = `<div class="wrap">${tag(s.tag)}${hh(s, 104)}<table class="vs">${hd}${s.rows.map(r => `<tr><td class="a">${r[0]}</td><td class="m">→</td><td class="b">${r[1]}</td></tr>`).join('')}</table></div>`;
  } else if (s.L === 'prac') {
    b = `<div class="wrap">${tag(s.tag)}${hh(s, 120)}
     ${s.big ? `<div style="font:700 84px/1.15 Osw;text-transform:uppercase;color:#fff;margin-top:60px">${s.big}</div>` : ''}
     ${s.steps ? `<div style="margin-top:44px">${s.steps.map((t, k) => `<div class="card nl" style="padding:16px 26px"><span class="n">${k + 1}</span><span class="t">${t}</span></div>`).join('')}</div>` : ''}
     ${s.sub ? `<div class="sub" style="font-size:40px;max-width:1600px;margin-top:40px">${s.sub}</div>` : ''}
     ${s.sub2 ? `<div class="sub" style="font-size:34px;color:var(--pink);font-weight:600">${s.sub2}</div>` : ''}
     ${s.chat ? `<div style="margin-top:34px"><span class="chat">${s.chat}</span></div>` : ''}</div>`;
  } else {
    const ph = s.ph ? framed('right:140px;top:150px', s.ph, s.pos, 560, 720, 4) : '';
    const right = s.ph ? 780 : 120;
    b = ph + `<div class="wrap" style="right:${right}px">${tag(s.tag)}${hh(s, s.hs || 112)}
     ${s.text ? `<div class="sub" style="font-size:38px">${s.text}</div>` : ''}
     ${s.items ? `<div style="display:grid;grid-template-columns:${s.items.length > 2 && !s.ph ? '1fr 1fr' : s.items.length === 2 && !s.ph && !s.text ? '1fr 1fr' : '1fr'};gap:18px;margin-top:36px">${s.items.map(it => `<div class="card"><h4>${it[0]}</h4><p>${it[1]}</p></div>`).join('')}</div>` : ''}
     ${s.list ? `<ul class="ul" style="margin-top:26px${s.list.length > 6 ? ';font-size:26px' : ''}">${s.list.map(t => `<li style="${s.list.length > 6 ? 'font-size:34px;margin:10px 0' : ''}">${t}</li>`).join('')}</ul>` : ''}
     ${s.nums ? `<div style="margin-top:40px">${s.nums.map((t, k) => `<div class="nl"><span class="n">${k + 1}</span><span class="t">${t}</span></div>`).join('')}</div>` : ''}
     ${s.res ? `<div class="res" style="margin-top:30px"><span class="lab">${s.res[0]}</span><span class="rt">${s.res[1]}</span></div>` : ''}
     ${s.chat2 ? `<div style="margin-top:26px"><span class="chat">${s.chat2}</span></div>` : ''}
     ${s.chat ? `<div style="margin-top:22px"><span class="chat">${s.chat}</span></div>` : ''}</div>`;
  }
  return `<!doctype html><html><head><meta charset=utf-8><style>${css}</style></head><body><div class="grid"></div>${sparks}${b}${foot(i)}</body></html>`;
}
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const br = await chromium.launch(); const pg = await br.newPage({ viewport: { width: W, height: H } });
  for (const [k, s] of S.entries()) {
    const i = k + 1; if (ONLY.length && !ONLY.includes(i)) continue;
    const t = path.join(OUT, '_s.html'); fs.writeFileSync(t, slide(s, i));
    await pg.goto('file://' + t); await pg.evaluate(() => document.fonts.ready); await pg.waitForTimeout(150);
    const over = await pg.evaluate(() => { const w = document.querySelector('.wrap'); return w ? w.scrollHeight - w.clientHeight : 0; });
    if (over > 2) console.log('overflow', i, over);
    await pg.screenshot({ path: path.join(OUT, `Слайд_${String(i).padStart(2, '0')}.jpg`), type: 'jpeg', quality: 92 });
    fs.unlinkSync(t);
  }
  await br.close();
})();
