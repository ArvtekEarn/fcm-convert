"""Browser test: serve dist/, open the French page, convert 3 fixtures + 1 bad file, download SVG, DXF, PDF, PNG,
ZIP and check them. Usage: python3 build.py && python3 tests/e2e.py"""
import os, threading, http.server, functools, zipfile, tempfile, ezdxf, pymupdf
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.join(here, '..', 'dist')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=root))
threading.Thread(target=srv.serve_forever, daemon=True).start()
port = srv.server_address[1]
fx = [os.path.join(here, 'fixtures', f) for f in ('mixed-3-pieces.fcm', 'circle-r10-at-100-60.fcm', 'print-and-cut.vcm')]
bad = os.path.join(tempfile.mkdtemp(), 'design.studio3'); open(bad, 'wb').write(b'silhouette05;' + b'\0' * 2000)
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(accept_downloads=True)
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(f'http://127.0.0.1:{port}/fr/')
    assert 'FCM' in pg.title() and pg.locator('html').get_attribute('lang') == 'fr'
    pg.set_input_files('#pick', fx + [bad])
    pg.wait_for_selector('.file >> nth=3')
    assert pg.locator('.file').first.locator('svg path').count() == 4, 'paths drawn'
    assert 'Impossible de lire' in pg.locator('.file').nth(3).inner_text()
    assert 'impression-découpe' in pg.locator('.file').nth(2).inner_text(), 'vcm warning'
    assert 'impression-découpe' not in pg.locator('.file').nth(1).inner_text()
    assert pg.locator('.file img').count() == 3
    assert pg.evaluate("[...document.querySelectorAll('.file img')].every(i => i.complete && i.naturalWidth === 88)"), 'BMP thumbnails render'
    with pg.expect_download() as d: pg.locator('.file a', has_text='DXF').first.click()
    doc = ezdxf.readfile(d.value.path()); assert not doc.audit().has_errors
    n = len([e for e in doc.modelspace() if e.dxftype() == 'POLYLINE']); assert n == 4, n
    with pg.expect_download() as d: pg.locator('.file a', has_text='SVG').first.click()
    assert d.value.suggested_filename == 'mixed-3-pieces.svg'
    svg = open(d.value.path(), encoding='utf-8').read(); assert svg.count('<path') == 4 and 'width="296.67mm"' in svg, svg[:300]
    with pg.expect_download() as d: pg.locator('.file a', has_text='PDF').nth(2).click()
    pdoc = pymupdf.open(d.value.path()); assert len(pdoc[0].get_drawings()) == 1 and round(pdoc[0].rect.width) == 595
    with pg.expect_download() as d: pg.locator('.file button.png').first.click()
    pix = pymupdf.Pixmap(d.value.path()); assert pix.width == 3504 and pix.alpha, (pix.width, pix.alpha)
    pg.select_option('#fit', 'content')
    with pg.expect_download() as d: pg.click('#all')
    z = zipfile.ZipFile(d.value.path()); names = sorted(z.namelist()); assert len(names) == 9, names
    assert z.testzip() is None and d.value.suggested_filename == 'fcm-converted.zip'
    assert 'width="22mm"' in z.read('circle-r10-at-100-60.svg').decode()  # cropped: 20 mm + 1 mm margin each side
    pg.goto(f'http://127.0.0.1:{port}/'); assert pg.locator('html').get_attribute('lang') == 'en'
    assert pg.locator('footer p a').first.get_attribute('href') == 'https://arvtekearn.github.io/studio3-convert/'
    for l in ('de', 'nl', 'es', 'it', 'pt'): pg.goto(f'http://127.0.0.1:{port}/{l}/'); assert pg.locator('h1').inner_text()
    # a guide page carries the same working converter widget
    pg.goto(f'http://127.0.0.1:{port}/de/fcm-in-svg-umwandeln/'); assert pg.locator('html').get_attribute('lang') == 'de' and 'SVG' in pg.locator('h1').inner_text()
    pg.set_input_files('#pick', fx[:1]); pg.wait_for_selector('.file svg')
    with pg.expect_download() as d: pg.locator('.file a[download$=".svg"]').first.click()
    assert open(d.value.path(), encoding='utf-8').read().lstrip().startswith(('<svg', '<?xml'))
    pg.goto(f'http://127.0.0.1:{port}/'); assert pg.locator('footer nav.guides a').count() >= 5
    os.makedirs(os.path.join(here, '..', 'docs'), exist_ok=True)
    pg.set_viewport_size({'width': 390, 'height': 844}); pg.goto(f'http://127.0.0.1:{port}/fr/')
    pg.set_input_files('#pick', fx[:1]); pg.wait_for_selector('.file svg')
    pg.screenshot(path=os.path.join(here, '..', 'docs', 'screenshot-mobile-fr.png'), full_page=False)
    b.close()
assert not errors, errors
print('e2e ok')
