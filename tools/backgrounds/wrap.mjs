// Dissolve the two edges into a single wrapping texture. Split the transition
// across x=0 so the painted focal point stays centred. Blend premultiplied RGB.
export function wrap(data, width, overlap) {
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
