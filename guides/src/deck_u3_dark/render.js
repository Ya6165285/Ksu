// Неделя 3 «Разреши себе больше» — тёмно-розовый стиль эфира (как «Давай найдём тебе любовь»)
// Берёт контент слайдов из ../deck_u3/project/slides, перекрашивает и добавляет фото-слайды.
// Запуск: NODE_PATH=$(npm root -g) node render.js <fontsDir(@fontsource)>
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');
const D = __dirname;
const SRC = path.resolve(D, '../deck_u3/project');
const IMG = `${D}/img`;
const F = process.argv[2];
const deck = JSON.parse(fs.readFileSync(`${SRC}/deck.json`, 'utf8'));

const css = `
@font-face{font-family:Osw;font-weight:700;src:url(file://${F}/oswald/files/oswald-cyrillic-700-normal.woff2)}
@font-face{font-family:Osw;font-weight:700;src:url(file://${F}/oswald/files/oswald-latin-700-normal.woff2);unicode-range:U+0000-00FF,U+2000-206F,U+2190-21FF}
@font-face{font-family:Osw;font-weight:500;src:url(file://${F}/oswald/files/oswald-cyrillic-500-normal.woff2)}
${[400, 500, 600, 700].map(w => `@font-face{font-family:Mont;font-weight:${w};src:url(file://${F}/montserrat/files/montserrat-cyrillic-${w}-normal.woff2)}@font-face{font-family:Mont;font-weight:${w};src:url(file://${F}/montserrat/files/montserrat-latin-${w}-normal.woff2);unicode-range:U+0000-00FF,U+2000-206F,U+2190-21FF}`).join('')}
:root{--pink:#F0479A;--pink2:#E0357F;--bg:#0B0B0D;--line:rgba(255,255,255,.08);--mut:#A3A3AB}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg)}
body{font-family:Mont,sans-serif;color:#ECECEC;-webkit-font-smoothing:antialiased}
section{width:1920px;height:1080px;position:relative;overflow:hidden;display:flex;flex-direction:column;padding:96px 120px 120px;
 background:radial-gradient(circle at 100% 0%,rgba(240,71,154,.26),rgba(240,71,154,0) 36%),radial-gradient(circle at 0% 100%,rgba(240,71,154,.14),rgba(240,71,154,0) 34%),var(--bg)}
section>*{position:relative;z-index:2}
.grid{position:absolute!important;inset:-300px;transform:rotate(-9deg);z-index:0!important;
 background-image:linear-gradient(rgba(255,255,255,.035) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.035) 2px,transparent 2px),linear-gradient(rgba(255,255,255,.02) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.02) 1px,transparent 1px);
 background-size:260px 190px,260px 190px,65px 47px,65px 47px}
.spark{position:absolute!important;color:#fff;line-height:1;z-index:1!important}
.foot{position:absolute!important;left:120px;right:120px;bottom:44px;display:flex;justify-content:space-between;font:600 15px Mont;letter-spacing:.24em;text-transform:uppercase;color:rgba(255,255,255,.32)}
.foot b{color:var(--pink);font-weight:600}
.wing{display:none}
.eyebrow{align-self:flex-start;background:#0E0E11;display:inline-flex;align-items:center;gap:12px;border:1.5px solid rgba(255,255,255,.22);border-radius:999px;padding:11px 26px;font:600 17px Mont;letter-spacing:.2em;text-transform:uppercase;color:#fff;margin:0 0 26px}
.eyebrow:before{content:'✦';color:var(--pink);font-size:19px;letter-spacing:0}
h1,h2{font-family:Osw;font-weight:700;text-transform:uppercase;color:#fff;margin:0;letter-spacing:-.005em}
h1{font-size:132px!important;line-height:1}
h2{font-size:76px;line-height:1.04;margin:0 0 40px}
h1 .p,h2 .p,.quote .p,.big .p{color:var(--pink)}
h3{font:700 30px/1.12 Osw;text-transform:uppercase;color:#fff;margin:0 0 12px;letter-spacing:.01em}
.lead{font:400 32px/1.42 Mont;color:#E4E4E7;margin:0}
.lead b{color:#fff}
.txt{font:400 26px/1.45 Mont;color:#D7D7DC;margin:0}
.txt b{color:var(--pink);font-weight:600}
.small{font:400 22px/1.4 Mont;color:var(--mut);margin:0}
.note{font:500 26px/1.45 Mont;color:#E4E4E7;margin:0}
.note b{color:var(--pink);font-weight:700}
.list{font:400 28px/1.45 Mont;color:#E2E2E6;margin:0;padding:0;list-style:none}
.list li{padding-left:34px;position:relative;margin-bottom:12px}
.list li:before{content:'';position:absolute;left:4px;top:16px;width:11px;height:11px;border-radius:50%;background:var(--pink)}
.cards{display:grid;gap:26px}.c2{grid-template-columns:1fr 1fr}.c3{grid-template-columns:1fr 1fr 1fr}
.card{background:linear-gradient(160deg,#1C1C20,#141417);border:1px solid var(--line);border-radius:26px;padding:34px 36px;box-shadow:none}
.card .txt{font-size:25px}
.card .list{font-size:25px}
.num{display:inline-flex;align-items:center;justify-content:center;min-width:60px;height:52px;padding:0 12px;border-radius:13px;border:1.5px solid rgba(240,71,154,.55);background:rgba(240,71,154,.12);font:700 28px Osw;color:var(--pink);margin:0 0 18px}
.pause{align-self:flex-start;background:linear-gradient(100deg,#F25AA6,#E0357F);color:#fff;font:700 24px Osw;letter-spacing:.06em;text-transform:uppercase;padding:14px 32px;border-radius:999px;margin-top:30px}
.quote{font:700 74px/1.1 Osw;text-transform:uppercase;color:#fff;margin:0;font-style:normal}
.row{display:flex;gap:32px;align-items:flex-start}
.spacer{flex:1}
.tight .card{padding:26px 30px}
.tight h2{margin-bottom:26px!important}
.cover{justify-content:center}
.cover .lead{margin-top:36px}
.photo-wrap{position:absolute!important;z-index:3!important}
.photo{border-radius:28px;overflow:hidden;border:1px solid rgba(255,255,255,.1);box-shadow:0 30px 80px rgba(0,0,0,.55)}
.photo img{display:block;object-fit:cover}
.tape{position:absolute;width:190px;height:52px;background:linear-gradient(90deg,#F0479A,#F678B4);z-index:5;opacity:.95}
.bad{background:#151518;border:1px solid var(--line);border-radius:24px;padding:26px 32px;font:500 30px/1.3 Mont;color:#C9C9CF;display:flex;gap:20px;align-items:center}
.bad i{font-style:normal;color:#6c6c75;font:700 30px Mont}
.x{display:inline-flex;align-items:center;gap:14px;border:1.5px solid rgba(255,255,255,.18);background:rgba(255,255,255,.04);border-radius:999px;padding:16px 34px;font:600 32px Mont;color:#fff}
.x i{font-style:normal;color:var(--pink)}
.big{font:700 64px/1.1 Osw;text-transform:uppercase;color:#fff}
`;

const deco = seed => {
  const sp = [[[1700, 80], [1820, 560], [60, 960], [900, 50]], [[1760, 140], [1500, 980], [40, 640], [820, 1010]], [[1600, 60], [1850, 820], [700, 1010], [50, 420]]][seed % 3];
  return `<div class="grid"></div>${sp.map(([x, y], i) => `<div class="spark" style="left:${x}px;top:${y}px;font-size:${[30, 22, 18, 24][i]}px">✦</div>`).join('')}`;
};
const img = (f, w, h, pos = '50% 30%') => `<img src="file://${IMG}/${f}" style="width:${w}px;height:${h}px;object-position:${pos}">`;
const framed = (style, f, w, h, rot = 3, pos) => `<div class="photo-wrap" style="${style};transform:rotate(${rot}deg)">
 <div class="tape" style="right:-50px;top:-12px;transform:rotate(32deg)"></div><div class="tape" style="left:-55px;bottom:-10px;transform:rotate(32deg)"></div>
 <div class="photo">${img(f, w, h, pos)}</div></div>`;
const tilt = (f, w, h, rot, pos) => `<div class="photo" style="transform:rotate(${rot}deg);flex:none">${img(f, w, h, pos)}</div>`;

// авто-раскраска заголовков: белая часть + розовая часть
function pinkify(h) {
  return h.replace(/<(h1|h2)([^>]*)>([\s\S]*?)<\/\1>/, (m, tag, attrs, inner) => {
    if (/class="p"/.test(inner)) return m;
    let a, b;
    if (inner.includes('<br>')) { const k = inner.lastIndexOf('<br>'); a = inner.slice(0, k + 4); b = inner.slice(k + 4); }
    else {
      const mm = inner.match(/^(.*?[:—,?])\s+(.+)$/);
      if (mm) { a = mm[1] + ' '; b = mm[2]; }
      else { const w = inner.split(' '); if (w.length < 2) return m; const k = Math.ceil(w.length / 2); a = w.slice(0, k).join(' ') + ' '; b = w.slice(k).join(' '); }
    }
    return `<${tag}${attrs}>${a}<span class="p">${b}</span></${tag}>`;
  });
}
function pinkQuote(h) {
  return h.replace(/<p class="quote"([^>]*)>([\s\S]*?)<\/p>/, (m, attrs, inner) => {
    if (/class="p"/.test(inner)) return m;
    let a, b;
    if (inner.includes('<br>')) { const k = inner.indexOf('<br>'); a = inner.slice(0, k + 4); b = inner.slice(k + 4); }
    else { const mm = inner.match(/^(.+?[.!?—])\s+(.+)$/); if (!mm) return m; a = mm[1] + '<br>'; b = mm[2]; }
    return `<p class="quote"${attrs}>${a}<span class="p">${b}</span></p>`;
  });
}

// фото на существующих слайдах: id -> [файл, w, h, rot, pos, ширина текста]
const PH = {
  'cover': ['3549.jpg', 560, 780, 4, '50% 25%', 1000],
  'ne-luchshe': ['3548.jpg', 520, 720, -3, '40% 40%', 1050],
  'rebenok': ['3571.jpg', 500, 680, 3, '50% 50%', 1080],
  'smelost': ['3574.jpg', 500, 720, -3, '50% 35%', 1080],
  'kem-ugodno-q': ['3564.jpg', 520, 740, 3, '50% 50%', 1050],
  'marafon': ['3557.jpg', 500, 740, 4, '50% 40%', 1000],
  'reshila': ['3550.jpg', 520, 740, -3, '50% 30%', 1050],
  'reshenie': ['3565.jpg', 500, 720, 3, '50% 50%', 1080],
  'ne-prosish': ['3569.jpg', 520, 700, -3, '50% 35%', 1050],
  'final': ['3563.jpg', 560, 640, 4, '50% 50%', 1000],
};

// новые слайды в начале
const NEW = {
  'zhizn-q': `<section id="zhizn-q" style="justify-content:center">
${framed('right:150px;top:170px', '3573.jpg', 500, 700, 4, '50% 50%')}
<p class="eyebrow">Запомни это</p>
<p class="big" style="font-size:84px;line-height:1.06;max-width:1080px">Ты живёшь ту жизнь,<br>которую тебе позволяют<br><span class="p">твоя самооценка<br>и твой уровень стыда</span></p>
</section>`,
  'zhizn': `<section id="zhizn">
<p class="eyebrow">Как это работает</p>
<h2>Не больше, чем ты <span class="p">себе разрешаешь</span></h2>
<div class="cards c2">
<div class="card"><h3>Самооценка решает, что ты принимаешь</h3><p class="txt">Каким мужчинам ты говоришь «да». Сколько ты терпишь. Где ты остаёшься, хотя давно пора уйти. <b>Мужчина рядом — отражение того, во сколько ты себя оцениваешь</b></p></div>
<div class="card"><h3>Стыд решает, что ты себе хочешь</h3><p class="txt">О чём ты разрешаешь себе мечтать. О чём просишь вслух. Что принимаешь, а от чего отказываешься: «да не надо». <b>Чем больше стыда — тем меньше мечта</b></p></div>
</div>
<div class="spacer"></div>
<div class="cards c3" style="gap:20px">
<div class="card" style="padding:22px 28px"><p class="txt" style="font-size:24px">Низкая самооценка + много стыда → <b>«мне много не надо»</b></p></div>
<div class="card" style="padding:22px 28px"><p class="txt" style="font-size:24px">Хорошая самооценка + стыд → <b>хочу, но не беру</b></p></div>
<div class="card" style="padding:22px 28px;border:1.5px solid var(--pink)"><p class="txt" style="font-size:24px">Высокая самооценка без стыда → <b>хочу, принимаю, живу</b></p></div>
</div>
<p class="note" style="margin-top:26px">Хорошая новость: <b>и то и другое поднимается.</b> Не за годы — за ежедневные маленькие шаги. Этим мы сегодня и займёмся.</p>
</section>`,
  'odni': `<section id="odni">
<p class="eyebrow">Посмотри вокруг</p>
<h2 style="margin-bottom:18px">Одни девушки получают <span class="p">всё</span></h2>
<p class="lead" style="max-width:1500px">Цветы просто так. Подарки. Путешествия. Мужчина, который сам пишет, сам зовёт и сам всё решает.</p>
<div style="display:flex;gap:30px;margin-top:56px;align-items:flex-start">
${tilt('3559.jpg', 320, 440, -4, '50% 50%')}${tilt('3562.jpg', 290, 460, 3, '50% 50%')}${tilt('3560.jpg', 270, 440, -2, '50% 50%')}${tilt('3572.jpg', 290, 460, 4, '50% 55%')}${tilt('3566.jpg', 300, 440, -3, '50% 50%')}
</div></section>`,
  'drugie': `<section id="drugie">
<p class="eyebrow">А рядом</p>
<h2>А другие — <span class="p">ничего</span></h2>
<div class="cards c2" style="max-width:1500px;gap:20px">
<div class="bad"><i>✕</i>Сама платит на свидании и делает вид, что ей всё равно</div>
<div class="bad"><i>✕</i>Ждёт сообщения по три дня</div>
<div class="bad"><i>✕</i>Терпит и надеется, что он изменится</div>
<div class="bad"><i>✕</i>Говорит: «Мне много не надо, лишь бы не обижал»</div>
</div>
<div class="spacer"></div>
<p class="big" style="font-size:58px">И смотрит на первую: <span class="p">«Ну ей просто повезло»</span></p>
</section>`,
  'raznica': `<section id="raznica" style="justify-content:center">
<p class="eyebrow">Так в чём разница?</p>
<div style="display:flex;gap:24px;margin:10px 0 70px;flex-wrap:wrap">
<span class="x"><i>✕</i>Не во внешности</span><span class="x"><i>✕</i>Не в возрасте</span><span class="x"><i>✕</i>Не в деньгах</span><span class="x"><i>✕</i>Не в везении</span>
</div>
<p class="big" style="font-size:96px;line-height:1.05">Разница в том,<br><span class="p">что она считает для себя нормой</span></p>
</section>`,
  'kak': `<section id="kak">
${framed('right:150px;top:120px', '3561.jpg', 480, 620, 4, '50% 40%')}
<p class="eyebrow">Как у неё это получается</p>
<h2 style="max-width:1050px">Она не ждёт, что ей <span class="p">повезёт</span></h2>
<div style="display:grid;gap:22px;max-width:1080px">
<div class="card" style="display:flex;gap:24px;align-items:center;padding:24px 30px"><span class="num" style="margin:0">01</span><p class="txt" style="font-size:28px"><b>Она разрешает себе хотеть.</b> Много. Без «но» и без стыда</p></div>
<div class="card" style="display:flex;gap:24px;align-items:center;padding:24px 30px"><span class="num" style="margin:0">02</span><p class="txt" style="font-size:28px"><b>Она принимает без вины.</b> Подарок для неё — радость, а не долг</p></div>
<div class="card" style="display:flex;gap:24px;align-items:center;padding:24px 30px"><span class="num" style="margin:0">03</span><p class="txt" style="font-size:28px"><b>Она решила, что это её норма.</b> И на меньшее просто не соглашается</p></div>
</div>
<p class="note" style="margin-top:34px;max-width:1080px">И сегодня мы будем учиться <b>именно этому.</b></p>
</section>`,
};

const order = [];
for (const id of deck.order) { order.push(id); if (id === 'cover') order.push('odni', 'drugie', 'raznica'); if (id === 'ne-luchshe') order.push('kak'); if (id === 'styd') order.push('zhizn-q', 'zhizn'); }

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const out = `${D}/png`; fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out);
  let n = 0;
  for (const id of order) {
    n++;
    let h = NEW[id] || fs.readFileSync(`${SRC}/slides/${id}.html`, 'utf8');
    h = h.replace(/<aside>[\s\S]*?<\/aside>/, '').replace(/<svg class="wing"[\s\S]*?<\/svg>/, '');
    h = pinkify(h); h = pinkQuote(h);
    const ph = PH[id];
    let extra = deco(n);
    if (ph) {
      extra += framed(`right:150px;top:${(1080 - ph[2]) / 2 - 10}px`, ph[0], ph[1], ph[2], ph[3], ph[4]);
      h = h.replace(/<section([^>]*)>/, `<section$1><div style="position:absolute;inset:0;z-index:0"></div>`)
        .replace(/(<(?:h1|h2|p)[^>]*?)( style="([^"]*)")?>/g, (m, a, s, st) => `${a} style="${st ? st + ';' : ''}max-width:${ph[5]}px">`);
    }
    extra += `<div class="foot"><span>HEY KSUSHA <b>♥</b> РАЗРЕШИ СЕБЕ БОЛЬШЕ</span><span>${String(n).padStart(2, '0')} / ${String(order.length).padStart(2, '0')}</span></div>`;
    h = h.replace(/<\/section>\s*$/, `${extra}</section>`);
    const tmp = `${out}/_tmp.html`; fs.writeFileSync(tmp, `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head><body>${h}</body></html>`); await p.goto('file://' + tmp, { waitUntil: 'load' });
    await p.evaluate(() => document.fonts.ready);
    const ob = await p.evaluate(() => { let m = 0; document.querySelectorAll('section *').forEach(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); if (r.height && cs.position !== 'absolute' && !e.closest('.photo-wrap,.grid,.foot')) m = Math.max(m, r.bottom); }); return Math.round(m); });
    if (ob > 975) console.log('overflow', n, id, ob);
    await p.screenshot({ path: `${out}/${String(n).padStart(2, '0')}_${id}.png` });
  }
  fs.rmSync(`${out}/_tmp.html`, { force: true }); await b.close();
  console.log('slides', order.length);
})();
