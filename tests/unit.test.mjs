// node --test tests/  : exact geometry on the synthetic fixtures (make_fixtures.py) and error handling.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseFcm, FcmError } from '../lib/fcm.js';
import { bounds, toSvg } from '../lib/svg.js';
import { toDxf, polylines } from '../lib/dxf.js';
import { toPdf } from '../lib/pdf.js';
const fx = (n) => parseFcm(readFileSync(new URL(`fixtures/${n}`, import.meta.url)));
const near = (a, b, eps = 1e-3) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);
const nearBox = (b, e) => ['minX', 'minY', 'maxX', 'maxY'].forEach((k, i) => near(b[k], e[i]));

test('square: page, position, closed, no duplicate end point', () => {
  const d = fx('square-10mm-at-50.fcm');
  assert.equal(d.variant, 'FCM'); assert.equal(d.name, 'square');
  near(d.page.widthMm, 296.67); near(d.page.heightMm, 298.8);
  assert.equal(d.shapes.length, 1);
  const sp = d.shapes[0].path.subpaths[0];
  assert.equal(sp.closed, true); assert.equal(sp.points.length, 4);
  nearBox(bounds(d.shapes), [45, 45, 55, 55]);
  assert.match(toSvg(d), /width="296.67mm" height="298.8mm"/);
  assert.match(toSvg(d), /d="M45 45L55 45L55 55L45 55Z"/);
});
test('circle: Bézier handles kept, exact bounds', () => {
  const d = fx('circle-r10-at-100-60.fcm');
  nearBox(bounds(d.shapes), [90, 50, 110, 70]);
  const pts = d.shapes[0].path.subpaths[0].points;
  assert.equal(pts.length, 4); assert.ok(pts[0].in && pts[0].out);
  // flattened points all within 0.02 mm of the radius (cubic approximation error is ~0.0027 % of r)
  for (const [x, y] of polylines(d.shapes[0].path, 0.01)[0].points) near(Math.hypot(x - 100, y - 60), 10, 0.02);
});
test('rotation transform', () => {
  const d = fx('rotated-square-30deg.fcm');
  const h = 5 * (Math.cos(Math.PI / 6) + Math.sin(Math.PI / 6));
  nearBox(bounds(d.shapes), [30 - h, 30 - h, 30 + h, 30 + h]);
});
test('several pieces, no transform, scale 2, open line, draw tool', () => {
  const d = fx('mixed-3-pieces.fcm');
  assert.equal(d.shapes.length, 4);
  const line = d.shapes[1].path.subpaths[0];
  assert.equal(line.closed, false); assert.deepEqual(line.points.map((p) => [p.x, p.y]), [[0, 0], [20, 0]]);
  nearBox(bounds([d.shapes[2]]), [130, 130, 170, 170]);
  assert.deepEqual(d.tools.sort(), ['cut', 'draw']);
  const dxf = toDxf(d); assert.equal(dxf.split('\r\nPOLYLINE\r\n').length - 1, 4);
});
test('print-and-cut .vcm: page from file, flag set', () => {
  const d = fx('print-and-cut.vcm');
  assert.equal(d.variant, 'VCM'); assert.equal(d.printAndCut, true);
  assert.deepEqual(d.page, { widthMm: 210, heightMm: 297 });
  nearBox(bounds(d.shapes), [75, 75, 85, 85]);
  const pdf = new TextDecoder('latin1').decode(toPdf(d));
  assert.match(pdf, /MediaBox \[0 0 595.276 841.89\]/);
});
test('thumbnail is the BMP from the file', () => {
  const t = fx('square-10mm-at-50.fcm').thumbnail;
  assert.equal(String.fromCharCode(t[0], t[1]), 'BM'); assert.equal(t.length, 62 + 12 * 88);
});
test('bad files raise FcmError, never hang', () => {
  assert.throws(() => parseFcm(new TextEncoder().encode('silhouette05;' + ' '.repeat(100))), FcmError);
  assert.throws(() => parseFcm(new Uint8Array(4)), FcmError);
  const good = readFileSync(new URL('fixtures/mixed-3-pieces.fcm', import.meta.url));
  for (let n = 4; n < good.length; n += 7) assert.throws(() => parseFcm(good.subarray(0, n)), FcmError, `truncated at ${n}`);
  // random corruption: either parses or throws FcmError/RangeError-free
  for (let seed = 1; seed < 300; seed++) {
    const b = Uint8Array.from(good); let x = seed;
    for (let k = 0; k < 4; k++) { x = (x * 1103515245 + 12345) >>> 0; b[x % b.length] ^= (x >> 8) & 0xff; }
    try { parseFcm(b); } catch (e) { assert.ok(e instanceof FcmError, `${seed}: ${e}`); }
  }
});
