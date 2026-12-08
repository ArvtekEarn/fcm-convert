# FCM → SVG, DXF, PDF, PNG, JPG

Free in-browser converter for Brother ScanNCut `.fcm` cut files (and `.vcm` print-and-cut files): get the cut lines
as SVG, DXF, PDF, PNG or JPG at real size. Nothing is uploaded. Pages in EN, FR, DE, NL, ES, IT, PT.

- `lib/fcm.js` reader (layout from [open-fcm](https://github.com/markuryy/open-fcm), MIT); `lib/svg.js` from
  [studio3svg](https://github.com/zaydmulani09/studio3svg) (MIT); DXF/PDF/ZIP writers ours.
- `python3 build.py` → `dist/`. Tests: `sh tests/run_all.sh` (node, python3 with ezdxf, pymupdf, playwright).

Not affiliated with Brother Industries. ScanNCut and CanvasWorkspace are their trademarks. MIT licence.
