// Обрезает фото заранее (iOS-просмотрщик PDF ломает background-size/object-fit). crop(file, pos, w, h) -> file:// путь
const { execFileSync } = require('child_process'); const path = require('path'); const fs = require('fs');
const IMG = path.resolve(__dirname, '../../launch/diamond/img');
const DIR = path.join(require('os').tmpdir(), 'ksu_crops'); fs.mkdirSync(DIR, { recursive: true });
module.exports = (f, pos, w, h, mode = 'cover') => {
  const [px, py] = (pos || '50% 50%').split(' ').map(v => parseFloat(v) / 100);
  const out = path.join(DIR, `${path.parse(f).name}_${w}x${h}_${Math.round(px * 100)}_${Math.round(py * 100)}_${mode}.jpg`);
  if (!fs.existsSync(out)) execFileSync('python3', ['-c', `
import sys;from PIL import Image
im=Image.open(sys.argv[1]).convert('RGB');W,H=int(sys.argv[3])*2,int(sys.argv[4])*2;px,py=float(sys.argv[5]),float(sys.argv[6])
if sys.argv[7]=='contain':
  im.thumbnail((W,H));bg=Image.new('RGB',(W,H),(15,15,18));bg.paste(im,((W-im.width)//2,(H-im.height)//2));bg.save(sys.argv[2],quality=90)
else:
  s=max(W/im.width,H/im.height);im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
  x=round((im.width-W)*px);y=round((im.height-H)*py);im.crop((x,y,x+W,y+H)).save(sys.argv[2],quality=90)
`, path.join(IMG, f), out, String(w), String(h), String(px), String(py), mode]);
  return 'file://' + out;
};
