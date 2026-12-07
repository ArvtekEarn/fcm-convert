"""Write synthetic .fcm/.vcm fixtures following the open-fcm layout (docs/format.md), with known geometry.
Usage: python3 tests/make_fixtures.py  -> tests/fixtures/*.fcm, *.vcm"""
import struct, os, math
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures')
u32 = lambda x: struct.pack('<I', x); i32 = lambda x: struct.pack('<i', x); f32 = lambda x: struct.pack('<f', x)
def utf16(s): return bytes([len(s)]) + b''.join(struct.pack('<H', ord(c)) for c in s)
def bmp():  # 88x88 1-bit, black frame
    w = h = 88; row = 12; px = bytearray(b'\xff' * row * h)
    for y in range(h):
        for x in range(w):
            if x in (0, w - 1) or y in (0, h - 1): px[y * row + x // 8] &= ~(0x80 >> (x % 8))
    head = b'BM' + u32(62 + len(px)) + u32(0) + u32(62) + u32(40) + i32(w) + i32(h) + struct.pack('<HH', 1, 1) + u32(0) + u32(len(px)) + u32(2835) * 2 + u32(2) * 2 + b'\0\0\0\0\xff\xff\xff\0'
    return head + bytes(px)
def path(tool, start, outlines):
    b = u32(4) + u32(tool) + u32(len(outlines)) + u32(0) + u32(0x3f000000) + i32(start[0]) + i32(start[1])
    for kind, segs in outlines:
        b += u32(kind) + u32(len(segs))
        for s in segs: b += b''.join(i32(v) for p in s for v in p)
    return b
def piece(m, paths):
    b = u32(0) * 2 + u32(1000) + u32(1000) + (u32(1) + b''.join(f32(v) for v in m) if m else u32(0)) + u32(0) * 3 + u32(4) + u32(0) + u32(len(paths))
    for p in paths: b += u32(len(p)) + p
    return b
def fcm(name, pieces, vcm=False, w=29667, h=29880):
    dyn = b'\0' * 8 + utf16(name) + utf16('') + utf16('') + bytes([3, 3]) + u32(len(bmp())) + bmp() + b'1APP' + u32(1) + u32(1 if vcm else 0)
    out = (b'#VCM' if vcm else b'#FCM') + b'0100' + u32(0) + u32(len(dyn)) + dyn
    out += u32(0x38 if vcm else 0x10) + u32(0) + u32(w) + u32(h) + u32(0)
    if vcm: out += u32(1) + u32(4) + b''.join(i32(a) + i32(b) for a, b in ((1000, 1000), (20000, 1000), (20000, 27000), (1000, 27000)))
    out += u32(len(pieces)); off = 0
    for p in pieces: out += u32(off); off += len(p)
    out += u32(off) + u32(len(pieces)) + b''.join(struct.pack('<H', i) for i in range(len(pieces))) + b''.join(pieces)
    return out
CUT, DRAW, OPEN = 2, 4, 1
sq = lambda: path(CUT, (-500, -500), [(0, [((500, -500),), ((500, 500),), ((-500, 500),), ((-500, -500),)])])
k = 0.5522847498 * 1000  # circle r=10 mm as 4 cubics
circle = path(CUT, (1000, 0), [(1, [((1000, int(k)), (int(k), 1000), (0, 1000)), ((-int(k), 1000), (-1000, int(k)), (-1000, 0)),
                                   ((-1000, -int(k)), (-int(k), -1000), (0, -1000)), ((int(k), -1000), (1000, -int(k)), (1000, 0))])])
line = path(CUT | OPEN, (0, 0), [(0, [((2000, 0),)])])
c, s = math.cos(math.radians(30)), math.sin(math.radians(30))
files = {
    'square-10mm-at-50.fcm': fcm('square', [piece([1, 0, 0, 1, 5000, 5000], [sq()])]),
    'circle-r10-at-100-60.fcm': fcm('circle', [piece([1, 0, 0, 1, 10000, 6000], [circle])]),
    'rotated-square-30deg.fcm': fcm('rot', [piece([c, s, -s, c, 3000, 3000], [sq()])]),
    'mixed-3-pieces.fcm': fcm('mixed', [piece([1, 0, 0, 1, 5000, 5000], [sq()]), piece(None, [line]), piece([2, 0, 0, 2, 15000, 15000], [circle, path(DRAW, (0, 0), [(0, [((100, 100),), ((0, 200),)])])])]),
    'print-and-cut.vcm': fcm('pnc', [piece([1, 0, 0, 1, 8000, 8000], [sq()])], vcm=True, w=21000, h=29700),
}
os.makedirs(here, exist_ok=True)
for n, b in files.items(): open(os.path.join(here, n), 'wb').write(b)
print('wrote', len(files))
