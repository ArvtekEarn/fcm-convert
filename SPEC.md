# fcm-convert (Lab small bet, built 7 Dec 2026 before his yes; sibling of studio3-convert #39)

## What
Static page: Brother ScanNCut .fcm (and print-and-cut .vcm) → SVG / DXF / PDF / PNG / JPG, batch ZIP, 7 languages, in the
browser. Same code base as studio3-convert (svg/dxf/pdf/zip writers); only the reader (`lib/fcm.js`) is new.

## Why (evidence, 7 Dec 2026)
- Google autocomplete has the query in several languages: "fcm to svg converter free", "convert fcm to svg online",
  "convertir fcm en svg gratuit", "convertir fcm a svg", "fcm datei in svg umwandeln", "fcm datei in dxf/pdf/png
  umwandeln", "convertir fcm en jpg/pdf", "convert fcm to png".
- Only Brother's CanvasWorkspace (account login) reads FCM. Web search 7 Dec: no dedicated FCM→SVG online converter
  in the results (generic converters don't list FCM; one blog page confuses FCM with other formats).
- Open source: open-fcm (TS library, MIT, 5★, no web page), svg2fcm (Python CLI, the other direction), fcm_decoder
  (2015). None is a page a crafter can use.
- Same buyers as studio3 (cutting-machine crafters); each page links to the other.

## v1 (done 7 Dec)
- `lib/fcm.js`: reader ported from open-fcm's layout; pieces with affine transform, line + cubic outlines, open/closed,
  tools (cut/draw/emboss/foil/rhinestone), VCM alignment block skipped, 88×88 BMP thumbnail shown. Units 1/100 mm.
- Coordinates = the machine's cutting area (open-fcm/svg2fcm convention; CanvasWorkspace's on-screen ruler is offset by
  the mat margin). Page = cut_width × cut_height from the file.
- Tests: 7 unit tests (exact geometry incl. 30° rotation, scale, Bézier circle within 0.02 mm, VCM, truncation at every
  7th byte and 300 random corruptions → FcmError only); 5 synthetic fixtures (`tests/make_fixtures.py`) + 9 public real
  files (`tests/fetch_corpus.sh`: svg2fcm samples incl. CanvasWorkspace REFERENCE files, fcm_decoder machine files):
  DXF ezdxf audit + extents ±0.02 mm, PDF page size + bounds ±0.05 mm; Chromium e2e on the FR page (SVG/DXF/PDF/PNG/JPG/
  ZIP, BMP thumbnails, bad-file message, 7 languages). `CORPUS=/tmp/fcm-corpus sh tests/run_all.sh`.

## Out
SVG → FCM (writing files a machine must accept: can't test without a ScanNCut; a bad thumbnail can reboot it, per
open-fcm). Printed image of VCM, rhinestone positions, colours.

## Money
Free page, €0 expected; the test is traffic. Revenue only if it comes (coffee link, or a paid SVG→FCM later).
Kill if < 300 visits in 8 weeks after indexing.

## Going live (needs his yes)
Public repo ArvtekEarn/fcm-convert + gh-pages branch → https://arvtekearn.github.io/fcm-convert/ (no Netlify credits).
Add its sitemap to the org root robots.txt and one more sitemap in Search Console (his 1 min).
