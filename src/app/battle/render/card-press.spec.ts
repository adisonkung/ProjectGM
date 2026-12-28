import { astcLevel, astcTrits, CardPress, testPicture } from './card-press';

describe('CardPress', () => {
  const canvas = document.createElement('canvas'), gl = canvas.getContext('webgl2');

  it('knows what a card reads from the ASTC codes', () => {
    const levels = Array.from({ length: 192 }, (_, c) => astcLevel(c));
    expect(new Set(levels).size).toBe(192);
    expect([Math.min(...levels), Math.max(...levels)]).toEqual([0, 255]);
    const sorted = [...levels].sort((a, b) => a - b);
    expect(Math.max(...sorted.slice(1).map((v, i) => v - sorted[i]))).toBeLessThanOrEqual(3);
    expect(new Set(astcTrits()).size).toBe(243);
  });

  for (const format of ['bc7', 'astc'] as const) {
    it(`${format}: packs a picture to a quarter, close to the original, and clear stays clear`, () => {
      const press = gl && CardPress.create(gl, format);
      if (!gl || !press) return pending(`no ${format} here`);
      const size = 64, plain = testPicture(size), from = gl.createTexture()!;
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, from);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, size, size, 0, gl.RGBA, gl.UNSIGNED_BYTE, plain);
      const back = press.read(press.press(from, size, size), size, size);
      let worst = 0, stained = 0;
      back.forEach((v, i) => { if (plain[i | 3]) worst = Math.max(worst, Math.abs(v - plain[i])); else if (v) stained++; });
      expect(worst).toBeLessThanOrEqual(4);
      expect(stained).toBe(0);
      expect(gl.getError()).toBe(0);
      press.destroy();
    });
  }

  it('leaves a computer without a graphics card alone', () => {
    if (!gl) return pending('no WebGL 2');
    const real = gl.getParameter.bind(gl);
    const name = spyOn(gl, 'getParameter').and.callFake((k: number) => k === 0x9246 || k === gl.RENDERER ? 'Google SwiftShader' : real(k));
    expect(CardPress.create(gl)).toBeNull();
    name.and.callFake((k: number) => k === 0x9246 || k === gl.RENDERER ? 'Some Card' : real(k));
    const press = CardPress.create(gl);
    if (gl.getExtension('EXT_texture_compression_bptc') || gl.getExtension('WEBGL_compressed_texture_astc')) expect(press).not.toBeNull();
    press?.destroy();
  });
});
