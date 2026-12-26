// One lighting model for the whole street. Every material can answer two questions:
//   uInk = 0  what does it look like now          -> colour
//   uInk = 1  what would you need to draw it      -> normal+id, depth+tone+red+past
// so the drawing on the sheet is made from the same objects, four seconds later.

export const U = {                       // shared by every material on the street
  uT: { value: 0 }, uInk: { value: 0 }, uCam: { value: null },
  uSign: { value: new Float32Array(48).fill(1) },     // brightness per sign
  uOn: { value: new Float32Array(24).fill(1) },       // how lit each 5 m of street is
  uTex: { value: null }, uLmOn: { value: null }, uLmOff: { value: null },
  uProbeOn: { value: null }, uProbeOff: { value: null },
  uMirror: { value: null }, uMirrorVP: { value: null }, uMirrorOn: { value: 1 },
  uFog: { value: null }, uKey: { value: .40 }, uWet: { value: 1 }, uRain: { value: 1 }, uBeat: { value: 0 },
};

export const HEAD = /* glsl */`precision highp float; precision highp int; precision highp sampler2DArray;
uniform float uT, uInk, uBeat, uKey; uniform vec3 uCam; uniform float uSign[48]; uniform float uOn[24]; uniform vec3 uFog;
float lit(float z){ float k = clamp((-z + 5.) / 5., 0., 22.); int i = int(k); return mix(uOn[i], uOn[i+1], fract(k)); }
float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
`;
const VHEAD = HEAD + /* glsl */`
uniform mat4 projectionMatrix, viewMatrix, modelMatrix;
in vec3 position; in vec2 nor; in vec2 uv; in vec2 uv1; in vec4 col; in vec2 ks;
uniform vec4 uUv;
vec3 oct(vec2 e){ vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return normalize(n); }
`;
const FHEAD = HEAD + /* glsl */`
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
const vec3 LUM = vec3(.2126, .7152, .0722);
vec3 haze(vec3 c, vec3 w){ float d = distance(w, uCam); float k = 1. - exp(-d * .0085); return mix(c, uFog * (.35 + .65 * lit(w.z)) * (1. + .5 * uBeat), k * .8); }
void ink(vec3 n, float id, vec3 w, float tone, float red, float past){ o0 = vec4(n * .5 + .5, id); o1 = vec4(distance(w, uCam), tone, red, past); }
`;

// ---------------------------------------------------------------- the street itself
export const wallsVert = VHEAD + /* glsl */`
out vec3 vW, vN; out vec2 vUv, vLm; out vec4 vC; flat out float vK; flat out float vS;
void main(){ vW = position; vN = oct(nor); vUv = uUv.xy + uv * uUv.zw; vLm = uv1; vC = col; vK = ks.x; vS = uSign[int(ks.y)];
  gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`;
export const wallsFrag = FHEAD + /* glsl */`
uniform sampler2DArray uTex; uniform sampler2D uLmOn, uLmOff; uniform float uHasLm;
in vec3 vW, vN; in vec2 vUv, vLm; in vec4 vC; flat in float vK; flat in float vS;
vec3 light(){ vec3 a = texture(uLmOn, vLm).rgb, b = texture(uLmOff, vLm).rgb; a *= a; b *= b; return mix(b * b * 2., a * a * 16. * uKey, lit(vW.z)); }
void main(){
  vec4 t = texture(uTex, vec3(vUv, vK)); vec3 alb = t.rgb * vC.rgb; float e = vC.a * 8.;
  if (uInk > .5) { ink(normalize(vN), vK / 32. + vC.r * .013, vW, mix(dot(alb, LUM), pow(dot(t.rgb, LUM), .6), step(.05, e)) * mix(.0, 1., min(1., lit(vW.z))), vS > 1.5 && e > .3 ? 1. : 0., 0.); return; }
  vec3 c = uHasLm > .5 ? alb * light() : vec3(0.);
  // rain runs down everything upright: darker, and it catches the light at a slant
  float up = abs(vN.y); vec3 V = normalize(uCam - vW);
  if (up < .3 && uHasLm > .5) { float h = vW.z + vW.x, s = noise(vec2(h * 6., vW.y * .5 + uT * .22)); float stain = noise(vec2(h * 1.3, vW.y * .16)) * .65 + noise(vec2(h * 3.7 + 9., vW.y * .3)) * .35; c *= (.62 + .62 * smoothstep(.18, .75, stain)) * (.93 + .1 * s); c += light() * pow(clamp(1. - dot(normalize(vN), V), 0., 1.), 5.) * .10 * s; }
  c += alb * e * vS * 1.35;
  o0 = vec4(haze(c, vW), 1.); o1 = vec4(0.);
}`;

export const neonVert = VHEAD + /* glsl */`
out vec3 vW, vN; out vec4 vC; flat out float vS;
void main(){ vW = position; vN = oct(nor); vC = col; vS = uSign[int(ks.y)]; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }`;
export const neonFrag = FHEAD + /* glsl */`
in vec3 vW, vN; in vec4 vC; flat in float vS;
void main(){
  if (uInk > .5) { float s = abs(vS); if (s < .2) discard; ink(normalize(vN), .9, vW, 1., s > 1.5 ? 1. : 0., 0.); return; }
  float f = max(dot(normalize(vN), normalize(uCam - vW)), 0.);
  vec3 glass = vC.rgb * .05 + .03; vec3 hot = mix(vC.rgb, vec3(1.), .22 + .30 * f * f);
  o0 = vec4(haze(glass + hot * vC.rgb * vS * (5.2 + 2.6 * f), vW), 1.); o1 = vec4(0.);
}`;

// ---------------------------------------------------------------- wet ground: baked light under a live mirror
export const groundVert = wallsVert;
export const groundFrag = FHEAD + /* glsl */`
uniform sampler2DArray uTex; uniform sampler2D uLmOn, uLmOff, uMirror; uniform mat4 uMirrorVP; uniform float uMirrorOn, uRain, uWet;
in vec3 vW, vN; in vec2 vUv, vLm; in vec4 vC; flat in float vK; flat in float vS;
vec2 drops(vec2 p, float t){ vec2 r = vec2(0.);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { vec2 c = floor(p) + vec2(i, j); float h = hash(c), ph = fract(t * (.7 + h * .6) + h * 17.);
    vec2 o = c + .5 + .42 * (vec2(hash(c + 3.7 + floor(t * (.7 + h * .6) + h * 17.)), hash(c + 9.1 + floor(t * (.7 + h * .6) + h * 17.))) - .5) * 2. - p; float d = length(o);
    float w = sin(38. * (d - ph * .75)) * smoothstep(.11, .0, abs(d - ph * .75)) * (1. - ph) * (1. - ph); r += o / max(d, 1e-3) * w; }
  return r; }
void main(){
  vec3 t = texture(uTex, vec3(vUv, vK)).rgb; vec3 alb = t * vC.rgb;
  vec3 a = texture(uLmOn, vLm).rgb, b = texture(uLmOff, vLm).rgb; a *= a; b *= b; vec3 L = mix(b * b * 2., a * a * 16. * uKey, lit(vW.z));
  float camber = vW.y < .1 ? smoothstep(1.6, 3.3, abs(vW.x)) * .55 : 0.;
  float n = noise(vW.xz * vec2(.55, .38)) * .62 + noise(vW.xz * 2.1) * .28 + noise(vW.xz * 9.) * .10;
  float pud = smoothstep(.52, .60, n + camber * .30 - (vW.y > .1 ? .10 : 0.)) * uWet;
  if (vW.z > .0) pud = 0.;
  if (uInk > .5) { ink(vN, vK / 32. + pud * .02 + vC.r * .01, vW, .55 * dot(alb, LUM) + .25, 0., 0.); return; }
  float d = distance(vW, uCam), near = exp(-d * .11);
  vec2 rip = (drops(vW.xz * 3.1, uT) + .6 * drops(vW.xz * 5.3 + 7., uT * 1.2)) * uRain * near;
  float grain = dot(t, LUM); vec2 rough = (vec2(noise(vW.xz * 34.), noise(vW.xz * 31. + 40.)) - .5) * near;
  vec3 V = normalize(uCam - vW); float ndv = clamp(V.y, .02, 1.);
  float F = .035 + .965 * pow(1. - ndv, 5.);
  vec4 m = uMirrorVP * vec4(vW.x, .0, vW.z, 1.); vec2 muv = m.xy / m.w * .5 + .5;
  float wetF = mix(.22 + .55 * uWet, 1., pud);
  vec2 off = mix(rough * .030 + rip * .010, rip * .034, pud);
  float spread = mix(.060, .004, pud) / (1. + d * .04); vec3 R = vec3(0.); float W = 0.; float j = hash(gl_FragCoord.xy + fract(uT) * 61.) - .5;
  for (int i = 0; i < 6; i++) { float k = (float(i) + j) / 5. * 2. - 1.; float w = 1. - .7 * abs(k); vec2 q = muv + off + vec2(k * spread * .16, k * spread);
    R += textureLod(uMirror, clamp(q, .002, .998), mix(2.5, .4, pud)).rgb * w; W += w; }
  R /= W;
  vec3 c = alb * L * mix(.62, .26, pud) * (vW.z > .0 ? 1.4 : 1.);
  float gl = mix(.10 + .90 * F, .16 + 1.05 * F, pud) * wetF * mix(.75 + .5 * grain, 1., pud) * 1.75;
  if (vW.z > .0) gl *= .12;
  c += R * gl * uMirrorOn; c += L * dot(rip, vec2(.5, .3)) * .10 * mix(.3, 1., pud);
  o0 = vec4(haze(c, vW), 1.); o1 = vec4(0.);
}`;

// ---------------------------------------------------------------- things that move
export const PROBE = /* glsl */`
uniform sampler2D uProbeOn, uProbeOff;
vec3 row(sampler2D s, float u, float lane, float d, float k){ vec3 c = texture(s, vec2(u, (lane * 5. + d + .5) / 25.)).rgb; c *= c; return c * c * k; }
vec3 cube(sampler2D s, float u, float lane, vec3 n, float k){ vec3 q = n * n;
  return row(s, u, lane, n.x > 0. ? 0. : 1., k) * q.x + row(s, u, lane, n.z < 0. ? 2. : 3., k) * q.z + row(s, u, lane, 4., k) * (n.y > 0. ? q.y : q.y * .25); }
vec3 probe(vec3 w, vec3 n){ float u = clamp((-w.z + 6.) / 110., .003, .997); float l = clamp((w.x + 5.) / 2.5, 0., 4.); float a = floor(min(l, 3.)), f = l - a; float on = lit(w.z);
  vec3 A = mix(cube(uProbeOn, u, a, n, 16.), cube(uProbeOn, u, a + 1., n, 16.), f), B = mix(cube(uProbeOff, u, a, n, 2.), cube(uProbeOff, u, a + 1., n, 2.), f);
  return mix(B, A * uKey * 1.25, on); }
vec3 rot(vec4 q, vec3 v){ return v + 2. * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
`;
// instanced: iP = position + scale, iQ = quaternion, iC = tint + kind of disguise, iF = red, past, hide, emit
export const propVert = VHEAD + PROBE + /* glsl */`
in vec4 iP, iQ, iC, iF; out vec3 vW, vN, vL; out vec2 vUv; out vec4 vC, vF; flat out float vK; flat out float vId;
void main(){ vec3 l = position * iP.w; l.xz *= iC.w; l.y -= (1. - iC.w) * length(position.xz) * .9; vec3 p = rot(iQ, l) + iP.xyz; vW = p; vN = rot(iQ, oct(nor)); vL = probe(p, normalize(vN)); vUv = uUv.xy + uv * uUv.zw;
  vC = vec4(col.rgb * iC.rgb, col.a * 8. * iF.w); vF = iF; vK = ks.x; vId = fract(float(gl_InstanceID) * .37 + .11);
  gl_Position = iF.z > .5 ? vec4(2., 2., 2., 1.) : projectionMatrix * viewMatrix * vec4(p, 1.); }`;
export const propFrag = FHEAD + /* glsl */`
uniform sampler2DArray uTex; uniform float uGloss;
in vec3 vW, vN, vL; in vec2 vUv; in vec4 vC, vF; flat in float vK; flat in float vId;
void main(){ vec3 alb = vC.rgb * (vK > .5 ? texture(uTex, vec3(vUv, vK)).rgb : vec3(1.)); vec3 n = normalize(vN), V = normalize(uCam - vW);
  if (uInk > .5) { ink(n, vId, vW, dot(alb, LUM), vF.x, vF.y); return; }
  float fr = pow(clamp(1. - dot(n, V), 0., 1.), 4.); vec3 r = reflect(-V, n);
  // a street full of signs, as seen in a wet coat, a tram or a cat: bands of whatever is lighting this spot
  float bands = pow(noise(vec2(r.z * 4.2 + vW.z * .5, r.y * 2.6 + r.x)), 3.) * 5. + smoothstep(.55, .95, r.y) * 1.4; vec3 env = vL * bands; float metal = uGloss > .55 ? 1. : 0.;
  vec3 c = alb * vL * mix(1.15, .75, metal) + env * mix(vec3(.05 + fr), alb * 1.6 + fr * .5, metal) * uGloss + vL * fr * .3 + alb * vC.a * 1.4;
  o0 = vec4(haze(c, vW), 1.); o1 = vec4(0.); }`;

// People. One skeleton for everybody (tools/blender/people.py builds round it, js/people.js poses it), measured in metres
// for somebody 1.70 tall, left is +x, facing +z. aP = position + part, aN = normal + two weights, aC = shade + what it is made of.
// iP = place + heading, iA = top + size, iB = bottom + skin, iF = red (or -1, past), lamplight, who, accessories,
// jL jR = left and right arm, jT = trunk, jH = head, all turns; jA = right leg (hip, knee, foot) + left elbow, jB = left leg + right elbow,
// jC = size of the head, swing of what hangs from the hands (across, along), pattern of the cloth
export const BONE = { hip: .905, knee: .490, ankle: .085, spine: .98, neck: 1.470, sho: [.172, 1.372], up: .275, fore: .245, grip: .062, out: 22 * Math.PI / 180 };
export const personVert = HEAD + /* glsl */`uniform mat4 projectionMatrix, viewMatrix;
in vec4 aP, aN, aC, iP, iA, iB, iF, jL, jR, jT, jH, jA, jB, jC; out vec3 vW, vN, vL, vR; out vec4 vC, vF; flat out float vId; flat out vec4 vM; out vec4 vS;
vec3 oct(vec2 e){ vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return normalize(n); }
` + PROBE + /* glsl */`
vec2 turn(vec2 q, float a){ float c = cos(a), s = sin(a); return vec2(q.x * c + q.y * s, q.y * c - q.x * s); }          // (y, z): positive swings what hangs down forward
vec3 about(vec3 k, float a, vec3 v){ float c = cos(a); return v * c + cross(k, v) * sin(a) + k * dot(k, v) * (1. - c); }
vec4 part(vec4 q, float w){ return normalize(vec4(q.xyz * w, mix(1., q.w, w))); }
const vec3 ACCENT[8] = vec3[8](vec3(.045,.045,.050), vec3(.34,.045,.035), vec3(.055,.085,.17), vec3(.40,.33,.22), vec3(.07,.13,.10), vec3(.50,.49,.46), vec3(.42,.24,.05), vec3(.16,.08,.05));
const vec3 HAIR[4] = vec3[4](vec3(.026,.021,.020), vec3(.060,.034,.022), vec3(.17,.165,.165), vec3(.40,.39,.38));
void main(){ vec3 p = aP.xyz, n = oct(aN.xy); int b = int(aP.w + .5), m = int(aC.a * 255. + .5), bits = int(iF.w + .5); float w1 = aN.z, w2 = aN.w; vec3 rest = p;
  bool gone = (b == 6 && (bits & 1) == 0) || (b == 7 && (bits & 2) == 0) || (b == 8 && (bits & 4) == 0) || (b == 9 && (bits & 8) == 0);
  if (b == 1 || b == 2) { vec3 J = b == 1 ? jA.xyz : jB.xyz; float k = min(w2 * 2., 1.), f = max(w2 * 2. - 1., 0.); vec2 q = p.yz;
    if (f > 0.) q = turn(q - vec2(${BONE.ankle}, 0.), J.z * f) + vec2(${BONE.ankle}, 0.);
    q = turn(q - vec2(${BONE.knee}, 0.), -J.y * k) + vec2(${BONE.knee}, 0.); p.yz = turn(q - vec2(${BONE.hip}, 0.), J.x * w1) + vec2(${BONE.hip}, 0.); n.yz = turn(n.yz, J.x * w1 - J.y * k + J.z * f); }
  else if (b == 0 && w2 > 0.) {                          // cloth over two moving legs: in front it goes with the foremost, behind with the hindmost
    float l = jB.x, r = jA.x, f = clamp(p.z / .11, -1., 1.), a = mix(r, l, clamp(p.x / .16, -.5, .5) + .5); a = f > 0. ? mix(a, max(l, r), f) : mix(a, min(l - jB.y * .30, r - jA.y * .30), -f); a *= w2; p.yz = turn(p.yz - vec2(${BONE.hip}, 0.), a) + vec2(${BONE.hip}, 0.); n.yz = turn(n.yz, a * .8); }
  else if ((b >= 3 && b <= 4) || (b >= 6 && b <= 8)) { bool L = b == 3 || b == 6; float x = L ? 1. : -1., e = L ? jA.w : jB.w; vec4 q = L ? jL : jR; vec3 S = vec3(x * ${BONE.sho[0]}, ${BONE.sho[1]}, 0.), d = vec3(x * ${Math.sin(BONE.out).toFixed(5)}, ${(-Math.cos(BONE.out)).toFixed(5)}, 0.), k = vec3(d.y, -d.x, 0.), E = S + d * ${BONE.up};
    if (b == 6 || b == 7) { vec3 H = S + d * ${(BONE.up + BONE.fore + BONE.grip).toFixed(4)}, h = rot(q, about(k, e, H - E) + E - S) + S; vec3 o = p - H, N = vec3(0., ${BONE.spine}, 0.); o.xz -= o.y * jC.yz; p = rot(jT, h - N) + N + o; }        // it hangs straight down from wherever the hand is
    else { p = about(k, e * w2, p - E) + E; q = part(q, w1); p = rot(q, p - S) + S; n = rot(q, about(k, e * w2, n)); } }
  else if (b == 5 || b == 9) { vec4 q = part(jH, w1); vec3 N = vec3(0., ${BONE.neck}, 0.); p = rot(q, (p - N) * mix(1., jC.x, w1)) + N; n = rot(q, n); w1 = 1.; }
  if (b == 0 || (b >= 3 && b != 6 && b != 7)) { vec4 q = part(jT, b == 0 ? w1 : 1.); vec3 N = vec3(0., ${BONE.spine}, 0.); p = rot(q, p - N) + N; n = rot(q, n); }
  float c = cos(iP.w), s = sin(iP.w); p *= iA.w; p = vec3(p.x * c + p.z * s, p.y, p.z * c - p.x * s) + iP.xyz; n = normalize(vec3(n.x * c + n.z * s, n.y, n.z * c - n.x * s));
  // skin: from porcelain to a life outdoors
  vec3 skin = mix(vec3(.60, .41, .315), vec3(.33, .195, .125), iB.w); int h = (bits >> 4) & 3, g = (bits >> 6) & 7;
  bool top = m == 1 || m >= 8; vec3 alb = top || m == 6 ? iA.rgb : m == 2 ? iB.rgb : m == 3 ? skin : m == 4 ? HAIR[h] : m == 5 ? ACCENT[g] : vec3(1.);
  vW = p; vN = n; vR = rest; vC = vec4(aC.rgb * alb, m == 7 ? 1. : 0.); vF = iF; vId = fract(iF.z * .29 + float(m) * .043 + .07); vL = uInk > .5 ? vec3(0.) : probe(p, n);
  // shine of it, how much light comes through, pattern, whether it goes round an arm; skin and the cut of what shows it
  vM = vec4(m == 6 ? .75 : m == 4 ? .32 : m == 3 ? .20 : .10, m == 6 ? .55 : m == 3 ? .18 : top ? .10 : 0., top ? jC.w : 0., b == 3 || b == 4 ? 1. : 0.); vS = vec4(skin * aC.rgb, b == 0 && m >= 8 ? float(m) - 7. : 0.);
  gl_Position = gone ? vec4(2., 2., 2., 1.) : projectionMatrix * viewMatrix * vec4(p, 1.); }`;
export const personFrag = FHEAD + /* glsl */`
in vec3 vW, vN, vL, vR; in vec4 vC, vF; flat in float vId; flat in vec4 vM; in vec4 vS;
// woven or printed: 1 stripes round, 2 a check, 3 small flowers, 4 pinstripe, 5 dots
vec3 cloth(vec3 c, vec3 r, float k, float arm){ vec2 q = vec2(arm > .5 ? atan(abs(r.x) - .172 - (1.372 - r.y) * .404, r.z) * .062 : atan(r.x, r.z) * .165, r.y); vec3 pale = mix(c, vec3(.52, .50, .46), .72), deep = c * .30;
  if (k < 1.5) return mix(c, dot(c, LUM) > .2 ? vec3(.055, .065, .11) : pale, smoothstep(.42, .5, abs(fract(q.y * 15.) - .5)) * step(abs(r.x), .3));
  if (k < 2.5) { vec2 g = smoothstep(.30, .34, abs(fract(q * 13.) - .5)); return mix(mix(c, deep, .45 * g.x), pale, .5 * g.y); }
  if (k < 3.5) { vec2 g = q * 23., i = floor(g); vec2 o = vec2(hash(i), hash(i + 7.)) * .5 + .25; float d = length(fract(g) - o), h = hash(i + 3.); return mix(c, h < .4 ? vec3(.50, .46, .40) : h < .7 ? vec3(.40, .07, .09) : vec3(.10, .20, .14), step(.25, h) * smoothstep(.27, .20, d)); }
  if (k < 4.5) return mix(c, vec3(.10, .13, .22), .55 * smoothstep(.40, .48, abs(fract(q.x * 48.) - .5)));
  vec2 g = q * 26.; g.x += .5 * floor(mod(g.y, 2.)); return mix(c, vec3(.55, .53, .48), smoothstep(.24, .17, length(fract(g) - .5))); }
// how far inside the cloth, in metres: a scooped dress, a singlet, a blouse open at the neck
float cut(vec3 r, float k){ float x = abs(r.x), up = r.y - 1.432, f = step(0., r.z);
  if (k > 2.5) return min(1.445 - r.y, f > .5 ? (1.368 + x * 1.25 - r.y) * .62 : 1.);
  vec2 e = k < 1.5 ? vec2(.086, mix(.050, .108, f)) : vec2(.066, mix(.075, .140, f)); float neck = up > 0. ? x - e.x : (length(vec2(x, up) / e) - 1.) * min(e.x, e.y);
  return min(neck, k < 1.5 ? .121 + .40 * max(0., 1.385 - r.y) - x : .097 + .95 * max(0., 1.300 - r.y) - x); }
void main(){ vec3 alb = vC.rgb, n = normalize(vN), V = normalize(uCam - vW); float d = distance(vW, uCam), bare = 0., hem = 0.;
  if (vS.w > .5) { float c = cut(vR, vS.w), w = fwidth(c) * .7 + 1e-5; bare = smoothstep(w, -w, c); hem = (1. - bare) * smoothstep(.009 + w, .009 - w, c); }
  if (uInk > .5) { alb = mix(alb * (1. - .5 * hem), vS.rgb, bare); ink(n, vId + .021 * step(.5, bare), vW, dot(alb, LUM) * 1.25, max(vF.x, 0.), max(-vF.x, 0.)); return; }
  if (vM.z > .5) alb = mix(cloth(alb, vR, vM.z, vM.w), alb, smoothstep(9., 17., d));
  alb = mix(alb * (1. - .28 * hem), vS.rgb, bare);
  float fr = pow(clamp(1. - dot(n, V), 0., 1.), 4.) * smoothstep(-.8, .1, n.y); vec3 r = reflect(-V, n), L = vL;      // no sheen under a chin
  // under the lamps of a tram the street counts for less: warm, from above, and less of it lower down
  float lamp = vF.y; L = mix(L, L * .30 + vec3(1., .80, .50) * (.10 + .30 * max(0., n.y * .6 + .5) + .07 * max(0., dot(n, V))), lamp);
  float bands = pow(noise(vec2(r.z * 4.2 + vW.z * .5, r.y * 2.6 + r.x)), 3.) * 5. + smoothstep(.55, .95, r.y) * 1.4;
  vec3 c = alb * L * 1.18 + L * bands * (.05 + fr) * vM.x + L * fr * (.16 + .4 * vM.y) + alb * L.brg * vec3(.9, .55, .5) * vM.y * .5 * pow(1. - abs(dot(n, V)), 2.) + vC.rgb * vC.a * 2.2;
  o0 = vec4(haze(c, vW), 1.); o1 = vec4(0.); }`;

// soft contact shadows, one quad per thing
export const blobVert = HEAD + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; in vec3 position; in vec4 iB; out vec2 q; out float a;
void main(){ q = position.xz * 2.; a = iB.w; vec3 p = vec3(iB.x, iB.y, iB.z) + vec3(position.x, 0., position.z) * abs(iB.w); a = clamp(iB.w, 0., 1.); gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`;
export const blobFrag = FHEAD + /* glsl */`in vec2 q; in float a; void main(){ if (uInk > .5) discard; float d = dot(q, q); o0 = vec4(0., 0., 0., .62 * smoothstep(1., 0., d)); o1 = vec4(0.); }`;

// rain, lit by whatever it is falling past
export const rainVert = HEAD + PROBE + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; uniform float uRain; uniform vec4 uDry; in vec3 position; in vec4 iR; out vec3 vL; out float v;
void main(){ vec3 box = vec3(14., 11., 26.); vec3 fwd = -vec3(viewMatrix[0][2], 0., viewMatrix[2][2]); vec3 c = uCam + fwd * 11.;
  vec3 p = iR.xyz * box; p.y -= uT * (9.5 + iR.w * 3.); p.x += uT * .5; p.z += uT * .2;
  p = mod(p - c + box * .5, box) + c - box * .5; p.y = mod(iR.y * box.y - uT * (9.5 + iR.w * 3.), box.y);
  float len = .16 + .22 * iR.w; vec3 side = normalize(cross(uCam - p, vec3(0., 1., 0.))); float d = distance(p, uCam);
  vec3 q = p + side * position.x * (.0035 + d * .00060) + vec3(-.05, 1., -.02) * position.y * len;
  float dry = step(4.95, abs(p.x)) * step(p.y, 4.3); dry = max(dry, step(-.2, p.z)); dry = max(dry, step(distance(p.xz, uDry.xy), uDry.z) * step(p.y, uDry.w));
  vL = probe(vec3(clamp(p.x, -4., 4.), 1., p.z), vec3(0., 1., 0.)) * .8 + probe(vec3(clamp(p.x, -4., 4.), 1., p.z), vec3(sign(-p.x), 0., 0.)) * .7 + .004;
  v = (1. - dry) * smoothstep(.8, 2.2, d) * step(iR.w * .999, uRain) ; gl_Position = projectionMatrix * viewMatrix * vec4(q, 1.); if (v < .01) gl_Position = vec4(2., 2., 2., 1.); }`;
export const rainFrag = FHEAD + /* glsl */`in vec3 vL; in float v; void main(){ if (uInk > .5) discard; o0 = vec4(vL * .62 * v, 0.); o1 = vec4(0.); }`;

// glow: a soft card behind each sign, because wet air is never clear
export const haloVert = HEAD + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; in vec3 position; in vec4 iA; in vec4 iK; out vec2 q; out vec3 c;
void main(){ q = position.xy * 2.; float s = uSign[int(iK.w)]; c = iK.rgb * s; vec3 r = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), u = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
  float d = distance(iA.xyz, uCam); c *= smoothstep(1.5, 9., d) * exp(-d * .012); gl_Position = projectionMatrix * viewMatrix * vec4(iA.xyz + (r * position.x + u * position.y) * iA.w, 1.); }`;
export const haloFrag = FHEAD + /* glsl */`in vec2 q; in vec3 c; void main(){ if (uInk > .5) discard; float d = 1. - min(1., length(q)); o0 = vec4(c * d * d * d * .26 * (1. + uBeat * 1.4), 0.); o1 = vec4(0.); }`;

export const skyVert = HEAD + /* glsl */`uniform mat4 projectionMatrix, viewMatrix; in vec3 position; out vec3 d; void main(){ d = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }`;
export const skyFrag = FHEAD + /* glsl */`in vec3 d; void main(){ vec3 n = normalize(d); if (uInk > .5) { o0 = vec4(.5, .5, .5, 0.); o1 = vec4(400., 1., 0., 0.); return; }
  float h = max(n.y, 0.), c = noise(n.xz / (h + .25) * 1.4 + uT * .01) * .6 + noise(n.xz / (h + .25) * 3.7 - uT * .013) * .4;
  vec3 s = mix(uFog * 1.15, vec3(.012, .012, .024), smoothstep(0., .75, h)) * (.55 + .75 * c); o0 = vec4(s * (.4 + .6 * uOn[6]), 1.); o1 = vec4(0.); }`;
