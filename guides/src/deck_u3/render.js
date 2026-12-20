const {chromium}=require('playwright');const fs=require('fs');
const d=JSON.parse(fs.readFileSync('project/deck.json'));const css=fs.readFileSync('project/deck.css','utf8');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
fs.mkdirSync('png',{recursive:true});let n=1;
for(const id of d.order){let h=fs.readFileSync(`project/slides/${id}.html`,'utf8').replace(/<aside>[\s\S]*?<\/aside>/,'');
const html=`<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="${d.faces['cormorant-garamond'].href}"><link rel="stylesheet" href="${d.faces['montserrat'].href}"><style>html,body{margin:0}${css} section{width:1920px;height:1080px;position:relative;overflow:hidden} .rise{animation:none!important}</style></head><body>${h}</body></html>`;
await p.setContent(html,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);
const ob=await p.evaluate(()=>{let m=0;document.querySelectorAll('section *').forEach(e=>{const r=e.getBoundingClientRect();if(r.height&&!e.closest('svg')&&getComputedStyle(e).position!=='absolute')m=Math.max(m,r.bottom)});return Math.round(m)});
if(ob>960)console.log('overflow',n,id,ob);
await p.screenshot({path:`png/${String(n).padStart(2,'0')}_${id}.png`});n++;}
await b.close();})();
