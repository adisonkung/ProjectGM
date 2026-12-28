/**
 * Pictures on the graphics card at a quarter of the memory. The effect strips of one fight are 800 to 1,200 MB as plain
 * pixels, more than a phone can hold. The card packs them itself while the fight loads: a shader fits a line of colours
 * through every block of 4 × 4 pixels and writes the block in a format the card reads directly, BC7 (computers) or
 * ASTC (phones). One byte per pixel instead of four, nothing goes through the processor.
 *
 * Clear pixels stay exactly clear: a block that has one gets a line that starts at zero, or a glow would show its box.
 * No Pixi here. After `press()` the caller tells its renderer that the graphics state changed.
 */
type Format = { id: number; shader: string };

const VERTEX = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0., 1.); }`;

/** Sixteen pixels → the two ends of a line through them (0–255) and what the formats share. */
const FIT = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp usampler2D;
uniform sampler2D page;
uniform usampler2D codes;
out uvec4 block;
vec4 px[16];
vec4 from, to;
bool clearPixel;
void fit() {
  ivec2 at = ivec2(gl_FragCoord.xy) * 4, last = textureSize(page, 0) - 1;
  vec4 mean = vec4(0.), lo = vec4(255.), hi = vec4(0.);
  clearPixel = false;
  for (int i = 0; i < 16; i++) {
    vec4 p = texelFetch(page, min(at + ivec2(i & 3, i >> 2), last), 0) * 255.;
    px[i] = p; mean += p; lo = min(lo, p); hi = max(hi, p);
    clearPixel = clearPixel || p.a < .5;
  }
  mean /= 16.;
  vec4 start = clearPixel ? vec4(0.) : mean, axis = hi - lo;
  mat4 spread = mat4(0.);
  for (int i = 0; i < 16; i++) { vec4 d = px[i] - start; spread += outerProduct(d, d); }
  for (int i = 0; i < 5; i++) {
    vec4 next = spread * axis;
    float size = max(max(abs(next.x), abs(next.y)), max(abs(next.z), abs(next.w)));
    if (size < 1e-3) break;
    axis = next / size;
  }
  float len = dot(axis, axis), near = 1e9, far = -1e9;
  if (len < 1e-6) { from = to = start; return; }
  for (int i = 0; i < 16; i++) { float t = dot(px[i] - start, axis) / len; near = min(near, t); far = max(far, t); }
  if (clearPixel) near = 0.;
  from = clamp(start + axis * near, 0., 255.);
  to = clamp(start + axis * far, 0., 255.);
}
/** the ends that suit the steps the pixels fell on (least squares) */
void settle(float steps) {
  vec4 line = to - from; float len = dot(line, line);
  if (len < 1.) return;
  float aa = 0., ab = 0., bb = 0.; vec4 a = vec4(0.), b = vec4(0.);
  for (int i = 0; i < 16; i++) {
    float t = clamp(floor(dot(px[i] - from, line) / len * steps + .5), 0., steps) / steps, s = 1. - t;
    aa += s * s; ab += s * t; bb += t * t; a += px[i] * s; b += px[i] * t;
  }
  if (clearPixel) { if (bb > .01) { from = vec4(0.); to = clamp(b / bb, 0., 255.); } return; }
  float det = aa * bb - ab * ab;
  if (det < .01) return;
  from = clamp((a * bb - b * ab) / det, 0., 255.);
  to = clamp((b * aa - a * ab) / det, 0., 255.);
}
uint stepOf(vec4 p, vec4 a, vec4 b, float steps) {
  vec4 line = b - a; float len = dot(line, line);
  return len < .5 ? 0u : uint(clamp(floor(dot(p - a, line) / len * steps + .5), 0., steps));
}
`;

/** BC7 mode 6: both ends with 7 bits per channel and a shared lowest bit, sixteen steps between them. */
const BC7 = `${FIT}
uvec4 half7(vec4 v, uint low) { return uvec4(clamp(floor((v - float(low)) / 2. + .5), 0., 127.)); }
uint lowBit(vec4 v) {
  vec4 e = abs(vec4(half7(v, 0u)) * 2. - v), o = abs(vec4(half7(v, 1u)) * 2. + 1. - v);
  return dot(v, v) > 0. && dot(o, o) < dot(e, e) ? 1u : 0u;
}
void main() {
  fit(); settle(15.);
  uint p0 = lowBit(from), p1 = lowBit(to);
  uvec4 a = half7(from, p0), b = half7(to, p1);
  vec4 qa = vec4(a * 2u + p0), qb = vec4(b * 2u + p1);
  if (stepOf(px[0], qa, qb, 15.) > 7u) { // the first pixel's step has one bit less
    uvec4 s = a; a = b; b = s; uint p = p0; p0 = p1; p1 = p; vec4 q = qa; qa = qb; qb = q;
  }
  block.x = 64u | a.r << 7 | b.r << 14 | a.g << 21 | b.g << 28;
  block.y = b.g >> 4 | a.b << 3 | b.b << 10 | a.a << 17 | b.a << 24 | p0 << 31;
  uint low = p1 | min(stepOf(px[0], qa, qb, 15.), 7u) << 1, high = 0u;
  for (int i = 1; i < 8; i++) low |= stepOf(px[i], qa, qb, 15.) << (4 * i);
  for (int i = 8; i < 16; i++) high |= stepOf(px[i], qa, qb, 15.) << (4 * (i - 8));
  block.z = low; block.w = high;
}`;

/** ASTC 4 × 4: one line, both ends with 192 levels per channel (6 bits and a trit), eight steps between them. */
const ASTC = `${FIT}
uint mirrored(uint v) {
  v = (v >> 1 & 0x55555555u) | (v & 0x55555555u) << 1; v = (v >> 2 & 0x33333333u) | (v & 0x33333333u) << 2;
  v = (v >> 4 & 0x0f0f0f0fu) | (v & 0x0f0f0f0fu) << 4; v = (v >> 8 & 0x00ff00ffu) | (v & 0x00ff00ffu) << 8;
  return v >> 16 | v << 16;
}
uvec2 level(float v) { return texelFetch(codes, ivec2(int(v + .5), 0), 0).rg; }
void main() {
  fit(); settle(7.);
  uint e[8]; vec4 qa, qb;
  for (int c = 0; c < 4; c++) {
    uvec2 a = level(from[c]), b = level(to[c]);
    e[c * 2] = a.x; e[c * 2 + 1] = b.x; qa[c] = float(a.y); qb[c] = float(b.y);
  }
  if (qb.r + qb.g + qb.b < qa.r + qa.g + qa.b) { // the brighter end has to be the second one
    vec4 q = qa; qa = qb; qb = q;
    for (int c = 0; c < 8; c += 2) { uint s = e[c]; e[c] = e[c + 1]; e[c + 1] = s; }
  }
  uint t0 = texelFetch(codes, ivec2(int((e[0] >> 6) + 3u * (e[1] >> 6) + 9u * (e[2] >> 6) + 27u * (e[3] >> 6) + 81u * (e[4] >> 6)), 0), 0).b;
  uint t1 = texelFetch(codes, ivec2(int((e[5] >> 6) + 3u * (e[6] >> 6) + 9u * (e[7] >> 6)), 0), 0).b;
  for (int i = 0; i < 8; i++) e[i] &= 63u;
  uint lo = e[0] | (t0 & 3u) << 6 | e[1] << 8 | (t0 >> 2 & 3u) << 14 | e[2] << 16 | (t0 >> 4 & 1u) << 22 | e[3] << 23 | (t0 >> 5 & 3u) << 29 | e[4] << 31;
  uint hi = e[4] >> 1 | (t0 >> 7) << 5 | e[5] << 6 | (t1 & 3u) << 12 | e[6] << 14 | (t1 >> 2 & 3u) << 20 | e[7] << 22 | (t1 >> 4 & 1u) << 28;
  uint w0 = 0u, w1 = 0u;
  for (int i = 0; i < 16; i++) {
    uint w = stepOf(px[i], qa, qb, 7.); int at = i * 3;
    if (at < 32) { w0 |= w << at; if (at > 29) w1 |= w >> (32 - at); } else w1 |= w << (at - 32);
  }
  block.x = 0x18053u | lo << 17;
  block.y = lo >> 15 | hi << 17;
  block.z = hi >> 15 | mirrored(w1);
  block.w = mirrored(w0);
}`;

/** Draws a pressed picture back to plain pixels, for the test every card has to pass first. */
const BACK = `#version 300 es
precision highp float; precision highp sampler2D;
uniform sampler2D page;
out vec4 color;
void main() { color = texelFetch(page, ivec2(gl_FragCoord.xy), 0); }`;

/** level 0–191 (trit × 64 + bits) → the 0–255 value a card reads from it */
export function astcLevel(code: number): number {
  const m = code & 63, f = m >> 1, b = f << 4 | f >> 4;
  const t = (code >> 6) * 5 + b ^ (m & 1 ? 0x1ff : 0);
  return (m & 1 ? 0x80 : 0) | t >> 2;
}

/** five trits as the 8 bits a card reads them from: index = t0 + 3 t1 + 9 t2 + 27 t3 + 81 t4 */
export function astcTrits(): Uint8Array {
  const out = new Uint8Array(243), seen = new Set<number>();
  for (let v = 0; v < 256; v++) {
    const bit = (n: number) => v >> n & 1;
    let c: number, t3: number, t4: number;
    if ((v >> 2 & 7) === 7) { c = (v >> 5) << 2 | v & 3; t3 = t4 = 2; }
    else { c = v & 31; if ((v >> 5 & 3) === 3) { t4 = 2; t3 = bit(7); } else { t4 = bit(7); t3 = v >> 5 & 3; } }
    const C = (n: number) => c >> n & 1;
    let t0: number, t1: number, t2: number;
    if ((c & 3) === 3) { t2 = 2; t1 = C(4); t0 = C(3) << 1 | C(2) & ~C(3); }
    else if ((c >> 2 & 3) === 3) { t2 = t1 = 2; t0 = c & 3; }
    else { t2 = C(4); t1 = c >> 2 & 3; t0 = C(1) << 1 | C(0) & ~C(1); }
    const i = t0 + 3 * t1 + 9 * t2 + 27 * t3 + 81 * t4;
    if (!seen.has(i)) { seen.add(i); out[i] = v; }
  }
  return out;
}

function codeTable(): Uint8Array {
  const levels = Array.from({ length: 192 }, (_, c) => astcLevel(c)), trits = astcTrits(), out = new Uint8Array(256 * 4);
  for (let v = 0; v < 256; v++) {
    let best = 0;
    for (let c = 1; c < 192; c++) if (Math.abs(levels[c] - v) < Math.abs(levels[best] - v)) best = c;
    out.set([best, levels[best], trits[v] ?? 0, 0], v * 4);
  }
  return out;
}

/** The processor plays graphics card: it would unpack every picture again, so packing costs time and saves nothing. */
function emulated(gl: WebGL2RenderingContext): boolean {
  const info = gl.getExtension('WEBGL_debug_renderer_info');
  return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER)));
}

/** largest acceptable difference (0–255) of a channel in the test picture */
const TOLERANCE = 12;

export class CardPress {
  private readonly program: WebGLProgram;
  private readonly codes: WebGLTexture;
  private readonly plain: WebGLSampler;
  private readonly vao: WebGLVertexArrayObject;
  private readonly frame: WebGLFramebuffer;
  private blocks: WebGLTexture | null = null;
  private pixels: WebGLBuffer | null = null;
  private room = { w: 0, h: 0, bytes: 0 };

  /** Null: this card has no such format, or does not read back what it wrote. Pictures stay plain pixels then. */
  static create(gl: WebGLRenderingContext | WebGL2RenderingContext, only?: 'bc7' | 'astc'): CardPress | null {
    if (typeof WebGL2RenderingContext === 'undefined' || !(gl instanceof WebGL2RenderingContext)) return null;
    if (!only && emulated(gl)) return null;
    const bc7 = only !== 'astc' && gl.getExtension('EXT_texture_compression_bptc') as { COMPRESSED_RGBA_BPTC_UNORM_EXT: number } | null;
    const astc = only !== 'bc7' && gl.getExtension('WEBGL_compressed_texture_astc') as { COMPRESSED_RGBA_ASTC_4x4_KHR: number } | null;
    for (const format of [bc7 && { id: bc7.COMPRESSED_RGBA_BPTC_UNORM_EXT, shader: BC7 }, astc && { id: astc.COMPRESSED_RGBA_ASTC_4x4_KHR, shader: ASTC }]) {
      if (!format) continue;
      let press: CardPress | null = null;
      try {
        while (gl.getError() && !gl.isContextLost());
        press = new CardPress(gl, format);
        if (press.proves()) return press;
      } catch { /* the next format, or none */ }
      press?.destroy();
    }
    return null;
  }

  private constructor(private readonly gl: WebGL2RenderingContext, private readonly format: Format) {
    this.program = this.link(format.shader);
    this.codes = this.texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8UI, 256, 1, 0, gl.RGBA_INTEGER, gl.UNSIGNED_BYTE, codeTable());
    this.plain = gl.createSampler()!;
    gl.samplerParameteri(this.plain, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.samplerParameteri(this.plain, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    this.vao = gl.createVertexArray()!;
    this.frame = gl.createFramebuffer()!;
  }

  /** a texture bound for setting up, with the state Pixi leaves behind out of the way */
  private texture(): WebGLTexture {
    const { gl } = this, t = gl.createTexture()!;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
    return t;
  }

  private link(fragment: string): WebGLProgram {
    const { gl } = this, program = gl.createProgram()!;
    for (const [type, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]] as const) {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      gl.attachShader(program, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error('press shader');
    gl.useProgram(program);
    for (const [i, name] of ['page', 'codes'].entries()) gl.uniform1i(gl.getUniformLocation(program, name), i);
    return program;
  }

  /** draws one full target with `program`, reading `from` */
  private draw(program: WebGLProgram, from: WebGLTexture, to: WebGLTexture, w: number, h: number): void {
    const { gl } = this;
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.frame);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, to, 0);
    for (const flag of [gl.BLEND, gl.SCISSOR_TEST, gl.DEPTH_TEST, gl.STENCIL_TEST, gl.CULL_FACE]) gl.disable(flag);
    gl.colorMask(true, true, true, true);
    gl.viewport(0, 0, w, h);
    gl.useProgram(program);
    gl.bindVertexArray(this.vao);
    for (const [unit, t] of [this.codes, from].entries()) {
      const at = 1 - unit; // the page last: unit 0 stays the active one
      gl.activeTexture(gl.TEXTURE0 + at);
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.bindSampler(at, this.plain);
    }
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  /** The same picture in the card's own format. Width and height are multiples of four. Throws when the card refuses. */
  press(from: WebGLTexture, width: number, height: number): WebGLTexture {
    const { gl } = this, w = width / 4, h = height / 4, bytes = width * height;
    if (w > this.room.w || h > this.room.h) {
      if (this.blocks) gl.deleteTexture(this.blocks);
      this.room = { ...this.room, w: Math.max(w, this.room.w), h: Math.max(h, this.room.h) };
      this.blocks = this.texture();
      gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32UI, this.room.w, this.room.h);
    }
    if (bytes > this.room.bytes) {
      this.pixels ??= gl.createBuffer()!;
      gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pixels);
      gl.bufferData(gl.PIXEL_PACK_BUFFER, this.room.bytes = bytes, gl.STREAM_COPY);
    }
    this.draw(this.program, from, this.blocks!, w, h);
    gl.pixelStorei(gl.PACK_ALIGNMENT, 4);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, this.pixels);
    gl.readPixels(0, 0, w, h, gl.RGBA_INTEGER, gl.UNSIGNED_INT, 0);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    const out = this.texture();
    gl.texStorage2D(gl.TEXTURE_2D, 1, this.format.id, width, height);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, this.pixels);
    gl.compressedTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, width, height, this.format.id, bytes, 0);
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER, null);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    if (gl.getError()) { gl.deleteTexture(out); throw new Error('press refused'); }
    return out;
  }

  /** plain pixels of a pressed picture (tests, and the check below) */
  read(from: WebGLTexture, width: number, height: number): Uint8Array {
    const { gl } = this, program = this.link(BACK), to = this.texture(), out = new Uint8Array(width * height * 4);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, width, height);
    this.draw(program, from, to, width, height);
    gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, out);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.deleteTexture(to);
    gl.deleteProgram(program);
    return out;
  }

  /** upload, press and read a small picture of glows, edges and clear corners */
  private proves(): boolean {
    const { gl } = this, size = 16, plain = testPicture(size), from = this.texture();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, size, size, 0, gl.RGBA, gl.UNSIGNED_BYTE, plain);
    const pressed = this.press(from, size, size), back = this.read(pressed, size, size);
    gl.deleteTexture(from);
    gl.deleteTexture(pressed);
    return !gl.getError() && back.every((v, i) => plain[i | 3] ? Math.abs(v - plain[i]) <= TOLERANCE : v === 0);
  }

  destroy(): void {
    const { gl } = this;
    gl.deleteProgram(this.program);
    gl.deleteTexture(this.codes);
    gl.deleteTexture(this.blocks);
    gl.deleteBuffer(this.pixels);
    gl.deleteSampler(this.plain);
    gl.deleteVertexArray(this.vao);
    gl.deleteFramebuffer(this.frame);
  }
}

/** A round golden glow that ends inside the picture, over a clear ground (premultiplied, like the strips). */
export function testPicture(size: number): Uint8Array {
  const out = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const a = Math.max(0, 1 - Math.hypot(x - size * .4, y - size * .45) / (size * .5)), i = (y * size + x) * 4;
    out.set([255 * a, 200 * a, 90 * a, 255 * a].map(Math.round), i);
    if (!out[i + 3]) out.fill(0, i, i + 4);
  }
  return out;
}
