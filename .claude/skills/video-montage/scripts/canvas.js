// Фоны для режима S: слева пусто под человека (0..780), справа слайд в рамке.
// node canvas.js <папка_со_слайдами_png> <выходная_папка> ["Заголовок сверху"] ["ПОДПИСЬ СНИЗУ"]
// Слайды — PNG 1920x1080, берутся по алфавиту; на выходе S01.png, S02.png… (номер = порядок слайда). Нужен playwright.
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const SL = path.resolve(process.argv[2]); const OUT = process.argv[3];
const TITLE = process.argv[4] || 'Девушка на миллион'; const TAG = process.argv[5] || 'Неделя 2 · Перезагрузка';
const L = { PW: 780, SW: 1060, SH: 596, SX: 820, SY: 242 };
const css = `*{box-sizing:border-box}body{margin:0;width:1920px;height:1080px;position:relative;overflow:hidden;
background:radial-gradient(circle at 75% 20%,#F8E7E7 0%,#FBF5F2 55%,#F4E1E1 100%);font-family:Montserrat,sans-serif}
.fr{position:absolute;left:${L.SX - 6}px;top:${L.SY - 6}px;width:${L.SW + 12}px;height:${L.SH + 12}px;border-radius:30px;border:6px solid #fff;
box-shadow:0 0 0 1.5px #E9B8C6,0 24px 60px rgba(59,34,48,.18);overflow:hidden;background:#fff}
.fr img{width:100%;height:100%;display:block}
.tag{position:absolute;left:${L.SX}px;width:${L.SW}px;top:${L.SY + L.SH + 44}px;text-align:center;font-size:20px;letter-spacing:6px;text-transform:uppercase;color:#A8456A;font-weight:600}
.top{position:absolute;left:${L.SX}px;width:${L.SW}px;top:150px;text-align:center;font-family:'Cormorant Garamond',serif;font-style:italic;font-size:40px;color:#3B2230}`;
const head = `<!doctype html><html><head><meta charset=utf-8><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@1,500&family=Montserrat:wght@600&display=swap"><style>${css}</style></head><body>`;
(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const files = fs.readdirSync(SL).filter(f => /\.png$/i.test(f)).sort();
  for (const [i, f] of files.entries()) {
    const n = String(i + 1).padStart(2, '0');
    await pg.setContent(`${head}<div class="top">${TITLE}</div><div class="fr"><img src="data:image/png;base64,${fs.readFileSync(path.join(SL, f)).toString('base64')}"></div><div class="tag">${TAG}</div></body></html>`, { waitUntil: 'networkidle' });
    await pg.evaluate(() => document.fonts.ready);
    await pg.screenshot({ path: path.join(OUT, `S${n}.png`) });
  }
  fs.writeFileSync(path.join(OUT, 'layout.json'), JSON.stringify(L)); await b.close();
})();
