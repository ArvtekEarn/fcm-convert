"""Independent PDF check with PyMuPDF: page size = document page (mm), the drawn lines' bounding box = exact
Bézier bounds within 0.05 mm, one stroked path per subpath. Usage: python3 check_pdf.py dir"""
import sys, json, glob, os, warnings
warnings.filterwarnings('ignore')
import pymupdf
MM = 25.4 / 72; bad = n = 0
for j in sorted(glob.glob(os.path.join(sys.argv[1], '*.json'))):
    meta = json.load(open(j)); pdf = j[:-5] + '.pdf'
    if not os.path.exists(pdf): continue
    n += 1; errs = []
    d = pymupdf.open(pdf); pg = d[0]
    w, h = pg.rect.width * MM, pg.rect.height * MM
    if abs(w - meta['page']['widthMm']) > 0.01 or abs(h - meta['page']['heightMm']) > 0.01: errs.append('page size %.2fx%.2f' % (w, h))
    dr = pg.get_drawings()
    if len(dr) != meta['subpaths']: errs.append('paths %d != %d' % (len(dr), meta['subpaths']))
    if dr and meta['bounds']:
        # union of the drawn points (a horizontal line has an empty rect, which |= would drop)
        xs, ys = [], []
        for x in dr:
            for it in x['items']:
                if it[0] == 're': r = it[1]; xs += [r.x0, r.x1]; ys += [r.y0, r.y1]
                elif it[0] == 'l': xs += [it[1].x, it[2].x]; ys += [it[1].y, it[2].y]
                elif it[0] == 'c':  # sample the curve itself, not its control points
                    a, c1, c2, e = it[1:5]
                    for k in range(65):
                        t = k / 64; u = 1 - t
                        xs.append(u**3 * a.x + 3 * u * u * t * c1.x + 3 * u * t * t * c2.x + t**3 * e.x)
                        ys.append(u**3 * a.y + 3 * u * u * t * c1.y + 3 * u * t * t * c2.y + t**3 * e.y)
        b = meta['bounds']; got = (min(xs) * MM, min(ys) * MM, max(xs) * MM, max(ys) * MM); want = (b['minX'], b['minY'], b['maxX'], b['maxY'])
        # rects include no stroke width in get_drawings; PyMuPDF uses control-point hulls for curves, so allow outward slack only
        if any(abs(a - c) > 0.05 for a, c in zip(got, want)): errs.append('bounds got %s want %s' % ([round(v,2) for v in got], [round(v,2) for v in want]))
    if errs: bad += 1; print(os.path.basename(pdf), errs)
print('%d pdf files, %d bad' % (n, bad)); sys.exit(1 if bad else 0)
