// Build tower battle sprites with Node and ImageMagick. Run from the repository root.
// Keep the supplied indexed paintings untouched. The 3 × 1 panorama rows supply
// the scenery that was occluded by the painted trees, including the travelling moon.
import {execFileSync} from 'node:child_process';
import {mkdirSync} from 'node:fs';

const output = 'public/backgrounds/tower';
mkdirSync(output, {recursive: true});
function read(path, w, h) {
  const data = execFileSync('convert', [path, '-depth', '8', 'rgba:-'], {maxBuffer: 12e6});
  if (data.length !== w * h * 4) throw Error('Unexpected dimensions for ' + path);
  return data;
}
function pack(theme, name, w, data) {
  const h = data.length / (4 * w);
  execFileSync('convert', ['-size', w + 'x' + h, '-depth', '8', 'rgba:-',
    '-define', 'webp:lossless=true', output + '/' + theme + '-' + name + '.webp'], {input: data});
}
const clamp = n => Math.min(1, Math.max(0, n));
const panoramas = read('assets/backgrounds/tower-vistas.png', 1254, 1254);
// Trace the ridges in atlas coordinates. Fine details at the castle and the
// orange dusk horizon are keyed separately so the spires stay sharp.
const day = [
  [0,212],[54,199],[117,223],[203,198],[255,180],[267,183],[289,179],[336,161],
  [364,174],[378,180],[390,180],[403,188],[419,185],[464,202],[494,198],[533,186],
  [604,207],[646,195],[667,203],[696,195],[710,198],[751,180],[770,188],[823,166],
  [850,153],[857,154],[889,133],[927,155],[934,153],[953,166],[965,167],[986,179],
  [996,176],[1024,187],[1041,182],[1057,188],[1091,178],[1121,190],[1134,188],
  [1152,195],[1179,189],[1215,202],[1254,193],
];
const fog = [
  [0,148],[23,155],[73,140],[95,147],[128,134],[155,151],[163,147],[180,161],
  [212,159],[230,145],[236,150],[259,133],[276,142],[285,130],[299,139],[314,126],
  [322,113],[328,118],[336,104],[340,108],[349,93],[356,103],[364,101],[376,114],
  [393,94],[401,102],[408,89],[412,96],[426,75],[434,77],[449,58],[461,68],
  [465,62],[471,88],[477,81],[489,110],[502,116],[510,102],[524,131],[535,124],
  [540,136],[549,127],[563,148],[574,143],[600,160],[640,139],[651,141],[680,119],
  [725,139],[736,133],[762,150],[772,145],[790,157],[833,164],[885,170],[968,159],
  [1002,157],[1036,140],[1045,143],[1067,132],[1097,147],[1107,142],[1135,154],
  [1144,146],[1164,161],[1206,147],[1234,155],[1254,148],
];
function edge(points, x) {
  const i=points.findIndex(([right]) => right>x);
  const [a,b]=points[i-1], [c,d]=points[i];
  return b+(x-a)*(d-b)/(c-a);
}
const skyBands = [
  [114,193,[176,223,252]],
  [171,221,[255,149,82]],
  [37,130,[121,150,168]],
];
function vista(theme, index) {
  const w=1254, h=414, first=(index*418+2)*w*4;
  const art=panoramas.subarray(first,first+h*w*4);
  const ridge=Buffer.from(art), sky=Buffer.from(art);
  for (let x=0; x<w; x++) {
    const line=edge(theme==='forest' ? day : fog,x);
    for (let y=0; y<h; y++) {
      const p=4*(y*w+x);
      const r=art[p], g=art[p+1], b=art[p+2];
      let alpha=clamp((y-line+2)/4);
      if (theme==='twilight') {
        alpha=y<193 || (y<220 && (x<760 || x>920)) ? 0 : Math.max(clamp((y-254)/6),clamp((b-r+42)/55));
      } else if (theme==='misty' && x>803 && x<966 && y>68) {
        alpha=Math.max(alpha,clamp((42+(y-68)*.57-g)/9));
      }
      ridge[p+3]=Math.round(255*alpha);
      // Continue unobstructed cloud banks behind the peaks, then fade into haze.
      const [start, end, tint] = skyBands[index];
      if(y<start) continue;
      const sample=4*(y*w+Math.abs(x%440-220));
      const blend=clamp((y-start)/19);
      const haze=clamp((y-start)/(end-start))**2;
      for(let c=0;c<3;c++) {
        const cloud=art[p+c]*(1-blend)+art[sample+c]*blend;
        sky[p+c]=Math.round(cloud*(1-haze)+tint[c]*haze);
      }
    }
  }
  pack(theme,'sky',w,sky);
  pack(theme,'range',w,ridge);
}

// Classify the near silhouettes by palette in the original 1672 × 941 maps.
// Constrain the keys to their own sky windows so lamp light, petals, fog
// and water sharing a colour stay on the right side of the edge.
const lakeWindow = [
  [592,212],[655,206],[724,235],[766,280],[798,274],[838,305],[877,292],[930,313],
  [997,337],[1055,322],[1085,307],[1118,278],[1154,282],[1190,251],[1260,227],[1312,209],
];
function treeAlpha(theme,x,y,r,g,b,shore) {
  if(theme==='forest') {
    if(y<115) return 0;
    if(y>359 || (y>207 && (x<268 || x>1424))) return 1;
    if(y>280 && (x<654 || x>1190)) return 1;
    if (y<shore[x]) return 0;
    if (y>272 && x>768 && x<1168 && b>g && b>135) return 0;
    if (b>165 && r>140 && g>150) return 0;
    if (g>b+3 || (b<145 && g<147)) return 1;
    return 0;
  }
  if(theme==='twilight') {
    if(y>444 || (x<745 && y>334) || (x>1420 && y>310)) return 1;
    if ((x<747 || x>1420) && (g<44 || (g<90 && b<68))) return 1;
    if ((x>139 && x<310 || x>480 && x<530 || x>626 && x<702 || x>1490 && x<1585)) return 1;
    if((x<810 || x>1370) && r>80 && b>r && g<60) return 1;
    if((x<810 || x>1370) && y<185 && g<90 && r<66) return 1;
    if((x>328 && x<386 || x>1420 && x<1476) && y>264) return 1;
    if (x>986 && x<1210 && y<330) return 0;
    return +(r<27 && b<103 || g>r*1.75 && b<151 || r>g && g>b && y>348);
  }
  if (y>497) return 1;
  // The dark foreground wood has a green cast, the distant valley a blue cast.
  if (x>633 && x<1220 && y<164) return 0;
  if (x>939 && x<1075 && y<300 && r>20) return 0;
  if (x>925 && x<1260 && y<256) return 0;
  if (x>980 && x<1070 && y<305) return 0;
  if (g>r+17 && g>b+2) return 1;
  if (b<=g && r<72 || r<32) return 1;
  return clamp((y-296)/177)*clamp((112-b)/50);
}
// Dissolve the two edges into a single wrapping texture. Split the transition
// across x=0 so the painted focal point stays centred. Blend premultiplied RGB.
function wrap(data, width, overlap) {
  const w = width - overlap;
  const out = Buffer.alloc(w * data.length / width);
  for (let y=0; y<data.length/(4*width); y++) {
    const row=y*width*4;
    data.copy(out, 4*y*w, row+overlap*2, row+overlap*2+w*4);
    for (let x=0; x<overlap; x++) {
      const l=row+4*x, r=l+4*w;
      const p=4*(y*w+(w+x-overlap/2)%w);
      const t=x/(overlap-1);
      const a=data[l+3]*t, b=data[r+3]*(1-t);
      out[p+3]=Math.round(a+b);
      if (a+b>0) for (let c=0; c<3; c++) out[p+c]=Math.round((data[l+c]*a+data[r+c]*b)/(a+b));
    }
  }
  return out;
}

for(const [index,theme] of ['forest','twilight','misty'].entries()) {
  vista(theme,index);
  const w=1672, scene=read('assets/backgrounds/fullscreen-2026-11-18/'+theme+'-1.png',w,941);
  const line = [534,530,524][index];
  const trees = Buffer.from(scene.subarray(0,(line+10)*4*w));
  const turf = Buffer.from(scene.subarray(line*4*w));
  const shore = Array.from({length:w}, (_,x) => x>=592 && x<1312 ? edge(lakeWindow,x) : 0);
  for (let p=0;p<trees.length;p+=4) {
    const x=(p/4)%w, y=Math.floor(p/(w*4));
    trees[p+3] = Math.round(255*treeAlpha(theme,x,y,scene[p],scene[p+1],scene[p+2],shore));
  }
  // An overlapping feather keeps the ground independent of the moving shrub line.
  for(let y=0;y<10;y++) for(let x=0;x<w;x++) turf[(y*w+x)*4+3]=Math.round(y/9*255);
  const overlap = 64;
  pack(theme,'trees',w-overlap,wrap(trees,w,overlap));
  pack(theme,'ground',w-overlap,wrap(turf,w,overlap));
}
