/* ---------- the flight: each key says what to look at, and where the camera stands around it ----------
   s = trail mile to look at, or p = [lon, lat, metres]. a = compass side the camera is on, e = degrees up, d = km away, h = clock */
var MI = 1.609344, K = [
  { t: 0, p: [-115.430, 40.500, 2300], a: 206, e: 7, d: 56, u: .15, h: 3.95 }, { t: 18, p: [-115.490, 40.332, 2420], a: 262, e: 3, d: 7, u: .37, h: 4.80 }, { t: 31, s: 0, a: 200, e: 13, d: 2.4, h: 5.46 },
  { t: 40, s: .35, a: 205, e: 17, d: 1.5, h: 5.60 }, { t: 53, s: 3.6, a: 150, e: 17, d: 2.2 }, { t: 67, s: 7.2, a: 62, e: 20, d: 3.4 }, { t: 82, s: 11.2, a: 285, e: 17, d: 2.0 }, { t: 95, s: 13.6, a: 262, e: 15, d: 1.7 },
  { t: 107, s: 15.75, a: 232, e: 13, d: 1.0 }, { t: 116, s: 16.35, a: 208, e: 24, d: .95 }, { t: 127, s: 16.92, a: 62, e: 15, d: .95, n: 'Overland Lake' }, { t: 139, s: 16.97, a: 38, e: 6, d: .19, u: .22, n: 'Overland Lake' }, { t: 151, s: 18.3, a: 78, e: 20, d: 2.2 },
  { t: 166, s: 21.6, a: 118, e: 19, d: 3.0 }, { t: 181, s: 24.9, a: 160, e: 17, d: 2.5 }, { t: 194, s: 27.35, a: 196, e: 15, d: 1.5 }, { t: 207, s: 27.6, a: 322, e: 17, d: 2.7 }, { t: 221, s: 31.0, a: 300, e: 24, d: 1.8 },
  { t: 233, s: 32.55, a: 214, e: 13, d: 1.05, n: 'Liberty Lake' }, { t: 244, s: 33.27, a: 188, e: 19, d: .95 }, { t: 257, s: 34.5, a: 52, e: 10, d: .62, n: 'Lamoille Lake' }, { t: 268, s: 36.62, a: 24, e: 14, d: 1.9 }, { t: 274, s: 36.655, a: 14, e: 14, d: 2.6, h: 11.76 },
  { t: 284, p: [-115.402, 40.640, 2650], a: 352, e: 13, d: 8.8, h: 14.6 }, { t: 300, p: [-115.425, 40.630, 2650], a: 322, e: 21, d: 17, h: 16.4 }, { t: 314, p: [-115.430, 40.590, 2850], a: 292, e: 12, d: 21, h: 18.75 }, { t: 327, p: [-115.430, 40.555, 2850], a: 280, e: 8, d: 25, h: 19.42 }, { t: 340, p: [-115.430, 40.540, 2900], a: 270, e: 7, d: 29, h: 19.70 }
], END = 340;
var CH = [
  [0, 'The Ruby Crest', 'A wall of mountains in northeastern Nevada, well before sunrise on August 1. A trail runs along the top of it for 36.7 miles.', 'Before dawn'],
  [30, 'Harrison Pass, 5:33 am', 'Cole Campbell started here on August 1, 2024, and set the fastest known time. The light on the trail is him. The thin moon and Jupiter you just passed were up in the east that morning.', 'Harrison Pass'],
  [56, 'First sun', 'The first six miles follow an old two-track, up and around Green Mountain, while the shadow of the range pulls back across Huntington Valley.', 'First sun'],
  [78, 'Three forks of Smith Creek', 'The low end is sage, aspen and running water. Every tree here stands where the laser hit one.', 'Smith Creek'],
  [110, 'Overland Lake', 'Over the pass and there it is. Campbell got here in 2 hours 50 minutes, then stopped for seven more to fill his flasks. The next stretch is why.', 'Overland Lake'],
  [148, 'The dry part', 'About eleven miles with no dependable water, half of it above 10,000 feet. Ruby Valley is on one side and the South Fork country on the other.', 'The dry part'],
  [190, 'Wines Peak', 'The high point of the trail, 27 miles in. You can see almost all of it from here, behind you and ahead.', 'Wines Peak'],
  [216, 'The lakes', 'North Furlong, Castle, Favre, Liberty. Glaciers dug every one of these bowls.', 'The lakes'],
  [241, 'Liberty Pass', 'Five hours and 47 minutes on his watch. From here it is all downhill, past Lamoille Lake and the Dollar Lakes.', 'Liberty Pass'],
  [263, 'Roads End', '6 hours, 12 minutes, 22 seconds. Anna Fisher set the women’s record, 8:21:17, exactly one year later. Nevada Trail Finder splits it into four days.'],
  [280, 'Twenty thousand years ago', 'More than 130 glaciers filled the canyons here and in the range next door, and a lake of about 425 square miles covered Ruby Valley. This ice is a computer model, set to match what geologists have mapped.', 'Ice age'],
  [311, 'Last light', 'I fastpacked this alone around 2014, after fires in the Sierra sent me east instead. I still think about it.', 'Last light']
];
var KP; function prep() {
  KP = K.map(function (k, i) { var o = Object.assign({}, k); if (k.p) { var w = world(k.p[0], k.p[1]); o.c = [w[0], w[1], k.p[2] / 1000]; } else { o.km = k.s * MI; o.c = trailAt(o.km, TRs); } o.ox = o.oz = o.oy = 0; if (k.n) { var L = D.lakes.filter(function (l) { return l.n === k.n; })[0]; o.ox = L.c[0] - o.c[0]; o.oz = L.c[1] - o.c[1]; o.oy = L.y - o.c[2]; } o.u = k.u || .03; return o; }); for (var i = 1; i < KP.length; i++) { while (KP[i].a - KP[i - 1].a > 180) KP[i].a -= 360; while (KP[i].a - KP[i - 1].a < -180) KP[i].a += 360; }
  KP.forEach(function (k) { if (k.h === undefined) k.h = 5.55 + D.runners[0].t / 3600 * frac(k.km); k.ld = Math.log(k.d); k.cx = k.c[0]; k.cz = k.c[1]; k.cy = k.c[2]; });
  // lift the camera wherever a ridge would block the view, then smooth the lift so it never jumps
  var n = Math.ceil(END * 2) + 1, L = new Float32Array(n), i2; for (i2 = 0; i2 < n; i2++) { var up = 0; for (var q = 0; q < 26; q++) { var P = rig(i2 / 2, up); if (clear(P.p, P.l)) break; up += 1.7; } L[i2] = up; } var M = L.map(function (v, i) { var m = 0; for (var j = -5; j <= 5; j++) m = Math.max(m, L[clamp(i + j, 0, n - 1)]); return m; }); LIFT = M.map(function (v, i) { var a = 0, w = 0; for (var j = -9; j <= 9; j++) { var g = Math.exp(-j * j / 28); a += M[clamp(i + j, 0, n - 1)] * g; w += g; } return a / w; });
}
var LIFT = null; function clear(p, l) { for (var k = 1; k < 30; k++) { var f = k / 30, x = mixn(p.x, l.x, f), y = mixn(p.y, l.y, f), z = mixn(p.z, l.z, f); if (heightAt(x, z) / 1000 > y - .03 * (1 - f) + (f > .86 ? .03 : 0)) return false; } return heightAt(p.x, p.z) / 1000 < p.y - Math.min(.06, p.distanceTo(l) * .07); }
function herm(c, t) { // smooth curve through the keys that never swings past one
  var i = 0; while (i < KP.length - 2 && KP[i + 1].t <= t) i++; var a = KP[i], b = KP[i + 1], h = b.t - a.t, u = clamp((t - a.t) / h, 0, 1), s = function (j) { return (KP[j + 1][c] - KP[j][c]) / (KP[j + 1].t - KP[j].t); }, T = function (j) { if (j === 0) return s(0) * .6; if (j === KP.length - 1) return 0; var p = s(j - 1), q = s(j); if (p * q <= 0) return 0; var w1 = KP[j + 1].t - KP[j].t, w0 = KP[j].t - KP[j - 1].t; return 3 * (w0 + w1) / ((2 * w1 + w0) / p + (w1 + 2 * w0) / q); }, m0 = T(i), m1 = T(i + 1), u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * a[c] + (u3 - 2 * u2 + u) * h * m0 + (-2 * u3 + 3 * u2) * b[c] + (u3 - u2) * h * m1;
}
function hermK(c, t, i0, i1) { var full = KP; KP = full.slice(i0, i1 + 1); var v = herm(c, t); KP = full; return v; }
var ON0 = 2, ON1 = K.findIndex(function (k) { return k.h === 11.76; }); function kmAt(t) { return hermK('km', clamp(t, K[ON0].t, K[ON1].t), ON0, ON1); }
function rig(t, up) {
  var a = herm('a', t) * Math.PI / 180, e = (herm('e', t) + (up === undefined ? (LIFT ? mixn(LIFT[Math.min(LIFT.length - 1, Math.floor(t * 2))], LIFT[Math.min(LIFT.length - 1, Math.floor(t * 2) + 1)], t * 2 % 1) : 0) : up)) * Math.PI / 180, d = Math.exp(herm('ld', t)) * (innerWidth < innerHeight ? 1.16 : 1), c;
  if (t >= K[ON0].t && t <= K[ON1].t) { c = trailAt(kmAt(t), TRs); c = [c[0] + herm('ox', t), c[1] + herm('oz', t), c[2] + herm('oy', t)]; } else c = [herm('cx', t), herm('cz', t), herm('cy', t)]; var l = new THREE.Vector3(c[0], Math.max(c[2] + d * herm('u', t), heightAt(c[0], c[1]) / 1000 + .015), c[1]); return { p: new THREE.Vector3(c[0] + Math.sin(a) * Math.cos(e) * d, Math.max(c[2], heightAt(c[0], c[1]) / 1000) + Math.sin(e) * d, c[1] - Math.cos(a) * Math.cos(e) * d), l: l };
}
function pose(t) { var P = rig(t), p = P.p, q = 0; for (var i = 0; i < 9; i++) { var r = i ? .07 : 0; q = Math.max(q, heightAt(p.x + Math.cos(i * .785) * r, p.z + Math.sin(i * .785) * r)); } p.y = Math.max(p.y, q / 1000 + clamp(p.distanceTo(P.l) * .07, .013, .045)); return P; }
function clockAt(t) { if (t > K[ON0].t && t < K[ON1].t) { var h0 = 5.55 + D.runners[0].t / 3600 * frac(kmAt(t)); return mixn(herm('h', t), h0, ss(K[ON0].t, K[ON0].t + 8, t)); } return herm('h', t); }
function iceAt(t) { return ss(280, 288, t) * (1 - ss(299, 312, t)); }

var PL = [
  { id: 'all', n: 'The whole crest', c: [-115.43, 40.50], d: 40, el: .42, az: 4.4, t: ['Harrison Pass is at the south end, Lamoille Canyon at the north. The orange line is the trail, 36.7 miles as mapped.'] },
  { id: 'harrison', n: 'Harrison Pass', c: [-115.5105, 40.3255], d: 4, el: .32, az: 5.93, t: ['The south end, on the road between Jiggs and Ruby Valley. The first few miles follow a rough two-track. The official trailhead is about three miles in, which is why nobody agrees on the length.'] },
  { id: 'smith', n: 'Smith Creek', c: [-115.5095, 40.4440], d: 3.6, el: .5, az: 4.6, t: ['Three forks of Smith Creek come off the west side here, in aspen and willow. This is the green end of the trail.', 'Try <strong>October</strong> below. The color comes from real satellite pictures.'] },
  { id: 'overland', n: 'Overland Lake', c: [-115.4567, 40.4597], d: 1.35, el: .30, az: 2.26, t: ['A lake in a stone bowl at about {overland} feet, 17 miles from Harrison Pass. Fill up. Heading north, the next dependable water is about eleven miles on.'] },
  { id: 'king', n: 'King Peak', c: [-115.4706, 40.4766], d: 3.6, el: .42, az: 1.5, t: ['The big peak over the middle of the trail. The path stays on the east side below it and then climbs onto the crest itself.'] },
  { id: 'wines', n: 'Wines Peak', c: [-115.4048, 40.5485], d: 2.8, el: .36, az: 2.9, t: ['The trail’s high point, {wines} feet where the path crosses. Snowcocks live up here. They are big gray birds from the Himalaya, brought to Nevada in the 1960s and 70s.'] },
  { id: 'favre', n: 'Favre and Castle', c: [-115.3975, 40.5712], d: 2.4, el: .42, az: 4.19, t: ['Two lakes at the head of Kleckner Canyon, just over Liberty Pass from the road. Most of the people you meet on the trail are between here and there.'] },
  { id: 'liberty', n: 'Liberty Lake', c: [-115.3945, 40.5816], d: 1.5, el: .30, az: 5.69, t: ['A deep blue bowl at {liberty} feet, with Liberty Pass in the notch right above it.'] },
  { id: 'lamoille', n: 'Lamoille Lake', c: [-115.3930, 40.5928], d: 1.4, el: .28, az: 2.23, t: ['Two miles up from the road, past the Dollar Lakes, and the easiest of the big ones to walk to.'] },
  { id: 'canyon', n: 'Lamoille Canyon', c: [-115.4050, 40.6420], d: 8, el: .30, az: 3.28, t: ['A glacier carved this one: straight, deep, round at the bottom. Turn on <strong>Ice age</strong> to put it back.'] },
  { id: 'dome', n: 'Ruby Dome', c: [-115.4753, 40.6217], d: 4.6, el: .30, az: 4.54, t: ['The highest point in the range, {dome} feet at the top laser point.'] },
  { id: 'marsh', n: 'Ruby Valley', c: [-115.4000, 40.3600], d: 15, el: .42, az: 4.37, t: ['Snow on the Rubies sinks into the rock and comes out as springs along the foot of the range. They keep the marshes at Ruby Lake National Wildlife Refuge wet, just south of here, in the middle of a desert.'] }
];
