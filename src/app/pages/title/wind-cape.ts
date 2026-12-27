// A pinned, damped spring mesh. Model coordinates are artwork pixels, z points towards the camera.

type Vertex = { x: number; y: number; z: number; ox: number; oy: number; oz: number; u: number; v: number; w: number };
export function windCape(art: HTMLImageElement) {
  const view = document.createElement('canvas');
  view.width = 800;
  view.height = 900;
  const gl = view.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, depth: false });
  if (!gl) return null;
  const dispose = () => gl.getExtension('WEBGL_lose_context')?.loseContext();
  try {
    return { frame: animate(gl, view, art), dispose };
  } catch {
    dispose();
    return null;
  }
}

function animate(gl: WebGLRenderingContext, view: HTMLCanvasElement, art: HTMLImageElement) {
  const program = gl.createProgram()!;
  function shader(kind: number, source: string) {
    const s = gl.createShader(kind)!;
    gl.shaderSource(s, source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s) ?? 'Cannot compile cape shader');
    gl.attachShader(program, s);
  }
  shader(
    gl.VERTEX_SHADER,
    `
  attribute vec3 pos;attribute vec2 tx;
  varying vec2 uv;varying float shade;
  void main(){
    uv=tx;
    float d=1.-pos.z/2800.;
    vec2 P=(pos.xy-vec2(507.,373.))/d+vec2(507.,373.);
    gl_Position=vec4(P/vec2(591.,-665.)+vec2(-1.,1.),0.,1.);
    shade=pos.z*.003;
  }`,
  );
  shader(
    gl.FRAGMENT_SHADER,
    `
  precision mediump float;
  uniform sampler2D image;
  varying vec2 uv;varying float shade;
  void main(){
    vec4 c=texture2D(image,uv);
    gl_FragColor=vec4(c.rgb*(1.+shade),c.a);
  }`,
  );
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error('Cannot link cape shaders');
  gl.useProgram(program);
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, art);
  for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  const nodes: Vertex[] = [],
    indices: number[] = [],
    edges: [Vertex, Vertex, number, number][] = [],
    cols = 32,
    rows = 19;
  const ys = [0, 100, 130, 165, 192, 217, 246, 279, 310, 350, 385, 423, 462, 490, 517, 546, 585, 651, 732, 1330];
  // The hem and the outside corner have freedom to move. The shoulder, belt, silhouette of the legs and ground stay pinned.
  for (let j = 0; j <= rows; j++)
    for (let i = 0; i <= cols; i++) {
      const x = i < 30 ? i * 20 : i === 30 ? 620 : i === 31 ? 900 : 1182,
        y = ys[j],
        n = nodes.length;
      const f =
        Math.min(1, Math.max(0, ((y > 455 ? 450 : 565) - x) / 305)) * Math.min(1, Math.max(0, (732 - y) / 130)) * Math.min(1, y / 137);
      const a = { x, y, z: 0, ox: x, oy: y, oz: 0, u: x, v: y, w: f * f * (3 - 2 * f) };
      nodes.push(a);
      const link = (k: number, stiff: number) => {
        const b = nodes[k];
        if (a.w + b.w > 0) edges.push([a, b, Math.hypot(x - b.u, y - b.v), stiff / (a.w + b.w)]);
      };
      if (i) link(n - 1, 0.68);
      if (j) link(n - cols - 1, 0.6);
      if (i && j) {
        const m = n - cols - 2;
        indices.push(m, m + 1, n, m, n, n - 1);
        link(m, 0.2);
      }
    }
  const ib = gl.createBuffer();
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);
  const data = new Float32Array(nodes.length * 5);
  const vb = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, vb);
  for (const [name, size, offset] of [
    ['pos', 3, 0],
    ['tx', 2, 12],
  ] as const) {
    const k = gl.getAttribLocation(program, name);
    gl.enableVertexAttribArray(k);
    gl.vertexAttribPointer(k, size, gl.FLOAT, false, 20, offset);
  }
  function step(t: number) {
    const wind = 0.82 + 0.25 * Math.sin(1.71 * t) + 0.14 * Math.cos(3.7 * t);
    for (const n of nodes)
      if (n.w) {
        const { x, y, z, u, v, w } = n;
        const phase = t * 4.4 + u * 0.012 + v * 0.004;
        const gust = wind * (Math.sin(phase) + 0.31 * Math.sin(phase * 1.69));
        n.x += 0.89 * (x - n.ox) + 0.11 * (u - x) + 0.35 * w;
        n.y += 0.87 * (y - n.oy) + 0.062 * (v - y) + w * (2.9 * gust - 0.58 + 0.23 * Math.cos(t * 2.2));
        n.z += 0.9 * (z - n.oz) - z * 0.066 + 3.25 * w * wind * Math.cos(phase + v * 0.006);
        n.ox = x;
        n.oy = y;
        n.oz = z;
      }
    for (let k = 0; k < 2; k++)
      for (const [a, b, r, s] of edges) {
        const dx = a.x - b.x,
          dy = a.y - b.y,
          dz = a.z - b.z;
        const d = s * (1 - r / Math.sqrt(dx * dx + dy * dy + dz * dz));
        a.x -= dx * d * a.w;
        a.y -= dy * d * a.w;
        a.z -= dz * d * a.w;
        b.x += dx * d * b.w;
        b.y += dy * d * b.w;
        b.z += dz * d * b.w;
      }
  }
  let last = -0.4;
  return (t: number) => {
    if (gl.isContextLost()) return art;
    if (last < t - 0.45 || last > t) last = t - 0.4;
    while (last + 1 / 60 <= t) {
      last += 1 / 60;
      step(last);
    }
    let i = 0;
    for (const n of nodes) {
      data[i++] = n.x;
      data[i++] = n.y;
      data[i++] = n.z;
      data[i++] = n.u / 1182;
      data[i++] = n.v / 1330;
    }
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
    gl.drawElements(gl.TRIANGLES, indices.length, gl.UNSIGNED_SHORT, 0);
    return view;
  };
}
