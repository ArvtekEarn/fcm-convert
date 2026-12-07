// Reader for Brother ScanNCut .fcm (cut) and .vcm (print-and-cut) files.
// Layout ported from open-fcm by markury (MIT, github.com/markuryy/open-fcm, docs/format.md); see NOTICE.
// Output uses the same document model as the studio3 converter: page in mm, shapes with subpaths of points
// {x, y, in?, out?} (Bézier handles relative to the point), y pointing down, millimetres.

export class FcmError extends Error {
  constructor(message) { super(message); this.name = 'FcmError'; }
}

// Path tool flags (open-fcm path-tool.ts)
export const TOOL = {
  OPEN: 0x0001, CUT: 0x0002, DRAW: 0x0004, SEAM: 0x0008, RHINESTONE: 0x0010, FILL: 0x0020,
  DRAW_ONLY: 0x1000, EMBOSS: 0x2000, FOIL: 0x4000, PERFORATE: 0x8000,
};
const NO_RHINESTONE = 0x3f000000;
const UNIT = 0.01; // file units are 1/100 mm

class Reader {
  constructor(bytes, start = 0, end = bytes.length) {
    this.b = bytes; this.v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    this.p = start; this.end = end;
  }
  need(n) { if (this.p + n > this.end) throw new FcmError('file is truncated'); }
  u8() { this.need(1); return this.v.getUint8(this.p++); }
  u16() { this.need(2); const x = this.v.getUint16(this.p, true); this.p += 2; return x; }
  u32() { this.need(4); const x = this.v.getUint32(this.p, true); this.p += 4; return x; }
  i32() { this.need(4); const x = this.v.getInt32(this.p, true); this.p += 4; return x; }
  f32() { this.need(4); const x = this.v.getFloat32(this.p, true); this.p += 4; return x; }
  bytes(n) { this.need(n); const x = this.b.subarray(this.p, this.p + n); this.p += n; return x; }
  ascii(n) { return String.fromCharCode(...this.bytes(n)); }
  sub(n) { this.need(n); const r = new Reader(this.b, this.p, this.p + n); this.p += n; return r; }
  utf16() { const n = this.u8(); let s = ''; for (let i = 0; i < n; i++) s += String.fromCharCode(this.u16()); return s; }
  point() { return [this.i32(), this.i32()]; }
}

/** @param {Uint8Array} bytes */
export function parseFcm(bytes) {
  const r = new Reader(bytes);
  if (bytes.length < 16) throw new FcmError('file is too short');
  const tag = r.ascii(4);
  if (tag !== '#FCM' && tag !== '#VCM') throw new FcmError(`not a ScanNCut file (starts with "${tag.replace(/[^\x20-\x7e]/g, '?')}")`);
  const variant = tag.slice(1);
  r.ascii(4); // version, usually "0100"
  r.u32(); // content id
  // dynamic header
  const h = r.sub(r.u32());
  h.bytes(8); // short name
  const name = h.utf16(), author = h.utf16(), copyright = h.utf16();
  h.u8(); h.u8(); // thumbnail block size
  const thumbLen = h.u32();
  const thumb = h.bytes(thumbLen);
  const thumbnail = thumb.length > 54 && thumb[0] === 0x42 && thumb[1] === 0x4d ? thumb.slice() : null; // "BM"
  // cut data
  const fileType = r.u32();
  if (fileType !== 0x10 && fileType !== 0x38) throw new FcmError(`unknown file type 0x${fileType.toString(16)}`);
  r.u32(); // mat id
  const cutW = r.u32(), cutH = r.u32();
  r.u32(); // seam allowance width
  if (fileType === 0x38) { r.u32(); const n = r.u32(); if (n > 64) throw new FcmError('bad alignment data'); for (let i = 0; i < n; i++) r.point(); }
  // piece table
  const nOff = r.u32();
  if (nOff > 100000) throw new FcmError('bad piece table');
  const offsets = []; for (let i = 0; i < nOff; i++) offsets.push(r.u32());
  const total = r.u32();
  const nIds = r.u32(); if (nIds > 100000) throw new FcmError('bad piece table');
  for (let i = 0; i < nIds; i++) r.u16();
  const base = r.p;
  r.need(total);
  const shapes = [];
  const tools = new Set();
  offsets.forEach((off, i) => {
    if (off > total) throw new FcmError('bad piece offset');
    shapes.push(...readPiece(new Reader(bytes, base + off, base + total), i, tools));
  });
  return {
    variant, name, author, copyright, thumbnail, printAndCut: fileType === 0x38,
    page: cutW && cutH ? { widthMm: cutW * UNIT, heightMm: cutH * UNIT } : null,
    shapes, tools: [...tools],
  };
}

function readPiece(r, index, tools) {
  r.bytes(8); // reserved
  r.u32(); r.u32(); // width, height
  let m = [1, 0, 0, 1, 0, 0];
  if (r.u32()) m = [r.f32(), r.f32(), r.f32(), r.f32(), r.f32(), r.f32()];
  if (!m.every(Number.isFinite)) throw new FcmError('bad piece transform');
  r.u32(); r.u32(); r.u32(); // expansion/reduction limits, restriction flags
  r.bytes(r.u32()); // label
  const n = r.u32();
  const out = [];
  const tx = (x, y) => ({ x: (m[0] * x + m[2] * y + m[4]) * UNIT, y: (m[1] * x + m[3] * y + m[5]) * UNIT });
  for (let k = 0; k < n; k++) {
    const pr = r.sub(r.u32());
    if (pr.u32() !== 4) throw new FcmError('bad path tool');
    const tool = pr.u32();
    const nOutlines = pr.u32(), nStones = pr.u32();
    pr.u32(); // rhinestone diameter
    if (nOutlines === 0) continue;
    const start = pr.point();
    const pts = [{ ...tx(...start) }];
    for (let o = 0; o < nOutlines; o++) {
      const kind = pr.u32(), count = pr.u32();
      if (kind > 1) throw new FcmError(`unknown outline type ${kind}`);
      for (let s = 0; s < count; s++) {
        if (kind === 0) { pts.push(tx(...pr.point())); continue; }
        const c1 = tx(...pr.point()), c2 = tx(...pr.point()), end = tx(...pr.point());
        const prev = pts[pts.length - 1];
        prev.out = [c1.x - prev.x, c1.y - prev.y];
        end.in = [c2.x - end.x, c2.y - end.y];
        pts.push(end);
      }
    }
    const closed = !(tool & TOOL.OPEN);
    if (closed && pts.length > 2) {
      const a = pts[0], z = pts[pts.length - 1];
      if (Math.abs(a.x - z.x) < 1e-6 && Math.abs(a.y - z.y) < 1e-6) { if (z.in) a.in = z.in; pts.pop(); }
    }
    for (const [name, bit] of Object.entries(TOOL)) if (bit !== TOOL.OPEN && tool & bit) tools.add(name.toLowerCase());
    out.push({ name: `piece ${index + 1}`, tool, effects: [], path: { subpaths: [{ closed, points: pts }] } });
    void nStones;
  }
  return out;
}
