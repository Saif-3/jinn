/* Jinn's living scene: the room, the streams and the Orb, drawn in one WebGL layer.

   Streams of light come in from both sides, pass through the glass and spiral into the
   core; the particles around the core close into orbits when Jinn works. While only the
   small bar is shown nothing here is drawn at all. */
(() => {
  "use strict";
  const PARTICLES = 9000;
  const STARS = 1100;
  const PER_SIDE = 7;
  const SEGMENTS = 150;
  const MAX_PULSES = 12;

  // Every state has its own body, so it can be told apart without reading a word:
  //   idle    a slow breathing sphere
  //   listen  the ball stays round and turns; in it lies a liquid disc on which his voice runs inward as rings
  //   think   orbits; deep thinking ties itself into a turning knot
  //   tool    a gyroscope: rings that tumble through each other, with lights racing on them
  //   speak   the sphere takes the shape of the voice: low tones at the waist, high at the poles
  // What it knows is part of the body too: every checked note is a star inside the cloud, notes
  // that belong together are joined by a thread, and one that is used for an answer lights up.
  // The more it knows, the further the glass cracks (uCrack); one day it is free (uFree).
  // Other marks: the rim closes and thickens while something private is worked on here
  // (uShield), it opens into two halves while Jinn waits for a yes or no (uAsk), and the core
  // turns towards the pointer while it looks along (uLook).
  // a, b: the two lights. turb: restlessness, spin: turning speed, ring / lens / knot: how much
  // of the cloud takes that form, core: brightness of the centre, flow: speed of the streams,
  // tumble: how fast the rings turn over, race: lights running on the rings.
  // Every state is the same ball, the one at rest: the same water, the same stars in it, the same blue (his wish, 31 Dec 2026). They only move a
  // little faster while something is done. What Jinn does is seen in the eye (glass.js).
  const REST = { a: [0.16, 0.52, 1.0], b: [0.46, 0.46, 1.0], turb: 0.55, spin: 0.16, ring: 0.14, lens: 0, knot: 0, core: 0.62, flow: 0.35, work: 0, tumble: 0.1, race: 0 };
  const STATES = {
    idle: REST, success: REST, error: { ...REST, spin: 0.08, flow: 0.2 },
    wake: { ...REST, core: 0.72, flow: 0.6 }, listen: { ...REST, core: 0.68, flow: 0.5 }, speak: { ...REST, core: 0.76, spin: 0.2, flow: 0.55 },
    easy: { ...REST, spin: 0.3, flow: 0.6 }, normal: { ...REST, spin: 0.36, flow: 0.7 }, hard: { ...REST, spin: 0.44, flow: 0.85 }, tool: { ...REST, spin: 0.4, flow: 0.8 },
  };
  const NUMBERS = Object.keys(STATES.idle).filter((key) => key.length > 1);
  const BANDS = 8;

  const HEAD = `#version 300 es
precision highp float;
uniform vec2 uRes; uniform vec3 uOrb; uniform vec3 uA, uB;
uniform float uTime, uSpin, uFlow, uTurb, uRing, uLens, uKnot, uTumble, uRace, uCore, uWork, uAmp, uVoice, uWave, uUnit, uFree, uCrack, uShield, uAsk; uniform vec2 uLook, uDepth, uTurn; uniform vec4 uGo; // where the Orb goes to, whether it opens instead, and how far it is
uniform float uBand[${BANDS}]; // the sound of whoever is talking, from low to high
// He can take the ball in his hand (pointer or camera) and turn it: x around, y over.
vec3 held(vec3 p) {
  p = vec3(p.x * cos(uTurn.x) + p.z * sin(uTurn.x), p.y, p.z * cos(uTurn.x) - p.x * sin(uTurn.x));
  return vec3(p.x, p.y * cos(uTurn.y) - p.z * sin(uTurn.y), p.y * sin(uTurn.y) + p.z * cos(uTurn.y));
}
float sound(float x) { float f = clamp(x, 0.0, 0.999) * ${(BANDS - 1).toFixed(1)}; int i = int(f); return mix(uBand[i], uBand[i + 1], smoothstep(0.0, 1.0, fract(f))); }
`;
  const PLACE = `
void place(vec2 p) { gl_Position = vec4(p.x / uRes.x * 2.0 - 1.0, 1.0 - p.y / uRes.y * 2.0, 0.0, 1.0); }
`;
  const PROGRAMS = {
    room: [
      `${HEAD}void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`,
      `${HEAD}out vec4 o;
void main() {
  vec2 p = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  float d = length(p - uOrb.xy) / uRes.y;
  vec3 c = mix(vec3(0.048, 0.094, 0.172), vec3(0.010, 0.020, 0.046), smoothstep(0.0, 1.05, d));
  c += (uA * 0.75 + uB * 0.25) * exp(-d * d * 6.0) * (0.045 + 0.04 * uCore + 0.06 * uAmp);
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 200.0;
  o = vec4(c, 1.0);
}`,
    ],
    stars: [
      `${HEAD}${PLACE}layout(location=0) in vec4 s; out float vA;
void main() {
  float depth = 0.25 + s.z * 0.75;
  vec2 p = fract(s.xy + (vec2(uTime * 0.0022, uTime * 0.0007) - uDepth * 0.022) * depth);
  // Near the Orb the stars are drawn a little into its turning.
  vec2 off = p * uRes - uOrb.xy; float pull = exp(-dot(off, off) / (uOrb.z * uOrb.z * 3.2)) * (0.05 + 0.10 * uWork) * depth;
  p = (uOrb.xy + mat2(cos(pull * 3.0), sin(pull * 3.0), -sin(pull * 3.0), cos(pull * 3.0)) * off) / uRes;
  place(p * uRes);
  gl_PointSize = (0.9 + s.z * s.z * 1.7) * uUnit;
  vA = (0.14 + 0.5 * s.z * s.z) * (0.72 + 0.28 * sin(uTime * (0.5 + s.w) + s.w * 40.0));
}`,
      `${HEAD}in float vA; out vec4 o;
void main() { float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.15, d) * vA; o = vec4(vec3(0.78, 0.87, 1.0) * a, 0.0); }`,
    ],
    streams: [
      `${HEAD}${PLACE}layout(location=0) in vec4 s; // along, across, index, side
uniform vec4 uRoom; uniform vec4 uPulse[${MAX_PULSES}];
out vec4 vC; out float vX;
vec2 path(float u) {
  float spread = s.z / ${(PER_SIDE - 1).toFixed(1)} - 0.5;
  float outer = min(u / 0.58, 1.0), inner = max(u - 0.58, 0.0) / 0.42;
  float home = spread * 0.95;
  vec2 way = vec2(s.w * cos(home), sin(home));
  vec2 gate = uOrb.xy + way * uOrb.z;
  vec2 from = vec2(s.w < 0.0 ? uRoom.x : uRoom.y, uRoom.z + uRoom.w * (0.5 + spread * 0.86));
  float reach = gate.x - from.x;
  float t = outer, q = 1.0 - t;
  float sway = sin(uTime * 0.42 + s.z * 1.9 + s.w) * 20.0 + sin(uTime * 0.23 + s.z * 0.7) * 12.0;
  vec2 c1 = from + vec2(reach * 0.45, sway), c2 = gate + way * abs(reach) * 0.42 - vec2(0.0, sway * 0.5);
  vec2 p = q*q*q*from + 3.0*q*q*t*c1 + 3.0*q*t*t*c2 + t*t*t*gate;
  if (inner <= 0.0) return p;
  float angle = home + inner * inner * (2.6 + 0.3 * s.z + 0.35 * sin(uTime * 0.21 + s.z));
  float radius = uOrb.z * mix(1.0, 0.13, inner * (1.6 - 0.6 * inner));
  return uOrb.xy + vec2(s.w * cos(angle), sin(angle) * (1.0 - 0.32 * inner)) * radius;
}
void main() {
  float u = s.x;
  vec2 p = path(u), next = path(min(u + 0.012, 1.0)) - path(max(u - 0.012, 0.0));
  vec2 side = normalize(vec2(-next.y, next.x) + 1e-5);
  float hit = 0.0;
  for (int i = 0; i < ${MAX_PULSES}; i++) {
    if (uPulse[i].x == s.z && uPulse[i].w == s.w) { float x = (u - uPulse[i].y) / 0.05; hit += uPulse[i].z * exp(-x * x); }
  }
  float shimmer = 0.5 + 0.5 * sin(u * 17.0 - uFlow * 5.0 + s.z * 2.3);
  float ends = smoothstep(0.0, 0.3, u) * smoothstep(1.0, 0.82, u);
  float base = ends * (0.10 + 0.20 * shimmer * shimmer + 0.35 * uAmp * shimmer) * (u > 0.58 ? 0.7 : 1.0);
  place(p + side * s.y * (1.5 + 2.6 * hit + 1.2 * uAmp) * uUnit);
  vec3 tint = s.w < 0.0 ? uA : uB;
  vC = vec4(tint * base + mix(tint, vec3(1.0), 0.65) * hit * ends * 1.5, 0.0);
  vX = s.y;
}`,
      `${HEAD}in vec4 vC; in float vX; out vec4 o; void main() { float a = 1.0 - vX * vX; o = vC * a * a; }`,
    ],
    cloud: [
      `${HEAD}${PLACE}layout(location=0) in vec4 s; layout(location=1) in float k; out vec4 vC;
void main() {
  vec3 d = s.xyz;
  float w = uTime * 0.5;
  // Every dot drifts along the surface on its own slow path; the surface itself breathes in long swells.
  float own = s.w * 6.2831853;
  d = normalize(d + 0.055 * vec3(sin(w * 0.9 + own), cos(w * 0.7 + own * 1.7), sin(w * 0.8 + own * 2.3)));
  float n = 0.55 * sin(d.x * 1.9 + w * 0.7 + sin(d.y * 1.6 - w * 0.4)) + 0.30 * sin(d.y * 2.6 - w * 0.6 + d.z * 1.3) + 0.15 * sin(d.z * 4.1 + w * 0.9 + d.x * 2.0);
  float voice = sound(abs(d.y)) * uVoice;
  float r = 0.64 + uTurb * n * 0.12 + (k - 0.5) * 0.045 - 0.05 * uVoice + voice * (0.21 + 0.10 * sin(atan(d.z, d.x) * 6.0 + uTime * 2.2)) + uAmp * 0.05;
  float turn = uSpin * 0.6;
  vec3 ball = vec3(d.x * cos(turn) + d.z * sin(turn), d.y, d.z * cos(turn) - d.x * sin(turn)) * r;
  // Orbits. Their axes keep turning over, so the rings tumble through each other.
  float lane = floor(k * 5.0), way = mod(lane, 2.0) * 2.0 - 1.0;
  float a = s.w * 6.2831853 + uSpin * (1.5 - lane * 0.2) * way;
  float wide = 0.40 + lane * 0.105 + (fract(k * 57.0) - 0.5) * (0.026 + 0.05 * uAmp) + 0.03 * sin(uTime * 1.7 + lane * 1.9) * uWork;
  vec3 q = vec3(cos(a) * wide, (fract(k * 91.0) - 0.5) * 0.024, sin(a) * wide);
  float tx = 0.62 + lane * 0.63 + uTumble * (0.55 + 0.13 * lane) * way, tz = -0.45 + lane * 0.55 + uTumble * (0.36 - 0.05 * lane);
  q = vec3(q.x, q.y * cos(tx) - q.z * sin(tx), q.y * sin(tx) + q.z * cos(tx));
  q = vec3(q.x * cos(tz) - q.y * sin(tz), q.x * sin(tz) + q.y * cos(tz), q.z);
  // A liquid disc, seen from a little above. Rings run inward with his voice.
  float rr = sqrt(fract(k * 17.31)), la = s.w * 6.2831853 + uSpin * 0.35 * (1.2 - rr);
  float ripple = sin(rr * 17.0 + uTime * 6.5) * (0.018 + 0.17 * uAmp) * (0.35 + 0.65 * rr) + sound(1.0 - rr) * 0.16 * sin(la * 3.0 + uTime * 2.0);
  vec3 lens = vec3(cos(la) * rr * 0.86, ripple, sin(la) * rr * 0.86);
  // It leans, and the leaning goes all the way round: a full turn, as a spinning coin before it falls.
  float lt = 0.46 + 0.10 * uAmp, go = uTime * 0.95 + uSpin * 0.5;
  lens = vec3(lens.x, lens.y * cos(lt) + lens.z * sin(lt), lens.z * cos(lt) - lens.y * sin(lt));
  lens = vec3(lens.x * cos(go) + lens.z * sin(go), lens.y, lens.z * cos(go) - lens.x * sin(go));
  lens = vec3(lens.x, lens.y * 0.82 + lens.z * 0.57, lens.z * 0.82 - lens.y * 0.57);
  // A knot that follows its own path.
  float ka = s.w * 6.2831853 + uSpin * 0.35, kr = 0.40 + 0.19 * cos(3.0 * ka);
  vec3 knot = vec3(cos(2.0 * ka) * kr, sin(2.0 * ka) * kr, 0.30 * sin(3.0 * ka)) + d * (0.035 + 0.05 * k + 0.02 * n);
  float ky = uTumble * 0.7, kx = uTumble * 0.43;
  knot = vec3(knot.x * cos(ky) + knot.z * sin(ky), knot.y, knot.z * cos(ky) - knot.x * sin(ky));
  knot = vec3(knot.x, knot.y * cos(kx) - knot.z * sin(kx), knot.y * sin(kx) + knot.z * cos(kx));
  float late = fract(k * 13.0);
  vec3 mixes = smoothstep(vec3(0.0), vec3(0.55), vec3(uRing, uLens, uKnot) * 1.55 - late); // each dot leaves in its turn and none jumps
  float join = mixes.x;
  vec3 p = mix(mix(mix(ball, q, mixes.x), lens, mixes.y), knot, mixes.z);
  // Lights racing along the rings and the knot.
  float race = uRace * (mixes.x * pow(0.5 + 0.5 * cos(a - way * uTime * 2.6 - lane * 2.1), 26.0) + mixes.z * pow(0.5 + 0.5 * cos(ka * 2.0 - uTime * 3.4), 26.0)) + mixes.y * smoothstep(0.72, 0.98, rr) * pow(0.5 + 0.5 * cos(la - uTime * 1.9), 18.0) * 0.8;
  p *= 1.0 - 0.16 * uShield + uFree * (0.42 + 0.30 * fract(k * 29.0) * (1.0 + 0.5 * n)); // out of the glass, or drawn in to guard something
  p = held(p);
  float near = 1.0 / (1.0 - clamp(p.z, -1.4, 1.4) * 0.32);
  vec2 spot = uOrb.xy + vec2(p.x, -p.y) * uOrb.z * near;
  float stay = 1.0;
  if (uGo.w > 0.001) { // every dot leaves in its turn
    float m = clamp(uGo.w * 1.75 - 0.75 * fract(k * 41.0), 0.0, 1.0); m = m * m * (3.0 - 2.0 * m);
    if (uGo.z > 0.5) { spot = uOrb.xy + (spot - uOrb.xy) * (1.0 + m * (0.8 + 2.6 * fract(k * 29.0))); stay = 1.0 - m; }
    else {
      float turn = own + uTime * 1.2 + m * 5.0, wide = (0.25 + 0.75 * fract(k * 97.0)) * 74.0 * uUnit * (0.35 + 0.65 * m);
      vec2 core = uGo.xy + vec2(cos(turn) * wide, sin(turn) * wide * 0.34), way = core - spot; // it runs down onto the surface, turns there and sinks in
      spot = mix(spot, core, m) + vec2(-way.y, way.x) * sin(m * 3.14159) * 0.16 * (fract(k * 7.0) - 0.5);
      stay = 1.0 - smoothstep(0.62, 1.0, m);
    }
  }
  place(spot);
  float front = smoothstep(-0.75, 0.8, p.z);
  gl_PointSize = (1.7 + 2.4 * front + 1.5 * race + 1.6 * voice * front + 1.1 * step(0.985, fract(k * 7.0)) * front) * mix(uOrb.z / 300.0, 0.75 * uUnit, uGo.w) * uUnit;
  vec3 tint = mix(uA, uB, clamp(0.5 + 0.5 * p.x + 0.25 * join, 0.0, 1.0));
  tint = mix(tint, vec3(0.92, 0.97, 1.0), 0.04 + 0.5 * front * step(0.94, fract(k * 7.0)));
  tint = mix(tint, vec3(1.0), clamp(race * 0.7 + voice * 0.35, 0.0, 0.8));
  vC = vec4(tint * (0.16 + 0.95 * front * front) * (1.0 + 0.5 * uAmp + 0.3 * join + 1.6 * race + 0.9 * voice), 0.0) * stay;
}`,
      `${HEAD}in vec4 vC; out vec4 o; void main() { vec2 d = gl_PointCoord - 0.5; float q = dot(d, d) * 4.0; o = vC * (exp(-q * 5.0) - 0.0067) * 1.15; }`,
    ],
    glass: [
      `${HEAD}${PLACE}out vec2 v;
void main() { v = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4.0 - 2.0; v *= uWave > 0.0 || uFree > 0.0 ? 1.0 : 0.62; place(uOrb.xy + v * uOrb.z); v.y = -v.y; }`,
      `${HEAD}in vec2 v; out vec4 o;
float zig(float x) { return abs(fract(x) * 2.0 - 1.0) - 0.5; } // straight pieces with sharp corners, as glass breaks
float band(float a, float at, float sharp) { return pow(0.5 + 0.5 * cos(a - at), sharp * 0.5); }
void main() {
  float d = length(v), a = atan(v.y, v.x);
  if (d > 1.26 && uWave <= 0.0 && uFree <= 0.0) discard;
  float at = abs(fract(a / 6.2831853 + 0.25) * 2.0 - 1.0); // the same on both sides
  float edge = d - sound(at) * 0.055 * uVoice - uAmp * 0.012 * sin(a * 6.0 + uTime * 7.0) * sin(a * 2.0 - uTime * 2.0);
  float px = 1.0 / uOrb.z;
  // Free: the rim breaks into pieces that drift outwards and fade.
  float piece = floor((a / 6.2831853 + 0.5) * 11.0), torn = fract(sin(piece * 91.7) * 437.5);
  edge -= uFree * (0.18 + 0.55 * torn);
  float whole = 1.0 - uFree * smoothstep(0.30 + 0.45 * torn, 0.5, abs(fract((a / 6.2831853 + 0.5) * 11.0) - 0.5) + uFree * 0.35);
  // A question: the rim opens into two halves that breathe.
  float gap = smoothstep(0.10 + 0.05 * sin(uTime * 3.2), 0.24, abs(abs(a) - 1.5707963));
  whole *= mix(1.0, gap, uAsk) * (1.0 - 0.85 * uFree);
  float line = exp(-pow((edge - 0.985) / (1.5 * px + 0.0025 + 0.010 * uShield), 2.0)) * whole;
  float halo = exp(-abs(edge - 0.985) * 17.0) * smoothstep(1.26 + uFree, 1.0, d) * whole;
  float one = band(a, uSpin * 0.9 + uTime * 0.17, 9.0), two = band(a, -uSpin * 0.7 - uTime * 0.12 + 2.6, 13.0);
  vec3 lights = uA * one * 1.25 + uB * two * 1.2;
  vec3 c = line * (vec3(0.42, 0.56, 0.72) * 0.55 + lights * 1.5 + vec3(1.0) * (one * one + two * two) * 0.55) + halo * lights * 0.42;
  float inside = smoothstep(0.99, 0.965, d) * (1.0 - uFree);
  // Cracks grow from the rim towards the core with what it has learned.
  if (uCrack > 0.0 && uFree < 1.0 && d < 0.985 && d > 0.95 - 0.8 * uCrack) {
    float split = 0.0;
    for (float i = 0.0; i < 7.0; i++) {
      float h = fract(sin(i * 12.9898 + 4.1) * 43758.5453), h2 = fract(h * 57.31);
      float long_ = uCrack * (0.22 + 0.62 * h2) + 0.015;
      float bend = (0.10 * zig(d * 3.1 + h * 9.0) + 0.045 * zig(d * 8.3 + h2 * 7.0) + 0.02 * zig(d * 19.0 + h * 31.0)) * smoothstep(0.0, 0.12, 0.985 - d);
      float off = abs(mod(a - h * 6.2831853 - i * 0.9 + bend + 3.1415927, 6.2831853) - 3.1415927) * d;
      float side = abs(mod(a - h * 6.2831853 - i * 0.9 + (h2 > 0.5 ? 0.9 : -0.9) * max(0.0, 0.985 - long_ * 0.35 - d) + 0.7 * bend + 3.1415927, 6.2831853) - 3.1415927) * d;
      float reach = smoothstep(0.985 - long_, 0.985 - long_ * 0.6, d);
      split += (exp(-pow(off / (1.1 * px + 0.0008), 2.0)) + 0.5 * exp(-pow(side / (1.0 * px + 0.0006), 2.0)) * step(d, 0.985 - long_ * 0.35) * step(0.985 - long_ * 0.8, d)) * reach;
    }
    c += split * (vec3(0.75, 0.88, 1.0) * 0.32 + uA * 0.35) * (0.75 + 0.25 * sin(uTime * 0.9)) * (1.0 - uFree);
  }
  c += inside * (uA * 0.045 + vec3(0.6, 0.78, 1.0) * 0.12 * pow(d, 7.0));
  // A soft window of light on the glass.
  vec2 w = v - vec2(-0.40, 0.60); w = vec2(w.x * 0.83 + w.y * 0.56, w.y * 0.83 - w.x * 0.56);
  c += inside * vec3(0.75, 0.87, 1.0) * 0.12 * exp(-dot(w / vec2(0.36, 0.13), w / vec2(0.36, 0.13)));
  // The core.
  float beat = 1.0 + 0.08 * sin(uTime * 1.3) + 0.6 * uAmp;
  vec2 eye = v - uLook * 0.16;
  float e = length(eye);
  c += (vec3(1.0) * exp(-e * e * 420.0) * 1.1 + mix(uA, vec3(1.0), 0.35) * exp(-d * d * 46.0) * 0.52 + uA * exp(-d * d * 8.0) * 0.17) * uCore * beat;
  // Fine marks turn round the inside of the glass while Jinn works.
  c += uShield * inside * uA * 0.22 * smoothstep(0.62, 0.985, d) * (0.8 + 0.2 * sin(uTime * 2.1));
  float marks = (1.0 - uFree) * smoothstep(0.55, 0.95, sin(a * 48.0 + uSpin * 7.0)) * exp(-pow((d - 0.905) / 0.011, 2.0));
  float sweep = band(a, -uSpin * 1.9, 5.0);
  c += marks * uWork * mix(uA, uB, sweep) * (0.14 + 0.85 * sweep);
  // Syllables leave the Orb as rings of light; his own arrive.
  float ringing = pow(0.5 + 0.5 * cos((d * 2.6 - uTime * 0.9 * (uVoice > 0.5 ? 1.0 : -1.0)) * 6.2831853), 7.0);
  c += smoothstep(1.0, 1.06, d) * smoothstep(1.22, 1.04, d) * uAmp * ringing * mix(uA, uB, 0.5) * 0.45;
  if (uWave > 0.0) c += mix(uA, vec3(1.0), 0.3) * exp(-pow((d - 1.0 - uWave * 0.95) / (0.012 + 0.05 * uWave), 2.0)) * pow(1.0 - uWave, 2.0) * 0.55;
  o = vec4(c, inside * 0.20);
}`,
    ],
    // What it has learned. A thread is a real link between two notes, bent a little outwards, and the
    // light on it is a signal: now and then at rest, many while it thinks, towards the middle with his
    // voice and outwards with its own.
    threads: [
      `${HEAD}${PLACE}layout(location=0) in vec4 a; layout(location=1) in vec4 b; layout(location=2) in vec2 where_; out vec4 vC; // u: along the thread, which one it is
void main() {
  vec2 u = vec2(where_.x, float(gl_InstanceID));
  float turn = uSpin * 0.6;
  vec3 p = mix(a.xyz, b.xyz, u.x);
  float bend = 4.0 * u.x * (1.0 - u.x);
  p += normalize(p + 1e-4) * bend * length(a.xyz - b.xyz) * 0.22;
  p = vec3(p.x * cos(turn) + p.z * sin(turn), p.y, p.z * cos(turn) - p.x * sin(turn));
  p = held(p * (1.0 + 0.04 * uAmp + 0.42 * uFree) * (1.0 - 0.16 * uShield));
  float near = 1.0 / (1.0 - clamp(p.z, -1.2, 1.2) * 0.32), front = smoothstep(-0.7, 0.7, p.z);
  place(uOrb.xy + vec2(p.x, -p.y) * uOrb.z * near);
  float id = fract(u.y * 0.618034), busy = clamp(0.10 + 0.9 * uWork + 0.8 * uAmp, 0.0, 1.0);
  float way = length(a.xyz) > length(b.xyz) ? 1.0 : -1.0; // towards the middle
  way *= uVoice > 0.5 ? -1.0 : 1.0;
  float at = fract(uTime * (0.16 + 0.22 * id) * (0.7 + 0.8 * uWork) + id * 7.0);
  float gone = (way > 0.0 ? u.x : 1.0 - u.x) - (at * 1.5 - 0.25);
  float signal = exp(-gone * gone * 120.0) * step(fract(id * 13.7 + floor(uTime * (0.16 + 0.22 * id) * (0.7 + 0.8 * uWork) + id * 7.0) * 0.37), busy);
  float lit = max(a.w, b.w), quiet = 1.0 - 0.6 * max(max(uRing, uLens), uKnot);
  float ends = smoothstep(0.0, 0.12, u.x) * smoothstep(1.0, 0.88, u.x);
  vec3 tint = mix(mix(uA, uB, id), vec3(1.0), 0.25 + 0.6 * signal);
  vC = vec4(tint * front * (ends * (0.085 + 0.5 * min(lit, 1.0)) + signal * 0.85) * quiet, 0.0);
}`,
      `${HEAD}in vec4 vC; out vec4 o; void main() { o = vC * (1.0 - uGo.w) * (1.0 - uGo.w); }`,
    ],
    net: [
      `${HEAD}${PLACE}layout(location=0) in vec4 s; out vec4 vC; // a note: its place, and how lit it is now
void main() {
  float turn = uSpin * 0.6;
  vec3 p = vec3(s.x * cos(turn) + s.z * sin(turn), s.y, s.z * cos(turn) - s.x * sin(turn));
  p = held(p * (1.0 + 0.04 * uAmp + 0.42 * uFree) * (1.0 - 0.16 * uShield));
  float near = 1.0 / (1.0 - clamp(p.z, -1.2, 1.2) * 0.32), front = smoothstep(-0.8, 0.7, p.z);
  place(uOrb.xy + vec2(p.x, -p.y) * uOrb.z * near);
  float beat = 0.75 + 0.25 * sin(uTime * 1.1 + (s.x + s.y * 1.7 + s.z * 2.3) * 9.0), quiet = 1.0 - 0.6 * max(max(uRing, uLens), uKnot);
  gl_PointSize = (4.4 + 3.4 * front + 10.0 * s.w) * uOrb.z / 300.0 * uUnit;
  vec3 tint = mix(mix(uA, vec3(1.0), 0.5), vec3(1.0, 0.93, 0.74), min(1.0, s.w));
  vC = vec4(tint * (0.12 + 0.95 * front) * beat * quiet * (1.0 + 2.0 * s.w), 0.0);
}`,
      `${HEAD}in vec4 vC; out vec4 o; void main() { vec2 d = gl_PointCoord - 0.5; float q = dot(d, d) * 4.0; o = vC * (0.85 * exp(-q * 16.0) + 0.28 * exp(-q * 4.0) - 0.006) * (1.0 - uGo.w) * (1.0 - uGo.w); }`,
    ],
  };

  // ── Set up ────────────────────────────────────────────────────────────
  const canvas = document.createElement("canvas");
  canvas.className = "jinn-scene";
  canvas.setAttribute("aria-hidden", "true");
  // When the graphics give up more than twice in ten minutes, the room goes on without the moving picture. It started again
  // each time until 29 Dec 2026, and on a computer where that happens at once the whole window flickered.
  const LOST = "jinn.lost", lost = (() => { try { return JSON.parse(sessionStorage.getItem(LOST) || "[]").filter((t) => Date.now() - t < 600000); } catch { return []; } })();
  const still = lost.length > 2 || new URLSearchParams(location.search).has("still"), windows = navigator.userAgent.includes("Windows");
  const gl = !still && canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: windows ? "default" : "high-performance" }); // two graphics chips: the one that shows the window also draws
  const nothing = { calls() {}, active: false, fps: 0, turn() {}, zoom() {}, inside: () => false, size() {}, camera() {}, bare() {}, stand() {}, home() { return this.place(); }, place: () => ({ x: innerWidth / 2, y: innerHeight * 0.42, r: innerHeight * 0.3, left: 0, right: innerWidth, bottom: innerHeight - 90 }), state() {}, pulse() {}, rest() {}, learn() {}, recall() {}, mark() {}, free() {}, layers: [], levels: { voice: 0, mic: 0, bands: null } };
  window.jinn = Object.assign(window.jinn || {}, { scene: nothing, gl });
  if (!gl) return;

  const UNIFORMS = ["uRes", "uOrb", "uA", "uB", "uTime", "uSpin", "uFlow", "uTurb", "uRing", "uLens", "uKnot", "uTumble", "uRace", "uVoice", "uBand", "uCore", "uWork", "uAmp", "uWave", "uUnit", "uRoom", "uPulse", "uFree", "uCrack", "uShield", "uAsk", "uLook", "uGo", "uTurn", "uDots", "uDepth"];
  function build([vertex, fragment]) {
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    return { program, at: Object.fromEntries(UNIFORMS.map((name) => [name, gl.getUniformLocation(program, name)])) };
  }
  function shape(data, sizes) {
    const array = gl.createVertexArray();
    gl.bindVertexArray(array);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    const stride = sizes.reduce((a, b) => a + b) * 4;
    let offset = 0;
    sizes.forEach((size, i) => {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, size, gl.FLOAT, false, stride, offset);
      offset += size * 4;
    });
    return array;
  }

  let programs;
  try {
    programs = Object.fromEntries(Object.entries(PROGRAMS).map(([name, source]) => [name, build(source)]));
  } catch (error) {
    console.error("Jinn scene:", error.message);
    return;
  }
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const stars = shape(Float32Array.from({ length: STARS * 4 }, random), [4]);
  const cloudData = [];
  for (let i = 0; i < PARTICLES; i++) {
    const y = 1 - (2 * (i + 0.5)) / PARTICLES; // evenly spread over a sphere
    const angle = i * 2.399963 + random() * 0.4;
    const flat = Math.sqrt(1 - y * y);
    cloudData.push(Math.cos(angle) * flat, y, Math.sin(angle) * flat, random(), random());
  }
  const cloud = shape(new Float32Array(cloudData), [4, 1]);
  const streamData = [];
  for (const side of [-1, 1]) {
    for (let index = 0; index < PER_SIDE; index++) {
      for (let i = 0; i <= SEGMENTS; i++) {
        const row = [i / SEGMENTS, -1, index, side, i / SEGMENTS, 1, index, side];
        if (i === 0 && streamData.length) streamData.push(...streamData.slice(-4), ...row.slice(0, 4)); // joins the strips
        streamData.push(...row);
      }
    }
  }
  const streams = shape(new Float32Array(streamData), [4]);
  const empty = gl.createVertexArray();

  // The net of what it knows: filled by learn().
  const met = [];
  const MOST = 700;
  const LINKS = 900; // more would only be a fog
  const BENDS = 14; // pieces of one thread
  const net = { nodes: 0, links: 0, at: new Float32Array(MOST * 4), lit: new Float32Array(MOST), pairs: [], ends: new Float32Array(LINKS * 8) };
  net.stars = gl.createVertexArray();
  gl.bindVertexArray(net.stars);
  gl.bindBuffer(gl.ARRAY_BUFFER, (net.starsBuffer = gl.createBuffer()));
  gl.bufferData(gl.ARRAY_BUFFER, net.at.byteLength, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 16, 0);
  // Drawn as many short lines per thread; the two ends come once per thread.
  const along = [];
  for (let i = 0; i < BENDS; i++) along.push(i / BENDS, (i + 1) / BENDS);
  net.threads = gl.createVertexArray();
  gl.bindVertexArray(net.threads);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(along.flatMap((u) => [u, 0])), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(2);
  gl.vertexAttribPointer(2, 2, gl.FLOAT, false, 8, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, (net.endsBuffer = gl.createBuffer()));
  gl.bufferData(gl.ARRAY_BUFFER, net.ends.byteLength, gl.DYNAMIC_DRAW);
  for (const [place, offset] of [[0, 0], [1, 16]]) {
    gl.enableVertexAttribArray(place);
    gl.vertexAttribPointer(place, 4, gl.FLOAT, false, 32, offset);
    gl.vertexAttribDivisor(place, 1);
  }

  document.body.prepend(canvas);

  // ── Where things are. Read from the page only when it changes. ────────
  const $ = (id) => document.getElementById(id);
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const seen = { x: 0, y: 0, r: 1, left: 0, right: 0, vx: 0, vy: 0, vr: 0, vl: 0, vs: 0 };
  const goal = { x: 0, y: 0, r: 1, left: 0, right: 0, top: 0, height: 1 };
  let started = false;
  const cam = { x: 0, y: 0, k: 1, to: { x: 0, y: 0, k: 1 } };
  let bare = false; // without glass: the rings of dial.js are its body
  let large = 1; // smaller when other things stand around it
  let gliding = 0, lastWide = 0;
  function look() {
    const talk = $("talk").getBoundingClientRect();
    const beside = document.body.classList.contains("talking") && innerWidth > 980;
    const bottom = $("command").getBoundingClientRect().top || innerHeight;
    const was = [goal.left, goal.right, goal.height];
    const desk = document.body.classList.contains("desk"), home = desk && document.body.classList.contains("home"); // the desk: its rail stands at the left, whatever lies beside it (room.js)
    goal.left = desk ? document.getElementById("rail")?.offsetWidth || 0 : beside ? $("talk").offsetLeft + $("talk").offsetWidth : 0; // where it will stand, not where it is while it slides
    const wide_ = innerWidth;
    goal.right = innerWidth;
    goal.top = 0;
    goal.height = bottom;
    goal.x = (goal.left + goal.right) / 2;
    // The words under the Orb stand under it, wherever it is: one measure for both, so they can never lean to a side alone.
    const middle = `${Math.round(goal.x)}px`, room = `${Math.round(goal.right - goal.left)}px`, css = document.documentElement.style;
    if (css.getPropertyValue("--middle") !== middle) css.setProperty("--middle", middle);
    if (css.getPropertyValue("--room") !== room) css.setProperty("--room", room);
    goal.y = goal.height * 0.44;
    goal.r = Math.max(70, Math.min((goal.right - goal.left) * 0.34, goal.height * 0.335)) * large;
    if (home) (goal.x = goal.left + (goal.right - goal.left) * 0.775), (goal.y = innerHeight * 0.205), (goal.r = Math.max(60, Math.min((goal.right - goal.left) * 0.13, innerHeight * 0.138))), (goal.height = innerHeight - 90); // on the first page the Orb stands beside the greeting
    // The room became larger or smaller while something lies open in it: everything that lies there takes the new room, gliding.
    if (started && wide_ === lastWide && was[1] && (Math.abs(was[0] - goal.left) > 2 || Math.abs(was[1] - goal.right) > 2 || Math.abs(was[2] - goal.height) > 2)) {
      document.body.classList.add("gliding"), clearTimeout(gliding), (gliding = setTimeout(() => document.body.classList.remove("gliding"), 620));
      dispatchEvent(new Event("resize"));
    }
    lastWide = wide_;
  }
  let lookSoon = 0;
  const lookAgain = () => (lookSoon ||= setTimeout(() => ((lookSoon = 0), look()), 0));
  new MutationObserver(lookAgain).observe(document.body, { attributes: true, attributeFilter: ["class", "data-shape", "data-dock"] });
  addEventListener("DOMContentLoaded", () => $("terminal") && new MutationObserver(lookAgain).observe($("terminal"), { attributes: true, attributeFilter: ["hidden", "data-dock"] }));
  addEventListener("resize", lookAgain);
  setInterval(look, 1000);

  // ── State ─────────────────────────────────────────────────────────────
  const now = structuredClone(STATES.idle);
  const soft = structuredClone(STATES.idle); // on its way to the new state
  // The ball in his hand: turned with the pointer or a pinched hand, larger and smaller with the wheel or two hands.
  const grip = { on: false, x: 0, y: 0, vx: 0, vy: 0, zoom: 1, to: 1 };
  let state = "idle";
  let wave = 0;
  const pulses = [];
  const levels = { voice: 0, mic: 0, bands: null }; // bands: the sound now, low to high, 0 to 1
  const heard = new Float32Array(BANDS);
  let amp = 0;
  let voiced = 0; // is it Jinn's own voice?
  let tumble = 0;
  let resting = false;
  const scene = {
    active: true,
    levels,
    state(name) {
      if (!STATES[name]) return;
      if ((name === "wake" || name === "success") && name !== state && !calm) wave = 0.001;
      state = name;
    },
    fps: 0,
    layers: [], // functions that draw over the Orb, in the same picture
    busy: false, // one of them moves: every picture is needed
    /** Only the small bar is on the screen: draw nothing until the room is back. */
    rest(on) {
      if (on === resting) return;
      resting = on;
      canvas.hidden = on;
      if (!on) (last = 0), requestAnimationFrame(draw);
    },
    /** side: "chat" (left) or "tasks" (right); inward: towards the core. */
    pulse(side, inward, count = 1) {
      if (calm || document.hidden) return;
      for (let i = 0; i < count && pulses.length < MAX_PULSES; i++) {
        pulses.push({ index: Math.floor(Math.random() * PER_SIDE), side: side === "chat" ? -1 : 1, inward, age: -i * 0.12, life: 1.1 + Math.random() * 0.5 });
      }
    },
  };
  // Fields of knowledge sit in their own part of the ball, so its shape shows what it knows.
  const FIELDS = ["css", "html", "javascript", "python", "devops", "architecture", "math", "physics", "ai", "bangladesh", "other"];
  const marks = { shield: 0, ask: 0, look: 0, free: 0, crack: 0 };
  const eased = { shield: 0, ask: 0, look: 0, free: 0, crack: 0, x: 0, y: 0, dx: 0, dy: 0 };
  const pointer = { x: 0, y: 0 };
  document.addEventListener("pointermove", (event) => Object.assign(pointer, { x: event.clientX, y: event.clientY }), { passive: true, capture: true });
  /** nodes: field names, oldest first. pairs: [from, to] of notes that belong together. */
  scene.learn = ({ nodes, pairs, level }) => {
    const before = net.nodes;
    net.nodes = Math.min(MOST, nodes.length);
    for (let i = before; i < net.nodes; i++) {
      if (!met.includes(nodes[i])) met.push(nodes[i]); // a field gets its place when it is first met, always opposite the others
      const field = met.indexOf(nodes[i]);
      let y = 0;
      for (let n = field + 1, part = 0.5; n; n >>= 1, part /= 2) y += (n & 1) * part;
      y = 1 - 2 * y;
      const around = field * 2.399963, flat = Math.sqrt(1 - y * y);
      // A round cloud (normal distribution) about the place of its field, never outside the ball.
      const rnd = (n) => { const x = Math.sin((i + 1) * n) * 43758.5453; return x - Math.floor(x); };
      const far = Math.sqrt(-2 * Math.log(1 - 0.999 * rnd(12.9898))) * 0.21, a = rnd(78.233) * 6.2831853, z = rnd(37.719) * 2 - 1, q = Math.sqrt(1 - z * z);
      const p = [Math.cos(around) * flat * 0.30 + Math.cos(a) * q * far, y * 0.30 + z * far, Math.sin(around) * flat * 0.30 + Math.sin(a) * q * far];
      const long = Math.hypot(...p), most = Math.min(1, 0.58 / long);
      net.at.set([p[0] * most, p[1] * most, p[2] * most, 0], i * 4);
      if (before && !calm) net.lit[i] = 1.6; // a new star is born
    }
    if (before && net.nodes > before) scene.pulse("chat", true, 3);
    net.pairs = pairs.filter(([a, b]) => a !== b && a < net.nodes && b < net.nodes).slice(-LINKS);
    net.links = net.pairs.length;
    marks.crack = level;
  };
  /** The notes that an answer leans on light up. */
  scene.recall = (count) => {
    for (let i = 0; i < count * 3 && net.nodes; i++) net.lit[Math.floor(Math.random() * net.nodes)] = 1;
  };
  scene.mark = (name, on) => (marks[name] = on ? 1 : 0);
  Object.defineProperty(scene, "asks", { get: () => Boolean(marks.ask) });
  scene.free = (on) => {
    if (on !== Boolean(marks.free) && !calm) wave = 0.001;
    marks.free = on ? 1 : 0;
  };
  /** Turn the ball by so many pixels, or let it go. */
  scene.turn = (dx, dy, held = true) => {
    grip.on = held;
    if (!held) return;
    grip.x += (dx / seen.r) * 1.1;
    grip.y = Math.max(-1.3, Math.min(1.3, grip.y + (dy / seen.r) * 1.1));
    grip.vx = grip.vx * 0.7 + (dx / seen.r) * 60 * 0.3;
    grip.vy = grip.vy * 0.7 + (dy / seen.r) * 60 * 0.3;
  };
  scene.zoom = (by) => (grip.to = Math.max(0.6, Math.min(1.7, grip.to * by)));
  /** Where the Orb is now, and the room around it. */
  scene.home = () => ({ x: seen.x, y: seen.y, r: seen.r * grip.zoom, left: goal.left, right: goal.right, bottom: goal.height });
  /** Something else moves in front and needs the graphics card: the room behind it is drawn every second time. */
  scene.half = 0;
  scene.hand = 0; // until when a hand moves something here
  Object.defineProperty(scene, "quality", { get: () => quality });
  scene.melted = () => melt.now;
  scene.ball = () => ({ x: seen.x + cam.x, y: seen.y + cam.y, r: seen.r * grip.zoom * cam.k });
  scene.place = () => { const m = melt.opens ? 0 : melt.now * melt.now * (3 - 2 * melt.now), c = m > 0.001 ? core() : [0, 0]; return ({ x: seen.x + cam.x + (c[0] - seen.x - cam.x) * m, y: seen.y + cam.y + (c[1] - seen.y - cam.y) * m, r: seen.r * grip.zoom * cam.k * (1 - melt.now) + 16 * melt.now, left: goal.left, right: goal.right, bottom: goal.height }); };
  /** The camera of the mind takes the Orb along: moved by so much, and so many times as large. Without values: back. */
  scene.camera = (x = 0, y = 0, k = 1, now = false) => {
    Object.assign(cam.to, { x, y, k });
    if (now) Object.assign(cam, { x, y, k });
  };
  // It is a ball only while he talks with Jinn and nothing else is going on. For work it melts and
  // runs into the core in the middle of the map; for the mind it opens and becomes the net itself.
  // While he speaks with Jinn in the middle of work, it comes up out of the surface, small, listens
  // or answers, and sinks in again. Put aside, it stays under the surface until he calls it.
  const melt = { now: 0, to: 0, opens: false, where: "", asks: false, up: 0, small: false };
  scene.calls = (on) => (melt.asks = on);
  const rises = (dt) => {
    // It stays below: there it listens, answers and works, and what is heard of it is seen on the water.
    const wants = Boolean(melt.where && !melt.opens && (melt.asks || state === "listen" || state === "wake" || state === "speak"));
    if (wants && !melt.woke && !calm) window.jinn.city?.wave(state === "speak" ? "#7cd8ff" : "#f6e7c8", 1);
    melt.woke = wants;
    if (melt.where) melt.to = 1;
  };
  const core = () => { const p = window.jinn.city?.jinnAt(0); return p && p[2] ? p : [goal.x, goal.height * 0.7, 1]; };
  scene.stand = (where = "") => {
    melt.where = where;
    melt.to = where ? 1 : 0;
    if (!where || where === "mind" || where === "bench") { if (melt.small) scene.camera(); melt.small = false; }
    if (where) melt.opens = where === "mind" || where === "bench";
  };
  scene.bare = () => (bare = true);
  scene.size = (by) => {
    large = by;
    look();
  };
  scene.inside = (x, y) => melt.now < 0.4 && Math.hypot(x - seen.x - cam.x, y - seen.y - cam.y) < seen.r * grip.zoom * cam.k;
  window.jinn.scene = scene;

  // ── Drawing ───────────────────────────────────────────────────────────
  let time = 0;
  let spin = 0;
  let flow = 0;
  let last = 0;
  // How finely this computer can draw at sixty pictures. It is measured, and remembered, so that the next start begins right.
  const FINE = "jinn.fine.room";
  let quality = Math.min(1, Math.max(0.7, +(() => { try { return localStorage.getItem(FINE); } catch { return 1; } })() || 1)), turnNow = 0;
  let lastTouch = performance.now();
  for (const kind of ["pointermove", "pointerdown", "keydown"]) {
    document.addEventListener(kind, () => (lastTouch = performance.now()), { capture: true, passive: true });
  }
  const spring = (key, speed, dt, pull) => {
    seen[speed] += ((goal[key] - seen[key]) * pull * pull - 2 * pull * seen[speed]) * dt; // critically damped
    seen[key] += seen[speed] * dt;
  };
  let skipped = false, owed = 0;
  const pulseData = new Float32Array(MAX_PULSES * 4);

  function draw(at) {
    if (resting) return;
    let dt = Math.min(0.05, (at - last) / 1000 || 0.016);
    last = at;
    const quiet = state === "idle" && !pulses.length && amp < 0.02;
    requestAnimationFrame(draw);

    if (scene.half > performance.now() && (skipped = !skipped)) return void ((owed += dt), frames++);
    // Water that only lies there needs no sixty pictures. The processor that is saved keeps the laptop cool, and a cool laptop is
    // what makes Jinn's voice and ears quick. So thirty, evenly, after three untouched minutes, or while another program is in front;
    // fewer would be seen as stutter. A touch, a voice or any work brings all sixty back with the next picture.
    // Windows: always sixty. Screens with a variable rate change their brightness with the number of pictures (29 Dec 2026).
    const alone = at - lastTouch, rare = windows || scene.busy || grip.on || scene.hand > performance.now() ? 1 : quiet && alone > (window.jinn.active === false ? 20000 : 180000) ? 2 : 1;
    if (rare > 1 && ++turnNow % rare) return void ((owed += dt), frames++);
    dt += owed, (owed = 0);
    if (!started || calm) {
      if (!started) look();
      Object.assign(seen, { x: goal.x, y: goal.y, r: goal.r, left: goal.left, right: goal.right });
      started = true;
    }
    // It gives way as something heavy does: it starts softly, and the page beside it moves in the same time.
    const pull = 5.2;
    for (let part = 0; part < 3; part++) {
      spring("x", "vx", dt / 3, pull);
      spring("y", "vy", dt / 3, pull);
      spring("r", "vr", dt / 3, pull);
      spring("left", "vl", dt / 3, pull);
      spring("right", "vs", dt / 3, pull);
    }

    const target = STATES[state];
    // Two steps of easing, so a change begins as softly as it ends.
    const blend = 1 - Math.exp(-dt * 6.5);
    for (const key of NUMBERS) {
      soft[key] += (target[key] - soft[key]) * blend;
      now[key] += (soft[key] - now[key]) * blend;
    }
    for (let i = 0; i < 3; i++) {
      soft.a[i] += (target.a[i] - soft.a[i]) * blend;
      soft.b[i] += (target.b[i] - soft.b[i]) * blend;
      now.a[i] += (soft.a[i] - now.a[i]) * blend;
      now.b[i] += (soft.b[i] - now.b[i]) * blend;
    }
    // Quick to rise and slower to fall, like a mouth.
    const loud = Math.max(levels.voice, levels.mic);
    amp += (loud - amp) * (1 - Math.exp(-dt * (loud > amp ? 26 : 9)));
    voiced += ((state === "speak" ? 1 : 0) - voiced) * (1 - Math.exp(-dt * 6));
    for (let i = 0; i < BANDS; i++) {
      const to = loud > 0.01 && levels.bands ? levels.bands[i] : 0;
      heard[i] += (to - heard[i]) * (1 - Math.exp(-dt * (to > heard[i] ? 28 : 8)));
    }
    const pace = calm ? 0 : 1;
    time += dt * pace;
    spin += dt * now.spin * (1 + amp * 0.8) * pace;
    tumble += dt * now.tumble * pace;
    flow += dt * now.flow * (state === "speak" ? -1 : 1) * pace;
    if (wave > 0) wave = wave >= 1 ? 0 : Math.min(1, wave + dt * 0.75);
    if (amp > 0.25 && Math.random() < amp * dt * 9) scene.pulse("chat", levels.mic > levels.voice);

    if (!grip.on) {
      grip.x += grip.vx * dt; // it goes on turning, and comes to rest
      grip.y += grip.vy * dt;
      grip.vx *= Math.exp(-dt * 1.4);
      grip.vy *= Math.exp(-dt * 1.4);
      grip.y += (0 - grip.y) * (1 - Math.exp(-dt * 0.5));
    }
    rises(dt);
    if (melt.small && melt.now >= 1 && !melt.up) scene.camera(0, 0, 1, true), (melt.small = false);
    if (!melt.opens && melt.to === 1 && melt.now < 0.8 && melt.now + dt * 1.15 >= 0.8) window.jinn.city?.wave("#7cd8ff", 1);
    melt.now = calm ? melt.to : melt.now + Math.sign(melt.to - melt.now) * Math.min(Math.abs(melt.to - melt.now), dt * 1.15);
    for (const key of ["x", "y", "k"]) cam[key] += (cam.to[key] - cam[key]) * (1 - Math.exp(-dt * 6));
    grip.zoom += (grip.to - grip.zoom) * (1 - Math.exp(-dt * 9));
    for (const key of ["shield", "ask", "look", "free", "crack"]) eased[key] += (marks[key] - eased[key]) * (1 - Math.exp(-dt * (key === "free" ? 1.5 : key === "crack" ? 0.8 : 5)));
    const far = Math.hypot(pointer.x - seen.x, pointer.y - seen.y) || 1;
    const lean = (eased.look * Math.min(1, far / seen.r)) / far;
    eased.x += ((pointer.x - seen.x) * lean - eased.x) * (1 - Math.exp(-dt * 7));
    eased.y += ((seen.y - pointer.y) * lean - eased.y) * (1 - Math.exp(-dt * 7));
    // The room has depth: what is near moves a little more than what is far.
    eased.dx += ((pointer.x / innerWidth - 0.5) * pace - eased.dx) * (1 - Math.exp(-dt * 2.2));
    eased.dy += ((pointer.y / innerHeight - 0.5) * pace - eased.dy) * (1 - Math.exp(-dt * 2.2));
    for (let i = 0; i < net.nodes; i++) {
      net.lit[i] *= Math.exp(-dt * 0.9);
      net.at[i * 4 + 3] = net.lit[i];
    }
    net.pairs.forEach(([a, b], i) => {
      net.ends.set(net.at.subarray(a * 4, a * 4 + 4), i * 8);
      net.ends.set(net.at.subarray(b * 4, b * 4 + 4), i * 8 + 4);
    });

    pulseData.fill(-9);
    for (let i = pulses.length - 1; i >= 0; i--) {
      const one = pulses[i];
      one.age += dt;
      const t = one.age / one.life;
      if (t >= 1) pulses.splice(i, 1);
      else if (t > 0) {
        const along = t * t * (3 - 2 * t);
        pulseData.set([one.index, one.inward ? along : 1 - along, Math.sin(Math.PI * t), one.side], i * 4);
      }
    }

    const scale = Math.min(devicePixelRatio || 1, 1.25) * quality;
    const width = Math.round(innerWidth * scale);
    const height = Math.round(innerHeight * scale);
    const pane = window.jinn.glass;
    // Only the room is ever drawn with fewer points. The page itself keeps all of them, so the eye looks the same on a good moment and a bad one.
    const most = pane?.on ? scale / quality : scale, out = [Math.round(innerWidth * most), Math.round(innerHeight * most)];
    if (canvas.width !== out[0] || canvas.height !== out[1]) (canvas.width = out[0]), (canvas.height = out[1]);
    let framed = false;
    try { framed = Boolean(pane?.on && pane.begin(width, height)); } catch (error) { pane.fail(error); }
    gl.viewport(0, 0, width, height);
    const use = (name) => {
      const { program, at: u } = programs[name];
      gl.useProgram(program);
      gl.uniform2f(u.uRes, width, height);
      gl.uniform3f(u.uOrb, (seen.x + cam.x) * scale, (seen.y + cam.y) * scale, seen.r * grip.zoom * cam.k * scale * (1 + amp * 0.03 * voiced - amp * 0.012 * (1 - voiced)));
      gl.uniform3fv(u.uA, now.a);
      gl.uniform3fv(u.uB, now.b);
      gl.uniform1f(u.uTime, time);
      gl.uniform1f(u.uSpin, spin);
      gl.uniform1f(u.uFlow, flow);
      gl.uniform1f(u.uTurb, now.turb);
      gl.uniform1f(u.uRing, now.ring);
      gl.uniform1f(u.uLens, now.lens);
      gl.uniform1f(u.uKnot, now.knot);
      gl.uniform1f(u.uTumble, tumble);
      gl.uniform1f(u.uRace, now.race);
      gl.uniform1f(u.uVoice, voiced);
      gl.uniform1fv(u.uBand, heard);
      gl.uniform1f(u.uCore, now.core);
      gl.uniform1f(u.uWork, now.work);
      gl.uniform1f(u.uAmp, amp);
      gl.uniform1f(u.uWave, wave);
      gl.uniform1f(u.uUnit, scale);
      gl.uniform1f(u.uFree, eased.free < 0.004 ? 0 : eased.free);
      gl.uniform1f(u.uCrack, eased.crack);
      gl.uniform1f(u.uShield, eased.shield);
      gl.uniform1f(u.uAsk, eased.ask);
      gl.uniform2f(u.uLook, eased.x, eased.y);
      gl.uniform2f(u.uDepth, eased.dx, eased.dy);
      gl.uniform2f(u.uTurn, grip.x, grip.y);
      const to = u.uGo && melt.now > 0.001 ? core() : [0, 0];
      gl.uniform4f(u.uGo, to[0] * scale, to[1] * scale, melt.opens ? 1 : 0, melt.now);
      return u;
    };
    const city = window.jinn.city;
    if (city) city.draw(dt, { left: goal.left, right: goal.right, bottom: goal.height }, width, height, scale);
    else {
      gl.disable(gl.BLEND);
      use("room");
      gl.bindVertexArray(empty);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      use("stars");
      gl.bindVertexArray(stars);
      gl.drawArrays(gl.POINTS, 0, STARS);
    }
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    if (!bare) {
      use("glass");
      gl.bindVertexArray(empty);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
    if (!city) {
      const u = use("streams");
      gl.uniform4f(u.uRoom, seen.left * scale, seen.right * scale, goal.top * scale, goal.height * scale);
      gl.uniform4fv(u.uPulse, pulseData);
      gl.bindVertexArray(streams);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, streamData.length / 4);
    }
    use("cloud");
    gl.bindVertexArray(cloud);
    gl.drawArrays(gl.POINTS, 0, Math.round(PARTICLES * (melt.now >= 1 ? 0 : 1 - 0.6 * melt.now)));
    // At home the ball is clear water with an eye in it (31 Dec 2026: “the simple one is good”); the net of notes is seen in the mind.
    if (net.nodes && melt.opens && melt.now > 0.01 && melt.now < 0.99) {
      use("threads");
      gl.bindVertexArray(net.threads);
      gl.bindBuffer(gl.ARRAY_BUFFER, net.endsBuffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, net.ends.subarray(0, net.links * 8));
      gl.drawArraysInstanced(gl.LINES, 0, BENDS * 2, net.links);
      use("net");
      gl.bindVertexArray(net.stars);
      gl.bindBuffer(gl.ARRAY_BUFFER, net.starsBuffer);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, net.at.subarray(0, net.nodes * 4));
      gl.drawArrays(gl.POINTS, 0, net.nodes);
    }

    if (window.jinn.paint) { // the rings, the steps, the mind: what is drawn with the pencil
      for (const layer of scene.layers) layer(dt);
      window.jinn.paint.flush(scale);
    }
    if (framed) { // the room is ready: now the panes of glass over it
      const b = scene.ball(), under = melt.now > 0.5 && city?.show > 0.3 && city.jinnAt(); // when it swims, the light comes from there
      try { pane.end(dt, width, height, { out, orb: under && under[2] ? [under[0], under[1], 40] : [b.x, b.y, b.r], seen: 1 - melt.now, voice: Math.min(1, amp * 1.6), ball: under && under[2] ? [under[0], under[1], 60] : [b.x, b.y, b.r], state, asks: Boolean(marks.ask) }); } catch (error) { pane.fail(error); }
    }
    count(at, quiet && !scene.busy);
  }

  // Frame rate, and a lower resolution if this computer cannot keep up.
  let frames = 0;
  let since = 0;
  let slow = 0;
  // A start, a window that comes back or changes its size, a microphone that opens: for a moment every computer misses pictures then. That
  // says nothing about it. Until 31 Dec 2026 each of these moments made the eye coarser, and that was even remembered.
  let settled = performance.now() + 6000;
  const settle = (ms = 4000) => (settled = Math.max(settled, performance.now() + ms));
  scene.settle = settle;
  document.addEventListener("visibilitychange", () => settle()), addEventListener("resize", () => settle()), addEventListener("focus", () => settle(2500));
  function count(at, quiet) {
    frames++;
    if (at < settled || at - since > 2500) return void ((frames = 0), (since = at), (slow = 0));
    if (at - since < 800) return;
    const fps = Math.round((frames * 1000) / (at - since));
    frames = 0;
    since = at;
    scene.fps = fps;
    if (quiet) return;
    // Sixty are wanted. When they are missed twice in a row the picture is drawn with fewer points; when
    // there is room again for a while, with more.
    slow = fps < 56 ? Math.max(1, slow + 1) : fps > 58 ? Math.min(0, slow - 1) : slow;
    if (slow >= 4 && quality > 0.7) (quality = Math.max(0.7, quality - 0.1)), (slow = 0), keepFine();
    else if (!windows && slow <= -8 && quality < 1) // there every new size may be seen as a flash
      (quality = Math.min(1, quality + 0.05)), (slow = -4), keepFine();
  }
  const keepFine = () => { try { localStorage.setItem(FINE, quality.toFixed(2)); } catch { /* a private window */ } };
  canvas.addEventListener("webglcontextlost", (event) => event.preventDefault());
  canvas.addEventListener("webglcontextrestored", () => {
    try { sessionStorage.setItem(LOST, JSON.stringify([...lost, Date.now()])); } catch { /* then it only starts again */ }
    console.warn(`The graphics were lost (${lost.length + 1})`);
    location.reload();
  });
  requestAnimationFrame(draw);
})();
