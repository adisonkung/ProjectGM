// Run from the project root with Node and ImageMagick 7.
// Chroma key before resampling, then wrap each layer independently for the tower camera.
import {execFileSync} from 'node:child_process';
import {wrap} from './wrap.mjs';

const dir = 'public/backgrounds';
const src = 'assets/backgrounds/corrupted';
const run = (args, input) => execFileSync('magick', args, {input, maxBuffer: 12e6});
const raw = (w, h) => ['-size', w + 'x' + h, '-depth', '8', 'rgba:-'];
const width = 1672;
const line = 524;
const vista = line + 10;

function layer(theme, name, file, crop, height, offset = 0) {
  const w = parseInt(crop, 10);
  const h = parseInt(crop.split('x')[1], 10);
  const pixels = run([src + '/' + file + '.png', '-crop', crop, '+repage', '-depth', '8', 'rgba:-']);
  for (let i = 0; i < pixels.length; i += 4) {
    if (name === 'ground') {
      const y = Math.floor(i / (4 * w));
      pixels[i+3] = Math.round(255 * Math.min(1, y / 9));
    } else if (name !== 'sky') {
      const g = pixels[i+1], limit = Math.max(pixels[i], pixels[i+2]);
      const spill = Math.max(0, g - limit - 8);
      pixels[i+3] = Math.round(255 * Math.max(0, 1 - spill / 146));
      pixels[i+1] -= spill;
    }
  }
  const scaled = run([...raw(w, h), '-resize', width+'x'+(height-offset)+'!',
    '-gravity','South','-background','none','-extent',width+'x'+height, '-depth','8','rgba:-'], pixels);
  const filename = dir+'/tower/'+theme+'-'+name+'.webp';
  run([...raw(width-64,height), '-quality','94', filename], wrap(scaled,width,64));
  return filename;
}

for (const theme of ['blight', 'heart']) {
  const first = theme === 'blight';
  const sky = layer(theme, 'sky', theme, '1254x415+0+0', vista);
  const range = layer(theme, 'range', theme, '1254x414+0+419', vista, 110);
  const trees = layer(theme, 'trees', theme, '1254x416+0+838', vista);
  const ground = layer(theme, 'ground', 'ground', '1774x440+0+'+(first ? 0 : 446), 941-line);
  run([sky,range,'-composite',trees,'-composite','-background','black','-gravity','North',
    '-extent','1608x941',ground,'-geometry','+0+'+line,'-composite','-resize','1672x941!',
    '-quality','91',dir+'/'+theme+'-1.webp']);
}
